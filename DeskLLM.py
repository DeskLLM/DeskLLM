import ctypes as _ctypes
import os as _os
import sys as _sys
# Application folder — models are stored here. An installed build keeps its data next to DeskLLM.exe
BASE_DIR      = _os.path.dirname(_os.path.abspath(_sys.executable if getattr(_sys, "frozen", False) else __file__))
AI_MODELS_DIR = _os.path.join(BASE_DIR, "models", "ai_models")
CHATS_DIR     = _os.path.join(BASE_DIR, "chats")
CUDA_ENGINE_DIR = _os.path.join(BASE_DIR, "engine_cuda")        # optional part of the installed build
CUDA_TRIAL      = _os.path.join(CHATS_DIR, "_cuda_trial")       # there until the engine gives its first answer
CUDA_PROVEN     = _os.path.join(CHATS_DIR, "_cuda_proven")
CUDA_FAILED     = _os.path.join(CHATS_DIR, "_cuda_failed")      # the engine crashed: stay on Vulkan


def _cuda_engine_usable():
    """The CUDA engine needs an RTX card and a driver for CUDA 13; everything else stays on Vulkan."""
    if not getattr(_sys, "frozen", False) or not _os.path.exists(_os.path.join(CUDA_ENGINE_DIR, "ggml-cuda.dll")):
        return False
    try:
        if _os.path.exists(CUDA_TRIAL):     # the last run died before its first answer
            _os.replace(CUDA_TRIAL, CUDA_FAILED)
        if _os.path.exists(CUDA_FAILED):
            return False
        import pynvml
        pynvml.nvmlInit()
        name = pynvml.nvmlDeviceGetName(pynvml.nvmlDeviceGetHandleByIndex(0))
        return "RTX" in str(name) and pynvml.nvmlSystemGetCudaDriverVersion() >= 13000
    except Exception:
        return False


CUDA_ACTIVE = _cuda_engine_usable()
if CUDA_ACTIVE:
    # llama_cpp loads its DLLs from more than one module; all of them are sent to the CUDA copies here
    _bundled_libs = _os.path.normcase(_os.path.join(_sys._MEIPASS, "llama_cpp", "lib"))
    _open_dll = _ctypes.CDLL.__init__

    def _open_cuda_dll(self, name, *args, **kwargs):
        if name and _os.path.normcase(_os.path.dirname(name)) == _bundled_libs:
            name = _os.path.join(CUDA_ENGINE_DIR, _os.path.basename(name))
            kwargs["winmode"] = 8       # LOAD_WITH_ALTERED_SEARCH_PATH: its dependencies come from the same folder
        _open_dll(self, name, *args, **kwargs)

    _ctypes.CDLL.__init__ = _open_cuda_dll

# llama_cpp must load before Qt: the other way round the Vulkan build (AMD/Intel cards) crashes while opening the GPU
try:
    import llama_cpp as _llama_cpp_first
except Exception:
    pass        # the real import further down catches the error
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QLineEdit, QScrollArea, QFrame,
    QFileDialog, QTextEdit, QMessageBox, QSlider, QComboBox,
    QProgressBar, QSizePolicy, QMenu, QGraphicsOpacityEffect,
    QLayout, QStyle, QStyleOptionSlider, QAbstractButton, QInputDialog, QSystemTrayIcon
)
from PySide6.QtGui import QFont, QFontMetrics, QIcon, QPixmap, QPainter, QColor, QSyntaxHighlighter, QTextCharFormat, QPen, QPainterPath, QDesktopServices, QImage, QCursor, QConicalGradient, QBrush, QLinearGradient, QKeySequence, QShortcut
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtCore import QTimer, Qt, QObject, QThread, Signal, Property, QByteArray, QSize, QPropertyAnimation, QEasingCurve, QParallelAnimationGroup, QRect, QRectF, QPoint, QElapsedTimer, QUrl, QBuffer, QIODevice, QPointF, QEventLoop, QProcess, QVariantAnimation, QEvent
import shiboken6


def _qt_deleted(obj):
    """True once the C++ side of a Qt object is gone."""
    return not shiboken6.isValid(obj)

# ===================== LUCIDE SVG EMBEDDED LIBRARY =====================
# All icons are embedded here as strings — no external files needed.
# Lucide Icons — ISC License — https://lucide.dev

_SVG_ICONS = {
"info": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>',
"plus": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>',
"save": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"/><polyline points="17 21 17 13 7 13 7 21"/><polyline points="7 3 7 8 15 8"/></svg>',
"folder-open": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m6 14 1.5-2.9A2 2 0 0 1 9.24 10H20a2 2 0 0 1 1.94 2.5l-1.54 6a2 2 0 0 1-1.95 1.5H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h3.9a2 2 0 0 1 1.69.9l.81 1.2a2 2 0 0 0 1.67.9H18a2 2 0 0 1 2 2v2"/></svg>',
"folder": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/></svg>',
"settings": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"/><circle cx="12" cy="12" r="3"/></svg>',
"send": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>',
"mic": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="22"/></svg>',
"mic-off": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="2" y1="2" x2="22" y2="22"/><path d="M18.89 13.23A7.12 7.12 0 0 0 19 12v-2"/><path d="M5 10v2a7 7 0 0 0 12 5"/><path d="M15 9.34V5a3 3 0 0 0-5.68-1.33"/><path d="M9 9v3a3 3 0 0 0 5.12 2.12"/><line x1="12" y1="19" x2="12" y2="22"/></svg>',
"code-2": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m18 16 4-4-4-4"/><path d="m6 8-4 4 4 4"/><path d="m14.5 4-5 16"/></svg>',
"trash-2": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/><line x1="10" y1="11" x2="10" y2="17"/><line x1="14" y1="11" x2="14" y2="17"/></svg>',
"volume-2": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/></svg>',
"more-horizontal": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/><circle cx="5" cy="12" r="1"/></svg>',
"copy": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>',
"check": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>',
"pencil": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17 3a2.828 2.828 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5L17 3z"/></svg>',
"rotate-ccw": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="1 4 1 10 7 10"/><path d="M3.51 15a9 9 0 1 0 .49-3.29"/></svg>',
"eye": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>',
"eye-off": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"/><line x1="1" y1="1" x2="23" y2="23"/></svg>',
"refresh-cw": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="23 4 23 10 17 10"/><polyline points="1 20 1 14 7 14"/><path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"/></svg>',
"link": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>',
"x": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>',
"x-circle": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>',
"paperclip": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m21.44 11.05-9.19 9.19a6 6 0 0 1-8.49-8.49l8.57-8.57A4 4 0 1 1 18 8.84l-8.59 8.57a2 2 0 0 1-2.83-2.83l8.49-8.48"/></svg>',
"chevron-left": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="15 18 9 12 15 6"/></svg>',
"chevron-right": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="9 18 15 12 9 6"/></svg>',
"chevron-down": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"/></svg>',
"bot": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="10" rx="2"/><circle cx="12" cy="5" r="2"/><path d="M12 7v4"/><line x1="8" y1="16" x2="8" y2="16"/><line x1="16" y1="16" x2="16" y2="16"/></svg>',
"user": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>',
"plug": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22v-5"/><path d="M9 8V2"/><path d="M15 8V2"/><path d="M18 8H6a1 1 0 0 0-1 1v3a4 4 0 0 0 4 4h4a4 4 0 0 0 4-4V9a1 1 0 0 0-1-1Z"/></svg>',
"cpu": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><line x1="9" y1="1" x2="9" y2="4"/><line x1="15" y1="1" x2="15" y2="4"/><line x1="9" y1="20" x2="9" y2="23"/><line x1="15" y1="20" x2="15" y2="23"/><line x1="20" y1="9" x2="23" y2="9"/><line x1="20" y1="14" x2="23" y2="14"/><line x1="1" y1="9" x2="4" y2="9"/><line x1="1" y1="14" x2="4" y2="14"/></svg>',
"panel-left-close": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="18" height="18" x="3" y="3" rx="2"/><path d="M9 3v18"/><path d="m16 15-3-3 3-3"/></svg>',
"panel-left-open": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="18" height="18" x="3" y="3" rx="2"/><path d="M9 3v18"/><path d="m14 9 3 3-3 3"/></svg>',
"key": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="7.5" cy="15.5" r="5.5"/><path d="m21 2-9.6 9.6"/><path d="m15.5 7.5 3 3L22 7l-3-3"/></svg>',
"server": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="2" width="20" height="8" rx="2" ry="2"/><rect x="2" y="14" width="20" height="8" rx="2" ry="2"/><line x1="6" y1="6" x2="6.01" y2="6"/><line x1="6" y1="18" x2="6.01" y2="18"/></svg>',
"play": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="5 3 19 12 5 21 5 3"/></svg>',
"search": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="10.5" cy="10.5" r="7.5"/><line x1="21" y1="21" x2="16" y2="16"/></svg>',
"brain": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9.5 2A2.5 2.5 0 0 1 12 4.5v15a2.5 2.5 0 0 1-4.96-.46 2.5 2.5 0 0 1-2.96-3.08 3 3 0 0 1-.34-5.58 2.5 2.5 0 0 1 1.32-4.24 2.5 2.5 0 0 1 1.98-3A2.5 2.5 0 0 1 9.5 2Z"/><path d="M14.5 2A2.5 2.5 0 0 0 12 4.5v15a2.5 2.5 0 0 0 4.96-.46 2.5 2.5 0 0 0 2.96-3.08 3 3 0 0 0 .34-5.58 2.5 2.5 0 0 0-1.32-4.24 2.5 2.5 0 0 0-1.98-3A2.5 2.5 0 0 0 14.5 2Z"/></svg>',
"palette": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="13.5" cy="6.5" r=".5"/><circle cx="17.5" cy="10.5" r=".5"/><circle cx="8.5" cy="7.5" r=".5"/><circle cx="6.5" cy="12.5" r=".5"/><path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10c.926 0 1.648-.746 1.648-1.688 0-.437-.18-.835-.437-1.125-.29-.289-.438-.652-.438-1.125a1.64 1.64 0 0 1 1.668-1.668h1.996c3.051 0 5.555-2.503 5.555-5.554C21.965 6.012 17.461 2 12 2z"/></svg>',
"type": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="4 7 4 4 20 4 20 7"/><line x1="9" y1="20" x2="15" y2="20"/><line x1="12" y1="4" x2="12" y2="20"/></svg>',
"globe": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>',
"alert-triangle": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>',
"loader-2": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-6.219-8.56"/></svg>',
"sliders": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/><line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/><line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/><line x1="1" y1="14" x2="7" y2="14"/><line x1="9" y1="8" x2="15" y2="8"/><line x1="17" y1="16" x2="23" y2="16"/></svg>',
"message-square": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>',
"zap": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>',
"hash": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="4" y1="9" x2="20" y2="9"/><line x1="4" y1="15" x2="20" y2="15"/><line x1="10" y1="3" x2="8" y2="21"/><line x1="16" y1="3" x2="14" y2="21"/></svg>',
"maximize": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M8 3H5a2 2 0 0 0-2 2v3"/><path d="M21 8V5a2 2 0 0 0-2-2h-3"/><path d="M3 16v3a2 2 0 0 0 2 2h3"/><path d="M16 21h3a2 2 0 0 0 2-2v-3"/></svg>',
"minimize": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M8 3v3a2 2 0 0 1-2 2H3"/><path d="M21 8h-3a2 2 0 0 1-2-2V3"/><path d="M3 16h3a2 2 0 0 1 2 2v3"/><path d="M16 21v-3a2 2 0 0 1 2-2h3"/></svg>',
"arrow-up": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19V5"/><path d="m5 12 7-7 7 7"/></svg>',
"monitor": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="3" width="20" height="14" rx="2" ry="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/></svg>',
"download": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>',
"star": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>',
"award": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="7"/><polyline points="8.21 13.89 7 23 12 20 17 23 15.79 13.88"/></svg>',
"layers": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>',
"chevron-up": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="18 15 12 9 6 15"/></svg>',
"square": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="currentColor" stroke="none"><rect x="6" y="6" width="12" height="12" rx="2"/></svg>',
}

# ===================== BRAND LOGOS (Simple Icons, CC0) =====================
# Real single-colour brand icons for the company badges in the model library
# — https://simpleicons.org (CC0 1.0). No background; painted in the company's
# own colour through currentColor and _svg_pixmap.
_BRAND_ICONS = {
"brand-meta": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" stroke="none"><path d="M6.915 4.03c-1.968 0-3.683 1.28-4.871 3.113C.704 9.208 0 11.883 0 14.449c0 .706.07 1.369.21 1.973a6.624 6.624 0 0 0 .265.86 5.297 5.297 0 0 0 .371.761c.696 1.159 1.818 1.927 3.593 1.927 1.497 0 2.633-.671 3.965-2.444.76-1.012 1.144-1.626 2.663-4.32l.756-1.339.186-.325c.061.1.121.196.183.3l2.152 3.595c.724 1.21 1.665 2.556 2.47 3.314 1.046.987 1.992 1.22 3.06 1.22 1.075 0 1.876-.355 2.455-.843a3.743 3.743 0 0 0 .81-.973c.542-.939.861-2.127.861-3.745 0-2.72-.681-5.357-2.084-7.45-1.282-1.912-2.957-2.93-4.716-2.93-1.047 0-2.088.467-3.053 1.308-.652.57-1.257 1.29-1.82 2.05-.69-.875-1.335-1.547-1.958-2.056-1.182-.966-2.315-1.303-3.454-1.303zm10.16 2.053c1.147 0 2.188.758 2.992 1.999 1.132 1.748 1.647 4.195 1.647 6.4 0 1.548-.368 2.9-1.839 2.9-.58 0-1.027-.23-1.664-1.004-.496-.601-1.343-1.878-2.832-4.358l-.617-1.028a44.908 44.908 0 0 0-1.255-1.98c.07-.109.141-.224.211-.327 1.12-1.667 2.118-2.602 3.358-2.602zm-10.201.553c1.265 0 2.058.791 2.675 1.446.307.327.737.871 1.234 1.579l-1.02 1.566c-.757 1.163-1.882 3.017-2.837 4.338-1.191 1.649-1.81 1.817-2.486 1.817-.524 0-1.038-.237-1.383-.794-.263-.426-.464-1.13-.464-2.046 0-2.221.63-4.535 1.66-6.088.454-.687.964-1.226 1.533-1.533a2.264 2.264 0 0 1 1.088-.285z"/></svg>',
"brand-mistral": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" stroke="none"><path d="M17.143 3.429v3.428h-3.429v3.429h-3.428V6.857H6.857V3.43H3.43v13.714H0v3.428h10.286v-3.428H6.857v-3.429h3.429v3.429h3.429v-3.429h3.428v3.429h-3.428v3.428H24v-3.428h-3.43V3.429z"/></svg>',
"brand-google": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" stroke="none"><path d="M12.48 10.92v3.28h7.84c-.24 1.84-.853 3.187-1.787 4.133-1.147 1.147-2.933 2.4-6.053 2.4-4.827 0-8.6-3.893-8.6-8.72s3.773-8.72 8.6-8.72c2.6 0 4.507 1.027 5.907 2.347l2.307-2.307C18.747 1.44 16.133 0 12.48 0 5.867 0 .307 5.387.307 12s5.56 12 12.173 12c3.573 0 6.267-1.173 8.373-3.36 2.16-2.16 2.84-5.213 2.84-7.667 0-.76-.053-1.467-.173-2.053H12.48z"/></svg>',
"brand-microsoft": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" stroke="none"><path d="M0 0v11.408h11.408V0zm12.594 0v11.408H24V0zM0 12.594V24h11.408V12.594zm12.594 0V24H24V12.594z"/></svg>',
"brand-qwen": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" stroke="none"><path d="M23.919 14.545 20.817 9.17l1.47-2.544a.56.56 0 0 0 0-.566l-1.633-2.83a.57.57 0 0 0-.49-.283h-6.207L12.487.402a.57.57 0 0 0-.49-.284H8.732a.56.56 0 0 0-.49.284L5.139 5.775h-2.94a.56.56 0 0 0-.49.284L.077 8.887a.56.56 0 0 0 0 .567L3.18 14.83l-1.47 2.545a.56.56 0 0 0 0 .566l1.634 2.83a.57.57 0 0 0 .49.283h6.205l1.47 2.545a.57.57 0 0 0 .49.284h3.266a.57.57 0 0 0 .49-.284l3.104-5.375h2.94a.57.57 0 0 0 .49-.283l1.634-2.828a.55.55 0 0 0-.004-.568M8.733.686l1.634 2.828-1.634 2.828H21.8L20.164 9.17H7.425L5.63 6.06Zm1.306 19.801-6.205-.002 1.634-2.83h3.265L2.201 6.344h3.267q3.182 5.517 6.367 11.032zm10.124-5.66L18.53 12l-6.532 11.315-1.634-2.83c2.129-3.673 4.25-7.351 6.373-11.028h3.592l3.102 5.374z"/></svg>',
"brand-deepseek": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" stroke="none"><path d="M23.748 4.651c-.254-.124-.364.113-.512.233-.051.04-.094.09-.137.137-.372.397-.806.657-1.373.626-.829-.046-1.537.214-2.163.848-.133-.782-.575-1.248-1.247-1.548-.352-.155-.708-.311-.955-.65-.172-.24-.219-.509-.305-.774-.055-.16-.11-.323-.293-.35-.2-.031-.278.136-.356.276-.313.572-.434 1.202-.422 1.84.027 1.436.633 2.58 1.838 3.393.137.094.172.187.129.323-.082.28-.18.553-.266.833-.055.179-.137.218-.328.14a5.5 5.5 0 0 1-1.737-1.179c-.857-.828-1.631-1.743-2.597-2.46a12 12 0 0 0-.689-.47c-.985-.957.13-1.743.387-1.836.27-.098.094-.433-.778-.428-.872.003-1.67.295-2.687.685a3 3 0 0 1-.465.136 9.6 9.6 0 0 0-2.883-.101c-1.885.21-3.39 1.1-4.497 2.622C.082 8.776-.231 10.854.152 13.02c.403 2.284 1.568 4.175 3.36 5.653 1.857 1.533 3.997 2.284 6.438 2.14 1.482-.085 3.132-.284 4.994-1.86.47.234.962.328 1.78.398.629.058 1.235-.031 1.705-.129.735-.155.684-.836.418-.961-2.155-1.004-1.682-.595-2.112-.926 1.095-1.295 2.768-3.598 3.284-6.733.05-.346.115-.834.108-1.114-.004-.171.035-.238.23-.257a4.2 4.2 0 0 0 1.545-.475c1.397-.763 1.96-2.016 2.093-3.517.02-.23-.004-.467-.247-.588M11.58 18.168c-2.088-1.642-3.101-2.183-3.52-2.16-.39.024-.32.472-.234.763.09.288.207.487.371.74.114.167.192.416-.113.603-.673.416-1.842-.14-1.897-.168-1.361-.801-2.5-1.86-3.301-3.306-.775-1.393-1.225-2.888-1.299-4.482-.02-.385.094-.522.477-.592a4.7 4.7 0 0 1 1.53-.038c2.131.311 3.946 1.264 5.467 2.774.868.86 1.525 1.887 2.202 2.89.72 1.066 1.494 2.082 2.48 2.915.348.291.626.513.892.677-.802.09-2.14.109-3.055-.615zm1.001-6.44a.306.306 0 0 1 .415-.287.3.3 0 0 1 .113.074.3.3 0 0 1 .086.214c0 .17-.136.307-.308.307a.303.303 0 0 1-.306-.307m3.11 1.596c-.2.081-.4.151-.591.16a1.25 1.25 0 0 1-.798-.254c-.274-.23-.47-.358-.551-.758a1.7 1.7 0 0 1 .015-.588c.07-.327-.007-.537-.238-.727-.188-.156-.426-.199-.689-.199a.6.6 0 0 1-.254-.078.253.253 0 0 1-.114-.358 1 1 0 0 1 .192-.21c.356-.202.767-.136 1.146.016.352.144.618.408 1.001.782.392.451.462.576.685.915.176.264.336.536.446.848.066.194-.02.353-.25.45"/></svg>',
}

def _svg_pixmap(name: str, size: int, color: str = "#ffffff") -> QPixmap:
    """Renders an SVG string to a QPixmap at the given colour and size."""
    svg_str = _BRAND_ICONS.get(name) or _SVG_ICONS.get(name, _SVG_ICONS["x"])
    # inject the stroke colour
    svg_str = svg_str.replace('stroke="currentColor"', f'stroke="{color}"')
    svg_str = svg_str.replace('fill="currentColor"', f'fill="{color}"')
    ba  = QByteArray(svg_str.encode("utf-8"))
    rnd = QSvgRenderer(ba)
    pm  = QPixmap(size, size)
    pm.fill(Qt.transparent)
    painter = QPainter(pm)
    rnd.render(painter)
    painter.end()
    return pm

def _svg_icon(name: str, size: int = 18, color: str = "#ffffff") -> QIcon:
    return QIcon(_svg_pixmap(name, size, color))

class SvgButton(QPushButton):
    """Button with an icon and optional text. The icon is given by its SVG name."""
    def __init__(self, icon_name: str, text: str = "", icon_size: int = 16,
                 icon_color: str = "#ffffff", parent=None):
        super().__init__(parent)
        self._icon_name  = icon_name
        self._icon_size  = icon_size
        self._icon_color = icon_color
        self._base_text  = text
        self._refresh_icon()
        if text:
            self.setText(text)
        self.setIconSize(QSize(icon_size, icon_size))

    def _refresh_icon(self):
        self.setIcon(_svg_icon(self._icon_name, self._icon_size, self._icon_color))

    def set_icon(self, name: str, color: str = None):
        self._icon_name = name
        if color:
            self._icon_color = color
        self._refresh_icon()

    def set_icon_color(self, color: str):
        self._icon_color = color
        self._refresh_icon()

    def set_hover_color(self, hover: str, base: str):
        """Under the mouse the icon turns `hover`, but only while it shows `base`
        (a coloured state such as listening or thinking on stays as it is)."""
        self._hover_color, self._hover_base = hover, base

    def enterEvent(self, event):
        if getattr(self, "_hover_color", None) and self.isEnabled() and self._icon_color == self._hover_base:
            self.setIcon(_svg_icon(self._icon_name, self._icon_size, self._hover_color))
        super().enterEvent(event)

    def leaveEvent(self, event):
        if getattr(self, "_hover_color", None):
            self._refresh_icon()
        super().leaveEvent(event)

class SvgLabel(QLabel):
    """QLabel that shows only an SVG icon."""
    def __init__(self, icon_name: str, size: int = 20, color: str = "#ffffff", parent=None):
        super().__init__(parent)
        self._name  = icon_name
        self._size  = size
        self._color = color
        # The app-wide QWidget rule paints every label in the page colour: a dark square on lighter cards
        self.setStyleSheet("background:transparent;border:none;")
        self._refresh()

    def _refresh(self):
        self.setPixmap(_svg_pixmap(self._name, self._size, self._color))
        self.setFixedSize(self._size, self._size)

    def set_icon(self, name: str, color: str = None):
        self._name = name
        if color: self._color = color
        self._refresh()

class ElidedLabel(QLabel):
    """Ends text that does not fit with …; long text never pushes the buttons beside it out."""
    def __init__(self, text="", parent=None):
        super().__init__(parent)
        self._full_text = text
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)

    def set_full_text(self, text):
        self._full_text = text
        self.setText(self.fontMetrics().elidedText(text, Qt.ElideRight, max(1, self.width())))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.ensurePolished()   # include style settings such as bold in the measurement
        self.setText(self.fontMetrics().elidedText(self._full_text, Qt.ElideRight, self.width()))


class FlowLayout(QLayout):
    """Tag/badge layout that runs left to right and wraps to the next line when
    it runs out of room, like the filter tags on Hugging Face."""
    def __init__(self, parent=None, margin=0, spacing=6):
        super().__init__(parent)
        if parent is not None:
            self.setContentsMargins(margin, margin, margin, margin)
        self.setSpacing(spacing)
        self._items = []

    def addItem(self, item):
        self._items.append(item)

    def count(self):
        return len(self._items)

    def itemAt(self, index):
        return self._items[index] if 0 <= index < len(self._items) else None

    def takeAt(self, index):
        return self._items.pop(index) if 0 <= index < len(self._items) else None

    def expandingDirections(self):
        return Qt.Orientation(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self._do_layout(QRect(0, 0, width, 0), True)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._do_layout(rect, False)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        margins = self.contentsMargins()
        size += QSize(margins.left() + margins.right(), margins.top() + margins.bottom())
        return size

    def _do_layout(self, rect, test_only):
        x, y = rect.x(), rect.y()
        line_height = 0
        spacing = self.spacing()
        for item in self._items:
            wid = item.widget()
            if wid is not None and wid.isHidden():
                continue
            hint = item.sizeHint()
            if wid is not None and wid.hasHeightForWidth():
                hint = QSize(hint.width(), max(hint.height(), wid.heightForWidth(hint.width())))
            next_x = x + hint.width() + spacing
            if next_x - spacing > rect.right() and line_height > 0:
                x = rect.x()
                y = y + line_height + spacing
                next_x = x + hint.width() + spacing
                line_height = 0
            if not test_only:
                item.setGeometry(QRect(QPoint(x, y), hint))
            x = next_x
            line_height = max(line_height, hint.height())
        return y + line_height - rect.y()

try:
    import sounddevice as sd
except Exception:  # ImportError, or the audio driver (PortAudio) was not found
    sd = None
import importlib.util as _importlib_util
# Speech recognition (whisper.cpp): imported on the first mic press, not at startup
HAS_WHISPER = sd is not None and _importlib_util.find_spec("pywhispercpp") is not None
import json
import sys
import os
import re
import random
import platform
import subprocess
import shutil
import tempfile
import time
import urllib.request
import ctypes
import traceback
import math
import uuid
import base64
import hashlib
import threading
import gc
import struct
from datetime import datetime, timezone
from ctypes import wintypes
try:
    import winreg  # exists only on Windows
except ImportError:
    winreg = None

# PDF / DOCX reading
try:
    import pypdf
    HAS_PYPDF = True
except ImportError:
    HAS_PYPDF = False

try:
    import docx as python_docx
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False

# llama-cpp (for GGUF)
LLAMA_LOAD_ERROR = ""
try:
    from llama_cpp import Llama
    HAS_LLAMA_CPP = True
except Exception as e:
    # A CUDA build cannot open its DLL on a PC without an NVIDIA driver; that is not an ImportError
    HAS_LLAMA_CPP = False
    LLAMA_LOAD_ERROR = "" if isinstance(e, ImportError) else str(e)

try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False

try:
    import pynvml
    pynvml.nvmlInit()
    HAS_PYNVML = True
except Exception:
    HAS_PYNVML = False


class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", wintypes.DWORD),
        ("dwMemoryLoad", wintypes.DWORD),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


# ===================== BACKEND DEFINITIONS =====================
BACKENDS = {
    "GGUF / llama.cpp": {
        "id": "gguf",
        "needs_model_path": True,
        "needs_base_url": False,
        "description": "Yerel GGUF modeller — llama.cpp ile çalışır",
        "default_models": [],
        "icon": "",
    },
    "Ollama (Yerel)": {
        "id": "ollama",
        "needs_model_path": False,
        "needs_base_url": True,
        "description": "Yerel Ollama sunucusu (varsayılan: http://localhost:11434)",
        "default_base_url": "http://localhost:11434",
        "default_models": ["llama3", "mistral", "gemma2", "phi3", "qwen2", "deepseek-r1"],
        "icon": "",
    },
}

# ===================== GLOBAL STATE =====================
MODEL_PATH       = ""
WHISPER_DIR      = os.path.join(BASE_DIR, "models", "whisper")
AUTOSAVE_PATH    = os.path.join(CHATS_DIR, "_autosave.txt")
CONFIG_PATH      = os.path.join(CHATS_DIR, "_config.json")

AI_TEMPERATURE   = 0.7
APP_VERSION = "0.9.1 Beta"
MAX_TOKEN_PRESETS = [4096, 8192, 16384, 32768, 65536, 131072]
AI_MAX_TOKENS    = 16384     # the most tokens one answer can take, thinking included
HISTORY_ROOM     = 8192      # room for chat history reserved on top of the answer when the model opens
COMPOSER_ICON_COLOR = "#9a9a9a"   # paperclip, microphone and brain under the message box
COMPOSER_ICON_HOVER = "#ffffff"   # the same icons under the mouse
GPU_MODE         = "auto"    # auto | gpu | split | cpu: where the model runs
GPU_SHARE        = 70        # split: percentage of layers on the card

# Active backend info

# GGUF llm object
llm = None

# ===================== LANGUAGE SYSTEM =====================
LANGUAGES = {
    "🇹🇷 Türkçe": {
        "code": "tr",
        "system_prompt": """Sen Türkçe konuşan bir yapay zeka asistanısın.

KRİTİK KURALLAR — BUNLARI ASLA İHLAL ETME:
1. Her cevabını YALNIZCA TÜRKÇE yaz. İngilizce kelime, cümle veya paragraf YASAK.
2. Kullanıcı sana İngilizce, kod veya başka bir dilde yazsa bile cevabın TÜRKÇE olacak.
3. Kod bloklarının DIŞINDA kalan tüm açıklama, yorum ve metinler TÜRKÇE olacak.
4. "I", "the", "is", "are", "this", "that" gibi İngilizce kelimeler KULLANMA.
5. Eğer bir dosya içeriği İngilizce olsa bile senin cevabın TÜRKÇE olacak.

Kısa, net, anlaşılır ve doğal Türkçe cevaplar ver.""",
        "ui": {
            "new_chat":       "Yeni Sohbet",
            "save_chat":      "Sohbeti Kaydet",
            "saved_chats":    "Kaydedilen Sohbetler",
            "settings":       "Ayarlar",
            "search_placeholder": "Sohbet ara...",
            "input_placeholder":  "Mesajınızı yazın veya konuşun...",
            "send":           "Gönder",
            "theme":          "Tema",
            "accent":         "Aksan Rengi",
            "ai_params":      "AI Parametreleri",
            "font_size":      "Yazı Boyutu",
            "language":       "Dil / Language",
            "save_btn":       "Kaydet",
            "low_high":       "Düşük = tutarlı  |  Yüksek = yaratıcı",
            "copy":           "Kopyala",
            "copied":         "Kopyalandı!",
            "edit":           "Düzenle",
            "regen":          "Yeniden Üret",
            "delete":         "Sil",
            "ok_edit":        "Gönder",
            "cancel_edit":    "İptal",
            "saved_ok":       "Kaydedildi!",
            "generation_stopped": "Durduruldu.",
            "settings_cat_app": "Uygulama Ayarları",
            "settings_cat_theme": "Tema Ayarları",
            "settings_cat_model": "Model Ayarları",
            "settings_cat_voice": "Ses ve Konuşma",
            "settings_cat_storage": "Depolama",
            "settings_cat_about": "Hakkında",
            "voice_settings_empty": "Bu kategoride henüz ayar bulunmuyor. Ses ve konuşma seçenekleri yakında burada yer alacak.",
            "home_model_recommendation": "Sistemine Gore Model Onerisi",
            "home_system_overview": "Sistem Ozellikleri",
            "home_recommend_backend": "Onerilen Backend",
            "home_recommend_model": "Onerilen Model",
            "home_recommend_reason": "Neden",
            "home_system_os": "Sistem",
            "home_system_cpu": "CPU",
            "home_system_ram": "RAM",
            "home_system_arch": "Mimari",
            "home_no_download_note": "Bu sadece yonlendirici bir oneridir. Su an indirme secenegi bulunmuyor.",
            "home_system_gpu": "Ekran Karti",
            "home_system_vram": "VRAM",
            "home_tier_fast": "Hizli Calisan",
            "home_tier_smooth": "Akici Calışan",
            "home_tier_strong": "Guclu Calisan",
        }
    },
    "🇬🇧 English": {
        "code": "en",
        "system_prompt": """You are an AI assistant. Reply ONLY in English. No Turkish. Always.""",
        "ui": {
            "new_chat":       "New Chat",
            "save_chat":      "Save Chat",
            "saved_chats":    "Saved Chats",
            "settings":       "Settings",
            "search_placeholder": "Search chats...",
            "input_placeholder":  "Type your message or speak...",
            "send":           "Send",
            "theme":          "Theme",
            "accent":         "Accent Color",
            "ai_params":      "AI Parameters",
            "font_size":      "Font Size",
            "language":       "Language / Dil",
            "save_btn":       "Save",
            "low_high":       "Low = consistent  |  High = creative",
            "copy":           "Copy",
            "copied":         "Copied!",
            "edit":           "Edit",
            "regen":          "Regenerate",
            "delete":         "Delete",
            "ok_edit":        "Confirm",
            "cancel_edit":    "Cancel",
            "saved_ok":       "Saved!",
            "generation_stopped": "Stopped.",
            "settings_cat_app": "App Settings",
            "settings_cat_theme": "Theme Settings",
            "settings_cat_model": "Model Settings",
            "settings_cat_voice": "Voice & Speech",
            "settings_cat_storage": "Storage",
            "settings_cat_about": "About",
            "voice_settings_empty": "No settings are available in this category yet. Voice and speech options will appear here soon.",
            "home_model_recommendation": "Model Recommendation For Your System",
            "home_system_overview": "System Overview",
            "home_recommend_backend": "Recommended Backend",
            "home_recommend_model": "Recommended Model",
            "home_recommend_reason": "Why",
            "home_system_os": "System",
            "home_system_cpu": "CPU",
            "home_system_ram": "RAM",
            "home_system_arch": "Architecture",
            "home_no_download_note": "This is only a guidance card. There is no download option yet.",
            "home_system_gpu": "GPU",
            "home_system_vram": "VRAM",
            "home_tier_fast": "Fast",
            "home_tier_smooth": "Smooth",
            "home_tier_strong": "Strong",
        }
    },
}

current_lang_name = "🇬🇧 English"

def T(key: str) -> str:
    return LANGUAGES.get(current_lang_name, LANGUAGES["🇹🇷 Türkçe"])["ui"].get(key, key)


# English versions of UI text written directly in Turkish.
# L("Turkish text") returns the entry below in the English UI and the text itself
# in the Turkish UI. Text with placeholders is filled in with .format():
#   L("{0} model bulundu.").format(n)
# When adding new Turkish text, wrap it in L() and add its translation here.
_EN_TEXT = {
    # General
    "Tema": "Theme",
    "Açık tema": "Light theme",
    "Açık tema beyaz, siyah ve yeşil renklerle gelir": "The light theme uses white, black and green",
    "Yeniden başlatma gerekiyor": "Restart needed",
    "Yeni tema uygulama yeniden açılınca görünür": "The new theme appears when the app opens again",
    "Şimdi Yeniden Başlat": "Restart Now",
    # Storage page
    "Yapay zekâ modelleri": "AI models",
    "Görsel modülleri (resim anlama)": "Vision modules (image understanding)",
    "Belge arama modeli": "Document search model",
    "Yarım kalan indirmeler": "Unfinished downloads",
    "NVIDIA CUDA motoru": "NVIDIA CUDA engine",
    "Kurulumla eklendi; kaldırmak için kurulumu yeniden çalıştır.": "Added by the installer; run the installer again to remove it.",
    "aktif": "active",
    "indiriliyor": "downloading",
    "kullanılıyor": "in use",
    "Toplam {0} · {1} öğe": "Total {0} · {1} items",
    "Henüz indirilmiş bir şey yok.": "Nothing has been downloaded yet.",
    "'{0}' bilgisayarından silinecek. Emin misin?": "'{0}' will be deleted from your computer. Are you sure?",
    "Belgeler hazırlanırken arama modeli silinemez. Biraz sonra tekrar dene.":
        "The search model can't be deleted while documents are being prepared. Try again in a moment.",
    # In-app notices and friendly errors
    "Ayarları Aç": "Open Settings",
    "Beklenmeyen bir hata oldu. Ayrıntılar hata kaydına yazıldı.": "Something unexpected went wrong. The details were written to the error log.",
    "Diskte yeterli boş yer yok. Biraz yer açıp tekrar dene.": "There is not enough free disk space. Free up some space and try again.",
    "Model belleğe sığmadı. Daha küçük bir model seç ya da Ayarlar → Model Ayarları'nda Max Token değerini düşür.":
        "The model doesn't fit in memory. Choose a smaller model or lower Max Token in Settings → Model Settings.",
    "Model dosyası açılamadı. Dosya bozuk ya da bu sürümün desteklemediği bir model olabilir.":
        "The model file couldn't be opened. It may be damaged or a model this version doesn't support.",
    "Sohbet, modelin aynı anda okuyabileceği sınırı aştı. Yeni bir sohbet aç ya da Max Token değerini artır.":
        "The chat is longer than the model can read at once. Start a new chat or raise Max Token.",
    "Ollama'ya bağlanılamadı. Ollama'nın açık olduğundan emin ol.": "Couldn't connect to Ollama. Make sure Ollama is running.",
    "İnternet bağlantısı yok ya da sunucuya ulaşılamıyor. Bağlantını kontrol edip tekrar dene.":
        "There is no internet connection or the server can't be reached. Check your connection and try again.",
    "Sunucu zamanında cevap vermedi. Biraz sonra tekrar dene.": "The server didn't answer in time. Try again in a moment.",
    "Sunucu bağlantıyı kabul etmedi. Biraz sonra tekrar dene.": "The server refused the connection. Try again in a moment.",
    "Bağlantı yarıda kesildi. Tekrar dene; indirmeler kaldığı yerden devam eder.":
        "The connection dropped. Try again; downloads continue where they stopped.",
    "Güvenli bağlantı kurulamadı. Bilgisayarının saatini ve internet bağlantını kontrol et.":
        "A secure connection couldn't be made. Check your computer's clock and your internet connection.",
    "Dosya sunucuda bulunamadı. Kaldırılmış ya da adı değişmiş olabilir.":
        "The file wasn't found on the server. It may have been removed or renamed.",
    "Bu dosyaya erişim izni yok. Bazı modeller Hugging Face'te giriş ya da onay istiyor.":
        "You don't have access to this file. Some models need a login or approval on Hugging Face.",
    "Sunucu şu an çok fazla istek alıyor. Birkaç dakika sonra tekrar dene.":
        "The server is getting too many requests right now. Try again in a few minutes.",
    "Sunucu şu an hata veriyor. Biraz sonra tekrar dene.": "The server is having problems right now. Try again in a moment.",
    "Dosya başka bir program tarafından kullanılıyor. O programı kapatıp tekrar dene.":
        "The file is being used by another program. Close that program and try again.",
    "Bu dosyaya erişim izni yok. Klasör salt okunur olabilir ya da dosya başka bir yerde açık olabilir.":
        "You don't have permission for this file. The folder may be read-only or the file may be open elsewhere.",
    "Dosya bulunamadı. Taşınmış ya da silinmiş olabilir.": "The file wasn't found. It may have been moved or deleted.",
    "İndirilen arşiv bozuk. Tekrar indirmeyi dene.": "The downloaded archive is damaged. Try downloading it again.",
    "Mikrofon bulunamadı ya da kullanılamıyor. Mikrofonun bağlı olduğundan ve Windows'ta izin verildiğinden emin ol.":
        "The microphone wasn't found or can't be used. Make sure it is connected and allowed in Windows settings.",
    "Dosya okunamadı, içeriği bozuk olabilir.": "The file couldn't be read; its contents may be damaged.",
    "Ses modeli indirilemedi": "Voice model couldn't be downloaded",
    "Dosya silinemedi": "File couldn't be deleted",
    "Model dosyası bulunamadı. Taşınmış ya da silinmiş olabilir.": "The model file wasn't found. It may have been moved or deleted.",
    "{0} indirildi, şimdi yükleniyor.": "{0} is downloaded and loading now.",
    "İndirme başarısız": "Download failed",
    "Model yüklenemedi": "Model couldn't be loaded",
    "Resim eklenemedi": "Image couldn't be added",
    "Resim eklenemedi: {0}": "Image couldn't be added: {0}",
    "{0} indirilemedi": "{0} couldn't be downloaded",
    "Önce bir model seç. Önerilen Modeller'den bilgisayarına uygun bir model indirebilirsin.":
        "Choose a model first. You can download one that suits your computer from Recommended Models.",
    "Sohbet kaydedilemedi": "Chat couldn't be saved",
    "Sohbet yeniden adlandırılamadı": "Chat couldn't be renamed",
    "Sohbet silinemedi": "Chat couldn't be deleted",
    "Bu sohbet dosyası okunamadı. Açık sohbetin olduğu gibi duruyor.": "This chat file couldn't be read. Your open chat is unchanged.",
    "Cevap alınamadı: {0}": "No reply received: {0}",
    # First-run tour
    "Turu Atla": "Skip Tour",
    "Geri": "Back",
    "İleri": "Next",
    "Başla": "Start",
    "Modelleri Göster": "Show Models",
    "Turu Başlat": "Start Tour",
    "Denetleniyor…": "Checking…",
    "DeskLLM {0} çıktı. Şu an kullandığın sürüm: {1}.": "DeskLLM {0} is out. You are using version {1}.",
    "Yeni sürüm var": "New version available",
    "İndirme Sayfasını Aç": "Open Download Page",
    "Güncellemeleri Denetle": "Check for Updates",
    "DeskLLM güncel. Kullandığın sürüm: {0}.": "DeskLLM is up to date. You are using version {0}.",
    "Yeni sürüm denetlenemedi. İnternet bağlantını kontrol edip tekrar dene.":
        "Couldn't check for a new version. Check your internet connection and try again.",
    "Yeni Sürümleri Denetle": "Check for New Versions",
    "Açılışta GitHub'a yeni sürüm olup olmadığını sorar; bilgisayarından hiçbir bilgi gönderilmez":
        "Asks GitHub for a newer version at startup; nothing about your computer is sent",
    "Tanıtım turu": "Guided tour",
    "Uygulamanın bölümlerini anlatan kısa turu yeniden göster": "Show the short tour of the app's main parts again",
    "DeskLLM'e hoş geldin": "Welcome to DeskLLM",
    "Yapay zekâ modellerini kendi bilgisayarında çalıştırırsın, sohbetlerin bilgisayarından çıkmaz. Bölümleri bir dakikada gezelim.":
        "You run AI models on your own computer, and your chats never leave it. Let's take a one-minute look around.",
    "Bilgisayarına uygun modelleri burada bulur, tek tıkla indirirsin. İşe buradan bir model indirerek başla.":
        "Find models that suit your computer here and download them in one click. Start by downloading a model.",
    "Model durumu": "Model status",
    "Yüklü model burada görünür. Tıklayınca modeli değiştirebilir ya da bilgisayarındaki bir modeli açabilirsin.":
        "The loaded model shows here. Click it to switch models or open one from your computer.",
    "Mesaj kutusu": "Message box",
    "Sorunu buraya yaz. Enter gönderir, Shift+Enter yeni satıra geçer.":
        "Type your question here. Enter sends, Shift+Enter starts a new line.",
    "Dosya ve resim ekle": "Add files and images",
    "PDF, Word, kod dosyası ya da resim ekle, model cevabı bunlara bakarak verir. Dosyaları kutuya sürükleyip bırakabilirsin de.":
        "Add a PDF, Word or code file, or an image, and the model answers using it. You can also drag files into the box.",
    "Sesle yaz": "Type with your voice",
    "Konuş, söylediklerin yazıya dönsün. Sustuğunda kendiliğinden durur; hangi dilde konuştuğunu da kendisi anlar.":
        "Speak and your words turn into text. It stops by itself when you go quiet and works out which language you speak.",
    "Düşünme modu": "Thinking mode",
    "Açıkken model cevaplamadan önce düşünür: zor sorularda daha iyi, ama daha yavaş. Düğme renklenince açıktır.":
        "When on, the model thinks before it answers: better on hard questions, but slower. It is on when the button is coloured.",
    "Yeni sohbet": "New chat",
    "Temiz bir sohbet başlatır. Sohbetlerin ilk cevaptan sonra kendiliğinden kaydedilir.":
        "Starts a fresh chat. Your chats are saved automatically after the first answer.",
    "Kayıtlı sohbetler": "Saved chats",
    "Eski sohbetlerin burada listelenir. Aramak için üstteki kutuyu, silmek ve diğer seçenekler için sohbetin sağındaki üç noktayı kullan.":
        "Your past chats are listed here. Use the box above to search, and the three dots beside a chat to delete it or see more options.",
    "Ayarlar": "Settings",
    "Dil, koyu ya da açık tema, modelin ekran kartında mı işlemcide mi çalışacağı ve cevap uzunluğu burada.":
        "Language, dark or light theme, whether the model runs on the graphics card or the processor, and answer length are here.",
    "Hazırsın": "You're all set",
    "Modelin hazır, ilk mesajını yazabilirsin.": "Your model is ready, so go ahead and write your first message.",
    "Şimdi bilgisayarına uygun bir model indir, sonra ilk mesajını yaz.":
        "Now download a model that suits your computer, then write your first message.",
    "Bu turu Ayarlar → Uygulama Ayarları'ndan yeniden açabilirsin.":
        "You can open this tour again from Settings → App Settings.",
    "Hata": "Error",
    "Hata: {0}": "Error: {0}",
    "Hata:\n{0}": "Error:\n{0}",
    "\n[Hata: {0}]": "\n[Error: {0}]",
    "Sil": "Delete",
    "İptal": "Cancel",
    "Gönder": "Send",
    "Kaydet": "Save",
    "Kopyala": "Copy",
    "Kopyalandı!": "Copied!",
    "Yeniden Üret": "Regenerate",
    "Asistan": "Assistant",
    "sn": "s",
    "Temizle": "Clear",
    "Detaylar": "Details",
    "Parametre": "Parameters",
    "Görev": "Task",
    "Kütüphane": "Library",
    "Biçim": "Format",
    "Metin üretimi": "Text generation",
    "Resim ve metin": "Image and text",
    "AÇIK": "ON",
    "KAPALI": "OFF",
    "Mikrofon": "Microphone",
    "Eksik Paket": "Missing Package",
    "Yanıt alınıyor...": "Getting response...",
    "Kod sorunuzu yazın...": "Type your coding question...",
    "Resim tanımını yazın...": "Describe the image...",
    "  Kod Asistanı Modu — Sorularınıza kod ile cevap verilir": "  Code Assistant Mode — answers come with code",
    "Normal Moda Dön": "Back to Normal Mode",

    # Files
    "Dosya": "File",
    "Dosya Seç": "Choose File",
    "Dosya Yok": "File Missing",
    "Dosya Hatası": "File Error",
    "Dosya Bulunamadı": "File Not Found",
    "Dosya bulunamadı:\n{0}": "File not found:\n{0}",
    "Boş Dosya": "Empty File",
    "Dosyadan metin çıkarılamadı.": "Could not extract text from the file.",
    "Desteklenmeyen dosya türü: {0}": "Unsupported file type: {0}",
    "pypdf kurulu değil: pip install pypdf": "pypdf is not installed: pip install pypdf",
    "python-docx kurulu değil: pip install python-docx": "python-docx is not installed: pip install python-docx",
    "Tüm Desteklenen Dosyalar": "All Supported Files",
    "Tüm Dosyalar": "All Files",
    "Word Belgesi": "Word Document",
    "Metin": "Text",
    "Veri & Yapılandırma": "Data & Config",
    "Diğer Kod": "Other Code",
    "Görsel Üretildi": "Image Generated",
    "Görseli Kaydet": "Save Image",
    "Klasörde Aç": "Open Folder",
    "Üretilen görsel dosyası bulunamadı.": "The generated image file could not be found.",

    # File prompts sent to the model
    "Bu kod dosyasını Türkçe olarak incele ve açıkla. Varsa hata ve iyileştirme önerilerini belirt.":
        "Review and explain this code file. Point out any bugs and suggest improvements.",
    "Bu yapılandırma dosyasını Türkçe olarak açıkla.": "Explain this configuration file.",
    "Bu veri dosyasını Türkçe olarak analiz et ve özetle.": "Analyze and summarize this data file.",
    "Bu belgeyi Türkçe olarak özetle ve ana noktaları çıkar.": "Summarize this document and list its main points.",
    "Bu Word belgesini Türkçe olarak özetle.": "Summarize this Word document.",
    "Bu sunumun içeriğini Türkçe olarak özetle.": "Summarize the content of this presentation.",
    "Bu dosyayı Türkçe olarak incele ve içeriği hakkında bilgi ver.": "Review this file and describe its contents.",
    "Aşağıda '{0}' adlı dosyanın içeriği verilmiştir ({1} satır, {2:,} karakter):":
        "Below is the content of the file '{0}' ({1} lines, {2:,} characters):",
    "Kullanıcı sorusu: {0}": "User question: {0}",

    # Voice

    # Settings
    "  Donanım Monitörü": "  Hardware Monitor",
    "CPU, RAM, GPU ve VRAM kullanımını üstte göster": "Show CPU, RAM, GPU and VRAM usage at the top",
    "Donanım Monitörünü Göster": "Show Hardware Monitor",
    "  Otomatik Model Yükleme": "  Auto Model Loading",
    "Uygulama açılırken en son kullandığın GGUF modelini otomatik yükle":
        "Automatically load your last used GGUF model when the app starts",
    "Açılışta Son Modeli Yükle": "Load Last Model on Startup",
    "  Animasyonlar": "  Animations",
    "Sohbet geçişlerindeki ve mesaj kutusu kaymasındaki animasyonları aç/kapat":
        "Turn chat transition and message box slide animations on/off",
    "Animasyonları Göster": "Show Animations",
    "Tam Ekran": "Full Screen",
    "Düşünüyor": "Thinking",
    "Düşünce süreci": "Thought process",
    "Düşünce süreci · {0:.0f} sn": "Thought process · {0:.0f} s",
    "Model düşünmeyi bitiremeden durdu; cevap üretilemedi.": "The model stopped before it finished thinking, so there is no answer.",
    # Image understanding & chatting with documents
    "Görsel anlama": "Vision",
    "Görsel": "Vision",
    "Resimleri görebilir: ekran görüntüsü, fotoğraf veya belge resmi ekleyip soru sorabilirsin.":
        "Can see images: attach a screenshot, photo or scanned page and ask about it.",
    "Dosya veya resim ekle (ekran görüntüsünü Ctrl+V ile de yapıştırabilirsin)": "Add files or images (you can also paste a screenshot with Ctrl+V)",
    "Resimler": "Images",
    "Metin ve Kod": "Text and Code",
    "Klasör Seç": "Select Folder",
    "Belge Bulunamadı": "No Documents Found",
    "Bu klasörde desteklenen bir belge yok.": "This folder has no supported documents.",
    "Klasör Ekle": "Add Folder",
    "{0} belge bulundu. Hepsi sohbete eklensin mi?\n\nÇok sayıda belgenin hazırlanması birkaç dakika sürebilir.":
        "Found {0} documents. Add all of them to the chat?\n\nPreparing many documents can take a few minutes.",
    "Resim Hatası": "Image Error",
    "Desteklenmeyen Dosya": "Unsupported File",
    "Bu dosyalar eklenemedi:\n{0}": "These files could not be added:\n{0}",
    "Resim Sınırı": "Image Limit",
    "Bir mesaja en fazla 4 resim eklenebilir.": "You can attach up to 4 images per message.",
    "Resim": "Image",
    "Resim açılamadı.": "Could not open the image.",
    "Resim kaydedilemedi.": "Could not save the image.",
    "Resim bulunamadı": "Image not found",
    "Büyütmek için tıkla": "Click to enlarge",
    "Görsel Modülü İndiriliyor": "Downloading Vision Module",
    "Görsel modülü indiriliyor. Bitince resmi gönderebilirsin.": "The vision module is downloading. You can send the image when it finishes.",
    "Görsel Modülü Gerekli": "Vision Module Required",
    "{0} resimleri görebilir, ama bunun için görsel modülünün ({1:.2f} GB) indirilmesi gerekiyor.\n\nŞimdi indirilsin mi?":
        "{0} can see images, but its vision module ({1:.2f} GB) needs to be downloaded first.\n\nDownload it now?",
    "{0} · görsel modülü": "{0} · vision module",
    "Bu Model Resim Göremiyor": "This Model Can't See Images",
    "Yüklü model ({0}) resimleri anlayamıyor.\n\nResimlerle sohbet için Model Kütüphanesi'nde \"Görsel anlama\" etiketli bir model seç: Gemma 3 / 4, Qwen3.5, Ministral 3 veya Mistral Small 3.1 ve sonrası.":
        "The loaded model ({0}) can't understand images.\n\nTo chat about images, pick a model tagged \"Vision\" in the Model Library: Gemma 3 / 4, Qwen3.5, Ministral 3 or Mistral Small 3.1 and later.",
    "Görsel Modülü Hazır": "Vision Module Ready",
    "Görsel modülü indirildi. Artık resim gönderebilirsin.": "The vision module is downloaded. You can send images now.",
    "Bu resimde ne var? Ayrıntılı açıkla.": "What is in this image? Describe it in detail.",
    "Belgeler Hazırlanıyor": "Preparing Documents",
    "Belgeler hâlâ hazırlanıyor. Birkaç saniye sonra tekrar dene.": "Documents are still being prepared. Try again in a few seconds.",
    "Belgeleri sohbetten kaldır": "Remove documents from chat",
    "{0} belge": "{0} documents",
    "Hazırlanıyor… {0}/{1}": "Preparing… {0}/{1}",
    "Okunamadı": "Could not read",
    "{0} parça · sorulara hazır": "{0} chunks · ready",
    "{0} okunamadı": "{0} unreadable",
    "Kelime eşleştirmesiyle aranıyor. Anlamına göre arama için akıllı arama modelini indirebilirsin.":
        "Searching by keyword. Download the smart search model to search by meaning.",
    "Bu sohbetin belgeleri": "Documents in this chat",
    "Sohbetten kaldır": "Remove from chat",
    "… ve {0} belge daha": "… and {0} more",
    "Belge ekle…": "Add documents…",
    "Klasör ekle…": "Add folder…",
    "Akıllı aramayı etkinleştir ({0:.2f} GB)": "Enable smart search ({0:.2f} GB)",
    "Tüm belgeleri kaldır": "Remove all documents",
    "Akıllı Belge Araması": "Smart Document Search",
    "Belgelerde anlamına göre arama yapabilmek için küçük bir arama modeli ({0:.2f} GB) indirilsin mi?\n\nİndirmezsen de belgelerle sohbet çalışır; bu durumda kelime eşleştirmesiyle aranır. Daha sonra belge kartına tıklayıp da indirebilirsin.":
        "Download a small search model ({0:.2f} GB) so documents can be searched by meaning?\n\nChatting with documents works without it too; it then searches by keyword. You can also download it later from the documents card.",
    "Akıllı arama modeli": "Smart search model",
    "Bu belgeleri özetle ve her birinin ana noktalarını çıkar.": "Summarize these documents and list the key points of each.",
    "Bu kod dosyasını incele ve açıkla. Varsa hata ve iyileştirme önerilerini belirt.":
        "Review and explain this code file. Point out any bugs and possible improvements.",
    "Bu yapılandırma dosyasını açıkla.": "Explain this configuration file.",
    "Bu veri dosyasını analiz et ve özetle.": "Analyze and summarize this data file.",
    "Bu belgeyi özetle ve ana noktaları çıkar.": "Summarize this document and list its key points.",
    "Aşağıda kullanıcının sohbete eklediği belgelerin tam içeriği var. Cevabını bu belgelere dayandır; bir bilgiyi hangi belgeden aldığını [1] gibi numarasıyla belirt.":
        "Below is the full content of the documents the user added to the chat. Base your answer on these documents and cite where each fact comes from with its number, like [1].",
    "Kullanıcı sohbete belgeler ekledi ama bu soruyla eşleşen bir bölüm bulunamadı. Bunu kullanıcıya söyle; belgelerde olmayan bilgiyi belgedenmiş gibi sunma.":
        "The user added documents to the chat, but no section matching this question was found. Tell the user; do not present information that is not in the documents as if it were.",
    "Aşağıda kullanıcının sohbete eklediği belgelerden bu soruyla ilgili bölümler var. Cevabını bu bölümlere dayandır ve kullandığın bölümü [1], [2] gibi numarasıyla belirt. Bölümlerde cevap yoksa bunu açıkça söyle, bilgi uydurma.":
        "Below are sections relevant to this question from the documents the user added to the chat. Base your answer on these sections and cite the ones you use by number, like [1], [2]. If the answer is not in them, say so clearly and do not make things up.",
    "sayfa {0}": "page {0}",
    "Soru: {0}": "Question: {0}",
    "Kaynaklar": "Sources",
    "s. {0}": "p. {0}",
    "Pencere ve Sistem": "Window & System",
    "Pencere Konumunu Hatırla": "Remember Window Position",
    "Uygulama en son kapattığın boyut ve konumda açılsın": "Open the app at the size and position you last closed it",
    "Sohbetleri Otomatik Kaydet": "Save Chats Automatically",
    "Her sohbet ilk cevaptan sonra kaydedilir; kapalıysa çıkarken sorulur":
        "Every chat is saved after its first reply; when off, you're asked before leaving",
    "Cevap Bitince Bildir": "Notify When Reply Is Ready",
    "Uygulama arka plandayken cevap hazır olunca Windows bildirimi göster":
        "Show a Windows notification when a reply is ready while the app is in the background",
    "Windows Açılınca Başlat": "Start with Windows",
    "Bilgisayarı açtığında DeskLLM kendiliğinden başlasın": "Launch DeskLLM automatically when you sign in to Windows",
    "Cevap hazır": "Reply ready",
    "Model cevabını tamamladı.": "The model finished its reply.",
    "Uygulamayı tam ekranda aç; F11 ile de açıp kapatabilirsin": "Open the app in full screen; you can also toggle it with F11",
    "Tema ve aksan rengi sabittir.": "Theme and accent color are fixed.",
    "Sunucu URL:": "Server URL:",
    "Ollama modellerini yenile": "Refresh Ollama models",
    "Bağlantıyı Test Et": "Test Connection",
    "Test ediliyor...": "Testing...",
    "Bağlantı başarılı!  {0}": "Connection successful!  {0}",
    "Ollama'ya Bağlan & Modelleri Getir": "Connect to Ollama & Fetch Models",
    "Ollama modelleri alınıyor...": "Fetching Ollama models...",
    "Model bulunamadı. Ollama çalışıyor mu?": "No models found. Is Ollama running?",
    "{0} model bulundu.": "{0} models found.",
    "Yerel GGUF modeller — llama.cpp ile çalışır": "Local GGUF models — runs with llama.cpp",
    "Yerel Ollama sunucusu (varsayılan: http://localhost:11434)": "Local Ollama server (default: http://localhost:11434)",

    # Model selection / loading
    "  GGUF Modeli Seç": "  Select GGUF Model",
    "  Henüz GGUF model seçilmedi": "  No GGUF model selected yet",
    "Bilgisayardan .gguf Seç...": "Choose .gguf from Computer...",
    "  Henüz model eklenmedi.\n  Aşağıdaki butonla .gguf dosyası seç.":
        "  No models added yet.\n  Use the button below to choose a .gguf file.",
    "Model Seç": "Select Model",
    "GGUF Modeller": "GGUF Models",
    "Model Seçilmedi": "No Model Selected",
    "Model Seçilmedi  ▾": "No Model Selected  ▾",
    "Lütfen bir model seçin veya yazın.": "Please select or type a model.",
    "Model Yüklenmedi": "Model Not Loaded",
    "⚙ Ayarlar → GGUF Modeli bölümünden\nbir .gguf modeli seçip yükleyin.":
        "Go to ⚙ Settings → GGUF Model\nand choose a .gguf model to load.",
    "Yüklü model yok — Ayarlar'dan ekle": "No models installed — add one in Settings",
    "📂  Bilgisayardan seç...": "📂  Choose from computer...",
    "llama-cpp-python kurulu değil.\nKurmak için: pip install llama-cpp-python":
        "llama-cpp-python is not installed.\nTo install: pip install llama-cpp-python",
    "Kurulu llama-cpp-python bu bilgisayarda açılamadı. Büyük ihtimalle ekran kartına uymayan bir sürüm kurulu; README'deki kurulum adımlarına bak.\n\n{0}":
        "The installed llama-cpp-python could not be opened on this computer. It was probably built for a different graphics card; see the install steps in the README.\n\n{0}",
    "Ekran kartı": "Graphics card",
    "İşlemci": "CPU",
    "Ekran kartı + işlemci ({0} katman)": "Graphics card + CPU ({0} layers)",
    "Bu kurulum GPU kullanmıyor": "This install doesn't use the GPU",
    "{0:.0f} GB RAM'inle işlemcide çalışır.": "Runs on the CPU with your {0:.0f} GB of RAM.",
    "Sohbet Kaydedilmedi": "Chat Not Saved",
    "Bu sohbet henüz kaydedilmedi. Kaydetmezsen silinecek.": "This chat hasn't been saved yet. It will be deleted if you don't save it.",
    "Kaydetme": "Don't Save",
    "Vazgeç": "Cancel",
    "Sohbet Açılamadı": "Could Not Open Chat",
    "Bu sohbet dosyası okunamadı. Açık sohbetin olduğu gibi duruyor.\n\n{0}":
        "This chat file could not be read. Your open chat hasn't changed.\n\n{0}",
    "Sohbet kaydedilemedi:\n{0}": "Could not save the chat:\n{0}",
    "Yükleniyor: {0}": "Loading: {0}",
    "{0} yüklendi!": "{0} loaded!",
    "Yükleme başarısız!": "Loading failed!",
    "Model Yükleme Hatası": "Model Loading Error",
    "Model yüklenemedi:\n\n{0}": "Could not load the model:\n\n{0}",
    "Model dosyası bulunamadı:\n{0}": "Model file not found:\n{0}",
    "Bu model zaten aktif.": "This model is already active.",
    "Aktif: {0}": "Active: {0}",

    # Model Library
    "Model Kütüphanesi": "Model Library",
    "Bilgisayarına en uygun modeli bul, tek tıkla indir": "Find the best model for your computer and download it in one click",
    "Gelişmiş filtreler": "Advanced filters",
    "Filtreler": "Filters",
    "Model, marka veya özellik ara…  (ör. qwen kod, türkçe, hafif)": "Search models, brands or features…  (e.g. qwen code, fast)",
    "Bu seçimlere uyan model bulunamadı.": "No models match these choices.",
    "Filtreleri ve aramayı temizle": "Clear filters and search",
    "Model detayı": "Model details",
    "BİLGİSAYARIN": "YOUR COMPUTER",
    "Donanım bilgisi algılanamadı": "Hardware could not be detected",
    "{0} iş parçacığı": "{0} threads",
    "model GPU'nda rahatça çalışır": "models run smoothly on your GPU",
    "model RAM ile çalışır (yavaş olabilir)": "models run from RAM (may be slow)",
    "Küçük modeller": "Small models",
    "bu bilgisayar için en uygunları": "are the best fit for this computer",
    "{0} / {1} model bilgisayarına uygun": "{0} / {1} models fit your computer",
    "{0} model bilgisayarına uygun": "{0} models fit your computer",
    "Donanımın algılanamadı — tüm modeller listeleniyor": "Hardware not detected — showing all models",
    "{0} belleğine ({1:.0f} GB) sığar, tamamen GPU'da çalışır.": "Fits in {0} memory ({1:.0f} GB) and runs fully on the GPU.",
    "{0:.0f} GB RAM'inle çalışır; GPU'ya sığmadığı için biraz yavaş olabilir.":
        "Runs with your {0:.0f} GB RAM; may be a bit slow since it doesn't fit on the GPU.",
    "Birçok bilgisayarda sorunsuz çalışır.": "Runs well on most computers.",
    "Senin için seçtiklerimiz": "Picked for you",
    "Bilgisayarına ve kullanım amaçlarına göre elle seçildi": "Hand-picked for your computer and use cases",
    "EN GÜÇLÜ SEÇENEK": "MOST POWERFUL",
    "Bilgisayarına sığan en yetenekli model.": "The most capable model that fits your computer.",
    "HIZLI & HAFİF": "FAST & LIGHT",
    "Küçük boyutuyla anında cevap verir.": "Small size, instant answers.",
    "KOD İÇİN": "FOR CODING",
    "Kod yazma ve açıklama için geliştirilmiş.": "Built for writing and explaining code.",
    "TÜRKÇE İÇİN": "FOR TURKISH",
    "Hugging Face model kartında Türkçe desteği belirtilmiş.": "Turkish support is listed on its Hugging Face model card.",
    "AKIL YÜRÜTME": "REASONING",
    "Adım adım düşünerek cevap verir.": "Thinks step by step before answering.",
    "Sana uygun": "For you",
    "Hepsi": "All",
    "Hızlı & hafif": "Fast & light",
    "İndirmeler": "Downloads",
    "ses modeli": "speech model",
    "Tamamlandı ✓": "Done ✓",
    "Yeni sohbet (Ctrl+N)": "New chat (Ctrl+N)",
    "Sohbetleri gizle": "Hide chats",
    "Yapay zekâ hata yapabilir. Önemli bilgileri kontrol et.": "AI can make mistakes. Check important information.",
    "Sohbetleri göster": "Show chats",
    "Bugün": "Today",
    "Dün": "Yesterday",
    "Son 7 gün": "Previous 7 days",
    "Son 30 gün": "Previous 30 days",
    "Daha eski": "Older",
    "Henüz kaydedilmiş sohbet yok.": "No saved chats yet.",
    "Eşleşen sohbet yok.": "No matching chats.",
    "Yeniden adlandır": "Rename",
    "Sohbeti yeniden adlandır": "Rename chat",
    "Yeni ad:": "New name:",
    "Bu adla bir sohbet zaten var.": "A chat with this name already exists.",
    "Sohbeti sil": "Delete chat",
    "'{0}' sohbeti kalıcı olarak silinecek. Emin misin?": "The chat '{0}' will be permanently deleted. Are you sure?",
    "Hazır": "Ready",
    "Model yüklü değil": "No model loaded",
    "Seçmek için tıkla": "Click to choose one",
    "Yükleniyor…": "Loading…",
    "Günaydın": "Good morning",
    "İyi günler": "Good afternoon",
    "İyi akşamlar": "Good evening",
    "İyi geceler": "Good night",
    "Cevapları otomatik oku": "Read answers automatically",
    "Açıksa yapay zekanın her cevabı gelir gelmez okunur. Kapalıyken cevabın altındaki \"Sesli oku\" düğmesini kullan.":
        "When on, every AI answer is read as soon as it arrives. When off, use the \"Read aloud\" button under an answer.",
    "Ses": "Voice",
    "Yavaştan hızlıya": "From slow to fast",
    "Okuma sesinin yüksekliği": "How loud the reading voice is",
    "Sesli oku": "Read aloud",
    "Sesli okuma": "Read aloud",
    "Sesli Okuma": "Read Aloud",
    "Sesli okuma şu an yalnızca Windows'ta destekleniyor.": "Read aloud is currently supported on Windows only.",
    "{0} için bilgisayarında kurulu bir okuma sesi yok.\nWindows Ayarları → Saat ve dil → Konuşma bölümünden ses ekleyebilirsin.":
        "There is no installed voice for {0} on your computer.\nYou can add one in Windows Settings → Time & language → Speech.",
    "Yapay zekanın cevaplarını Windows'un internetsiz sesleriyle dinle. Her cevabın altındaki \"Sesli oku\" düğmesiyle başlatabilirsin.":
        "Listen to the AI's answers with Windows' offline voices. Start with the \"Read aloud\" button under each answer.",
    "Otomatik oku": "Auto read",
    "Dinle": "Listen",
    "Kadın": "Female",
    "Erkek": "Male",
    "Bu dil için kurulu ses yok. Windows Ayarları → Saat ve dil → Konuşma bölümünden ekleyebilirsin.":
        "No voice installed for this language. You can add one in Windows Settings → Time & language → Speech.",
    "Okuma dili": "Reading language",
    "Otomatik: her cevabın diline göre uygun sesi seçer": "Auto: picks the right voice for each answer's language",
    "Otomatik": "Auto",
    "Okuma hızı": "Speed",
    "Ses seviyesi": "Volume",
    "Normal": "Normal",
    "Giriş cihazı": "Input device",
    "Konuşurken kullanılacak mikrofon": "The microphone used when you speak",
    "Sistem varsayılanı": "System default",
    "Mikrofon testi": "Microphone test",
    "Teste basıp konuş; çubuk sesine göre hareket etmeli.": "Press Test and speak; the bar should move with your voice.",
    "Test et": "Test",
    "Durdur": "Stop",
    "Konuşma bitince otomatik gönder": "Auto-send when you finish speaking",
    "Söylediğin metin yazı kutusuna gelince beklemeden yapay zekaya gönderilir.":
        "What you said is sent to the AI right after it appears in the message box.",
    "Dinleniyor… konuş, susunca kendiliğinden durur.": "Listening… speak, it stops by itself when you go quiet.",
    "Yazıya dökülüyor…": "Writing it down…",
    "Ses duyulmadı. Mikrofonun açık mı? Ayarlar → Ses ve Konuşma bölümünden test edebilirsin.":
        "No voice was heard. Is your microphone on? You can test it in Settings → Voice and Speech.",
    "Hangi dilde konuştuğunu kendisi anlar.": "It works out by itself which language you speak.",
    "Sadece bu dilde konuşursan biraz daha doğru yazar.": "If you only speak this language, it writes a little more accurately.",
    "Ses tanıma modeli yüklü değil — aşağıdan indir.": "The speech recognition model isn't installed — download it below.",
    "Ses tanıma modelleri": "Speech recognition models",
    "Whisper modelleri bir kez indirilir ve tamamen bilgisayarında çalışır; konuşman internete gönderilmez.":
        "Whisper models are downloaded once and run fully on your computer; your voice is never sent to the internet.",
    "Eski ses tanıma paketi ({0}) artık kullanılmıyor. Silinsin mi?": "The old speech pack ({0}) is no longer used. Delete it?",
    "Eski ses paketi: {0}": "Old speech pack: {0}",
    "En doğru yazan; ekran kartıyla hızlı çalışır": "The most accurate; fast with a graphics card",
    "Daha hafif; ekran kartı olmayan bilgisayarlar için": "Lighter; for computers without a graphics card",
    "{0} bilgisayarından silinecek. Emin misin?": "{0} will be deleted from your computer. Are you sure?",
    "kullanılmıyor": "not used",
    "Ses tanıma modeli yüklü değil. Ayarlar → Ses ve Konuşma bölümünden indirebilirsin.":
        "The speech recognition model isn't installed. You can download it in Settings → Voice and Speech.",
    "Ses tanıma için 'pywhispercpp' ve 'sounddevice' paketleri kurulu değil.":
        "Speech recognition needs the 'pywhispercpp' and 'sounddevice' packages.",
    "Ses tanıma modeli bulunamadı: {0}": "Speech recognition model not found: {0}",
    "Mikrofon için 'sounddevice' paketi kurulu değil.": "The microphone needs the 'sounddevice' package.",
    "Dinlemeyi bitir": "Stop listening",
    "Konuşma tanıma": "Speech recognition",
    "Konuşma dili": "Speech language",
    "Yüklü": "Installed",
    "Yüklü değil": "Not installed",
    "Kullanılıyor": "In use",
    "Bunu kullan": "Use this",
    "Ses modelini sil": "Delete speech model",
    "Kuruluyor…": "Installing…",
    "İndiriliyor… %{0}": "Downloading… {0}%",
    "Ses modeli": "Speech model",
    "Ses modeli indirilemedi:\n{0}": "Could not download the speech model:\n{0}",
    "Dosya silinemedi:\n{0}": "Could not delete the file:\n{0}",
    "Arayüz dili": "Interface language",
    "Menüler ve yazılar bu dilde gösterilir": "Menus and texts are shown in this language",
    "Genel": "General",
    "Görünüm": "Appearance",
    "Koyu tema": "Dark theme",
    "Yapay zeka motoru": "AI engine",
    "Motor": "Engine",
    "Sunucu adresi": "Server address",
    "Bağlantı": "Connection",
    "Motorun çalışıp çalışmadığını kontrol et": "Check whether the engine is running",
    "GGUF modeli": "GGUF model",
    "Henüz GGUF model seçilmedi": "No GGUF model selected yet",
    "Henüz model eklenmedi. Aşağıdaki düğmeyle bir .gguf dosyası seç.": "No models added yet. Use the button below to choose a .gguf file.",
    "Bu modele geç": "Switch to this model",
    "Şu an kullanılan model": "Model currently in use",
    "Listeden kaldır (dosya silinmez)": "Remove from list (file is not deleted)",
    "Bir cevapta düşünme dahil yazılabilecek en fazla token; değişince model yeniden yüklenir":
        "Maximum tokens in one reply, thinking included; the model reloads when this changes",
    "Düşünme açık. Kapatmak için tıkla.": "Thinking is on. Click to turn it off.",
    "Düşünme kapalı. Açmak için tıkla.": "Thinking is off. Click to turn it on.",
    "Model hazır.": "The model is ready.",
    "Sürüm": "Version",
    "Sürüm {0}": "Version {0}",
    "Model motoru": "Model engine",
    "Ekran kartı desteği": "Graphics card support",
    "Var": "Yes",
    "Yok": "No",
    "İşletim sistemi": "Operating system",
    "Sistem Bilgileri": "System Information",
    "Destek": "Support",
    "Sürüm Bilgisini Kopyala": "Copy Version Info",
    "Hata Günlüğünü Aç": "Open Error Log",
    "Veri Klasörünü Aç": "Open Data Folder",
    "Hata Günlüğü": "Error Log",
    "Henüz kaydedilmiş bir hata yok.": "No errors have been recorded yet.",
    "Yapay zeka modellerini tamamen kendi bilgisayarında çalıştıran masaüstü sohbet uygulaması. Sohbetlerin bu bilgisayarda kalır.":
        "A desktop chat app that runs AI models entirely on your own computer. Your chats stay on this computer.",
    "llama.cpp, whisper.cpp, Qt (PySide6) ve Lucide Icons ile geliştirildi.": "Built with llama.cpp, whisper.cpp, Qt (PySide6) and Lucide Icons.",
    "Yetersiz Disk Alanı": "Not Enough Disk Space",
    "Bu indirme için {0:.1f} GB gerekiyor, diskte {1:.1f} GB boş yer var.\nYer açıp tekrar dene.":
        "This download needs {0:.1f} GB, but the disk has {1:.1f} GB free.\nFree up some space and try again.",
    "Cevap üretilemedi: {0}": "Could not generate a reply: {0}",
    "Mesajın modele tam sığmadı. Başı ve sonu gönderildi, ortası çıkarıldı.":
        "Your message didn't fully fit. The start and end were sent; the middle was left out.",
    "\n\n[... metnin ortası çok uzun olduğu için çıkarıldı ...]\n\n": "\n\n[... the middle of the text was left out because it is too long ...]\n\n",
    "Henüz model yüklenmedi.": "No model loaded yet.",
    "Bu model düşünme modunu desteklemiyor.": "This model doesn't support thinking.",
    "Modelin Çalışacağı Yer": "Where the Model Runs",
    "Otomatik (önerilen)": "Automatic (recommended)",
    "Sadece ekran kartı": "Graphics card only",
    "Ekran kartı + işlemci": "Graphics card + CPU",
    "Sadece işlemci": "CPU only",
    "Boş belleğe bakıp en uygun yeri uygulama seçer": "The app picks the best place based on free memory",
    "En hızlısı; model karta sığmazsa çok yavaşlar": "Fastest; very slow if the model doesn't fit on the card",
    "Karta sığmayan modeller için; işlemciye kalan kısım RAM kullanır": "For models that don't fit on the card; the CPU part uses RAM",
    "Ekran kartını kullanmaz; en yavaşı ama her bilgisayarda çalışır": "Doesn't use the graphics card; slowest, but works on any computer",
    "Bu kurulum ekran kartını kullanamıyor; model işlemcide çalışır": "This install can't use the graphics card; the model runs on the CPU",
    "Ekran Kartındaki Pay": "Share on Graphics Card",
    "Modelin ne kadarı kartta çalışsın; kalanını işlemci çalıştırır": "How much of the model runs on the card; the CPU runs the rest",
    "Yakında": "Coming soon",
    "Model klasörü": "Model folder",
    "Kaydedildi ✓": "Saved ✓",
    "Kaydedilemedi!": "Could not save!",
    "~{0}'a kadar": "Up to ~{0}",
    "Kod": "Code",
    "Base modeller": "Base models",
    "Ham (base) model: sohbet için eğitilmedi, metni devam ettirir. İnce ayar ve deney için uygundur; sohbet için Instruct sürümünü seç.":
        "Raw (base) model: not trained for chat, it continues text. Good for fine-tuning and experiments; pick the Instruct version to chat.",
    "Akıl yürütme": "Reasoning",
    "Türkçe": "Turkish",
    "Güçlü modeller": "Powerful models",
    "İndirilenler": "Downloaded",
    "Önerilen": "Recommended",
    "En popüler": "Most popular",
    "Boyut: küçükten büyüğe": "Size: small to large",
    "En yeni": "Newest",
    "Boyut: büyükten küçüğe": "Size: large to small",
    "Sırala: {0}": "Sort: {0}",
    "{0} model  ·  {1}": "{0} models  ·  {1}",
    "Henüz hiç model indirmedin. Bir model seçip İndir'e bas.": "You haven't downloaded any models yet. Pick one and press Download.",
    "Türkçe desteği belirtilen model bulunamadı (dil bilgisi yükleniyor olabilir).":
        "No models with listed Turkish support (language data may still be loading).",
    "GPU'da hızlı": "Fast on GPU",
    "Çalışır · yavaş olabilir": "Runs · may be slow",
    "Sınırda": "Borderline",
    "Bilgisayarına büyük": "Too big for your PC",
    "✓ Yüklü": "✓ Installed",
    "PARAMETRE BÜYÜKLÜĞÜ": "PARAMETER SIZE",
    "MARKALAR": "BRANDS",
    "DİLLER": "LANGUAGES",
    "Tümü": "All",
    "32B ve üzeri": "32B and up",
    "Dil bilgisi yükleniyor...": "Loading language data...",
    "Dil bilgisi bulunamadı.": "No language data found.",
    "Daha az göster": "Show less",
    "+{0} daha": "+{0} more",
    "bugün güncellendi": "updated today",
    "1 gün önce güncellendi": "updated 1 day ago",
    "{0} gün önce güncellendi": "updated {0} days ago",
    "{0} ay önce güncellendi": "updated {0} months ago",
    "{0} yıl önce güncellendi": "updated {0} years ago",
    "⬇ {0:,} indirme": "⬇ {0:,} downloads",
    "★ {0:,} beğeni": "★ {0:,} likes",
    "Hugging Face bilgisi yükleniyor...": "Loading Hugging Face info...",
    "Hugging Face bilgisi alınamadı.": "Could not get Hugging Face info.",
    "README yükleniyor...": "Loading README...",
    "README bulunamadı.": "README not found.",
    "README yüklenemedi.": "Could not load README.",
    "Web'de Aç": "Open on Web",
    "●  Bilgisayarında: {0}   ·   önerilen sürüm: {1} ({2:.1f} GB)": "●  On your computer: {0}   ·   recommended version: {1} ({2:.1f} GB)",
    "İndirme Seçenekleri": "Download Options",
    "İndir": "Download",
    "✕ İptal": "✕ Cancel",
    "Bağlanıyor...": "Connecting...",
    "{0} indirildi  ·  %{1}": "{0} downloaded  ·  {1}%",
    "{0} indirildi": "{0} downloaded",
    "Model İndir": "Download Model",
    "{0} — {1} ({2:.1f} GB) indirilecek.\nKonum: {3}\n\nDevam etmek istiyor musun?":
        "{0} — {1} ({2:.1f} GB) will be downloaded.\nLocation: {3}\n\nDo you want to continue?",
    "İndirme Tamamlandı": "Download Complete",
    "{0} başarıyla indirildi!\nYer: {1}": "{0} downloaded successfully!\nLocation: {1}",
    "İndirme Hatası": "Download Error",
    "İndirme iptal edildi.": "Download cancelled.",
    "İndirme yarıda kesildi (eksik dosya). Tekrar dene.": "Download was interrupted (incomplete file). Please try again.",
    "Dosya doğrulanıyor...": "Verifying file...",
    "İndirilen dosyanın boyutu beklenenden farklı. Dosya silindi, tekrar dene.":
        "The downloaded file is not the expected size. It was deleted, please try again.",
    "İndirilen dosya geçerli bir model dosyası değil. Dosya silindi.":
        "The downloaded file is not a valid model file. It was deleted.",
    "İndirilen dosya Hugging Face'teki dosyayla eşleşmiyor (SHA256). Dosya silindi, tekrar dene.":
        "The downloaded file does not match the one on Hugging Face (SHA256). It was deleted, please try again.",

    # Language names (model library language filter)
    "İngilizce": "English", "Almanca": "German", "Fransızca": "French", "İtalyanca": "Italian",
    "Portekizce": "Portuguese", "İspanyolca": "Spanish", "Hintçe": "Hindi", "Tayca": "Thai",
    "Çince": "Chinese", "Japonca": "Japanese", "Korece": "Korean", "Arapça": "Arabic",
    "Rusça": "Russian", "Felemenkçe": "Dutch", "Lehçe": "Polish",
    "Vietnamca": "Vietnamese", "Endonezce": "Indonesian", "İsveççe": "Swedish", "Ukraynaca": "Ukrainian",
    "Çekçe": "Czech", "Yunanca": "Greek", "Farsça": "Persian", "İbranice": "Hebrew",
    "Rumence": "Romanian", "Çok Dilli": "Multilingual",
}


def L(text: str) -> str:
    """Translates UI text written in Turkish into the current UI language."""
    if LANGUAGES.get(current_lang_name, {}).get("code") == "en":
        return _EN_TEXT.get(text, text)
    return text


# Raw error text → a sentence a user understands. The first matching row wins.
_FRIENDLY_ERRORS = (
    (("winerror 112", "no space left", "errno 28", "disk full", "not enough space"),
     "Diskte yeterli boş yer yok. Biraz yer açıp tekrar dene."),
    (("failed to create llama_context", "outofdevicememory", "out of memory", "cudaerrormemoryallocation",
      "memoryerror", "bad_alloc", "unable to allocate", "failed to allocate"),
     "Model belleğe sığmadı. Daha küçük bir model seç ya da Ayarlar → Model Ayarları'nda Max Token değerini düşür."),
    (("failed to load model", "unknown model architecture", "invalid magic", "not a gguf", "invalid gguf"),
     "Model dosyası açılamadı. Dosya bozuk ya da bu sürümün desteklemediği bir model olabilir."),
    (("exceed context window", "context window"),
     "Sohbet, modelin aynı anda okuyabileceği sınırı aştı. Yeni bir sohbet aç ya da Max Token değerini artır."),
    (("11434",),
     "Ollama'ya bağlanılamadı. Ollama'nın açık olduğundan emin ol."),
    (("timed out", "timeout", "10060"),
     "Sunucu zamanında cevap vermedi. Biraz sonra tekrar dene."),
    (("getaddrinfo", "11001", "11002", "11004", "name or service not known", "nodename nor servname",
      "network is unreachable", "10051", "10065", "no route to host", "urlopen error"),
     "İnternet bağlantısı yok ya da sunucuya ulaşılamıyor. Bağlantını kontrol edip tekrar dene."),
    (("connection refused", "10061", "actively refused"),
     "Sunucu bağlantıyı kabul etmedi. Biraz sonra tekrar dene."),
    (("connection reset", "10054", "remote end closed", "incompleteread", "connection aborted", "10053"),
     "Bağlantı yarıda kesildi. Tekrar dene; indirmeler kaldığı yerden devam eder."),
    (("certificate", "ssl"),
     "Güvenli bağlantı kurulamadı. Bilgisayarının saatini ve internet bağlantını kontrol et."),
    (("http error 404", " 404"),
     "Dosya sunucuda bulunamadı. Kaldırılmış ya da adı değişmiş olabilir."),
    (("http error 401", "http error 403", " 401", " 403"),
     "Bu dosyaya erişim izni yok. Bazı modeller Hugging Face'te giriş ya da onay istiyor."),
    (("http error 429", " 429"),
     "Sunucu şu an çok fazla istek alıyor. Birkaç dakika sonra tekrar dene."),
    (("http error 5", " 500", " 502", " 503", " 504"),
     "Sunucu şu an hata veriyor. Biraz sonra tekrar dene."),
    (("winerror 32", "being used by another process", "başka bir işlem"),
     "Dosya başka bir program tarafından kullanılıyor. O programı kapatıp tekrar dene."),
    (("permission denied", "winerror 5]", "access is denied", "erişim engellendi", "errno 13"),
     "Bu dosyaya erişim izni yok. Klasör salt okunur olabilir ya da dosya başka bir yerde açık olabilir."),
    (("no such file", "winerror 2]", "winerror 3]", "filenotfounderror", "cannot find the", "bulamıyor"),
     "Dosya bulunamadı. Taşınmış ya da silinmiş olabilir."),
    (("badzipfile", "not a zip file", "bad crc"),
     "İndirilen arşiv bozuk. Tekrar indirmeyi dene."),
    (("portaudio", "-9996", "-9997", "-9998", "invalid device", "no default input", "invalid input device"),
     "Mikrofon bulunamadı ya da kullanılamıyor. Mikrofonun bağlı olduğundan ve Windows'ta izin verildiğinden emin ol."),
    (("jsondecodeerror", "expecting value", "unicodedecodeerror"),
     "Dosya okunamadı, içeriği bozuk olabilir."),
)
# Words that show a message came from Python or a library rather than from DeskLLM itself
_TECHNICAL_MARKS = ("error", "exception", "errno", "[win", "traceback", "0x", "::", "_")


def _friendly_error(raw):
    """A sentence for the user; DeskLLM's own messages pass through unchanged."""
    text = str(raw or "").strip()
    low = " " + text.lower()
    for marks, message in _FRIENDLY_ERRORS:
        if any(m in low for m in marks):
            return L(message)
    if text and not any(m in low for m in _TECHNICAL_MARKS):
        return text
    return L("Beklenmeyen bir hata oldu. Ayrıntılar hata kaydına yazıldı.")


def _log_error(where, raw):
    """Keeps the technical text for bug reports (Settings → About → Error Log)."""
    try:
        os.makedirs(CHATS_DIR, exist_ok=True)
        with open(os.path.join(CHATS_DIR, "_error_log.txt"), "a", encoding="utf-8") as f:
            f.write(f"\n=== {datetime.now().isoformat()} | {where} ===\n{raw}\n")
    except OSError:
        pass


_THINK_TAGS =(("<think>", "</think>"), ("[THINK]", "[/THINK]"), ("<|channel>thought", "<channel|>"))


def _split_thinking(raw, prefilled=False):
    """Splits raw model output into (thinking, answer, thinking_in_progress).
    prefilled: the chat template writes the opening tag (Qwen3.5, DeepSeek R1 …); only the
    closing tag appears in the output, and everything before it is thinking."""
    for opener, closer in _THINK_TAGS:
        start, end = raw.find(opener), raw.find(closer)
        if end >= 0 and (start < 0 or start < end):
            begin = start + len(opener) if start >= 0 else 0
            before = raw[:start] if start > 0 else ""
            return raw[begin:end].strip(), before + raw[end + len(closer):], False
        if start >= 0:
            return raw[start + len(opener):].strip(), raw[:start], True
    if prefilled:
        return raw.strip(), "", True
    return "", raw, False


def _extract_saved_thinking(entry):
    """Separates thinking text mixed into the answer in old saved chats."""
    if (isinstance(entry, dict) and entry.get("type", "text") == "text"
            and entry.get("role") == "assistant" and not entry.get("thinking")):
        thinking, answer, active = _split_thinking(entry.get("content", ""))
        if thinking and not active:
            entry["content"] = answer.strip()
            entry["thinking"] = thinking
    return entry


def _ensure_history_entry(entry_or_role, text=None, sender=None, tokens=None, duration=None,
                           attachment_name=None, display_content=None):
    if isinstance(entry_or_role, dict):
        entry = dict(entry_or_role)
        entry_type = entry.get("type", "text")
        if entry_type == "image":
            entry.setdefault("role", "assistant")
            entry.setdefault("sender", sender or ("user" if entry.get("role") == "user" else "ai"))
            entry.setdefault("prompt", "")
            entry.setdefault("image_path", "")
            entry.setdefault("engine", "")
            entry.setdefault("model", "")
            entry.setdefault("status_text", "")
            return entry
        role = entry.get("role") or ("user" if entry.get("sender") == "user" else "assistant")
        return {
            "type": "text",
            "role": role,
            "content": entry.get("content", entry.get("text", "")),
            "sender": entry.get("sender", sender or ("user" if role == "user" else "ai")),
            "tokens": entry.get("tokens", tokens),
            "duration": entry.get("duration", duration),
            "attachment_name": entry.get("attachment_name", attachment_name),
            "display_content": entry.get("display_content", display_content),
            **{k: entry[k] for k in ("images", "sources", "thinking", "thinking_seconds", "notice") if entry.get(k)},
        }
    if isinstance(entry_or_role, (list, tuple)) and len(entry_or_role) >= 2:
        role, content = entry_or_role[0], entry_or_role[1]
        return {
            "type": "text",
            "role": role,
            "content": content or "",
            "sender": sender or ("user" if role == "user" else "ai"),
            "tokens": tokens,
            "duration": duration,
            "attachment_name": attachment_name,
            "display_content": display_content,
        }
    role = entry_or_role
    return {
        "type": "text",
        "role": role,
        "content": text or "",
        "sender": sender or ("user" if role == "user" else "ai"),
        "tokens": tokens,
        "duration": duration,
        "attachment_name": attachment_name,
        "display_content": display_content,
    }


def _history_role(entry):
    if isinstance(entry, dict):
        return entry.get("role", "assistant")
    return entry[0]


def _history_type(entry):
    if isinstance(entry, dict):
        return entry.get("type", "text")
    return "text"


def _history_content(entry):
    if isinstance(entry, dict):
        if entry.get("type") == "image":
            return entry.get("prompt", "")
        return entry.get("content", "")
    return entry[1]


def _history_sender(entry):
    if isinstance(entry, dict):
        return entry.get("sender", "user" if entry.get("role") == "user" else "ai")
    return "user" if entry[0] == "user" else "ai"


def _history_tokens(entry):
    if isinstance(entry, dict):
        return entry.get("tokens")
    return None


def _history_duration(entry):
    if isinstance(entry, dict):
        return entry.get("duration")
    return None


def _history_to_serializable(chat_history):
    return [_ensure_history_entry(entry) for entry in chat_history]


WELCOME_CONTENT = {
    "tr": {
        "normal": [
            "Bugün ne üzerine çalışalım?",
            "Aklındaki fikri birlikte netleştirelim.",
            "Hazırsan başlayalım, neye ihtiyacın var?",
            "Bir soru, görev ya da dosya bırak; beraber ilerleyelim.",
            "Bugünkü ilk mesajın ne olsun?",
        ],
        "code": [
            "Hangi kodu birlikte yazalım?",
            "Bugün hangi hatayı çözüyoruz?",
            "Bir dosya ya da gereksinim bırak, birlikte kuralım.",
            "Kod tarafında seni nerede hızlandıralım?",
        ],
    },
    "en": {
        "normal": [
            "What should we build today?",
            "What do you want to work through first?",
            "Share an idea, task, or file and let's get moving.",
            "What is the first thing you want help with?",
            "Ready when you are. Where should we start?",
        ],
        "code": [
            "What code should we tackle today?",
            "Which bug are we fixing first?",
            "Drop in a file or requirement and let's build it.",
            "Where can I speed up the coding work for you?",
        ],
    },
}

# ===================== BACKEND ENGINE =====================


def _call_ollama(messages: list, model: str, base_url: str,
                 temperature: float, max_tokens: int) -> str:
    """Chat completion through the Ollama REST API."""
    url = base_url.rstrip("/") + "/api/chat"
    payload = json.dumps({
        "model": model,
        "messages": messages,
        "stream": False,
        "options": {"temperature": temperature, "num_predict": max_tokens}
    }).encode()
    req = urllib.request.Request(url, data=payload,
                                  headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:     # a long answer can take minutes on a slow computer
        data = json.loads(r.read())
    return data.get("message", {}).get("content", "").strip()


def _write_json(path, data):
    """Writes to a temporary file first; closing mid-write does not damage the existing file."""
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    for attempt in range(5):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:     # OneDrive or an antivirus may be holding the file for a moment
            if attempt == 4:
                raise
            time.sleep(0.1)


def build_messages_for_api(chat_history: list) -> list:
    msgs = []
    for entry in chat_history:
        if _history_type(entry) != "text":
            continue
        role = _history_role(entry)
        api_role = "user" if role == "user" else "assistant"
        msgs.append({"role": api_role, "content": _history_content(entry)})
    return msgs


# ===================== THREADS =====================

def _audio_level(raw: bytes) -> float:
    """Level of a 16-bit mono audio chunk, 0..1 (speech is ~0.3-0.8)."""
    import array
    samples = array.array("h")
    samples.frombytes(raw)
    if not samples:
        return 0.0
    rms = (sum(x * x for x in samples) / len(samples)) ** 0.5
    return min(1.0, (rms / 32768.0) * 8.0) ** 0.6


class MicLevelThread(QThread):
    """Microphone test in Settings: listens for a few seconds and emits only the sound level."""
    level = Signal(float)
    error = Signal(str)

    def __init__(self, device=None, seconds=8):
        super().__init__()
        self.device = device
        self.seconds = seconds
        self._stop = False

    def stop(self):
        self._stop = True

    def run(self):
        try:
            if sd is None:
                raise RuntimeError(L("Mikrofon için 'sounddevice' paketi kurulu değil."))
            start = time.time()
            with sd.RawInputStream(samplerate=16000, blocksize=1600, dtype="int16",
                                   channels=1, device=self.device) as stream:
                while not self._stop and time.time() - start < self.seconds:
                    data, _ = stream.read(1600)
                    self.level.emit(_audio_level(bytes(data)))
            self.level.emit(0.0)
        except Exception as e:
            self.error.emit(str(e))


# Loaded speech model, so it is not reread from disk on every mic press
_WHISPER_CACHE = {}
_WHISPER_LOCK = threading.Lock()   # one load at a time, and nobody uses a model that is still warming up
# Whisper looks at 30 s of sound at a time; half of that window is twice as fast and longer recordings are
# still read to the end in steps. It must never change between runs: whisper.cpp then garbles the next result
# (it came out half translated to English).
_WHISPER_AUDIO_CTX = 768

# What Whisper sometimes writes for silence or noise: subtitle credits it saw while training
_WHISPER_JUNK = {
    "altyazı m.k.", "altyazı m.k", "altyazı: m.k.", "izlediğiniz için teşekkür ederim.",
    "izlediğiniz için teşekkürler.", "thanks for watching!", "thank you for watching.",
    "subtitles by the amara.org community",
}


def _whisper_model(path):
    with _WHISPER_LOCK:
        model = _WHISPER_CACHE.get(path)
        if model is None:
            import numpy as np
            from pywhispercpp.model import Model
            _WHISPER_CACHE.clear()
            model = Model(
                path, n_threads=max(1, min(8, (os.cpu_count() or 4) - 2)),
                # The packaged app has no console (sys.stderr is None): the library must not touch it then
                redirect_whispercpp_logs_to=None if sys.stderr is not None else False,
                print_progress=False, print_realtime=False, print_timestamps=False, no_context=True,
            )
            # The first run on a graphics card prepares its programs (up to ~10 s once per driver, then the
            # driver keeps them); a second of silence does it here, while the user is still speaking
            model.transcribe(np.zeros(16000, dtype=np.float32), language="auto", audio_ctx=_WHISPER_AUDIO_CTX)
            _WHISPER_CACHE[path] = model
        return model


def _clean_transcript(text):
    """Removes notes such as [Müzik] or (gülüşmeler) and the subtitle credits Whisper invents for silence."""
    text = re.sub(r"\[[^\]]*\]|\([^)]*\)|\*[^*]*\*", " ", text)
    text = re.sub(r"[\u02b0-\u02ff\u1d00-\u1dbf]", "", text)   # phonetic marks it writes for plain noise
    text = re.sub(r"\s+", " ", text).strip()
    return "" if text.lower() in _WHISPER_JUNK else text


class _SpeechGate:
    """Decides from the sound level of 0.1 s blocks when someone started speaking and when they stopped.
    The room's own noise is learned from the quietest blocks, so a fan or a loud mic does not keep it listening."""
    MIN_LEVEL = 120.0   # RMS of 16-bit samples; quieter than this is never speech

    def __init__(self, end_silence=1.2, block_seconds=0.1):
        self.end_blocks = int(round(end_silence / block_seconds))
        self.levels = []
        self.started = False
        self.first = None   # first block of speech
        self.last = None    # last block of speech

    def feed(self, rms):
        """Takes one block's level; True once speech has started and then stayed quiet long enough."""
        self.levels.append(rms)
        ordered = sorted(self.levels)
        floor = ordered[len(ordered) // 10]
        threshold = max(floor * 3.0, self.MIN_LEVEL)
        i = len(self.levels) - 1
        loud = rms > threshold
        if not self.started:
            # Two loud blocks in a row: a click or a knock on the desk is shorter than that
            if loud and i > 0 and self.levels[i - 1] > threshold:
                self.started = True
                self.first = i - 1
                self.last = i
            return False
        if loud:
            self.last = i
        return i - self.last >= self.end_blocks


class MicThread(QThread):
    """Listens until the speaker stops (or the mic is pressed again), then writes it down with whisper.cpp,
    fully on this computer."""
    text_ready = Signal(str)
    error = Signal(str)
    level = Signal(float)       # 0..1 — drives the listening effect from the voice level
    transcribing = Signal()     # listening is over, the speech is being written down
    BLOCK = 1600                # 0.1 s at 16 kHz
    MAX_SECONDS = 30            # do not listen forever
    WAIT_SECONDS = 8            # nobody started speaking: give up
    END_SILENCE = 1.2           # this much quiet after speech ends listening

    def __init__(self, model_path, device=None, language="auto"):
        super().__init__()
        self.model_path = model_path
        self.device = device
        self.language = language
        self.heard = False      # False: the mic picked up no speech at all
        self._stop = False

    def stop(self):
        """Stops listening; whatever was said so far is written down."""
        self._stop = True

    def run(self):
        try:
            if not HAS_WHISPER:
                raise RuntimeError(L("Ses tanıma için 'pywhispercpp' ve 'sounddevice' paketleri kurulu değil."))
            if not os.path.isfile(self.model_path):
                raise RuntimeError(L("Ses tanıma modeli bulunamadı: {0}").format(self.model_path))
            import numpy as np
            # The model loads while the user speaks: listening starts at once and the text comes sooner
            loaded = {}

            def _load():
                try:
                    loaded["model"] = _whisper_model(self.model_path)
                except Exception as e:
                    loaded["error"] = e

            loader = threading.Thread(target=_load, daemon=True)
            loader.start()
            gate = _SpeechGate(self.END_SILENCE, self.BLOCK / 16000)
            blocks = []
            with sd.RawInputStream(samplerate=16000, blocksize=self.BLOCK, dtype="int16",
                                   channels=1, device=self.device) as stream:
                while not self._stop and len(blocks) < self.MAX_SECONDS * 10:
                    data, _ = stream.read(self.BLOCK)
                    chunk = np.frombuffer(bytes(data), dtype=np.int16)
                    blocks.append(chunk)
                    rms = float(np.sqrt(np.mean(chunk.astype(np.float32) ** 2))) if chunk.size else 0.0
                    self.level.emit(min(1.0, (rms / 32768.0) * 8.0) ** 0.6)
                    if gate.feed(rms):
                        break
                    if not gate.started and len(blocks) >= self.WAIT_SECONDS * 10:
                        break
            self.level.emit(0.0)
            # Pressed again before the gate heard two loud blocks: still try what was recorded
            self.heard = gate.started or (self._stop and len(blocks) >= 5)
            if not self.heard:
                self.text_ready.emit("")
                return
            self.transcribing.emit()
            # The silence before speech is dropped; the end is kept whole, a soft last word may sit below the gate
            first = max(0, (gate.first or 0) - 5)
            audio = np.concatenate(blocks[first:]).astype(np.float32) / 32768.0
            loader.join()
            if "error" in loaded:
                raise loaded["error"]
            model = loaded["model"]
            segments = model.transcribe(audio, language=self.language or "auto", audio_ctx=_WHISPER_AUDIO_CTX)
            self.text_ready.emit(_clean_transcript(" ".join(s.text.strip() for s in segments)))
        except Exception as e:
            self.level.emit(0.0)
            self.error.emit(str(e))


class AIStreamingThread(QThread):
    """GGUF streaming thread — uses the model's own template through create_chat_completion."""
    token_ready = Signal(str)
    done        = Signal()    # not "finished": QThread's own finished() would call the slot twice

    MAX_CONTINUES = 3       # how many times an answer that hit the limit is continued at most
    TAIL_CHARS = 6000       # the last part handed back to the model when continuing (about 2K tokens)

    def __init__(self, messages: list, max_tokens: int = None, chat_handler=None, formatter=None, prefilled=False):
        super().__init__()
        self.messages = messages   # [{"role": "user/assistant/system", "content": "..." or a list of parts}]
        self.formatter = formatter  # chat template for continuing; None in chats with images
        self.prefilled = prefilled  # the template opens thinking by itself (Qwen3.5, DeepSeek R1 …)
        self.max_tokens = max_tokens if max_tokens is not None else AI_MAX_TOKENS
        self.chat_handler = chat_handler   # the vision module (MTMD) if there is an image, otherwise the model's own template
        self.finish_reason = None          # "stop" | "length"
        self.error = None
        self._stop_requested = False

    def request_stop(self):
        self._stop_requested = True

    def _carry_on(self, raw):
        """Continues generation that hit the limit from where it stopped. If it stopped while thinking,
        thinking is closed and the answer starts; if it stopped while answering, the answer goes on. The
        model gets the request plus the end of what it wrote: older parts drop out of the context, which
        frees room for the answer again."""
        rounds = 0
        while (self.formatter is not None and self.finish_reason == "length"
               and not self._stop_requested and rounds < self.MAX_CONTINUES):
            rounds += 1
            prompt = self.formatter(messages=self.messages)
            base = prompt.prompt.rstrip(" ") if prompt.prompt.rstrip().endswith(tuple(t[0] for t in _THINK_TAGS)) else prompt.prompt
            thinking, answer, active = _split_thinking(raw, self.prefilled)
            opened = next(((o, c) for o, c in _THINK_TAGS if base.rstrip().endswith(o)), None)
            if active:
                opener, closer = opened or next(((o, c) for o, c in _THINK_TAGS if o in raw), _THINK_TAGS[0])
                closing = f"\n{closer}\n\n"
                head = "" if opened else opener
                text = f"{base}{head}{thinking[-self.TAIL_CHARS:]}{closing}"
                raw += closing
                self.token_ready.emit(closing)
            else:
                closing = f"\n{opened[1]}\n\n" if opened else ""
                text = f"{base}{closing}{answer[-self.TAIL_CHARS:]}"
            tokens = llm.tokenize(text.encode("utf-8"), add_bos=False, special=True)
            room = llm.n_ctx() - len(tokens) - 64
            if room < 64:
                break
            self.finish_reason = None
            for out in llm.create_completion(prompt=tokens, max_tokens=min(AI_MAX_TOKENS, room),
                                             temperature=AI_TEMPERATURE, top_p=0.9, repeat_penalty=1.1,
                                             stream=True, stop=prompt.stop, stopping_criteria=prompt.stopping_criteria):
                if self._stop_requested:
                    return
                self.finish_reason = out["choices"][0].get("finish_reason") or self.finish_reason
                chunk = out["choices"][0].get("text", "")
                if chunk:
                    raw += chunk
                    self.token_ready.emit(chunk)
        if rounds and _split_thinking(raw, self.prefilled)[1].count("```") % 2:
            self.token_ready.emit("\n```\n")      # close a code block left open when the parts are joined

    def run(self):
        previous_handler = llm.chat_handler
        if self.chat_handler is not None:
            llm.chat_handler = self.chat_handler
        try:
            if self.chat_handler is not None and not getattr(self.chat_handler, "_deskllm_warmed", False):
                # llama-cpp's vision code fails to deliver the FIRST image after the module opens
                # (the model says "no image"); warming up once with a small blank image fixes the later ones.
                for _ in llm.create_chat_completion(
                        messages=[{"role": "user", "content": [
                            {"type": "image_url", "image_url": {"url": _warmup_image_url()}},
                            {"type": "text", "text": "."}]}],
                        max_tokens=1, stream=True):
                    pass
                self.chat_handler._deskllm_warmed = True
            raw = ""
            for out in llm.create_chat_completion(
                messages=self.messages,
                max_tokens=self.max_tokens,
                temperature=AI_TEMPERATURE,
                top_p=0.9,
                repeat_penalty=1.1,
                stream=True,
            ):
                if self._stop_requested:
                    break
                self.finish_reason = out["choices"][0].get("finish_reason") or self.finish_reason
                delta = out["choices"][0].get("delta", {})
                text  = delta.get("content", "")
                if text:
                    raw += text
                    self.token_ready.emit(text)
            self._carry_on(raw)
        except Exception as e:
            self.error = str(e)
        finally:
            llm.chat_handler = previous_handler
        self.done.emit()


class APICallThread(QThread):
    """Thread for the local Ollama server."""
    result_ready = Signal(str)
    error_ready  = Signal(str)

    def __init__(self, backend_name: str, messages: list, model: str,
                 base_url: str, temperature: float, max_tokens: int):
        super().__init__()
        self.backend_name = backend_name
        self.messages     = messages
        self.model        = model
        self.base_url     = base_url
        self.temperature  = temperature
        self.max_tokens   = max_tokens

    def run(self):
        try:
            bid = BACKENDS[self.backend_name]["id"]
            if bid == "ollama":
                result = _call_ollama(self.messages, self.model, self.base_url,
                                      self.temperature, self.max_tokens)
            else:
                result = "Bilinmeyen backend."
            self.result_ready.emit(result)
        except Exception as e:
            self.error_ready.emit(f"{type(e).__name__}: {e}")


def _physical_cores():
    """Physical core count; Hyper-Threading threads do not speed up llama.cpp."""
    cores = None
    if HAS_PSUTIL:
        try:
            cores = psutil.cpu_count(logical=False)
        except Exception:
            pass
    return cores or max(1, (os.cpu_count() or 2) // 2)


def _gpu_offload_available():
    """Whether the installed llama.cpp can run the model on the graphics card (CUDA, Vulkan…)."""
    if not HAS_LLAMA_CPP:
        return False
    try:
        import llama_cpp
        return bool(llama_cpp.llama_supports_gpu_offload())
    except Exception:
        return False


def _gpu_free_gb():
    """Free VRAM on an NVIDIA card (GB); cannot be measured on other brands (None)."""
    if HAS_PYNVML:
        try:
            handle = pynvml.nvmlDeviceGetHandleByIndex(0)
            return pynvml.nvmlDeviceGetMemoryInfo(handle).free / (1024 ** 3)
        except Exception:
            pass
    return None


def _context_size(path):
    """Fits an answer of Max Token size plus chat history, without passing the model's own limit."""
    wanted = AI_MAX_TOKENS + HISTORY_ROOM
    limit = _gguf_number(path, ".context_length")
    return min(wanted, limit) if limit else wanted


def _load_setup(path):
    """Settings fixed when the model opens; if they change the model must be reopened."""
    return _context_size(path), GPU_MODE, GPU_SHARE if GPU_MODE == "split" else None


def _context_extra_gb(model_gb):
    """Extra memory for context above 8K (from Qwen 9B and Gemma 4 E4B measurements)."""
    return model_gb * 0.045 * max(0.0, (AI_MAX_TOKENS + HISTORY_ROOM) / 8192 - 1)


def _gguf_number(path, suffix):
    """Reads the numeric value whose name ends with suffix from the GGUF header; None if unreadable."""
    scalar = {0: "B", 1: "b", 2: "H", 3: "h", 4: "I", 5: "i", 6: "f", 7: "?", 10: "Q", 11: "q", 12: "d"}

    def read(f, fmt):
        return struct.unpack("<" + fmt, f.read(struct.calcsize("<" + fmt)))[0]

    def skip(f, kind):
        if kind == 8:               # text
            f.seek(read(f, "Q"), 1)
        elif kind == 9:             # array
            item, count = read(f, "I"), read(f, "Q")
            if item in (8, 9):
                for _ in range(count):
                    skip(f, item)
            else:
                f.seek(count * struct.calcsize("<" + scalar[item]), 1)
        else:
            f.seek(struct.calcsize("<" + scalar[kind]), 1)

    try:
        with open(path, "rb") as f:
            if f.read(4) != b"GGUF":
                return None
            read(f, "I"), read(f, "Q")      # version, tensor count
            for _ in range(read(f, "Q")):
                key = f.read(read(f, "Q")).decode("utf-8", "ignore")
                kind = read(f, "I")
                if key.endswith(suffix):
                    return int(read(f, scalar[kind]))
                skip(f, kind)
    except Exception:
        pass
    return None


def _cuda_trial_begin():
    """A crash before the engine's first answer sends the next run to Vulkan."""
    if not CUDA_ACTIVE or os.path.exists(CUDA_PROVEN):
        return
    try:
        os.makedirs(CHATS_DIR, exist_ok=True)
        open(CUDA_TRIAL, "w").close()
    except OSError:
        pass


def _cuda_trial_end(proven=False):
    if not CUDA_ACTIVE:
        return
    try:
        if proven:
            open(CUDA_PROVEN, "w").close()
        if os.path.exists(CUDA_TRIAL):
            os.remove(CUDA_TRIAL)
    except OSError:
        pass


def _layer_steps(start):
    """Falling layer counts: a failed try costs seconds, ending up on the CPU costs far more."""
    return list(range(start, 0, -max(1, start // 6)))[:6]


def _gpu_layer_plan(path):
    """GPU layer counts to try, fastest to safest: -1 all, 0 CPU only."""
    if GPU_MODE == "cpu" or not _gpu_offload_available():
        return [0]
    layers = _gguf_number(path, ".block_count") or 0
    free = _gpu_free_gb()
    if GPU_MODE == "gpu":
        plan = [-1] + _layer_steps(layers * 5 // 6)
    elif GPU_MODE == "split":
        plan = _layer_steps(max(1, layers * GPU_SHARE // 100))
    elif free is None:              # Non-NVIDIA card: free memory is unknown, found by trying
        plan = [-1] + _layer_steps(layers * 5 // 6)
    else:
        size = os.path.getsize(path) / (1024 ** 3)
        need = size * 1.05 + 0.1 + _context_extra_gb(size)
        if free - 0.2 >= need:
            plan = [-1] + _layer_steps(layers * 5 // 6)
        else:
            # On Windows a VRAM overflow raises no error, it runs 20x slower; so pick what fits up front.
            # Partial loading uses about 1.2 GB more regardless of the layers.
            share = (free - 1.2) / need
            plan = _layer_steps(int(layers * share)) if share >= 0.15 else []
    return plan + [0]


def _device_label(model):
    """Short text saying where the model is running."""
    layers = getattr(model, "deskllm_gpu_layers", None)
    if layers is None:
        return ""
    if layers == 0:
        return L("İşlemci")
    if layers < 0:
        return L("Ekran kartı")
    return L("Ekran kartı + işlemci ({0} katman)").format(layers)


class ModelLoadThread(QThread):
    finished = Signal(object)
    error    = Signal(str)
    def __init__(self, model_path):
        super().__init__()
        self.model_path = model_path
        self.setup = _load_setup(model_path)
        self.n_ctx = self.setup[0]

    def _open(self, gpu_layers):
        size_gb = os.path.getsize(self.model_path) / (1024 ** 3)
        # The memory lock only helps with plenty of RAM; on a tight machine it chokes the system
        roomy = HAS_PSUTIL and psutil.virtual_memory().available / (1024 ** 3) > size_gb * 1.5
        args = dict(model_path=self.model_path, n_ctx=self.n_ctx, n_threads=_physical_cores(),
                    n_gpu_layers=gpu_layers, use_mlock=bool(roomy), low_vram=False, verbose=False)
        try:
            return Llama(flash_attn=True, **args)
        except TypeError:
            # Old llama-cpp-python versions have no flash_attn parameter
            return Llama(**args)

    def run(self):
        gc.collect()        # free the previous model so free VRAM is measured correctly
        _cuda_trial_begin()
        failure = ""
        for gpu_layers in _gpu_layer_plan(self.model_path):
            try:
                new_llm = self._open(gpu_layers)
            except Exception as e:
                # Only the text is kept: the exception holds the half-open model and its VRAM
                failure = f"{type(e).__name__}: {e}"
            else:
                new_llm.deskllm_gpu_layers = gpu_layers
                new_llm.deskllm_setup = self.setup
                self.finished.emit(new_llm)
                return
            gc.collect()
        self.error.emit(failure)


def _safe_chat_title(text):
    """A chat title that is also a valid Windows file name. Apostrophes stay ("Rust'ı", "İstanbul'a"):
    dropping them reads like a spelling mistake in Turkish."""
    keep = " _-'’,()&+!"
    return "".join(c for c in text if c.isalnum() or c in keep).strip()[:80].strip()


UPDATE_REPO = "DeskLLM/DeskLLM"
UPDATE_RELEASES_URL = f"https://github.com/{UPDATE_REPO}/releases"


def _version_key(text):
    """'v0.9.1-beta.2', '0.9.0 Beta', 'v1.0' → a comparable tuple; a final release is newer than its betas."""
    m = re.search(r"(\d+)(?:\.(\d+))?(?:\.(\d+))?(.*)", text or "")
    if not m:
        return None
    nums = tuple(int(g or 0) for g in m.groups()[:3])
    pre = re.search(r"(alpha|beta|pre|rc)\D*(\d*)", m.group(4).lower())
    if pre:
        return nums + ({"alpha": 0, "beta": 1, "pre": 1, "rc": 2}[pre.group(1)], int(pre.group(2) or 0))
    return nums + (3, 0)


class UpdateCheckThread(QObject):
    """Asks GitHub for the newest release. Nothing about the computer is sent; offline it stays silent.
    A daemon thread rather than a QThread: closing the app mid-request must not abort it."""
    found = Signal(str, str)    # version, release page
    done = Signal(bool)         # True when GitHub answered (newer version or not)

    def __init__(self):
        super().__init__()
        self._worker = None

    def start(self):
        self._worker = threading.Thread(target=self._safe_run, daemon=True)
        self._worker.start()

    def isRunning(self):
        return self._worker is not None and self._worker.is_alive()

    def _safe_run(self):
        try:
            self.run()
        except RuntimeError:
            pass        # the window was already gone

    def run(self):
        try:
            req = urllib.request.Request(f"https://api.github.com/repos/{UPDATE_REPO}/releases?per_page=20",
                                         headers={"Accept": "application/vnd.github+json", "User-Agent": "DeskLLM"})
            with urllib.request.urlopen(req, timeout=10) as r:
                releases = json.loads(r.read())
            current = _version_key(APP_VERSION)
            best = None
            for rel in releases if isinstance(releases, list) else []:
                if rel.get("draft"):
                    continue
                if current and current[3] == 3 and rel.get("prerelease"):
                    continue        # someone on a final release is not offered betas
                key = _version_key(rel.get("tag_name") or rel.get("name") or "")
                if key and (best is None or key > best[0]):
                    best = (key, rel)
            if best and current and best[0] > current:
                rel = best[1]
                self.found.emit((rel.get("tag_name") or rel.get("name") or "").lstrip("vV"),
                                rel.get("html_url") or UPDATE_RELEASES_URL)
            self.done.emit(True)
        except Exception:
            self.done.emit(False)


class _PyWorker(QObject):
    """run() on a plain Python thread; its signals still reach the UI thread queued.
    For short jobs started one after another: with PySide6, creating a QThread while another
    one is finishing crashed the app now and then (the model library starts hundreds of them)."""

    def start(self):
        self._worker = threading.Thread(target=self._safe_run, daemon=True)
        self._worker.start()

    def isRunning(self):
        worker = getattr(self, "_worker", None)
        return worker is not None and worker.is_alive()

    def _safe_run(self):
        try:
            self.run()
        except RuntimeError:
            pass    # the object was deleted while the app was closing


class HfModelInfoThread(_PyWorker):
    """Fetches a Hugging Face repo's real download count, likes and update date
    from the public HF API."""
    finished = Signal(str, dict)
    error    = Signal(str, str)

    def __init__(self, repo_id: str):
        super().__init__()
        self.repo_id = repo_id

    def run(self):
        try:
            url = f"https://huggingface.co/api/models/{self.repo_id}"
            req = urllib.request.Request(url, headers={"Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=10) as r:
                data = json.loads(r.read())
            card_lang = (data.get("cardData") or {}).get("language")
            base = (data.get("cardData") or {}).get("base_model")
            if not card_lang and base:
                # GGUF cards rarely carry the language list; look at the original model's card
                base = base[0] if isinstance(base, list) else base
                try:
                    breq = urllib.request.Request(f"https://huggingface.co/api/models/{base}",
                                                  headers={"Accept": "application/json"})
                    with urllib.request.urlopen(breq, timeout=10) as r:
                        card_lang = (json.loads(r.read()).get("cardData") or {}).get("language")
                except Exception:
                    pass
            if isinstance(card_lang, list):
                languages = [str(l).lower() for l in card_lang]
            elif isinstance(card_lang, str):
                languages = [card_lang.lower()]
            else:
                languages = []
            info = {
                "downloads": data.get("downloads", 0),
                "likes": data.get("likes", 0),
                "lastModified": data.get("lastModified", ""),
                "tags": data.get("tags", []) or [],
                "pipeline_tag": data.get("pipeline_tag", "") or "",
                "library_name": data.get("library_name", "") or "",
                "languages": languages,
            }
            self.finished.emit(self.repo_id, info)
        except Exception as e:
            self.error.emit(self.repo_id, str(e))


class HfReadmeThread(_PyWorker):
    """Fetches a Hugging Face repo's README.md as raw text."""
    finished = Signal(str, str)
    error    = Signal(str, str)

    def __init__(self, repo_id: str):
        super().__init__()
        self.repo_id = repo_id

    def run(self):
        try:
            url = f"https://huggingface.co/{self.repo_id}/raw/main/README.md"
            req = urllib.request.Request(url, headers={"Accept": "text/plain"})
            with urllib.request.urlopen(req, timeout=10) as r:
                text = r.read().decode("utf-8", errors="replace")
            self.finished.emit(self.repo_id, text)
        except Exception as e:
            self.error.emit(self.repo_id, str(e))


def _fmt_bytes(n, gb_digits=2):
    """Formats a size in decimal units, like Hugging Face and the model catalog (1 GB = 1000³ bytes)."""
    if n >= 1000 ** 3:
        return f"{n / 1000 ** 3:.{gb_digits}f} GB"
    return f"{n / 1000 ** 2:.0f} MB"


def _fmt_progress(done, total):
    """'1.20 / 5.9 GB' — downloaded part in the same unit as the total, to avoid confusion."""
    if total >= 1000 ** 3:
        return f"{done / 1000 ** 3:.2f} / {total / 1000 ** 3:.1f} GB"
    return f"{done / 1000 ** 2:.0f} / {total / 1000 ** 2:.0f} MB"


def _os_label():
    """"Windows 11" on Windows 11: platform.release() says "10" there too, only the build number differs."""
    name = f"{platform.system()} {platform.release()}".strip()
    try:
        if platform.system() == "Windows" and platform.release() == "10" and sys.getwindowsversion().build >= 22000:
            return "Windows 11"
    except Exception:
        pass
    return name


def _hf_file_info(url):
    """(sha256, size) Hugging Face publishes for a .../resolve/<rev>/<path> file, or (None, None)
    when the URL is not a Hugging Face file or the site cannot be reached."""
    import urllib.parse
    m = re.match(r"https://huggingface\.co/([^/]+/[^/]+)/resolve/([^/]+)/(.+)$", url or "")
    if not m:
        return None, None
    import urllib.error
    repo, rev, path = m.group(1), m.group(2), urllib.parse.unquote(m.group(3).split("?")[0])
    api = f"https://huggingface.co/api/models/{repo}/paths-info/{rev}"
    try:
        for _ in range(3):  # a renamed repo answers with a redirect, which urllib does not follow for POST
            req = urllib.request.Request(api, data=urllib.parse.urlencode({"paths": path}).encode(),
                                         headers={"User-Agent": "DeskLLM"})
            try:
                with urllib.request.urlopen(req, timeout=15) as r:
                    items = json.loads(r.read())
                break
            except urllib.error.HTTPError as e:
                where = e.headers.get("Location") if e.code in (301, 302, 307, 308) else None
                if not where:
                    raise
                api = urllib.parse.urljoin(api, where)
        else:
            return None, None
        item = next(i for i in items if i.get("path") == path)
        lfs = item.get("lfs") or {}
        sha = str(lfs.get("oid") or "").lower()
        size = int(lfs.get("size") or item.get("size") or 0)
        return (sha if re.fullmatch(r"[0-9a-f]{64}", sha) else None), (size or None)
    except Exception:
        return None, None


class ModelDownloadThread(QThread):
    """Downloads a GGUF model from Hugging Face, with resume support.
    Data collects in a .part file and only gets its real name when done, so a partial file is never taken for a model.
    Before the rename the file is checked: size and SHA256 against what Hugging Face publishes, and the GGUF header."""
    progress   = Signal(object, object)  # int is 32-bit: sizes above 2 GB overflow
    finished   = Signal(str)
    error      = Signal(str)
    status     = Signal(str)             # a short line for the progress label ("Verifying...")

    def __init__(self, url: str, dest_path: str):
        super().__init__()
        self.url        = url
        self.dest_path  = dest_path
        self.part_path  = dest_path + ".part"
        self._cancelled = False
        self._resp      = None  # active response — cancel() closes the socket through this
        self._sha256    = None  # expected hash, from Hugging Face
        self._size      = None  # expected size, from Hugging Face

    def cancel(self):
        self._cancelled = True
        try:
            if self._resp is not None:
                self._resp.close()  # a blocked read() raises at once
        except Exception:
            pass

    def _cleanup(self):
        """Deletes the partial file after a cancel."""
        try:
            if os.path.exists(self.part_path):
                os.remove(self.part_path)
        except Exception:
            pass

    def _problem(self):
        """None when the finished file checks out, otherwise a sentence for the user."""
        if self._size and os.path.getsize(self.part_path) != self._size:
            return L("İndirilen dosyanın boyutu beklenenden farklı. Dosya silindi, tekrar dene.")
        if self.dest_path.lower().endswith(".gguf"):
            with open(self.part_path, "rb") as f:
                if f.read(4) != b"GGUF":
                    return L("İndirilen dosya geçerli bir model dosyası değil. Dosya silindi.")
        if self._sha256:
            self.status.emit(L("Dosya doğrulanıyor..."))
            digest = hashlib.sha256()
            with open(self.part_path, "rb") as f:
                while not self._cancelled:
                    block = f.read(8 * 1024 * 1024)
                    if not block:
                        break
                    digest.update(block)
            if self._cancelled:
                return L("İndirme iptal edildi.")
            if digest.hexdigest() != self._sha256:
                return L("İndirilen dosya Hugging Face'teki dosyayla eşleşmiyor (SHA256). Dosya silindi, tekrar dene.")
        return None

    def _complete(self):
        problem = self._problem()
        if problem:
            self._cleanup()     # a damaged or swapped file must not stay as a resumable .part
            self.error.emit(problem)
            return
        os.replace(self.part_path, self.dest_path)
        self.finished.emit(self.dest_path)

    def run(self):
        import urllib.request
        try:
            dest_dir = os.path.dirname(self.dest_path)
            if dest_dir:
                os.makedirs(dest_dir, exist_ok=True)

            # 1. Get the total size with HEAD, and the published hash and size from Hugging Face
            total = 0
            try:
                head_req = urllib.request.Request(self.url, method="HEAD")
                with urllib.request.urlopen(head_req, timeout=15) as hr:
                    cl = hr.headers.get("Content-Length") or hr.headers.get("content-length")
                    if cl:
                        total = int(cl)
            except Exception:
                pass
            self._sha256, self._size = _hf_file_info(self.url)
            if self._size:
                total = self._size

            # 2. Resume check
            existing = 0
            if os.path.exists(self.part_path):
                existing = os.path.getsize(self.part_path)
                if total > 0 and existing >= total:
                    self._complete()
                    return

            req = urllib.request.Request(self.url)
            if existing > 0:
                req.add_header("Range", f"bytes={existing}-")

            with urllib.request.urlopen(req, timeout=60) as resp:
                self._resp = resp

                try:
                    status = resp.status
                except AttributeError:
                    try:
                        status = resp.getcode()
                    except Exception:
                        status = 200

                content_range  = resp.headers.get("Content-Range") or ""
                content_length = resp.headers.get("Content-Length") or resp.headers.get("content-length")

                if status == 206 or content_range:
                    if content_range and "/" in content_range:
                        try:
                            total = int(content_range.split("/")[-1])
                        except Exception:
                            pass
                    if total == 0 and content_length:
                        total = int(content_length) + existing
                    mode       = "ab"
                    downloaded = existing
                else:
                    if total == 0 and content_length:
                        total = int(content_length)
                    mode       = "wb"
                    downloaded = 0

                chunk = 1024 * 64  # 64 KB — small chunk, faster cancel

                with open(self.part_path, mode) as f:
                    while not self._cancelled:
                        try:
                            data = resp.read(chunk)
                        except Exception:
                            if self._cancelled:
                                break  # socket closed (cancel)
                            raise
                        if not data:
                            break
                        f.write(data)
                        downloaded += len(data)
                        self.progress.emit(downloaded, max(total, downloaded))

            self._resp = None

            if self._cancelled:
                self._cleanup()
                self.error.emit(L("İndirme iptal edildi."))
            elif total > 0 and downloaded < total:
                self.error.emit(L("İndirme yarıda kesildi (eksik dosya). Tekrar dene."))
            else:
                self._complete()

        except Exception as e:
            self._resp = None
            if self._cancelled:
                self._cleanup()
                self.error.emit(L("İndirme iptal edildi."))
            else:
                self.error.emit(f"{type(e).__name__}: {e}")


class OllamaModelFetchThread(QThread):
    """Fetches the installed models from Ollama."""
    models_ready = Signal(list)
    def __init__(self, base_url):
        super().__init__()
        self.base_url = base_url
    def run(self):
        try:
            url = self.base_url.rstrip("/") + "/api/tags"
            with urllib.request.urlopen(url, timeout=5) as r:
                data = json.loads(r.read())
            names = [m["name"] for m in data.get("models", [])]
            self.models_ready.emit(names)
        except Exception:
            self.models_ready.emit([])


# ===================== UI HELPERS =====================

_TEX_SYMBOLS = {
    "times": "×", "cdot": "·", "div": "÷", "pm": "±", "mp": "∓", "neq": "≠", "ne": "≠", "leq": "≤", "le": "≤",
    "geq": "≥", "ge": "≥", "approx": "≈", "equiv": "≡", "sim": "~", "propto": "∝", "infty": "∞", "partial": "∂",
    "nabla": "∇", "sum": "∑", "prod": "∏", "int": "∫", "to": "→", "rightarrow": "→", "leftarrow": "←",
    "Rightarrow": "⇒", "Leftarrow": "⇐", "leftrightarrow": "↔", "Leftrightarrow": "⇔", "implies": "⇒", "iff": "⇔",
    "in": "∈", "notin": "∉", "subset": "⊂", "subseteq": "⊆", "cup": "∪", "cap": "∩", "emptyset": "∅", "forall": "∀",
    "exists": "∃", "angle": "∠", "triangle": "△", "perp": "⊥", "parallel": "∥", "circ": "°", "degree": "°",
    "ldots": "…", "dots": "…", "cdots": "⋯", "quad": "  ", "qquad": "    ", "lvert": "|", "rvert": "|",
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ε", "varepsilon": "ε", "zeta": "ζ", "eta": "η",
    "theta": "θ", "iota": "ι", "kappa": "κ", "lambda": "λ", "mu": "μ", "nu": "ν", "xi": "ξ", "pi": "π", "rho": "ρ",
    "sigma": "σ", "tau": "τ", "upsilon": "υ", "phi": "φ", "varphi": "φ", "chi": "χ", "psi": "ψ", "omega": "ω",
    "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ", "Lambda": "Λ", "Xi": "Ξ", "Pi": "Π", "Sigma": "Σ", "Phi": "Φ",
    "Psi": "Ψ", "Omega": "Ω",
}


def _tex_to_html(tex):
    """Turns a LaTeX formula into readable text: E = mc^2 -> E = mc². Complex formulas look approximate."""
    import html as _html
    pos = 0

    def group():
        """Takes the next { } group or single token in its raw form."""
        nonlocal pos
        while pos < len(tex) and tex[pos] == " ":
            pos += 1
        if pos >= len(tex):
            return ""
        if tex[pos] != "{":
            m = re.match(r"\\(?:[a-zA-Z]+|.)|.", tex[pos:], re.S)
            pos += m.end()
            return m.group(0)
        start, depth = pos + 1, 0
        while pos < len(tex):
            if tex[pos] == "\\":
                pos += 2
                continue
            depth += {"{": 1, "}": -1}.get(tex[pos], 0)
            pos += 1
            if depth == 0:
                return tex[start:pos - 1]
        return tex[start:]

    def wrap(value):
        return value if re.fullmatch(r"[\w.,αβγδθλμπσφω]+", value) else f"({value})"

    out = []
    while pos < len(tex):
        c = tex[pos]
        if c == "\\":
            m = re.match(r"\\([a-zA-Z]+|.)", tex[pos:], re.S)
            if not m:
                break
            name = m.group(1)
            pos += m.end()
            if name in ("frac", "dfrac", "tfrac"):
                top, bottom = _tex_to_html(group()), _tex_to_html(group())
                out.append(f"{wrap(top)}/{wrap(bottom)}")
            elif name == "sqrt":
                if pos < len(tex) and tex[pos] == "[" and "]" in tex[pos:]:
                    close = tex.index("]", pos)
                    out.append(f"<sup>{_html.escape(tex[pos + 1:close])}</sup>")
                    pos = close + 1
                out.append("√" + wrap(_tex_to_html(group())))
            elif name in ("text", "textrm", "mathrm", "mathit", "operatorname", "mbox"):
                out.append(_html.escape(group()))
            elif name in ("mathbf", "textbf", "boxed", "bm"):
                out.append(f"<b>{_tex_to_html(group())}</b>")
            elif name in ("begin", "end"):
                group()
            elif name in ("left", "right", "displaystyle", "limits", "nolimits", "big", "Big", "bigg", "Bigg"):
                if pos < len(tex) and tex[pos] == ".":
                    pos += 1
            elif name == "\\":
                out.append("<br>")
            elif name in (",", ";", ":", " ", "!"):
                out.append(" ")
            else:
                out.append(_TEX_SYMBOLS.get(name, _html.escape(name)))
        elif c in "^_":
            pos += 1
            tag = "sup" if c == "^" else "sub"
            out.append(f"<{tag}>{_tex_to_html(group())}</{tag}>")
        else:
            pos += 1
            out.append("" if c in "{}&" else " " if c in "~\n" else _html.escape(c))
    return "".join(out).strip()


def _hide_math(text, store):
    """Converts formulas and swaps them for placeholders so markdown processing leaves them alone.
    An inline $ counts only if it looks like a formula: "$10 and $20" are prices, not a formula."""
    def keep(value):
        store.append(value)
        return f"\x00{len(store) - 1}\x00"

    def block(m):
        return keep(f'<div align="center" style="margin:6px 0;">{_tex_to_html(m.group(1))}</div>')

    def inline(m):
        return keep(_tex_to_html(m.group(1)))

    parts = re.split(r"(`[^`\n]+`)", text)      # inline code stays as it is
    for i in range(0, len(parts), 2):
        part = re.sub(r"\$\$(.+?)\$\$", block, parts[i], flags=re.S)
        part = re.sub(r"\\\[(.+?)\\\]", block, part, flags=re.S)
        part = re.sub(r"\\\((.+?)\\\)", inline, part, flags=re.S)
        parts[i] = re.sub(r"(?<![\\$\w])\$(?![\s$])([^\n$]+?)(?<![\s\\])\$(?![\w$])", inline, part)
    return "".join(parts)


def markdown_to_html(text: str) -> str:
    """Simple markdown -> HTML converter.
    Supports headings (#, ##, ###), bold (**), italic (*), strikethrough (~~), inline code (`), links,
    nested bulleted/numbered lists, quotes (>), dividers (---), tables, formulas and paragraphs."""
    import html as _html

    formulas = []
    lines = _hide_math(text, formulas).split("\n")
    html_lines = []
    lists = []      # indents of the open list levels, outermost first
    after_text = False      # a blank line makes a gap only between paragraphs

    def close_lists(indent=-1):
        while lists and lists[-1] > indent:
            lists.pop()

    def list_item(indent, marker, content):
        # Drawn as rows rather than <ul>/<ol>: Qt adds its own wide indent to those, and a numbered
        # list split by blank lines would start again at 1. The marker column keeps wrapped lines aligned.
        close_lists(indent)
        if not lists or lists[-1] < indent:
            lists.append(indent)
        level = len(lists) - 1
        if marker is None:
            marker = "•◦▪"[min(level, 2)]
        html_lines.append(
            f'<table cellspacing="0" cellpadding="0" style="margin:2px 0 2px {4 + level * 20}px;"><tr>'
            f'<td width="{26 if marker[0].isdigit() else 18}" valign="top">{marker}</td>'
            f'<td>{inline(content)}</td></tr></table>')

    def inline(s):
        s = _html.escape(s)
        # Bold: **text** or __text__
        s = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', s)
        s = re.sub(r'__(.+?)__', r'<b>\1</b>', s)
        # Italic: *text* or _text_ (catches what is left from bold)
        s = re.sub(r'(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)', r'<i>\1</i>', s)
        # Inline code
        s = re.sub(r'`(.+?)`', r'<code style="background:#2c2c2c;padding:2px 5px;border-radius:4px;">\1</code>', s)
        # Strikethrough: ~~text~~
        s = re.sub(r'~~(.+?)~~', r'<s>\1</s>', s)
        # Links: [text](https://…) and bare https://… addresses
        s = re.sub(r'\[([^\]]+)\]\((https?://[^\s)]+)\)', r'<a href="\2" style="color:#8ab4ff;">\1</a>', s)
        s = re.sub(r'(?<![="\w/>])(https?://[^\s<]+[^\s<.,;:!?)\]])', r'<a href="\1" style="color:#8ab4ff;">\1</a>', s)
        return s

    def cells(row):
        return [c.strip() for c in row.strip().strip("|").split("|")]

    def table(header, separator, rows):
        aligns = ["center" if c.startswith(":") and c.endswith(":") else "right" if c.endswith(":") else "left"
                  for c in cells(separator)]

        def row_html(values, tag, color=""):
            values = (values + [""] * len(header))[:len(header)]
            tds = "".join(f'<{tag} align="{aligns[i] if i < len(aligns) else "left"}"{color}>{inline(v)}</{tag}>'
                          for i, v in enumerate(values))
            return f"<tr>{tds}</tr>"

        body = "".join(row_html(r, "td") for r in rows)
        return ('<table border="1" cellspacing="0" cellpadding="7" '
                'style="margin:6px 0;border-color:#3d3d3d;border-style:solid;">'
                f'{row_html(header, "th", " bgcolor=#2c2c2c")}{body}</table>')

    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        i += 1
        stripped = line.strip()

        if not stripped:
            close_lists()
            if after_text:
                html_lines.append("<br>")
            after_text = False
            continue
        after_text = False

        # Table: header row with a |---|---| separator below it
        next_line = lines[i].strip() if i < len(lines) else ""
        if "|" in stripped and "|" in next_line and re.fullmatch(r'[|:\-\s]*-{2,}[|:\-\s]*', next_line):
            close_lists()
            rows = []
            i += 1
            while i < len(lines) and "|" in lines[i]:
                rows.append(cells(lines[i]))
                i += 1
            html_lines.append(table(cells(stripped), next_line, rows))
            continue

        # Divider (---, *** or ___): left out; the headings already separate the sections
        if re.fullmatch(r'([-*_])(\s*\1){2,}', stripped):
            close_lists()
            continue

        # Quote: consecutive lines starting with >
        if stripped.startswith(">"):
            close_lists()
            quoted = [stripped[1:].strip()]
            while i < len(lines) and lines[i].strip().startswith(">"):
                quoted.append(lines[i].strip()[1:].strip())
                i += 1
            body = "<br>".join(inline(q) for q in quoted)
            html_lines.append('<table cellspacing="0" cellpadding="0" style="margin:6px 0;"><tr>'
                              '<td width="3" style="background-color:#5a5a5a;"></td>'
                              f'<td style="padding:2px 0 2px 12px;color:#c8c8c8;">{body}</td></tr></table>')
            continue

        m = re.match(r'^(#{1,4})\s+(.*)', stripped)
        if m:
            close_lists()
            level = len(m.group(1))
            size = {1: "18px", 2: "16px", 3: "14px", 4: "13px"}.get(level, "13px")
            if html_lines and html_lines[-1] == "<br>":
                html_lines.pop()        # the heading's own margin is the gap, the same after any block
            top = 14 if html_lines else 0
            html_lines.append(
                f'<div style="font-size:{size};font-weight:bold;margin:{top}px 0 4px 0;">{inline(m.group(2))}</div>'
            )
            continue

        indent = len(line.expandtabs(4)) - len(line.expandtabs(4).lstrip())
        m = re.match(r'^[-*•]\s+(.*)', stripped)
        if m:
            list_item(indent, None, m.group(1))
            after_text = False
            continue

        m = re.match(r'^(\d+)[.)]\s+(.*)', stripped)
        if m:
            list_item(indent, m.group(1) + ".", m.group(2))
            after_text = False
            continue

        close_lists()
        # Lists, quotes and tables are drawn as tables: a paragraph after one needs its own gap
        gap = ' style="margin-top:10px;"' if html_lines and html_lines[-1].startswith("<table") else ""
        html_lines.append(f"<div{gap}>{inline(stripped)}</div>")
        after_text = True

    close_lists()
    return re.sub("\x00(\\d+)\x00", lambda m: formulas[int(m.group(1))], "".join(html_lines))


def parse_message(text):
    parts = []
    pattern = re.compile(r'```(\w*)\n?(.*?)```', re.DOTALL)
    last = 0
    for m in pattern.finditer(text):
        if m.start() > last:
            parts.append(("text", text[last:m.start()]))
        parts.append(("code", m.group(2), m.group(1)))
        last = m.end()
    remainder = text[last:]
    if remainder:
        # Code block not closed yet (still being written during streaming)
        open_match = re.search(r'```(\w*)\n?(.*)$', remainder, re.DOTALL)
        if open_match:
            if open_match.start() > 0:
                parts.append(("text", remainder[:open_match.start()]))
            parts.append(("code", open_match.group(2), open_match.group(1)))
        else:
            parts.append(("text", remainder))
    return parts


class _SyntaxHighlighter(QSyntaxHighlighter):
    """Syntax highlighter with the VS Code Dark+ theme."""

    KEYWORDS = {
        "python": [
            "False","None","True","and","as","assert","async","await",
            "break","class","continue","def","del","elif","else","except",
            "finally","for","from","global","if","import","in","is",
            "lambda","nonlocal","not","or","pass","raise","return",
            "try","while","with","yield","self","super","print","len",
            "range","type","int","str","float","list","dict","set","tuple",
        ],
        "javascript": [
            "async","await","break","case","catch","class","const","continue",
            "debugger","default","delete","do","else","export","extends",
            "false","finally","for","function","if","import","in","instanceof",
            "let","new","null","of","return","static","super","switch","this",
            "throw","true","try","typeof","undefined","var","void","while",
            "with","yield","console","Promise","Array","Object","Math",
        ],
        "typescript": [],  # same as js + type, interface, enum
        "java": [
            "abstract","assert","boolean","break","byte","case","catch","char",
            "class","const","continue","default","do","double","else","enum",
            "extends","final","finally","float","for","goto","if","implements",
            "import","instanceof","int","interface","long","native","new",
            "package","private","protected","public","return","short","static",
            "strictfp","super","switch","synchronized","this","throw","throws",
            "transient","try","void","volatile","while","true","false","null",
        ],
        "cpp": [
            "auto","break","case","catch","class","const","continue","default",
            "delete","do","double","else","enum","explicit","extern","false",
            "float","for","friend","goto","if","inline","int","long","mutable",
            "namespace","new","nullptr","operator","private","protected","public",
            "register","return","short","signed","sizeof","static","struct",
            "switch","template","this","throw","true","try","typedef","typeid",
            "typename","union","unsigned","using","virtual","void","volatile","while",
        ],
        "c": [
            "auto","break","case","char","const","continue","default","do",
            "double","else","enum","extern","float","for","goto","if","int",
            "long","register","return","short","signed","sizeof","static",
            "struct","switch","typedef","union","unsigned","void","volatile","while",
            "NULL","true","false","include","define","ifdef","ifndef","endif","pragma",
        ],
        "go": [
            "break","case","chan","const","continue","default","defer","else",
            "fallthrough","for","func","go","goto","if","import","interface",
            "map","package","range","return","select","struct","switch","type",
            "var","nil","true","false","int","string","bool","float64","error",
        ],
        "rust": [
            "as","async","await","break","const","continue","crate","dyn","else",
            "enum","extern","false","fn","for","if","impl","in","let","loop",
            "match","mod","move","mut","pub","ref","return","self","Self",
            "static","struct","super","trait","true","type","union","unsafe",
            "use","where","while","i32","i64","u32","u64","f64","String","Vec",
            "Option","Result","Some","None","Ok","Err","println","format",
        ],
    }

    # VS Code Dark+ colour palette
    COLOR_KW       = "#569CD6"   # blue — keyword
    COLOR_KW2      = "#C586C0"   # purple — control flow
    COLOR_FN       = "#DCDCAA"   # yellow — function
    COLOR_STR      = "#CE9178"   # orange — string
    COLOR_NUM      = "#B5CEA8"   # green — number
    COLOR_COMMENT  = "#6A9955"   # dark green — comment
    COLOR_CLASS    = "#4EC9B0"   # teal — class name
    COLOR_SELF     = "#569CD6"   # blue — self/this
    COLOR_DECO     = "#C586C0"   # purple — decorator
    COLOR_BUILTIN  = "#4FC1FF"   # light blue — builtin
    COLOR_TYPE     = "#4EC9B0"   # teal — type hint

    CONTROL_FLOW = {
        "python":     ["if","else","elif","for","while","try","except","finally",
                       "with","return","break","continue","pass","raise","yield"],
        "javascript": ["if","else","for","while","do","switch","case","return",
                       "break","continue","throw","try","catch","finally"],
        "java":       ["if","else","for","while","do","switch","case","return",
                       "break","continue","throw","try","catch","finally"],
        "cpp":        ["if","else","for","while","do","switch","case","return",
                       "break","continue","throw","try","catch"],
        "c":          ["if","else","for","while","do","switch","case","return",
                       "break","continue"],
        "go":         ["if","else","for","switch","case","return","break",
                       "continue","defer","go","select","fallthrough"],
        "rust":       ["if","else","for","while","loop","match","return","break",
                       "continue","async","await"],
    }

    def __init__(self, document, lang: str):
        super().__init__(document)
        self.lang = lang.lower().strip()
        if self.lang == "js":     self.lang = "javascript"
        if self.lang == "ts":     self.lang = "typescript"
        if self.lang == "py":     self.lang = "python"
        if self.lang == "sh":     self.lang = "bash"
        if self.lang in ("c++","cc"): self.lang = "cpp"
        self._rules = []
        self._build_rules()

    def _fmt(self, color: str, bold=False, italic=False):
        f = QTextCharFormat()
        f.setForeground(QColor(color))
        if bold:   f.setFontWeight(QFont.Bold)
        if italic: f.setFontItalic(True)
        return f

    def _build_rules(self):
        import re as _re

        lang = self.lang
        # TypeScript = JavaScript keywords + extra
        kws = list(self.KEYWORDS.get(lang, self.KEYWORDS.get("javascript", [])))
        if lang == "typescript":
            kws = list(self.KEYWORDS.get("javascript", [])) + [
                "type","interface","enum","namespace","declare","abstract",
                "readonly","implements","as","keyof","typeof","infer","never",
                "unknown","any","void","boolean","number","string","object",
            ]
        cf = self.CONTROL_FLOW.get(lang, self.CONTROL_FLOW.get("javascript", []))

        # Control flow (purple) — added first, handled before keywords
        for w in cf:
            self._rules.append(
                (_re.compile(r'\b' + _re.escape(w) + r'\b'),
                 self._fmt(self.COLOR_KW2, bold=True))
            )
        # Keywords (blue)
        non_cf = [w for w in kws if w not in cf]
        for w in non_cf:
            self._rules.append(
                (_re.compile(r'\b' + _re.escape(w) + r'\b'),
                 self._fmt(self.COLOR_KW, bold=True))
            )

        # Class name (class XYZ) — teal
        self._rules.append(
            (_re.compile(r'\bclass\s+([A-Za-z_]\w*)'),
             self._fmt(self.COLOR_CLASS, bold=True))
        )
        # Function definition (def/func/function foo) — yellow
        self._rules.append(
            (_re.compile(r'\b(?:def|func|function)\s+([A-Za-z_]\w*)'),
             self._fmt(self.COLOR_FN, bold=False))
        )
        # Function call — yellow
        self._rules.append(
            (_re.compile(r'\b([a-zA-Z_]\w*)\s*(?=\()'),
             self._fmt(self.COLOR_FN))
        )
        # Decorator @ — purple
        self._rules.append(
            (_re.compile(r'@[a-zA-Z_]\w*'),
             self._fmt(self.COLOR_DECO))
        )
        # Type hints : Type — teal
        self._rules.append(
            (_re.compile(r':\s*([A-Z][a-zA-Z_]*)\b'),
             self._fmt(self.COLOR_TYPE))
        )
        # String — triple quotes first
        for pat in [r'"""[\s\S]*?"""', r"'''[\s\S]*?'''"]:
            self._rules.append((_re.compile(pat), self._fmt(self.COLOR_STR)))
        for pat in [r'"[^"\\\n]*(?:\\.[^"\\\n]*)*"', r"'[^'\\\n]*(?:\\.[^'\\\n]*)*'"]:
            self._rules.append((_re.compile(pat), self._fmt(self.COLOR_STR)))
        # Number
        self._rules.append(
            (_re.compile(r'\b\d+\.?\d*(?:[eEfFuUlL]*)?\b'),
             self._fmt(self.COLOR_NUM))
        )
        # Hex
        self._rules.append(
            (_re.compile(r'\b0[xX][0-9A-Fa-f]+\b'),
             self._fmt(self.COLOR_NUM))
        )
        # Comment line — # or //
        self._rules.append(
            (_re.compile(r'(#[^\n]*)|(//[^\n]*)'),
             self._fmt(self.COLOR_COMMENT, italic=True))
        )
        # Special for CSS/HTML
        if lang in ("css", "scss"):
            self._rules.append(
                (_re.compile(r'[.#]?[a-zA-Z-]+\s*(?=\s*\{)'),
                 self._fmt(self.COLOR_FN))
            )
            self._rules.append(
                (_re.compile(r'[a-zA-Z-]+\s*(?=:)'),
                 self._fmt(self.COLOR_KW, bold=True))
            )
        if lang in ("html", "xml"):
            self._rules.append(
                (_re.compile(r'</?[a-zA-Z][a-zA-Z0-9-]*'),
                 self._fmt(self.COLOR_FN, bold=True))
            )
            self._rules.append(
                (_re.compile(r'\s[a-zA-Z-]+='),
                 self._fmt(self.COLOR_KW))
            )

    def highlightBlock(self, text: str):
        for pattern, fmt in self._rules:
            for m in pattern.finditer(text):
                self.setFormat(m.start(), m.end() - m.start(), fmt)


class _CodeView(QTextEdit):
    """Code area with no scrollbar of its own: the wheel event passes on to the page."""
    def wheelEvent(self, event):
        event.ignore()


class CodeBlock(QWidget):
    LANG_ICONS = {
        "python":"PY","py":"PY","javascript":"JS","js":"JS",
        "typescript":"TS","ts":"TS","jsx":"JSX","tsx":"TSX",
        "html":"HTML","css":"CSS","scss":"SCSS","java":"JAVA",
        "c":"C","cpp":"C++","c++":"C++","cc":"C++",
        "cs":"C#","go":"GO","rust":"RS","rb":"RB","ruby":"RB",
        "php":"PHP","swift":"SW","kotlin":"KT","kt":"KT",
        "bash":"SH","sh":"SH","shell":"SH","bat":"BAT","ps1":"PS1",
        "sql":"SQL","json":"JSON","xml":"XML","yaml":"YAML","yml":"YAML",
        "toml":"TOML","md":"MD","r":"R","dart":"DART","lua":"LUA",
    }

    def __init__(self, code, lang="", parent=None):
        super().__init__(parent)
        self.code = code
        self.lang = lang.lower().strip()
        self._header_h = 40
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 8)
        layout.setSpacing(0)

        # Main card
        self.card = QFrame()
        # Background: a darker tone than the theme's bg
        raw_bg = current_theme.get("bg", "#121212")
        # Darken the hex colour slightly
        def _darken(hex_color, amount=20):
            h = hex_color.lstrip("#")
            if len(h) == 3: h = h[0]*2 + h[1]*2 + h[2]*2
            r, g, b = int(h[0:2],16), int(h[2:4],16), int(h[4:6],16)
            r = max(0, r - amount)
            g = max(0, g - amount)
            b = max(0, b - amount)
            return f"#{r:02x}{g:02x}{b:02x}"
        card_bg     = _darken(raw_bg, 15)   # code body — slightly dark
        card_header = _darken(raw_bg, 8)    # header — slightly lighter than the body (but darker than bg)
        self.card.setStyleSheet(f"""
            QFrame {{
                background: {card_bg};
                border-radius: 10px;
                border: none;
            }}
        """)
        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.setSpacing(0)

        # Header
        header = QWidget()
        header.setFixedHeight(self._header_h)
        header.setStyleSheet(f"""
            background: {card_header};
            border-top-left-radius: 10px;
            border-top-right-radius: 10px;
            border: none;
        """)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(14, 0, 10, 0)
        hl.setSpacing(8)

        # Language name (no icon)
        lang_display = self.LANG_ICONS.get(self.lang, self.lang.upper() if self.lang else "CODE")
        self.lang_lbl = QLabel(lang_display)
        self.lang_lbl.setFont(QFont("Consolas", 10, QFont.Bold))
        self.lang_lbl.setStyleSheet("color:#9CDCFE;background:transparent;border:none;letter-spacing:1px;")
        hl.addWidget(self.lang_lbl)
        hl.addStretch()

        # Copy button
        self.copy_btn = SvgButton("copy", L("Kopyala"), icon_size=13, icon_color="#c8c8c8")
        self.copy_btn.setFixedHeight(26)
        self.copy_btn.setCursor(Qt.PointingHandCursor)
        self.copy_btn.setStyleSheet("""
            QPushButton {
                background: #3d3d3d;
                color: #c8c8c8;
                border: none;
                border-radius: 5px;
                font-size: 11px;
                padding: 0 10px;
            }
            QPushButton:hover { background: #4a4a4a; color: #FFFFFF; }
        """)
        self.copy_btn.clicked.connect(self._copy)
        hl.addWidget(self.copy_btn)
        card_layout.addWidget(header)

        # Thin separator line (between header and code)
        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet(f"background:{card_header};border:none;")
        card_layout.addWidget(sep)

        # Code editor
        self.editor = _CodeView()
        self.editor.setReadOnly(True)
        self.editor.setLineWrapMode(QTextEdit.WidgetWidth)   # wrap at line end
        self.editor.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)    # the box grows with the code, the page scrolls
        self.editor.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.editor.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.editor.setStyleSheet(f"""
            QTextEdit {{
                background: {card_bg};
                color: #D4D4D4;
                border: none;
                padding: 14px 16px;
                selection-background-color: #264F78;
            }}
        """)
        self.editor.setPlainText(code)
        self._highlighter = _SyntaxHighlighter(self.editor.document(), self.lang)
        self.apply_font_size(current_ui_font_size)
        card_layout.addWidget(self.editor)
        layout.addWidget(self.card)

    def apply_font_size(self, size: int):
        font = QFont("Consolas", max(10, size - 1))
        self.editor.setFont(font)
        self._update_editor_height()

    def _update_editor_height(self):
        """Sets the height from the content; the width follows the parent."""
        doc = self.editor.document()
        doc.setTextWidth(self.editor.viewport().width() or 800)
        h = int(doc.size().height()) + 32
        self.editor.setFixedHeight(max(60, h))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_editor_height()    # when the window narrows the lines wrap down, so the code is not cut off

    def set_code(self, code):
        self.code = code
        self.editor.setPlainText(code)
        self._update_editor_height()

    def _copy(self):
        QApplication.clipboard().setText(self.code)
        self.copy_btn.set_icon("check", "#4ade80")
        self.copy_btn.setText(L("Kopyalandı!"))
        QTimer.singleShot(2000, lambda: (
            self.copy_btn.set_icon("copy", "#c8c8c8"),
            self.copy_btn.setText(L("Kopyala"))
        ))


TEXT_FILE_EXTS = {
    ".txt", ".md", ".rst", ".csv", ".log", ".ini", ".cfg", ".conf", ".env",
    ".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".c", ".cpp", ".cc",
    ".cs", ".go", ".rb", ".php", ".swift", ".kt", ".rs", ".dart", ".lua",
    ".sh", ".bash", ".zsh", ".bat", ".ps1", ".r", ".m", ".pl",
    ".html", ".htm", ".css", ".scss", ".sass", ".less", ".xml", ".svg",
    ".json", ".yaml", ".yml", ".toml", ".sql", ".vue", ".ex", ".exs", ".hs",
}


def _decode_text(raw: bytes) -> str:
    """Old Notepad files are not UTF-8; keeps Turkish letters from being lost."""
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16", "replace")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1254", "replace")


def read_file_text(path: str) -> str:
    ext = os.path.splitext(path)[1].lower()
    if ext in TEXT_FILE_EXTS:
        with open(path, "rb") as f:
            return _decode_text(f.read())
    elif ext == ".pdf":
        if not HAS_PYPDF:
            raise RuntimeError(L("pypdf kurulu değil: pip install pypdf"))
        reader = pypdf.PdfReader(path)
        return "\n\n".join(page.extract_text() or "" for page in reader.pages)
    elif ext == ".docx":
        if not HAS_DOCX:
            raise RuntimeError(L("python-docx kurulu değil: pip install python-docx"))
        doc = python_docx.Document(path)
        return "\n".join(p.text for p in doc.paragraphs)
    else:
        raise ValueError(L("Desteklenmeyen dosya türü: {0}").format(ext))


class AttachedFileChip(QWidget):
    removed = Signal()
    def __init__(self, filename: str, parent=None, removable: bool = True):
        super().__init__(parent)
        self.setFixedHeight(52)
        self.setMinimumWidth(180)
        self.setMaximumWidth(290)
        self.setCursor(Qt.ArrowCursor)

        outer = QHBoxLayout(self)
        outer.setContentsMargins(10, 8, 8, 8)
        outer.setSpacing(8)

        # File icon box
        icon_box = QLabel()
        icon_box.setFixedSize(30, 30)
        # Several documents arrive as "report.pdf (+2)"; the icon comes from the first one's type
        extra_count = re.search(r" \(\+(\d+)\)$", filename)
        ext = os.path.splitext(re.sub(r" \(\+\d+\)$", "", filename))[1].lower()
        ext_colors = {
            ".py": "#3b82f6", ".js": "#f59e0b", ".ts": "#3b82f6",
            ".json": "#10b981", ".txt": "#888", ".md": "#888",
            ".pdf": "#ef4444", ".csv": "#10b981", ".html": "#f97316",
        }
        color = ext_colors.get(ext, "#6366f1")
        icon_box.setStyleSheet(
            f"background:{color};border-radius:7px;color:white;"
            "font-size:9px;font-weight:bold;text-align:center;"
        )
        icon_box.setAlignment(Qt.AlignCenter)
        icon_box.setText(ext.replace(".", "").upper()[:4] if ext else "FILE")
        outer.addWidget(icon_box)

        # Name + type
        info = QVBoxLayout()
        info.setSpacing(1)
        info.setContentsMargins(0, 0, 0, 0)
        name_lbl = QLabel(filename)
        name_lbl.setFont(QFont("Segoe UI", 9))
        name_lbl.setStyleSheet("background:transparent;color:#e6e6e6;font-weight:500;")
        name_lbl.setMaximumWidth(160)
        name_lbl.setWordWrap(False)
        name_lbl.setText(filename if len(filename) <= 22 else filename[:20] + "…")
        type_lbl = QLabel(L("{0} belge").format(int(extra_count.group(1)) + 1) if extra_count else L("Dosya"))
        type_lbl.setFont(QFont("Segoe UI", 8))
        type_lbl.setStyleSheet("background:transparent;color:#9a9a9a;")
        info.addWidget(name_lbl)
        info.addWidget(type_lbl)
        outer.addLayout(info)
        outer.addStretch()

        # X button (only in removable mode — not shown on sent messages)
        if removable:
            close_btn = SvgButton("x", icon_size=12, icon_color="#9a9a9a")
            close_btn.setFixedSize(20, 20)
            close_btn.setCursor(Qt.PointingHandCursor)
            close_btn.setStyleSheet(
                "QPushButton{background:transparent;border:none;border-radius:10px;}"
                "QPushButton:hover{background:#3d3d3d;}"
            )
            close_btn.clicked.connect(lambda: (self.removed.emit(), self.setParent(None)))
            outer.addWidget(close_btn, 0, Qt.AlignTop)

        # Plain QWidget subclasses do not paint a stylesheet background; without this
        # flag the grey box did not show.
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(
            # Same colours as the message box (composer)
            f"AttachedFileChip{{background:{current_theme['bg_input']};"
            f"border:1px solid {current_theme['border']};border-radius:18px;}}"
        )


class SliderTickLabels(QWidget):
    """Clickable label row under a stepped QSlider that lines each label up exactly
    under the point where the handle stops for that value.
    Must have the same width and x origin as the slider (same layout)."""

    def __init__(self, slider, labels, parent=None):
        super().__init__(parent)
        self._slider = slider
        self._btns = []
        self.setFixedHeight(26)
        for i, text in enumerate(labels):
            b = QPushButton(text, self)
            b.setCursor(Qt.PointingHandCursor)
            b.setFocusPolicy(Qt.NoFocus)
            b.setFixedHeight(22)
            b.clicked.connect(lambda _, idx=i: self._slider.setValue(idx))
            self._btns.append(b)
        slider.installEventFilter(self)
        slider.valueChanged.connect(lambda _: self.restyle())
        self.restyle()

    def restyle(self):
        current = self._slider.value()
        for i, b in enumerate(self._btns):
            if i == current:
                b.setStyleSheet(
                    f"QPushButton{{background:{SETTINGS_ACCENT};color:white;border:none;border-radius:10px;"
                    "font-size:11px;font-weight:bold;padding:0 10px;}"
                )
            else:
                b.setStyleSheet(
                    "QPushButton{background:transparent;color:#9a9a9a;border:none;border-radius:10px;"
                    "font-size:11px;font-weight:600;padding:0 10px;}"
                    "QPushButton:hover{color:#ffffff;background:rgba(255,255,255,0.06);}"
                )
            b.adjustSize()
        self._reposition()

    def _reposition(self):
        opt = QStyleOptionSlider()
        self._slider.initStyleOption(opt)
        style = self._slider.style()
        for i, b in enumerate(self._btns):
            opt.sliderPosition = i
            opt.sliderValue = i
            handle = style.subControlRect(QStyle.CC_Slider, opt, QStyle.SC_SliderHandle, self._slider)
            cx = handle.center().x()
            x = max(0, min(self.width() - b.width(), cx - b.width() // 2))
            b.move(x, (self.height() - b.height()) // 2)

    def eventFilter(self, obj, event):
        if obj is self._slider and event.type() in (QEvent.Type.Resize, QEvent.Type.Show):
            QTimer.singleShot(0, self._reposition)
        return False

    def resizeEvent(self, event):
        super().resizeEvent(event)
        QTimer.singleShot(0, self._reposition)


try:
    import win32com.client as _sapi_client   # pywin32 — Windows' built-in speech engine
    HAS_SAPI = os.name == "nt"
except Exception:
    _sapi_client = None
    HAS_SAPI = False


def _speech_text(text: str) -> str:
    """Cleans text for reading aloud: code blocks, links and markdown marks are skipped."""
    t = re.sub(r"```.*?```", " ", text, flags=re.S)
    t = re.sub(r"`([^`]*)`", r"\1", t)
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", t)
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"https?://\S+", "", t)
    t = re.sub(r"^\s{0,3}(#{1,6}|[-*+]|\d+\.|>)\s+", "", t, flags=re.M)
    t = re.sub(r"[*_~#|$]", "", t)
    return re.sub(r"\s+", " ", t).strip()


def _guess_text_lang(text: str) -> str:
    """Roughly guesses whether a text is Turkish or English ('tr' / 'en')."""
    low = text.lower()
    words = re.findall(r"[a-zçğıöşü]+", low)
    tr_words = {"ve", "bir", "bu", "için", "ile", "da", "de", "ne", "mi", "çok", "daha", "olarak", "gibi", "ama", "şu"}
    en_words = {"the", "and", "is", "are", "to", "of", "you", "it", "in", "that", "for", "with", "this", "can"}
    score = sum(low.count(c) for c in "çğıöşü") * 2
    score += sum(w in tr_words for w in words) * 3 - sum(w in en_words for w in words) * 3
    return "tr" if score > 0 else "en"


class SpeechReader(QObject):
    """Reads text with Windows' offline voices. Classic SAPI voices (e.g. Zira) are listed together
    with the newer 'OneCore' voices (e.g. Turkish Tolga). Runs on the main thread;
    Speak is called asynchronously and its end is polled with a timer."""
    finished = Signal()
    _CATEGORIES = (r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech\Voices",
                   r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech_OneCore\Voices")
    _LANG_IDS = {"tr": {"41f"}, "en": {"409", "809", "c09", "1009", "4009", "1809", "2009"}}

    def __init__(self, parent=None):
        super().__init__(parent)
        self._sp = None
        self._voices = None
        self._speaking = False
        self._seen_running = False
        self._started = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(150)
        self._timer.timeout.connect(self._poll)

    @staticmethod
    def available():
        return HAS_SAPI

    def voices(self):
        if self._voices is not None:
            return self._voices
        self._voices = []
        if not HAS_SAPI:
            return self._voices
        seen = set()
        for cat_id in self._CATEGORIES:
            try:
                cat = _sapi_client.Dispatch("SAPI.SpObjectTokenCategory")
                cat.SetId(cat_id, False)
                tokens = cat.EnumerateTokens()
                for i in range(tokens.Count):
                    tok = tokens.Item(i)
                    name = tok.GetDescription().split(" - ")[0].replace("Microsoft ", "").replace(" Desktop", "")
                    if name in seen:  # show a voice once if it is in both registries
                        continue
                    seen.add(name)
                    try:
                        lang_ids = {x.strip().lower().lstrip("0") for x in tok.GetAttribute("Language").split(";")}
                    except Exception:
                        lang_ids = set()
                    try:
                        gender = tok.GetAttribute("Gender")
                    except Exception:
                        gender = ""
                    lang = next((code for code, ids in self._LANG_IDS.items() if lang_ids & ids), None)
                    self._voices.append({"id": tok.Id, "name": name, "lang": lang, "gender": gender, "token": tok})
            except Exception:
                continue
        return self._voices

    def voices_for(self, lang):
        return [v for v in self.voices() if v["lang"] == lang]

    def speak(self, text, voice_id=None, rate=0, volume=100):
        if not HAS_SAPI or not text.strip():
            return False
        if self._sp is None:
            self._sp = _sapi_client.Dispatch("SAPI.SpVoice")
        tok = next((v["token"] for v in self.voices() if v["id"] == voice_id), None)
        if tok is not None:
            self._sp.Voice = tok
        self._sp.Rate = max(-10, min(10, int(rate)))
        self._sp.Volume = max(0, min(100, int(volume)))
        self._sp.Speak(text, 1 | 2)  # SVSFlagsAsync | SVSFPurgeBeforeSpeak
        self._speaking = True
        self._seen_running = False
        self._started = time.time()
        self._timer.start()
        return True

    def stop(self):
        if self._sp is not None and self._speaking:
            try:
                self._sp.Speak("", 1 | 2)
            except Exception:
                pass
        self._set_done()

    def is_speaking(self):
        return self._speaking

    def _poll(self):
        try:
            state = self._sp.Status.RunningState  # 1 = finished, 2 = speaking
        except Exception:
            state = 1
        if state == 2:
            self._seen_running = True
            return
        # Some voices (OneCore especially) look "finished" for a moment before they start
        if self._seen_running or time.time() - self._started > 4:
            self._set_done()

    def _set_done(self):
        if self._speaking:
            self._speaking = False
            self._timer.stop()
            self.finished.emit()


class WelcomeTitle(QWidget):
    """Title of the welcome screen: a small greeting based on the time of day above a title that
    fades from white to light blue. Slides in gently when the screen opens, then a bright light
    glides over it once (shown directly if animations are off)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        self._text = ""
        self._greeting = ""
        self._reveal = 1.0
        self._shine = -1.0
        self._play_pending = False
        self.animations_enabled = True
        self._reveal_anim = QPropertyAnimation(self, b"reveal", self)
        self._reveal_anim.setDuration(650)
        self._reveal_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._shine_anim = QPropertyAnimation(self, b"shine", self)
        self._shine_anim.setDuration(1300)
        self._shine_anim.setEasingCurve(QEasingCurve.InOutSine)
        self._reveal_anim.finished.connect(self._start_shine)
        # Colours flowing slowly and constantly across the text
        self._flow = 0.0
        self._flow_last = 0.0
        self._flow_timer = QTimer(self)
        self._flow_timer.setInterval(33)
        self._flow_timer.timeout.connect(self._tick_flow)

    # ── animation properties ──
    def _get_reveal(self):
        return self._reveal

    def _set_reveal(self, v):
        self._reveal = v
        self.update()

    reveal = Property(float, _get_reveal, _set_reveal)

    def _get_shine(self):
        return self._shine

    def _set_shine(self, v):
        self._shine = v
        self.update()

    shine = Property(float, _get_shine, _set_shine)

    # ── QLabel-like interface ──
    def setText(self, text):
        if text == self._text:
            return
        self._text = text
        self.updateGeometry()
        self._play_pending = True
        if self.isVisible():
            self.play()
        else:
            self.update()

    def text(self):
        return self._text

    def setGreeting(self, text):
        self._greeting = text
        self.updateGeometry()
        self.update()

    def play(self):
        self._play_pending = False
        self._reveal_anim.stop()
        self._shine_anim.stop()
        self._shine = -1.0
        if not self.animations_enabled:
            self._reveal = 1.0
            self._flow_timer.stop()
            self.update()
            return
        self._start_flow()
        self._reveal_anim.setStartValue(0.0)
        self._reveal_anim.setEndValue(1.0)
        self._reveal_anim.start()

    def _start_shine(self):
        self._shine_anim.setStartValue(-0.25)
        self._shine_anim.setEndValue(1.25)
        self._shine_anim.start()

    FLOW_SECONDS = 12.0  # one full cycle of the colour wave

    def _tick_flow(self):
        if not self.animations_enabled or not self.isVisible():
            self._flow_timer.stop()
            return
        now = time.time()
        dt, self._flow_last = now - self._flow_last, now
        self._flow = (self._flow + dt / self.FLOW_SECONDS) % 1.0
        self.update()

    def _start_flow(self):
        if self.animations_enabled and not self._flow_timer.isActive():
            self._flow_last = time.time()
            self._flow_timer.start()

    def showEvent(self, event):
        super().showEvent(event)
        if self._play_pending:
            QTimer.singleShot(60, self.play)
        self._start_flow()

    def hideEvent(self, event):
        super().hideEvent(event)
        self._flow_timer.stop()

    # ── layout ──
    def _greeting_font(self):
        f = QFont(self.font())
        f.setPointSizeF(max(9.0, self.font().pointSizeF() * 0.46))
        f.setWeight(QFont.Weight.DemiBold)
        f.setLetterSpacing(QFont.PercentageSpacing, 104)
        return f

    def _layout_heights(self, width):
        fm = QFontMetrics(self.font())
        title_h = fm.boundingRect(QRect(0, 0, max(50, width), 10000),
                                  Qt.AlignHCenter | Qt.TextWordWrap, self._text or " ").height()
        greet_h = QFontMetrics(self._greeting_font()).height() if self._greeting else 0
        gap = 6 if self._greeting else 0
        return greet_h, gap, title_h

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        g, gap, t = self._layout_heights(width)
        return g + gap + t + 20  # room for the slide animation and letter tails

    def sizeHint(self):
        fm = QFontMetrics(self.font())
        w = fm.horizontalAdvance(self._text or " ") + 24
        return QSize(w, self.heightForWidth(w))

    def minimumSizeHint(self):
        return QSize(120, self.heightForWidth(600))

    def paintEvent(self, event):
        if not self._text:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)
        t = max(0.0, min(1.0, self._reveal))
        p.setOpacity(t)
        dy = (1.0 - t) * 14.0
        w = self.width()
        greet_h, gap, title_h = self._layout_heights(w)
        top = (self.height() - (greet_h + gap + title_h)) / 2.0 + dy

        if self._greeting:
            p.setFont(self._greeting_font())
            p.setPen(_pc((143, 168, 207), (84, 110, 90)))
            p.drawText(QRectF(0, top, w, greet_h), Qt.AlignHCenter | Qt.AlignVCenter, self._greeting)

        title_rect = QRectF(0, top + greet_h + gap, w, title_h)
        fm = QFontMetrics(self.font())
        text_w = fm.horizontalAdvance(self._text)
        x0 = (w - min(w, text_w)) / 2.0

        def text_brush_fill(brush):
            if text_w <= w:
                # Single line: fill the text as a shape — the gradient runs pixel by pixel, not letter by letter
                path = QPainterPath()
                path.addText(x0, title_rect.top() + fm.ascent(), self.font(), self._text)
                p.fillPath(path, brush)
            else:
                p.setFont(self.font())
                p.setPen(QPen(brush, 1))
                p.drawText(title_rect, Qt.AlignHCenter | Qt.AlignTop | Qt.TextWordWrap, self._text)

        span = min(w, text_w)
        # Mirrored gradient (white → blue → white …); colours flow as the start point shifts.
        # The mirror period is 2*span, so a 0..1 phase gives a seamless loop.
        start = x0 - 2.0 * span * (self._flow if self.animations_enabled else 0.0)
        grad = QLinearGradient(start, 0, start + span, 0)
        grad.setSpread(QLinearGradient.ReflectSpread)
        grad.setColorAt(0.0, _pc((226, 232, 246), (17, 17, 17)))
        grad.setColorAt(0.5, _pc((184, 206, 250), (21, 94, 48)))
        grad.setColorAt(1.0, _pc((122, 170, 255), (22, 163, 74)))
        text_brush_fill(QBrush(grad))

        # Bright light that glides left to right once at startup
        if -0.25 < self._shine < 1.25:
            cx = x0 + span * self._shine
            band = max(36.0, span * 0.12)
            shine = QLinearGradient(cx - band, 0, cx + band, 0)
            shine.setColorAt(0.0, _pc((255, 255, 255, 0), (134, 239, 172, 0)))
            shine.setColorAt(0.5, _pc((255, 255, 255, 255), (134, 239, 172, 255)))
            shine.setColorAt(1.0, _pc((255, 255, 255, 0), (134, 239, 172, 0)))
            text_brush_fill(QBrush(shine))
        p.end()


class ComposerHalo(QWidget):
    """Blue light ("comet") slowly circling the message box on the welcome screen.
    Sits behind the box and lets clicks through."""
    MARGIN = 18
    SECONDS_PER_TURN = 7.0

    def __init__(self, parent, radius=18):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self._radius = radius
        self.angle = 0.0
        self.opacity = 0.0

    def _gradient(self, center):
        g = QConicalGradient(center, self.angle)
        clear = _pc((59, 130, 246, 0), (22, 163, 74, 0))
        g.setColorAt(0.00, clear)
        g.setColorAt(0.60, clear)
        g.setColorAt(0.78, _pc((59, 130, 246, 255), (22, 163, 74, 255)))
        g.setColorAt(0.86, _pc((186, 214, 255, 255), (134, 239, 172, 255)))   # bright head
        g.setColorAt(0.90, _pc((59, 130, 246, 255), (22, 163, 74, 255)))
        g.setColorAt(0.97, clear)
        g.setColorAt(1.00, clear)
        return g

    def paintEvent(self, event):
        if self.opacity <= 0.01:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(Qt.NoBrush)
        m = self.MARGIN
        ring = QRectF(self.rect()).adjusted(m - 1.5, m - 1.5, -(m - 1.5), -(m - 1.5))
        # A very faint fixed blue line all round the frame — keeps the shape visible
        p.setOpacity(self.opacity * 0.35)
        p.setPen(QPen(_pc((59, 130, 246, 90), (22, 163, 74, 90)), 1))
        p.drawRoundedRect(ring, self._radius + 1.5, self._radius + 1.5)
        brush = QBrush(self._gradient(ring.center()))
        # Soft glow from a few lines that widen outward and fade
        for width, alpha in ((14, 0.06), (9, 0.10), (5, 0.18), (2.2, 1.0)):
            p.setOpacity(self.opacity * alpha)
            p.setPen(QPen(brush, width))
            p.drawRoundedRect(ring, self._radius + 1.5, self._radius + 1.5)
        p.end()


class ListenGlow(QWidget):
    """Soft blue glow around the message box that grows with the voice while the mic listens.
    Sits behind the box, in a parent widget with free space around it; lets clicks through."""
    MARGIN = 26

    def __init__(self, parent, color=(59, 130, 246), radius=18):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self._rgb = _LIGHT_RGB.get(tuple(color), color) if LIGHT_THEME else color
        self._radius = radius
        self.level = 0.0

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(Qt.NoBrush)
        r, g, b = self._rgb
        m = self.MARGIN
        inner = QRectF(self.rect()).adjusted(m, m, -m, -m)
        spread = 6 + self.level * (m - 6)      # how far the glow reaches outward
        peak = 70 + self.level * 150           # opacity of the innermost ring
        steps = max(1, int(spread))
        for i in range(steps, 0, -1):
            t = i / steps
            alpha = int(peak * (1.0 - t) ** 2)
            if alpha <= 0:
                continue
            p.setPen(QPen(QColor(r, g, b, alpha), 2))
            p.drawRoundedRect(inner.adjusted(-i, -i, i, i), self._radius + i, self._radius + i)
        p.end()


class ToggleSwitch(QAbstractButton):
    """On/off switch with a sliding knob. Checkable like QPushButton; emits toggled(bool)."""

    def __init__(self, checked=False, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setChecked(checked)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(44, 24)
        self._offset = 1.0 if checked else 0.0
        self._anim = QPropertyAnimation(self, b"offset", self)
        self._anim.setDuration(140)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self.toggled.connect(self._animate_to)

    def _get_offset(self):
        return self._offset

    def _set_offset(self, value):
        self._offset = value
        self.update()

    offset = Property(float, _get_offset, _set_offset)

    def _animate_to(self, checked):
        self._anim.stop()
        self._anim.setStartValue(self._offset)
        self._anim.setEndValue(1.0 if checked else 0.0)
        self._anim.start()

    def sizeHint(self):
        return QSize(44, 24)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        off, on, t = _pc((74, 74, 74), (197, 203, 197)), _pc((59, 130, 246), (22, 163, 74)), self._offset
        track = QColor(
            int(off.red() + (on.red() - off.red()) * t),
            int(off.green() + (on.green() - off.green()) * t),
            int(off.blue() + (on.blue() - off.blue()) * t),
        )
        p.setPen(Qt.NoPen)
        p.setBrush(track)
        p.drawRoundedRect(QRectF(self.rect()), self.height() / 2, self.height() / 2)
        d = self.height() - 6
        x = 3 + (self.width() - 6 - d) * t
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QRectF(x, 3, d, d))
        p.end()


class HwLineChart(QWidget):
    """Widget showing CPU/RAM/GPU/VRAM usage as a small line chart."""

    def __init__(self, label: str, color: str, max_points: int = 30, parent=None):
        super().__init__(parent)
        self._label = label
        self._color = QColor(color)
        self._max_points = max_points
        self._values = []       # percentages 0-100, in time order
        self._value_text = "--"
        self.setFixedSize(94, 36)
        self.setStyleSheet("background:transparent;")

    def add_value(self, pct: float, value_text: str):
        self._values.append(max(0.0, min(100.0, pct)))
        if len(self._values) > self._max_points:
            self._values = self._values[-self._max_points:]
        self._value_text = value_text
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = self.rect()

        painter.setPen(Qt.NoPen)
        painter.setBrush(_pc((24, 24, 24, 235), (250, 251, 249, 235)))
        painter.drawRoundedRect(rect, 7, 7)

        margin_top = 15
        graph_rect = rect.adjusted(5, margin_top, -5, -4)

        if len(self._values) >= 2 and graph_rect.width() > 0 and graph_rect.height() > 0:
            n = len(self._values)
            step = graph_rect.width() / max(1, self._max_points - 1)
            start_idx = self._max_points - n
            points = [
                (
                    graph_rect.left() + (start_idx + i) * step,
                    graph_rect.bottom() - (v / 100.0) * graph_rect.height(),
                )
                for i, v in enumerate(self._values)
            ]

            fill_path = QPainterPath()
            fill_path.moveTo(points[0][0], graph_rect.bottom())
            for x, y in points:
                fill_path.lineTo(x, y)
            fill_path.lineTo(points[-1][0], graph_rect.bottom())
            fill_path.closeSubpath()
            fill_color = QColor(self._color)
            fill_color.setAlpha(45)
            painter.setPen(Qt.NoPen)
            painter.setBrush(fill_color)
            painter.drawPath(fill_path)

            line_path = QPainterPath()
            line_path.moveTo(*points[0])
            for x, y in points[1:]:
                line_path.lineTo(x, y)
            pen = QPen(self._color)
            pen.setWidthF(1.5)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            painter.drawPath(line_path)

        painter.setFont(QFont("Segoe UI", 8, QFont.Bold))
        painter.setPen(self._color)
        painter.drawText(rect.adjusted(6, 2, -6, 0), Qt.AlignLeft | Qt.AlignTop, self._label)
        painter.setPen(_pc((200, 200, 200), (58, 65, 59)))
        painter.drawText(rect.adjusted(6, 2, -6, 0), Qt.AlignRight | Qt.AlignTop, self._value_text)


class ThinkingHeader(QAbstractButton):
    """Thinking header: light glides over semi-transparent text while thinking; when done it stays
    transparent and brightens on hover. The arrow rotates on open and close."""
    SECONDS_PER_SWEEP = 1.6
    animations_enabled = True    # Settings → Show Animations

    def __init__(self, parent=None):
        super().__init__(parent)
        self._title = ""
        self._active = False
        self._arrow = 0.0        # 0 closed, 1 open
        self._glow = 0.0         # 0 normal, 1 hovered
        self._reveal = 1.0       # text fading in softly when done
        self._font = QFont("Segoe UI")
        self._font.setPixelSize(12)
        self._clock = QElapsedTimer()
        self._clock.start()
        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self.update)
        self._arrow_anim = QPropertyAnimation(self, b"arrow", self)
        self._arrow_anim.setDuration(170)
        self._arrow_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._glow_anim = QPropertyAnimation(self, b"glow", self)
        self._glow_anim.setDuration(150)
        self._reveal_anim = QPropertyAnimation(self, b"reveal", self)
        self._reveal_anim.setDuration(420)
        self._reveal_anim.setEasingCurve(QEasingCurve.OutCubic)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(24)

    def _get_arrow(self):
        return self._arrow

    def _set_arrow(self, value):
        self._arrow = value
        self.update()

    def _get_glow(self):
        return self._glow

    def _set_glow(self, value):
        self._glow = value
        self.update()

    def _get_reveal(self):
        return self._reveal

    def _set_reveal(self, value):
        self._reveal = value
        self.update()

    arrow = Property(float, _get_arrow, _set_arrow)
    glow = Property(float, _get_glow, _set_glow)
    reveal = Property(float, _get_reveal, _set_reveal)

    def _animate(self, anim, value):
        if not self.animations_enabled:
            anim.targetObject().setProperty(bytes(anim.propertyName()).decode(), value)
            return
        anim.stop()
        anim.setStartValue(anim.targetObject().property(bytes(anim.propertyName()).decode()))
        anim.setEndValue(value)
        anim.start()

    def set_title(self, title):
        if title != self._title:
            self._title = title
            self.updateGeometry()
            self.update()

    def set_active(self, active):
        if active == self._active:
            return
        self._active = active
        if active and self.animations_enabled:
            self._clock.restart()
            self._timer.start()
        else:
            self._timer.stop()
        if not active:
            self._reveal = 0.0
            self._animate(self._reveal_anim, 1.0)
        self.update()

    def set_open(self, opened):
        self._animate(self._arrow_anim, 1.0 if opened else 0.0)

    def sizeHint(self):
        return QSize(22 + QFontMetrics(self._font).horizontalAdvance(self._title) + 10, 24)

    def enterEvent(self, event):
        self._animate(self._glow_anim, 1.0)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._animate(self._glow_anim, 0.0)
        super().leaveEvent(event)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        p.setFont(self._font)
        alpha = 0.50 + 0.42 * self._glow       # stays transparent, brightens on hover
        cy = self.height() / 2

        # Arrow: 0° right, 90° down
        p.save()
        p.translate(7, cy)
        p.rotate(90 * self._arrow)
        p.setPen(QPen(_pc((255, 255, 255, int(255 * alpha)), (17, 17, 17, int(255 * alpha))), 1.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawLine(QPointF(-2, -3.5), QPointF(2, 0))
        p.drawLine(QPointF(2, 0), QPointF(-2, 3.5))
        p.restore()

        left = 20
        rect = QRectF(left, 0, self.width() - left, self.height())
        if self._active and self.animations_enabled:
            # Band of light passing over the text
            width = QFontMetrics(self._font).horizontalAdvance(self._title)
            band = max(36.0, width * 0.45)
            phase = (self._clock.elapsed() / 1000.0 % self.SECONDS_PER_SWEEP) / self.SECONDS_PER_SWEEP
            center = left - band + phase * (width + 2 * band)
            grad = QLinearGradient(center - band, 0, center + band, 0)
            grad.setColorAt(0.0, _pc((255, 255, 255, 80), (17, 17, 17, 80)))
            grad.setColorAt(0.5, _pc((232, 240, 255, 245), (22, 163, 74, 245)))
            grad.setColorAt(1.0, _pc((255, 255, 255, 80), (17, 17, 17, 80)))
            p.setPen(QPen(QBrush(grad), 1))
        else:
            base = 0.62 if self._active else alpha
            p.setPen(_pc((255, 255, 255, int(255 * base * self._reveal)), (17, 17, 17, int(255 * base * self._reveal))))
        p.drawText(rect, Qt.AlignLeft | Qt.AlignVCenter, self._title)


class ThinkingPanel(QWidget):
    """Thinking text of reasoning models: closed by default, opens when its header is clicked."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._text = ""
        self._active = False
        self._seconds = None
        self._open = False
        self.setStyleSheet("background:transparent;")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 4)
        lay.setSpacing(4)
        self.header = ThinkingHeader()
        self.header.clicked.connect(self._toggle)
        lay.addWidget(self.header, 0, Qt.AlignLeft)
        self.body = QLabel()
        self.body.setWordWrap(True)
        self.body.setTextFormat(Qt.PlainText)
        self.body.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.body.setStyleSheet("color:#9a9a9a;font-size:11px;background:transparent;"
                                "border-left:2px solid #3d3d3d;padding:2px 0 2px 10px;")
        self.body.setVisible(False)
        lay.addWidget(self.body)

    def set_state(self, text, active, seconds=None):
        self._text, self._seconds = text, seconds
        self._active = active
        if active:
            title = L("Düşünüyor")
        elif seconds:
            title = L("Düşünce süreci · {0:.0f} sn").format(max(1, seconds))
        else:
            title = L("Düşünce süreci")
        self.header.set_title(title)
        self.header.set_active(active)
        if self._open:
            self.body.setText(text)

    def _toggle(self):
        self._open = not self._open
        self.header.set_open(self._open)
        if not self._open:
            self.body.setVisible(False)
            return
        self.body.setText(self._text)
        self.body.setVisible(True)
        if ThinkingHeader.animations_enabled:
            effect = QGraphicsOpacityEffect(self.body)
            self.body.setGraphicsEffect(effect)
            fade = QPropertyAnimation(effect, b"opacity", self)
            fade.setDuration(200)
            fade.setStartValue(0.0)
            fade.setEndValue(1.0)
            # Removed after the animation so the effect does not blur the text
            fade.finished.connect(lambda: self.body.setGraphicsEffect(None))
            fade.start(QPropertyAnimation.DeleteWhenStopped)


class MessageBubble(QWidget):
    regenerate_requested = Signal()
    delete_requested     = Signal()
    speak_requested      = Signal()
    edit_confirmed       = Signal(str)

    def __init__(self, text, sender, parent=None):
        super().__init__(parent)
        self.sender = sender
        self._full_text = ""
        self._message_type = "text"
        self._message_data = None
        self._thinking_panel = None
        self._rendered = []      # parts on screen: [(part, widget)]
        self._outer = QVBoxLayout(self)
        self._outer.setSpacing(4)
        self.setStyleSheet("background:transparent;")

        if sender == "user":
            self._outer.setContentsMargins(0, 6, 0, 6)
        else:
            self._outer.setContentsMargins(0, 14, 0, 4)

        # "Assistant" label for AI messages
        if sender != "user":
            ai_lbl = QLabel(L("Asistan"))
            ai_lbl.setStyleSheet(
                f"color:{current_accent};font-size:11px;font-weight:bold;"
                "background:transparent;padding:0 0 4px 0;"
            )
            self._outer.addWidget(ai_lbl)

        self._content_widget = QWidget()
        self._content_widget.setStyleSheet("background:transparent;")
        self._content_layout = QVBoxLayout(self._content_widget)
        self._content_layout.setContentsMargins(0, 0, 0, 0)
        self._content_layout.setSpacing(4)
        self._render_content(text)

        content_row = QHBoxLayout()
        content_row.setContentsMargins(0, 0, 0, 0)
        content_row.setSpacing(0)
        if sender == "user":
            content_row.addStretch()
            content_row.addWidget(self._content_widget)
        else:
            content_row.addWidget(self._content_widget)

        content_frame = QFrame()
        content_frame.setStyleSheet("background:transparent;")
        content_frame.setLayout(content_row)
        self._outer.addWidget(content_frame)

        # Action bar — BELOW the content
        # Note: if setVisible(True) is called BEFORE the widget has a parent,
        # Windows can briefly show it as a separate top-level window
        # (a small "python" window flashing on screen) — so addWidget comes first
        # (which assigns the parent) and setVisible after it.
        self._action_bar = self._build_action_bar()
        self._outer.addWidget(self._action_bar)
        self._action_bar.setVisible(self.sender == "ai")

        self._edit_row = self._build_edit_row()
        self._edit_row.setVisible(False)
        self._outer.addWidget(self._edit_row)
        self.set_message_data(text, sender)
        self.apply_font_size(current_ui_font_size)

    @staticmethod
    def _visible_parts(text):
        return [p for p in parse_message(text) if p[0] == "code" or p[1].strip()]

    def _add_part(self, part):
        if part[0] == "code":
            widget = CodeBlock(part[1], part[2])
        else:
            widget = QLabel()
            widget.setWordWrap(True)
            widget.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.LinksAccessibleByMouse)
            widget.setOpenExternalLinks(True)
            if self.sender == "user":
                widget.setMaximumWidth(560)
                widget.setText(part[1].strip())
                widget.setStyleSheet(
                    "background:#2563eb;color:white;padding:12px 16px;"
                    "border-radius:18px;"
                )
            else:
                # Chat-app style: no bubble, full width, plain text
                widget.setMaximumWidth(16777215)
                widget.setTextFormat(Qt.RichText)
                widget.setText(markdown_to_html(part[1].strip()))
                widget.setStyleSheet(
                    "background:transparent;"
                    "color:#e6e6e6;"
                    "padding:0px;"
                    "border:none;"
                    "line-height:1.6;"
                )
            if self.label is None:
                self.label = widget
        self._content_layout.addWidget(widget)
        self._rendered.append((part, widget))
        return widget

    def _update_parts(self, text):
        """Refreshes only the last changed part while streaming; redrawing the whole message on every
        word locks the UI on long answers. Returns False if that is not possible."""
        rendered = self._rendered
        parts = self._visible_parts(text)
        same = 0
        while same < len(rendered) and same < len(parts) and rendered[same][0] == parts[same]:
            same += 1
        if not rendered or same < len(rendered) - 1:
            return False
        if same < len(rendered):
            old, widget = rendered[same]
            if same >= len(parts) or old[0] != parts[same][0] or old[2:] != parts[same][2:]:
                return False
            new = parts[same]
            if new[0] == "code":
                widget.set_code(new[1])
            else:
                widget.setText(markdown_to_html(new[1].strip()))
            rendered[same] = (new, widget)
            same += 1
        for part in parts[same:]:
            self._apply_font_to(self._add_part(part), current_ui_font_size)
        return True

    def _render_content(self, text):
        for i in reversed(range(self._content_layout.count())):
            w = self._content_layout.itemAt(i).widget()
            if w: w.setParent(None)
        self.label = None
        if isinstance(text, dict) and text.get("type") == "image":
            self._render_image_content(text)
            return
        if isinstance(text, dict):
            text = text.get("display_content") or text.get("content", text.get("text", ""))
        has_code = False
        has_text = False
        self._rendered = []
        for part in self._visible_parts(text):
            has_text = has_text or part[0] == "text"
            has_code = has_code or part[0] == "code"
            self._add_part(part)
        if self.label is None and (not has_code or not has_text):
            if not (has_code and not has_text):
                self.label = QLabel("")
                self.label.setWordWrap(True)
                self.label.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.LinksAccessibleByMouse)
                self.label.setOpenExternalLinks(True)
                if self.sender == "user":
                    self.label.setMaximumWidth(600)
                    self.label.setStyleSheet("background:#2563eb;color:white;padding:12px 16px;border-radius:18px;")
                else:
                    self.label.setMaximumWidth(9999)
                    self.label.setStyleSheet("background:transparent;color:#e6e6e6;padding:0px;border:none;")
                self._content_layout.addWidget(self.label)
        attachment_name = self._message_data.get("attachment_name") if isinstance(self._message_data, dict) else None
        if attachment_name:
            chip = AttachedFileChip(attachment_name, removable=False)
            self._content_layout.insertWidget(0, chip)
        images = self._message_data.get("images") if isinstance(self._message_data, dict) else None
        if images:
            self._content_layout.insertWidget(0, self._build_image_strip(images))

    def _build_image_strip(self, images):
        strip = QWidget()
        strip.setStyleSheet("background:transparent;")
        lay = QHBoxLayout(strip)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        lay.addStretch()
        for path in images:
            lbl = QLabel()
            pix = QPixmap(path) if os.path.exists(path) else QPixmap()
            if pix.isNull():
                lbl.setText(L("Resim bulunamadı"))
                lbl.setStyleSheet("color:#9a9a9a;font-size:10px;background:#242424;border-radius:10px;padding:8px;")
            else:
                side = 200 if len(images) == 1 else 120
                lbl.setPixmap(pix.scaled(side, side, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                lbl.setStyleSheet("background:transparent;border-radius:10px;")
                lbl.setCursor(Qt.PointingHandCursor)
                lbl.setToolTip(L("Büyütmek için tıkla"))
                def _open_image(_event, p=path):   # Qt expects no return value from this event
                    QDesktopServices.openUrl(QUrl.fromLocalFile(p))
                lbl.mousePressEvent = _open_image
            lay.addWidget(lbl)
        return strip

    def set_thinking(self, text, active=False, seconds=None):
        """The model's thinking text; a closed section above the answer."""
        # Hide the empty content and buttons until the answer starts
        waiting = active and not self._full_text
        self._content_widget.setVisible(not waiting)
        self._action_bar.setVisible(not waiting)
        panel = self._thinking_panel
        if panel is not None and _qt_deleted(panel):
            panel = None
        if not text and not active:
            if panel is not None:
                panel.setParent(None)
            self._thinking_panel = None
            return
        if panel is None:
            panel = ThinkingPanel()
            self._thinking_panel = panel
            self._outer.insertWidget(1, panel)   # right below the "Assistant" label
        panel.set_state(text, active, seconds)

    def set_notice(self, text):
        """Small note above the answer (e.g. the message was shortened)."""
        label = QLabel(text)
        label.setWordWrap(True)
        label.setStyleSheet("color:#fbbf24;font-size:11px;background:transparent;padding:0 0 4px 0;")
        self._outer.insertWidget(1, label)

    def set_sources(self, sources):
        """Document sections the answer relies on when chatting with documents; a click opens the document."""
        old = getattr(self, "_sources_widget", None)
        if old is not None and not _qt_deleted(old):
            old.setParent(None)
        self._sources_widget = None
        if not sources:
            return
        if isinstance(self._message_data, dict):
            self._message_data["sources"] = sources
        box = QWidget()
        box.setStyleSheet("background:transparent;")
        flow = FlowLayout(box, margin=0, spacing=6)
        title = QLabel(L("Kaynaklar"))
        title.setStyleSheet("color:#9a9a9a;font-size:10px;font-weight:bold;background:transparent;padding:4px 2px 0 0;")
        flow.addWidget(title)
        seen = set()
        for src in sources:
            key = (src.get("path"), src.get("page"))
            if key in seen:
                continue
            seen.add(key)
            text = f"[{src.get('n')}] {src.get('name', '')}"
            if src.get("page"):
                text += " · " + L("s. {0}").format(src["page"])
            btn = QPushButton(text)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setToolTip(src.get("path", ""))
            btn.setStyleSheet(
                "QPushButton{background:rgba(59,130,246,0.10);color:#8ab4ff;border:1px solid rgba(59,130,246,0.30);"
                "border-radius:9px;font-size:10px;padding:2px 9px;}"
                "QPushButton:hover{background:rgba(59,130,246,0.16);border-color:#3b82f6;}")
            path = src.get("path", "")
            btn.clicked.connect(lambda _=False, p=path: QDesktopServices.openUrl(QUrl.fromLocalFile(p)) if os.path.exists(p) else None)
            flow.addWidget(btn)
        idx = self._outer.indexOf(self._action_bar)
        self._outer.insertWidget(idx if idx >= 0 else self._outer.count(), box)
        self._sources_widget = box

    def _render_image_content(self, data):
        card = QFrame()
        card.setStyleSheet("background:#242424;border:1px solid #333333;border-radius:22px;")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(14, 14, 14, 14)
        card_layout.setSpacing(10)

        title_lbl = QLabel(L("Görsel Üretildi"))
        title_lbl.setStyleSheet("background:transparent;color:#e6e6e6;font-weight:bold;font-size:13px;")
        card_layout.addWidget(title_lbl)

        image_path = data.get("image_path", "")
        if image_path and os.path.exists(image_path):
            pixmap = QPixmap(image_path)
            if not pixmap.isNull():
                preview_lbl = QLabel()
                preview_lbl.setPixmap(pixmap.scaled(480, 480, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                preview_lbl.setStyleSheet("background:#1a1a1a;border-radius:16px;padding:4px;")
                preview_lbl.setAlignment(Qt.AlignCenter)
                card_layout.addWidget(preview_lbl)

        prompt_frame = QFrame()
        prompt_frame.setStyleSheet("background:#1a1a1a;border:none;border-radius:16px;")
        prompt_layout = QVBoxLayout(prompt_frame)
        prompt_layout.setContentsMargins(12, 10, 12, 10)
        prompt_layout.setSpacing(4)
        prompt_title = QLabel("Prompt")
        prompt_title.setStyleSheet("background:transparent;color:#9a9a9a;font-size:10px;font-weight:bold;")
        prompt_lbl = QLabel(data.get("prompt", ""))
        prompt_lbl.setWordWrap(True)
        prompt_lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)
        prompt_lbl.setStyleSheet("background:transparent;color:#e6e6e6;font-size:12px;")
        prompt_layout.addWidget(prompt_title)
        prompt_layout.addWidget(prompt_lbl)
        card_layout.addWidget(prompt_frame)

        meta_lbl = QLabel(f"{data.get('engine', '')} • {data.get('model', '')}")
        meta_lbl.setWordWrap(True)
        meta_lbl.setStyleSheet("background:transparent;color:#9a9a9a;font-size:11px;")
        card_layout.addWidget(meta_lbl)

        if data.get("status_text"):
            status_lbl = QLabel(data.get("status_text"))
            status_lbl.setStyleSheet("background:transparent;color:#9a9a9a;font-size:10px;")
            card_layout.addWidget(status_lbl)

        actions = QHBoxLayout()
        actions.setSpacing(8)
        save_btn = QPushButton(L("Kaydet"))
        save_btn.setCursor(Qt.PointingHandCursor)
        save_btn.setStyleSheet("background:#3b82f6;color:white;border:none;border-radius:12px;padding:8px 12px;font-size:11px;font-weight:bold;")
        save_btn.clicked.connect(lambda: self._save_generated_image_as(data))
        actions.addWidget(save_btn)
        folder_btn = QPushButton(L("Klasörde Aç"))
        folder_btn.setCursor(Qt.PointingHandCursor)
        folder_btn.setStyleSheet("background:transparent;color:#c8c8c8;border:1px solid #3d3d3d;border-radius:12px;padding:8px 12px;font-size:11px;")
        folder_btn.clicked.connect(lambda: self._open_generated_image_folder(data))
        actions.addWidget(folder_btn)
        actions.addStretch()
        card_layout.addLayout(actions)

        self._content_layout.addWidget(card)
        self.label = prompt_lbl

    def _save_generated_image_as(self, data):
        image_path = data.get("image_path", "")
        if not image_path or not os.path.exists(image_path):
            self.window().notify(L("Üretilen görsel dosyası bulunamadı."), "warning")
            return
        target, _ = QFileDialog.getSaveFileName(
            self,
            L("Görseli Kaydet"),
            os.path.basename(image_path),
            "PNG (*.png);;JPEG (*.jpg *.jpeg);;WEBP (*.webp);;" + L("Tüm Dosyalar") + " (*)",
        )
        if not target:
            return
        shutil.copy2(image_path, target)

    def _open_generated_image_folder(self, data):
        image_path = data.get("image_path", "")
        if not image_path or not os.path.exists(image_path):
            self.window().notify(L("Üretilen görsel dosyası bulunamadı."), "warning")
            return
        folder = os.path.dirname(image_path)
        try:
            os.startfile(folder)
        except Exception:
            subprocess.Popen(["explorer", folder])

    def set_message_data(self, data, sender=None):
        bubble_sender = sender or self.sender
        if isinstance(data, dict):
            message_data = _ensure_history_entry(data, sender=bubble_sender)
        else:
            role = "user" if bubble_sender == "user" else "assistant"
            message_data = _ensure_history_entry(role, data, bubble_sender)
        self.sender = sender or _history_sender(message_data)
        self._message_data = message_data
        self._message_type = message_data.get("type", "text")
        self._full_text = message_data.get("prompt", "") if self._message_type == "image" else message_data.get("content", "")
        if hasattr(self, "_action_bar"):
            self._action_bar.setParent(None)
            self._action_bar = self._build_action_bar()
            self._outer.insertWidget(self._outer.count() - 1, self._action_bar)
            self._action_bar.setVisible(self.sender == "ai")
        self._render_content(message_data)
        if self.sender == "user":
            self._edit_row.setVisible(False)
        else:
            self.set_sources(message_data.get("sources") or [])
            if message_data.get("thinking"):
                self.set_thinking(message_data["thinking"], False, message_data.get("thinking_seconds"))
        self.apply_font_size(current_ui_font_size)

    def _apply_font_to(self, widget, size):
        if isinstance(widget, QLabel):
            widget.setFont(QFont("Segoe UI", size))
        elif isinstance(widget, CodeBlock):
            widget.apply_font_size(size)

    def apply_font_size(self, size: int):
        for i in range(self._content_layout.count()):
            self._apply_font_to(self._content_layout.itemAt(i).widget(), size)
        self._edit_input.setFont(QFont("Segoe UI", max(10, size - 1)))

    def _build_action_bar(self):
        bar = QWidget()
        bar.setStyleSheet("background:transparent;")
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(4, 0, 4, 0)
        bl.setSpacing(4)
        if self.sender == "ai":
            self._copy_btn = SvgButton("copy", L("Kopyala"), icon_size=12, icon_color="#9a9a9a")
            self._copy_btn.setCursor(Qt.PointingHandCursor)
            self._copy_btn.setFixedHeight(22)
            self._copy_btn.setStyleSheet("background:transparent;color:#9a9a9a;border:1px solid #3d3d3d;border-radius:5px;font-size:10px;padding:0 8px;")
            self._copy_btn.clicked.connect(self._copy_text)
            bl.addWidget(self._copy_btn)
            if self._message_type == "text":
                self._speak_btn = SvgButton("volume-2", L("Sesli oku"), icon_size=12, icon_color="#9a9a9a")
                self._speak_btn.setCursor(Qt.PointingHandCursor)
                self._speak_btn.setFixedHeight(22)
                self._speak_btn.setStyleSheet("background:transparent;color:#9a9a9a;border:1px solid #3d3d3d;border-radius:5px;font-size:10px;padding:0 8px;")
                self._speak_btn.clicked.connect(self.speak_requested.emit)
                bl.addWidget(self._speak_btn)
                self._regen_btn = SvgButton("rotate-ccw", L("Yeniden Üret"), icon_size=12, icon_color="#9a9a9a")
                self._regen_btn.setCursor(Qt.PointingHandCursor)
                self._regen_btn.setFixedHeight(22)
                self._regen_btn.setStyleSheet("background:transparent;color:#9a9a9a;border:1px solid #3d3d3d;border-radius:5px;font-size:10px;padding:0 8px;")
                self._regen_btn.clicked.connect(self.regenerate_requested.emit)
                bl.addWidget(self._regen_btn)
            self._del_btn = SvgButton("trash-2", L("Sil"), icon_size=12, icon_color="#f87171")
            self._del_btn.setCursor(Qt.PointingHandCursor)
            self._del_btn.setFixedHeight(22)
            self._del_btn.setStyleSheet("background:transparent;color:#f87171;border:1px solid rgba(248,113,113,0.35);border-radius:5px;font-size:10px;padding:0 8px;")
            self._del_btn.clicked.connect(self.delete_requested.emit)
            bl.addWidget(self._del_btn)
            self._stats_lbl = QLabel("")
            self._stats_lbl.setStyleSheet("background:transparent;color:#9a9a9a;font-size:10px;")
            self._stats_lbl.setVisible(False)
            bl.addWidget(self._stats_lbl)
        bl.addStretch()
        wrapper = QWidget()
        wrapper.setStyleSheet("background:transparent;")
        wl = QHBoxLayout(wrapper)
        wl.setContentsMargins(0, 0, 0, 0)
        if self.sender == "user":
            wl.addStretch(); wl.addWidget(bar)
        else:
            wl.addWidget(bar); wl.addStretch()
        return wrapper

    def _build_edit_row(self):
        row = QWidget()
        row.setStyleSheet("background:transparent;")
        rl = QHBoxLayout(row)
        rl.setContentsMargins(4, 2, 4, 2)
        rl.setSpacing(6)
        self._edit_input = QLineEdit()
        self._edit_input.setStyleSheet("background:#242424;color:white;border:1px solid #3b82f6;border-radius:10px;padding:6px 10px;font-size:11px;")
        self._edit_input.returnPressed.connect(self._confirm_edit)
        rl.addWidget(self._edit_input)
        ok_btn = SvgButton("check", L("Gönder"), icon_size=13, icon_color="#ffffff")
        ok_btn.setCursor(Qt.PointingHandCursor)
        ok_btn.setFixedHeight(28)
        ok_btn.setStyleSheet("background:#3b82f6;color:white;border:none;border-radius:8px;font-size:10px;padding:0 10px;")
        ok_btn.clicked.connect(self._confirm_edit)
        rl.addWidget(ok_btn)
        cancel_btn = SvgButton("x", L("İptal"), icon_size=13, icon_color="#9a9a9a")
        cancel_btn.setCursor(Qt.PointingHandCursor)
        cancel_btn.setFixedHeight(28)
        cancel_btn.setStyleSheet("background:transparent;color:#9a9a9a;border:1px solid #3d3d3d;border-radius:8px;font-size:10px;padding:0 10px;")
        cancel_btn.clicked.connect(self._cancel_edit)
        rl.addWidget(cancel_btn)
        wrapper = QWidget()
        wrapper.setStyleSheet("background:transparent;")
        wl = QHBoxLayout(wrapper)
        wl.setContentsMargins(0, 0, 0, 0)
        wl.addStretch(); wl.addWidget(row)
        return wrapper

    def _open_edit(self):
        self._edit_input.setText(self._full_text)
        self._edit_row.setVisible(True)
        self._action_bar.setVisible(False)
        self._edit_input.setFocus()
        self._edit_input.selectAll()

    def _confirm_edit(self):
        new_text = self._edit_input.text().strip()
        if new_text and new_text != self._full_text:
            self._full_text = new_text
            self._render_content(new_text)
            self.apply_font_size(current_ui_font_size)
            self.edit_confirmed.emit(new_text)
        self._edit_row.setVisible(False)

    def _cancel_edit(self):
        self._edit_row.setVisible(False)

    def set_speaking(self, on):
        btn = getattr(self, "_speak_btn", None)
        if btn is None or _qt_deleted(btn):
            return
        if on:
            btn.set_icon("square", SETTINGS_ACCENT)
            btn.setText(L("Durdur"))
            btn.setStyleSheet("background:rgba(59,130,246,0.16);color:#8ab4ff;border:1px solid " + SETTINGS_ACCENT + ";border-radius:5px;font-size:10px;padding:0 8px;")
        else:
            btn.set_icon("volume-2", "#9a9a9a")
            btn.setText(L("Sesli oku"))
            btn.setStyleSheet("background:transparent;color:#9a9a9a;border:1px solid #3d3d3d;border-radius:5px;font-size:10px;padding:0 8px;")

    def _copy_text(self):
        QApplication.clipboard().setText(self._full_text)
        self._copy_btn.set_icon("check", "#4ade80")
        self._copy_btn.setText(L("Kopyalandı!"))
        QTimer.singleShot(2000, lambda: (self._copy_btn.set_icon("copy", "#9a9a9a"), self._copy_btn.setText(L("Kopyala"))))

    def setText(self, text):
        if isinstance(text, dict):
            self.set_message_data(text)
            return
        self._message_type = "text"
        self._full_text = text
        self._message_data = _ensure_history_entry("user" if self.sender == "user" else "assistant", text, self.sender)
        if self.sender != "user" and self._update_parts(text):
            return
        if self.label is None or self._message_type != "text":
            self._render_content(text)
        elif "```" not in text:
            if self.sender == "user":
                self.label.setText(text)
            else:
                self.label.setTextFormat(Qt.RichText)
                self.label.setText(markdown_to_html(text))
        else:
            self._render_content(text)
        self.apply_font_size(current_ui_font_size)

    def set_generation_stats(self, token_count: int, duration_seconds: float):
        if not hasattr(self, "_stats_lbl"):
            return
        self._stats_lbl.setText(f"{token_count} token · {duration_seconds:.1f}" + L("sn"))
        self._stats_lbl.setVisible(True)

    def enterEvent(self, event):
        super().enterEvent(event)

    def leaveEvent(self, event):
        super().leaveEvent(event)


# ===================== THEME =====================
THEMES = {
    "Koyu": {"bg":"#1e1e1e","bg_panel":"#171717","bg_input":"#242424","bg_bubble_ai":"#2c2c2c",
              "text":"#ffffff","text_muted":"#9a9a9a","border":"#3d3d3d","scrollbar":"#3d3d3d",
              "scrollhover":"#5a5a5a","user_bubble":"#2563eb","code_bg":"#121212","code_border":"#3d3d3d","code_header":"#171717"},
}

ACCENT_COLORS = {
    "Mavi":"#3b82f6",
}

# Colour of switches, the selected tab and the focus frame on the Settings screen
SETTINGS_ACCENT = "#3b82f6"

current_theme  = THEMES["Koyu"]
current_accent = ACCENT_COLORS["Mavi"]
current_ui_font_size = 11

# The light theme keeps the dark theme's tokens: every colour is swapped as it is applied (see below)
THEMES["Açık"] = dict(THEMES["Koyu"])


def _saved_theme():
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            name = json.load(f).get("theme")
        return name if name in THEMES else "Koyu"
    except Exception:
        return "Koyu"


# Chosen once at start: switching the theme restarts the app
THEME_NAME = _saved_theme()
LIGHT_THEME = THEME_NAME == "Açık"

# ── Light theme: white, black and green ──
# The UI is written with dark colours. In the light theme each colour is replaced while a style is set,
# by what the property paints: background, text or border.
# Soft surfaces instead of pure white: the page is off-white, the sidebar a step darker,
# cards and the message box a step lighter so they stand out.
_LIGHT_BG = {
    "#1e1e1e": "#f3f4f1", "#171717": "#e6e9e3", "#1a1a1a": "#fafbf9", "#121212": "#fafbf9",
    "#242424": "#fafbf9", "#2c2c2c": "#e3e7e0", "#333333": "#dce0d9", "#3d3d3d": "#d0d6cd",
    "#4a4a4a": "#c2c9bf", "#5a5a5a": "#b1b9ae", "#6f6f6f": "#98a095",
    "#3b82f6": "#16a34a", "#2563eb": "#15803d", "#4d90ff": "#22c55e", "#8ab4ff": "#16a34a",
    "#cfe0ff": "#dcfce7", "#e8f0ff": "#f0fdf4",
}
_LIGHT_FG = {
    "#ffffff": "#111111", "#e6e6e6": "#1d221e", "#d4d4d4": "#2a302b", "#c8c8c8": "#3a413b",
    "#9a9a9a": "#5d655e", "#6f6f6f": "#7e867f", "#4a4a4a": "#9ba39c", "#3d3d3d": "#b9c0ba",
    "#333333": "#c9cfca",
    "#3b82f6": "#15803d", "#2563eb": "#166534", "#4d90ff": "#16a34a", "#8ab4ff": "#15803d",
    "#cfe0ff": "#14532d", "#e8f0ff": "#14532d",
    "#4ade80": "#15803d", "#10b981": "#047857", "#f87171": "#dc2626", "#ef4444": "#dc2626",
    "#fbbf24": "#b45309", "#f59e0b": "#b45309", "#fb923c": "#c2410c", "#f97316": "#c2410c",
    "#a78bfa": "#7c3aed", "#c4a8ff": "#6d28d9",
}
_LIGHT_BORDER = {
    "#3d3d3d": "#d3d9d0", "#333333": "#dce1d9", "#4a4a4a": "#c2c9bf", "#5a5a5a": "#b1b9ae",
    "#2c2c2c": "#dfe3dc", "#242424": "#e1e5de", "#1e1e1e": "#dfe3dc", "#1a1a1a": "#dfe3dc",
    "#3b82f6": "#16a34a", "#2563eb": "#15803d", "#4d90ff": "#22c55e", "#8ab4ff": "#16a34a",
}
# Text on these backgrounds stays white
_LIGHT_STRONG_BG = ("#3b82f6", "#2563eb", "#4d90ff", "#ef4444", "#dc2626", "#f87171")
_LIGHT_RGB = {(255, 255, 255): (0, 0, 0), (59, 130, 246): (22, 163, 74)}
_COLOR_RE = re.compile(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b|rgba?\([^)]*\)|\bwhite\b", re.I)
_CSS_BLOCK_RE = re.compile(r"\{([^{}]*)\}")
_light_css_cache = {}
_dark_islands = 0       # > 0 while a widget that stays dark (code block) is being built


def _light_color(token, table):
    low = token.lower()
    if low.startswith("rgb"):
        parts = [p.strip() for p in low[low.index("(") + 1:-1].split(",")]
        try:
            rgb = tuple(int(p) for p in parts[:3])
        except ValueError:
            return token
        if rgb not in _LIGHT_RGB:
            return token
        new = ",".join(str(v) for v in _LIGHT_RGB[rgb])
        return f"rgba({new},{parts[3]})" if len(parts) > 3 else f"rgb({new})"
    if low == "white":
        low = "#ffffff"
    if len(low) == 4:
        low = "#" + "".join(c * 2 for c in low[1:])
    return table.get(low, token)


def _light_decls(text):
    decls = text.split(";")
    background = next((d.split(":", 1)[1].lower() for d in decls
                       if ":" in d and d.split(":", 1)[0].strip().lower() in ("background", "background-color")), "")
    keep_text = any(c in background for c in _LIGHT_STRONG_BG)
    out = []
    for d in decls:
        if ":" not in d:
            out.append(d)
            continue
        prop, value = d.split(":", 1)
        name = prop.strip().lower()
        if name in ("color", "selection-color"):
            if keep_text:
                out.append(d)
                continue
            table = _LIGHT_FG
        elif name.startswith(("border", "outline")):
            table = _LIGHT_BORDER
        else:
            table = _LIGHT_BG
        out.append(prop + ":" + _COLOR_RE.sub(lambda m: _light_color(m.group(0), table), value))
    return ";".join(out)


def _light_css(css):
    cached = _light_css_cache.get(css)
    if cached is None:
        cached = (_CSS_BLOCK_RE.sub(lambda m: "{" + _light_decls(m.group(1)) + "}", css)
                  if "{" in css else _light_decls(css))
        if len(_light_css_cache) < 8000:
            _light_css_cache[css] = cached
    return cached


def _in_dark_island(widget):
    while widget is not None:
        if getattr(widget, "_dark_island", False):
            return True
        widget = widget.parentWidget()
    return False


def _pc(dark, light):
    """Colour for hand-painted widgets: (r, g, b[, a]) of each theme."""
    return QColor(*(light if LIGHT_THEME else dark))


if LIGHT_THEME:
    _plain_set_style_sheet = QWidget.setStyleSheet

    def _themed_set_style_sheet(self, css):
        if css and not _dark_islands and not _in_dark_island(self):
            css = _light_css(css)
        _plain_set_style_sheet(self, css)

    QWidget.setStyleSheet = _themed_set_style_sheet

    _plain_svg_pixmap = _svg_pixmap

    def _svg_pixmap(name, size, color="#ffffff"):
        if not _dark_islands and color.lower() != "white":
            color = _light_color(color, _LIGHT_FG)
        return _plain_svg_pixmap(name, size, color)

    def _keep_dark(method):
        def run(self, *args, **kwargs):
            global _dark_islands
            dark = isinstance(self, CodeBlock) or _in_dark_island(self)
            _dark_islands += dark
            try:
                return method(self, *args, **kwargs)
            finally:
                _dark_islands -= dark
        return run

    CodeBlock._dark_island = True
    CodeBlock.__init__ = _keep_dark(CodeBlock.__init__)
    SvgButton._refresh_icon = _keep_dark(SvgButton._refresh_icon)
    SvgLabel._refresh = _keep_dark(SvgLabel._refresh)

    _dark_markdown_to_html = markdown_to_html

    def markdown_to_html(*args, **kwargs):
        html = _dark_markdown_to_html(*args, **kwargs)
        html = re.sub(r'style="([^"]*)"', lambda m: 'style="' + _light_decls(m.group(1)) + '"', html)
        return html.replace("bgcolor=#2c2c2c", "bgcolor=#eaede9")


def build_app_stylesheet(theme: dict, accent: str) -> str:
    return f"""
        QWidget {{ background-color: {theme['bg']}; color: {theme['text']}; }}
        QScrollBar:vertical {{ background: {theme['bg']}; width: 10px; margin: 0px; border-radius: 5px; }}
        QScrollBar::handle:vertical {{ background: {theme['scrollbar']}; min-height: 30px; border-radius: 5px; }}
        QScrollBar::handle:vertical:hover {{ background: {theme['scrollhover']}; }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; }}
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
        QLineEdit {{ background: {theme['bg_input']}; color: {theme['text']}; border: 1px solid {theme['border']}; border-radius: 8px; padding: 6px; }}
        QLineEdit:focus {{ border-color: {accent}; }}
        QPushButton {{ background: {theme['bg_input']}; color: {theme['text']}; border: 1px solid {theme['border']}; border-radius: 8px; padding: 6px 12px; }}
        QPushButton:hover {{ border-color: {accent}; }}
        QComboBox {{ background: {theme['bg_input']}; color: {theme['text']}; border: 1px solid {theme['border']}; border-radius: 8px; padding: 4px 8px; }}
        QComboBox::drop-down {{ border: none; }}
        QComboBox QAbstractItemView {{ background: {theme['bg_input']}; color: {theme['text']}; selection-background-color: {accent}; }}
        QSlider::groove:horizontal {{ background: #333333; height: 4px; border-radius: 2px; }}
        QSlider::handle:horizontal {{ background: {accent}; width: 14px; height: 14px; margin: -5px 0; border-radius: 7px; }}
        QSlider::sub-page:horizontal {{ background: {accent}; border-radius: 2px; }}
    """


# ===================== IMAGE UNDERSTANDING & CHATTING WITH DOCUMENTS =====================
try:
    from llama_cpp.llama_chat_format import MTMDChatHandler
    HAS_MTMD = True
except Exception:
    MTMDChatHandler = None
    HAS_MTMD = False

try:
    from llama_cpp.llama_chat_format import Jinja2ChatFormatter
except Exception:
    Jinja2ChatFormatter = None


class _ClosedThinkFormatter(Jinja2ChatFormatter or object):
    """With thinking off: closes the opening tag at once on models whose template has no off switch."""

    def __call__(self, **kwargs):
        result = super().__call__(**kwargs)
        prompt = result.prompt.rstrip()
        for opener, closer in _THINK_TAGS:
            if prompt.endswith(opener):
                result.prompt = f"{prompt}\n{closer}\n\n"
        return result


if HAS_MTMD:
    # The vision component (mtmd/clip) logs verbosely to the terminal for each image by default
    # ("add_text", "encoding image slice" …). Hooked to llama-cpp's own logger only errors show.
    try:
        import logging as _logging
        import llama_cpp.mtmd_cpp as _mtmd_cpp
        from llama_cpp._logger import llama_log_callback as _llama_log_callback
        _logging.getLogger("llama-cpp-python").setLevel(_logging.ERROR)
        _mtmd_cpp.mtmd_log_set(_llama_log_callback, ctypes.c_void_p(0))
        _mtmd_cpp.mtmd_helper_log_set(_llama_log_callback, ctypes.c_void_p(0))
    except Exception:
        pass

try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    np = None
    HAS_NUMPY = False

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}
DOC_EXTS = TEXT_FILE_EXTS | {".pdf", ".docx"}
MEDIA_DIR = os.path.join(CHATS_DIR, "_media")          # copies of images added to chats
DOCS_CACHE_DIR = os.path.join(CHATS_DIR, "_docs")      # vector cache of document chunks
IMAGE_MAX_SIDE = 1024        # the model shrinks images anyway; large screenshots must not fill the context
IMAGE_TOKEN_ESTIMATE = 1100  # tokens one image takes in the context (cautious estimate)
DOC_CONTEXT_TOKENS = 2400    # upper limit of document text added to one question
EMBED_MODEL = {
    "name": "EmbeddingGemma 300M",
    "filename": "embeddinggemma-300M-Q8_0.gguf",
    "url": "https://huggingface.co/ggml-org/embeddinggemma-300M-GGUF/resolve/main/embeddinggemma-300M-Q8_0.gguf",
    "gb": 0.33,
    "query": "task: search result | query: {0}",
    "doc": "title: {1} | text: {0}",
}
EMBED_MODEL_PATH = os.path.join(BASE_DIR, "models", "embedding", EMBED_MODEL["filename"])

_QUANT_SUFFIX_RE = re.compile(r"[-_.](?:i1-)?(?:IQ\d_[A-Z]+|Q\d_K(?:_[SML])?|Q\d_\d|F16|BF16|MXFP4)$", re.I)


def _vision_dir():
    return os.path.join(AI_MODELS_DIR, "_vision")


def _is_aux_gguf(filename):
    """Vision module (mmproj) files are not chat models on their own; they stay out of the lists."""
    return "mmproj" in os.path.basename(filename).lower()


def _vision_target_path(model_path):
    stem = os.path.splitext(os.path.basename(model_path))[0]
    return os.path.join(_vision_dir(), stem + ".mmproj.gguf")


def _find_mmproj_for(model_path):
    """Finds the model's vision module: the copy the app downloaded first, then an mmproj file beside the model."""
    if not model_path:
        return None
    own = _vision_target_path(model_path)
    if os.path.exists(own):
        return own
    stem = os.path.splitext(os.path.basename(model_path))[0]
    base = _QUANT_SUFFIX_RE.sub("", stem).lower()
    folder = os.path.dirname(model_path)
    try:
        for f in sorted(os.listdir(folder)):
            fl = f.lower()
            if fl.endswith(".gguf") and "mmproj" in fl and base in fl:
                return os.path.join(folder, f)
    except OSError:
        pass
    return None


def _native_safe_path(path):
    """llama.cpp's vision module (mtmd/clip) cannot open non-ASCII paths on Windows, such as a
    localized Desktop folder. Tries the Windows short (8.3) path first; failing that it copies the file to an ASCII folder."""
    if not path or path.isascii() or os.name != "nt":
        return path
    try:
        buf = ctypes.create_unicode_buffer(1024)
        if ctypes.windll.kernel32.GetShortPathNameW(path, buf, 1024) and buf.value.isascii():
            return buf.value
    except Exception:
        pass
    for root in (tempfile.gettempdir(), os.environ.get("PUBLIC", ""), os.environ.get("SystemDrive", "C:") + "\\"):
        cache_dir = os.path.join(root, "DeskLLM_cache")
        if not cache_dir.isascii():
            continue
        try:
            target = os.path.join(cache_dir, hashlib.sha1(path.encode("utf-8")).hexdigest()[:12] + "_" +
                                  (os.path.basename(path) if os.path.basename(path).isascii() else "module.gguf"))
            if not (os.path.exists(target) and os.path.getsize(target) == os.path.getsize(path)):
                os.makedirs(cache_dir, exist_ok=True)
                shutil.copyfile(path, target)
            return target
        except OSError:
            continue
    return path


def _store_image(src_path=None, qimage=None):
    """Shrinks the image and copies it under chats/_media, so images survive saving the chat."""
    img = qimage if qimage is not None else QImage(src_path)
    if img.isNull():
        raise ValueError(L("Resim açılamadı."))
    if max(img.width(), img.height()) > IMAGE_MAX_SIDE:
        img = img.scaled(IMAGE_MAX_SIDE, IMAGE_MAX_SIDE, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    os.makedirs(MEDIA_DIR, exist_ok=True)
    alpha = img.hasAlphaChannel()
    path = os.path.join(MEDIA_DIR, uuid.uuid4().hex + (".png" if alpha else ".jpg"))
    if not img.save(path, "PNG" if alpha else "JPG", -1 if alpha else 90):
        raise ValueError(L("Resim kaydedilemedi."))
    return path


_WARMUP_IMAGE_URL = None


def _warmup_image_url():
    """64×64 white PNG that warms up the vision module (made once)."""
    global _WARMUP_IMAGE_URL
    if _WARMUP_IMAGE_URL is None:
        img = QImage(64, 64, QImage.Format_RGB32)
        img.fill(QColor("white"))
        data = QByteArray()
        buf = QBuffer(data)
        buf.open(QIODevice.WriteOnly)
        img.save(buf, "PNG")
        _WARMUP_IMAGE_URL = "data:image/png;base64," + base64.b64encode(bytes(data)).decode()
    return _WARMUP_IMAGE_URL


def _norm_path(path):
    return os.path.normcase(os.path.abspath(path))


def _doc_cache_path(path):
    st = os.stat(path)
    key = f"{os.path.abspath(path)}|{st.st_size}|{int(st.st_mtime)}|{EMBED_MODEL['filename']}"
    return os.path.join(DOCS_CACHE_DIR, hashlib.sha1(key.encode("utf-8")).hexdigest() + ".npz")


def _image_data_url(path):
    mime = "image/png" if path.lower().endswith(".png") else "image/jpeg"
    with open(path, "rb") as f:
        return f"data:{mime};base64," + base64.b64encode(f.read()).decode()


def _extract_doc_pages(path):
    """[(page number or None, text)] — page by page, so PDFs can be cited."""
    if os.path.splitext(path)[1].lower() == ".pdf":
        if not HAS_PYPDF:
            raise RuntimeError(L("pypdf kurulu değil: pip install pypdf"))
        reader = pypdf.PdfReader(path)
        return [(i + 1, page.extract_text() or "") for i, page in enumerate(reader.pages)]
    return [(None, read_file_text(path))]


def _chunk_text(text, size=900, overlap=150):
    """Splits text into overlapping chunks of ~size characters, respecting paragraph and sentence limits."""
    text = re.sub(r"[ \t ]+", " ", text or "")
    pieces = []
    for para in re.split(r"\n\s*\n", text):
        para = para.strip()
        if not para:
            continue
        for sent in (re.split(r"(?<=[.!?…])\s+", para) if len(para) > size else [para]):
            while len(sent) > size:
                cut = sent.rfind(" ", 0, size)
                cut = cut if cut > size // 2 else size
                pieces.append(sent[:cut])
                sent = sent[cut:].lstrip()
            if sent:
                pieces.append(sent)
    chunks, cur = [], ""
    for p in pieces:
        if cur and len(cur) + len(p) + 1 > size:
            chunks.append(cur)
            tail = cur[-overlap:]
            cur = (tail[tail.find(" ") + 1:] if " " in tail else "") + " " + p
        else:
            cur = f"{cur}\n{p}" if cur else p
    if cur.strip():
        chunks.append(cur.strip())
    return chunks


_SEARCH_STOPWORDS = {
    "ve", "ile", "bir", "bu", "şu", "da", "de", "mi", "mı", "mu", "mü", "ne", "için", "gibi", "olan", "çok",
    "daha", "en", "ama", "veya", "ya", "ki", "o", "ben", "sen", "biz", "siz", "the", "a", "an", "of", "to",
    "and", "or", "in", "on", "is", "are", "for", "what", "how", "nedir", "nasıl", "hangi", "kaç", "var", "yok",
}


def _tr_lower(s):
    return s.replace("I", "ı").replace("İ", "i").lower()


def _search_terms(text):
    """Terms for keyword search; the first 6 letters instead of a stem, so Turkish suffixes do not break matching."""
    return [w[:6] for w in re.findall(r"\w+", _tr_lower(text))
            if (len(w) > 1 or w.isdigit()) and w not in _SEARCH_STOPWORDS]


class DocumentStore:
    """Documents added to a chat: chunks, meaning vectors (if any) and keyword search (BM25)."""

    def __init__(self):
        self.docs = []   # {"path","name","chunks":[{"text","page"}],"vecs": ndarray|None,"error": str|None}
        self._index = None

    def __bool__(self):
        return any(d["chunks"] for d in self.docs)

    def paths(self):
        return [d["path"] for d in self.docs]

    def has(self, path):
        return any(os.path.abspath(d["path"]) == os.path.abspath(path) for d in self.docs)

    def put(self, doc):
        self.docs = [d for d in self.docs if os.path.abspath(d["path"]) != os.path.abspath(doc["path"])] + [doc]
        self._index = None

    def remove(self, path):
        self.docs = [d for d in self.docs if os.path.abspath(d["path"]) != os.path.abspath(path)]
        self._index = None

    def clear(self):
        self.docs = []
        self._index = None

    def n_chunks(self):
        return sum(len(d["chunks"]) for d in self.docs)

    def total_chars(self):
        return sum(len(d.get("full_text") or "") for d in self.docs)

    def _build(self):
        flat = [(d, c) for d in self.docs for c in d["chunks"]]
        terms = [_search_terms(c["text"]) for _, c in flat]
        df = {}
        for ts in terms:
            for t in set(ts):
                df[t] = df.get(t, 0) + 1
        vec_rows = []
        for d in self.docs:
            if d.get("vecs") is not None and len(d["vecs"]) == len(d["chunks"]):
                vec_rows.append(d["vecs"])
            else:
                vec_rows = None
                break
        mat = np.vstack(vec_rows) if (HAS_NUMPY and vec_rows) else None
        self._index = {"flat": flat, "terms": terms, "df": df, "mat": mat,
                       "avgdl": (sum(len(t) for t in terms) / len(terms)) if terms else 1.0}

    def has_vectors(self):
        if self._index is None:
            self._build()
        return self._index["mat"] is not None

    def search(self, query, query_vec=None, k=8):
        """Blends keyword search and (if any) meaning search results by rank fusion (RRF)."""
        if self._index is None:
            self._build()
        idx = self._index
        n = len(idx["flat"])
        if not n:
            return []
        q_terms = _search_terms(query)
        bm = [0.0] * n
        if q_terms:
            k1, b, N = 1.5, 0.75, n
            for i, ts in enumerate(idx["terms"]):
                dl = len(ts) or 1
                tf = {}
                for t in ts:
                    tf[t] = tf.get(t, 0) + 1
                s = 0.0
                for t in q_terms:
                    f = tf.get(t)
                    if f:
                        idf = math.log(1 + (N - idx["df"][t] + 0.5) / (idx["df"][t] + 0.5))
                        s += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * dl / idx["avgdl"]))
                bm[i] = s
        fused = [0.0] * n
        ranked_bm = sorted(range(n), key=lambda i: -bm[i])
        for r, i in enumerate(ranked_bm):
            if bm[i] > 0:
                fused[i] += 1.0 / (60 + r)
        if query_vec is not None and idx["mat"] is not None:
            sims = idx["mat"] @ query_vec
            for r, i in enumerate(np.argsort(-sims)):
                fused[int(i)] += 1.0 / (60 + r)
        order = sorted((i for i in range(n) if fused[i] > 0), key=lambda i: -fused[i])
        return [idx["flat"][i] for i in order[:k]]


def _embed_normalized(embedder, text):
    v = np.asarray(embedder.embed(text), dtype=np.float32)
    if v.ndim > 1:          # average of token vectors on models that do no pooling
        v = v.mean(axis=0)
    norm = float(np.linalg.norm(v)) or 1.0
    return v / norm


class EmbedLoadThread(QThread):
    """Loads the small embedding model for document search in the background (on the CPU; the graphics card stays with the chat model)."""
    finished = Signal(object)
    error = Signal(str)

    def run(self):
        try:
            emb = Llama(model_path=EMBED_MODEL_PATH, embedding=True, n_ctx=2048, n_gpu_layers=0,
                        n_threads=max(2, (os.cpu_count() or 4) // 2), verbose=False)
            self.finished.emit(emb)
        except Exception as e:
            self.error.emit(f"{type(e).__name__}: {e}")


class DocIndexThread(QThread):
    """Reads documents, splits them into chunks and (with an embedding model) turns the chunks into vectors."""
    progress = Signal(str, int, int)    # path, chunks done, total chunks
    doc_ready = Signal(object)
    doc_failed = Signal(str, str)

    def __init__(self, paths, embedder=None, lock=None):
        super().__init__()
        self.paths = list(paths)
        self.embedder = embedder
        self.lock = lock or threading.Lock()
        self._stop = False

    def stop(self):
        self._stop = True

    def run(self):
        for path in self.paths:
            if self._stop:
                return
            name = os.path.basename(path)
            try:
                pages = _extract_doc_pages(path)
                chunks = [{"text": c, "page": p} for p, t in pages for c in _chunk_text(t)]
                if not chunks:
                    raise ValueError(L("Dosyadan metin çıkarılamadı."))
                vecs = None
                if self.embedder is not None and HAS_NUMPY:
                    cache = _doc_cache_path(path)
                    if os.path.exists(cache):
                        try:
                            data = np.load(cache)
                            if data["vecs"].shape[0] == len(chunks):
                                vecs = data["vecs"]
                        except Exception:
                            vecs = None
                    if vecs is None:
                        rows = []
                        title = os.path.splitext(name)[0]
                        for i, c in enumerate(chunks):
                            if self._stop:
                                return
                            with self.lock:
                                rows.append(_embed_normalized(self.embedder, EMBED_MODEL["doc"].format(c["text"], title)))
                            if i % 4 == 0 or i == len(chunks) - 1:
                                self.progress.emit(path, i + 1, len(chunks))
                        vecs = np.vstack(rows).astype(np.float32)
                        try:
                            os.makedirs(DOCS_CACHE_DIR, exist_ok=True)
                            np.savez_compressed(cache, vecs=vecs)
                        except OSError:
                            pass
                full_text = "\n\n".join(t.strip() for _, t in pages if t and t.strip())
                self.doc_ready.emit({"path": path, "name": name, "chunks": chunks, "vecs": vecs,
                                     "full_text": full_text, "error": None})
            except Exception as e:
                self.doc_failed.emit(path, str(e))


class AttachedImageChip(QWidget):
    """Image waiting to be sent, above the message box."""
    removed = Signal()

    def __init__(self, image_path, parent=None):
        super().__init__(parent)
        self.image_path = image_path
        self.setFixedHeight(52)
        self.setMaximumWidth(150)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(8)
        thumb = QLabel()
        thumb.setFixedSize(40, 40)
        pix = QPixmap(image_path)
        if not pix.isNull():
            thumb.setPixmap(pix.scaled(40, 40, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation).copy(0, 0, 40, 40))
        thumb.setStyleSheet("border-radius:8px;background:#1a1a1a;")
        lay.addWidget(thumb)
        lbl = QLabel(L("Resim"))
        lbl.setStyleSheet("background:transparent;color:#e6e6e6;font-size:11px;")
        lay.addWidget(lbl)
        close_btn = SvgButton("x", icon_size=12, icon_color="#9a9a9a")
        close_btn.setFixedSize(20, 20)
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setStyleSheet("QPushButton{background:transparent;border:none;border-radius:10px;}"
                                "QPushButton:hover{background:#3d3d3d;}")
        close_btn.clicked.connect(lambda: (self.removed.emit(), self.setParent(None)))
        lay.addWidget(close_btn, 0, Qt.AlignTop)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(f"AttachedImageChip{{background:{current_theme['bg_input']};"
                           f"border:1px solid {current_theme['border']};border-radius:12px;}}")


class DocChip(QWidget):
    """The chat's documents (one summary card): document count, preparation state; a click opens the management menu.
    Unlike images, documents stay after sending and remain a source for questions throughout the chat."""
    clicked = Signal()
    remove_all = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(52)
        self.setMinimumWidth(190)
        self.setMaximumWidth(280)
        self.setCursor(Qt.PointingHandCursor)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 8, 8, 8)
        lay.setSpacing(8)
        icon = SvgLabel("layers", 16, "#8ab4ff")
        icon.setFixedSize(30, 30)
        icon.setAlignment(Qt.AlignCenter)
        icon.setStyleSheet("background:rgba(59,130,246,0.16);border-radius:7px;")
        lay.addWidget(icon)
        col = QVBoxLayout()
        col.setSpacing(1)
        self.name_lbl = QLabel("")
        self.name_lbl.setStyleSheet("background:transparent;color:#e6e6e6;font-size:11px;font-weight:500;")
        self.status_lbl = QLabel("")
        self.status_lbl.setStyleSheet("background:transparent;color:#9a9a9a;font-size:10px;")
        col.addWidget(self.name_lbl)
        col.addWidget(self.status_lbl)
        lay.addLayout(col, 1)
        close_btn = SvgButton("x", icon_size=12, icon_color="#9a9a9a")
        close_btn.setFixedSize(20, 20)
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setToolTip(L("Belgeleri sohbetten kaldır"))
        close_btn.setStyleSheet("QPushButton{background:transparent;border:none;border-radius:10px;}"
                                "QPushButton:hover{background:#3d3d3d;}")
        close_btn.clicked.connect(self.remove_all.emit)
        lay.addWidget(close_btn, 0, Qt.AlignTop)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(f"DocChip{{background:{current_theme['bg_input']};"
                           f"border:1px solid rgba(59,130,246,0.35);border-radius:12px;}}"
                           "DocChip:hover{border:1px solid #3b82f6;}")

    def set_state(self, title, status, color="#9a9a9a", tooltip=""):
        self.name_lbl.setText(title if len(title) <= 26 else title[:24] + "…")
        self.status_lbl.setText(status)
        self.status_lbl.setStyleSheet(f"background:transparent;color:{color};font-size:10px;")
        self.setToolTip(tooltip)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


class ComposerInput(QTextEdit):
    """Multi-line message box — Enter sends, Shift+Enter starts a new line.
    Pasted images (Ctrl+V) and dragged files also come in here as attachments."""
    enterPressed = Signal()
    imagesPasted = Signal(list)
    filesDropped = Signal(list)
    widthChanged = Signal()     # line wrapping, and so the box layout, depends on the width

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if event.size().width() != event.oldSize().width():
            self.widthChanged.emit()

    def canInsertFromMimeData(self, source):
        return source.hasImage() or source.hasUrls() or super().canInsertFromMimeData(source)

    def insertFromMimeData(self, source):
        if source.hasUrls():
            paths = [u.toLocalFile() for u in source.urls() if u.isLocalFile()]
            paths = [p for p in paths if os.path.isfile(p)]
            if paths:
                self.filesDropped.emit(paths)
                return
        if source.hasImage():
            img = source.imageData()
            if isinstance(img, QImage) and not img.isNull():
                self.imagesPasted.emit([img])
                return
        super().insertFromMimeData(source)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Return, Qt.Key_Enter) and not (event.modifiers() & Qt.ShiftModifier):
            self.enterPressed.emit()
            return
        super().keyPressEvent(event)


class NoticeCard(QFrame):
    """In-app notice instead of a pop-up window: icon, message, optional action button; closes itself."""
    closed = Signal(object)
    KINDS = {"error": ("x-circle", "#f87171"), "warning": ("alert-triangle", "#fbbf24"),
             "info": ("info", "#8ab4ff"), "success": ("check", "#4ade80")}

    def __init__(self, text, kind, title, detail, action, seconds, parent):
        super().__init__(parent)
        self.text = text
        self._closed = False
        icon, color = self.KINDS.get(kind, self.KINDS["info"])
        if LIGHT_THEME and kind == "info":
            color = "#57606a"       # info would turn green like success in the light theme
        self.setObjectName("notice_card")
        self.setStyleSheet("#notice_card{background:#242424;border:1px solid #3d3d3d;"
                           "border-left:3px solid " + color + ";border-radius:12px;}")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 12, 8, 12)
        lay.setSpacing(10)
        lay.addWidget(SvgLabel(icon, 18, color), 0, Qt.AlignTop)
        col = QVBoxLayout()
        col.setSpacing(4)
        col.setAlignment(Qt.AlignTop)       # first line level with the icon
        col.setContentsMargins(0, 1, 0, 0)
        if title:
            title_lbl = QLabel(title)
            title_lbl.setWordWrap(True)
            title_lbl.setStyleSheet("color:#ffffff;font-size:13px;font-weight:bold;background:transparent;border:none;")
            col.addWidget(title_lbl)
        msg = QLabel(text)
        msg.setWordWrap(True)
        msg.setTextInteractionFlags(Qt.TextSelectableByMouse)
        msg.setStyleSheet("color:#c8c8c8;font-size:12px;background:transparent;border:none;")
        col.addWidget(msg)
        if action:
            label, callback = action
            btn = QPushButton(label)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setStyleSheet("QPushButton{background:transparent;color:#8ab4ff;border:none;font-size:12px;"
                              "font-weight:bold;padding:2px 0;text-align:left;}QPushButton:hover{color:#cfe0ff;}")
            btn.clicked.connect(lambda: (self.dismiss(), callback()))
            col.addWidget(btn, 0, Qt.AlignLeft)
        lay.addLayout(col, 1)
        close = SvgButton("x", icon_size=14, icon_color="#9a9a9a")
        close.setFixedSize(24, 24)
        close.setCursor(Qt.PointingHandCursor)
        close.setStyleSheet("background:transparent;border:none;border-radius:12px;")
        close.clicked.connect(self.dismiss)
        lay.addWidget(close, 0, Qt.AlignTop)
        if detail:
            self.setToolTip(str(detail)[:600])
        if seconds:
            QTimer.singleShot(int(seconds * 1000), self.dismiss)

    def dismiss(self):
        if self._closed or _qt_deleted(self):
            return
        self._closed = True
        self.hide()
        self.closed.emit(self)
        self.deleteLater()


class GuideTour(QWidget):
    """First-run tour: dims the window, lights up one part at a time and explains it in a small card.
    steps: [(widget or None for a centred card, title, text, preferred side of the card)]"""
    PAD = 6

    def __init__(self, window, steps, finish_text, on_done):
        super().__init__(window)
        self._window = window
        self._steps = steps
        self._finish_text = finish_text
        self._on_done = on_done
        self._index = 0
        self._hole = QRectF()       # lit area as drawn (moves during the animation)
        self._goal = QRectF()       # lit area of the current step
        self.setFocusPolicy(Qt.StrongFocus)
        self.setGeometry(window.rect())
        window.installEventFilter(self)

        self.card = QFrame(self)
        self.card.setObjectName("tour_card")
        self.card.setFixedWidth(330)
        self.card.setStyleSheet("#tour_card{background:#242424;border:1px solid #3d3d3d;border-radius:14px;}")
        lay = QVBoxLayout(self.card)
        lay.setContentsMargins(18, 16, 18, 14)
        lay.setSpacing(6)
        self.count_lbl = QLabel()
        self.count_lbl.setStyleSheet("color:#9a9a9a;font-size:11px;background:transparent;border:none;")
        self.title_lbl = QLabel()
        self.title_lbl.setWordWrap(True)
        self.title_lbl.setStyleSheet("color:#ffffff;font-size:15px;font-weight:bold;background:transparent;border:none;")
        self.text_lbl = QLabel()
        self.text_lbl.setWordWrap(True)
        self.text_lbl.setStyleSheet("color:#c8c8c8;font-size:12px;background:transparent;border:none;")
        for w in (self.count_lbl, self.title_lbl, self.text_lbl):
            lay.addWidget(w)
        buttons = QHBoxLayout()
        buttons.setContentsMargins(0, 8, 0, 0)
        buttons.setSpacing(8)
        self.skip_btn = QPushButton(L("Turu Atla"))
        self.skip_btn.setStyleSheet("QPushButton{background:transparent;color:#9a9a9a;border:none;font-size:12px;padding:0;}"
                                    "QPushButton:hover{color:#ffffff;}")
        self.back_btn = QPushButton(L("Geri"))
        self.back_btn.setStyleSheet("QPushButton{background:#2c2c2c;color:#e6e6e6;border:1px solid #3d3d3d;border-radius:8px;"
                                    "font-size:12px;padding:0 14px;}QPushButton:hover{border-color:#3b82f6;}")
        self.next_btn = QPushButton()
        self.next_btn.setStyleSheet("QPushButton{background:#3b82f6;color:white;border:none;border-radius:8px;"
                                    "font-size:12px;font-weight:bold;padding:0 16px;}")
        for btn in (self.skip_btn, self.back_btn, self.next_btn):
            btn.setFixedHeight(30)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setFocusPolicy(Qt.NoFocus)     # arrow keys and Enter stay with the tour
        buttons.addWidget(self.skip_btn)
        buttons.addStretch()
        buttons.addWidget(self.back_btn)
        buttons.addWidget(self.next_btn)
        lay.addLayout(buttons)
        self.skip_btn.clicked.connect(lambda: self._finish(False))
        self.back_btn.clicked.connect(self._back)
        self.next_btn.clicked.connect(self._next)

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(260)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self._anim.valueChanged.connect(self._set_hole)
        self.show()
        self.raise_()
        self.setFocus()
        self._show_step(animate=False)

    def _target_rect(self, widget):
        if widget is None or not widget.isVisible():
            return QRectF()
        top_left = widget.mapTo(self._window, QPoint(0, 0))
        return QRectF(top_left.x(), top_left.y(), widget.width(), widget.height()).adjusted(
            -self.PAD, -self.PAD, self.PAD, self.PAD)

    def _show_step(self, animate=True):
        target, title, text, side = self._steps[self._index]
        last = self._index == len(self._steps) - 1
        self.count_lbl.setText(f"{self._index + 1} / {len(self._steps)}")
        self.title_lbl.setText(title)
        self.text_lbl.setText(text)
        self.back_btn.setVisible(self._index > 0)
        self.skip_btn.setVisible(not last)
        self.next_btn.setText(self._finish_text if last else L("İleri"))
        self.card.adjustSize()
        self._goal = self._target_rect(target)
        self._place_card(side)
        if (animate and self._window._animations_enabled
                and not self._hole.isNull() and not self._goal.isNull()):
            self._anim.stop()
            self._anim.setStartValue(self._hole)
            self._anim.setEndValue(self._goal)
            self._anim.start()
        else:
            self._set_hole(self._goal)

    def _set_hole(self, rect):
        self._hole = QRectF(rect)
        self.update()

    def _place_card(self, side):
        w, h = self.card.width(), self.card.height()
        area = QRectF(self.rect()).adjusted(16, 16, -16, -16)
        x, y = (self.width() - w) / 2, (self.height() - h) / 2
        g, gap = self._goal, 14
        if not g.isNull():
            spots = {"right": (g.right() + gap, g.top()), "below": (g.left(), g.bottom() + gap),
                     "above": (g.left(), g.top() - gap - h), "left": (g.left() - gap - w, g.top())}
            order = [side] + [s for s in ("right", "below", "above", "left") if s != side]
            for name in order:
                sx, sy = spots.get(name, (x, y))
                if area.contains(QRectF(min(max(sx, area.left()), area.right() - w), sy, w, h)):
                    x, y = sx, sy
                    break
        x = min(max(x, area.left()), area.right() - w)
        y = min(max(y, area.top()), area.bottom() - h)
        self.card.move(int(x), int(y))

    def _next(self):
        if self._index < len(self._steps) - 1:
            self._index += 1
            self._show_step()
        else:
            self._finish(True)

    def _back(self):
        if self._index > 0:
            self._index -= 1
            self._show_step()

    def _finish(self, completed):
        self._anim.stop()
        self._window.removeEventFilter(self)
        self.hide()
        self.deleteLater()
        self._on_done(completed)

    def eventFilter(self, obj, event):
        if obj is self._window and event.type() == QEvent.Type.Resize:
            self.setGeometry(self._window.rect())
            QTimer.singleShot(0, lambda: self._show_step(animate=False))
        return False

    def keyPressEvent(self, event):
        key = event.key()
        if key == Qt.Key_Escape:
            self._finish(False)
        elif key in (Qt.Key_Right, Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self._next()
        elif key == Qt.Key_Left:
            self._back()

    def mousePressEvent(self, event):
        event.accept()      # the window underneath waits until the tour ends

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        shade = QPainterPath()
        shade.addRect(QRectF(self.rect()))
        if not self._hole.isNull():
            hole = QPainterPath()
            hole.addRoundedRect(self._hole, 12, 12)
            shade = shade.subtracted(hole)
        p.fillPath(shade, QColor(0, 0, 0, 110 if LIGHT_THEME else 150))
        if not self._hole.isNull():
            p.setPen(QPen(_pc((59, 130, 246), (22, 163, 74)), 2))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(self._hole, 12, 12)
        p.end()


# ===================== MAIN WINDOW =====================
class ChatApp(QWidget):
    def __init__(self):
        super().__init__()
        self.chat_history      = []
        self.MAX_HISTORY       = 200    # most messages sent to Ollama
        self._is_generating    = False
        self._generation_id    = 0
        self._is_fullscreen    = False
        self._remember_window  = True
        self._window_geometry  = ""
        self._notify_on_done   = True
        self._auto_save_chats  = True
        self._thinking_enabled = False   # brain button
        self._think_handler_cache = (None, None, None)
        self._reload_pending = False
        self._stream_delay     = 40      # time between two draws of a streaming answer (ms)
        self._stream_follow    = True    # follow the answer unless the user scrolled up
        self._stream_timer     = QTimer(self)
        self._stream_timer.setSingleShot(True)
        self._stream_timer.timeout.connect(self._render_stream)
        self._tray             = None
        self._attached_images  = []      # images waiting to be sent (copies in chats/_media)
        self._vision_handler   = None
        self._vision_handler_key = None
        self._docs             = DocumentStore()
        self._docs_wanted      = []      # paths of the documents added to the chat (in order)
        self._docs_pending     = []      # waiting to be prepared
        self._docs_new_names   = []      # to be shown as "added" on the next message
        self._doc_errors       = {}
        self._doc_progress     = {}
        self._doc_thread       = None
        self._doc_chip         = None
        self._embedder         = None
        self._company_index    = None     # model file name -> catalog company, built on first use
        self._embed_lock       = threading.Lock()
        self._embed_load_thread = None
        self._embed_failed     = False
        self._embed_offer_shown = False
        self._tour_done = False
        self._tour = None
        self._notice_box = None
        self._notices = []
        self._rag_entry, self._rag_context, self._pending_sources = None, None, []
        self._think_prefilled  = False
        self._think_seconds    = None
        self._think_prefill_cache = (None, False)
        self._current_theme_name  = "Koyu"
        self._current_accent_name = "Mavi"
        self._font_size           = 13
        self._current_lang        = "🇬🇧 English"
        self._voice_lang          = "auto" # language spoken into the microphone; "auto": Whisper finds it
        self._voice_downloads     = {}     # speech model id -> its download in progress
        self._whisper_choice      = "turbo"  # speech model the user picked (see _WHISPER_MODELS)
        self._saved_chats_collapsed = False  # saved chat list hidden in the sidebar
        self._whisper_idle_timer  = QTimer(self)
        self._whisper_idle_timer.setSingleShot(True)
        self._whisper_idle_timer.setInterval(120_000)
        self._whisper_idle_timer.timeout.connect(self._release_whisper)
        self._mic_device          = ""     # if empty, the system's default microphone
        self._voice_auto_send     = False  # send the message automatically when speech ends
        self._tts_lang_mode       = "auto" # read-aloud language: auto / tr / en
        self._tts_voices          = {"tr": "", "en": ""}  # language -> chosen voice id
        self._tts_rate            = 0      # -5 (slow) .. 5 (fast)
        self._tts_volume          = 100
        self._tts_auto_read       = False  # read aloud automatically when the answer arrives
        self._tts = SpeechReader(self)
        self._tts.finished.connect(self._on_tts_finished)
        self._tts_bubble = None
        self._loaded_models       = []   # GGUF file paths
        self._active_downloads    = {}   # dest_path -> {thread, name, widgets}
        self._chat_mode           = "normal"
        self._settings_active_category = "app"
        self._settings_categories = [
            ("app", "settings_cat_app", "settings"),
            ("theme", "settings_cat_theme", "palette"),
            ("model", "settings_cat_model", "brain"),
            ("voice", "settings_cat_voice", "mic"),
            ("storage", "settings_cat_storage", "folder"),
            ("about", "settings_cat_about", "info"),
        ]

        # Backend state
        self._active_backend = "GGUF / llama.cpp"
        self._active_model   = ""
        self._base_url       = ""
        self._system_ram_total_gb = self._get_system_ram_total_gb()
        self._system_profile_cache = None
        self._home_recommend_dismissed = False
        self._recommendations_open = False
        self._recommendation_filter = "all"
        self._composer_slide_anim = None
        self._composer_slide_pending = False
        self._composer_ghost_start  = None
        self._composer_ghost_size   = None
        self._composer_ghost_pixmap = None
        self._load_cascade_anims = []
        self._load_cascade_scroll_timer = None
        self._cascade_gen = 0
        self._active_assistant_system_hint = None
        self._hf_info_cache = {}
        self._hf_readme_cache = {}
        self._hf_threads = []
        self._show_hw_monitor = False  # off by default
        self._check_updates = True      # asks GitHub for a newer version at start
        self._last_update_check = 0.0
        self._update_thread = None
        self._update_found = False
        self._auto_load_last_model = True  # on by default
        self._animations_enabled = True  # on by default

        self._load_config()
        self._font_size = 11

        self.setWindowTitle("DeskLLM")
        self.resize(1200, 720)

        global current_theme, current_accent, current_lang_name, current_ui_font_size
        current_theme     = THEMES.get(self._current_theme_name, THEMES["Koyu"])
        current_accent    = ACCENT_COLORS.get(self._current_accent_name, ACCENT_COLORS["Mavi"])
        current_lang_name = self._current_lang
        current_ui_font_size = self._font_size
        self.setStyleSheet(build_app_stylesheet(current_theme, current_accent))

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        # ── Left Panel ──
        self._sidebar_width = 268
        self._sidebar_anim = None
        self._saved_chats = []          # [{path, title, mtime}] — saved chats in the sidebar
        self._current_chat_path = None  # the saved chat open now (highlighted)
        self.left_panel = QWidget()
        self.left_panel.setObjectName("left_panel")
        self.left_panel.setAttribute(Qt.WA_StyledBackground, True)
        self.left_panel.setMinimumWidth(self._sidebar_width)
        self.left_panel.setMaximumWidth(self._sidebar_width)
        self.left_panel.setStyleSheet(
            "#left_panel{background-color:#171717;border-right:1px solid rgba(255,255,255,0.06);}"
        )
        left_layout = QVBoxLayout(self.left_panel)
        left_layout.setContentsMargins(12, 14, 12, 12)
        left_layout.setSpacing(4)

        # Brand
        brand = QHBoxLayout()
        brand.setContentsMargins(6, 0, 4, 12)
        brand.setSpacing(14)
        brand_logo = QLabel()
        brand_logo.setFixedSize(40, 40)
        brand_logo.setStyleSheet("background:transparent;")
        logo_pix = QPixmap(os.path.join(BASE_DIR, "assets", "deskllm.png"))
        if not logo_pix.isNull():
            # Drawn at twice the size: stays sharp on high-resolution screens
            logo_pix = logo_pix.scaled(80, 80, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            logo_pix.setDevicePixelRatio(2.0)
            brand_logo.setPixmap(logo_pix)
        brand.addWidget(brand_logo)
        brand_col = QVBoxLayout()
        brand_col.setSpacing(0)
        brand_name = QLabel("DeskLLM")
        brand_name.setStyleSheet("color:#ffffff;font-size:15px;font-weight:bold;background:transparent;")
        brand_col.addWidget(brand_name)
        brand.addLayout(brand_col)
        brand.addStretch()
        left_layout.addLayout(brand)

        # New chat: the same plain look as the other sidebar actions
        self.new_chat_button = SvgButton("plus", T("new_chat"), icon_size=16, icon_color="#ffffff")
        self.new_chat_button.clicked.connect(self.new_chat)
        self.new_chat_button.setCursor(Qt.PointingHandCursor)
        self.new_chat_button.setFixedHeight(38)
        self.new_chat_button.setToolTip(L("Yeni sohbet (Ctrl+N)"))
        left_layout.addWidget(self.new_chat_button)

        self.recommendations_button = SvgButton("download", "", icon_size=16, icon_color="#ffffff")
        self.recommendations_button.clicked.connect(self.toggle_recommendations)
        self.recommendations_button.setCursor(Qt.PointingHandCursor)
        self.recommendations_button.setText(self._recommendations_text("sidebar"))
        self.recommendations_button.setFixedHeight(38)
        left_layout.addWidget(self.recommendations_button)

        self.save_chat_button = SvgButton("save", T("save_chat"), icon_size=16, icon_color="#ffffff")
        self.save_chat_button.clicked.connect(self.save_chat)
        self.save_chat_button.setCursor(Qt.PointingHandCursor)
        self.save_chat_button.setFixedHeight(38)
        left_layout.addWidget(self.save_chat_button)

        self._chat_mode = "normal"
        self._active_assistant_system_hint = None
        self._active_assistant_id = "general"
        self._assistants_panel_open = False
        self._assistant_definitions = []
        self._assistant_buttons = {}

        # Code mode button (hidden — kept for backward compatibility)
        self.code_mode_button = QPushButton()
        self.assistants_panel_widget = QWidget()
        self.assistants_panel_widget.setVisible(False)
        self.code_mode_button.setVisible(False)
        self.code_mode_button.setCheckable(True)

        # Search
        left_layout.addSpacing(10)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(T("search_placeholder"))
        self.search_input.setToolTip("Ctrl+K")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setFixedHeight(34)
        self.search_input.addAction(_svg_icon("search", 16, "#9a9a9a"), QLineEdit.LeadingPosition)
        self.search_input.textChanged.connect(self.filter_saved_chats)
        self.search_input.setStyleSheet(
            "QLineEdit{background:#1a1a1a;color:#e6e6e6;border:1px solid #333333;border-radius:17px;"
            "padding:0 10px 0 4px;font-size:12px;}"
            "QLineEdit:focus{border:1px solid " + SETTINGS_ACCENT + ";background:#1a1a1a;}"
        )
        left_layout.addWidget(self.search_input)

        saved_head = QHBoxLayout()
        saved_head.setContentsMargins(8, 12, 2, 2)
        saved_head.setSpacing(6)
        self.saved_label = QLabel(T("saved_chats"))
        self.saved_label.setStyleSheet("color:#ffffff;font-size:11px;font-weight:bold;background:transparent;")
        saved_head.addWidget(self.saved_label)
        saved_head.addStretch()
        self._saved_count_lbl = QLabel("")
        self._saved_count_lbl.setStyleSheet(
            "color:#ffffff;background:rgba(255,255,255,0.08);border-radius:8px;padding:1px 7px;"
            "font-size:10px;font-weight:bold;"
        )
        saved_head.addWidget(self._saved_count_lbl)
        # Hides / shows the whole saved chat list
        self._saved_toggle_btn = SvgButton("chevron-down", icon_size=13, icon_color="#ffffff")
        self._saved_toggle_btn.setFixedSize(24, 24)
        self._saved_toggle_btn.setCursor(Qt.PointingHandCursor)
        self._saved_toggle_btn.setFocusPolicy(Qt.NoFocus)
        self._saved_toggle_btn.setStyleSheet(
            "QPushButton{background:transparent;border:none;border-radius:7px;}"
            "QPushButton:hover{background:rgba(255,255,255,0.08);}"
        )
        self._saved_toggle_btn.clicked.connect(lambda: self._set_saved_chats_collapsed(not self._saved_chats_collapsed))
        saved_head.addWidget(self._saved_toggle_btn)
        left_layout.addLayout(saved_head)

        self.saved_list_widget = QWidget()
        self.saved_list_widget.setStyleSheet("background:transparent;")
        self.saved_list_layout = QVBoxLayout(self.saved_list_widget)
        self.saved_list_layout.setAlignment(Qt.AlignTop)
        self.saved_list_layout.setContentsMargins(0, 0, 0, 0)
        self.saved_list_layout.setSpacing(1)

        self.saved_list_scroll = QScrollArea()
        self.saved_list_scroll.setWidgetResizable(True)
        self.saved_list_scroll.setWidget(self.saved_list_widget)
        self.saved_list_scroll.setFrameShape(QFrame.NoFrame)
        self.saved_list_scroll.setStyleSheet("QScrollArea{background:transparent;border:none;}")
        self.saved_list_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.saved_list_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        left_layout.addWidget(self.saved_list_scroll, 1)

        # Bottom section: model status + settings
        footer_line = QFrame()
        footer_line.setFixedHeight(1)
        footer_line.setStyleSheet("background:rgba(255,255,255,0.06);border:none;")
        left_layout.addSpacing(6)
        left_layout.addWidget(footer_line)
        left_layout.addSpacing(6)

        # Downloads — visible only while a download runs (or has just finished)
        self._sidebar_dl_box = QWidget()
        self._sidebar_dl_box.setStyleSheet("background:transparent;")
        dl_lay = QVBoxLayout(self._sidebar_dl_box)
        dl_lay.setContentsMargins(0, 0, 0, 8)
        dl_lay.setSpacing(6)
        dl_head = QHBoxLayout()
        dl_head.setContentsMargins(8, 0, 6, 0)
        self._sidebar_dl_title = QLabel(L("İndirmeler"))
        self._sidebar_dl_title.setStyleSheet("color:#9a9a9a;font-size:11px;font-weight:bold;background:transparent;")
        dl_head.addWidget(self._sidebar_dl_title)
        dl_head.addStretch()
        dl_lay.addLayout(dl_head)
        self._sidebar_dl_list = QVBoxLayout()
        self._sidebar_dl_list.setContentsMargins(0, 0, 0, 0)
        self._sidebar_dl_list.setSpacing(6)
        dl_lay.addLayout(self._sidebar_dl_list)
        self._sidebar_dl_box.setVisible(False)
        self._sidebar_dl_rows = {}      # key -> (bar, percent label, row)
        self._sidebar_dl_finished = {}  # key -> name (shows "Completed" briefly)
        left_layout.addWidget(self._sidebar_dl_box)

        self.sidebar_model_card = QPushButton()
        self.sidebar_model_card.setObjectName("sidebar_model_card")
        self.sidebar_model_card.setCursor(Qt.PointingHandCursor)
        self.sidebar_model_card.setFixedHeight(48)
        self.sidebar_model_card.setStyleSheet(
            "#sidebar_model_card{background:#1a1a1a;border:1px solid #333333;border-radius:12px;}"
            "#sidebar_model_card:hover{border:1px solid #3d3d3d;background:#242424;}"
        )
        self.sidebar_model_card.clicked.connect(self._open_model_settings)
        mc = QHBoxLayout(self.sidebar_model_card)
        mc.setContentsMargins(12, 6, 10, 6)
        mc.setSpacing(10)
        self._sidebar_model_dot = QLabel()
        self._sidebar_model_dot.setFixedSize(9, 9)
        self._sidebar_model_dot.setAttribute(Qt.WA_TransparentForMouseEvents)
        mc.addWidget(self._sidebar_model_dot, 0, Qt.AlignVCenter)
        mcol = QVBoxLayout()
        mcol.setSpacing(1)
        self._sidebar_model_name = QLabel("")
        self._sidebar_model_name.setAttribute(Qt.WA_TransparentForMouseEvents)
        self._sidebar_model_name.setStyleSheet("color:#e6e6e6;font-size:12px;font-weight:bold;background:transparent;")
        mcol.addWidget(self._sidebar_model_name)
        self._sidebar_model_status = QLabel("")
        self._sidebar_model_status.setAttribute(Qt.WA_TransparentForMouseEvents)
        self._sidebar_model_status.setStyleSheet("color:#9a9a9a;font-size:10px;background:transparent;")
        mcol.addWidget(self._sidebar_model_status)
        mc.addLayout(mcol, 1)
        chev = SvgLabel("chevron-right", 13, "#6f6f6f")
        chev.setAttribute(Qt.WA_TransparentForMouseEvents)
        mc.addWidget(chev, 0, Qt.AlignVCenter)
        left_layout.addWidget(self.sidebar_model_card)
        left_layout.addSpacing(4)

        self.settings_button = SvgButton("settings", T("settings"), icon_size=16, icon_color="#9a9a9a")
        self.settings_button.clicked.connect(self.toggle_settings)
        self.settings_button.setCursor(Qt.PointingHandCursor)
        self.settings_button.setFixedHeight(38)
        left_layout.addWidget(self.settings_button)

        # Shortcuts
        QShortcut(QKeySequence("Ctrl+N"), self, activated=self.new_chat)
        QShortcut(QKeySequence("Ctrl+K"), self, activated=self._focus_chat_search)
        QShortcut(QKeySequence("F11"), self, activated=self._toggle_fullscreen)

        # ── Center Panel ──
        center = QWidget()
        main_layout = QVBoxLayout(center)
        main_layout.setContentsMargins(4, 12, 4, 4)
        main_layout.setSpacing(10)
        self._settings_open = False
        self._last_welcome_message = None

        # The hardware monitor line charts are built above the chat panel —
        # the timer is created here, the chart widgets there.
        self._hw_timer = QTimer(self)
        self._hw_timer.timeout.connect(self._refresh_hw_monitor)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("border:none;background:transparent;")
        self.scroll.verticalScrollBar().valueChanged.connect(self._on_chat_scrolled)
        self.scroll.verticalScrollBar().rangeChanged.connect(self._on_chat_grew)

        # All messages in a 700px center column — centered with a wrapper
        self.chat_container = QWidget()
        self.chat_container.setStyleSheet("background:transparent;")
        self.chat_container.setFixedWidth(700)
        self.chat_layout = QVBoxLayout(self.chat_container)
        self.chat_layout.setAlignment(Qt.AlignTop)
        self.chat_layout.setContentsMargins(0, 16, 0, 80)
        self.chat_layout.setSpacing(0)

        # Center horizontally inside the scroll area
        scroll_inner = QWidget()
        scroll_inner.setStyleSheet("background:transparent;")
        scroll_inner_layout = QHBoxLayout(scroll_inner)
        scroll_inner_layout.setContentsMargins(0, 0, 0, 0)
        scroll_inner_layout.setSpacing(0)
        scroll_inner_layout.addStretch()
        scroll_inner_layout.addWidget(self.chat_container)
        scroll_inner_layout.addStretch()

        self.scroll.setWidget(scroll_inner)

        # ── Settings Panel ──
        self.settings_panel = QWidget()
        self.settings_panel.setVisible(False)


        self.content = QWidget()
        content_layout = QVBoxLayout(self.content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        # Mode bar
        self.mode_bar = QWidget()
        self.mode_bar.setFixedHeight(32)
        self.mode_bar.setStyleSheet("background:#1e1030;border-bottom:1px solid #7c3aed;")
        mode_bar_layout = QHBoxLayout(self.mode_bar)
        mode_bar_layout.setContentsMargins(12, 0, 12, 0)
        mode_icon = SvgLabel("code-2", 16, "#a78bfa")
        mode_icon.setStyleSheet("background:transparent;")
        mode_bar_layout.addWidget(mode_icon)
        mode_lbl = QLabel(L("  Kod Asistanı Modu — Sorularınıza kod ile cevap verilir"))
        mode_lbl.setStyleSheet("background:transparent;color:#a78bfa;font-size:11px;")
        mode_bar_layout.addWidget(mode_lbl)
        mode_bar_layout.addStretch()
        exit_mode_btn = SvgButton("x", L("Normal Moda Dön"), icon_size=12, icon_color="#9a9a9a")
        self._code_mode_lbl = mode_lbl
        self._code_mode_exit_btn = exit_mode_btn
        exit_mode_btn.setCursor(Qt.PointingHandCursor)
        exit_mode_btn.setStyleSheet("background:transparent;color:#9a9a9a;border:none;font-size:10px;")
        exit_mode_btn.clicked.connect(self._toggle_code_mode)
        mode_bar_layout.addWidget(exit_mode_btn)
        self.mode_bar.setVisible(False)

        self.home_panel = QWidget()
        self.home_panel.setStyleSheet("background:transparent;")
        self.home_layout = QVBoxLayout(self.home_panel)
        self.home_layout.setContentsMargins(8, 18, 8, 18)
        self.home_layout.setSpacing(12)
        self.home_layout.addStretch()

        self.home_badge = QLabel("DeskLLM")
        self.home_badge.setAlignment(Qt.AlignCenter)
        self.home_layout.addWidget(self.home_badge, alignment=Qt.AlignHCenter)
        self.home_badge.setVisible(False)

        self.home_title = WelcomeTitle()
        self.home_title.animations_enabled = self._animations_enabled
        ThinkingHeader.animations_enabled = self._animations_enabled
        self.home_layout.addWidget(self.home_title)

        self.home_subtitle = QLabel("")
        self.home_subtitle.setAlignment(Qt.AlignCenter)
        self.home_subtitle.setWordWrap(True)
        self.home_subtitle.setMaximumWidth(16777215)
        self.home_layout.addWidget(self.home_subtitle)
        self.home_subtitle.setVisible(False)

        self.home_recommend_card = QFrame()
        self.home_recommend_card.setMaximumWidth(940)
        self.home_recommend_layout = QVBoxLayout(self.home_recommend_card)
        self.home_recommend_layout.setContentsMargins(0, 0, 0, 0)
        self.home_recommend_layout.setSpacing(0)

        self.home_recommend_header = QWidget()
        self.home_recommend_header_layout = QHBoxLayout(self.home_recommend_header)
        self.home_recommend_header_layout.setContentsMargins(18, 16, 14, 12)
        self.home_recommend_header_layout.setSpacing(10)

        self.home_recommend_title_lbl = QLabel("")
        self.home_recommend_title_lbl.setWordWrap(True)
        self.home_recommend_header_layout.addWidget(self.home_recommend_title_lbl)
        self.home_recommend_header_layout.addStretch()

        self.home_recommend_close_btn = SvgButton("x", icon_size=14, icon_color="#9a9a9a")
        self.home_recommend_close_btn.setCursor(Qt.PointingHandCursor)
        self.home_recommend_close_btn.setFixedSize(30, 30)
        self.home_recommend_close_btn.clicked.connect(self._dismiss_home_recommendation_card)
        self.home_recommend_header_layout.addWidget(self.home_recommend_close_btn)
        self.home_recommend_layout.addWidget(self.home_recommend_header)

        self.home_recommend_body = QWidget()
        self.home_recommend_body_layout = QHBoxLayout(self.home_recommend_body)
        self.home_recommend_body_layout.setContentsMargins(18, 0, 18, 18)
        self.home_recommend_body_layout.setSpacing(18)

        self.home_recommend_left = QWidget()
        self.home_recommend_left_layout = QVBoxLayout(self.home_recommend_left)
        self.home_recommend_left_layout.setContentsMargins(0, 0, 0, 0)
        self.home_recommend_left_layout.setSpacing(10)

        self.home_recommend_note_lbl = QLabel("")
        self.home_recommend_note_lbl.setWordWrap(True)
        self.home_recommend_left_layout.addWidget(self.home_recommend_note_lbl)

        self.home_tier_frames = {}
        self.home_tier_title_labels = {}
        self.home_tier_detail_labels = {}
        for tier_key in ("fast", "smooth", "strong"):
            frame = QFrame()
            frame_layout = QVBoxLayout(frame)
            frame_layout.setContentsMargins(14, 12, 14, 12)
            frame_layout.setSpacing(6)
            title_lbl = QLabel("")
            detail_lbl = QLabel("")
            detail_lbl.setWordWrap(True)
            frame_layout.addWidget(title_lbl)
            frame_layout.addWidget(detail_lbl)
            self.home_tier_frames[tier_key] = frame
            self.home_tier_title_labels[tier_key] = title_lbl
            self.home_tier_detail_labels[tier_key] = detail_lbl
            self.home_recommend_left_layout.addWidget(frame)
        self.home_recommend_left_layout.addStretch()

        self.home_recommend_right = QWidget()
        self.home_recommend_right_layout = QVBoxLayout(self.home_recommend_right)
        self.home_recommend_right_layout.setContentsMargins(0, 0, 0, 0)
        self.home_recommend_right_layout.setSpacing(10)

        self.home_system_title_lbl = QLabel("")
        self.home_system_title_lbl.setWordWrap(True)
        self.home_recommend_right_layout.addWidget(self.home_system_title_lbl)

        self.home_system_specs_frame = QFrame()
        self.home_system_specs_frame_layout = QVBoxLayout(self.home_system_specs_frame)
        self.home_system_specs_frame_layout.setContentsMargins(14, 12, 14, 12)
        self.home_system_specs_frame_layout.setSpacing(6)
        self.home_system_specs_lbl = QLabel("")
        self.home_system_specs_lbl.setWordWrap(True)
        self.home_system_specs_frame_layout.addWidget(self.home_system_specs_lbl)
        self.home_recommend_right_layout.addWidget(self.home_system_specs_frame)
        self.home_recommend_right_layout.addStretch()

        self.home_recommend_body_layout.addWidget(self.home_recommend_left, 3)
        self.home_recommend_body_layout.addWidget(self.home_recommend_right, 2)
        self.home_recommend_layout.addWidget(self.home_recommend_body)
        self.home_layout.addWidget(self.home_recommend_card, alignment=Qt.AlignHCenter)

        self.home_composer_wrap = QWidget()
        self.home_composer_wrap.setMaximumWidth(16777215)
        self.home_composer_wrap.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.home_composer_layout = QVBoxLayout(self.home_composer_wrap)
        self.home_composer_layout.setContentsMargins(24, 14, 24, 0)
        self.home_composer_layout.setSpacing(8)
        self.home_layout.addWidget(self.home_composer_wrap)
        self.home_layout.addStretch()

        self.recommendations_panel = QWidget()
        self.recommendations_panel.setVisible(False)
        reco_root = QVBoxLayout(self.recommendations_panel)
        reco_root.setContentsMargins(0, 0, 0, 0)
        reco_root.setSpacing(0)

        # Title bar
        header_bar = QWidget()
        header_bar.setObjectName("reco_header_bar")
        header_layout = QHBoxLayout(header_bar)
        header_layout.setContentsMargins(26, 16, 26, 8)
        title_lbl = QLabel(L("Model Kütüphanesi"))
        self._reco_title_lbl = title_lbl
        title_lbl.setObjectName("reco_title_lbl")
        title_lbl.setStyleSheet("font-size:18px;font-weight:bold;background:transparent;")
        subtitle_lbl = QLabel(L("Bilgisayarına en uygun modeli bul, tek tıkla indir"))
        self._reco_subtitle_lbl = subtitle_lbl
        subtitle_lbl.setObjectName("reco_subtitle_lbl")
        subtitle_lbl.setStyleSheet("font-size:11px;color:#9a9a9a;background:transparent;")
        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        title_col.addWidget(title_lbl)
        title_col.addWidget(subtitle_lbl)
        header_layout.addLayout(title_col)
        header_layout.addStretch()
        reco_root.addWidget(header_bar)

        body_row = QHBoxLayout()
        body_row.setContentsMargins(0, 0, 0, 0)
        body_row.setSpacing(0)

        # ── Left: advanced filter drawer (hidden by default) ──
        self._company_list_widget = QWidget()
        self._company_list_widget.setObjectName("reco_company_list")
        self._company_list_widget.setFixedWidth(270)
        self._company_list_widget.setStyleSheet(
            "#reco_company_list{background:transparent;border-right:1px solid rgba(255,255,255,0.06);}"
        )
        left_col_layout = QVBoxLayout(self._company_list_widget)
        left_col_layout.setContentsMargins(16, 6, 12, 8)
        left_col_layout.setSpacing(6)

        filt_head = QHBoxLayout()
        filt_title = QLabel(L("Gelişmiş filtreler"))
        self._library_filters_title = filt_title
        filt_title.setStyleSheet("font-size:13px;font-weight:bold;background:transparent;")
        filt_head.addWidget(filt_title)
        filt_head.addStretch()
        self._library_filter_reset_btn = QPushButton(L("Temizle"))
        self._library_filter_reset_btn.setCursor(Qt.PointingHandCursor)
        self._library_filter_reset_btn.setStyleSheet(
            "QPushButton{background:transparent;color:#3b82f6;border:none;font-size:11px;}"
            "QPushButton:hover{color:#8ab4ff;}"
        )
        self._library_filter_reset_btn.clicked.connect(self._reset_library_filters)
        filt_head.addWidget(self._library_filter_reset_btn)
        left_col_layout.addLayout(filt_head)

        company_list_scroll = QScrollArea()
        company_list_scroll.setWidgetResizable(True)
        company_list_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        company_list_scroll.setStyleSheet("border:none;background:transparent;")
        company_list_inner = QWidget()
        company_list_inner.setStyleSheet("background:transparent;")
        self._company_list_layout = QVBoxLayout(company_list_inner)
        self._company_list_layout.setContentsMargins(0, 0, 0, 0)
        self._company_list_layout.setSpacing(2)
        self._company_list_layout.setAlignment(Qt.AlignTop)
        company_list_scroll.setWidget(company_list_inner)
        left_col_layout.addWidget(company_list_scroll, 1)
        self._company_list_widget.setVisible(False)

        # ── Center: main column (hardware card, picks, search, cards) ──
        self._library_scroll = QScrollArea()
        self._library_scroll.setWidgetResizable(True)
        self._library_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._library_scroll.setStyleSheet("border:none;background:transparent;")
        self._library_inner = QWidget()
        self._library_inner.setStyleSheet("background:transparent;")
        self._library_layout = QVBoxLayout(self._library_inner)
        self._library_layout.setContentsMargins(26, 6, 26, 30)
        self._library_layout.setSpacing(18)
        self._library_layout.setAlignment(Qt.AlignTop)

        self._library_hero_box = QWidget()
        self._library_hero_box.setStyleSheet("background:transparent;")
        self._library_hero_lay = QVBoxLayout(self._library_hero_box)
        self._library_hero_lay.setContentsMargins(0, 0, 0, 0)
        self._library_layout.addWidget(self._library_hero_box)

        self._library_picks_box = QWidget()
        self._library_picks_box.setStyleSheet("background:transparent;")
        self._library_picks_lay = QVBoxLayout(self._library_picks_box)
        self._library_picks_lay.setContentsMargins(0, 0, 0, 0)
        self._library_picks_lay.setSpacing(10)
        self._library_layout.addWidget(self._library_picks_box)

        toolbar = QWidget()
        toolbar.setStyleSheet("background:transparent;")
        tb_lay = QVBoxLayout(toolbar)
        tb_lay.setContentsMargins(0, 0, 0, 0)
        tb_lay.setSpacing(12)

        self._company_search_input = QLineEdit()
        self._company_search_input.setPlaceholderText(L("Model, marka veya özellik ara…  (ör. qwen kod, türkçe, hafif)"))
        self._company_search_input.setClearButtonEnabled(True)
        self._company_search_input.setFixedHeight(44)
        self._company_search_input.setStyleSheet(
            "QLineEdit{background:#242424;color:#e6e6e6;border:1px solid #3d3d3d;border-radius:22px;"
            "padding:0 18px 0 8px;font-size:13px;}"
            "QLineEdit:focus{border:1px solid #3b82f6;}"
        )
        self._company_search_input.addAction(_svg_icon("search", 16, "#9a9a9a"), QLineEdit.LeadingPosition)
        self._company_search_input.textChanged.connect(self._filter_model_library)
        tb_lay.addWidget(self._company_search_input)

        intent_box = QWidget()
        intent_box.setStyleSheet("background:transparent;")
        self._intent_flow = FlowLayout(intent_box, margin=0, spacing=8)
        self._intent_buttons = {}
        tb_lay.addWidget(intent_box)

        meta_row = QHBoxLayout()
        meta_row.setContentsMargins(2, 0, 0, 0)
        meta_row.setSpacing(8)
        self._library_count_lbl = QLabel("")
        self._library_count_lbl.setStyleSheet("color:#9a9a9a;font-size:12px;background:transparent;")
        meta_row.addWidget(self._library_count_lbl)
        meta_row.addStretch()
        self._library_sort_btn = QPushButton("")
        self._library_sort_btn.setCursor(Qt.PointingHandCursor)
        self._library_sort_btn.setIcon(_svg_icon("chevron-down", 13, "#c8c8c8"))
        self._library_sort_btn.setIconSize(QSize(13, 13))
        self._library_sort_btn.setLayoutDirection(Qt.RightToLeft)
        self._library_sort_btn.clicked.connect(self._show_library_sort_menu)
        meta_row.addWidget(self._library_sort_btn)
        self._library_filter_btn = QPushButton(L("Filtreler"))
        self._library_filter_btn.setCursor(Qt.PointingHandCursor)
        self._library_filter_btn.setIcon(_svg_icon("sliders", 14, "#c8c8c8"))
        self._library_filter_btn.setIconSize(QSize(14, 14))
        self._library_filter_btn.clicked.connect(self._toggle_library_filters)
        meta_row.addWidget(self._library_filter_btn)
        tb_lay.addLayout(meta_row)
        self._library_layout.addWidget(toolbar)

        self._library_grid_box = QWidget()
        self._library_grid_box.setStyleSheet("background:transparent;")
        self._library_grid = FlowLayout(self._library_grid_box, margin=0, spacing=14)
        self._library_layout.addWidget(self._library_grid_box)

        self._library_empty = QWidget()
        self._library_empty.setStyleSheet("background:transparent;")
        empty_lay = QVBoxLayout(self._library_empty)
        empty_lay.setContentsMargins(0, 24, 0, 24)
        empty_lay.setSpacing(10)
        self._library_empty_lbl = QLabel(L("Bu seçimlere uyan model bulunamadı."))
        self._library_empty_lbl.setAlignment(Qt.AlignCenter)
        self._library_empty_lbl.setWordWrap(True)
        self._library_empty_lbl.setStyleSheet("color:#9a9a9a;font-size:13px;background:transparent;")
        empty_lay.addWidget(self._library_empty_lbl)
        empty_btn = QPushButton(L("Filtreleri ve aramayı temizle"))
        self._library_empty_btn = empty_btn
        empty_btn.setCursor(Qt.PointingHandCursor)
        empty_btn.setFixedHeight(34)
        empty_btn.setStyleSheet(
            "QPushButton{background:#3b82f6;color:white;border:none;border-radius:17px;padding:0 18px;font-size:12px;}"
            "QPushButton:hover{background:#4d90ff;}"
        )
        empty_btn.clicked.connect(self._reset_library_all)
        empty_lay.addWidget(empty_btn, 0, Qt.AlignHCenter)
        self._library_empty.setVisible(False)
        self._library_layout.addWidget(self._library_empty)

        self._library_scroll.setWidget(self._library_inner)

        # ── Right: detail drawer of the selected model (hidden by default) ──
        self._model_detail_panel = QWidget()
        self._model_detail_panel.setObjectName("reco_detail_panel")
        self._model_detail_panel.setFixedWidth(500)
        self._model_detail_panel.setStyleSheet(
            "#reco_detail_panel{background:transparent;border-left:1px solid rgba(255,255,255,0.06);}"
        )
        dp_lay = QVBoxLayout(self._model_detail_panel)
        dp_lay.setContentsMargins(0, 0, 0, 0)
        dp_lay.setSpacing(0)
        dp_head = QHBoxLayout()
        dp_head.setContentsMargins(22, 12, 14, 0)
        dp_title = QLabel(L("Model detayı"))
        self._model_detail_title = dp_title
        dp_title.setStyleSheet("color:#9a9a9a;font-size:11px;background:transparent;")
        dp_head.addWidget(dp_title)
        dp_head.addStretch()
        self._model_detail_close_btn = SvgButton("x", icon_size=14, icon_color="#9a9a9a")
        self._model_detail_close_btn.setCursor(Qt.PointingHandCursor)
        self._model_detail_close_btn.setFixedSize(30, 30)
        self._model_detail_close_btn.setStyleSheet(
            "QPushButton{background:transparent;border:none;border-radius:15px;}"
            "QPushButton:hover{background:rgba(255,255,255,0.10);}"
        )
        self._model_detail_close_btn.clicked.connect(self._close_model_detail)
        dp_head.addWidget(self._model_detail_close_btn)
        dp_lay.addLayout(dp_head)

        self._model_detail_scroll = QScrollArea()
        self._model_detail_scroll.setWidgetResizable(True)
        self._model_detail_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._model_detail_scroll.setStyleSheet("border:none;background:transparent;")
        self._model_detail_inner = QWidget()
        self._model_detail_inner.setStyleSheet("background:transparent;")
        self._model_detail_layout = QVBoxLayout(self._model_detail_inner)
        self._model_detail_layout.setContentsMargins(24, 8, 24, 24)
        self._model_detail_layout.setSpacing(10)
        self._model_detail_layout.setAlignment(Qt.AlignTop)
        self._model_detail_scroll.setWidget(self._model_detail_inner)
        dp_lay.addWidget(self._model_detail_scroll, 1)
        self._model_detail_panel.setVisible(False)

        body_row.addWidget(self._company_list_widget)
        body_row.addWidget(self._library_scroll, 1)
        body_row.addWidget(self._model_detail_panel)
        reco_root.addLayout(body_row, 1)

        self._selected_company = None
        self._expanded_model = None
        self._selected_model_name = None
        self._model_row_widgets = {}
        self._model_row_labels = {}
        self._library_cards = {}
        self._library_card_cache = {}
        self._library_intent = "for_you"
        self._library_sort = "recommended"
        self._detail_ref = None

        self.chat_panel = QWidget()
        self.chat_panel.setStyleSheet("background:transparent;")
        self.chat_panel_layout = QVBoxLayout(self.chat_panel)
        self.chat_panel_layout.setContentsMargins(0, 0, 0, 0)
        self.chat_panel_layout.setSpacing(0)

        # ── Hardware monitor — above the chat panel, aligned right ──
        self.hw_monitor_bar = QWidget()
        self.hw_monitor_bar.setStyleSheet("background:transparent;")
        hw_bar_layout = QHBoxLayout(self.hw_monitor_bar)
        hw_bar_layout.setContentsMargins(0, 10, 12, 6)
        hw_bar_layout.setSpacing(6)
        hw_bar_layout.addStretch()

        self._hw_cpu_chart = HwLineChart("CPU", "#4fc3f7")
        self._hw_ram_chart = HwLineChart("RAM", "#81c784")
        self._hw_gpu_chart = HwLineChart("GPU", "#ffb74d")
        self._hw_vram_chart = HwLineChart("VRAM", "#ce93d8")
        for chart in (self._hw_cpu_chart, self._hw_ram_chart, self._hw_gpu_chart, self._hw_vram_chart):
            hw_bar_layout.addWidget(chart)

        self.hw_monitor_bar.setVisible(self._show_hw_monitor)
        self.chat_panel_layout.addWidget(self.hw_monitor_bar)
        if self._show_hw_monitor:
            self._hw_timer.start(2000)
            self._refresh_hw_monitor()

        self.chat_panel_layout.addWidget(self.mode_bar)
        self.chat_panel_layout.addWidget(self.scroll)

        content_layout.addWidget(self.home_panel)
        content_layout.addWidget(self.recommendations_panel)
        content_layout.addWidget(self.chat_panel)
        content_layout.addWidget(self.settings_panel)

        # Chip area — left of the message box, on the same line
        self.chip_container = QWidget()
        self.chip_container.setStyleSheet("background:transparent;")
        self.chip_layout = QHBoxLayout(self.chip_container)
        self.chip_layout.setContentsMargins(0, 0, 0, 0)
        self.chip_layout.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.chip_container.setVisible(False)
        self.chip_container.setFixedWidth(700)

        # Input
        self.sidebar_toggle_btn = SvgButton("panel-left-close", icon_size=18, icon_color="#9a9a9a")
        self.sidebar_toggle_btn.setFixedSize(34, 48)
        self.sidebar_toggle_btn.setCursor(Qt.PointingHandCursor)
        self.sidebar_toggle_btn.clicked.connect(self.toggle_sidebar)
        self.sidebar_toggle_btn.setStyleSheet("QPushButton{background:#1a1a1a;border:none;border-radius:6px;}QPushButton:hover{background:#333333;}")

        self.sidebar_toggle_wrap = QWidget()
        self.sidebar_toggle_wrap.setFixedWidth(42)
        self.sidebar_toggle_wrap.setStyleSheet("background:transparent;")
        sidebar_toggle_layout = QVBoxLayout(self.sidebar_toggle_wrap)
        sidebar_toggle_layout.setContentsMargins(4, 0, 4, 0)
        sidebar_toggle_layout.setSpacing(0)
        sidebar_toggle_layout.addStretch()
        sidebar_toggle_layout.addWidget(self.sidebar_toggle_btn, alignment=Qt.AlignHCenter)
        sidebar_toggle_layout.addStretch()

        self.mic_button = SvgButton("mic", icon_size=20, icon_color=COMPOSER_ICON_COLOR)
        self.mic_button.setFixedSize(40, 40)
        self.mic_button.clicked.connect(self.start_mic)
        self.mic_button.setStyleSheet("background:transparent;border:none;border-radius:20px;")
        self.mic_button.set_hover_color(COMPOSER_ICON_HOVER, COMPOSER_ICON_COLOR)

        self.think_button = SvgButton("brain", icon_size=20, icon_color="#3b82f6")
        self.think_button.setFixedSize(40, 40)
        self.think_button.setCursor(Qt.PointingHandCursor)
        self.think_button.clicked.connect(self._toggle_thinking)
        self.think_button.setStyleSheet("background:transparent;border:none;border-radius:20px;")
        self.think_button.set_hover_color(COMPOSER_ICON_HOVER, COMPOSER_ICON_COLOR)

        self.plus_button = SvgButton("paperclip", icon_size=20, icon_color=COMPOSER_ICON_COLOR)
        self.plus_button.setFixedSize(40, 40)
        self.plus_button.clicked.connect(self.on_plus_clicked)
        self.plus_button.setToolTip(L("Dosya veya resim ekle (ekran görüntüsünü Ctrl+V ile de yapıştırabilirsin)"))
        self.plus_button.setStyleSheet("background:transparent;border:none;border-radius:20px;")
        self.plus_button.set_hover_color(COMPOSER_ICON_HOVER, COMPOSER_ICON_COLOR)

        self.input = ComposerInput()
        self.input.imagesPasted.connect(self._attach_qimages)
        self.input.filesDropped.connect(self._attach_paths)
        self.input.setPlaceholderText(T("input_placeholder"))
        self.input.setAcceptRichText(False)
        self.input.document().setDocumentMargin(0)
        self.input.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.input.setLineWrapMode(QTextEdit.WidgetWidth)
        self.input.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.input.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.input.enterPressed.connect(self._on_composer_enter)
        self.input.textChanged.connect(self._adjust_composer_input_height)
        # At startup the box is measured before it has its real width and the empty input passed
        # for multi-line: icons and text sat at the bottom until the first keystroke.
        self.input.widthChanged.connect(lambda: QTimer.singleShot(0, self._adjust_composer_input_height))
        self.input.textChanged.connect(self._update_composer_halo)
        self.input.setMinimumHeight(48)
        self.input.setStyleSheet("background:transparent;border:none;padding:0 6px 0 2px;color:white;font-size:14px;")

        self.send_button = SvgButton("arrow-up", "", icon_size=17, icon_color="#ffffff")
        self.send_button.clicked.connect(self._on_send_button_clicked)
        self.send_button.setFixedSize(40, 40)
        self.send_button.setStyleSheet("background:#3b82f6;color:white;border:none;border-radius:20px;padding:0;")

        self.input_shell = QWidget()
        self.input_shell.setStyleSheet("background:transparent;")
        self.input_shell.setFixedWidth(700)
        # The message box, and under it (outside the box) the row of buttons and the model picker
        self.input_layout = QVBoxLayout(self.input_shell)
        self.input_layout.setContentsMargins(0, 0, 0, 0)
        self.input_layout.setSpacing(4)

        self.composer_box = QFrame()
        self.composer_box.setMinimumHeight(56)
        self.composer_layout = QHBoxLayout(self.composer_box)
        self.composer_layout.setContentsMargins(14, 8, 10, 8)
        self.composer_layout.setSpacing(4)
        # chip_container goes inside composer_box, before the input (added on rebuild)

        self.bottom_composer_wrap = QWidget()
        self.bottom_composer_wrap.setStyleSheet("background:transparent;")
        self.bottom_composer_layout = QVBoxLayout(self.bottom_composer_wrap)
        # Little room at the bottom: the button row under the box already leaves space for the listening glow
        self.bottom_composer_layout.setContentsMargins(16, 4, 16, 8)
        self.bottom_composer_layout.setSpacing(8)

        main_layout.addWidget(self.content, 1)
        main_layout.addWidget(self.bottom_composer_wrap)

        root.addWidget(self.left_panel)
        root.addWidget(self.sidebar_toggle_wrap)
        root.addWidget(center)

        self._rebuild_settings_panel()

        # First load of the backend UI
        self._on_backend_changed(self.backend_combo.currentIndex())

        self.load_saved_chats()
        self._refresh_welcome_message()
        self._refresh_recommendations_panel()
        self._sync_center_view()
        self._refresh_stylesheet()
        self._apply_font_size_to_ui()

        # Load the last used GGUF model automatically at startup
        if (self._auto_load_last_model and HAS_LLAMA_CPP
                and self._active_backend == "GGUF / llama.cpp" and self._active_model):
            last_model_path = next(
                (p for p in self._loaded_models
                 if os.path.basename(p) == self._active_model and os.path.exists(p)),
                None,
            )
            if last_model_path:
                self._load_gguf_model(last_model_path)

        if llm is None and self._active_backend == "GGUF / llama.cpp":
            self._settings_open = False
            self._sync_center_view()
        QTimer.singleShot(900, self._maybe_start_tour)
        QTimer.singleShot(5000, self._auto_check_updates)

    # ── New version check ──
    def _auto_check_updates(self):
        """At most about once a day, so restarting the app does not ask GitHub every time."""
        if self._check_updates and time.time() - self._last_update_check >= 20 * 3600:
            self._check_for_updates(manual=False)

    def _check_for_updates(self, manual=False):
        if self._update_thread is not None and self._update_thread.isRunning():
            return
        self._update_found = False
        thread = UpdateCheckThread()
        thread.found.connect(self._on_update_found)
        thread.done.connect(lambda ok, m=manual: self._on_update_checked(ok, m))
        self._update_thread = thread
        btn = getattr(self, "about_update_btn", None)
        if manual and btn is not None and not _qt_deleted(btn):
            btn.setText(L("Denetleniyor…"))
            btn.setEnabled(False)
        thread.start()

    def _on_update_found(self, version, url):
        self._update_found = True
        self.notify(L("DeskLLM {0} çıktı. Şu an kullandığın sürüm: {1}.").format(version, APP_VERSION),
                    "info", title=L("Yeni sürüm var"),
                    action=(L("İndirme Sayfasını Aç"), lambda u=url: QDesktopServices.openUrl(QUrl(u))), seconds=0)

    def _on_update_checked(self, ok, manual):
        if ok:
            self._last_update_check = time.time()
            self._save_config()
        btn = getattr(self, "about_update_btn", None)
        if btn is not None and not _qt_deleted(btn):
            btn.setText(L("Güncellemeleri Denetle"))
            btn.setEnabled(True)
        if manual and not self._update_found:
            if ok:
                self.notify(L("DeskLLM güncel. Kullandığın sürüm: {0}.").format(APP_VERSION), "success")
            else:
                self.notify(L("Yeni sürüm denetlenemedi. İnternet bağlantını kontrol edip tekrar dene."), "warning")

    # ── In-app notices ──
    def notify(self, text, kind="info", title=None, detail=None, action=None, seconds=None):
        """Shows a notice at the top of the window instead of a pop-up.
        kind: error | warning | info | success; detail: technical text shown on hover;
        action: (button text, function)."""
        if self._notice_box is None:
            self._notice_box = QWidget(self)
            self._notice_box.setStyleSheet("background:transparent;")
            box_lay = QVBoxLayout(self._notice_box)
            box_lay.setContentsMargins(0, 0, 0, 0)
            box_lay.setSpacing(8)
        cards = [c for c in self._notices if not _qt_deleted(c)]
        if any(c.text == text for c in cards):
            return      # the same notice is already on screen
        while len(cards) >= 3:
            cards.pop(0).dismiss()
        if seconds is None:
            seconds = {"error": 10, "warning": 8}.get(kind, 5)
        card = NoticeCard(text, kind, title, detail, action, seconds, self._notice_box)
        card.closed.connect(self._on_notice_closed)
        self._notices = cards + [card]
        self._notice_box.layout().addWidget(card)
        card.show()
        self._place_notices()

    def _notify_error(self, where, raw, title=None, action=None):
        """A friendly sentence on screen; the technical text goes to the error log and the hover text."""
        _log_error(where, raw)
        self.notify(_friendly_error(raw), "error", title=title, detail=str(raw), action=action)

    def _on_notice_closed(self, card):
        self._notices = [c for c in self._notices if c is not card and not _qt_deleted(c)]
        QTimer.singleShot(0, self._place_notices)

    def _place_notices(self):
        box = self._notice_box
        if box is None or _qt_deleted(box):
            return
        if not self._notices:
            box.hide()
            return
        left = self.left_panel.width() if self.left_panel.isVisible() else 0
        width = max(260, min(460, self.width() - left - 40))
        box.setFixedWidth(width)
        for card in self._notices:
            card.setFixedWidth(width)       # wrapped text gets its real height only at a fixed width
            card.setFixedHeight(card.layout().totalHeightForWidth(width))
        box.adjustSize()
        box.move(left + (self.width() - left - width) // 2, 16)
        box.show()
        box.raise_()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._place_notices()

    def _show_library(self):
        if not self._recommendations_open:
            self.toggle_recommendations()

    def _show_settings(self, category):
        if not self._settings_open:
            self.toggle_settings()
        self._set_settings_category(category)

    # ── First-run tour ──
    def _maybe_start_tour(self):
        if not self._tour_done:
            self.start_tour()

    def start_tour(self):
        """A short walk through the main parts: shown once on the first start, again from Settings."""
        if self._tour is not None and not _qt_deleted(self._tour):
            return
        if self._settings_open or self._recommendations_open:
            self._settings_open = False
            self._recommendations_open = False
            self._sync_center_view()
        ready = llm is not None
        steps = [
            (None, L("DeskLLM'e hoş geldin"),
             L("Yapay zekâ modellerini kendi bilgisayarında çalıştırırsın, sohbetlerin bilgisayarından çıkmaz. Bölümleri bir dakikada gezelim."), ""),
            (self.recommendations_button, self._recommendations_text("sidebar"),
             L("Bilgisayarına uygun modelleri burada bulur, tek tıkla indirirsin. İşe buradan bir model indirerek başla."), "right"),
            (self.sidebar_model_card, L("Model durumu"),
             L("Yüklü model burada görünür. Tıklayınca modeli değiştirebilir ya da bilgisayarındaki bir modeli açabilirsin."), "right"),
            (self.composer_box, L("Mesaj kutusu"),
             L("Sorunu buraya yaz. Enter gönderir, Shift+Enter yeni satıra geçer."), "above"),   # below it sit the buttons
            (self.plus_button, L("Dosya ve resim ekle"),
             L("PDF, Word, kod dosyası ya da resim ekle, model cevabı bunlara bakarak verir. Dosyaları kutuya sürükleyip bırakabilirsin de."), "below"),
            (self.mic_button, L("Sesle yaz"),
             L("Konuş, söylediklerin yazıya dönsün. Sustuğunda kendiliğinden durur; hangi dilde konuştuğunu da kendisi anlar."), "below"),
            (self.think_button, L("Düşünme modu"),
             L("Açıkken model cevaplamadan önce düşünür: zor sorularda daha iyi, ama daha yavaş. Düğme renklenince açıktır."), "below"),
            (self.new_chat_button, L("Yeni sohbet"),
             L("Temiz bir sohbet başlatır. Sohbetlerin ilk cevaptan sonra kendiliğinden kaydedilir."), "right"),
            (self.saved_label, L("Kayıtlı sohbetler"),
             L("Eski sohbetlerin burada listelenir. Aramak için üstteki kutuyu, silmek ve diğer seçenekler için sohbetin sağındaki üç noktayı kullan."), "right"),
            (self.settings_button, L("Ayarlar"),
             L("Dil, koyu ya da açık tema, modelin ekran kartında mı işlemcide mi çalışacağı ve cevap uzunluğu burada."), "right"),
            (None, L("Hazırsın"),
             L("Modelin hazır, ilk mesajını yazabilirsin.") if ready else
             L("Şimdi bilgisayarına uygun bir model indir, sonra ilk mesajını yaz.")
             + " " + L("Bu turu Ayarlar → Uygulama Ayarları'ndan yeniden açabilirsin."), ""),
        ]
        self._tour = GuideTour(self, steps, L("Başla") if ready else L("Modelleri Göster"), self._tour_finished)

    def _tour_finished(self, completed):
        self._tour = None
        if not self._tour_done:
            self._tour_done = True
            self._save_config()
        if completed and llm is None and not self._recommendations_open:
            self.toggle_recommendations()

    # ─────────────── CONFIG ───────────────
    def _get_system_ram_total_gb(self):
        if os.name != "nt":
            return None
        try:
            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
                return None
            return stat.ullTotalPhys / (1024 ** 3)
        except Exception:
            return None

    def _refresh_hw_monitor(self):
        if not self._show_hw_monitor:
            return
        # CPU
        try:
            if HAS_PSUTIL:
                cpu_pct = psutil.cpu_percent(interval=None)
                self._hw_cpu_chart.add_value(cpu_pct, f"{cpu_pct:.0f}%")
        except Exception:
            pass
        # RAM (system wide)
        try:
            if HAS_PSUTIL:
                vm = psutil.virtual_memory()
                ram_pct = vm.percent
                ram_used = vm.used / (1024**3)
                ram_total = vm.total / (1024**3)
                self._hw_ram_chart.add_value(ram_pct, f"{ram_used:.1f}/{ram_total:.0f}G")
        except Exception:
            pass
        # GPU & VRAM (pynvml)
        gpu_ok = False
        try:
            if HAS_PYNVML:
                handle = pynvml.nvmlDeviceGetHandleByIndex(0)
                util = pynvml.nvmlDeviceGetUtilizationRates(handle)
                mem_info = pynvml.nvmlDeviceGetMemoryInfo(handle)
                gpu_pct = util.gpu
                vram_used = mem_info.used / (1024**3)
                vram_total = mem_info.total / (1024**3)
                vram_pct = mem_info.used / mem_info.total * 100
                self._hw_gpu_chart.add_value(gpu_pct, f"{gpu_pct:.0f}%")
                self._hw_vram_chart.add_value(vram_pct, f"{vram_used:.1f}/{vram_total:.0f}G")
                gpu_ok = True
        except Exception:
            pass
        if not gpu_ok:
            self._hw_gpu_chart.add_value(0, "N/A")
            self._hw_vram_chart.add_value(0, "N/A")

    def _clear_layout_deep(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            child_layout = item.layout()
            widget = item.widget()
            if child_layout:
                self._clear_layout_deep(child_layout)
            if widget:
                widget.setParent(None)

    # ── Settings: shared building blocks (card, row, control styles) ──
    _SET_INPUT_QSS = (
        "QLineEdit{background:#1a1a1a;color:#e6e6e6;border:1px solid #3d3d3d;border-radius:8px;"
        "padding:0 10px;font-size:12px;}"
        "QLineEdit:focus{border:1px solid " + SETTINGS_ACCENT + ";}"
    )
    _SET_COMBO_QSS = (
        "QComboBox{background:#1a1a1a;color:#e6e6e6;border:1px solid #3d3d3d;border-radius:8px;"
        "padding:0 10px;font-size:12px;}"
        "QComboBox:hover{border:1px solid #4a4a4a;}"
        "QComboBox:focus{border:1px solid " + SETTINGS_ACCENT + ";}"
        "QComboBox QAbstractItemView{background:#242424;color:#e6e6e6;border:1px solid #3d3d3d;"
        "selection-background-color:" + SETTINGS_ACCENT + ";outline:none;}"
    )
    _SET_BTN_SECONDARY = (
        "QPushButton{background:rgba(255,255,255,0.06);color:#e6e6e6;border:1px solid rgba(255,255,255,0.10);"
        "border-radius:9px;padding:0 14px;font-size:12px;}"
        "QPushButton:hover{background:rgba(255,255,255,0.10);border:1px solid rgba(255,255,255,0.18);}"
        "QPushButton:pressed{background:rgba(255,255,255,0.06);}"
    )

    _SET_SLIDER_QSS = (
        "QSlider{background:transparent;min-height:22px;}"
        "QSlider::groove:horizontal{background:#3d3d3d;height:4px;border-radius:2px;}"
        "QSlider::sub-page:horizontal{background:" + SETTINGS_ACCENT + ";height:4px;border-radius:2px;}"
        "QSlider::handle:horizontal{background:#ffffff;border:3px solid " + SETTINGS_ACCENT + ";"
        "width:12px;height:12px;margin:-7px 0;border-radius:9px;}"
        "QSlider::handle:horizontal:hover{background:#e8f0ff;}"
    )

    def _settings_card(self, title=None, icon=None):
        """Rounded card around a settings group. Returns (card, inner layout)."""
        card = QFrame()
        card.setObjectName("set_card")
        card.setStyleSheet(
            "#set_card{background:#242424;border:1px solid rgba(255,255,255,0.06);border-radius:14px;}"
        )
        lay = QVBoxLayout(card)
        lay.setContentsMargins(20, 16, 20, 10)
        lay.setSpacing(0)
        if title is not None:
            head = QHBoxLayout()
            head.setContentsMargins(0, 0, 0, 6)
            head.setSpacing(10)
            if icon:
                head.addWidget(SvgLabel(icon, 16, "#8ab4ff"))
            title_lbl = title if isinstance(title, QLabel) else QLabel(title)
            title_lbl.setStyleSheet("color:#e6e6e6;font-size:14px;font-weight:bold;background:transparent;")
            head.addWidget(title_lbl)
            head.addStretch()
            lay.addLayout(head)
        return card, lay

    def _version_info(self):
        from PySide6.QtCore import qVersion
        engine = getattr(sys.modules.get("llama_cpp"), "__version__", "-")
        return [(L("Sürüm"), APP_VERSION), (L("Model motoru"), f"llama-cpp-python {engine}"),
                (L("Ekran kartı desteği"), (L("Var") + (" (CUDA)" if CUDA_ACTIVE else "")) if _gpu_offload_available() else L("Yok")),
                ("Python", platform.python_version()), ("Qt", f"{qVersion()} (PySide6)"),
                (L("İşletim sistemi"), _os_label())]

    def _copy_version_info(self):
        QApplication.clipboard().setText("DeskLLM\n" + "\n".join(f"{k}: {v}" for k, v in self._version_info()))
        self.about_copy_btn.setText(L("Kopyalandı!"))
        QTimer.singleShot(2000, lambda: None if _qt_deleted(self.about_copy_btn)
                          else self.about_copy_btn.setText(L("Sürüm Bilgisini Kopyala")))

    def _open_error_log(self):
        path = os.path.join(CHATS_DIR, "_error_log.txt")
        if os.path.exists(path):
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))
        else:
            self.notify(L("Henüz kaydedilmiş bir hata yok."), "info")

    def _build_about_page(self, layout):
        card, lay = self._settings_card()
        head = QHBoxLayout()
        head.setContentsMargins(0, 4, 0, 10)
        head.setSpacing(14)
        logo = QLabel()
        logo.setStyleSheet("background:transparent;")
        logo.setPixmap(QPixmap(os.path.join(BASE_DIR, "assets", "deskllm.png")).scaled(52, 52, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        head.addWidget(logo, 0, Qt.AlignTop)
        names = QVBoxLayout()
        names.setSpacing(3)
        title = QLabel("DeskLLM")
        title.setStyleSheet("color:#ffffff;font-size:20px;font-weight:bold;background:transparent;")
        names.addWidget(title)
        version = QLabel(L("Sürüm {0}").format(APP_VERSION))
        version.setStyleSheet("color:#8ab4ff;font-size:12px;background:transparent;")
        names.addWidget(version)
        about = QLabel(L("Yapay zeka modellerini tamamen kendi bilgisayarında çalıştıran masaüstü sohbet uygulaması. Sohbetlerin bu bilgisayarda kalır."))
        about.setWordWrap(True)
        about.setStyleSheet("color:#9a9a9a;font-size:12px;background:transparent;padding-top:4px;")
        names.addWidget(about)
        head.addLayout(names, 1)
        lay.addLayout(head)
        layout.addWidget(card)

        info_card, info_lay = self._settings_card(L("Sistem Bilgileri"), "monitor")
        for i, (name, value) in enumerate(self._version_info()):
            value_lbl = QLabel(str(value))
            value_lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)
            value_lbl.setStyleSheet("color:#e6e6e6;font-size:12px;background:transparent;")
            info_lay.addWidget(self._settings_row(name, None, value_lbl, first=i == 0))
        layout.addWidget(info_card)

        help_card, help_lay = self._settings_card(L("Destek"), "folder")
        self.about_copy_btn = QPushButton(L("Sürüm Bilgisini Kopyala"))
        running = self._update_thread is not None and self._update_thread.isRunning()
        self.about_update_btn = QPushButton(L("Denetleniyor…") if running else L("Güncellemeleri Denetle"))
        self.about_update_btn.setEnabled(not running)
        buttons = [(self.about_update_btn, lambda: self._check_for_updates(manual=True)),
                   (self.about_copy_btn, self._copy_version_info),
                   (QPushButton(L("Hata Günlüğünü Aç")), self._open_error_log),
                   (QPushButton(L("Veri Klasörünü Aç")), lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(CHATS_DIR)))]
        row = QHBoxLayout()
        row.setContentsMargins(0, 6, 0, 8)
        row.setSpacing(8)
        for button, action in buttons:
            button.setFixedHeight(34)
            button.setCursor(Qt.PointingHandCursor)
            button.setStyleSheet(self._SET_BTN_SECONDARY)
            button.clicked.connect(lambda _=False, a=action: a())
            row.addWidget(button)
        row.addStretch()
        help_lay.addLayout(row)
        layout.addWidget(help_card)

        credits = QLabel(L("llama.cpp, whisper.cpp, Qt (PySide6) ve Lucide Icons ile geliştirildi."))
        credits.setStyleSheet("color:#6f6f6f;font-size:11px;background:transparent;padding:0 4px;")
        layout.addWidget(credits)
        layout.addStretch()

    def _settings_row(self, title, desc=None, control=None, first=False):
        """Single settings row with title + description on the left and a control on the right."""
        row = QWidget()
        row.setObjectName("set_row")
        row.setAttribute(Qt.WA_StyledBackground, True)
        border = "" if first else "border-top:1px solid rgba(255,255,255,0.06);"
        row.setStyleSheet("#set_row{background:transparent;border:none;" + border + "}")
        h = QHBoxLayout(row)
        h.setContentsMargins(0, 12, 0, 12)
        h.setSpacing(16)
        col = QVBoxLayout()
        col.setSpacing(3)
        title_lbl = title if isinstance(title, QLabel) else QLabel(title)
        title_lbl.setStyleSheet("color:#e6e6e6;font-size:13px;background:transparent;")
        col.addWidget(title_lbl)
        if desc is not None:
            desc_lbl = desc if isinstance(desc, QLabel) else QLabel(desc)
            desc_lbl.setWordWrap(True)
            desc_lbl.setStyleSheet("color:#9a9a9a;font-size:11px;background:transparent;")
            col.addWidget(desc_lbl)
        h.addLayout(col, 1)
        if isinstance(control, QLayout):
            h.addLayout(control)
        elif control is not None:
            h.addWidget(control, 0, Qt.AlignVCenter)
        return row

    # ── Voice and Speech ──
    # Speech recognition: Whisper (whisper.cpp) on this computer, on the graphics card when there is one
    # (Vulkan). Each file understands every language.
    _WHISPER_MODELS = [
        {"id": "turbo", "label": "Whisper large-v3-turbo", "file": "ggml-large-v3-turbo-q5_0.bin", "size_mb": 547,
         "url": "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo-q5_0.bin",
         "desc": "En doğru yazan; ekran kartıyla hızlı çalışır"},
        {"id": "small", "label": "Whisper small", "file": "ggml-small-q5_1.bin", "size_mb": 181,
         "url": "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small-q5_1.bin",
         "desc": "Daha hafif; ekran kartı olmayan bilgisayarlar için"},
    ]
    _SPEECH_LANGS = (("auto", "Otomatik"), ("tr", "Türkçe"), ("en", "İngilizce"))

    def _whisper_info(self, model_id):
        return next(m for m in self._WHISPER_MODELS if m["id"] == model_id)

    def _whisper_model_path(self, model_id):
        return os.path.join(WHISPER_DIR, self._whisper_info(model_id)["file"])

    def _whisper_installed(self, model_id):
        return os.path.isfile(self._whisper_model_path(model_id))

    def _active_whisper(self):
        """The model the microphone uses: the chosen one, or the other one when only that is on the computer."""
        if self._whisper_installed(self._whisper_choice):
            return self._whisper_choice
        return next((m["id"] for m in self._WHISPER_MODELS if self._whisper_installed(m["id"])), None)

    def _whisper_ready(self):
        return self._active_whisper() is not None

    @staticmethod
    def _old_vosk_dirs():
        """Speech packs of the old Vosk recognizer (before 0.9.1); they are no longer used."""
        root = os.path.join(BASE_DIR, "models")
        try:
            return [os.path.join(root, d) for d in sorted(os.listdir(root))
                    if d.startswith("vosk-") and os.path.isdir(os.path.join(root, d))]
        except OSError:
            return []

    def _build_voice_settings(self, voice_layout):
        voice_layout.addWidget(self._build_tts_card())
        lang_card, lang_lay = self._settings_card(L("Konuşma tanıma"), "mic")
        seg = QFrame()
        seg.setObjectName("voice_seg")
        seg.setStyleSheet("#voice_seg{background:#1a1a1a;border:1px solid #3d3d3d;border-radius:10px;}")
        seg_lay = QHBoxLayout(seg)
        seg_lay.setContentsMargins(3, 3, 3, 3)
        seg_lay.setSpacing(2)
        self._voice_lang_buttons = {}
        for key, label in self._SPEECH_LANGS:
            b = QPushButton(L(label))
            b.setCheckable(True)
            b.setFixedHeight(28)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _, lg=key: self._set_voice_lang(lg))
            self._voice_lang_buttons[key] = b
            seg_lay.addWidget(b)
        self._voice_lang_hint = QLabel("")
        self._voice_lang_hint.setWordWrap(True)
        lang_lay.addWidget(self._settings_row(L("Konuşma dili"), self._voice_lang_hint, seg, first=True))
        voice_layout.addWidget(lang_card)

        # Microphone: device choice, level test, auto send
        mic_card, mic_lay = self._settings_card(L("Mikrofon"), "mic")
        self.mic_device_combo = QComboBox()
        self.mic_device_combo.setFixedSize(270, 34)
        self.mic_device_combo.setStyleSheet(self._SET_COMBO_QSS)
        self.mic_device_combo.addItem(L("Sistem varsayılanı"), "")
        for name, _idx in self._mic_devices():
            self.mic_device_combo.addItem(name, name)
        i = self.mic_device_combo.findData(self._mic_device)
        self.mic_device_combo.setCurrentIndex(i if i >= 0 else 0)
        self.mic_device_combo.currentIndexChanged.connect(self._on_mic_device_changed)
        mic_lay.addWidget(self._settings_row(
            L("Giriş cihazı"), L("Konuşurken kullanılacak mikrofon"), self.mic_device_combo, first=True))

        test_ctrl = QHBoxLayout()
        test_ctrl.setSpacing(10)
        self.mic_test_bar = QProgressBar()
        self.mic_test_bar.setRange(0, 100)
        self.mic_test_bar.setTextVisible(False)
        self.mic_test_bar.setFixedSize(170, 8)
        self.mic_test_bar.setStyleSheet(
            "QProgressBar{background:#3d3d3d;border:none;border-radius:4px;}"
            "QProgressBar::chunk{background:#4ade80;border-radius:4px;}"
        )
        test_ctrl.addWidget(self.mic_test_bar, 0, Qt.AlignVCenter)
        self.mic_test_btn = QPushButton(L("Test et"))
        self.mic_test_btn.setFixedHeight(32)
        self.mic_test_btn.setCursor(Qt.PointingHandCursor)
        self.mic_test_btn.setStyleSheet(self._SET_BTN_SECONDARY)
        self.mic_test_btn.clicked.connect(self._toggle_mic_test)
        test_ctrl.addWidget(self.mic_test_btn)
        mic_lay.addWidget(self._settings_row(
            L("Mikrofon testi"), L("Teste basıp konuş; çubuk sesine göre hareket etmeli."), test_ctrl))

        self.voice_auto_send_toggle = ToggleSwitch(self._voice_auto_send)

        def _on_auto_send(checked):
            self._voice_auto_send = checked
            self._flash_settings_saved(self._save_config())

        self.voice_auto_send_toggle.toggled.connect(_on_auto_send)
        mic_lay.addWidget(self._settings_row(
            L("Konuşma bitince otomatik gönder"),
            L("Söylediğin metin yazı kutusuna gelince beklemeden yapay zekaya gönderilir."),
            self.voice_auto_send_toggle))
        voice_layout.addWidget(mic_card)

        models_card, models_lay = self._settings_card(L("Ses tanıma modelleri"), "download")
        self._voice_models_box = QWidget()
        self._voice_models_box.setStyleSheet("background:transparent;")
        self._voice_models_lay = QVBoxLayout(self._voice_models_box)
        self._voice_models_lay.setContentsMargins(0, 0, 0, 0)
        self._voice_models_lay.setSpacing(0)
        models_lay.addWidget(self._voice_models_box)
        note = QLabel(L("Whisper modelleri bir kez indirilir ve tamamen bilgisayarında çalışır; konuşman internete gönderilmez."))
        note.setWordWrap(True)
        note.setContentsMargins(0, 8, 0, 8)
        note.setStyleSheet("color:#9a9a9a;font-size:11px;background:transparent;")
        models_lay.addWidget(note)
        voice_layout.addWidget(models_card)
        voice_layout.addStretch()
        self._refresh_voice_settings()

    def _refresh_voice_settings(self):
        """Redraws the language buttons, hint and model row from the current state."""
        if not hasattr(self, "_voice_models_lay") or _qt_deleted(self._voice_models_lay):
            return
        for lang, b in self._voice_lang_buttons.items():
            b.setChecked(lang == self._voice_lang)
            b.setStyleSheet(self._lang_btn_style(lang == self._voice_lang))
        if not self._whisper_ready():
            self._voice_lang_hint.setText(L("Ses tanıma modeli yüklü değil — aşağıdan indir."))
            self._voice_lang_hint.setStyleSheet("color:#fbbf24;font-size:11px;background:transparent;")
        else:
            self._voice_lang_hint.setText(
                L("Hangi dilde konuştuğunu kendisi anlar.") if self._voice_lang == "auto"
                else L("Sadece bu dilde konuşursan biraz daha doğru yazar."))
            self._voice_lang_hint.setStyleSheet("color:#9a9a9a;font-size:11px;background:transparent;")

        self._clear_layout_deep(self._voice_models_lay)
        active = self._active_whisper()
        for i, m in enumerate(self._WHISPER_MODELS):
            mid = m["id"]
            path = self._whisper_model_path(mid)
            installed = self._whisper_installed(mid)
            dl = self._voice_downloads.get(mid)
            if installed:
                desc = f"{L(m['desc'])}  ·  {self._path_size(path) / 1000 ** 2:.0f} MB  ·  " + L("Yüklü")
            else:
                desc = f"{L(m['desc'])}  ·  ~{m['size_mb']} MB  ·  " + L("Yüklü değil")
            ctrl = QHBoxLayout()
            ctrl.setSpacing(8)
            if dl:
                bar = QProgressBar()
                bar.setRange(0, 100)
                bar.setTextVisible(False)
                bar.setFixedSize(140, 6)
                bar.setStyleSheet(
                    "QProgressBar{background:#3d3d3d;border:none;border-radius:3px;}"
                    "QProgressBar::chunk{background:" + SETTINGS_ACCENT + ";border-radius:3px;}"
                )
                lbl = QLabel("")
                lbl.setStyleSheet("color:#c8c8c8;font-size:11px;background:transparent;")
                lbl.setMinimumWidth(96)
                ctrl.addWidget(lbl)
                ctrl.addWidget(bar, 0, Qt.AlignVCenter)
                dl["bar"], dl["lbl"] = bar, lbl
                self._update_voice_dl_widgets(mid)
                cancel = SvgButton("x", icon_size=13, icon_color="#9a9a9a")
                cancel.setFixedSize(30, 30)
                cancel.setCursor(Qt.PointingHandCursor)
                cancel.setToolTip(L("İptal"))
                cancel.setStyleSheet(self._SET_BTN_SECONDARY)
                cancel.clicked.connect(lambda _, x=mid: self._cancel_voice_model_download(x))
                ctrl.addWidget(cancel)
            elif installed:
                if mid == active:
                    badge = QLabel(L("Kullanılıyor"))
                    badge.setStyleSheet("color:#8ab4ff;background:rgba(59,130,246,0.16);border-radius:9px;"
                                        "padding:3px 10px;font-size:11px;font-weight:bold;")
                    ctrl.addWidget(badge)
                else:
                    use_btn = QPushButton(L("Bunu kullan"))
                    use_btn.setFixedHeight(32)
                    use_btn.setCursor(Qt.PointingHandCursor)
                    use_btn.setStyleSheet(self._SET_BTN_SECONDARY)
                    use_btn.clicked.connect(lambda _, x=mid: self._set_whisper_choice(x))
                    ctrl.addWidget(use_btn)
                del_btn = SvgButton("trash-2", icon_size=14, icon_color="#f87171")
                del_btn.setFixedSize(32, 32)
                del_btn.setCursor(Qt.PointingHandCursor)
                del_btn.setToolTip(L("Ses modelini sil"))
                del_btn.setStyleSheet(
                    "QPushButton{background:transparent;border:1px solid #333333;border-radius:8px;}"
                    "QPushButton:hover{background:rgba(248,113,113,0.12);border:1px solid #f87171;}"
                )
                del_btn.clicked.connect(lambda _, x=mid: self._delete_voice_model(x))
                ctrl.addWidget(del_btn)
            else:
                dl_btn = SvgButton("download", L("İndir"), icon_size=14, icon_color="#ffffff")
                dl_btn.setFixedHeight(32)
                dl_btn.setCursor(Qt.PointingHandCursor)
                dl_btn.setStyleSheet(
                    "QPushButton{background:" + SETTINGS_ACCENT + ";color:white;border:none;border-radius:9px;"
                    "padding:0 14px;font-size:12px;font-weight:bold;}"
                    "QPushButton:hover{background:#4d90ff;}"
                )
                dl_btn.clicked.connect(lambda _, x=mid: self._start_voice_model_download(x))
                ctrl.addWidget(dl_btn)
            self._voice_models_lay.addWidget(self._settings_row(m["label"], desc, ctrl, first=(i == 0)))

    # ── Read aloud ──
    _TTS_SAMPLES = {
        "tr": "Merhaba! Ben {0}. Yapay zekanın cevaplarını sana bu sesle okuyacağım.",
        "en": "Hi! I'm {0}. I will read the AI's answers to you with this voice.",
    }

    def _tts_voice_for(self, lang):
        voices = self._tts.voices_for(lang)
        if not voices:
            return None
        return next((v for v in voices if v["id"] == self._tts_voices.get(lang)), voices[0])

    def _toggle_speak_bubble(self, bubble):
        if self._tts.is_speaking() and self._tts_bubble is bubble:
            self._tts.stop()
            return
        self._speak_bubble(bubble)

    def _speak_bubble(self, bubble):
        if bubble is None or _qt_deleted(bubble):
            return
        if not self._tts.available():
            self.notify(L("Sesli okuma şu an yalnızca Windows'ta destekleniyor."), "info")
            return
        text = _speech_text(getattr(bubble, "_full_text", "") or "")
        if not text:
            return
        lang = self._tts_lang_mode if self._tts_lang_mode != "auto" else _guess_text_lang(text)
        voice = self._tts_voice_for(lang)
        if voice is None:
            self.notify(
                L("{0} için bilgisayarında kurulu bir okuma sesi yok.\nWindows Ayarları → Saat ve dil → Konuşma bölümünden ses ekleyebilirsin.").format(
                    L("Türkçe") if lang == "tr" else L("İngilizce")), "warning")
            return
        self._tts.stop()
        self._tts_bubble = bubble
        if self._tts.speak(text, voice["id"], self._tts_rate, self._tts_volume):
            bubble.set_speaking(True)

    def _on_tts_finished(self):
        bubble = self._tts_bubble
        self._tts_bubble = None
        if bubble is not None and not _qt_deleted(bubble):
            bubble.set_speaking(False)
        for btn in getattr(self, "_tts_preview_buttons", {}).values():
            if not _qt_deleted(btn):
                btn.setText(L("Dinle"))
                btn.set_icon("play", "#e6e6e6")

    def _preview_tts_voice(self, lang):
        btn = self._tts_preview_buttons.get(lang)
        playing = btn is not None and btn.text() == L("Durdur")
        self._tts.stop()
        if playing:
            return
        voice = self._tts_voice_for(lang)
        if voice is None:
            return
        self._tts_bubble = None
        if self._tts.speak(self._TTS_SAMPLES[lang].format(voice["name"]), voice["id"], self._tts_rate, self._tts_volume):
            btn.setText(L("Durdur"))
            btn.set_icon("square", SETTINGS_ACCENT)

    def _build_tts_card(self):
        """Read-aloud settings — same look and blue accent as the other settings cards."""
        card, lay = self._settings_card(L("Sesli Okuma"), "volume-2")

        self.tts_auto_toggle = ToggleSwitch(self._tts_auto_read)

        def _on_auto(checked):
            self._tts_auto_read = checked
            self._flash_settings_saved(self._save_config())

        self.tts_auto_toggle.toggled.connect(_on_auto)
        lay.addWidget(self._settings_row(
            L("Cevapları otomatik oku"),
            L("Açıksa yapay zekanın her cevabı gelir gelmez okunur. Kapalıyken cevabın altındaki \"Sesli oku\" düğmesini kullan."),
            self.tts_auto_toggle, first=True))

        if not self._tts.available():
            lay.addWidget(self._settings_row(L("Ses"), L("Sesli okuma şu an yalnızca Windows'ta destekleniyor.")))
            return card

        # Voice boxes per language
        tiles_row = QWidget()
        tiles_row.setObjectName("set_row")
        tiles_row.setAttribute(Qt.WA_StyledBackground, True)
        tiles_row.setStyleSheet("#set_row{background:transparent;border:none;border-top:1px solid rgba(255,255,255,0.06);}")
        tiles = QHBoxLayout(tiles_row)
        tiles.setContentsMargins(0, 14, 0, 14)
        tiles.setSpacing(12)
        self._tts_preview_buttons = {}
        self._tts_tiles = {}
        for lang, label in (("tr", L("Türkçe")), ("en", L("İngilizce"))):
            tile = QFrame()
            tile.setObjectName("tts_tile")
            tl = QVBoxLayout(tile)
            tl.setContentsMargins(14, 12, 14, 12)
            tl.setSpacing(8)
            top = QHBoxLayout()
            name_lbl = QLabel(label)
            name_lbl.setStyleSheet("color:#e6e6e6;font-size:13px;font-weight:bold;background:transparent;")
            top.addWidget(name_lbl)
            top.addStretch()
            code_lbl = QLabel(lang.upper())
            code_lbl.setStyleSheet("color:#8ab4ff;background:rgba(59,130,246,0.16);border-radius:7px;"
                                   "padding:1px 7px;font-size:10px;font-weight:bold;")
            top.addWidget(code_lbl)
            tl.addLayout(top)
            voices = self._tts.voices_for(lang)
            if voices:
                combo = QComboBox()
                combo.setFixedHeight(32)
                combo.setStyleSheet(self._SET_COMBO_QSS)
                gender_txt = {"Female": L("Kadın"), "Male": L("Erkek")}
                for v in voices:
                    g = gender_txt.get(v["gender"], "")
                    combo.addItem(v["name"] + (f"  ·  {g}" if g else ""), v["id"])
                current = self._tts_voice_for(lang)
                combo.setCurrentIndex(max(0, combo.findData(current["id"])))

                def _on_voice(_i, lg=lang, cb=combo):
                    self._tts_voices[lg] = cb.currentData() or ""
                    self._flash_settings_saved(self._save_config())

                combo.currentIndexChanged.connect(_on_voice)
                tl.addWidget(combo)
                play = SvgButton("play", L("Dinle"), icon_size=12, icon_color="#e6e6e6")
                play.setFixedHeight(30)
                play.setCursor(Qt.PointingHandCursor)
                play.setStyleSheet(self._SET_BTN_SECONDARY)
                play.clicked.connect(lambda _, lg=lang: self._preview_tts_voice(lg))
                self._tts_preview_buttons[lang] = play
                tl.addWidget(play, 0, Qt.AlignLeft)
            else:
                miss = QLabel(L("Bu dil için kurulu ses yok. Windows Ayarları → Saat ve dil → Konuşma bölümünden ekleyebilirsin."))
                miss.setWordWrap(True)
                miss.setStyleSheet("color:#fbbf24;font-size:11px;background:transparent;")
                tl.addWidget(miss)
            self._tts_tiles[lang] = tile
            tiles.addWidget(tile, 1)
        lay.addWidget(tiles_row)

        # Reading language
        seg = QFrame()
        seg.setObjectName("tts_seg")
        seg.setStyleSheet("#tts_seg{background:#1a1a1a;border:1px solid #3d3d3d;border-radius:10px;}")
        seg_lay = QHBoxLayout(seg)
        seg_lay.setContentsMargins(3, 3, 3, 3)
        seg_lay.setSpacing(2)
        self._tts_mode_buttons = {}
        for key, text in (("auto", L("Otomatik")), ("tr", L("Türkçe")), ("en", L("İngilizce"))):
            b = QPushButton(text)
            b.setCheckable(True)
            b.setFixedHeight(28)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _, k=key: self._set_tts_lang_mode(k))
            self._tts_mode_buttons[key] = b
            seg_lay.addWidget(b)
        lay.addWidget(self._settings_row(
            L("Okuma dili"), L("Otomatik: her cevabın diline göre uygun sesi seçer"), seg))

        # Speed and volume — same layout as the Temperature slider
        for kind in ("rate", "volume"):
            val = QLabel("")
            val.setStyleSheet("color:#ffffff;font-size:14px;font-weight:bold;background:transparent;")
            if kind == "rate":
                row = self._settings_row(L("Okuma hızı"), L("Yavaştan hızlıya"), val)
            else:
                row = self._settings_row(L("Ses seviyesi"), L("Okuma sesinin yüksekliği"), val)
            row.layout().setContentsMargins(0, 12, 0, 6)
            lay.addWidget(row)
            sl = QSlider(Qt.Horizontal)
            sl.setStyleSheet(self._SET_SLIDER_QSS)
            sl.setCursor(Qt.PointingHandCursor)
            if kind == "rate":
                sl.setRange(-5, 5)
                sl.setValue(self._tts_rate)
                fmt = lambda v: L("Normal") if v == 0 else (f"+{v}" if v > 0 else str(v))
            else:
                sl.setRange(0, 100)
                sl.setValue(self._tts_volume)
                fmt = (lambda v: f"%{v}") if self._is_turkish_ui() else (lambda v: f"{v}%")
            val.setText(fmt(sl.value()))

            def _changed(v, k=kind, lbl=val, f=fmt):
                lbl.setText(f(v))
                if k == "rate":
                    self._tts_rate = v
                else:
                    self._tts_volume = v
                self._schedule_settings_save(400)

            sl.valueChanged.connect(_changed)
            lay.addWidget(sl)
            lay.addSpacing(8)
        self._restyle_tts_mode()
        return card

    def _set_tts_lang_mode(self, mode):
        self._tts_lang_mode = mode
        self._restyle_tts_mode()
        self._flash_settings_saved(self._save_config())

    def _restyle_tts_mode(self):
        for key, b in getattr(self, "_tts_mode_buttons", {}).items():
            b.setChecked(key == self._tts_lang_mode)
            b.setStyleSheet(self._lang_btn_style(key == self._tts_lang_mode))
        # The box of the language to read is highlighted (both in auto)
        for lang, tile in getattr(self, "_tts_tiles", {}).items():
            on = self._tts_lang_mode in ("auto", lang)
            border = SETTINGS_ACCENT if on else "#333333"
            tile.setStyleSheet(f"#tts_tile{{background:#1a1a1a;border:1px solid {border};border-radius:12px;}}")

    def _mic_devices(self):
        """[(name, index)] — real input devices in the default audio driver family."""
        if sd is None:
            return []
        try:
            default = sd.query_devices(kind="input")
            out = []
            for idx, dev in enumerate(sd.query_devices()):
                name = dev["name"]
                if (dev["max_input_channels"] > 0 and dev["hostapi"] == default["hostapi"]
                        and "Sound Mapper" not in name and "Primary Sound" not in name):
                    out.append((name, idx))
            return out
        except Exception:
            return []

    def _mic_device_index(self):
        """Maps a saved microphone name to a sounddevice index; default (None) if not found."""
        if not self._mic_device:
            return None
        for name, idx in self._mic_devices():
            if name == self._mic_device:
                return idx
        return None

    def _on_mic_device_changed(self, _i):
        self._mic_device = self.mic_device_combo.currentData() or ""
        self._flash_settings_saved(self._save_config())

    def _toggle_mic_test(self):
        th = getattr(self, "_mic_test_thread", None)
        if th is not None and th.isRunning():
            th.stop()
            return
        th = MicLevelThread(self._mic_device_index())
        self._mic_test_thread = th
        th.level.connect(self._on_mic_test_level)
        th.error.connect(lambda msg: self._notify_error("mic-test", msg, L("Mikrofon")))
        th.finished.connect(self._on_mic_test_finished)
        self.mic_test_btn.setText(L("Durdur"))
        th.start()

    def _on_mic_test_level(self, value):
        bar = getattr(self, "mic_test_bar", None)
        if bar is not None and not _qt_deleted(bar):
            bar.setValue(int(value * 100))

    def _on_mic_test_finished(self):
        btn = getattr(self, "mic_test_btn", None)
        if btn is not None and not _qt_deleted(btn):
            btn.setText(L("Test et"))
        self._on_mic_test_level(0.0)

    def _set_voice_lang(self, lang):
        self._voice_lang = lang
        self._refresh_voice_settings()
        self._flash_settings_saved(self._save_config())

    def _set_whisper_choice(self, model_id):
        self._whisper_choice = model_id
        self._release_whisper()
        self._refresh_voice_settings()
        self._flash_settings_saved(self._save_config())

    def _release_whisper(self):
        """Frees the speech model (about 1 GB of graphics memory for turbo) unless the mic is using it."""
        th = getattr(self, "mic_thread", None)
        if th is None or not th.isRunning():
            _WHISPER_CACHE.clear()

    def _update_voice_dl_widgets(self, model_id):
        dl = self._voice_downloads.get(model_id)
        if not dl or "bar" not in dl or _qt_deleted(dl["bar"]):
            return
        total = dl.get("total") or 1
        pct = int(dl.get("done", 0) * 100 / total)
        dl["bar"].setValue(pct)
        dl["lbl"].setText(L("İndiriliyor… %{0}").format(pct))

    def _start_voice_model_download(self, model_id):
        if model_id in self._voice_downloads:
            return
        m = self._whisper_info(model_id)
        path = self._whisper_model_path(model_id)
        if not self._has_disk_space(path, m["size_mb"] * 1024 * 1024):
            return
        th = ModelDownloadThread(m["url"], path)
        self._voice_downloads[model_id] = {"thread": th, "done": 0, "total": m["size_mb"] * 1024 * 1024}
        th.progress.connect(lambda done, total, x=model_id: self._on_voice_dl_progress(x, done, total))
        th.finished.connect(lambda _path, x=model_id: self._on_voice_install_done(x))
        th.error.connect(lambda err, x=model_id: self._on_voice_dl_error(x, err))
        th.start()
        self._refresh_voice_settings()
        self._refresh_sidebar_downloads()

    def _on_voice_dl_progress(self, model_id, done, total):
        dl = self._voice_downloads.get(model_id)
        if dl:
            dl["done"], dl["total"] = done, total
            self._update_voice_dl_widgets(model_id)
            self._update_sidebar_download("voice:" + model_id, done, total)

    def _on_voice_install_done(self, model_id):
        self._voice_downloads.pop(model_id, None)
        self._mark_sidebar_download_done("voice:" + model_id, self._whisper_info(model_id)["label"])
        # A model downloaded by hand is the one the user wants to speak with
        self._set_whisper_choice(model_id)

    def _on_voice_dl_error(self, model_id, err):
        self._voice_downloads.pop(model_id, None)
        self._refresh_sidebar_downloads()
        self._refresh_voice_settings()
        if err != L("İndirme iptal edildi."):
            self._notify_error("voice-download", err, L("Ses modeli indirilemedi"))

    def _cancel_voice_model_download(self, model_id):
        dl = self._voice_downloads.get(model_id)
        if dl and isinstance(dl.get("thread"), ModelDownloadThread):
            dl["thread"].cancel()

    def _delete_voice_model(self, model_id):
        reply = QMessageBox.question(
            self, L("Ses modelini sil"),
            L("{0} bilgisayarından silinecek. Emin misin?").format(self._whisper_info(model_id)["label"]),
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return
        _WHISPER_CACHE.clear()
        try:
            os.remove(self._whisper_model_path(model_id))
        except OSError as e:
            self._notify_error("voice-delete", e, L("Dosya silinemedi"))
        self._refresh_voice_settings()

    def _delete_old_vosk_dir(self, path):
        reply = QMessageBox.question(
            self, L("Ses modelini sil"),
            L("Eski ses tanıma paketi ({0}) artık kullanılmıyor. Silinsin mi?").format(os.path.basename(path)),
            QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes,
        )
        if reply != QMessageBox.Yes:
            return
        try:
            shutil.rmtree(path)
        except OSError as e:
            self._notify_error("voice-delete", e, L("Dosya silinemedi"))
        self._populate_storage_models_list()

    def _flash_settings_saved(self, ok=True):
        """Brief 'Saved ✓' / 'Could not save' notice beside the title."""
        lbl = getattr(self, "_settings_saved_lbl", None)
        if lbl is None or _qt_deleted(lbl):
            return
        if ok:
            lbl.setText(L("Kaydedildi ✓"))
            lbl.setStyleSheet("color:#4ade80;font-size:12px;font-weight:bold;background:rgba(74,222,128,0.12);"
                              "border-radius:10px;padding:4px 12px;")
        else:
            lbl.setText(L("Kaydedilemedi!"))
            lbl.setStyleSheet("color:#f87171;font-size:12px;font-weight:bold;background:rgba(248,113,113,0.12);"
                              "border-radius:10px;padding:4px 12px;")
        lbl.setVisible(True)
        if not hasattr(self, "_settings_saved_hide_timer"):
            self._settings_saved_hide_timer = QTimer(self)
            self._settings_saved_hide_timer.setSingleShot(True)
            self._settings_saved_hide_timer.timeout.connect(
                lambda: (not _qt_deleted(self._settings_saved_lbl)) and self._settings_saved_lbl.setVisible(False))
        self._settings_saved_hide_timer.start(1800 if ok else 4000)

    def _schedule_settings_save(self, delay=400):
        """No save button: settings are saved automatically shortly after a change."""
        if not getattr(self, "_settings_ready", False):
            return
        self._settings_save_timer.start(delay)

    def _commit_settings(self):
        global AI_TEMPERATURE, AI_MAX_TOKENS, GPU_MODE, GPU_SHARE
        AI_TEMPERATURE = self.temp_slider.value() / 10.0
        AI_MAX_TOKENS = self._tok_presets[self.tok_slider.value()]
        GPU_MODE = self.gpu_mode_combo.currentData() or GPU_MODE
        GPU_SHARE = self.gpu_share_slider.value() * 10
        backend = self.backend_combo.currentData()
        if backend:
            self._active_backend = backend
        if BACKENDS.get(self._active_backend, {}).get("id") != "gguf":
            model_text = self.model_combo.currentText().strip()
            if model_text:
                self._active_model = model_text
        self._base_url = self.base_url_input.text().strip()
        self._flash_settings_saved(self._save_config())
        self._apply_load_settings()

    def _apply_load_settings(self):
        """Max Token and where the model runs are fixed when it opens; a change reopens the model."""
        loading = getattr(self, "_model_load_thread", None)
        if self._is_generating or (loading is not None and loading.isRunning()):
            self._reload_pending = True
            return
        self._reload_pending = False
        if llm is not None and MODEL_PATH and getattr(llm, "deskllm_setup", None) != _load_setup(MODEL_PATH):
            self._load_gguf_model(MODEL_PATH, reload=True)

    def _on_gpu_mode_changed(self):
        hints = {"auto": L("Boş belleğe bakıp en uygun yeri uygulama seçer"),
                 "gpu": L("En hızlısı; model karta sığmazsa çok yavaşlar"),
                 "split": L("Karta sığmayan modeller için; işlemciye kalan kısım RAM kullanır"),
                 "cpu": L("Ekran kartını kullanmaz; en yavaşı ama her bilgisayarda çalışır")}
        if not self.gpu_mode_combo.isEnabled():
            self.gpu_mode_hint.setText(L("Bu kurulum ekran kartını kullanamıyor; model işlemcide çalışır"))
        else:
            self.gpu_mode_hint.setText(hints[self.gpu_mode_combo.currentData()])
        self.gpu_share_box.setVisible(self.gpu_mode_combo.isEnabled() and self.gpu_mode_combo.currentData() == "split")

    def _on_gpu_share_changed(self, value):
        self.gpu_share_lbl.setText(f"%{value * 10}" if self._is_turkish_ui() else f"{value * 10}%")

    def _sync_settings_rows(self):
        """Fully hides rows whose control is hidden (e.g. 'Server address' under GGUF)."""
        for row, ctrl in getattr(self, "_settings_dynamic_rows", []):
            if not _qt_deleted(row) and not _qt_deleted(ctrl):
                row.setVisible(not ctrl.isHidden())

    def _rebuild_settings_panel(self):
        panel_layout = self.settings_panel.layout()
        if panel_layout is None:
            panel_layout = QVBoxLayout(self.settings_panel)
            panel_layout.setContentsMargins(0, 0, 0, 0)
        else:
            self._clear_layout_deep(panel_layout)

        self._settings_ready = False
        if not hasattr(self, "_settings_save_timer"):
            self._settings_save_timer = QTimer(self)
            self._settings_save_timer.setSingleShot(True)
            self._settings_save_timer.timeout.connect(self._commit_settings)

        settings_scroll = QScrollArea()
        settings_scroll.setWidgetResizable(True)
        settings_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        settings_scroll.setStyleSheet("border:none;")
        settings_inner = QWidget()
        outer = QHBoxLayout(settings_inner)
        outer.setContentsMargins(24, 20, 24, 28)
        outer.setSpacing(0)
        outer.addStretch(1)
        frame = QWidget()
        frame.setMaximumWidth(1080)
        frame.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        outer.addWidget(frame, 100)
        outer.addStretch(1)
        settings_layout = QVBoxLayout(frame)
        settings_layout.setAlignment(Qt.AlignTop)
        settings_layout.setContentsMargins(0, 0, 0, 0)
        settings_layout.setSpacing(22)

        self._settings_category_buttons = {}
        self._settings_category_pages = {}
        self._settings_category_title_labels = {}
        self._settings_dynamic_rows = []

        # ── Title + auto-save notice ──
        title_row = QHBoxLayout()
        title_row.setSpacing(12)
        title_row.addWidget(SvgLabel("settings", 22, "#ffffff"))
        self.settings_title_lbl = QLabel(T("settings"))
        self.settings_title_lbl.setFont(QFont("Segoe UI", 17, QFont.Bold))
        self.settings_title_lbl.setStyleSheet("color:white;background:transparent;")
        title_row.addWidget(self.settings_title_lbl)
        title_row.addStretch()
        self._settings_saved_lbl = QLabel("")
        self._settings_saved_lbl.setVisible(False)
        title_row.addWidget(self._settings_saved_lbl)
        settings_layout.addLayout(title_row)

        settings_body_row = QHBoxLayout()
        settings_body_row.setSpacing(28)

        # ── Left menu ──
        self.settings_nav_widget = QFrame()
        self.settings_nav_widget.setFixedWidth(220)
        self.settings_nav_widget.setStyleSheet("background:transparent;")
        nav_layout = QVBoxLayout(self.settings_nav_widget)
        nav_layout.setContentsMargins(0, 0, 0, 0)
        nav_layout.setSpacing(4)
        for category_key, text_key, icon_name in self._settings_categories:
            btn = SvgButton(icon_name, T(text_key).replace("&", "&&"), icon_size=16, icon_color="#9a9a9a")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setFixedHeight(40)
            btn.clicked.connect(lambda _, key=category_key: self._set_settings_category(key))
            self._settings_category_buttons[category_key] = btn
            nav_layout.addWidget(btn)
        nav_layout.addStretch()
        settings_body_row.addWidget(self.settings_nav_widget, 0, Qt.AlignTop)

        # ── Right content ──
        self.settings_content_widget = QWidget()
        self.settings_content_widget.setMaximumWidth(780)
        content_layout = QVBoxLayout(self.settings_content_widget)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        def make_page(key):
            page = QWidget()
            page_layout = QVBoxLayout(page)
            page_layout.setContentsMargins(0, 0, 0, 0)
            page_layout.setSpacing(16)
            self._settings_category_pages[key] = page
            content_layout.addWidget(page)
            return page_layout

        # ═════════ App ═════════
        app_layout = make_page("app")

        self.lang_section_lbl = QLabel(T("language"))
        lang_card, lang_lay = self._settings_card(self.lang_section_lbl, "globe")
        self._lang_open = False
        # Two-option button group instead of the old dropdown; these two objects stay for _apply_language compatibility
        self.lang_toggle_btn = SvgButton("chevron-right", self._current_lang, icon_size=14, icon_color="#9a9a9a")
        self.lang_toggle_btn.setVisible(False)
        self._lang_dropdown = QWidget()
        self._lang_dropdown.setVisible(False)
        seg = QFrame()
        seg.setObjectName("lang_seg")
        seg.setStyleSheet("#lang_seg{background:#1a1a1a;border:1px solid #3d3d3d;border-radius:10px;}")
        seg_lay = QHBoxLayout(seg)
        seg_lay.setContentsMargins(3, 3, 3, 3)
        seg_lay.setSpacing(2)
        self._lang_buttons = {}
        for name in LANGUAGES:
            btn = QPushButton(name.split(" ", 1)[-1])
            btn.setCheckable(True)
            btn.setChecked(name == self._current_lang)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setFixedHeight(28)
            btn.setStyleSheet(self._lang_btn_style(name == self._current_lang))
            btn.clicked.connect(lambda c, n=name, b=btn: self._on_lang_segment_clicked(n, b))
            self._lang_buttons[name] = btn
            seg_lay.addWidget(btn)
        lang_lay.addWidget(self._settings_row(
            L("Arayüz dili"), L("Menüler ve yazılar bu dilde gösterilir"), seg, first=True))
        app_layout.addWidget(lang_card)

        general_card, general_lay = self._settings_card(L("Genel"), "sliders")

        self.hw_monitor_toggle_btn = ToggleSwitch(self._show_hw_monitor)

        def _on_hw_toggle(checked):
            self._show_hw_monitor = checked
            self.hw_monitor_bar.setVisible(checked)
            if checked:
                self._hw_timer.start(2000)
                self._refresh_hw_monitor()
            else:
                self._hw_timer.stop()
            self._flash_settings_saved(self._save_config())

        self.hw_monitor_toggle_btn.toggled.connect(_on_hw_toggle)
        general_lay.addWidget(self._settings_row(
            L("Donanım Monitörünü Göster"), L("CPU, RAM, GPU ve VRAM kullanımını üstte göster"),
            self.hw_monitor_toggle_btn, first=True))

        self.auto_load_model_toggle_btn = ToggleSwitch(self._auto_load_last_model)

        def _on_auto_load_toggle(checked):
            self._auto_load_last_model = checked
            self._flash_settings_saved(self._save_config())

        self.auto_load_model_toggle_btn.toggled.connect(_on_auto_load_toggle)
        general_lay.addWidget(self._settings_row(
            L("Açılışta Son Modeli Yükle"), L("Uygulama açılırken en son kullandığın GGUF modelini otomatik yükle"),
            self.auto_load_model_toggle_btn))

        self.animations_toggle_btn = ToggleSwitch(self._animations_enabled)

        def _on_animations_toggle(checked):
            self._animations_enabled = checked
            self.home_title.animations_enabled = checked
            ThinkingHeader.animations_enabled = checked
            self._update_composer_halo()
            self._flash_settings_saved(self._save_config())

        self.animations_toggle_btn.toggled.connect(_on_animations_toggle)
        general_lay.addWidget(self._settings_row(
            L("Animasyonları Göster"), L("Sohbet geçişlerindeki ve mesaj kutusu kaymasındaki animasyonları aç/kapat"),
            self.animations_toggle_btn))

        self.update_toggle_btn = ToggleSwitch(self._check_updates)

        def _on_update_toggle(checked):
            self._check_updates = checked
            self._flash_settings_saved(self._save_config())

        self.update_toggle_btn.toggled.connect(_on_update_toggle)
        general_lay.addWidget(self._settings_row(
            L("Yeni Sürümleri Denetle"),
            L("Açılışta GitHub'a yeni sürüm olup olmadığını sorar; bilgisayarından hiçbir bilgi gönderilmez"),
            self.update_toggle_btn))

        app_layout.addWidget(general_card)

        # Window and system
        self.system_section_lbl = QLabel(L("Pencere ve Sistem"))
        system_card, system_lay = self._settings_card(self.system_section_lbl, "monitor")

        self.fullscreen_toggle_btn = ToggleSwitch(self._is_fullscreen)
        self.fullscreen_toggle_btn.toggled.connect(
            lambda checked: (self._set_fullscreen(checked, save=False), self._flash_settings_saved(self._save_config())))
        system_lay.addWidget(self._settings_row(
            L("Tam Ekran"), L("Uygulamayı tam ekranda aç; F11 ile de açıp kapatabilirsin"),
            self.fullscreen_toggle_btn, first=True))

        self.remember_window_toggle_btn = ToggleSwitch(self._remember_window)

        def _on_remember_window_toggle(checked):
            self._remember_window = checked
            self._flash_settings_saved(self._save_config())

        self.remember_window_toggle_btn.toggled.connect(_on_remember_window_toggle)
        system_lay.addWidget(self._settings_row(
            L("Pencere Konumunu Hatırla"), L("Uygulama en son kapattığın boyut ve konumda açılsın"),
            self.remember_window_toggle_btn))

        self.auto_save_toggle_btn = ToggleSwitch(self._auto_save_chats)

        def _on_auto_save_toggle(checked):
            self._auto_save_chats = checked
            self._flash_settings_saved(self._save_config())

        self.auto_save_toggle_btn.toggled.connect(_on_auto_save_toggle)
        system_lay.addWidget(self._settings_row(
            L("Sohbetleri Otomatik Kaydet"), L("Her sohbet ilk cevaptan sonra kaydedilir; kapalıysa çıkarken sorulur"),
            self.auto_save_toggle_btn))

        self.notify_toggle_btn = ToggleSwitch(self._notify_on_done)

        def _on_notify_toggle(checked):
            self._notify_on_done = checked
            if not checked and getattr(self, "_tray", None) is not None:
                self._tray.hide()
            self._flash_settings_saved(self._save_config())

        self.notify_toggle_btn.toggled.connect(_on_notify_toggle)
        system_lay.addWidget(self._settings_row(
            L("Cevap Bitince Bildir"), L("Uygulama arka plandayken cevap hazır olunca Windows bildirimi göster"),
            self.notify_toggle_btn))

        self.autostart_toggle_btn = ToggleSwitch(self._autostart_enabled())

        def _on_autostart_toggle(checked):
            ok = self._set_autostart(checked)
            if not ok:
                self.autostart_toggle_btn.blockSignals(True)
                self.autostart_toggle_btn.setChecked(self._autostart_enabled())
                self.autostart_toggle_btn.blockSignals(False)
            self._flash_settings_saved(ok)

        self.autostart_toggle_btn.toggled.connect(_on_autostart_toggle)
        self.autostart_toggle_btn.setEnabled(winreg is not None)
        system_lay.addWidget(self._settings_row(
            L("Windows Açılınca Başlat"), L("Bilgisayarı açtığında DeskLLM kendiliğinden başlasın"),
            self.autostart_toggle_btn))
        tour_btn = SvgButton("info", L("Turu Başlat"), icon_size=14, icon_color="#e6e6e6")
        tour_btn.setCursor(Qt.PointingHandCursor)
        tour_btn.setFixedHeight(34)
        tour_btn.setStyleSheet(self._SET_BTN_SECONDARY)
        tour_btn.clicked.connect(lambda: QTimer.singleShot(150, self.start_tour))
        system_lay.addWidget(self._settings_row(
            L("Tanıtım turu"), L("Uygulamanın bölümlerini anlatan kısa turu yeniden göster"), tour_btn))
        app_layout.addWidget(system_card)
        app_layout.addStretch()

        # ═════════ Theme ═════════
        theme_layout = make_page("theme")
        self._theme_buttons = {}
        self._accent_buttons = {}
        self.theme_lbl = QLabel()
        self.theme_lbl.setVisible(False)
        self.accent_lbl = QLabel()
        self.accent_lbl.setVisible(False)
        theme_card, theme_lay = self._settings_card(L("Görünüm"), "palette")
        theme_seg = QFrame()
        theme_seg.setObjectName("theme_seg")
        theme_seg.setStyleSheet("#theme_seg{background:#1a1a1a;border:1px solid #3d3d3d;border-radius:10px;}")
        theme_seg_lay = QHBoxLayout(theme_seg)
        theme_seg_lay.setContentsMargins(3, 3, 3, 3)
        theme_seg_lay.setSpacing(2)
        for name, label in (("Koyu", L("Koyu tema")), ("Açık", L("Açık tema"))):
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setChecked(name == self._current_theme_name)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setFixedHeight(28)
            btn.setStyleSheet(self._lang_btn_style(name == self._current_theme_name))
            btn.clicked.connect(lambda c, n=name: self._choose_theme(n))
            self._theme_buttons[name] = btn
            theme_seg_lay.addWidget(btn)
        theme_lay.addWidget(self._settings_row(
            L("Tema"), L("Açık tema beyaz, siyah ve yeşil renklerle gelir"), theme_seg, first=True))
        self.theme_restart_btn = QPushButton(L("Şimdi Yeniden Başlat"))
        self.theme_restart_btn.setCursor(Qt.PointingHandCursor)
        self.theme_restart_btn.setFixedHeight(32)
        self.theme_restart_btn.setStyleSheet(
            "QPushButton{background:" + SETTINGS_ACCENT + ";color:white;border:none;border-radius:8px;"
            "font-size:12px;font-weight:bold;padding:0 16px;}")
        self.theme_restart_btn.clicked.connect(self._restart_app)
        self.theme_restart_row = self._settings_row(
            L("Yeniden başlatma gerekiyor"), L("Yeni tema uygulama yeniden açılınca görünür"), self.theme_restart_btn)
        self.theme_restart_row.setVisible(self._current_theme_name != THEME_NAME)
        theme_lay.addWidget(self.theme_restart_row)
        theme_layout.addWidget(theme_card)
        theme_layout.addStretch()

        # ═════════ Model ═════════
        model_layout = make_page("model")

        self.backend_title_lbl = QLabel(L("Yapay zeka motoru"))
        engine_card, engine_lay = self._settings_card(self.backend_title_lbl, "plug")
        self.backend_combo = QComboBox()
        self.backend_combo.setFixedSize(230, 34)
        self.backend_combo.setStyleSheet(self._SET_COMBO_QSS)
        for name, info in BACKENDS.items():
            self.backend_combo.addItem(name, name)
        idx = self.backend_combo.findData(self._active_backend)
        if idx >= 0:
            self.backend_combo.setCurrentIndex(idx)
        self.backend_combo.currentIndexChanged.connect(self._on_backend_changed)
        self.backend_desc_lbl = QLabel()
        engine_lay.addWidget(self._settings_row(L("Motor"), self.backend_desc_lbl, self.backend_combo, first=True))

        self.model_combo_lbl = QLabel("Model")
        model_ctrl = QHBoxLayout()
        model_ctrl.setSpacing(6)
        self.model_combo = QComboBox()
        self.model_combo.setEditable(True)
        self.model_combo.setInsertPolicy(QComboBox.NoInsert)
        self.model_combo.setFixedSize(230, 34)
        self.model_combo.setStyleSheet(self._SET_COMBO_QSS)
        model_ctrl.addWidget(self.model_combo)
        self.refresh_models_btn = SvgButton("refresh-cw", icon_size=15, icon_color="#c8c8c8")
        self.refresh_models_btn.setFixedSize(34, 34)
        self.refresh_models_btn.setToolTip(L("Ollama modellerini yenile"))
        self.refresh_models_btn.setCursor(Qt.PointingHandCursor)
        self.refresh_models_btn.setStyleSheet(self._SET_BTN_SECONDARY)
        self.refresh_models_btn.clicked.connect(self._fetch_ollama_models)
        model_ctrl.addWidget(self.refresh_models_btn)
        model_row = self._settings_row(self.model_combo_lbl, None, model_ctrl)
        engine_lay.addWidget(model_row)
        self._settings_dynamic_rows.append((model_row, self.model_combo))

        self.base_url_lbl = QLabel(L("Sunucu adresi"))
        self.base_url_input = QLineEdit()
        self.base_url_input.setPlaceholderText("http://localhost:11434")
        self.base_url_input.setText(self._base_url)
        self.base_url_input.setFixedSize(270, 34)
        self.base_url_input.setStyleSheet(self._SET_INPUT_QSS)
        url_row = self._settings_row(self.base_url_lbl, None, self.base_url_input)
        engine_lay.addWidget(url_row)
        self._settings_dynamic_rows.append((url_row, self.base_url_input))

        self.test_btn = SvgButton("link", L("Bağlantıyı Test Et"), icon_size=14, icon_color="#e6e6e6")
        self.test_btn.setFixedHeight(34)
        self.test_btn.setCursor(Qt.PointingHandCursor)
        self.test_btn.setStyleSheet(self._SET_BTN_SECONDARY)
        self.test_btn.clicked.connect(self._test_connection)
        self.test_result_lbl = QLabel(L("Motorun çalışıp çalışmadığını kontrol et"))
        engine_lay.addWidget(self._settings_row(L("Bağlantı"), self.test_result_lbl, self.test_btn))
        model_layout.addWidget(engine_card)

        # GGUF model card (visible only with the GGUF engine)
        self.gguf_section_lbl = QLabel(L("GGUF modeli"))
        self.gguf_container, gguf_layout = self._settings_card(self.gguf_section_lbl, "cpu")
        self.warn_widget = QWidget()
        self.warn_widget.setStyleSheet("background:transparent;")
        warn_row = QHBoxLayout(self.warn_widget)
        warn_row.setContentsMargins(0, 4, 0, 10)
        warn_row.setSpacing(8)
        self.warn_icon = SvgLabel("alert-triangle", 14, "#fbbf24")
        warn_row.addWidget(self.warn_icon)
        self.active_model_lbl = QLabel(L("Henüz GGUF model seçilmedi"))
        self.active_model_lbl.setStyleSheet("color:#fbbf24;font-size:12px;background:transparent;")
        warn_row.addWidget(self.active_model_lbl, 1)
        gguf_layout.addWidget(self.warn_widget)
        self._model_list_widget = QWidget()
        self._model_list_widget.setStyleSheet("background:transparent;")
        self._model_list_layout = QVBoxLayout(self._model_list_widget)
        self._model_list_layout.setContentsMargins(0, 0, 0, 0)
        self._model_list_layout.setSpacing(6)
        self._populate_model_list()
        gguf_layout.addWidget(self._model_list_widget)
        browse_row = QHBoxLayout()
        browse_row.setContentsMargins(0, 12, 0, 8)
        self.browse_model_btn = SvgButton("folder-open", L("Bilgisayardan .gguf Seç..."), icon_size=14, icon_color="#e6e6e6")
        self.browse_model_btn.setCursor(Qt.PointingHandCursor)
        self.browse_model_btn.setFixedHeight(34)
        self.browse_model_btn.setStyleSheet(self._SET_BTN_SECONDARY)
        self.browse_model_btn.clicked.connect(self._browse_model)
        browse_row.addWidget(self.browse_model_btn)
        browse_row.addStretch()
        self.model_status_lbl = QLabel("")
        self.model_status_lbl.setStyleSheet("color:#9a9a9a;font-size:11px;background:transparent;")
        browse_row.addWidget(self.model_status_lbl)
        gguf_layout.addLayout(browse_row)

        # Where the model runs
        self.gpu_mode_combo = QComboBox()
        self.gpu_mode_combo.setFixedSize(230, 34)
        self.gpu_mode_combo.setStyleSheet(self._SET_COMBO_QSS)
        for mode, label in (("auto", "Otomatik (önerilen)"), ("gpu", "Sadece ekran kartı"),
                            ("split", "Ekran kartı + işlemci"), ("cpu", "Sadece işlemci")):
            self.gpu_mode_combo.addItem(L(label), mode)
        self.gpu_mode_combo.setCurrentIndex(max(0, self.gpu_mode_combo.findData(GPU_MODE)))
        self.gpu_mode_combo.setEnabled(_gpu_offload_available())
        self.gpu_mode_hint = QLabel()
        gguf_layout.addWidget(self._settings_row(L("Modelin Çalışacağı Yer"), self.gpu_mode_hint, self.gpu_mode_combo))

        self.gpu_share_box = QWidget()
        self.gpu_share_box.setStyleSheet("background:transparent;")
        share_lay = QVBoxLayout(self.gpu_share_box)
        share_lay.setContentsMargins(0, 0, 0, 4)
        share_lay.setSpacing(0)
        self.gpu_share_lbl = QLabel()
        self.gpu_share_lbl.setStyleSheet("color:#ffffff;font-size:14px;font-weight:bold;background:transparent;")
        share_lay.addWidget(self._settings_row(L("Ekran Kartındaki Pay"), L("Modelin ne kadarı kartta çalışsın; kalanını işlemci çalıştırır"),
                                               self.gpu_share_lbl))
        self.gpu_share_slider = QSlider(Qt.Horizontal)
        self.gpu_share_slider.setRange(1, 9)     # in 10% steps
        self.gpu_share_slider.setPageStep(1)
        self.gpu_share_slider.setValue(GPU_SHARE // 10)
        self.gpu_share_slider.setCursor(Qt.PointingHandCursor)
        self.gpu_share_slider.setStyleSheet(self._SET_SLIDER_QSS)
        self.gpu_share_slider.valueChanged.connect(self._on_gpu_share_changed)
        share_lay.addWidget(self.gpu_share_slider)
        gguf_layout.addWidget(self.gpu_share_box)
        self.gpu_mode_combo.currentIndexChanged.connect(lambda _: self._on_gpu_mode_changed())
        self._on_gpu_share_changed(self.gpu_share_slider.value())
        self._on_gpu_mode_changed()
        model_layout.addWidget(self.gguf_container)

        # Generation settings
        self.ai_params_lbl = QLabel(T("ai_params"))
        params_card, params_lay = self._settings_card(self.ai_params_lbl, "sliders")

        self.temp_val_lbl = QLabel(f"{AI_TEMPERATURE:.1f}")
        self.temp_val_lbl.setStyleSheet("color:#ffffff;font-size:14px;font-weight:bold;background:transparent;")
        self.hint_temp = QLabel(T("low_high"))
        temp_row = self._settings_row("Temperature", self.hint_temp, self.temp_val_lbl, first=True)
        temp_row.layout().setContentsMargins(0, 12, 0, 6)
        params_lay.addWidget(temp_row)
        self.temp_slider = QSlider(Qt.Horizontal)
        self.temp_slider.setMinimum(0)
        self.temp_slider.setMaximum(20)
        self.temp_slider.setValue(int(AI_TEMPERATURE * 10))
        self.temp_slider.setCursor(Qt.PointingHandCursor)
        self.temp_slider.setStyleSheet(self._SET_SLIDER_QSS)
        self.temp_slider.valueChanged.connect(lambda v: self.temp_val_lbl.setText(f"{v/10:.1f}"))
        params_lay.addWidget(self.temp_slider)
        params_lay.addSpacing(10)

        self.tok_val_lbl = QLabel(str(AI_MAX_TOKENS))
        self.tok_val_lbl.setStyleSheet("color:#ffffff;font-size:14px;font-weight:bold;background:transparent;")
        tok_row = self._settings_row("Max Token", L("Bir cevapta düşünme dahil yazılabilecek en fazla token; değişince model yeniden yüklenir"), self.tok_val_lbl)
        tok_row.layout().setContentsMargins(0, 12, 0, 6)
        params_lay.addWidget(tok_row)

        self._tok_presets = MAX_TOKEN_PRESETS
        self._tok_labels  = ["4K", "8K", "16K", "32K", "64K", "128K"]
        closest = min(range(len(self._tok_presets)),
                      key=lambda i: abs(self._tok_presets[i] - AI_MAX_TOKENS))
        # Slider (index based, snaps)
        self.tok_slider = QSlider(Qt.Horizontal)
        self.tok_slider.setMinimum(0)
        self.tok_slider.setMaximum(len(self._tok_presets) - 1)
        self.tok_slider.setSingleStep(1)
        self.tok_slider.setPageStep(1)
        self.tok_slider.setValue(closest)
        self.tok_slider.setCursor(Qt.PointingHandCursor)
        self.tok_slider.setStyleSheet(self._SET_SLIDER_QSS)

        def _tok_text(idx):
            return f"{self._tok_labels[idx]}  ·  {self._tok_presets[idx]:,}".replace(",", ".") + " token"

        self.tok_val_lbl.setText(_tok_text(closest))
        self.tok_slider.valueChanged.connect(lambda idx: self.tok_val_lbl.setText(_tok_text(idx)))
        params_lay.addWidget(self.tok_slider)
        # Labels — each right under the point where the handle stops; a click jumps to that value
        self._tok_ticks = SliderTickLabels(self.tok_slider, self._tok_labels)
        params_lay.addWidget(self._tok_ticks)
        params_lay.addSpacing(6)
        model_layout.addWidget(params_card)
        model_layout.addStretch()

        # ═════════ Voice ═════════
        voice_layout = make_page("voice")
        self._build_voice_settings(voice_layout)

        # ═════════ Storage ═════════
        self._build_about_page(make_page("about"))
        storage_layout = make_page("storage")
        tr_ui = self._is_turkish_ui()
        self.storage_models_lbl = QLabel(L("İndirilenler"))
        storage_card, storage_lay = self._settings_card(self.storage_models_lbl, "folder")
        # A long path has no spaces to wrap at and would widen the whole card: it is shortened with …
        self.storage_models_hint_lbl = ElidedLabel(
            (f"Klasör: {AI_MODELS_DIR}" if tr_ui else f"Folder: {AI_MODELS_DIR}")
        )
        self.storage_models_hint_lbl.setToolTip(AI_MODELS_DIR)
        self.change_models_dir_btn = QPushButton("Klasörü Değiştir" if tr_ui else "Change Folder")
        self.change_models_dir_btn.setCursor(Qt.PointingHandCursor)
        self.change_models_dir_btn.setFixedHeight(34)
        self.change_models_dir_btn.setStyleSheet(self._SET_BTN_SECONDARY)
        self.change_models_dir_btn.clicked.connect(self._change_models_dir)
        storage_lay.addWidget(self._settings_row(
            L("Model klasörü"), self.storage_models_hint_lbl, self.change_models_dir_btn, first=True))
        self._storage_models_widget = QWidget()
        self._storage_models_widget.setStyleSheet("background:transparent;")
        self._storage_models_layout = QVBoxLayout(self._storage_models_widget)
        self._storage_models_layout.setContentsMargins(0, 4, 0, 8)
        self._storage_models_layout.setSpacing(6)
        storage_lay.addWidget(self._storage_models_widget)
        self._populate_storage_models_list()
        storage_layout.addWidget(storage_card)
        storage_layout.addStretch()

        content_layout.addStretch()
        settings_body_row.addWidget(self.settings_content_widget, 1)
        settings_layout.addLayout(settings_body_row)
        settings_scroll.setWidget(settings_inner)
        panel_layout.addWidget(settings_scroll)
        self._set_settings_category(self._settings_active_category)

        # Auto-save — connections are made last and the ready flag is raised on the next
        # event loop, so signals fired during setup save nothing.
        self.temp_slider.valueChanged.connect(lambda _: self._schedule_settings_save(400))
        self.tok_slider.valueChanged.connect(lambda _: self._schedule_settings_save(400))
        self.gpu_mode_combo.currentIndexChanged.connect(lambda _: self._schedule_settings_save(0))
        self.gpu_share_slider.valueChanged.connect(lambda _: self._schedule_settings_save(600))
        self.backend_combo.currentIndexChanged.connect(lambda _: self._schedule_settings_save(0))
        self.model_combo.currentTextChanged.connect(lambda _: self._schedule_settings_save(800))
        self.base_url_input.textChanged.connect(lambda _: self._schedule_settings_save(800))
        QTimer.singleShot(0, lambda: setattr(self, "_settings_ready", True))

    def _settings_category_btn_style(self, active):
        if active:
            return (
                "QPushButton{background:rgba(59,130,246,0.16);color:#ffffff;border:none;border-radius:10px;"
                "font-size:13px;font-weight:bold;text-align:left;padding:0 14px;}"
            )
        return (
            "QPushButton{background:transparent;color:#c8c8c8;border:none;border-radius:10px;"
            "font-size:13px;text-align:left;padding:0 14px;}"
            "QPushButton:hover{background:rgba(255,255,255,0.06);color:#ffffff;}"
        )

    def _sidebar_action_btn_style(self, active=False, accent=False):
        if accent:
            return (
                f"QPushButton{{background:{current_theme['bg_input']};color:{current_theme['text']};"
                f"border:1px solid {current_accent}88;border-radius:12px;padding:10px 12px;"
                "font-weight:bold;text-align:left;}"
                f"QPushButton:hover{{color:white;border-color:{current_accent};background:{current_accent}22;}}"
                f"QPushButton:pressed{{background:{current_accent}33;}}"
            )
        if active:
            return (
                f"QPushButton{{background:{current_accent}22;color:{current_theme['text']};"
                f"border:1px solid {current_accent};border-radius:12px;padding:10px 12px;"
                "font-weight:bold;text-align:left;}"
                f"QPushButton:hover{{color:white;border-color:{current_accent};background:{current_accent}2c;}}"
                f"QPushButton:pressed{{background:{current_accent}38;}}"
            )
        return (
            f"QPushButton{{background:{current_theme['bg_input']};color:{current_theme.get('text_muted', '#9a9a9a')};"
            f"border:1px solid {current_theme['border']};border-radius:12px;padding:10px 12px;"
            "font-weight:bold;text-align:left;}"
            f"QPushButton:hover{{color:{current_theme['text']};border-color:{current_accent};background:{current_theme['bg_panel']};}}"
            f"QPushButton:pressed{{background:{current_accent}22;}}"
        )

    def _recommendations_text(self, key):
        tr = {
            "sidebar": "Önerilen Modeller",
            "hero_title": "Hos geldin! Sistemine gore model onerileri hazir.",
            "hero_subtitle": "Donanimini analiz ettik ve uygulama icinde daha rahat calisabilecek modelleri listeledik.",
            "refresh": "Analizi Yenile",
            "section_title": "Sana Onerilen Modeller",
            "reason_title": "Neden bu modeller?",
            "reason_desc": "Sistem ozelliklerine gore hiz, denge ve kalite tarafinda en mantikli adaylari onde tuttuk.",
            "system_title": "Sistem Ozelliklerin",
            "perf_title": "Sistem Performans Ozeti",
            "detail": "Detaylar",
            "apply": "Ayarlarda Ac",
            "compatibility": "Uyumluluk",
            "estimated_speed": "Tahmini Hiz",
            "ram_use": "RAM Kullanimi",
            "vram_use": "VRAM Kullanimi",
            "quant": "Onerilen Quant",
            "speed_simple": "Hiz",
            "ram_simple": "RAM ihtiyaci",
            "vram_simple": "Ekran karti bellegi",
            "quant_simple": "Onerilen model dosyasi",
            "disk_simple": "Indirme boyutu",
            "approx": "Yaklasik",
            "model_file_suffix": "model dosyasi",
            "threads": "izlek",
            "system_ready": "Cok Iyi",
            "system_good": "Dengeli",
            "system_mid": "Orta",
            "system_low": "Temel",
            "filter_all": "Tumu",
            "filter_general": "Genel Sohbet",
            "filter_coding": "Kodlama",
            "filter_turkish": "Turkce Odakli",
            "filter_fast": "Hiz / Verimlilik",
            "filter_quality": "En Kaliteli",
            "no_results": "Bu filtre icin uygun model bulunamadi.",
            "quality_note_1": "7B sinifi modeller bu sistemde rahat calisabilir.",
            "quality_note_2": "8B-14B arasi modeller dikkatli secimle kullanilabilir.",
            "quality_note_3": "Daha buyuk modellerde RAM ve VRAM kullanimi hizla artar.",
            "details_title": "Model Onerisi",
            "details_body": "Backend: {backend}\nModel: {model}\nFormat: {fmt}\nUyumluluk: %{score}\n\n{desc}",
        }
        en = {
            "sidebar": "Recommended Models",
            "hero_title": "Welcome back. Your system-tailored model picks are ready.",
            "hero_subtitle": "We analyzed your hardware and highlighted models that should feel more comfortable in this app.",
            "refresh": "Refresh Analysis",
            "section_title": "Recommended For You",
            "reason_title": "Why these models?",
            "reason_desc": "We prioritized the most sensible candidates for speed, balance, and answer quality on your hardware.",
            "system_title": "Your System Specs",
            "perf_title": "System Performance Summary",
            "detail": "Details",
            "apply": "Open In Settings",
            "compatibility": "Compatibility",
            "estimated_speed": "Estimated Speed",
            "ram_use": "RAM Usage",
            "vram_use": "VRAM Usage",
            "quant": "Suggested Quant",
            "speed_simple": "Speed",
            "ram_simple": "RAM needed",
            "vram_simple": "Graphics memory",
            "quant_simple": "Suggested model file",
            "disk_simple": "Download size",
            "approx": "Approx.",
            "model_file_suffix": "model file",
            "threads": "threads",
            "system_ready": "Excellent",
            "system_good": "Balanced",
            "system_mid": "Moderate",
            "system_low": "Entry",
            "filter_all": "All",
            "filter_general": "General Chat",
            "filter_coding": "Coding",
            "filter_turkish": "Turkish Focused",
            "filter_fast": "Speed / Efficiency",
            "filter_quality": "Highest Quality",
            "no_results": "No suitable models were found for this filter.",
            "quality_note_1": "7B-class models should run comfortably on this system.",
            "quality_note_2": "8B-14B models are usable with careful selection.",
            "quality_note_3": "Larger models will raise RAM and VRAM usage quickly.",
            "details_title": "Model Recommendation",
            "details_body": "Backend: {backend}\nModel: {model}\nFormat: {fmt}\nCompatibility: %{score}\n\n{desc}",
        }
        table = tr if self._is_turkish_ui() else en
        return table.get(key, key)

    @staticmethod
    def _sidebar_main_btn_style():
        """New chat, recommended models and save chat: plain like the settings menu, but in clear white."""
        return (
            "QPushButton{background:transparent;color:#ffffff;border:none;border-radius:10px;"
            "font-size:13px;text-align:left;padding:0 14px;}"
            "QPushButton:hover{background:rgba(255,255,255,0.06);}"
        )

    def _refresh_sidebar_action_styles(self):
        if hasattr(self, "recommendations_button"):
            active = self._recommendations_open
            self.recommendations_button.setStyleSheet(
                self._settings_category_btn_style(True) if active else self._sidebar_main_btn_style())
            self.recommendations_button.set_icon_color(SETTINGS_ACCENT if active else "#ffffff")
        if hasattr(self, "new_chat_button"):
            self.new_chat_button.setStyleSheet(self._sidebar_main_btn_style())
            self.new_chat_button.set_icon_color("#ffffff")
        if hasattr(self, "save_chat_button"):
            self.save_chat_button.setStyleSheet(self._sidebar_main_btn_style())
            self.save_chat_button.set_icon_color("#ffffff")
        if hasattr(self, "settings_button"):
            active = getattr(self, "_settings_open", False)
            self.settings_button.setStyleSheet(self._settings_category_btn_style(active))
            self.settings_button.set_icon_color(SETTINGS_ACCENT if active else "#9a9a9a")
        self._refresh_sidebar_model_status()




    def toggle_recommendations(self):
        self._recommendations_open = not self._recommendations_open
        if self._recommendations_open:
            self._settings_open = False
            self._refresh_recommendations_panel()
        self._refresh_sidebar_action_styles()
        self._sync_center_view()



    def _update_dl_progress_widgets(self, path, done, total):
        entry = self._active_downloads.get(path)
        if not entry:
            return
        # If the server reports no size, go on with the catalog size
        if total <= 0 and entry.get("expected"):
            total = max(entry["expected"], done)
        self._update_sidebar_download(path, done, total)
        widgets_list = entry.get("widgets_list") or []
        if not widgets_list:
            return
        if total > 0:
            pct = min(100, int(done / total * 100))
            text = L("{0} indirildi  ·  %{1}").format(_fmt_progress(done, total), pct)
        else:
            pct = None
            text = L("{0} indirildi").format(_fmt_bytes(done))
        alive = []
        for btn, prog, lbl, cont in widgets_list:
            try:
                if pct is not None:
                    prog.setValue(pct)
                lbl.setText(text)
                alive.append((btn, prog, lbl, cont))
            except RuntimeError:
                continue
        entry["widgets_list"] = alive

    def _load_downloaded_model(self, path: str):
        """Adds the downloaded GGUF model to the list, selects it as active and loads it."""
        if not os.path.exists(path):
            self.notify(L("Model dosyası bulunamadı. Taşınmış ya da silinmiş olabilir."), "error", detail=path)
            return
        path = os.path.abspath(path)

        # Switch to the GGUF backend
        idx = self.backend_combo.findData("GGUF / llama.cpp")
        if idx >= 0:
            self.backend_combo.setCurrentIndex(idx)
            self._on_backend_changed(idx)
        self._active_backend = "GGUF / llama.cpp"
        if hasattr(self, "model_combo"):
            self.model_combo.setEditText(path)

        # Add to the list
        if not any(os.path.abspath(m) == path for m in self._loaded_models):
            self._loaded_models.append(path)

        self._populate_model_list()
        self._save_config()

        # Load the model
        self._load_gguf_model(path)



    # ─────────────────────────────────────────────────────────────
    #  NEW MODEL CATALOG  (company → model → quants)
    # ─────────────────────────────────────────────────────────────
    def _model_catalog(self):
        """
        Returns: list of company dicts
          { "name", "color", "letter", models: [ { "name", "quants": [ { "tag","gb","filename","url" } ] } ] }
        """
        HF = "https://huggingface.co"
        return [
            # ── META ────────────────────────────────────────────
            { "name": "Meta", "color": "#1877F2", "letter": "M", "logo": "brand-meta", "models": [
                { "name": "CodeLlama 13B Instruct", "code": True, "released": "2024-03", "quants": [
                    { "tag":"Q4_K_M","gb":7.9,"filename":"CodeLlama-13b-Instruct-hf.Q4_K_M.gguf","url":f"{HF}/mradermacher/CodeLlama-13b-Instruct-hf-GGUF/resolve/main/CodeLlama-13b-Instruct-hf.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":9.2,"filename":"CodeLlama-13b-Instruct-hf.Q5_K_M.gguf","url":f"{HF}/mradermacher/CodeLlama-13b-Instruct-hf-GGUF/resolve/main/CodeLlama-13b-Instruct-hf.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":10.7,"filename":"CodeLlama-13b-Instruct-hf.Q6_K.gguf","url":f"{HF}/mradermacher/CodeLlama-13b-Instruct-hf-GGUF/resolve/main/CodeLlama-13b-Instruct-hf.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":13.8,"filename":"CodeLlama-13b-Instruct-hf.Q8_0.gguf","url":f"{HF}/mradermacher/CodeLlama-13b-Instruct-hf-GGUF/resolve/main/CodeLlama-13b-Instruct-hf.Q8_0.gguf" },
                ]},
                { "name": "CodeLlama 13B Python Base", "base": True, "code": True, "released": "2024-03", "quants": [
                    { "tag":"Q4_K_M","gb":7.9,"filename":"CodeLlama-13b-Python-hf.Q4_K_M.gguf","url":f"{HF}/mradermacher/CodeLlama-13b-Python-hf-GGUF/resolve/main/CodeLlama-13b-Python-hf.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":9.2,"filename":"CodeLlama-13b-Python-hf.Q5_K_M.gguf","url":f"{HF}/mradermacher/CodeLlama-13b-Python-hf-GGUF/resolve/main/CodeLlama-13b-Python-hf.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":10.7,"filename":"CodeLlama-13b-Python-hf.Q6_K.gguf","url":f"{HF}/mradermacher/CodeLlama-13b-Python-hf-GGUF/resolve/main/CodeLlama-13b-Python-hf.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":13.8,"filename":"CodeLlama-13b-Python-hf.Q8_0.gguf","url":f"{HF}/mradermacher/CodeLlama-13b-Python-hf-GGUF/resolve/main/CodeLlama-13b-Python-hf.Q8_0.gguf" },
                ]},
                { "name": "CodeLlama 13B Base", "base": True, "code": True, "released": "2024-03", "quants": [
                    { "tag":"Q4_K_M","gb":7.9,"filename":"CodeLlama-13b-hf.Q4_K_M.gguf","url":f"{HF}/mradermacher/CodeLlama-13b-hf-GGUF/resolve/main/CodeLlama-13b-hf.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":9.2,"filename":"CodeLlama-13b-hf.Q5_K_M.gguf","url":f"{HF}/mradermacher/CodeLlama-13b-hf-GGUF/resolve/main/CodeLlama-13b-hf.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":10.7,"filename":"CodeLlama-13b-hf.Q6_K.gguf","url":f"{HF}/mradermacher/CodeLlama-13b-hf-GGUF/resolve/main/CodeLlama-13b-hf.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":13.8,"filename":"CodeLlama-13b-hf.Q8_0.gguf","url":f"{HF}/mradermacher/CodeLlama-13b-hf-GGUF/resolve/main/CodeLlama-13b-hf.Q8_0.gguf" },
                ]},
                { "name": "CodeLlama 34B Instruct", "code": True, "released": "2024-03", "quants": [
                    { "tag":"Q3_K_M","gb":16.3,"filename":"CodeLlama-34b-Instruct-hf.Q3_K_M.gguf","url":f"{HF}/MaziyarPanahi/CodeLlama-34b-Instruct-hf-GGUF/resolve/main/CodeLlama-34b-Instruct-hf.Q3_K_M.gguf" },
                    { "tag":"Q4_K_M","gb":20.2,"filename":"CodeLlama-34b-Instruct-hf.Q4_K_M.gguf","url":f"{HF}/MaziyarPanahi/CodeLlama-34b-Instruct-hf-GGUF/resolve/main/CodeLlama-34b-Instruct-hf.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":23.8,"filename":"CodeLlama-34b-Instruct-hf.Q5_K_M.gguf","url":f"{HF}/MaziyarPanahi/CodeLlama-34b-Instruct-hf-GGUF/resolve/main/CodeLlama-34b-Instruct-hf.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":27.7,"filename":"CodeLlama-34b-Instruct-hf.Q6_K.gguf","url":f"{HF}/MaziyarPanahi/CodeLlama-34b-Instruct-hf-GGUF/resolve/main/CodeLlama-34b-Instruct-hf.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":35.9,"filename":"CodeLlama-34b-Instruct-hf.Q8_0.gguf","url":f"{HF}/MaziyarPanahi/CodeLlama-34b-Instruct-hf-GGUF/resolve/main/CodeLlama-34b-Instruct-hf.Q8_0.gguf" },
                ]},
                { "name": "CodeLlama 34B Python Base", "base": True, "code": True, "released": "2024-03", "quants": [
                    { "tag":"Q3_K_M","gb":16.3,"filename":"CodeLlama-34b-Python-hf.Q3_K_M.gguf","url":f"{HF}/MaziyarPanahi/CodeLlama-34b-Python-hf-GGUF/resolve/main/CodeLlama-34b-Python-hf.Q3_K_M.gguf" },
                    { "tag":"Q4_K_M","gb":20.2,"filename":"CodeLlama-34b-Python-hf.Q4_K_M.gguf","url":f"{HF}/MaziyarPanahi/CodeLlama-34b-Python-hf-GGUF/resolve/main/CodeLlama-34b-Python-hf.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":23.8,"filename":"CodeLlama-34b-Python-hf.Q5_K_M.gguf","url":f"{HF}/MaziyarPanahi/CodeLlama-34b-Python-hf-GGUF/resolve/main/CodeLlama-34b-Python-hf.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":27.7,"filename":"CodeLlama-34b-Python-hf.Q6_K.gguf","url":f"{HF}/MaziyarPanahi/CodeLlama-34b-Python-hf-GGUF/resolve/main/CodeLlama-34b-Python-hf.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":35.9,"filename":"CodeLlama-34b-Python-hf.Q8_0.gguf","url":f"{HF}/MaziyarPanahi/CodeLlama-34b-Python-hf-GGUF/resolve/main/CodeLlama-34b-Python-hf.Q8_0.gguf" },
                ]},
                { "name": "CodeLlama 34B Base", "base": True, "code": True, "released": "2024-03", "quants": [
                    { "tag":"Q3_K_M","gb":16.3,"filename":"CodeLlama-34b-hf.Q3_K_M.gguf","url":f"{HF}/MaziyarPanahi/CodeLlama-34b-hf-GGUF/resolve/main/CodeLlama-34b-hf.Q3_K_M.gguf" },
                    { "tag":"Q4_K_M","gb":20.2,"filename":"CodeLlama-34b-hf.Q4_K_M.gguf","url":f"{HF}/MaziyarPanahi/CodeLlama-34b-hf-GGUF/resolve/main/CodeLlama-34b-hf.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":23.8,"filename":"CodeLlama-34b-hf.Q5_K_M.gguf","url":f"{HF}/MaziyarPanahi/CodeLlama-34b-hf-GGUF/resolve/main/CodeLlama-34b-hf.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":27.7,"filename":"CodeLlama-34b-hf.Q6_K.gguf","url":f"{HF}/MaziyarPanahi/CodeLlama-34b-hf-GGUF/resolve/main/CodeLlama-34b-hf.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":35.9,"filename":"CodeLlama-34b-hf.Q8_0.gguf","url":f"{HF}/MaziyarPanahi/CodeLlama-34b-hf-GGUF/resolve/main/CodeLlama-34b-hf.Q8_0.gguf" },
                ]},
                { "name": "CodeLlama 70B Instruct", "code": True, "released": "2024-03", "quants": [
                    { "tag":"Q3_K_M","gb":33.3,"filename":"CodeLlama-70b-Instruct-hf.Q3_K_M.gguf","url":f"{HF}/mradermacher/CodeLlama-70b-Instruct-hf-GGUF/resolve/main/CodeLlama-70b-Instruct-hf.Q3_K_M.gguf" },
                    { "tag":"Q4_K_M","gb":41.4,"filename":"CodeLlama-70b-Instruct-hf.Q4_K_M.gguf","url":f"{HF}/mradermacher/CodeLlama-70b-Instruct-hf-GGUF/resolve/main/CodeLlama-70b-Instruct-hf.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":48.8,"filename":"CodeLlama-70b-Instruct-hf.Q5_K_M.gguf","url":f"{HF}/mradermacher/CodeLlama-70b-Instruct-hf-GGUF/resolve/main/CodeLlama-70b-Instruct-hf.Q5_K_M.gguf" },
                ]},
                { "name": "CodeLlama 70B Python Base", "base": True, "code": True, "released": "2024-03", "quants": [
                    { "tag":"Q3_K_M","gb":33.3,"filename":"CodeLlama-70b-Python-hf.Q3_K_M.gguf","url":f"{HF}/mradermacher/CodeLlama-70b-Python-hf-GGUF/resolve/main/CodeLlama-70b-Python-hf.Q3_K_M.gguf" },
                    { "tag":"Q4_K_M","gb":41.4,"filename":"CodeLlama-70b-Python-hf.Q4_K_M.gguf","url":f"{HF}/mradermacher/CodeLlama-70b-Python-hf-GGUF/resolve/main/CodeLlama-70b-Python-hf.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":48.8,"filename":"CodeLlama-70b-Python-hf.Q5_K_M.gguf","url":f"{HF}/mradermacher/CodeLlama-70b-Python-hf-GGUF/resolve/main/CodeLlama-70b-Python-hf.Q5_K_M.gguf" },
                ]},
                { "name": "CodeLlama 70B Base", "base": True, "code": True, "released": "2024-03", "quants": [
                    { "tag":"Q3_K_M","gb":33.3,"filename":"CodeLlama-70b-hf.Q3_K_M.gguf","url":f"{HF}/mradermacher/CodeLlama-70b-hf-GGUF/resolve/main/CodeLlama-70b-hf.Q3_K_M.gguf" },
                    { "tag":"Q4_K_M","gb":41.4,"filename":"CodeLlama-70b-hf.Q4_K_M.gguf","url":f"{HF}/mradermacher/CodeLlama-70b-hf-GGUF/resolve/main/CodeLlama-70b-hf.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":48.8,"filename":"CodeLlama-70b-hf.Q5_K_M.gguf","url":f"{HF}/mradermacher/CodeLlama-70b-hf-GGUF/resolve/main/CodeLlama-70b-hf.Q5_K_M.gguf" },
                ]},
                { "name": "CodeLlama 7B Instruct", "code": True, "released": "2024-03", "quants": [
                    { "tag":"Q4_K_M","gb":4.1,"filename":"CodeLlama-7b-Instruct-hf.Q4_K_M.gguf","url":f"{HF}/mradermacher/CodeLlama-7b-Instruct-hf-GGUF/resolve/main/CodeLlama-7b-Instruct-hf.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":4.8,"filename":"CodeLlama-7b-Instruct-hf.Q5_K_M.gguf","url":f"{HF}/mradermacher/CodeLlama-7b-Instruct-hf-GGUF/resolve/main/CodeLlama-7b-Instruct-hf.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":5.5,"filename":"CodeLlama-7b-Instruct-hf.Q6_K.gguf","url":f"{HF}/mradermacher/CodeLlama-7b-Instruct-hf-GGUF/resolve/main/CodeLlama-7b-Instruct-hf.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":7.2,"filename":"CodeLlama-7b-Instruct-hf.Q8_0.gguf","url":f"{HF}/mradermacher/CodeLlama-7b-Instruct-hf-GGUF/resolve/main/CodeLlama-7b-Instruct-hf.Q8_0.gguf" },
                ]},
                { "name": "CodeLlama 7B Python Base", "base": True, "code": True, "released": "2024-03", "quants": [
                    { "tag":"Q4_K_M","gb":4.1,"filename":"CodeLlama-7b-Python.Q4_K_M.gguf","url":f"{HF}/mradermacher/CodeLlama-7b-Python-GGUF/resolve/main/CodeLlama-7b-Python.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":4.8,"filename":"CodeLlama-7b-Python.Q5_K_M.gguf","url":f"{HF}/mradermacher/CodeLlama-7b-Python-GGUF/resolve/main/CodeLlama-7b-Python.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":5.5,"filename":"CodeLlama-7b-Python.Q6_K.gguf","url":f"{HF}/mradermacher/CodeLlama-7b-Python-GGUF/resolve/main/CodeLlama-7b-Python.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":7.2,"filename":"CodeLlama-7b-Python.Q8_0.gguf","url":f"{HF}/mradermacher/CodeLlama-7b-Python-GGUF/resolve/main/CodeLlama-7b-Python.Q8_0.gguf" },
                ]},
                { "name": "CodeLlama 7B Base", "base": True, "code": True, "released": "2024-03", "quants": [
                    { "tag":"Q4_K_M","gb":4.1,"filename":"CodeLlama-7b-hf.Q4_K_M.gguf","url":f"{HF}/mradermacher/CodeLlama-7b-hf-GGUF/resolve/main/CodeLlama-7b-hf.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":4.8,"filename":"CodeLlama-7b-hf.Q5_K_M.gguf","url":f"{HF}/mradermacher/CodeLlama-7b-hf-GGUF/resolve/main/CodeLlama-7b-hf.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":5.5,"filename":"CodeLlama-7b-hf.Q6_K.gguf","url":f"{HF}/mradermacher/CodeLlama-7b-hf-GGUF/resolve/main/CodeLlama-7b-hf.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":7.2,"filename":"CodeLlama-7b-hf.Q8_0.gguf","url":f"{HF}/mradermacher/CodeLlama-7b-hf-GGUF/resolve/main/CodeLlama-7b-hf.Q8_0.gguf" },
                ]},
                { "name": "Llama 3.1 70B Base", "base": True, "released": "2024-07", "quants": [
                    { "tag":"Q3_K_M","gb":34.3,"filename":"Meta-Llama-3.1-70B.Q3_K_M.gguf","url":f"{HF}/mradermacher/Meta-Llama-3.1-70B-GGUF/resolve/main/Meta-Llama-3.1-70B.Q3_K_M.gguf" },
                    { "tag":"Q4_K_M","gb":42.5,"filename":"Meta-Llama-3.1-70B.Q4_K_M.gguf","url":f"{HF}/mradermacher/Meta-Llama-3.1-70B-GGUF/resolve/main/Meta-Llama-3.1-70B.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":49.9,"filename":"Meta-Llama-3.1-70B.Q5_K_M.gguf","url":f"{HF}/mradermacher/Meta-Llama-3.1-70B-GGUF/resolve/main/Meta-Llama-3.1-70B.Q5_K_M.gguf" },
                ]},
                { "name": "Llama 3.1 70B Instruct", "released": "2024-07", "quants": [
                    { "tag":"IQ2_M", "gb":24.1,"filename":"Meta-Llama-3.1-70B-Instruct-IQ2_M.gguf","url":f"{HF}/bartowski/Meta-Llama-3.1-70B-Instruct-GGUF/resolve/main/Meta-Llama-3.1-70B-Instruct-IQ2_M.gguf" },
                    { "tag":"Q3_K_M","gb":34.3,"filename":"Meta-Llama-3.1-70B-Instruct-Q3_K_M.gguf","url":f"{HF}/bartowski/Meta-Llama-3.1-70B-Instruct-GGUF/resolve/main/Meta-Llama-3.1-70B-Instruct-Q3_K_M.gguf" },
                    { "tag":"Q4_K_M","gb":42.5,"filename":"Meta-Llama-3.1-70B-Instruct-Q4_K_M.gguf","url":f"{HF}/bartowski/Meta-Llama-3.1-70B-Instruct-GGUF/resolve/main/Meta-Llama-3.1-70B-Instruct-Q4_K_M.gguf" },
                ]},
                { "name": "Llama 3.1 8B Base", "base": True, "released": "2024-07", "quants": [
                    { "tag":"Q4_K_M","gb":4.9,"filename":"Meta-Llama-3.1-8B.Q4_K_M.gguf","url":f"{HF}/mradermacher/Meta-Llama-3.1-8B-GGUF/resolve/main/Meta-Llama-3.1-8B.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":5.7,"filename":"Meta-Llama-3.1-8B.Q5_K_M.gguf","url":f"{HF}/mradermacher/Meta-Llama-3.1-8B-GGUF/resolve/main/Meta-Llama-3.1-8B.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":6.6,"filename":"Meta-Llama-3.1-8B.Q6_K.gguf","url":f"{HF}/mradermacher/Meta-Llama-3.1-8B-GGUF/resolve/main/Meta-Llama-3.1-8B.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":8.5,"filename":"Meta-Llama-3.1-8B.Q8_0.gguf","url":f"{HF}/mradermacher/Meta-Llama-3.1-8B-GGUF/resolve/main/Meta-Llama-3.1-8B.Q8_0.gguf" },
                ]},
                { "name": "Llama 3.1 8B Instruct", "released": "2024-07", "quants": [
                    { "tag":"Q4_K_M","gb":4.9,"filename":"Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf","url":f"{HF}/bartowski/Meta-Llama-3.1-8B-Instruct-GGUF/resolve/main/Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":5.7,"filename":"Meta-Llama-3.1-8B-Instruct-Q5_K_M.gguf","url":f"{HF}/bartowski/Meta-Llama-3.1-8B-Instruct-GGUF/resolve/main/Meta-Llama-3.1-8B-Instruct-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":6.6,"filename":"Meta-Llama-3.1-8B-Instruct-Q6_K.gguf","url":f"{HF}/bartowski/Meta-Llama-3.1-8B-Instruct-GGUF/resolve/main/Meta-Llama-3.1-8B-Instruct-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":8.5,"filename":"Meta-Llama-3.1-8B-Instruct-Q8_0.gguf","url":f"{HF}/bartowski/Meta-Llama-3.1-8B-Instruct-GGUF/resolve/main/Meta-Llama-3.1-8B-Instruct-Q8_0.gguf" },
                ]},
                { "name": "Llama 3.2 1B Base", "base": True, "released": "2024-09", "quants": [
                    { "tag":"Q4_K_M","gb":0.8,"filename":"Llama-3.2-1B.Q4_K_M.gguf","url":f"{HF}/mradermacher/Llama-3.2-1B-GGUF/resolve/main/Llama-3.2-1B.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":0.9,"filename":"Llama-3.2-1B.Q5_K_M.gguf","url":f"{HF}/mradermacher/Llama-3.2-1B-GGUF/resolve/main/Llama-3.2-1B.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":1.0,"filename":"Llama-3.2-1B.Q6_K.gguf","url":f"{HF}/mradermacher/Llama-3.2-1B-GGUF/resolve/main/Llama-3.2-1B.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":1.3,"filename":"Llama-3.2-1B.Q8_0.gguf","url":f"{HF}/mradermacher/Llama-3.2-1B-GGUF/resolve/main/Llama-3.2-1B.Q8_0.gguf" },
                ]},
                { "name": "Llama 3.2 1B Instruct", "released": "2024-09", "quants": [
                    { "tag":"Q4_K_M","gb":0.8,"filename":"Llama-3.2-1B-Instruct-Q4_K_M.gguf","url":f"{HF}/bartowski/Llama-3.2-1B-Instruct-GGUF/resolve/main/Llama-3.2-1B-Instruct-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":0.9,"filename":"Llama-3.2-1B-Instruct-Q5_K_M.gguf","url":f"{HF}/bartowski/Llama-3.2-1B-Instruct-GGUF/resolve/main/Llama-3.2-1B-Instruct-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":1.0,"filename":"Llama-3.2-1B-Instruct-Q6_K.gguf","url":f"{HF}/bartowski/Llama-3.2-1B-Instruct-GGUF/resolve/main/Llama-3.2-1B-Instruct-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":1.3,"filename":"Llama-3.2-1B-Instruct-Q8_0.gguf","url":f"{HF}/bartowski/Llama-3.2-1B-Instruct-GGUF/resolve/main/Llama-3.2-1B-Instruct-Q8_0.gguf" },
                ]},
                { "name": "Llama 3.2 3B Base", "base": True, "released": "2024-09", "quants": [
                    { "tag":"Q4_K_M","gb":2.0,"filename":"Llama-3.2-3B.Q4_K_M.gguf","url":f"{HF}/QuantFactory/Llama-3.2-3B-GGUF/resolve/main/Llama-3.2-3B.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":2.3,"filename":"Llama-3.2-3B.Q5_K_M.gguf","url":f"{HF}/QuantFactory/Llama-3.2-3B-GGUF/resolve/main/Llama-3.2-3B.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":2.6,"filename":"Llama-3.2-3B.Q6_K.gguf","url":f"{HF}/QuantFactory/Llama-3.2-3B-GGUF/resolve/main/Llama-3.2-3B.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":3.4,"filename":"Llama-3.2-3B.Q8_0.gguf","url":f"{HF}/QuantFactory/Llama-3.2-3B-GGUF/resolve/main/Llama-3.2-3B.Q8_0.gguf" },
                ]},
                { "name": "Llama 3.2 3B Instruct", "released": "2024-09", "quants": [
                    { "tag":"Q4_K_M","gb":2.0,"filename":"Llama-3.2-3B-Instruct-Q4_K_M.gguf","url":f"{HF}/bartowski/Llama-3.2-3B-Instruct-GGUF/resolve/main/Llama-3.2-3B-Instruct-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":2.3,"filename":"Llama-3.2-3B-Instruct-Q5_K_M.gguf","url":f"{HF}/bartowski/Llama-3.2-3B-Instruct-GGUF/resolve/main/Llama-3.2-3B-Instruct-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":2.6,"filename":"Llama-3.2-3B-Instruct-Q6_K.gguf","url":f"{HF}/bartowski/Llama-3.2-3B-Instruct-GGUF/resolve/main/Llama-3.2-3B-Instruct-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":3.4,"filename":"Llama-3.2-3B-Instruct-Q8_0.gguf","url":f"{HF}/bartowski/Llama-3.2-3B-Instruct-GGUF/resolve/main/Llama-3.2-3B-Instruct-Q8_0.gguf" },
                ]},
                { "name": "Llama 3.3 70B Instruct", "released": "2024-11", "quants": [
                    { "tag":"IQ2_M", "gb":24.1,"filename":"Llama-3.3-70B-Instruct-IQ2_M.gguf","url":f"{HF}/bartowski/Llama-3.3-70B-Instruct-GGUF/resolve/main/Llama-3.3-70B-Instruct-IQ2_M.gguf" },
                    { "tag":"Q3_K_M","gb":34.3,"filename":"Llama-3.3-70B-Instruct-Q3_K_M.gguf","url":f"{HF}/bartowski/Llama-3.3-70B-Instruct-GGUF/resolve/main/Llama-3.3-70B-Instruct-Q3_K_M.gguf" },
                    { "tag":"Q4_K_M","gb":42.5,"filename":"Llama-3.3-70B-Instruct-Q4_K_M.gguf","url":f"{HF}/bartowski/Llama-3.3-70B-Instruct-GGUF/resolve/main/Llama-3.3-70B-Instruct-Q4_K_M.gguf" },
                ]},
                { "name": "Llama 4 Scout 17B 16E Base", "base": True, "released": "2025-04", "quants": [
                    { "tag":"IQ2_M", "gb":35.5,"filename":"Llama-4-Scout-17B-16E.i1-IQ2_M.gguf","url":f"{HF}/mradermacher/Llama-4-Scout-17B-16E-i1-GGUF/resolve/main/Llama-4-Scout-17B-16E.i1-IQ2_M.gguf" },
                ]},
                { "name": "Llama 4 Scout 17B 16E Instruct", "released": "2025-04", "quants": [
                    { "tag":"IQ2_M", "gb":37.1,"filename":"meta-llama_Llama-4-Scout-17B-16E-Instruct-IQ2_M.gguf","url":f"{HF}/bartowski/meta-llama_Llama-4-Scout-17B-16E-Instruct-old-GGUF/resolve/main/meta-llama_Llama-4-Scout-17B-16E-Instruct-IQ2_M.gguf" },
                ]},
                { "name": "Llama 3 8B Base", "base": True, "released": "2024-04", "quants": [
                    { "tag":"Q4_K_M","gb":4.9,"filename":"Meta-Llama-3-8B.Q4_K_M.gguf","url":f"{HF}/QuantFactory/Meta-Llama-3-8B-GGUF/resolve/main/Meta-Llama-3-8B.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":5.7,"filename":"Meta-Llama-3-8B.Q5_K_M.gguf","url":f"{HF}/QuantFactory/Meta-Llama-3-8B-GGUF/resolve/main/Meta-Llama-3-8B.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":6.6,"filename":"Meta-Llama-3-8B.Q6_K.gguf","url":f"{HF}/QuantFactory/Meta-Llama-3-8B-GGUF/resolve/main/Meta-Llama-3-8B.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":8.5,"filename":"Meta-Llama-3-8B.Q8_0.gguf","url":f"{HF}/QuantFactory/Meta-Llama-3-8B-GGUF/resolve/main/Meta-Llama-3-8B.Q8_0.gguf" },
                ]},
                { "name": "Llama 3 8B Instruct", "released": "2024-04", "quants": [
                    { "tag":"Q4_K_M","gb":4.9,"filename":"Meta-Llama-3-8B-Instruct-Q4_K_M.gguf","url":f"{HF}/bartowski/Meta-Llama-3-8B-Instruct-GGUF/resolve/main/Meta-Llama-3-8B-Instruct-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":5.7,"filename":"Meta-Llama-3-8B-Instruct-Q5_K_M.gguf","url":f"{HF}/bartowski/Meta-Llama-3-8B-Instruct-GGUF/resolve/main/Meta-Llama-3-8B-Instruct-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":6.6,"filename":"Meta-Llama-3-8B-Instruct-Q6_K.gguf","url":f"{HF}/bartowski/Meta-Llama-3-8B-Instruct-GGUF/resolve/main/Meta-Llama-3-8B-Instruct-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":8.5,"filename":"Meta-Llama-3-8B-Instruct-Q8_0.gguf","url":f"{HF}/bartowski/Meta-Llama-3-8B-Instruct-GGUF/resolve/main/Meta-Llama-3-8B-Instruct-Q8_0.gguf" },
                ]},
            ]},
            # ── MISTRAL ─────────────────────────────────────────
            { "name": "Mistral AI", "color": "#FF7000", "letter": "Mi", "logo": "brand-mistral", "models": [
                { "name": "Codestral 22B v0.1", "code": True, "released": "2024-05", "quants": [
                    { "tag":"Q4_K_M","gb":13.3,"filename":"Codestral-22B-v0.1-Q4_K_M.gguf","url":f"{HF}/bartowski/Codestral-22B-v0.1-GGUF/resolve/main/Codestral-22B-v0.1-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":15.7,"filename":"Codestral-22B-v0.1-Q5_K_M.gguf","url":f"{HF}/bartowski/Codestral-22B-v0.1-GGUF/resolve/main/Codestral-22B-v0.1-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":18.3,"filename":"Codestral-22B-v0.1-Q6_K.gguf","url":f"{HF}/bartowski/Codestral-22B-v0.1-GGUF/resolve/main/Codestral-22B-v0.1-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":23.6,"filename":"Codestral-22B-v0.1-Q8_0.gguf","url":f"{HF}/bartowski/Codestral-22B-v0.1-GGUF/resolve/main/Codestral-22B-v0.1-Q8_0.gguf" },
                ]},
                { "name": "Devstral Small 2 24B Instruct 2512", "code": True, "released": "2025-11", "quants": [
                    { "tag":"Q4_K_M","gb":14.3,"filename":"mistralai_Devstral-Small-2-24B-Instruct-2512-Q4_K_M.gguf","url":f"{HF}/bartowski/mistralai_Devstral-Small-2-24B-Instruct-2512-GGUF/resolve/main/mistralai_Devstral-Small-2-24B-Instruct-2512-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":16.8,"filename":"mistralai_Devstral-Small-2-24B-Instruct-2512-Q5_K_M.gguf","url":f"{HF}/bartowski/mistralai_Devstral-Small-2-24B-Instruct-2512-GGUF/resolve/main/mistralai_Devstral-Small-2-24B-Instruct-2512-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":19.3,"filename":"mistralai_Devstral-Small-2-24B-Instruct-2512-Q6_K.gguf","url":f"{HF}/bartowski/mistralai_Devstral-Small-2-24B-Instruct-2512-GGUF/resolve/main/mistralai_Devstral-Small-2-24B-Instruct-2512-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":25.1,"filename":"mistralai_Devstral-Small-2-24B-Instruct-2512-Q8_0.gguf","url":f"{HF}/bartowski/mistralai_Devstral-Small-2-24B-Instruct-2512-GGUF/resolve/main/mistralai_Devstral-Small-2-24B-Instruct-2512-Q8_0.gguf" },
                ]},
                { "name": "Devstral Small 24B 2505", "code": True, "released": "2025-05", "vision": {"filename":"mmproj-mistralai_Devstral-Small-2505-f16.gguf","gb":0.88,"url":f"{HF}/bartowski/mistralai_Devstral-Small-2505-GGUF/resolve/main/mmproj-mistralai_Devstral-Small-2505-f16.gguf"}, "quants": [
                    { "tag":"Q4_K_M","gb":14.3,"filename":"mistralai_Devstral-Small-2505-Q4_K_M.gguf","url":f"{HF}/bartowski/mistralai_Devstral-Small-2505-GGUF/resolve/main/mistralai_Devstral-Small-2505-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":16.8,"filename":"mistralai_Devstral-Small-2505-Q5_K_M.gguf","url":f"{HF}/bartowski/mistralai_Devstral-Small-2505-GGUF/resolve/main/mistralai_Devstral-Small-2505-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":19.3,"filename":"mistralai_Devstral-Small-2505-Q6_K.gguf","url":f"{HF}/bartowski/mistralai_Devstral-Small-2505-GGUF/resolve/main/mistralai_Devstral-Small-2505-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":25.1,"filename":"mistralai_Devstral-Small-2505-Q8_0.gguf","url":f"{HF}/bartowski/mistralai_Devstral-Small-2505-GGUF/resolve/main/mistralai_Devstral-Small-2505-Q8_0.gguf" },
                ]},
                { "name": "Devstral Small 24B 2507", "code": True, "released": "2025-07", "vision": {"filename":"mmproj-mistralai_Devstral-Small-2507-f16.gguf","gb":0.88,"url":f"{HF}/bartowski/mistralai_Devstral-Small-2507-GGUF/resolve/main/mmproj-mistralai_Devstral-Small-2507-f16.gguf"}, "quants": [
                    { "tag":"Q4_K_M","gb":14.3,"filename":"mistralai_Devstral-Small-2507-Q4_K_M.gguf","url":f"{HF}/bartowski/mistralai_Devstral-Small-2507-GGUF/resolve/main/mistralai_Devstral-Small-2507-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":16.8,"filename":"mistralai_Devstral-Small-2507-Q5_K_M.gguf","url":f"{HF}/bartowski/mistralai_Devstral-Small-2507-GGUF/resolve/main/mistralai_Devstral-Small-2507-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":19.3,"filename":"mistralai_Devstral-Small-2507-Q6_K.gguf","url":f"{HF}/bartowski/mistralai_Devstral-Small-2507-GGUF/resolve/main/mistralai_Devstral-Small-2507-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":25.1,"filename":"mistralai_Devstral-Small-2507-Q8_0.gguf","url":f"{HF}/bartowski/mistralai_Devstral-Small-2507-GGUF/resolve/main/mistralai_Devstral-Small-2507-Q8_0.gguf" },
                ]},
                { "name": "Magistral Small 24B 2506", "reason": True, "released": "2025-06", "quants": [
                    { "tag":"Q4_K_M","gb":14.3,"filename":"mistralai_Magistral-Small-2506-Q4_K_M.gguf","url":f"{HF}/bartowski/mistralai_Magistral-Small-2506-GGUF/resolve/main/mistralai_Magistral-Small-2506-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":16.8,"filename":"mistralai_Magistral-Small-2506-Q5_K_M.gguf","url":f"{HF}/bartowski/mistralai_Magistral-Small-2506-GGUF/resolve/main/mistralai_Magistral-Small-2506-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":19.3,"filename":"mistralai_Magistral-Small-2506-Q6_K.gguf","url":f"{HF}/bartowski/mistralai_Magistral-Small-2506-GGUF/resolve/main/mistralai_Magistral-Small-2506-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":25.1,"filename":"mistralai_Magistral-Small-2506-Q8_0.gguf","url":f"{HF}/bartowski/mistralai_Magistral-Small-2506-GGUF/resolve/main/mistralai_Magistral-Small-2506-Q8_0.gguf" },
                ]},
                { "name": "Magistral Small 24B 2507", "reason": True, "released": "2025-07", "quants": [
                    { "tag":"Q4_K_M","gb":14.3,"filename":"mistralai_Magistral-Small-2507-Q4_K_M.gguf","url":f"{HF}/bartowski/mistralai_Magistral-Small-2507-GGUF/resolve/main/mistralai_Magistral-Small-2507-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":16.8,"filename":"mistralai_Magistral-Small-2507-Q5_K_M.gguf","url":f"{HF}/bartowski/mistralai_Magistral-Small-2507-GGUF/resolve/main/mistralai_Magistral-Small-2507-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":19.3,"filename":"mistralai_Magistral-Small-2507-Q6_K.gguf","url":f"{HF}/bartowski/mistralai_Magistral-Small-2507-GGUF/resolve/main/mistralai_Magistral-Small-2507-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":25.1,"filename":"mistralai_Magistral-Small-2507-Q8_0.gguf","url":f"{HF}/bartowski/mistralai_Magistral-Small-2507-GGUF/resolve/main/mistralai_Magistral-Small-2507-Q8_0.gguf" },
                ]},
                { "name": "Magistral Small 24B 2509", "reason": True, "released": "2025-09", "quants": [
                    { "tag":"Q4_K_M","gb":14.3,"filename":"mistralai_Magistral-Small-2509-Q4_K_M.gguf","url":f"{HF}/bartowski/mistralai_Magistral-Small-2509-GGUF/resolve/main/mistralai_Magistral-Small-2509-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":16.8,"filename":"mistralai_Magistral-Small-2509-Q5_K_M.gguf","url":f"{HF}/bartowski/mistralai_Magistral-Small-2509-GGUF/resolve/main/mistralai_Magistral-Small-2509-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":19.3,"filename":"mistralai_Magistral-Small-2509-Q6_K.gguf","url":f"{HF}/bartowski/mistralai_Magistral-Small-2509-GGUF/resolve/main/mistralai_Magistral-Small-2509-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":25.1,"filename":"mistralai_Magistral-Small-2509-Q8_0.gguf","url":f"{HF}/bartowski/mistralai_Magistral-Small-2509-GGUF/resolve/main/mistralai_Magistral-Small-2509-Q8_0.gguf" },
                ]},
                { "name": "Ministral 3 14B Base 2512", "base": True, "released": "2025-10", "quants": [
                    { "tag":"Q4_K_M","gb":8.2,"filename":"Ministral-3-14B-Base-2512.Q4_K_M.gguf","url":f"{HF}/mradermacher/Ministral-3-14B-Base-2512-GGUF/resolve/main/Ministral-3-14B-Base-2512.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":9.6,"filename":"Ministral-3-14B-Base-2512.Q5_K_M.gguf","url":f"{HF}/mradermacher/Ministral-3-14B-Base-2512-GGUF/resolve/main/Ministral-3-14B-Base-2512.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":11.1,"filename":"Ministral-3-14B-Base-2512.Q6_K.gguf","url":f"{HF}/mradermacher/Ministral-3-14B-Base-2512-GGUF/resolve/main/Ministral-3-14B-Base-2512.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":14.4,"filename":"Ministral-3-14B-Base-2512.Q8_0.gguf","url":f"{HF}/mradermacher/Ministral-3-14B-Base-2512-GGUF/resolve/main/Ministral-3-14B-Base-2512.Q8_0.gguf" },
                ]},
                { "name": "Ministral 3 14B Instruct 2512", "released": "2025-10", "vision": {"filename":"mmproj-mistralai_Ministral-3-14B-Instruct-2512-f16.gguf","gb":0.88,"url":f"{HF}/bartowski/mistralai_Ministral-3-14B-Instruct-2512-GGUF/resolve/main/mmproj-mistralai_Ministral-3-14B-Instruct-2512-f16.gguf"}, "quants": [
                    { "tag":"Q4_K_M","gb":8.2,"filename":"mistralai_Ministral-3-14B-Instruct-2512-Q4_K_M.gguf","url":f"{HF}/bartowski/mistralai_Ministral-3-14B-Instruct-2512-GGUF/resolve/main/mistralai_Ministral-3-14B-Instruct-2512-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":9.6,"filename":"mistralai_Ministral-3-14B-Instruct-2512-Q5_K_M.gguf","url":f"{HF}/bartowski/mistralai_Ministral-3-14B-Instruct-2512-GGUF/resolve/main/mistralai_Ministral-3-14B-Instruct-2512-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":11.1,"filename":"mistralai_Ministral-3-14B-Instruct-2512-Q6_K.gguf","url":f"{HF}/bartowski/mistralai_Ministral-3-14B-Instruct-2512-GGUF/resolve/main/mistralai_Ministral-3-14B-Instruct-2512-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":14.4,"filename":"mistralai_Ministral-3-14B-Instruct-2512-Q8_0.gguf","url":f"{HF}/bartowski/mistralai_Ministral-3-14B-Instruct-2512-GGUF/resolve/main/mistralai_Ministral-3-14B-Instruct-2512-Q8_0.gguf" },
                ]},
                { "name": "Ministral 3 14B Reasoning 2512", "reason": True, "released": "2025-10", "vision": {"filename":"mmproj-mistralai_Ministral-3-14B-Reasoning-2512-f16.gguf","gb":0.88,"url":f"{HF}/bartowski/mistralai_Ministral-3-14B-Reasoning-2512-GGUF/resolve/main/mmproj-mistralai_Ministral-3-14B-Reasoning-2512-f16.gguf"}, "quants": [
                    { "tag":"Q4_K_M","gb":8.2,"filename":"mistralai_Ministral-3-14B-Reasoning-2512-Q4_K_M.gguf","url":f"{HF}/bartowski/mistralai_Ministral-3-14B-Reasoning-2512-GGUF/resolve/main/mistralai_Ministral-3-14B-Reasoning-2512-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":9.6,"filename":"mistralai_Ministral-3-14B-Reasoning-2512-Q5_K_M.gguf","url":f"{HF}/bartowski/mistralai_Ministral-3-14B-Reasoning-2512-GGUF/resolve/main/mistralai_Ministral-3-14B-Reasoning-2512-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":11.1,"filename":"mistralai_Ministral-3-14B-Reasoning-2512-Q6_K.gguf","url":f"{HF}/bartowski/mistralai_Ministral-3-14B-Reasoning-2512-GGUF/resolve/main/mistralai_Ministral-3-14B-Reasoning-2512-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":14.4,"filename":"mistralai_Ministral-3-14B-Reasoning-2512-Q8_0.gguf","url":f"{HF}/bartowski/mistralai_Ministral-3-14B-Reasoning-2512-GGUF/resolve/main/mistralai_Ministral-3-14B-Reasoning-2512-Q8_0.gguf" },
                ]},
                { "name": "Ministral 3 3B Base 2512", "base": True, "released": "2025-10", "quants": [
                    { "tag":"Q4_K_M","gb":2.1,"filename":"Ministral-3-3B-Base-2512.Q4_K_M.gguf","url":f"{HF}/mradermacher/Ministral-3-3B-Base-2512-GGUF/resolve/main/Ministral-3-3B-Base-2512.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":2.5,"filename":"Ministral-3-3B-Base-2512.Q5_K_M.gguf","url":f"{HF}/mradermacher/Ministral-3-3B-Base-2512-GGUF/resolve/main/Ministral-3-3B-Base-2512.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":2.8,"filename":"Ministral-3-3B-Base-2512.Q6_K.gguf","url":f"{HF}/mradermacher/Ministral-3-3B-Base-2512-GGUF/resolve/main/Ministral-3-3B-Base-2512.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":3.7,"filename":"Ministral-3-3B-Base-2512.Q8_0.gguf","url":f"{HF}/mradermacher/Ministral-3-3B-Base-2512-GGUF/resolve/main/Ministral-3-3B-Base-2512.Q8_0.gguf" },
                ]},
                { "name": "Ministral 3 3B Instruct 2512", "released": "2025-10", "vision": {"filename":"mmproj-mistralai_Ministral-3-3B-Instruct-2512-f16.gguf","gb":0.84,"url":f"{HF}/bartowski/mistralai_Ministral-3-3B-Instruct-2512-GGUF/resolve/main/mmproj-mistralai_Ministral-3-3B-Instruct-2512-f16.gguf"}, "quants": [
                    { "tag":"Q4_K_M","gb":2.1,"filename":"mistralai_Ministral-3-3B-Instruct-2512-Q4_K_M.gguf","url":f"{HF}/bartowski/mistralai_Ministral-3-3B-Instruct-2512-GGUF/resolve/main/mistralai_Ministral-3-3B-Instruct-2512-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":2.5,"filename":"mistralai_Ministral-3-3B-Instruct-2512-Q5_K_M.gguf","url":f"{HF}/bartowski/mistralai_Ministral-3-3B-Instruct-2512-GGUF/resolve/main/mistralai_Ministral-3-3B-Instruct-2512-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":2.8,"filename":"mistralai_Ministral-3-3B-Instruct-2512-Q6_K.gguf","url":f"{HF}/bartowski/mistralai_Ministral-3-3B-Instruct-2512-GGUF/resolve/main/mistralai_Ministral-3-3B-Instruct-2512-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":3.7,"filename":"mistralai_Ministral-3-3B-Instruct-2512-Q8_0.gguf","url":f"{HF}/bartowski/mistralai_Ministral-3-3B-Instruct-2512-GGUF/resolve/main/mistralai_Ministral-3-3B-Instruct-2512-Q8_0.gguf" },
                ]},
                { "name": "Ministral 3 3B Reasoning 2512", "reason": True, "released": "2025-10", "vision": {"filename":"mmproj-mistralai_Ministral-3-3B-Reasoning-2512-f16.gguf","gb":0.84,"url":f"{HF}/bartowski/mistralai_Ministral-3-3B-Reasoning-2512-GGUF/resolve/main/mmproj-mistralai_Ministral-3-3B-Reasoning-2512-f16.gguf"}, "quants": [
                    { "tag":"Q4_K_M","gb":2.1,"filename":"mistralai_Ministral-3-3B-Reasoning-2512-Q4_K_M.gguf","url":f"{HF}/bartowski/mistralai_Ministral-3-3B-Reasoning-2512-GGUF/resolve/main/mistralai_Ministral-3-3B-Reasoning-2512-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":2.5,"filename":"mistralai_Ministral-3-3B-Reasoning-2512-Q5_K_M.gguf","url":f"{HF}/bartowski/mistralai_Ministral-3-3B-Reasoning-2512-GGUF/resolve/main/mistralai_Ministral-3-3B-Reasoning-2512-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":2.8,"filename":"mistralai_Ministral-3-3B-Reasoning-2512-Q6_K.gguf","url":f"{HF}/bartowski/mistralai_Ministral-3-3B-Reasoning-2512-GGUF/resolve/main/mistralai_Ministral-3-3B-Reasoning-2512-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":3.7,"filename":"mistralai_Ministral-3-3B-Reasoning-2512-Q8_0.gguf","url":f"{HF}/bartowski/mistralai_Ministral-3-3B-Reasoning-2512-GGUF/resolve/main/mistralai_Ministral-3-3B-Reasoning-2512-Q8_0.gguf" },
                ]},
                { "name": "Ministral 3 8B Base 2512", "base": True, "released": "2025-10", "quants": [
                    { "tag":"Q4_K_M","gb":5.2,"filename":"Ministral-3-8B-Base-2512.Q4_K_M.gguf","url":f"{HF}/mradermacher/Ministral-3-8B-Base-2512-GGUF/resolve/main/Ministral-3-8B-Base-2512.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":6.1,"filename":"Ministral-3-8B-Base-2512.Q5_K_M.gguf","url":f"{HF}/mradermacher/Ministral-3-8B-Base-2512-GGUF/resolve/main/Ministral-3-8B-Base-2512.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":7.0,"filename":"Ministral-3-8B-Base-2512.Q6_K.gguf","url":f"{HF}/mradermacher/Ministral-3-8B-Base-2512-GGUF/resolve/main/Ministral-3-8B-Base-2512.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":9.0,"filename":"Ministral-3-8B-Base-2512.Q8_0.gguf","url":f"{HF}/mradermacher/Ministral-3-8B-Base-2512-GGUF/resolve/main/Ministral-3-8B-Base-2512.Q8_0.gguf" },
                ]},
                { "name": "Ministral 3 8B Instruct 2512", "released": "2025-10", "vision": {"filename":"mmproj-mistralai_Ministral-3-8B-Instruct-2512-f16.gguf","gb":0.86,"url":f"{HF}/bartowski/mistralai_Ministral-3-8B-Instruct-2512-GGUF/resolve/main/mmproj-mistralai_Ministral-3-8B-Instruct-2512-f16.gguf"}, "quants": [
                    { "tag":"Q4_K_M","gb":5.2,"filename":"mistralai_Ministral-3-8B-Instruct-2512-Q4_K_M.gguf","url":f"{HF}/bartowski/mistralai_Ministral-3-8B-Instruct-2512-GGUF/resolve/main/mistralai_Ministral-3-8B-Instruct-2512-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":6.1,"filename":"mistralai_Ministral-3-8B-Instruct-2512-Q5_K_M.gguf","url":f"{HF}/bartowski/mistralai_Ministral-3-8B-Instruct-2512-GGUF/resolve/main/mistralai_Ministral-3-8B-Instruct-2512-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":7.0,"filename":"mistralai_Ministral-3-8B-Instruct-2512-Q6_K.gguf","url":f"{HF}/bartowski/mistralai_Ministral-3-8B-Instruct-2512-GGUF/resolve/main/mistralai_Ministral-3-8B-Instruct-2512-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":9.0,"filename":"mistralai_Ministral-3-8B-Instruct-2512-Q8_0.gguf","url":f"{HF}/bartowski/mistralai_Ministral-3-8B-Instruct-2512-GGUF/resolve/main/mistralai_Ministral-3-8B-Instruct-2512-Q8_0.gguf" },
                ]},
                { "name": "Ministral 3 8B Reasoning 2512", "reason": True, "released": "2025-10", "vision": {"filename":"mmproj-mistralai_Ministral-3-8B-Reasoning-2512-f16.gguf","gb":0.86,"url":f"{HF}/bartowski/mistralai_Ministral-3-8B-Reasoning-2512-GGUF/resolve/main/mmproj-mistralai_Ministral-3-8B-Reasoning-2512-f16.gguf"}, "quants": [
                    { "tag":"Q4_K_M","gb":5.2,"filename":"mistralai_Ministral-3-8B-Reasoning-2512-Q4_K_M.gguf","url":f"{HF}/bartowski/mistralai_Ministral-3-8B-Reasoning-2512-GGUF/resolve/main/mistralai_Ministral-3-8B-Reasoning-2512-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":6.1,"filename":"mistralai_Ministral-3-8B-Reasoning-2512-Q5_K_M.gguf","url":f"{HF}/bartowski/mistralai_Ministral-3-8B-Reasoning-2512-GGUF/resolve/main/mistralai_Ministral-3-8B-Reasoning-2512-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":7.0,"filename":"mistralai_Ministral-3-8B-Reasoning-2512-Q6_K.gguf","url":f"{HF}/bartowski/mistralai_Ministral-3-8B-Reasoning-2512-GGUF/resolve/main/mistralai_Ministral-3-8B-Reasoning-2512-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":9.0,"filename":"mistralai_Ministral-3-8B-Reasoning-2512-Q8_0.gguf","url":f"{HF}/bartowski/mistralai_Ministral-3-8B-Reasoning-2512-GGUF/resolve/main/mistralai_Ministral-3-8B-Reasoning-2512-Q8_0.gguf" },
                ]},
                { "name": "Ministral 8B Instruct 2410", "released": "2024-10", "quants": [
                    { "tag":"Q4_K_M","gb":4.9,"filename":"Ministral-8B-Instruct-2410-Q4_K_M.gguf","url":f"{HF}/bartowski/Ministral-8B-Instruct-2410-GGUF/resolve/main/Ministral-8B-Instruct-2410-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":5.7,"filename":"Ministral-8B-Instruct-2410-Q5_K_M.gguf","url":f"{HF}/bartowski/Ministral-8B-Instruct-2410-GGUF/resolve/main/Ministral-8B-Instruct-2410-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":6.6,"filename":"Ministral-8B-Instruct-2410-Q6_K.gguf","url":f"{HF}/bartowski/Ministral-8B-Instruct-2410-GGUF/resolve/main/Ministral-8B-Instruct-2410-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":8.5,"filename":"Ministral-8B-Instruct-2410-Q8_0.gguf","url":f"{HF}/bartowski/Ministral-8B-Instruct-2410-GGUF/resolve/main/Ministral-8B-Instruct-2410-Q8_0.gguf" },
                ]},
                { "name": "Mistral 7B Instruct v0.3", "released": "2024-05", "quants": [
                    { "tag":"Q4_K_M","gb":4.4,"filename":"Mistral-7B-Instruct-v0.3-Q4_K_M.gguf","url":f"{HF}/bartowski/Mistral-7B-Instruct-v0.3-GGUF/resolve/main/Mistral-7B-Instruct-v0.3-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":5.1,"filename":"Mistral-7B-Instruct-v0.3-Q5_K_M.gguf","url":f"{HF}/bartowski/Mistral-7B-Instruct-v0.3-GGUF/resolve/main/Mistral-7B-Instruct-v0.3-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":5.9,"filename":"Mistral-7B-Instruct-v0.3-Q6_K.gguf","url":f"{HF}/bartowski/Mistral-7B-Instruct-v0.3-GGUF/resolve/main/Mistral-7B-Instruct-v0.3-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":7.7,"filename":"Mistral-7B-Instruct-v0.3-Q8_0.gguf","url":f"{HF}/bartowski/Mistral-7B-Instruct-v0.3-GGUF/resolve/main/Mistral-7B-Instruct-v0.3-Q8_0.gguf" },
                ]},
                { "name": "Mistral 7B v0.3 Base", "base": True, "released": "2024-05", "quants": [
                    { "tag":"Q4_K_M","gb":4.4,"filename":"Mistral-7B-v0.3.Q4_K_M.gguf","url":f"{HF}/mradermacher/Mistral-7B-v0.3-GGUF/resolve/main/Mistral-7B-v0.3.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":5.1,"filename":"Mistral-7B-v0.3.Q5_K_M.gguf","url":f"{HF}/mradermacher/Mistral-7B-v0.3-GGUF/resolve/main/Mistral-7B-v0.3.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":5.9,"filename":"Mistral-7B-v0.3.Q6_K.gguf","url":f"{HF}/mradermacher/Mistral-7B-v0.3-GGUF/resolve/main/Mistral-7B-v0.3.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":7.7,"filename":"Mistral-7B-v0.3.Q8_0.gguf","url":f"{HF}/mradermacher/Mistral-7B-v0.3-GGUF/resolve/main/Mistral-7B-v0.3.Q8_0.gguf" },
                ]},
                { "name": "Mistral Nemo Base 2407", "base": True, "released": "2024-07", "quants": [
                    { "tag":"Q4_K_M","gb":7.5,"filename":"Mistral-Nemo-Base-2407.Q4_K_M.gguf","url":f"{HF}/mradermacher/Mistral-Nemo-Base-2407-GGUF/resolve/main/Mistral-Nemo-Base-2407.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":8.7,"filename":"Mistral-Nemo-Base-2407.Q5_K_M.gguf","url":f"{HF}/mradermacher/Mistral-Nemo-Base-2407-GGUF/resolve/main/Mistral-Nemo-Base-2407.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":10.1,"filename":"Mistral-Nemo-Base-2407.Q6_K.gguf","url":f"{HF}/mradermacher/Mistral-Nemo-Base-2407-GGUF/resolve/main/Mistral-Nemo-Base-2407.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":13.0,"filename":"Mistral-Nemo-Base-2407.Q8_0.gguf","url":f"{HF}/mradermacher/Mistral-Nemo-Base-2407-GGUF/resolve/main/Mistral-Nemo-Base-2407.Q8_0.gguf" },
                ]},
                { "name": "Mistral Nemo Instruct 2407", "released": "2024-07", "quants": [
                    { "tag":"Q4_K_M","gb":7.5,"filename":"Mistral-Nemo-Instruct-2407-Q4_K_M.gguf","url":f"{HF}/bartowski/Mistral-Nemo-Instruct-2407-GGUF/resolve/main/Mistral-Nemo-Instruct-2407-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":8.7,"filename":"Mistral-Nemo-Instruct-2407-Q5_K_M.gguf","url":f"{HF}/bartowski/Mistral-Nemo-Instruct-2407-GGUF/resolve/main/Mistral-Nemo-Instruct-2407-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":10.1,"filename":"Mistral-Nemo-Instruct-2407-Q6_K.gguf","url":f"{HF}/bartowski/Mistral-Nemo-Instruct-2407-GGUF/resolve/main/Mistral-Nemo-Instruct-2407-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":13.0,"filename":"Mistral-Nemo-Instruct-2407-Q8_0.gguf","url":f"{HF}/bartowski/Mistral-Nemo-Instruct-2407-GGUF/resolve/main/Mistral-Nemo-Instruct-2407-Q8_0.gguf" },
                ]},
                { "name": "Mistral Small 24B Base 2501", "base": True, "released": "2025-01", "quants": [
                    { "tag":"Q4_K_M","gb":14.3,"filename":"mistralai_Mistral-Small-24B-Base-2501-Q4_K_M.gguf","url":f"{HF}/bartowski/mistralai_Mistral-Small-24B-Base-2501-GGUF/resolve/main/mistralai_Mistral-Small-24B-Base-2501-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":16.8,"filename":"mistralai_Mistral-Small-24B-Base-2501-Q5_K_M.gguf","url":f"{HF}/bartowski/mistralai_Mistral-Small-24B-Base-2501-GGUF/resolve/main/mistralai_Mistral-Small-24B-Base-2501-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":19.3,"filename":"mistralai_Mistral-Small-24B-Base-2501-Q6_K.gguf","url":f"{HF}/bartowski/mistralai_Mistral-Small-24B-Base-2501-GGUF/resolve/main/mistralai_Mistral-Small-24B-Base-2501-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":25.1,"filename":"mistralai_Mistral-Small-24B-Base-2501-Q8_0.gguf","url":f"{HF}/bartowski/mistralai_Mistral-Small-24B-Base-2501-GGUF/resolve/main/mistralai_Mistral-Small-24B-Base-2501-Q8_0.gguf" },
                ]},
                { "name": "Mistral Small 24B Instruct 2501", "released": "2025-01", "quants": [
                    { "tag":"Q4_K_M","gb":14.3,"filename":"Mistral-Small-24B-Instruct-2501-Q4_K_M.gguf","url":f"{HF}/bartowski/Mistral-Small-24B-Instruct-2501-GGUF/resolve/main/Mistral-Small-24B-Instruct-2501-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":16.8,"filename":"Mistral-Small-24B-Instruct-2501-Q5_K_M.gguf","url":f"{HF}/bartowski/Mistral-Small-24B-Instruct-2501-GGUF/resolve/main/Mistral-Small-24B-Instruct-2501-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":19.3,"filename":"Mistral-Small-24B-Instruct-2501-Q6_K.gguf","url":f"{HF}/bartowski/Mistral-Small-24B-Instruct-2501-GGUF/resolve/main/Mistral-Small-24B-Instruct-2501-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":25.1,"filename":"Mistral-Small-24B-Instruct-2501-Q8_0.gguf","url":f"{HF}/bartowski/Mistral-Small-24B-Instruct-2501-GGUF/resolve/main/Mistral-Small-24B-Instruct-2501-Q8_0.gguf" },
                ]},
                { "name": "Mistral Small 3.1 24B Base 2503", "base": True, "released": "2025-03", "quants": [
                    { "tag":"Q4_K_M","gb":14.3,"filename":"Mistral-Small-3.1-24B-Base-2503.Q4_K_M.gguf","url":f"{HF}/mradermacher/Mistral-Small-3.1-24B-Base-2503-GGUF/resolve/main/Mistral-Small-3.1-24B-Base-2503.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":16.8,"filename":"Mistral-Small-3.1-24B-Base-2503.Q5_K_M.gguf","url":f"{HF}/mradermacher/Mistral-Small-3.1-24B-Base-2503-GGUF/resolve/main/Mistral-Small-3.1-24B-Base-2503.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":19.3,"filename":"Mistral-Small-3.1-24B-Base-2503.Q6_K.gguf","url":f"{HF}/mradermacher/Mistral-Small-3.1-24B-Base-2503-GGUF/resolve/main/Mistral-Small-3.1-24B-Base-2503.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":25.1,"filename":"Mistral-Small-3.1-24B-Base-2503.Q8_0.gguf","url":f"{HF}/mradermacher/Mistral-Small-3.1-24B-Base-2503-GGUF/resolve/main/Mistral-Small-3.1-24B-Base-2503.Q8_0.gguf" },
                ]},
                { "name": "Mistral Small 3.1 24B Instruct 2503", "released": "2025-03", "vision": {"filename":"mmproj-mistralai_Mistral-Small-3.1-24B-Instruct-2503-bf16.gguf","gb":0.88,"url":f"{HF}/bartowski/mistralai_Mistral-Small-3.1-24B-Instruct-2503-GGUF/resolve/main/mmproj-mistralai_Mistral-Small-3.1-24B-Instruct-2503-bf16.gguf"}, "quants": [
                    { "tag":"Q4_K_M","gb":14.3,"filename":"mistralai_Mistral-Small-3.1-24B-Instruct-2503-Q4_K_M.gguf","url":f"{HF}/bartowski/mistralai_Mistral-Small-3.1-24B-Instruct-2503-GGUF/resolve/main/mistralai_Mistral-Small-3.1-24B-Instruct-2503-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":16.8,"filename":"mistralai_Mistral-Small-3.1-24B-Instruct-2503-Q5_K_M.gguf","url":f"{HF}/bartowski/mistralai_Mistral-Small-3.1-24B-Instruct-2503-GGUF/resolve/main/mistralai_Mistral-Small-3.1-24B-Instruct-2503-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":19.3,"filename":"mistralai_Mistral-Small-3.1-24B-Instruct-2503-Q6_K.gguf","url":f"{HF}/bartowski/mistralai_Mistral-Small-3.1-24B-Instruct-2503-GGUF/resolve/main/mistralai_Mistral-Small-3.1-24B-Instruct-2503-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":25.1,"filename":"mistralai_Mistral-Small-3.1-24B-Instruct-2503-Q8_0.gguf","url":f"{HF}/bartowski/mistralai_Mistral-Small-3.1-24B-Instruct-2503-GGUF/resolve/main/mistralai_Mistral-Small-3.1-24B-Instruct-2503-Q8_0.gguf" },
                ]},
                { "name": "Mistral Small 3.2 24B Instruct 2506", "released": "2025-06", "vision": {"filename":"mmproj-mistralai_Mistral-Small-3.2-24B-Instruct-2506-f16.gguf","gb":0.88,"url":f"{HF}/bartowski/mistralai_Mistral-Small-3.2-24B-Instruct-2506-GGUF/resolve/main/mmproj-mistralai_Mistral-Small-3.2-24B-Instruct-2506-f16.gguf"}, "quants": [
                    { "tag":"Q4_K_M","gb":14.3,"filename":"mistralai_Mistral-Small-3.2-24B-Instruct-2506-Q4_K_M.gguf","url":f"{HF}/bartowski/mistralai_Mistral-Small-3.2-24B-Instruct-2506-GGUF/resolve/main/mistralai_Mistral-Small-3.2-24B-Instruct-2506-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":16.8,"filename":"mistralai_Mistral-Small-3.2-24B-Instruct-2506-Q5_K_M.gguf","url":f"{HF}/bartowski/mistralai_Mistral-Small-3.2-24B-Instruct-2506-GGUF/resolve/main/mistralai_Mistral-Small-3.2-24B-Instruct-2506-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":19.3,"filename":"mistralai_Mistral-Small-3.2-24B-Instruct-2506-Q6_K.gguf","url":f"{HF}/bartowski/mistralai_Mistral-Small-3.2-24B-Instruct-2506-GGUF/resolve/main/mistralai_Mistral-Small-3.2-24B-Instruct-2506-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":25.1,"filename":"mistralai_Mistral-Small-3.2-24B-Instruct-2506-Q8_0.gguf","url":f"{HF}/bartowski/mistralai_Mistral-Small-3.2-24B-Instruct-2506-GGUF/resolve/main/mistralai_Mistral-Small-3.2-24B-Instruct-2506-Q8_0.gguf" },
                ]},
                { "name": "Mistral Small 22B Instruct 2409", "released": "2024-09", "quants": [
                    { "tag":"Q4_K_M","gb":13.3,"filename":"Mistral-Small-Instruct-2409-Q4_K_M.gguf","url":f"{HF}/bartowski/Mistral-Small-Instruct-2409-GGUF/resolve/main/Mistral-Small-Instruct-2409-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":15.7,"filename":"Mistral-Small-Instruct-2409-Q5_K_M.gguf","url":f"{HF}/bartowski/Mistral-Small-Instruct-2409-GGUF/resolve/main/Mistral-Small-Instruct-2409-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":18.3,"filename":"Mistral-Small-Instruct-2409-Q6_K.gguf","url":f"{HF}/bartowski/Mistral-Small-Instruct-2409-GGUF/resolve/main/Mistral-Small-Instruct-2409-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":23.6,"filename":"Mistral-Small-Instruct-2409-Q8_0.gguf","url":f"{HF}/bartowski/Mistral-Small-Instruct-2409-GGUF/resolve/main/Mistral-Small-Instruct-2409-Q8_0.gguf" },
                ]},
                { "name": "Mixtral 8x22B Instruct v0.1", "released": "2024-04", "quants": [
                    { "tag":"IQ2_M", "gb":46.7,"filename":"Mixtral-8x22B-Instruct-v0.1.i1-IQ2_M.gguf","url":f"{HF}/mradermacher/Mixtral-8x22B-Instruct-v0.1-i1-GGUF/resolve/main/Mixtral-8x22B-Instruct-v0.1.i1-IQ2_M.gguf" },
                ]},
                { "name": "Mixtral 8x22B v0.1 Base", "base": True, "released": "2024-04", "quants": [
                    { "tag":"IQ2_M", "gb":46.7,"filename":"Mixtral-8x22B-v0.1.i1-IQ2_M.gguf","url":f"{HF}/mradermacher/Mixtral-8x22B-v0.1-i1-GGUF/resolve/main/Mixtral-8x22B-v0.1.i1-IQ2_M.gguf" },
                ]},
                { "name": "Mixtral 8x7B Instruct v0.1", "released": "2023-12", "quants": [
                    { "tag":"Q3_K_M","gb":22.5,"filename":"Mixtral-8x7B-Instruct-v0.1.Q3_K_M.gguf","url":f"{HF}/MaziyarPanahi/Mixtral-8x7B-Instruct-v0.1-GGUF/resolve/main/Mixtral-8x7B-Instruct-v0.1.Q3_K_M.gguf" },
                    { "tag":"Q4_K_M","gb":28.4,"filename":"Mixtral-8x7B-Instruct-v0.1.Q4_K_M.gguf","url":f"{HF}/MaziyarPanahi/Mixtral-8x7B-Instruct-v0.1-GGUF/resolve/main/Mixtral-8x7B-Instruct-v0.1.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":33.2,"filename":"Mixtral-8x7B-Instruct-v0.1.Q5_K_M.gguf","url":f"{HF}/MaziyarPanahi/Mixtral-8x7B-Instruct-v0.1-GGUF/resolve/main/Mixtral-8x7B-Instruct-v0.1.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":38.4,"filename":"Mixtral-8x7B-Instruct-v0.1.Q6_K.gguf","url":f"{HF}/MaziyarPanahi/Mixtral-8x7B-Instruct-v0.1-GGUF/resolve/main/Mixtral-8x7B-Instruct-v0.1.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":49.6,"filename":"Mixtral-8x7B-Instruct-v0.1.Q8_0.gguf","url":f"{HF}/MaziyarPanahi/Mixtral-8x7B-Instruct-v0.1-GGUF/resolve/main/Mixtral-8x7B-Instruct-v0.1.Q8_0.gguf" },
                ]},
                { "name": "Mixtral 8x7B v0.1 Base", "base": True, "released": "2023-12", "quants": [
                    { "tag":"Q3_K_M","gb":22.5,"filename":"Mixtral-8x7B-v0.1.Q3_K_M.gguf","url":f"{HF}/MaziyarPanahi/Mixtral-8x7B-v0.1-GGUF/resolve/main/Mixtral-8x7B-v0.1.Q3_K_M.gguf" },
                    { "tag":"Q4_K_M","gb":28.4,"filename":"Mixtral-8x7B-v0.1.Q4_K_M.gguf","url":f"{HF}/MaziyarPanahi/Mixtral-8x7B-v0.1-GGUF/resolve/main/Mixtral-8x7B-v0.1.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":33.2,"filename":"Mixtral-8x7B-v0.1.Q5_K_M.gguf","url":f"{HF}/MaziyarPanahi/Mixtral-8x7B-v0.1-GGUF/resolve/main/Mixtral-8x7B-v0.1.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":38.4,"filename":"Mixtral-8x7B-v0.1.Q6_K.gguf","url":f"{HF}/MaziyarPanahi/Mixtral-8x7B-v0.1-GGUF/resolve/main/Mixtral-8x7B-v0.1.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":49.6,"filename":"Mixtral-8x7B-v0.1.Q8_0.gguf","url":f"{HF}/MaziyarPanahi/Mixtral-8x7B-v0.1-GGUF/resolve/main/Mixtral-8x7B-v0.1.Q8_0.gguf" },
                ]},
            ]},
            # ── GOOGLE ──────────────────────────────────────────
            { "name": "Google", "color": "#4285F4", "letter": "G", "logo": "brand-google", "models": [
                { "name": "CodeGemma 1.1 7B Instruct", "code": True, "released": "2024-04", "quants": [
                    { "tag":"Q4_K_M","gb":5.3,"filename":"codegemma-1.1-7b-it-Q4_K_M.gguf","url":f"{HF}/bartowski/codegemma-1.1-7b-it-GGUF/resolve/main/codegemma-1.1-7b-it-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":6.1,"filename":"codegemma-1.1-7b-it-Q5_K_M.gguf","url":f"{HF}/bartowski/codegemma-1.1-7b-it-GGUF/resolve/main/codegemma-1.1-7b-it-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":7.0,"filename":"codegemma-1.1-7b-it-Q6_K.gguf","url":f"{HF}/bartowski/codegemma-1.1-7b-it-GGUF/resolve/main/codegemma-1.1-7b-it-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":9.1,"filename":"codegemma-1.1-7b-it-Q8_0.gguf","url":f"{HF}/bartowski/codegemma-1.1-7b-it-GGUF/resolve/main/codegemma-1.1-7b-it-Q8_0.gguf" },
                ]},
                { "name": "CodeGemma 2B Base", "base": True, "code": True, "released": "2024-03", "quants": [
                    { "tag":"Q4_K_M","gb":1.6,"filename":"codegemma-2b-Q4_K_M.gguf","url":f"{HF}/bartowski/codegemma-2b-GGUF/resolve/main/codegemma-2b-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":1.8,"filename":"codegemma-2b-Q5_K_M.gguf","url":f"{HF}/bartowski/codegemma-2b-GGUF/resolve/main/codegemma-2b-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":2.1,"filename":"codegemma-2b-Q6_K.gguf","url":f"{HF}/bartowski/codegemma-2b-GGUF/resolve/main/codegemma-2b-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":2.7,"filename":"codegemma-2b-Q8_0.gguf","url":f"{HF}/bartowski/codegemma-2b-GGUF/resolve/main/codegemma-2b-Q8_0.gguf" },
                ]},
                { "name": "CodeGemma 7B Base", "base": True, "code": True, "released": "2024-03", "quants": [
                    { "tag":"Q4_K_M","gb":5.3,"filename":"codegemma-7b-Q4_K_M.gguf","url":f"{HF}/bartowski/codegemma-7b-GGUF/resolve/main/codegemma-7b-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":6.1,"filename":"codegemma-7b-Q5_K_M.gguf","url":f"{HF}/bartowski/codegemma-7b-GGUF/resolve/main/codegemma-7b-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":7.0,"filename":"codegemma-7b-Q6_K.gguf","url":f"{HF}/bartowski/codegemma-7b-GGUF/resolve/main/codegemma-7b-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":9.1,"filename":"codegemma-7b-Q8_0.gguf","url":f"{HF}/bartowski/codegemma-7b-GGUF/resolve/main/codegemma-7b-Q8_0.gguf" },
                ]},
                { "name": "CodeGemma 7B Instruct", "code": True, "released": "2024-03", "quants": [
                    { "tag":"Q4_K_M","gb":5.3,"filename":"codegemma-7b-it-Q4_K_M.gguf","url":f"{HF}/bartowski/codegemma-7b-it-GGUF/resolve/main/codegemma-7b-it-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":6.1,"filename":"codegemma-7b-it-Q5_K_M.gguf","url":f"{HF}/bartowski/codegemma-7b-it-GGUF/resolve/main/codegemma-7b-it-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":7.0,"filename":"codegemma-7b-it-Q6_K.gguf","url":f"{HF}/bartowski/codegemma-7b-it-GGUF/resolve/main/codegemma-7b-it-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":9.1,"filename":"codegemma-7b-it-Q8_0.gguf","url":f"{HF}/bartowski/codegemma-7b-it-GGUF/resolve/main/codegemma-7b-it-Q8_0.gguf" },
                ]},
                { "name": "Gemma 1.1 2B Instruct", "released": "2024-03", "quants": [
                    { "tag":"Q4_K_M","gb":1.6,"filename":"gemma-1.1-2b-it-Q4_K_M.gguf","url":f"{HF}/bartowski/gemma-1.1-2b-it-GGUF/resolve/main/gemma-1.1-2b-it-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":1.8,"filename":"gemma-1.1-2b-it-Q5_K_M.gguf","url":f"{HF}/bartowski/gemma-1.1-2b-it-GGUF/resolve/main/gemma-1.1-2b-it-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":2.1,"filename":"gemma-1.1-2b-it-Q6_K.gguf","url":f"{HF}/bartowski/gemma-1.1-2b-it-GGUF/resolve/main/gemma-1.1-2b-it-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":2.7,"filename":"gemma-1.1-2b-it-Q8_0.gguf","url":f"{HF}/bartowski/gemma-1.1-2b-it-GGUF/resolve/main/gemma-1.1-2b-it-Q8_0.gguf" },
                ]},
                { "name": "Gemma 1.1 7B Instruct", "released": "2024-03", "quants": [
                    { "tag":"Q4_K_M","gb":5.3,"filename":"gemma-1.1-7b-it-Q4_K_M.gguf","url":f"{HF}/bartowski/gemma-1.1-7b-it-GGUF/resolve/main/gemma-1.1-7b-it-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":6.1,"filename":"gemma-1.1-7b-it-Q5_K_M.gguf","url":f"{HF}/bartowski/gemma-1.1-7b-it-GGUF/resolve/main/gemma-1.1-7b-it-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":7.0,"filename":"gemma-1.1-7b-it-Q6_K.gguf","url":f"{HF}/bartowski/gemma-1.1-7b-it-GGUF/resolve/main/gemma-1.1-7b-it-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":9.1,"filename":"gemma-1.1-7b-it-Q8_0.gguf","url":f"{HF}/bartowski/gemma-1.1-7b-it-GGUF/resolve/main/gemma-1.1-7b-it-Q8_0.gguf" },
                ]},
                { "name": "Gemma 2 27B Base", "base": True, "released": "2024-06", "quants": [
                    { "tag":"Q4_K_M","gb":16.6,"filename":"gemma-2-27b.Q4_K_M.gguf","url":f"{HF}/mradermacher/gemma-2-27b-GGUF/resolve/main/gemma-2-27b.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":19.4,"filename":"gemma-2-27b.Q5_K_M.gguf","url":f"{HF}/mradermacher/gemma-2-27b-GGUF/resolve/main/gemma-2-27b.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":22.3,"filename":"gemma-2-27b.Q6_K.gguf","url":f"{HF}/mradermacher/gemma-2-27b-GGUF/resolve/main/gemma-2-27b.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":28.9,"filename":"gemma-2-27b.Q8_0.gguf","url":f"{HF}/mradermacher/gemma-2-27b-GGUF/resolve/main/gemma-2-27b.Q8_0.gguf" },
                ]},
                { "name": "Gemma 2 27B Instruct", "released": "2024-06", "quants": [
                    { "tag":"Q4_K_M","gb":16.6,"filename":"gemma-2-27b-it-Q4_K_M.gguf","url":f"{HF}/bartowski/gemma-2-27b-it-GGUF/resolve/main/gemma-2-27b-it-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":19.4,"filename":"gemma-2-27b-it-Q5_K_M.gguf","url":f"{HF}/bartowski/gemma-2-27b-it-GGUF/resolve/main/gemma-2-27b-it-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":22.3,"filename":"gemma-2-27b-it-Q6_K.gguf","url":f"{HF}/bartowski/gemma-2-27b-it-GGUF/resolve/main/gemma-2-27b-it-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":28.9,"filename":"gemma-2-27b-it-Q8_0.gguf","url":f"{HF}/bartowski/gemma-2-27b-it-GGUF/resolve/main/gemma-2-27b-it-Q8_0.gguf" },
                ]},
                { "name": "Gemma 2 2B Base", "base": True, "released": "2024-07", "quants": [
                    { "tag":"Q4_K_M","gb":1.7,"filename":"gemma-2-2b.Q4_K_M.gguf","url":f"{HF}/QuantFactory/gemma-2-2b-GGUF/resolve/main/gemma-2-2b.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":1.9,"filename":"gemma-2-2b.Q5_K_M.gguf","url":f"{HF}/QuantFactory/gemma-2-2b-GGUF/resolve/main/gemma-2-2b.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":2.2,"filename":"gemma-2-2b.Q6_K.gguf","url":f"{HF}/QuantFactory/gemma-2-2b-GGUF/resolve/main/gemma-2-2b.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":2.8,"filename":"gemma-2-2b.Q8_0.gguf","url":f"{HF}/QuantFactory/gemma-2-2b-GGUF/resolve/main/gemma-2-2b.Q8_0.gguf" },
                ]},
                { "name": "Gemma 2 2B Instruct", "released": "2024-07", "quants": [
                    { "tag":"Q4_K_M","gb":1.7,"filename":"gemma-2-2b-it-Q4_K_M.gguf","url":f"{HF}/bartowski/gemma-2-2b-it-GGUF/resolve/main/gemma-2-2b-it-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":1.9,"filename":"gemma-2-2b-it-Q5_K_M.gguf","url":f"{HF}/bartowski/gemma-2-2b-it-GGUF/resolve/main/gemma-2-2b-it-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":2.2,"filename":"gemma-2-2b-it-Q6_K.gguf","url":f"{HF}/bartowski/gemma-2-2b-it-GGUF/resolve/main/gemma-2-2b-it-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":2.8,"filename":"gemma-2-2b-it-Q8_0.gguf","url":f"{HF}/bartowski/gemma-2-2b-it-GGUF/resolve/main/gemma-2-2b-it-Q8_0.gguf" },
                ]},
                { "name": "Gemma 2 9B Base", "base": True, "released": "2024-06", "quants": [
                    { "tag":"Q4_K_M","gb":5.8,"filename":"gemma-2-9b.Q4_K_M.gguf","url":f"{HF}/mradermacher/gemma-2-9b-GGUF/resolve/main/gemma-2-9b.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":6.6,"filename":"gemma-2-9b.Q5_K_M.gguf","url":f"{HF}/mradermacher/gemma-2-9b-GGUF/resolve/main/gemma-2-9b.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":7.6,"filename":"gemma-2-9b.Q6_K.gguf","url":f"{HF}/mradermacher/gemma-2-9b-GGUF/resolve/main/gemma-2-9b.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":9.8,"filename":"gemma-2-9b.Q8_0.gguf","url":f"{HF}/mradermacher/gemma-2-9b-GGUF/resolve/main/gemma-2-9b.Q8_0.gguf" },
                ]},
                { "name": "Gemma 2 9B Instruct", "released": "2024-06", "quants": [
                    { "tag":"Q4_K_M","gb":5.8,"filename":"gemma-2-9b-it-Q4_K_M.gguf","url":f"{HF}/bartowski/gemma-2-9b-it-GGUF/resolve/main/gemma-2-9b-it-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":6.6,"filename":"gemma-2-9b-it-Q5_K_M.gguf","url":f"{HF}/bartowski/gemma-2-9b-it-GGUF/resolve/main/gemma-2-9b-it-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":7.6,"filename":"gemma-2-9b-it-Q6_K.gguf","url":f"{HF}/bartowski/gemma-2-9b-it-GGUF/resolve/main/gemma-2-9b-it-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":9.8,"filename":"gemma-2-9b-it-Q8_0.gguf","url":f"{HF}/bartowski/gemma-2-9b-it-GGUF/resolve/main/gemma-2-9b-it-Q8_0.gguf" },
                ]},
                { "name": "Gemma 1 2B Base", "base": True, "released": "2024-02", "quants": [
                    { "tag":"Q4_K_M","gb":1.6,"filename":"gemma-2b.Q4_K_M.gguf","url":f"{HF}/MaziyarPanahi/gemma-2b-GGUF/resolve/main/gemma-2b.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":1.8,"filename":"gemma-2b.Q5_K_M.gguf","url":f"{HF}/MaziyarPanahi/gemma-2b-GGUF/resolve/main/gemma-2b.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":2.1,"filename":"gemma-2b.Q6_K.gguf","url":f"{HF}/MaziyarPanahi/gemma-2b-GGUF/resolve/main/gemma-2b.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":2.7,"filename":"gemma-2b.Q8_0.gguf","url":f"{HF}/MaziyarPanahi/gemma-2b-GGUF/resolve/main/gemma-2b.Q8_0.gguf" },
                ]},
                { "name": "Gemma 1 2B Instruct", "released": "2024-02", "quants": [
                    { "tag":"Q4_K_M","gb":1.6,"filename":"gemma-2b-it.Q4_K_M.gguf","url":f"{HF}/MaziyarPanahi/gemma-2b-it-GGUF/resolve/main/gemma-2b-it.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":1.8,"filename":"gemma-2b-it.Q5_K_M.gguf","url":f"{HF}/MaziyarPanahi/gemma-2b-it-GGUF/resolve/main/gemma-2b-it.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":2.1,"filename":"gemma-2b-it.Q6_K.gguf","url":f"{HF}/MaziyarPanahi/gemma-2b-it-GGUF/resolve/main/gemma-2b-it.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":2.7,"filename":"gemma-2b-it.Q8_0.gguf","url":f"{HF}/MaziyarPanahi/gemma-2b-it-GGUF/resolve/main/gemma-2b-it.Q8_0.gguf" },
                ]},
                { "name": "Gemma 3 12B Instruct", "released": "2025-03", "vision": {"filename":"mmproj-google_gemma-3-12b-it-bf16.gguf","gb":0.85,"url":f"{HF}/bartowski/google_gemma-3-12b-it-GGUF/resolve/main/mmproj-google_gemma-3-12b-it-bf16.gguf"}, "quants": [
                    { "tag":"Q4_K_M","gb":7.3,"filename":"google_gemma-3-12b-it-Q4_K_M.gguf","url":f"{HF}/bartowski/google_gemma-3-12b-it-GGUF/resolve/main/google_gemma-3-12b-it-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":8.4,"filename":"google_gemma-3-12b-it-Q5_K_M.gguf","url":f"{HF}/bartowski/google_gemma-3-12b-it-GGUF/resolve/main/google_gemma-3-12b-it-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":9.7,"filename":"google_gemma-3-12b-it-Q6_K.gguf","url":f"{HF}/bartowski/google_gemma-3-12b-it-GGUF/resolve/main/google_gemma-3-12b-it-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":12.5,"filename":"google_gemma-3-12b-it-Q8_0.gguf","url":f"{HF}/bartowski/google_gemma-3-12b-it-GGUF/resolve/main/google_gemma-3-12b-it-Q8_0.gguf" },
                ]},
                { "name": "Gemma 3 12B Base", "base": True, "released": "2025-03", "quants": [
                    { "tag":"Q4_K_M","gb":7.3,"filename":"gemma-3-12b-pt.Q4_K_M.gguf","url":f"{HF}/mradermacher/gemma-3-12b-pt-GGUF/resolve/main/gemma-3-12b-pt.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":8.4,"filename":"gemma-3-12b-pt.Q5_K_M.gguf","url":f"{HF}/mradermacher/gemma-3-12b-pt-GGUF/resolve/main/gemma-3-12b-pt.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":9.7,"filename":"gemma-3-12b-pt.Q6_K.gguf","url":f"{HF}/mradermacher/gemma-3-12b-pt-GGUF/resolve/main/gemma-3-12b-pt.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":12.5,"filename":"gemma-3-12b-pt.Q8_0.gguf","url":f"{HF}/mradermacher/gemma-3-12b-pt-GGUF/resolve/main/gemma-3-12b-pt.Q8_0.gguf" },
                ]},
                { "name": "Gemma 3 1B Instruct", "released": "2025-03", "quants": [
                    { "tag":"Q4_K_M","gb":0.8,"filename":"google_gemma-3-1b-it-Q4_K_M.gguf","url":f"{HF}/bartowski/google_gemma-3-1b-it-GGUF/resolve/main/google_gemma-3-1b-it-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":0.9,"filename":"google_gemma-3-1b-it-Q5_K_M.gguf","url":f"{HF}/bartowski/google_gemma-3-1b-it-GGUF/resolve/main/google_gemma-3-1b-it-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":1.0,"filename":"google_gemma-3-1b-it-Q6_K.gguf","url":f"{HF}/bartowski/google_gemma-3-1b-it-GGUF/resolve/main/google_gemma-3-1b-it-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":1.1,"filename":"google_gemma-3-1b-it-Q8_0.gguf","url":f"{HF}/bartowski/google_gemma-3-1b-it-GGUF/resolve/main/google_gemma-3-1b-it-Q8_0.gguf" },
                ]},
                { "name": "Gemma 3 1B Base", "base": True, "released": "2025-02", "quants": [
                    { "tag":"Q4_K_M","gb":0.8,"filename":"gemma-3-1b-pt.Q4_K_M.gguf","url":f"{HF}/mradermacher/gemma-3-1b-pt-GGUF/resolve/main/gemma-3-1b-pt.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":0.9,"filename":"gemma-3-1b-pt.Q5_K_M.gguf","url":f"{HF}/mradermacher/gemma-3-1b-pt-GGUF/resolve/main/gemma-3-1b-pt.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":1.0,"filename":"gemma-3-1b-pt.Q6_K.gguf","url":f"{HF}/mradermacher/gemma-3-1b-pt-GGUF/resolve/main/gemma-3-1b-pt.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":1.1,"filename":"gemma-3-1b-pt.Q8_0.gguf","url":f"{HF}/mradermacher/gemma-3-1b-pt-GGUF/resolve/main/gemma-3-1b-pt.Q8_0.gguf" },
                ]},
                { "name": "Gemma 3 270M Base", "base": True, "released": "2025-08", "quants": [
                    { "tag":"Q8_0",  "gb":0.3,"filename":"gemma-3-270m-Q8_0.gguf","url":f"{HF}/ggml-org/gemma-3-270m-GGUF/resolve/main/gemma-3-270m-Q8_0.gguf" },
                ]},
                { "name": "Gemma 3 270M Instruct", "released": "2025-07", "quants": [
                    { "tag":"Q4_K_M","gb":0.3,"filename":"google_gemma-3-270m-it-Q4_K_M.gguf","url":f"{HF}/bartowski/google_gemma-3-270m-it-GGUF/resolve/main/google_gemma-3-270m-it-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":0.3,"filename":"google_gemma-3-270m-it-Q5_K_M.gguf","url":f"{HF}/bartowski/google_gemma-3-270m-it-GGUF/resolve/main/google_gemma-3-270m-it-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":0.3,"filename":"google_gemma-3-270m-it-Q6_K.gguf","url":f"{HF}/bartowski/google_gemma-3-270m-it-GGUF/resolve/main/google_gemma-3-270m-it-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":0.3,"filename":"google_gemma-3-270m-it-Q8_0.gguf","url":f"{HF}/bartowski/google_gemma-3-270m-it-GGUF/resolve/main/google_gemma-3-270m-it-Q8_0.gguf" },
                ]},
                { "name": "Gemma 3 27B Instruct", "released": "2025-03", "vision": {"filename":"mmproj-google_gemma-3-27b-it-bf16.gguf","gb":0.86,"url":f"{HF}/bartowski/google_gemma-3-27b-it-GGUF/resolve/main/mmproj-google_gemma-3-27b-it-bf16.gguf"}, "quants": [
                    { "tag":"Q4_K_M","gb":16.5,"filename":"google_gemma-3-27b-it-Q4_K_M.gguf","url":f"{HF}/bartowski/google_gemma-3-27b-it-GGUF/resolve/main/google_gemma-3-27b-it-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":19.3,"filename":"google_gemma-3-27b-it-Q5_K_M.gguf","url":f"{HF}/bartowski/google_gemma-3-27b-it-GGUF/resolve/main/google_gemma-3-27b-it-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":22.2,"filename":"google_gemma-3-27b-it-Q6_K.gguf","url":f"{HF}/bartowski/google_gemma-3-27b-it-GGUF/resolve/main/google_gemma-3-27b-it-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":28.7,"filename":"google_gemma-3-27b-it-Q8_0.gguf","url":f"{HF}/bartowski/google_gemma-3-27b-it-GGUF/resolve/main/google_gemma-3-27b-it-Q8_0.gguf" },
                ]},
                { "name": "Gemma 3 27B Base", "base": True, "released": "2025-03", "quants": [
                    { "tag":"Q4_K_M","gb":16.5,"filename":"gemma-3-27b-pt.Q4_K_M.gguf","url":f"{HF}/mradermacher/gemma-3-27b-pt-GGUF/resolve/main/gemma-3-27b-pt.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":19.3,"filename":"gemma-3-27b-pt.Q5_K_M.gguf","url":f"{HF}/mradermacher/gemma-3-27b-pt-GGUF/resolve/main/gemma-3-27b-pt.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":22.2,"filename":"gemma-3-27b-pt.Q6_K.gguf","url":f"{HF}/mradermacher/gemma-3-27b-pt-GGUF/resolve/main/gemma-3-27b-pt.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":28.7,"filename":"gemma-3-27b-pt.Q8_0.gguf","url":f"{HF}/mradermacher/gemma-3-27b-pt-GGUF/resolve/main/gemma-3-27b-pt.Q8_0.gguf" },
                ]},
                { "name": "Gemma 3 4B Instruct", "released": "2025-02", "vision": {"filename":"mmproj-google_gemma-3-4b-it-bf16.gguf","gb":0.85,"url":f"{HF}/bartowski/google_gemma-3-4b-it-GGUF/resolve/main/mmproj-google_gemma-3-4b-it-bf16.gguf"}, "quants": [
                    { "tag":"Q4_K_M","gb":2.5,"filename":"google_gemma-3-4b-it-Q4_K_M.gguf","url":f"{HF}/bartowski/google_gemma-3-4b-it-GGUF/resolve/main/google_gemma-3-4b-it-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":2.8,"filename":"google_gemma-3-4b-it-Q5_K_M.gguf","url":f"{HF}/bartowski/google_gemma-3-4b-it-GGUF/resolve/main/google_gemma-3-4b-it-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":3.2,"filename":"google_gemma-3-4b-it-Q6_K.gguf","url":f"{HF}/bartowski/google_gemma-3-4b-it-GGUF/resolve/main/google_gemma-3-4b-it-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":4.1,"filename":"google_gemma-3-4b-it-Q8_0.gguf","url":f"{HF}/bartowski/google_gemma-3-4b-it-GGUF/resolve/main/google_gemma-3-4b-it-Q8_0.gguf" },
                ]},
                { "name": "Gemma 3 4B Base", "base": True, "released": "2025-02", "quants": [
                    { "tag":"Q4_K_M","gb":2.5,"filename":"gemma-3-4b-pt.Q4_K_M.gguf","url":f"{HF}/mradermacher/gemma-3-4b-pt-GGUF/resolve/main/gemma-3-4b-pt.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":2.8,"filename":"gemma-3-4b-pt.Q5_K_M.gguf","url":f"{HF}/mradermacher/gemma-3-4b-pt-GGUF/resolve/main/gemma-3-4b-pt.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":3.2,"filename":"gemma-3-4b-pt.Q6_K.gguf","url":f"{HF}/mradermacher/gemma-3-4b-pt-GGUF/resolve/main/gemma-3-4b-pt.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":4.1,"filename":"gemma-3-4b-pt.Q8_0.gguf","url":f"{HF}/mradermacher/gemma-3-4b-pt-GGUF/resolve/main/gemma-3-4b-pt.Q8_0.gguf" },
                ]},
                { "name": "Gemma 3n E2B Base", "base": True, "released": "2025-06", "quants": [
                    { "tag":"Q4_K_M","gb":2.8,"filename":"gemma-3n-E2B.Q4_K_M.gguf","url":f"{HF}/mradermacher/gemma-3n-E2B-GGUF/resolve/main/gemma-3n-E2B.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":3.2,"filename":"gemma-3n-E2B.Q5_K_M.gguf","url":f"{HF}/mradermacher/gemma-3n-E2B-GGUF/resolve/main/gemma-3n-E2B.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":3.7,"filename":"gemma-3n-E2B.Q6_K.gguf","url":f"{HF}/mradermacher/gemma-3n-E2B-GGUF/resolve/main/gemma-3n-E2B.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":4.8,"filename":"gemma-3n-E2B.Q8_0.gguf","url":f"{HF}/mradermacher/gemma-3n-E2B-GGUF/resolve/main/gemma-3n-E2B.Q8_0.gguf" },
                ]},
                { "name": "Gemma 3n E2B Instruct", "released": "2025-06", "quants": [
                    { "tag":"Q4_K_M","gb":2.8,"filename":"google_gemma-3n-E2B-it-Q4_K_M.gguf","url":f"{HF}/bartowski/google_gemma-3n-E2B-it-GGUF/resolve/main/google_gemma-3n-E2B-it-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":3.2,"filename":"google_gemma-3n-E2B-it-Q5_K_M.gguf","url":f"{HF}/bartowski/google_gemma-3n-E2B-it-GGUF/resolve/main/google_gemma-3n-E2B-it-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":3.7,"filename":"google_gemma-3n-E2B-it-Q6_K.gguf","url":f"{HF}/bartowski/google_gemma-3n-E2B-it-GGUF/resolve/main/google_gemma-3n-E2B-it-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":4.8,"filename":"google_gemma-3n-E2B-it-Q8_0.gguf","url":f"{HF}/bartowski/google_gemma-3n-E2B-it-GGUF/resolve/main/google_gemma-3n-E2B-it-Q8_0.gguf" },
                ]},
                { "name": "Gemma 3n E4B Base", "base": True, "released": "2025-06", "quants": [
                    { "tag":"Q4_K_M","gb":4.2,"filename":"gemma-3n-E4B.Q4_K_M.gguf","url":f"{HF}/mradermacher/gemma-3n-E4B-GGUF/resolve/main/gemma-3n-E4B.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":4.9,"filename":"gemma-3n-E4B.Q5_K_M.gguf","url":f"{HF}/mradermacher/gemma-3n-E4B-GGUF/resolve/main/gemma-3n-E4B.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":5.7,"filename":"gemma-3n-E4B.Q6_K.gguf","url":f"{HF}/mradermacher/gemma-3n-E4B-GGUF/resolve/main/gemma-3n-E4B.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":7.4,"filename":"gemma-3n-E4B.Q8_0.gguf","url":f"{HF}/mradermacher/gemma-3n-E4B-GGUF/resolve/main/gemma-3n-E4B.Q8_0.gguf" },
                ]},
                { "name": "Gemma 3n E4B Instruct", "released": "2025-06", "quants": [
                    { "tag":"Q4_K_M","gb":4.2,"filename":"google_gemma-3n-E4B-it-Q4_K_M.gguf","url":f"{HF}/bartowski/google_gemma-3n-E4B-it-GGUF/resolve/main/google_gemma-3n-E4B-it-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":4.9,"filename":"google_gemma-3n-E4B-it-Q5_K_M.gguf","url":f"{HF}/bartowski/google_gemma-3n-E4B-it-GGUF/resolve/main/google_gemma-3n-E4B-it-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":5.7,"filename":"google_gemma-3n-E4B-it-Q6_K.gguf","url":f"{HF}/bartowski/google_gemma-3n-E4B-it-GGUF/resolve/main/google_gemma-3n-E4B-it-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":7.4,"filename":"google_gemma-3n-E4B-it-Q8_0.gguf","url":f"{HF}/bartowski/google_gemma-3n-E4B-it-GGUF/resolve/main/google_gemma-3n-E4B-it-Q8_0.gguf" },
                ]},
                { "name": "Gemma 4 12B Base", "base": True, "released": "2026-05", "quants": [
                    { "tag":"Q8_0",  "gb":12.7,"filename":"gemma-4-12B-Q8_0.gguf","url":f"{HF}/ggml-org/gemma-4-12B-GGUF/resolve/main/gemma-4-12B-Q8_0.gguf" },
                ]},
                { "name": "Gemma 4 12B Instruct", "released": "2026-05", "vision": {"filename":"mmproj-gemma-4-12B-it-f16.gguf","gb":0.12,"url":f"{HF}/bartowski/gemma-4-12B-it-GGUF/resolve/main/mmproj-gemma-4-12B-it-f16.gguf"}, "quants": [
                    { "tag":"Q4_K_M","gb":7.7,"filename":"gemma-4-12B-it-Q4_K_M.gguf","url":f"{HF}/bartowski/gemma-4-12B-it-GGUF/resolve/main/gemma-4-12B-it-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":8.8,"filename":"gemma-4-12B-it-Q5_K_M.gguf","url":f"{HF}/bartowski/gemma-4-12B-it-GGUF/resolve/main/gemma-4-12B-it-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":10.2,"filename":"gemma-4-12B-it-Q6_K.gguf","url":f"{HF}/bartowski/gemma-4-12B-it-GGUF/resolve/main/gemma-4-12B-it-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":12.7,"filename":"gemma-4-12B-it-Q8_0.gguf","url":f"{HF}/bartowski/gemma-4-12B-it-GGUF/resolve/main/gemma-4-12B-it-Q8_0.gguf" },
                ]},
                { "name": "Gemma 4 26B A4B (MoE) Base", "base": True, "released": "2026-03", "quants": [
                    { "tag":"Q8_0",  "gb":26.9,"filename":"gemma-4-26B-A4B-Q8_0.gguf","url":f"{HF}/ggml-org/gemma-4-26B-A4B-GGUF/resolve/main/gemma-4-26B-A4B-Q8_0.gguf" },
                ]},
                { "name": "Gemma 4 26B A4B Instruct (MoE)", "released": "2026-03", "vision": {"filename":"mmproj-google_gemma-4-26B-A4B-it-f16.gguf","gb":1.19,"url":f"{HF}/bartowski/google_gemma-4-26B-A4B-it-GGUF/resolve/main/mmproj-google_gemma-4-26B-A4B-it-f16.gguf"}, "quants": [
                    { "tag":"Q4_K_M","gb":17.0,"filename":"google_gemma-4-26B-A4B-it-Q4_K_M.gguf","url":f"{HF}/bartowski/google_gemma-4-26B-A4B-it-GGUF/resolve/main/google_gemma-4-26B-A4B-it-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":19.3,"filename":"google_gemma-4-26B-A4B-it-Q5_K_M.gguf","url":f"{HF}/bartowski/google_gemma-4-26B-A4B-it-GGUF/resolve/main/google_gemma-4-26B-A4B-it-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":22.9,"filename":"google_gemma-4-26B-A4B-it-Q6_K.gguf","url":f"{HF}/bartowski/google_gemma-4-26B-A4B-it-GGUF/resolve/main/google_gemma-4-26B-A4B-it-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":26.9,"filename":"google_gemma-4-26B-A4B-it-Q8_0.gguf","url":f"{HF}/bartowski/google_gemma-4-26B-A4B-it-GGUF/resolve/main/google_gemma-4-26B-A4B-it-Q8_0.gguf" },
                ]},
                { "name": "Gemma 4 31B Base", "base": True, "released": "2026-03", "quants": [
                    { "tag":"Q8_0",  "gb":32.6,"filename":"gemma-4-31B-Q8_0.gguf","url":f"{HF}/ggml-org/gemma-4-31B-GGUF/resolve/main/gemma-4-31B-Q8_0.gguf" },
                ]},
                { "name": "Gemma 4 31B Instruct", "released": "2026-03", "vision": {"filename":"mmproj-google_gemma-4-31B-it-f16.gguf","gb":1.20,"url":f"{HF}/bartowski/google_gemma-4-31B-it-GGUF/resolve/main/mmproj-google_gemma-4-31B-it-f16.gguf"}, "quants": [
                    { "tag":"Q4_K_M","gb":19.6,"filename":"google_gemma-4-31B-it-Q4_K_M.gguf","url":f"{HF}/bartowski/google_gemma-4-31B-it-GGUF/resolve/main/google_gemma-4-31B-it-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":22.6,"filename":"google_gemma-4-31B-it-Q5_K_M.gguf","url":f"{HF}/bartowski/google_gemma-4-31B-it-GGUF/resolve/main/google_gemma-4-31B-it-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":26.7,"filename":"google_gemma-4-31B-it-Q6_K.gguf","url":f"{HF}/bartowski/google_gemma-4-31B-it-GGUF/resolve/main/google_gemma-4-31B-it-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":32.6,"filename":"google_gemma-4-31B-it-Q8_0.gguf","url":f"{HF}/bartowski/google_gemma-4-31B-it-GGUF/resolve/main/google_gemma-4-31B-it-Q8_0.gguf" },
                ]},
                { "name": "Gemma 4 E2B Base", "base": True, "released": "2026-03", "quants": [
                    { "tag":"Q8_0",  "gb":5.0,"filename":"gemma-4-E2B-Q8_0.gguf","url":f"{HF}/ggml-org/gemma-4-E2B-GGUF/resolve/main/gemma-4-E2B-Q8_0.gguf" },
                ]},
                { "name": "Gemma 4 E2B Instruct", "released": "2026-03", "vision": {"filename":"mmproj-google_gemma-4-E2B-it-f16.gguf","gb":0.99,"url":f"{HF}/bartowski/google_gemma-4-E2B-it-GGUF/resolve/main/mmproj-google_gemma-4-E2B-it-f16.gguf"}, "quants": [
                    { "tag":"Q4_K_M","gb":3.5,"filename":"google_gemma-4-E2B-it-Q4_K_M.gguf","url":f"{HF}/bartowski/google_gemma-4-E2B-it-GGUF/resolve/main/google_gemma-4-E2B-it-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":3.7,"filename":"google_gemma-4-E2B-it-Q5_K_M.gguf","url":f"{HF}/bartowski/google_gemma-4-E2B-it-GGUF/resolve/main/google_gemma-4-E2B-it-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":3.9,"filename":"google_gemma-4-E2B-it-Q6_K.gguf","url":f"{HF}/bartowski/google_gemma-4-E2B-it-GGUF/resolve/main/google_gemma-4-E2B-it-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":5.0,"filename":"google_gemma-4-E2B-it-Q8_0.gguf","url":f"{HF}/bartowski/google_gemma-4-E2B-it-GGUF/resolve/main/google_gemma-4-E2B-it-Q8_0.gguf" },
                ]},
                { "name": "Gemma 4 E4B Base", "base": True, "released": "2026-03", "quants": [
                    { "tag":"Q8_0",  "gb":8.0,"filename":"gemma-4-E4B-Q8_0.gguf","url":f"{HF}/ggml-org/gemma-4-E4B-GGUF/resolve/main/gemma-4-E4B-Q8_0.gguf" },
                ]},
                { "name": "Gemma 4 E4B Instruct", "released": "2026-03", "vision": {"filename":"mmproj-google_gemma-4-E4B-it-f16.gguf","gb":0.99,"url":f"{HF}/bartowski/google_gemma-4-E4B-it-GGUF/resolve/main/mmproj-google_gemma-4-E4B-it-f16.gguf"}, "quants": [
                    { "tag":"Q4_K_M","gb":5.4,"filename":"google_gemma-4-E4B-it-Q4_K_M.gguf","url":f"{HF}/bartowski/google_gemma-4-E4B-it-GGUF/resolve/main/google_gemma-4-E4B-it-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":5.8,"filename":"google_gemma-4-E4B-it-Q5_K_M.gguf","url":f"{HF}/bartowski/google_gemma-4-E4B-it-GGUF/resolve/main/google_gemma-4-E4B-it-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":6.3,"filename":"google_gemma-4-E4B-it-Q6_K.gguf","url":f"{HF}/bartowski/google_gemma-4-E4B-it-GGUF/resolve/main/google_gemma-4-E4B-it-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":8.0,"filename":"google_gemma-4-E4B-it-Q8_0.gguf","url":f"{HF}/bartowski/google_gemma-4-E4B-it-GGUF/resolve/main/google_gemma-4-E4B-it-Q8_0.gguf" },
                ]},
                { "name": "Gemma 1 7B Base", "base": True, "released": "2024-02", "quants": [
                    { "tag":"Q4_K_M","gb":5.3,"filename":"gemma-7b.Q4_K_M.gguf","url":f"{HF}/MaziyarPanahi/gemma-7b-GGUF/resolve/main/gemma-7b.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":6.1,"filename":"gemma-7b.Q5_K_M.gguf","url":f"{HF}/MaziyarPanahi/gemma-7b-GGUF/resolve/main/gemma-7b.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":7.0,"filename":"gemma-7b.Q6_K.gguf","url":f"{HF}/MaziyarPanahi/gemma-7b-GGUF/resolve/main/gemma-7b.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":9.1,"filename":"gemma-7b.Q8_0.gguf","url":f"{HF}/MaziyarPanahi/gemma-7b-GGUF/resolve/main/gemma-7b.Q8_0.gguf" },
                ]},
                { "name": "Gemma 1 7B Instruct", "released": "2024-02", "quants": [
                    { "tag":"Q4_K_M","gb":5.3,"filename":"gemma-7b-it.Q4_K_M.gguf","url":f"{HF}/MaziyarPanahi/gemma-7b-it-GGUF/resolve/main/gemma-7b-it.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":6.1,"filename":"gemma-7b-it.Q5_K_M.gguf","url":f"{HF}/MaziyarPanahi/gemma-7b-it-GGUF/resolve/main/gemma-7b-it.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":7.0,"filename":"gemma-7b-it.Q6_K.gguf","url":f"{HF}/MaziyarPanahi/gemma-7b-it-GGUF/resolve/main/gemma-7b-it.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":9.1,"filename":"gemma-7b-it.Q8_0.gguf","url":f"{HF}/MaziyarPanahi/gemma-7b-it-GGUF/resolve/main/gemma-7b-it.Q8_0.gguf" },
                ]},
            ]},
            # ── MICROSOFT ───────────────────────────────────────
            { "name": "Microsoft", "color": "#00A4EF", "letter": "φ", "logo": "brand-microsoft", "models": [
                { "name": "Phi-3 Medium 14B 128K Instruct", "released": "2024-05", "quants": [
                    { "tag":"Q4_K_M","gb":8.6,"filename":"Phi-3-medium-128k-instruct-Q4_K_M.gguf","url":f"{HF}/bartowski/Phi-3-medium-128k-instruct-GGUF/resolve/main/Phi-3-medium-128k-instruct-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":10.1,"filename":"Phi-3-medium-128k-instruct-Q5_K_M.gguf","url":f"{HF}/bartowski/Phi-3-medium-128k-instruct-GGUF/resolve/main/Phi-3-medium-128k-instruct-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":11.5,"filename":"Phi-3-medium-128k-instruct-Q6_K.gguf","url":f"{HF}/bartowski/Phi-3-medium-128k-instruct-GGUF/resolve/main/Phi-3-medium-128k-instruct-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":14.8,"filename":"Phi-3-medium-128k-instruct-Q8_0.gguf","url":f"{HF}/bartowski/Phi-3-medium-128k-instruct-GGUF/resolve/main/Phi-3-medium-128k-instruct-Q8_0.gguf" },
                ]},
                { "name": "Phi-3 Medium 14B 4K Instruct", "released": "2024-05", "quants": [
                    { "tag":"Q4_K_M","gb":8.6,"filename":"Phi-3-medium-4k-instruct-Q4_K_M.gguf","url":f"{HF}/bartowski/Phi-3-medium-4k-instruct-GGUF/resolve/main/Phi-3-medium-4k-instruct-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":10.1,"filename":"Phi-3-medium-4k-instruct-Q5_K_M.gguf","url":f"{HF}/bartowski/Phi-3-medium-4k-instruct-GGUF/resolve/main/Phi-3-medium-4k-instruct-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":11.5,"filename":"Phi-3-medium-4k-instruct-Q6_K.gguf","url":f"{HF}/bartowski/Phi-3-medium-4k-instruct-GGUF/resolve/main/Phi-3-medium-4k-instruct-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":14.8,"filename":"Phi-3-medium-4k-instruct-Q8_0.gguf","url":f"{HF}/bartowski/Phi-3-medium-4k-instruct-GGUF/resolve/main/Phi-3-medium-4k-instruct-Q8_0.gguf" },
                ]},
                { "name": "Phi-3 Mini 3.8B 128K Instruct", "released": "2024-04", "quants": [
                    { "tag":"Q4_K_M","gb":2.4,"filename":"Phi-3-mini-128k-instruct.Q4_K_M.gguf","url":f"{HF}/mradermacher/Phi-3-mini-128k-instruct-GGUF/resolve/main/Phi-3-mini-128k-instruct.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":2.8,"filename":"Phi-3-mini-128k-instruct.Q5_K_M.gguf","url":f"{HF}/mradermacher/Phi-3-mini-128k-instruct-GGUF/resolve/main/Phi-3-mini-128k-instruct.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":3.1,"filename":"Phi-3-mini-128k-instruct.Q6_K.gguf","url":f"{HF}/mradermacher/Phi-3-mini-128k-instruct-GGUF/resolve/main/Phi-3-mini-128k-instruct.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":4.1,"filename":"Phi-3-mini-128k-instruct.Q8_0.gguf","url":f"{HF}/mradermacher/Phi-3-mini-128k-instruct-GGUF/resolve/main/Phi-3-mini-128k-instruct.Q8_0.gguf" },
                ]},
                { "name": "Phi-3 Mini 3.8B 4K Instruct", "released": "2024-04", "quants": [
                    { "tag":"Q4_K_M","gb":2.4,"filename":"Phi-3-mini-4k-instruct-Q4_K_M.gguf","url":f"{HF}/bartowski/Phi-3-mini-4k-instruct-old-GGUF/resolve/main/Phi-3-mini-4k-instruct-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":2.8,"filename":"Phi-3-mini-4k-instruct-Q5_K_M.gguf","url":f"{HF}/bartowski/Phi-3-mini-4k-instruct-old-GGUF/resolve/main/Phi-3-mini-4k-instruct-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":3.1,"filename":"Phi-3-mini-4k-instruct-Q6_K.gguf","url":f"{HF}/bartowski/Phi-3-mini-4k-instruct-old-GGUF/resolve/main/Phi-3-mini-4k-instruct-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":4.1,"filename":"Phi-3-mini-4k-instruct-Q8_0.gguf","url":f"{HF}/bartowski/Phi-3-mini-4k-instruct-old-GGUF/resolve/main/Phi-3-mini-4k-instruct-Q8_0.gguf" },
                ]},
                { "name": "Phi-3.5 MoE 42B A6.6B Instruct", "released": "2024-08", "quants": [
                    { "tag":"IQ2_M", "gb":13.8,"filename":"Phi-3.5-MoE-instruct-IQ2_M.gguf","url":f"{HF}/bartowski/Phi-3.5-MoE-instruct-GGUF/resolve/main/Phi-3.5-MoE-instruct-IQ2_M.gguf" },
                    { "tag":"Q3_K_M","gb":20.0,"filename":"Phi-3.5-MoE-instruct-Q3_K_M.gguf","url":f"{HF}/bartowski/Phi-3.5-MoE-instruct-GGUF/resolve/main/Phi-3.5-MoE-instruct-Q3_K_M.gguf" },
                    { "tag":"Q4_K_M","gb":25.3,"filename":"Phi-3.5-MoE-instruct-Q4_K_M.gguf","url":f"{HF}/bartowski/Phi-3.5-MoE-instruct-GGUF/resolve/main/Phi-3.5-MoE-instruct-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":29.7,"filename":"Phi-3.5-MoE-instruct-Q5_K_M.gguf","url":f"{HF}/bartowski/Phi-3.5-MoE-instruct-GGUF/resolve/main/Phi-3.5-MoE-instruct-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":34.4,"filename":"Phi-3.5-MoE-instruct-Q6_K.gguf","url":f"{HF}/bartowski/Phi-3.5-MoE-instruct-GGUF/resolve/main/Phi-3.5-MoE-instruct-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":44.5,"filename":"Phi-3.5-MoE-instruct-Q8_0.gguf","url":f"{HF}/bartowski/Phi-3.5-MoE-instruct-GGUF/resolve/main/Phi-3.5-MoE-instruct-Q8_0.gguf" },
                ]},
                { "name": "Phi-3.5 Mini 3.8B Instruct", "released": "2024-08", "quants": [
                    { "tag":"Q4_K_M","gb":2.4,"filename":"Phi-3.5-mini-instruct-Q4_K_M.gguf","url":f"{HF}/bartowski/Phi-3.5-mini-instruct-GGUF/resolve/main/Phi-3.5-mini-instruct-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":2.8,"filename":"Phi-3.5-mini-instruct-Q5_K_M.gguf","url":f"{HF}/bartowski/Phi-3.5-mini-instruct-GGUF/resolve/main/Phi-3.5-mini-instruct-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":3.1,"filename":"Phi-3.5-mini-instruct-Q6_K.gguf","url":f"{HF}/bartowski/Phi-3.5-mini-instruct-GGUF/resolve/main/Phi-3.5-mini-instruct-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":4.1,"filename":"Phi-3.5-mini-instruct-Q8_0.gguf","url":f"{HF}/bartowski/Phi-3.5-mini-instruct-GGUF/resolve/main/Phi-3.5-mini-instruct-Q8_0.gguf" },
                ]},
                { "name": "Phi-4 Mini 3.8B Instruct", "released": "2025-02", "quants": [
                    { "tag":"Q4_K_M","gb":2.5,"filename":"microsoft_Phi-4-mini-instruct-Q4_K_M.gguf","url":f"{HF}/bartowski/microsoft_Phi-4-mini-instruct-GGUF/resolve/main/microsoft_Phi-4-mini-instruct-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":2.8,"filename":"microsoft_Phi-4-mini-instruct-Q5_K_M.gguf","url":f"{HF}/bartowski/microsoft_Phi-4-mini-instruct-GGUF/resolve/main/microsoft_Phi-4-mini-instruct-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":3.2,"filename":"microsoft_Phi-4-mini-instruct-Q6_K.gguf","url":f"{HF}/bartowski/microsoft_Phi-4-mini-instruct-GGUF/resolve/main/microsoft_Phi-4-mini-instruct-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":4.1,"filename":"microsoft_Phi-4-mini-instruct-Q8_0.gguf","url":f"{HF}/bartowski/microsoft_Phi-4-mini-instruct-GGUF/resolve/main/microsoft_Phi-4-mini-instruct-Q8_0.gguf" },
                ]},
                { "name": "Phi-4 Mini 3.8B Reasoning", "reason": True, "released": "2025-04", "quants": [
                    { "tag":"Q4_K_M","gb":2.5,"filename":"microsoft_Phi-4-mini-reasoning-Q4_K_M.gguf","url":f"{HF}/bartowski/microsoft_Phi-4-mini-reasoning-GGUF/resolve/main/microsoft_Phi-4-mini-reasoning-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":2.8,"filename":"microsoft_Phi-4-mini-reasoning-Q5_K_M.gguf","url":f"{HF}/bartowski/microsoft_Phi-4-mini-reasoning-GGUF/resolve/main/microsoft_Phi-4-mini-reasoning-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":3.2,"filename":"microsoft_Phi-4-mini-reasoning-Q6_K.gguf","url":f"{HF}/bartowski/microsoft_Phi-4-mini-reasoning-GGUF/resolve/main/microsoft_Phi-4-mini-reasoning-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":4.1,"filename":"microsoft_Phi-4-mini-reasoning-Q8_0.gguf","url":f"{HF}/bartowski/microsoft_Phi-4-mini-reasoning-GGUF/resolve/main/microsoft_Phi-4-mini-reasoning-Q8_0.gguf" },
                ]},
                { "name": "Phi-4 14B Reasoning", "reason": True, "released": "2025-04", "quants": [
                    { "tag":"Q4_K_M","gb":9.1,"filename":"microsoft_Phi-4-reasoning-Q4_K_M.gguf","url":f"{HF}/bartowski/microsoft_Phi-4-reasoning-GGUF/resolve/main/microsoft_Phi-4-reasoning-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":10.6,"filename":"microsoft_Phi-4-reasoning-Q5_K_M.gguf","url":f"{HF}/bartowski/microsoft_Phi-4-reasoning-GGUF/resolve/main/microsoft_Phi-4-reasoning-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":12.0,"filename":"microsoft_Phi-4-reasoning-Q6_K.gguf","url":f"{HF}/bartowski/microsoft_Phi-4-reasoning-GGUF/resolve/main/microsoft_Phi-4-reasoning-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":15.6,"filename":"microsoft_Phi-4-reasoning-Q8_0.gguf","url":f"{HF}/bartowski/microsoft_Phi-4-reasoning-GGUF/resolve/main/microsoft_Phi-4-reasoning-Q8_0.gguf" },
                ]},
                { "name": "Phi-4 14B Reasoning Plus", "reason": True, "released": "2025-04", "quants": [
                    { "tag":"Q4_K_M","gb":9.1,"filename":"microsoft_Phi-4-reasoning-plus-Q4_K_M.gguf","url":f"{HF}/bartowski/microsoft_Phi-4-reasoning-plus-GGUF/resolve/main/microsoft_Phi-4-reasoning-plus-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":10.6,"filename":"microsoft_Phi-4-reasoning-plus-Q5_K_M.gguf","url":f"{HF}/bartowski/microsoft_Phi-4-reasoning-plus-GGUF/resolve/main/microsoft_Phi-4-reasoning-plus-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":12.0,"filename":"microsoft_Phi-4-reasoning-plus-Q6_K.gguf","url":f"{HF}/bartowski/microsoft_Phi-4-reasoning-plus-GGUF/resolve/main/microsoft_Phi-4-reasoning-plus-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":15.6,"filename":"microsoft_Phi-4-reasoning-plus-Q8_0.gguf","url":f"{HF}/bartowski/microsoft_Phi-4-reasoning-plus-GGUF/resolve/main/microsoft_Phi-4-reasoning-plus-Q8_0.gguf" },
                ]},
                { "name": "Phi-2 2.7B Base", "base": True, "released": "2023-12", "quants": [
                    { "tag":"Q4_K_M","gb":1.7,"filename":"phi-2.Q4_K_M.gguf","url":f"{HF}/MaziyarPanahi/phi-2-GGUF/resolve/main/phi-2.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":2.0,"filename":"phi-2.Q5_K_M.gguf","url":f"{HF}/MaziyarPanahi/phi-2-GGUF/resolve/main/phi-2.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":2.3,"filename":"phi-2.Q6_K.gguf","url":f"{HF}/MaziyarPanahi/phi-2-GGUF/resolve/main/phi-2.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":3.0,"filename":"phi-2.Q8_0.gguf","url":f"{HF}/MaziyarPanahi/phi-2-GGUF/resolve/main/phi-2.Q8_0.gguf" },
                ]},
                { "name": "Phi-4 14B", "released": "2024-12", "quants": [
                    { "tag":"Q4_K_M","gb":9.1,"filename":"phi-4-Q4_K_M.gguf","url":f"{HF}/bartowski/phi-4-GGUF/resolve/main/phi-4-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":10.6,"filename":"phi-4-Q5_K_M.gguf","url":f"{HF}/bartowski/phi-4-GGUF/resolve/main/phi-4-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":12.0,"filename":"phi-4-Q6_K.gguf","url":f"{HF}/bartowski/phi-4-GGUF/resolve/main/phi-4-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":15.6,"filename":"phi-4-Q8_0.gguf","url":f"{HF}/bartowski/phi-4-GGUF/resolve/main/phi-4-Q8_0.gguf" },
                ]},
            ]},
            # ── ALIBABA (QWEN) ──────────────────────────────────
            { "name": "Alibaba (Qwen)", "color": "#8B5CF6", "letter": "Q", "logo": "brand-qwen", "models": [
                { "name": "QwQ 32B", "reason": True, "released": "2025-03", "quants": [
                    { "tag":"Q4_K_M","gb":19.9,"filename":"Qwen_QwQ-32B-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen_QwQ-32B-GGUF/resolve/main/Qwen_QwQ-32B-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":23.3,"filename":"Qwen_QwQ-32B-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen_QwQ-32B-GGUF/resolve/main/Qwen_QwQ-32B-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":26.9,"filename":"Qwen_QwQ-32B-Q6_K.gguf","url":f"{HF}/bartowski/Qwen_QwQ-32B-GGUF/resolve/main/Qwen_QwQ-32B-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":34.8,"filename":"Qwen_QwQ-32B-Q8_0.gguf","url":f"{HF}/bartowski/Qwen_QwQ-32B-GGUF/resolve/main/Qwen_QwQ-32B-Q8_0.gguf" },
                ]},
                { "name": "Qwen2 0.5B Base", "base": True, "released": "2024-05", "quants": [
                    { "tag":"Q4_K_M","gb":0.4,"filename":"Qwen2-0.5B.Q4_K_M.gguf","url":f"{HF}/mradermacher/Qwen2-0.5B-GGUF/resolve/main/Qwen2-0.5B.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":0.4,"filename":"Qwen2-0.5B.Q5_K_M.gguf","url":f"{HF}/mradermacher/Qwen2-0.5B-GGUF/resolve/main/Qwen2-0.5B.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":0.5,"filename":"Qwen2-0.5B.Q6_K.gguf","url":f"{HF}/mradermacher/Qwen2-0.5B-GGUF/resolve/main/Qwen2-0.5B.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":0.5,"filename":"Qwen2-0.5B.Q8_0.gguf","url":f"{HF}/mradermacher/Qwen2-0.5B-GGUF/resolve/main/Qwen2-0.5B.Q8_0.gguf" },
                ]},
                { "name": "Qwen2 0.5B Instruct", "released": "2024-06", "quants": [
                    { "tag":"Q4_K_M","gb":0.4,"filename":"Qwen2-0.5B-Instruct-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen2-0.5B-Instruct-GGUF/resolve/main/Qwen2-0.5B-Instruct-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":0.4,"filename":"Qwen2-0.5B-Instruct-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen2-0.5B-Instruct-GGUF/resolve/main/Qwen2-0.5B-Instruct-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":0.5,"filename":"Qwen2-0.5B-Instruct-Q6_K.gguf","url":f"{HF}/bartowski/Qwen2-0.5B-Instruct-GGUF/resolve/main/Qwen2-0.5B-Instruct-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":0.5,"filename":"Qwen2-0.5B-Instruct-Q8_0.gguf","url":f"{HF}/bartowski/Qwen2-0.5B-Instruct-GGUF/resolve/main/Qwen2-0.5B-Instruct-Q8_0.gguf" },
                ]},
                { "name": "Qwen2 1.5B Base", "base": True, "released": "2024-05", "quants": [
                    { "tag":"Q4_K_M","gb":1.0,"filename":"Qwen2-1.5B.Q4_K_M.gguf","url":f"{HF}/mradermacher/Qwen2-1.5B-GGUF/resolve/main/Qwen2-1.5B.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":1.1,"filename":"Qwen2-1.5B.Q5_K_M.gguf","url":f"{HF}/mradermacher/Qwen2-1.5B-GGUF/resolve/main/Qwen2-1.5B.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":1.3,"filename":"Qwen2-1.5B.Q6_K.gguf","url":f"{HF}/mradermacher/Qwen2-1.5B-GGUF/resolve/main/Qwen2-1.5B.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":1.6,"filename":"Qwen2-1.5B.Q8_0.gguf","url":f"{HF}/mradermacher/Qwen2-1.5B-GGUF/resolve/main/Qwen2-1.5B.Q8_0.gguf" },
                ]},
                { "name": "Qwen2 1.5B Instruct", "released": "2024-06", "quants": [
                    { "tag":"Q4_K_M","gb":1.0,"filename":"qwen2-1_5b-instruct-q4_k_m.gguf","url":f"{HF}/Qwen/Qwen2-1.5B-Instruct-GGUF/resolve/main/qwen2-1_5b-instruct-q4_k_m.gguf" },
                    { "tag":"Q5_K_M","gb":1.1,"filename":"qwen2-1_5b-instruct-q5_k_m.gguf","url":f"{HF}/Qwen/Qwen2-1.5B-Instruct-GGUF/resolve/main/qwen2-1_5b-instruct-q5_k_m.gguf" },
                    { "tag":"Q6_K",  "gb":1.3,"filename":"qwen2-1_5b-instruct-q6_k.gguf","url":f"{HF}/Qwen/Qwen2-1.5B-Instruct-GGUF/resolve/main/qwen2-1_5b-instruct-q6_k.gguf" },
                    { "tag":"Q8_0",  "gb":1.6,"filename":"qwen2-1_5b-instruct-q8_0.gguf","url":f"{HF}/Qwen/Qwen2-1.5B-Instruct-GGUF/resolve/main/qwen2-1_5b-instruct-q8_0.gguf" },
                ]},
                { "name": "Qwen2 57B A14B (MoE) Base", "base": True, "released": "2024-05", "quants": [
                    { "tag":"Q3_K_M","gb":27.5,"filename":"Qwen2-57B-A14B.Q3_K_M.gguf","url":f"{HF}/mradermacher/Qwen2-57B-A14B-GGUF/resolve/main/Qwen2-57B-A14B.Q3_K_M.gguf" },
                    { "tag":"Q4_K_M","gb":34.9,"filename":"Qwen2-57B-A14B.Q4_K_M.gguf","url":f"{HF}/mradermacher/Qwen2-57B-A14B-GGUF/resolve/main/Qwen2-57B-A14B.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":40.8,"filename":"Qwen2-57B-A14B.Q5_K_M.gguf","url":f"{HF}/mradermacher/Qwen2-57B-A14B-GGUF/resolve/main/Qwen2-57B-A14B.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":47.1,"filename":"Qwen2-57B-A14B.Q6_K.gguf","url":f"{HF}/mradermacher/Qwen2-57B-A14B-GGUF/resolve/main/Qwen2-57B-A14B.Q6_K.gguf" },
                ]},
                { "name": "Qwen2 57B A14B Instruct (MoE)", "released": "2024-06", "quants": [
                    { "tag":"Q3_K_M","gb":27.5,"filename":"qwen2-57b-a14b-instruct-q3_k_m.gguf","url":f"{HF}/Qwen/Qwen2-57B-A14B-Instruct-GGUF/resolve/main/qwen2-57b-a14b-instruct-q3_k_m.gguf" },
                    { "tag":"Q4_K_M","gb":34.9,"filename":"qwen2-57b-a14b-instruct-q4_k_m.gguf","url":f"{HF}/Qwen/Qwen2-57B-A14B-Instruct-GGUF/resolve/main/qwen2-57b-a14b-instruct-q4_k_m.gguf" },
                    { "tag":"Q5_K_M","gb":40.8,"filename":"qwen2-57b-a14b-instruct-q5_k_m.gguf","url":f"{HF}/Qwen/Qwen2-57B-A14B-Instruct-GGUF/resolve/main/qwen2-57b-a14b-instruct-q5_k_m.gguf" },
                    { "tag":"Q6_K",  "gb":47.1,"filename":"qwen2-57b-a14b-instruct-q6_k.gguf","url":f"{HF}/Qwen/Qwen2-57B-A14B-Instruct-GGUF/resolve/main/qwen2-57b-a14b-instruct-q6_k.gguf" },
                ]},
                { "name": "Qwen2 72B Base", "base": True, "released": "2024-05", "quants": [
                    { "tag":"Q3_K_M","gb":37.7,"filename":"Qwen2-72B.Q3_K_M.gguf","url":f"{HF}/mradermacher/Qwen2-72B-GGUF/resolve/main/Qwen2-72B.Q3_K_M.gguf" },
                    { "tag":"Q4_K_M","gb":47.4,"filename":"Qwen2-72B.Q4_K_M.gguf","url":f"{HF}/mradermacher/Qwen2-72B-GGUF/resolve/main/Qwen2-72B.Q4_K_M.gguf" },
                ]},
                { "name": "Qwen2 7B Base", "base": True, "released": "2024-06", "quants": [
                    { "tag":"Q4_K_M","gb":4.7,"filename":"Qwen2-7B.Q4_K_M.gguf","url":f"{HF}/mradermacher/Qwen2-7B-GGUF/resolve/main/Qwen2-7B.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":5.4,"filename":"Qwen2-7B.Q5_K_M.gguf","url":f"{HF}/mradermacher/Qwen2-7B-GGUF/resolve/main/Qwen2-7B.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":6.3,"filename":"Qwen2-7B.Q6_K.gguf","url":f"{HF}/mradermacher/Qwen2-7B-GGUF/resolve/main/Qwen2-7B.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":8.1,"filename":"Qwen2-7B.Q8_0.gguf","url":f"{HF}/mradermacher/Qwen2-7B-GGUF/resolve/main/Qwen2-7B.Q8_0.gguf" },
                ]},
                { "name": "Qwen2 7B Instruct", "released": "2024-06", "quants": [
                    { "tag":"Q4_K_M","gb":4.7,"filename":"Qwen2-7B-Instruct-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen2-7B-Instruct-GGUF/resolve/main/Qwen2-7B-Instruct-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":5.4,"filename":"Qwen2-7B-Instruct-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen2-7B-Instruct-GGUF/resolve/main/Qwen2-7B-Instruct-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":6.3,"filename":"Qwen2-7B-Instruct-Q6_K.gguf","url":f"{HF}/bartowski/Qwen2-7B-Instruct-GGUF/resolve/main/Qwen2-7B-Instruct-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":8.1,"filename":"Qwen2-7B-Instruct-Q8_0.gguf","url":f"{HF}/bartowski/Qwen2-7B-Instruct-GGUF/resolve/main/Qwen2-7B-Instruct-Q8_0.gguf" },
                ]},
                { "name": "Qwen2.5 0.5B Base", "base": True, "released": "2024-09", "quants": [
                    { "tag":"Q4_K_M","gb":0.4,"filename":"Qwen2.5-0.5B.Q4_K_M.gguf","url":f"{HF}/mradermacher/Qwen2.5-0.5B-GGUF/resolve/main/Qwen2.5-0.5B.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":0.4,"filename":"Qwen2.5-0.5B.Q5_K_M.gguf","url":f"{HF}/mradermacher/Qwen2.5-0.5B-GGUF/resolve/main/Qwen2.5-0.5B.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":0.5,"filename":"Qwen2.5-0.5B.Q6_K.gguf","url":f"{HF}/mradermacher/Qwen2.5-0.5B-GGUF/resolve/main/Qwen2.5-0.5B.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":0.5,"filename":"Qwen2.5-0.5B.Q8_0.gguf","url":f"{HF}/mradermacher/Qwen2.5-0.5B-GGUF/resolve/main/Qwen2.5-0.5B.Q8_0.gguf" },
                ]},
                { "name": "Qwen2.5 0.5B Instruct", "released": "2024-09", "quants": [
                    { "tag":"Q4_K_M","gb":0.4,"filename":"Qwen2.5-0.5B-Instruct-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/Qwen2.5-0.5B-Instruct-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":0.4,"filename":"Qwen2.5-0.5B-Instruct-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/Qwen2.5-0.5B-Instruct-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":0.5,"filename":"Qwen2.5-0.5B-Instruct-Q6_K.gguf","url":f"{HF}/bartowski/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/Qwen2.5-0.5B-Instruct-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":0.5,"filename":"Qwen2.5-0.5B-Instruct-Q8_0.gguf","url":f"{HF}/bartowski/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/Qwen2.5-0.5B-Instruct-Q8_0.gguf" },
                ]},
                { "name": "Qwen2.5 1.5B Base", "base": True, "released": "2024-09", "quants": [
                    { "tag":"Q4_K_M","gb":1.0,"filename":"Qwen2.5-1.5B.Q4_K_M.gguf","url":f"{HF}/mradermacher/Qwen2.5-1.5B-GGUF/resolve/main/Qwen2.5-1.5B.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":1.1,"filename":"Qwen2.5-1.5B.Q5_K_M.gguf","url":f"{HF}/mradermacher/Qwen2.5-1.5B-GGUF/resolve/main/Qwen2.5-1.5B.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":1.3,"filename":"Qwen2.5-1.5B.Q6_K.gguf","url":f"{HF}/mradermacher/Qwen2.5-1.5B-GGUF/resolve/main/Qwen2.5-1.5B.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":1.6,"filename":"Qwen2.5-1.5B.Q8_0.gguf","url":f"{HF}/mradermacher/Qwen2.5-1.5B-GGUF/resolve/main/Qwen2.5-1.5B.Q8_0.gguf" },
                ]},
                { "name": "Qwen2.5 1.5B Instruct", "released": "2024-09", "quants": [
                    { "tag":"Q4_K_M","gb":1.0,"filename":"Qwen2.5-1.5B-Instruct-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/Qwen2.5-1.5B-Instruct-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":1.1,"filename":"Qwen2.5-1.5B-Instruct-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/Qwen2.5-1.5B-Instruct-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":1.3,"filename":"Qwen2.5-1.5B-Instruct-Q6_K.gguf","url":f"{HF}/bartowski/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/Qwen2.5-1.5B-Instruct-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":1.6,"filename":"Qwen2.5-1.5B-Instruct-Q8_0.gguf","url":f"{HF}/bartowski/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/Qwen2.5-1.5B-Instruct-Q8_0.gguf" },
                ]},
                { "name": "Qwen2.5 14B Base", "base": True, "released": "2024-09", "quants": [
                    { "tag":"Q4_K_M","gb":9.0,"filename":"Qwen2.5-14B.Q4_K_M.gguf","url":f"{HF}/mradermacher/Qwen2.5-14B-GGUF/resolve/main/Qwen2.5-14B.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":10.5,"filename":"Qwen2.5-14B.Q5_K_M.gguf","url":f"{HF}/mradermacher/Qwen2.5-14B-GGUF/resolve/main/Qwen2.5-14B.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":12.1,"filename":"Qwen2.5-14B.Q6_K.gguf","url":f"{HF}/mradermacher/Qwen2.5-14B-GGUF/resolve/main/Qwen2.5-14B.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":15.7,"filename":"Qwen2.5-14B.Q8_0.gguf","url":f"{HF}/mradermacher/Qwen2.5-14B-GGUF/resolve/main/Qwen2.5-14B.Q8_0.gguf" },
                ]},
                { "name": "Qwen2.5 14B Instruct", "released": "2024-09", "quants": [
                    { "tag":"Q4_K_M","gb":9.0,"filename":"Qwen2.5-14B-Instruct-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-14B-Instruct-GGUF/resolve/main/Qwen2.5-14B-Instruct-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":10.5,"filename":"Qwen2.5-14B-Instruct-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-14B-Instruct-GGUF/resolve/main/Qwen2.5-14B-Instruct-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":12.1,"filename":"Qwen2.5-14B-Instruct-Q6_K.gguf","url":f"{HF}/bartowski/Qwen2.5-14B-Instruct-GGUF/resolve/main/Qwen2.5-14B-Instruct-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":15.7,"filename":"Qwen2.5-14B-Instruct-Q8_0.gguf","url":f"{HF}/bartowski/Qwen2.5-14B-Instruct-GGUF/resolve/main/Qwen2.5-14B-Instruct-Q8_0.gguf" },
                ]},
                { "name": "Qwen2.5 14B Instruct 1M", "released": "2025-01", "quants": [
                    { "tag":"Q4_K_M","gb":9.0,"filename":"Qwen2.5-14B-Instruct-1M-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-14B-Instruct-1M-GGUF/resolve/main/Qwen2.5-14B-Instruct-1M-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":10.5,"filename":"Qwen2.5-14B-Instruct-1M-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-14B-Instruct-1M-GGUF/resolve/main/Qwen2.5-14B-Instruct-1M-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":12.1,"filename":"Qwen2.5-14B-Instruct-1M-Q6_K.gguf","url":f"{HF}/bartowski/Qwen2.5-14B-Instruct-1M-GGUF/resolve/main/Qwen2.5-14B-Instruct-1M-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":15.7,"filename":"Qwen2.5-14B-Instruct-1M-Q8_0.gguf","url":f"{HF}/bartowski/Qwen2.5-14B-Instruct-1M-GGUF/resolve/main/Qwen2.5-14B-Instruct-1M-Q8_0.gguf" },
                ]},
                { "name": "Qwen2.5 32B Base", "base": True, "released": "2024-09", "quants": [
                    { "tag":"Q4_K_M","gb":19.9,"filename":"Qwen2.5-32B.Q4_K_M.gguf","url":f"{HF}/mradermacher/Qwen2.5-32B-GGUF/resolve/main/Qwen2.5-32B.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":23.3,"filename":"Qwen2.5-32B.Q5_K_M.gguf","url":f"{HF}/mradermacher/Qwen2.5-32B-GGUF/resolve/main/Qwen2.5-32B.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":26.9,"filename":"Qwen2.5-32B.Q6_K.gguf","url":f"{HF}/mradermacher/Qwen2.5-32B-GGUF/resolve/main/Qwen2.5-32B.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":34.8,"filename":"Qwen2.5-32B.Q8_0.gguf","url":f"{HF}/mradermacher/Qwen2.5-32B-GGUF/resolve/main/Qwen2.5-32B.Q8_0.gguf" },
                ]},
                { "name": "Qwen2.5 32B Instruct", "released": "2024-09", "quants": [
                    { "tag":"Q4_K_M","gb":19.9,"filename":"Qwen2.5-32B-Instruct-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-32B-Instruct-GGUF/resolve/main/Qwen2.5-32B-Instruct-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":23.3,"filename":"Qwen2.5-32B-Instruct-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-32B-Instruct-GGUF/resolve/main/Qwen2.5-32B-Instruct-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":26.9,"filename":"Qwen2.5-32B-Instruct-Q6_K.gguf","url":f"{HF}/bartowski/Qwen2.5-32B-Instruct-GGUF/resolve/main/Qwen2.5-32B-Instruct-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":34.8,"filename":"Qwen2.5-32B-Instruct-Q8_0.gguf","url":f"{HF}/bartowski/Qwen2.5-32B-Instruct-GGUF/resolve/main/Qwen2.5-32B-Instruct-Q8_0.gguf" },
                ]},
                { "name": "Qwen2.5 3B Base", "base": True, "released": "2024-09", "quants": [
                    { "tag":"Q4_K_M","gb":1.9,"filename":"Qwen2.5-3B-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-3B-GGUF/resolve/main/Qwen2.5-3B-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":2.2,"filename":"Qwen2.5-3B-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-3B-GGUF/resolve/main/Qwen2.5-3B-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":2.5,"filename":"Qwen2.5-3B-Q6_K.gguf","url":f"{HF}/bartowski/Qwen2.5-3B-GGUF/resolve/main/Qwen2.5-3B-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":3.3,"filename":"Qwen2.5-3B-Q8_0.gguf","url":f"{HF}/bartowski/Qwen2.5-3B-GGUF/resolve/main/Qwen2.5-3B-Q8_0.gguf" },
                ]},
                { "name": "Qwen2.5 3B Instruct", "released": "2024-09", "quants": [
                    { "tag":"Q4_K_M","gb":1.9,"filename":"Qwen2.5-3B-Instruct-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-3B-Instruct-GGUF/resolve/main/Qwen2.5-3B-Instruct-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":2.2,"filename":"Qwen2.5-3B-Instruct-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-3B-Instruct-GGUF/resolve/main/Qwen2.5-3B-Instruct-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":2.5,"filename":"Qwen2.5-3B-Instruct-Q6_K.gguf","url":f"{HF}/bartowski/Qwen2.5-3B-Instruct-GGUF/resolve/main/Qwen2.5-3B-Instruct-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":3.3,"filename":"Qwen2.5-3B-Instruct-Q8_0.gguf","url":f"{HF}/bartowski/Qwen2.5-3B-Instruct-GGUF/resolve/main/Qwen2.5-3B-Instruct-Q8_0.gguf" },
                ]},
                { "name": "Qwen2.5 72B Base", "base": True, "released": "2024-09", "quants": [
                    { "tag":"Q3_K_M","gb":37.7,"filename":"Qwen2.5-72B.Q3_K_M.gguf","url":f"{HF}/mradermacher/Qwen2.5-72B-GGUF/resolve/main/Qwen2.5-72B.Q3_K_M.gguf" },
                    { "tag":"Q4_K_M","gb":47.4,"filename":"Qwen2.5-72B.Q4_K_M.gguf","url":f"{HF}/mradermacher/Qwen2.5-72B-GGUF/resolve/main/Qwen2.5-72B.Q4_K_M.gguf" },
                ]},
                { "name": "Qwen2.5 72B Instruct", "released": "2024-09", "quants": [
                    { "tag":"IQ2_M", "gb":29.3,"filename":"Qwen2.5-72B-Instruct-IQ2_M.gguf","url":f"{HF}/bartowski/Qwen2.5-72B-Instruct-GGUF/resolve/main/Qwen2.5-72B-Instruct-IQ2_M.gguf" },
                    { "tag":"Q3_K_M","gb":37.7,"filename":"Qwen2.5-72B-Instruct-Q3_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-72B-Instruct-GGUF/resolve/main/Qwen2.5-72B-Instruct-Q3_K_M.gguf" },
                    { "tag":"Q4_K_M","gb":47.4,"filename":"Qwen2.5-72B-Instruct-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-72B-Instruct-GGUF/resolve/main/Qwen2.5-72B-Instruct-Q4_K_M.gguf" },
                ]},
                { "name": "Qwen2.5 7B Base", "base": True, "released": "2024-09", "quants": [
                    { "tag":"Q4_K_M","gb":4.7,"filename":"Qwen2.5-7B.Q4_K_M.gguf","url":f"{HF}/mradermacher/Qwen2.5-7B-GGUF/resolve/main/Qwen2.5-7B.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":5.4,"filename":"Qwen2.5-7B.Q5_K_M.gguf","url":f"{HF}/mradermacher/Qwen2.5-7B-GGUF/resolve/main/Qwen2.5-7B.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":6.3,"filename":"Qwen2.5-7B.Q6_K.gguf","url":f"{HF}/mradermacher/Qwen2.5-7B-GGUF/resolve/main/Qwen2.5-7B.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":8.1,"filename":"Qwen2.5-7B.Q8_0.gguf","url":f"{HF}/mradermacher/Qwen2.5-7B-GGUF/resolve/main/Qwen2.5-7B.Q8_0.gguf" },
                ]},
                { "name": "Qwen2.5 7B Instruct", "released": "2024-09", "quants": [
                    { "tag":"Q4_K_M","gb":4.7,"filename":"Qwen2.5-7B-Instruct-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-7B-Instruct-GGUF/resolve/main/Qwen2.5-7B-Instruct-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":5.4,"filename":"Qwen2.5-7B-Instruct-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-7B-Instruct-GGUF/resolve/main/Qwen2.5-7B-Instruct-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":6.3,"filename":"Qwen2.5-7B-Instruct-Q6_K.gguf","url":f"{HF}/bartowski/Qwen2.5-7B-Instruct-GGUF/resolve/main/Qwen2.5-7B-Instruct-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":8.1,"filename":"Qwen2.5-7B-Instruct-Q8_0.gguf","url":f"{HF}/bartowski/Qwen2.5-7B-Instruct-GGUF/resolve/main/Qwen2.5-7B-Instruct-Q8_0.gguf" },
                ]},
                { "name": "Qwen2.5 7B Instruct 1M", "released": "2025-01", "quants": [
                    { "tag":"Q4_K_M","gb":4.7,"filename":"Qwen2.5-7B-Instruct-1M-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-7B-Instruct-1M-GGUF/resolve/main/Qwen2.5-7B-Instruct-1M-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":5.4,"filename":"Qwen2.5-7B-Instruct-1M-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-7B-Instruct-1M-GGUF/resolve/main/Qwen2.5-7B-Instruct-1M-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":6.3,"filename":"Qwen2.5-7B-Instruct-1M-Q6_K.gguf","url":f"{HF}/bartowski/Qwen2.5-7B-Instruct-1M-GGUF/resolve/main/Qwen2.5-7B-Instruct-1M-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":8.1,"filename":"Qwen2.5-7B-Instruct-1M-Q8_0.gguf","url":f"{HF}/bartowski/Qwen2.5-7B-Instruct-1M-GGUF/resolve/main/Qwen2.5-7B-Instruct-1M-Q8_0.gguf" },
                ]},
                { "name": "Qwen2.5 Coder 0.5B Base", "base": True, "code": True, "released": "2024-11", "quants": [
                    { "tag":"Q4_K_M","gb":0.4,"filename":"Qwen2.5-Coder-0.5B-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-0.5B-GGUF/resolve/main/Qwen2.5-Coder-0.5B-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":0.4,"filename":"Qwen2.5-Coder-0.5B-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-0.5B-GGUF/resolve/main/Qwen2.5-Coder-0.5B-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":0.5,"filename":"Qwen2.5-Coder-0.5B-Q6_K.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-0.5B-GGUF/resolve/main/Qwen2.5-Coder-0.5B-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":0.5,"filename":"Qwen2.5-Coder-0.5B-Q8_0.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-0.5B-GGUF/resolve/main/Qwen2.5-Coder-0.5B-Q8_0.gguf" },
                ]},
                { "name": "Qwen2.5 Coder 0.5B Instruct", "code": True, "released": "2024-11", "quants": [
                    { "tag":"Q4_K_M","gb":0.4,"filename":"Qwen2.5-Coder-0.5B-Instruct-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-0.5B-Instruct-GGUF/resolve/main/Qwen2.5-Coder-0.5B-Instruct-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":0.4,"filename":"Qwen2.5-Coder-0.5B-Instruct-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-0.5B-Instruct-GGUF/resolve/main/Qwen2.5-Coder-0.5B-Instruct-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":0.5,"filename":"Qwen2.5-Coder-0.5B-Instruct-Q6_K.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-0.5B-Instruct-GGUF/resolve/main/Qwen2.5-Coder-0.5B-Instruct-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":0.5,"filename":"Qwen2.5-Coder-0.5B-Instruct-Q8_0.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-0.5B-Instruct-GGUF/resolve/main/Qwen2.5-Coder-0.5B-Instruct-Q8_0.gguf" },
                ]},
                { "name": "Qwen2.5 Coder 1.5B Base", "base": True, "code": True, "released": "2024-09", "quants": [
                    { "tag":"Q8_0",  "gb":1.6,"filename":"qwen2.5-coder-1.5b-q8_0.gguf","url":f"{HF}/ggml-org/Qwen2.5-Coder-1.5B-Q8_0-GGUF/resolve/main/qwen2.5-coder-1.5b-q8_0.gguf" },
                ]},
                { "name": "Qwen2.5 Coder 1.5B Instruct", "code": True, "released": "2024-09", "quants": [
                    { "tag":"Q4_K_M","gb":1.0,"filename":"Qwen2.5-Coder-1.5B-Instruct-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-1.5B-Instruct-GGUF/resolve/main/Qwen2.5-Coder-1.5B-Instruct-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":1.1,"filename":"Qwen2.5-Coder-1.5B-Instruct-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-1.5B-Instruct-GGUF/resolve/main/Qwen2.5-Coder-1.5B-Instruct-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":1.3,"filename":"Qwen2.5-Coder-1.5B-Instruct-Q6_K.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-1.5B-Instruct-GGUF/resolve/main/Qwen2.5-Coder-1.5B-Instruct-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":1.6,"filename":"Qwen2.5-Coder-1.5B-Instruct-Q8_0.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-1.5B-Instruct-GGUF/resolve/main/Qwen2.5-Coder-1.5B-Instruct-Q8_0.gguf" },
                ]},
                { "name": "Qwen2.5 Coder 14B Base", "base": True, "code": True, "released": "2024-11", "quants": [
                    { "tag":"Q4_K_M","gb":9.0,"filename":"Qwen2.5-Coder-14B-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-14B-GGUF/resolve/main/Qwen2.5-Coder-14B-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":10.5,"filename":"Qwen2.5-Coder-14B-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-14B-GGUF/resolve/main/Qwen2.5-Coder-14B-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":12.1,"filename":"Qwen2.5-Coder-14B-Q6_K.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-14B-GGUF/resolve/main/Qwen2.5-Coder-14B-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":15.7,"filename":"Qwen2.5-Coder-14B-Q8_0.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-14B-GGUF/resolve/main/Qwen2.5-Coder-14B-Q8_0.gguf" },
                ]},
                { "name": "Qwen2.5 Coder 14B Instruct", "code": True, "released": "2024-11", "quants": [
                    { "tag":"Q4_K_M","gb":9.0,"filename":"Qwen2.5-Coder-14B-Instruct-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-14B-Instruct-GGUF/resolve/main/Qwen2.5-Coder-14B-Instruct-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":10.5,"filename":"Qwen2.5-Coder-14B-Instruct-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-14B-Instruct-GGUF/resolve/main/Qwen2.5-Coder-14B-Instruct-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":12.1,"filename":"Qwen2.5-Coder-14B-Instruct-Q6_K.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-14B-Instruct-GGUF/resolve/main/Qwen2.5-Coder-14B-Instruct-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":15.7,"filename":"Qwen2.5-Coder-14B-Instruct-Q8_0.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-14B-Instruct-GGUF/resolve/main/Qwen2.5-Coder-14B-Instruct-Q8_0.gguf" },
                ]},
                { "name": "Qwen2.5 Coder 32B Base", "base": True, "code": True, "released": "2024-11", "quants": [
                    { "tag":"Q4_K_M","gb":19.9,"filename":"Qwen2.5-Coder-32B-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-32B-GGUF/resolve/main/Qwen2.5-Coder-32B-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":23.3,"filename":"Qwen2.5-Coder-32B-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-32B-GGUF/resolve/main/Qwen2.5-Coder-32B-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":26.9,"filename":"Qwen2.5-Coder-32B-Q6_K.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-32B-GGUF/resolve/main/Qwen2.5-Coder-32B-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":34.8,"filename":"Qwen2.5-Coder-32B-Q8_0.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-32B-GGUF/resolve/main/Qwen2.5-Coder-32B-Q8_0.gguf" },
                ]},
                { "name": "Qwen2.5 Coder 32B Instruct", "code": True, "released": "2024-11", "quants": [
                    { "tag":"Q4_K_M","gb":19.9,"filename":"Qwen2.5-Coder-32B-Instruct-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-32B-Instruct-GGUF/resolve/main/Qwen2.5-Coder-32B-Instruct-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":23.3,"filename":"Qwen2.5-Coder-32B-Instruct-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-32B-Instruct-GGUF/resolve/main/Qwen2.5-Coder-32B-Instruct-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":26.9,"filename":"Qwen2.5-Coder-32B-Instruct-Q6_K.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-32B-Instruct-GGUF/resolve/main/Qwen2.5-Coder-32B-Instruct-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":34.8,"filename":"Qwen2.5-Coder-32B-Instruct-Q8_0.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-32B-Instruct-GGUF/resolve/main/Qwen2.5-Coder-32B-Instruct-Q8_0.gguf" },
                ]},
                { "name": "Qwen2.5 Coder 3B Base", "base": True, "code": True, "released": "2024-11", "quants": [
                    { "tag":"Q4_K_M","gb":1.9,"filename":"Qwen2.5-Coder-3B-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-3B-GGUF/resolve/main/Qwen2.5-Coder-3B-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":2.2,"filename":"Qwen2.5-Coder-3B-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-3B-GGUF/resolve/main/Qwen2.5-Coder-3B-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":2.5,"filename":"Qwen2.5-Coder-3B-Q6_K.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-3B-GGUF/resolve/main/Qwen2.5-Coder-3B-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":3.3,"filename":"Qwen2.5-Coder-3B-Q8_0.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-3B-GGUF/resolve/main/Qwen2.5-Coder-3B-Q8_0.gguf" },
                ]},
                { "name": "Qwen2.5 Coder 3B Instruct", "code": True, "released": "2024-11", "quants": [
                    { "tag":"Q4_K_M","gb":1.9,"filename":"Qwen2.5-Coder-3B-Instruct-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-3B-Instruct-GGUF/resolve/main/Qwen2.5-Coder-3B-Instruct-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":2.2,"filename":"Qwen2.5-Coder-3B-Instruct-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-3B-Instruct-GGUF/resolve/main/Qwen2.5-Coder-3B-Instruct-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":2.5,"filename":"Qwen2.5-Coder-3B-Instruct-Q6_K.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-3B-Instruct-GGUF/resolve/main/Qwen2.5-Coder-3B-Instruct-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":3.3,"filename":"Qwen2.5-Coder-3B-Instruct-Q8_0.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-3B-Instruct-GGUF/resolve/main/Qwen2.5-Coder-3B-Instruct-Q8_0.gguf" },
                ]},
                { "name": "Qwen2.5 Coder 7B Base", "base": True, "code": True, "released": "2024-09", "quants": [
                    { "tag":"Q8_0",  "gb":8.1,"filename":"qwen2.5-coder-7b-q8_0.gguf","url":f"{HF}/ggml-org/Qwen2.5-Coder-7B-Q8_0-GGUF/resolve/main/qwen2.5-coder-7b-q8_0.gguf" },
                ]},
                { "name": "Qwen2.5 Coder 7B Instruct", "code": True, "released": "2024-09", "quants": [
                    { "tag":"Q4_K_M","gb":4.7,"filename":"Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-7B-Instruct-GGUF/resolve/main/Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":5.4,"filename":"Qwen2.5-Coder-7B-Instruct-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-7B-Instruct-GGUF/resolve/main/Qwen2.5-Coder-7B-Instruct-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":6.3,"filename":"Qwen2.5-Coder-7B-Instruct-Q6_K.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-7B-Instruct-GGUF/resolve/main/Qwen2.5-Coder-7B-Instruct-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":8.1,"filename":"Qwen2.5-Coder-7B-Instruct-Q8_0.gguf","url":f"{HF}/bartowski/Qwen2.5-Coder-7B-Instruct-GGUF/resolve/main/Qwen2.5-Coder-7B-Instruct-Q8_0.gguf" },
                ]},
                { "name": "Qwen3 0.6B", "reason": True, "released": "2025-04", "quants": [
                    { "tag":"Q4_K_M","gb":0.5,"filename":"Qwen_Qwen3-0.6B-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-0.6B-GGUF/resolve/main/Qwen_Qwen3-0.6B-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":0.6,"filename":"Qwen_Qwen3-0.6B-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-0.6B-GGUF/resolve/main/Qwen_Qwen3-0.6B-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":0.6,"filename":"Qwen_Qwen3-0.6B-Q6_K.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-0.6B-GGUF/resolve/main/Qwen_Qwen3-0.6B-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":0.8,"filename":"Qwen_Qwen3-0.6B-Q8_0.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-0.6B-GGUF/resolve/main/Qwen_Qwen3-0.6B-Q8_0.gguf" },
                ]},
                { "name": "Qwen3 0.6B Base", "base": True, "released": "2025-04", "quants": [
                    { "tag":"Q8_0",  "gb":0.6,"filename":"Qwen3-0.6B-Base-Q8_0.gguf","url":f"{HF}/ggml-org/Qwen3-0.6B-Base-GGUF/resolve/main/Qwen3-0.6B-Base-Q8_0.gguf" },
                ]},
                { "name": "Qwen3 1.7B", "reason": True, "released": "2025-04", "quants": [
                    { "tag":"Q4_K_M","gb":1.3,"filename":"Qwen_Qwen3-1.7B-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-1.7B-GGUF/resolve/main/Qwen_Qwen3-1.7B-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":1.5,"filename":"Qwen_Qwen3-1.7B-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-1.7B-GGUF/resolve/main/Qwen_Qwen3-1.7B-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":1.7,"filename":"Qwen_Qwen3-1.7B-Q6_K.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-1.7B-GGUF/resolve/main/Qwen_Qwen3-1.7B-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":2.2,"filename":"Qwen_Qwen3-1.7B-Q8_0.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-1.7B-GGUF/resolve/main/Qwen_Qwen3-1.7B-Q8_0.gguf" },
                ]},
                { "name": "Qwen3 1.7B Base", "base": True, "released": "2025-04", "quants": [
                    { "tag":"Q4_K_M","gb":1.1,"filename":"Qwen3-1.7B-Base.Q4_K_M.gguf","url":f"{HF}/mradermacher/Qwen3-1.7B-Base-GGUF/resolve/main/Qwen3-1.7B-Base.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":1.3,"filename":"Qwen3-1.7B-Base.Q5_K_M.gguf","url":f"{HF}/mradermacher/Qwen3-1.7B-Base-GGUF/resolve/main/Qwen3-1.7B-Base.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":1.4,"filename":"Qwen3-1.7B-Base.Q6_K.gguf","url":f"{HF}/mradermacher/Qwen3-1.7B-Base-GGUF/resolve/main/Qwen3-1.7B-Base.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":1.8,"filename":"Qwen3-1.7B-Base.Q8_0.gguf","url":f"{HF}/mradermacher/Qwen3-1.7B-Base-GGUF/resolve/main/Qwen3-1.7B-Base.Q8_0.gguf" },
                ]},
                { "name": "Qwen3 14B", "reason": True, "released": "2025-04", "quants": [
                    { "tag":"Q4_K_M","gb":9.0,"filename":"Qwen_Qwen3-14B-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-14B-GGUF/resolve/main/Qwen_Qwen3-14B-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":10.5,"filename":"Qwen_Qwen3-14B-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-14B-GGUF/resolve/main/Qwen_Qwen3-14B-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":12.1,"filename":"Qwen_Qwen3-14B-Q6_K.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-14B-GGUF/resolve/main/Qwen_Qwen3-14B-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":15.7,"filename":"Qwen_Qwen3-14B-Q8_0.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-14B-GGUF/resolve/main/Qwen_Qwen3-14B-Q8_0.gguf" },
                ]},
                { "name": "Qwen3 14B Base", "base": True, "released": "2025-04", "quants": [
                    { "tag":"Q4_K_M","gb":9.0,"filename":"Qwen3-14B-Base.Q4_K_M.gguf","url":f"{HF}/mradermacher/Qwen3-14B-Base-GGUF/resolve/main/Qwen3-14B-Base.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":10.5,"filename":"Qwen3-14B-Base.Q5_K_M.gguf","url":f"{HF}/mradermacher/Qwen3-14B-Base-GGUF/resolve/main/Qwen3-14B-Base.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":12.1,"filename":"Qwen3-14B-Base.Q6_K.gguf","url":f"{HF}/mradermacher/Qwen3-14B-Base-GGUF/resolve/main/Qwen3-14B-Base.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":15.7,"filename":"Qwen3-14B-Base.Q8_0.gguf","url":f"{HF}/mradermacher/Qwen3-14B-Base-GGUF/resolve/main/Qwen3-14B-Base.Q8_0.gguf" },
                ]},
                { "name": "Qwen3 30B A3B (MoE)", "reason": True, "released": "2025-04", "quants": [
                    { "tag":"Q4_K_M","gb":18.6,"filename":"Qwen_Qwen3-30B-A3B-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-30B-A3B-GGUF/resolve/main/Qwen_Qwen3-30B-A3B-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":21.7,"filename":"Qwen_Qwen3-30B-A3B-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-30B-A3B-GGUF/resolve/main/Qwen_Qwen3-30B-A3B-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":25.1,"filename":"Qwen_Qwen3-30B-A3B-Q6_K.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-30B-A3B-GGUF/resolve/main/Qwen_Qwen3-30B-A3B-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":32.5,"filename":"Qwen_Qwen3-30B-A3B-Q8_0.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-30B-A3B-GGUF/resolve/main/Qwen_Qwen3-30B-A3B-Q8_0.gguf" },
                ]},
                { "name": "Qwen3 30B A3B (MoE) Base", "base": True, "released": "2025-04", "quants": [
                    { "tag":"Q4_K_M","gb":18.6,"filename":"Qwen3-30B-A3B-Base.Q4_K_M.gguf","url":f"{HF}/mradermacher/Qwen3-30B-A3B-Base-GGUF/resolve/main/Qwen3-30B-A3B-Base.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":21.7,"filename":"Qwen3-30B-A3B-Base.Q5_K_M.gguf","url":f"{HF}/mradermacher/Qwen3-30B-A3B-Base-GGUF/resolve/main/Qwen3-30B-A3B-Base.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":25.1,"filename":"Qwen3-30B-A3B-Base.Q6_K.gguf","url":f"{HF}/mradermacher/Qwen3-30B-A3B-Base-GGUF/resolve/main/Qwen3-30B-A3B-Base.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":32.5,"filename":"Qwen3-30B-A3B-Base.Q8_0.gguf","url":f"{HF}/mradermacher/Qwen3-30B-A3B-Base-GGUF/resolve/main/Qwen3-30B-A3B-Base.Q8_0.gguf" },
                ]},
                { "name": "Qwen3 30B A3B Instruct 2507 (MoE)", "released": "2025-07", "quants": [
                    { "tag":"Q4_K_M","gb":18.6,"filename":"Qwen_Qwen3-30B-A3B-Instruct-2507-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-30B-A3B-Instruct-2507-GGUF/resolve/main/Qwen_Qwen3-30B-A3B-Instruct-2507-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":21.7,"filename":"Qwen_Qwen3-30B-A3B-Instruct-2507-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-30B-A3B-Instruct-2507-GGUF/resolve/main/Qwen_Qwen3-30B-A3B-Instruct-2507-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":25.1,"filename":"Qwen_Qwen3-30B-A3B-Instruct-2507-Q6_K.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-30B-A3B-Instruct-2507-GGUF/resolve/main/Qwen_Qwen3-30B-A3B-Instruct-2507-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":32.5,"filename":"Qwen_Qwen3-30B-A3B-Instruct-2507-Q8_0.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-30B-A3B-Instruct-2507-GGUF/resolve/main/Qwen_Qwen3-30B-A3B-Instruct-2507-Q8_0.gguf" },
                ]},
                { "name": "Qwen3 30B A3B Thinking 2507 (MoE)", "reason": True, "released": "2025-07", "quants": [
                    { "tag":"Q4_K_M","gb":18.6,"filename":"Qwen_Qwen3-30B-A3B-Thinking-2507-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-30B-A3B-Thinking-2507-GGUF/resolve/main/Qwen_Qwen3-30B-A3B-Thinking-2507-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":21.7,"filename":"Qwen_Qwen3-30B-A3B-Thinking-2507-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-30B-A3B-Thinking-2507-GGUF/resolve/main/Qwen_Qwen3-30B-A3B-Thinking-2507-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":25.1,"filename":"Qwen_Qwen3-30B-A3B-Thinking-2507-Q6_K.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-30B-A3B-Thinking-2507-GGUF/resolve/main/Qwen_Qwen3-30B-A3B-Thinking-2507-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":32.5,"filename":"Qwen_Qwen3-30B-A3B-Thinking-2507-Q8_0.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-30B-A3B-Thinking-2507-GGUF/resolve/main/Qwen_Qwen3-30B-A3B-Thinking-2507-Q8_0.gguf" },
                ]},
                { "name": "Qwen3 32B", "reason": True, "released": "2025-04", "quants": [
                    { "tag":"Q4_K_M","gb":19.8,"filename":"Qwen_Qwen3-32B-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-32B-GGUF/resolve/main/Qwen_Qwen3-32B-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":23.2,"filename":"Qwen_Qwen3-32B-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-32B-GGUF/resolve/main/Qwen_Qwen3-32B-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":26.9,"filename":"Qwen_Qwen3-32B-Q6_K.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-32B-GGUF/resolve/main/Qwen_Qwen3-32B-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":34.8,"filename":"Qwen_Qwen3-32B-Q8_0.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-32B-GGUF/resolve/main/Qwen_Qwen3-32B-Q8_0.gguf" },
                ]},
                { "name": "Qwen3 4B", "reason": True, "released": "2025-04", "quants": [
                    { "tag":"Q4_K_M","gb":2.5,"filename":"Qwen_Qwen3-4B-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-4B-GGUF/resolve/main/Qwen_Qwen3-4B-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":2.9,"filename":"Qwen_Qwen3-4B-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-4B-GGUF/resolve/main/Qwen_Qwen3-4B-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":3.3,"filename":"Qwen_Qwen3-4B-Q6_K.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-4B-GGUF/resolve/main/Qwen_Qwen3-4B-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":4.3,"filename":"Qwen_Qwen3-4B-Q8_0.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-4B-GGUF/resolve/main/Qwen_Qwen3-4B-Q8_0.gguf" },
                ]},
                { "name": "Qwen3 4B Base", "base": True, "released": "2025-04", "quants": [
                    { "tag":"Q4_K_M","gb":2.5,"filename":"Qwen3-4B-Base.Q4_K_M.gguf","url":f"{HF}/mradermacher/Qwen3-4B-Base-GGUF/resolve/main/Qwen3-4B-Base.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":2.9,"filename":"Qwen3-4B-Base.Q5_K_M.gguf","url":f"{HF}/mradermacher/Qwen3-4B-Base-GGUF/resolve/main/Qwen3-4B-Base.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":3.3,"filename":"Qwen3-4B-Base.Q6_K.gguf","url":f"{HF}/mradermacher/Qwen3-4B-Base-GGUF/resolve/main/Qwen3-4B-Base.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":4.3,"filename":"Qwen3-4B-Base.Q8_0.gguf","url":f"{HF}/mradermacher/Qwen3-4B-Base-GGUF/resolve/main/Qwen3-4B-Base.Q8_0.gguf" },
                ]},
                { "name": "Qwen3 4B Instruct 2507", "released": "2025-08", "quants": [
                    { "tag":"Q4_K_M","gb":2.5,"filename":"Qwen_Qwen3-4B-Instruct-2507-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-4B-Instruct-2507-GGUF/resolve/main/Qwen_Qwen3-4B-Instruct-2507-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":2.9,"filename":"Qwen_Qwen3-4B-Instruct-2507-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-4B-Instruct-2507-GGUF/resolve/main/Qwen_Qwen3-4B-Instruct-2507-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":3.3,"filename":"Qwen_Qwen3-4B-Instruct-2507-Q6_K.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-4B-Instruct-2507-GGUF/resolve/main/Qwen_Qwen3-4B-Instruct-2507-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":4.3,"filename":"Qwen_Qwen3-4B-Instruct-2507-Q8_0.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-4B-Instruct-2507-GGUF/resolve/main/Qwen_Qwen3-4B-Instruct-2507-Q8_0.gguf" },
                ]},
                { "name": "Qwen3 4B Thinking 2507", "reason": True, "released": "2025-08", "quants": [
                    { "tag":"Q4_K_M","gb":2.5,"filename":"Qwen_Qwen3-4B-Thinking-2507-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-4B-Thinking-2507-GGUF/resolve/main/Qwen_Qwen3-4B-Thinking-2507-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":2.9,"filename":"Qwen_Qwen3-4B-Thinking-2507-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-4B-Thinking-2507-GGUF/resolve/main/Qwen_Qwen3-4B-Thinking-2507-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":3.3,"filename":"Qwen_Qwen3-4B-Thinking-2507-Q6_K.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-4B-Thinking-2507-GGUF/resolve/main/Qwen_Qwen3-4B-Thinking-2507-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":4.3,"filename":"Qwen_Qwen3-4B-Thinking-2507-Q8_0.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-4B-Thinking-2507-GGUF/resolve/main/Qwen_Qwen3-4B-Thinking-2507-Q8_0.gguf" },
                ]},
                { "name": "Qwen3 8B", "reason": True, "released": "2025-04", "quants": [
                    { "tag":"Q4_K_M","gb":5.0,"filename":"Qwen_Qwen3-8B-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-8B-GGUF/resolve/main/Qwen_Qwen3-8B-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":5.9,"filename":"Qwen_Qwen3-8B-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-8B-GGUF/resolve/main/Qwen_Qwen3-8B-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":6.7,"filename":"Qwen_Qwen3-8B-Q6_K.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-8B-GGUF/resolve/main/Qwen_Qwen3-8B-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":8.7,"filename":"Qwen_Qwen3-8B-Q8_0.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-8B-GGUF/resolve/main/Qwen_Qwen3-8B-Q8_0.gguf" },
                ]},
                { "name": "Qwen3 8B Base", "base": True, "released": "2025-04", "quants": [
                    { "tag":"Q8_0",  "gb":8.7,"filename":"Qwen3-8B-Base-Q8_0.gguf","url":f"{HF}/ggml-org/Qwen3-8B-Base-GGUF/resolve/main/Qwen3-8B-Base-Q8_0.gguf" },
                ]},
                { "name": "Qwen3 Coder 30B A3B Instruct (MoE)", "code": True, "released": "2025-07", "quants": [
                    { "tag":"Q4_K_M","gb":18.6,"filename":"Qwen3-Coder-30B-A3B-Instruct-Q4_K_M.gguf","url":f"{HF}/unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF/resolve/main/Qwen3-Coder-30B-A3B-Instruct-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":21.7,"filename":"Qwen3-Coder-30B-A3B-Instruct-Q5_K_M.gguf","url":f"{HF}/unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF/resolve/main/Qwen3-Coder-30B-A3B-Instruct-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":25.1,"filename":"Qwen3-Coder-30B-A3B-Instruct-Q6_K.gguf","url":f"{HF}/unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF/resolve/main/Qwen3-Coder-30B-A3B-Instruct-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":32.5,"filename":"Qwen3-Coder-30B-A3B-Instruct-Q8_0.gguf","url":f"{HF}/unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF/resolve/main/Qwen3-Coder-30B-A3B-Instruct-Q8_0.gguf" },
                ]},
                { "name": "Qwen3 Coder Next 80B A3B (MoE)", "code": True, "released": "2026-01", "quants": [
                    { "tag":"IQ2_M", "gb":26.1,"filename":"Qwen_Qwen3-Coder-Next-IQ2_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-Coder-Next-GGUF/resolve/main/Qwen_Qwen3-Coder-Next-IQ2_M.gguf" },
                    { "tag":"Q3_K_M","gb":36.7,"filename":"Qwen_Qwen3-Coder-Next-Q3_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-Coder-Next-GGUF/resolve/main/Qwen_Qwen3-Coder-Next-Q3_K_M.gguf" },
                    { "tag":"Q4_K_M","gb":48.7,"filename":"Qwen_Qwen3-Coder-Next-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-Coder-Next-GGUF/resolve/main/Qwen_Qwen3-Coder-Next-Q4_K_M.gguf" },
                ]},
                { "name": "Qwen3 Coder Next 80B A3B (MoE) Base", "base": True, "code": True, "released": "2026-02", "quants": [
                    { "tag":"Q3_K_M","gb":38.3,"filename":"Qwen3-Coder-Next-Base.Q3_K_M.gguf","url":f"{HF}/mradermacher/Qwen3-Coder-Next-Base-GGUF/resolve/main/Qwen3-Coder-Next-Base.Q3_K_M.gguf" },
                    { "tag":"Q4_K_M","gb":48.5,"filename":"Qwen3-Coder-Next-Base.Q4_K_M.gguf","url":f"{HF}/mradermacher/Qwen3-Coder-Next-Base-GGUF/resolve/main/Qwen3-Coder-Next-Base.Q4_K_M.gguf" },
                ]},
                { "name": "Qwen3 Next 80B A3B Instruct (MoE)", "released": "2025-09", "quants": [
                    { "tag":"IQ2_M", "gb":26.1,"filename":"Qwen_Qwen3-Next-80B-A3B-Instruct-IQ2_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-Next-80B-A3B-Instruct-GGUF/resolve/main/Qwen_Qwen3-Next-80B-A3B-Instruct-IQ2_M.gguf" },
                    { "tag":"Q3_K_M","gb":36.7,"filename":"Qwen_Qwen3-Next-80B-A3B-Instruct-Q3_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-Next-80B-A3B-Instruct-GGUF/resolve/main/Qwen_Qwen3-Next-80B-A3B-Instruct-Q3_K_M.gguf" },
                    { "tag":"Q4_K_M","gb":48.7,"filename":"Qwen_Qwen3-Next-80B-A3B-Instruct-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-Next-80B-A3B-Instruct-GGUF/resolve/main/Qwen_Qwen3-Next-80B-A3B-Instruct-Q4_K_M.gguf" },
                ]},
                { "name": "Qwen3 Next 80B A3B Thinking (MoE)", "reason": True, "released": "2025-09", "quants": [
                    { "tag":"IQ2_M", "gb":26.1,"filename":"Qwen_Qwen3-Next-80B-A3B-Thinking-IQ2_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-Next-80B-A3B-Thinking-GGUF/resolve/main/Qwen_Qwen3-Next-80B-A3B-Thinking-IQ2_M.gguf" },
                    { "tag":"Q3_K_M","gb":36.7,"filename":"Qwen_Qwen3-Next-80B-A3B-Thinking-Q3_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-Next-80B-A3B-Thinking-GGUF/resolve/main/Qwen_Qwen3-Next-80B-A3B-Thinking-Q3_K_M.gguf" },
                    { "tag":"Q4_K_M","gb":48.7,"filename":"Qwen_Qwen3-Next-80B-A3B-Thinking-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3-Next-80B-A3B-Thinking-GGUF/resolve/main/Qwen_Qwen3-Next-80B-A3B-Thinking-Q4_K_M.gguf" },
                ]},
                { "name": "Qwen3.5 0.8B", "reason": True, "released": "2026-02", "vision": {"filename":"mmproj-Qwen_Qwen3.5-0.8B-f16.gguf","gb":0.20,"url":f"{HF}/bartowski/Qwen_Qwen3.5-0.8B-GGUF/resolve/main/mmproj-Qwen_Qwen3.5-0.8B-f16.gguf"}, "quants": [
                    { "tag":"Q4_K_M","gb":0.6,"filename":"Qwen_Qwen3.5-0.8B-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.5-0.8B-GGUF/resolve/main/Qwen_Qwen3.5-0.8B-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":0.6,"filename":"Qwen_Qwen3.5-0.8B-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.5-0.8B-GGUF/resolve/main/Qwen_Qwen3.5-0.8B-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":0.7,"filename":"Qwen_Qwen3.5-0.8B-Q6_K.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.5-0.8B-GGUF/resolve/main/Qwen_Qwen3.5-0.8B-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":0.8,"filename":"Qwen_Qwen3.5-0.8B-Q8_0.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.5-0.8B-GGUF/resolve/main/Qwen_Qwen3.5-0.8B-Q8_0.gguf" },
                ]},
                { "name": "Qwen3.5 0.8B Base", "base": True, "released": "2026-02", "quants": [
                    { "tag":"Q8_0",  "gb":0.8,"filename":"Qwen3.5-0.8B-Base-Q8_0.gguf","url":f"{HF}/ggml-org/Qwen3.5-0.8B-Base-GGUF/resolve/main/Qwen3.5-0.8B-Base-Q8_0.gguf" },
                ]},
                { "name": "Qwen3.5 27B", "reason": True, "released": "2026-02", "vision": {"filename":"mmproj-Qwen_Qwen3.5-27B-f16.gguf","gb":0.93,"url":f"{HF}/bartowski/Qwen_Qwen3.5-27B-GGUF/resolve/main/mmproj-Qwen_Qwen3.5-27B-f16.gguf"}, "quants": [
                    { "tag":"Q4_K_M","gb":18.0,"filename":"Qwen_Qwen3.5-27B-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.5-27B-GGUF/resolve/main/Qwen_Qwen3.5-27B-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":21.0,"filename":"Qwen_Qwen3.5-27B-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.5-27B-GGUF/resolve/main/Qwen_Qwen3.5-27B-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":23.7,"filename":"Qwen_Qwen3.5-27B-Q6_K.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.5-27B-GGUF/resolve/main/Qwen_Qwen3.5-27B-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":29.1,"filename":"Qwen_Qwen3.5-27B-Q8_0.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.5-27B-GGUF/resolve/main/Qwen_Qwen3.5-27B-Q8_0.gguf" },
                ]},
                { "name": "Qwen3.5 2B", "reason": True, "released": "2026-02", "vision": {"filename":"mmproj-Qwen_Qwen3.5-2B-f16.gguf","gb":0.67,"url":f"{HF}/bartowski/Qwen_Qwen3.5-2B-GGUF/resolve/main/mmproj-Qwen_Qwen3.5-2B-f16.gguf"}, "quants": [
                    { "tag":"Q4_K_M","gb":1.4,"filename":"Qwen_Qwen3.5-2B-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.5-2B-GGUF/resolve/main/Qwen_Qwen3.5-2B-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":1.6,"filename":"Qwen_Qwen3.5-2B-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.5-2B-GGUF/resolve/main/Qwen_Qwen3.5-2B-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":1.7,"filename":"Qwen_Qwen3.5-2B-Q6_K.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.5-2B-GGUF/resolve/main/Qwen_Qwen3.5-2B-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":2.1,"filename":"Qwen_Qwen3.5-2B-Q8_0.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.5-2B-GGUF/resolve/main/Qwen_Qwen3.5-2B-Q8_0.gguf" },
                ]},
                { "name": "Qwen3.5 2B Base", "base": True, "released": "2026-02", "quants": [
                    { "tag":"Q4_K_M","gb":1.3,"filename":"Qwen3.5-2B-Base.Q4_K_M.gguf","url":f"{HF}/mradermacher/Qwen3.5-2B-Base-GGUF/resolve/main/Qwen3.5-2B-Base.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":1.4,"filename":"Qwen3.5-2B-Base.Q5_K_M.gguf","url":f"{HF}/mradermacher/Qwen3.5-2B-Base-GGUF/resolve/main/Qwen3.5-2B-Base.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":1.6,"filename":"Qwen3.5-2B-Base.Q6_K.gguf","url":f"{HF}/mradermacher/Qwen3.5-2B-Base-GGUF/resolve/main/Qwen3.5-2B-Base.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":2.0,"filename":"Qwen3.5-2B-Base.Q8_0.gguf","url":f"{HF}/mradermacher/Qwen3.5-2B-Base-GGUF/resolve/main/Qwen3.5-2B-Base.Q8_0.gguf" },
                ]},
                { "name": "Qwen3.5 35B A3B (MoE)", "reason": True, "released": "2026-02", "vision": {"filename":"mmproj-Qwen_Qwen3.5-35B-A3B-f16.gguf","gb":0.90,"url":f"{HF}/bartowski/Qwen_Qwen3.5-35B-A3B-GGUF/resolve/main/mmproj-Qwen_Qwen3.5-35B-A3B-f16.gguf"}, "quants": [
                    { "tag":"IQ2_M", "gb":13.0,"filename":"Qwen_Qwen3.5-35B-A3B-IQ2_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.5-35B-A3B-GGUF/resolve/main/Qwen_Qwen3.5-35B-A3B-IQ2_M.gguf" },
                    { "tag":"Q3_K_M","gb":17.1,"filename":"Qwen_Qwen3.5-35B-A3B-Q3_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.5-35B-A3B-GGUF/resolve/main/Qwen_Qwen3.5-35B-A3B-Q3_K_M.gguf" },
                    { "tag":"Q4_K_M","gb":22.3,"filename":"Qwen_Qwen3.5-35B-A3B-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.5-35B-A3B-GGUF/resolve/main/Qwen_Qwen3.5-35B-A3B-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":25.9,"filename":"Qwen_Qwen3.5-35B-A3B-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.5-35B-A3B-GGUF/resolve/main/Qwen_Qwen3.5-35B-A3B-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":30.9,"filename":"Qwen_Qwen3.5-35B-A3B-Q6_K.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.5-35B-A3B-GGUF/resolve/main/Qwen_Qwen3.5-35B-A3B-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":37.8,"filename":"Qwen_Qwen3.5-35B-A3B-Q8_0.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.5-35B-A3B-GGUF/resolve/main/Qwen_Qwen3.5-35B-A3B-Q8_0.gguf" },
                ]},
                { "name": "Qwen3.5 35B A3B (MoE) Base", "base": True, "released": "2026-02", "quants": [
                    { "tag":"Q3_K_M","gb":16.8,"filename":"Qwen3.5-35B-A3B-Base.Q3_K_M.gguf","url":f"{HF}/mradermacher/Qwen3.5-35B-A3B-Base-GGUF/resolve/main/Qwen3.5-35B-A3B-Base.Q3_K_M.gguf" },
                    { "tag":"Q4_K_M","gb":21.2,"filename":"Qwen3.5-35B-A3B-Base.Q4_K_M.gguf","url":f"{HF}/mradermacher/Qwen3.5-35B-A3B-Base-GGUF/resolve/main/Qwen3.5-35B-A3B-Base.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":24.8,"filename":"Qwen3.5-35B-A3B-Base.Q5_K_M.gguf","url":f"{HF}/mradermacher/Qwen3.5-35B-A3B-Base-GGUF/resolve/main/Qwen3.5-35B-A3B-Base.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":28.5,"filename":"Qwen3.5-35B-A3B-Base.Q6_K.gguf","url":f"{HF}/mradermacher/Qwen3.5-35B-A3B-Base-GGUF/resolve/main/Qwen3.5-35B-A3B-Base.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":36.9,"filename":"Qwen3.5-35B-A3B-Base.Q8_0.gguf","url":f"{HF}/mradermacher/Qwen3.5-35B-A3B-Base-GGUF/resolve/main/Qwen3.5-35B-A3B-Base.Q8_0.gguf" },
                ]},
                { "name": "Qwen3.5 4B", "reason": True, "released": "2026-02", "vision": {"filename":"mmproj-Qwen_Qwen3.5-4B-f16.gguf","gb":0.67,"url":f"{HF}/bartowski/Qwen_Qwen3.5-4B-GGUF/resolve/main/mmproj-Qwen_Qwen3.5-4B-f16.gguf"}, "quants": [
                    { "tag":"Q4_K_M","gb":3.0,"filename":"Qwen_Qwen3.5-4B-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.5-4B-GGUF/resolve/main/Qwen_Qwen3.5-4B-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":3.4,"filename":"Qwen_Qwen3.5-4B-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.5-4B-GGUF/resolve/main/Qwen_Qwen3.5-4B-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":3.8,"filename":"Qwen_Qwen3.5-4B-Q6_K.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.5-4B-GGUF/resolve/main/Qwen_Qwen3.5-4B-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":4.6,"filename":"Qwen_Qwen3.5-4B-Q8_0.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.5-4B-GGUF/resolve/main/Qwen_Qwen3.5-4B-Q8_0.gguf" },
                ]},
                { "name": "Qwen3.5 4B Base", "base": True, "released": "2026-02", "quants": [
                    { "tag":"Q4_K_M","gb":2.7,"filename":"Qwen3.5-4B-Base.Q4_K_M.gguf","url":f"{HF}/mradermacher/Qwen3.5-4B-Base-GGUF/resolve/main/Qwen3.5-4B-Base.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":3.1,"filename":"Qwen3.5-4B-Base.Q5_K_M.gguf","url":f"{HF}/mradermacher/Qwen3.5-4B-Base-GGUF/resolve/main/Qwen3.5-4B-Base.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":3.5,"filename":"Qwen3.5-4B-Base.Q6_K.gguf","url":f"{HF}/mradermacher/Qwen3.5-4B-Base-GGUF/resolve/main/Qwen3.5-4B-Base.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":4.5,"filename":"Qwen3.5-4B-Base.Q8_0.gguf","url":f"{HF}/mradermacher/Qwen3.5-4B-Base-GGUF/resolve/main/Qwen3.5-4B-Base.Q8_0.gguf" },
                ]},
                { "name": "Qwen3.5 9B", "reason": True, "released": "2026-02", "vision": {"filename":"mmproj-Qwen_Qwen3.5-9B-f16.gguf","gb":0.92,"url":f"{HF}/bartowski/Qwen_Qwen3.5-9B-GGUF/resolve/main/mmproj-Qwen_Qwen3.5-9B-f16.gguf"}, "quants": [
                    { "tag":"Q4_K_M","gb":6.2,"filename":"Qwen_Qwen3.5-9B-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.5-9B-GGUF/resolve/main/Qwen_Qwen3.5-9B-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":7.1,"filename":"Qwen_Qwen3.5-9B-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.5-9B-GGUF/resolve/main/Qwen_Qwen3.5-9B-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":8.0,"filename":"Qwen_Qwen3.5-9B-Q6_K.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.5-9B-GGUF/resolve/main/Qwen_Qwen3.5-9B-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":9.8,"filename":"Qwen_Qwen3.5-9B-Q8_0.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.5-9B-GGUF/resolve/main/Qwen_Qwen3.5-9B-Q8_0.gguf" },
                ]},
                { "name": "Qwen3.5 9B Base", "base": True, "released": "2026-02", "quants": [
                    { "tag":"Q4_K_M","gb":5.6,"filename":"Qwen3.5-9B-Base.Q4_K_M.gguf","url":f"{HF}/mradermacher/Qwen3.5-9B-Base-GGUF/resolve/main/Qwen3.5-9B-Base.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":6.5,"filename":"Qwen3.5-9B-Base.Q5_K_M.gguf","url":f"{HF}/mradermacher/Qwen3.5-9B-Base-GGUF/resolve/main/Qwen3.5-9B-Base.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":7.4,"filename":"Qwen3.5-9B-Base.Q6_K.gguf","url":f"{HF}/mradermacher/Qwen3.5-9B-Base-GGUF/resolve/main/Qwen3.5-9B-Base.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":9.5,"filename":"Qwen3.5-9B-Base.Q8_0.gguf","url":f"{HF}/mradermacher/Qwen3.5-9B-Base-GGUF/resolve/main/Qwen3.5-9B-Base.Q8_0.gguf" },
                ]},
                { "name": "Qwen3.6 27B", "reason": True, "released": "2026-04", "vision": {"filename":"mmproj-Qwen_Qwen3.6-27B-f16.gguf","gb":0.93,"url":f"{HF}/bartowski/Qwen_Qwen3.6-27B-GGUF/resolve/main/mmproj-Qwen_Qwen3.6-27B-f16.gguf"}, "quants": [
                    { "tag":"Q4_K_M","gb":18.0,"filename":"Qwen_Qwen3.6-27B-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.6-27B-GGUF/resolve/main/Qwen_Qwen3.6-27B-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":21.0,"filename":"Qwen_Qwen3.6-27B-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.6-27B-GGUF/resolve/main/Qwen_Qwen3.6-27B-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":23.7,"filename":"Qwen_Qwen3.6-27B-Q6_K.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.6-27B-GGUF/resolve/main/Qwen_Qwen3.6-27B-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":29.1,"filename":"Qwen_Qwen3.6-27B-Q8_0.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.6-27B-GGUF/resolve/main/Qwen_Qwen3.6-27B-Q8_0.gguf" },
                ]},
                { "name": "Qwen3.6 35B A3B (MoE)", "reason": True, "released": "2026-04", "vision": {"filename":"mmproj-Qwen_Qwen3.6-35B-A3B-f16.gguf","gb":0.90,"url":f"{HF}/bartowski/Qwen_Qwen3.6-35B-A3B-GGUF/resolve/main/mmproj-Qwen_Qwen3.6-35B-A3B-f16.gguf"}, "quants": [
                    { "tag":"IQ2_M", "gb":13.0,"filename":"Qwen_Qwen3.6-35B-A3B-IQ2_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.6-35B-A3B-GGUF/resolve/main/Qwen_Qwen3.6-35B-A3B-IQ2_M.gguf" },
                    { "tag":"Q3_K_M","gb":17.1,"filename":"Qwen_Qwen3.6-35B-A3B-Q3_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.6-35B-A3B-GGUF/resolve/main/Qwen_Qwen3.6-35B-A3B-Q3_K_M.gguf" },
                    { "tag":"Q4_K_M","gb":22.3,"filename":"Qwen_Qwen3.6-35B-A3B-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.6-35B-A3B-GGUF/resolve/main/Qwen_Qwen3.6-35B-A3B-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":25.9,"filename":"Qwen_Qwen3.6-35B-A3B-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.6-35B-A3B-GGUF/resolve/main/Qwen_Qwen3.6-35B-A3B-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":30.9,"filename":"Qwen_Qwen3.6-35B-A3B-Q6_K.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.6-35B-A3B-GGUF/resolve/main/Qwen_Qwen3.6-35B-A3B-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":37.8,"filename":"Qwen_Qwen3.6-35B-A3B-Q8_0.gguf","url":f"{HF}/bartowski/Qwen_Qwen3.6-35B-A3B-GGUF/resolve/main/Qwen_Qwen3.6-35B-A3B-Q8_0.gguf" },
                ]},
                { "name": "Qwen3.8 27B", "reason": True, "released": "2026-08", "vision": {"filename":"mmproj-Qwen3.8-27B-f16.gguf","gb":0.93,"url":f"{HF}/bartowski/Qwen3.8-27B-GGUF/resolve/main/mmproj-Qwen3.8-27B-f16.gguf"}, "quants": [
                    { "tag":"Q4_K_M","gb":17.4,"filename":"Qwen3.8-27B-Q4_K_M.gguf","url":f"{HF}/bartowski/Qwen3.8-27B-GGUF/resolve/main/Qwen3.8-27B-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":20.9,"filename":"Qwen3.8-27B-Q5_K_M.gguf","url":f"{HF}/bartowski/Qwen3.8-27B-GGUF/resolve/main/Qwen3.8-27B-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":23.9,"filename":"Qwen3.8-27B-Q6_K.gguf","url":f"{HF}/bartowski/Qwen3.8-27B-GGUF/resolve/main/Qwen3.8-27B-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":29.1,"filename":"Qwen3.8-27B-Q8_0.gguf","url":f"{HF}/bartowski/Qwen3.8-27B-GGUF/resolve/main/Qwen3.8-27B-Q8_0.gguf" },
                ]},
            ]},
            # ── DEEPSEEK ────────────────────────────────────────
            { "name": "DeepSeek", "color": "#2550E0", "letter": "DS", "logo": "brand-deepseek", "models": [
                { "name": "DeepSeek Coder V2 Lite 16B A2.4B (MoE) Base", "base": True, "code": True, "released": "2024-06", "quants": [
                    { "tag":"Q4_K_M","gb":10.4,"filename":"DeepSeek-Coder-V2-Lite-Base-Q4_K_M.gguf","url":f"{HF}/bartowski/DeepSeek-Coder-V2-Lite-Base-GGUF/resolve/main/DeepSeek-Coder-V2-Lite-Base-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":11.9,"filename":"DeepSeek-Coder-V2-Lite-Base-Q5_K_M.gguf","url":f"{HF}/bartowski/DeepSeek-Coder-V2-Lite-Base-GGUF/resolve/main/DeepSeek-Coder-V2-Lite-Base-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":14.1,"filename":"DeepSeek-Coder-V2-Lite-Base-Q6_K.gguf","url":f"{HF}/bartowski/DeepSeek-Coder-V2-Lite-Base-GGUF/resolve/main/DeepSeek-Coder-V2-Lite-Base-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":16.7,"filename":"DeepSeek-Coder-V2-Lite-Base-Q8_0.gguf","url":f"{HF}/bartowski/DeepSeek-Coder-V2-Lite-Base-GGUF/resolve/main/DeepSeek-Coder-V2-Lite-Base-Q8_0.gguf" },
                ]},
                { "name": "DeepSeek Coder V2 Lite 16B A2.4B Instruct (MoE)", "code": True, "released": "2024-06", "quants": [
                    { "tag":"Q4_K_M","gb":10.4,"filename":"DeepSeek-Coder-V2-Lite-Instruct-Q4_K_M.gguf","url":f"{HF}/bartowski/DeepSeek-Coder-V2-Lite-Instruct-GGUF/resolve/main/DeepSeek-Coder-V2-Lite-Instruct-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":11.9,"filename":"DeepSeek-Coder-V2-Lite-Instruct-Q5_K_M.gguf","url":f"{HF}/bartowski/DeepSeek-Coder-V2-Lite-Instruct-GGUF/resolve/main/DeepSeek-Coder-V2-Lite-Instruct-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":14.1,"filename":"DeepSeek-Coder-V2-Lite-Instruct-Q6_K.gguf","url":f"{HF}/bartowski/DeepSeek-Coder-V2-Lite-Instruct-GGUF/resolve/main/DeepSeek-Coder-V2-Lite-Instruct-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":16.7,"filename":"DeepSeek-Coder-V2-Lite-Instruct-Q8_0.gguf","url":f"{HF}/bartowski/DeepSeek-Coder-V2-Lite-Instruct-GGUF/resolve/main/DeepSeek-Coder-V2-Lite-Instruct-Q8_0.gguf" },
                ]},
                { "name": "DeepSeek R1 0528 Qwen3 8B", "reason": True, "released": "2025-05", "quants": [
                    { "tag":"Q4_K_M","gb":5.0,"filename":"deepseek-ai_DeepSeek-R1-0528-Qwen3-8B-Q4_K_M.gguf","url":f"{HF}/bartowski/deepseek-ai_DeepSeek-R1-0528-Qwen3-8B-GGUF/resolve/main/deepseek-ai_DeepSeek-R1-0528-Qwen3-8B-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":5.9,"filename":"deepseek-ai_DeepSeek-R1-0528-Qwen3-8B-Q5_K_M.gguf","url":f"{HF}/bartowski/deepseek-ai_DeepSeek-R1-0528-Qwen3-8B-GGUF/resolve/main/deepseek-ai_DeepSeek-R1-0528-Qwen3-8B-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":6.7,"filename":"deepseek-ai_DeepSeek-R1-0528-Qwen3-8B-Q6_K.gguf","url":f"{HF}/bartowski/deepseek-ai_DeepSeek-R1-0528-Qwen3-8B-GGUF/resolve/main/deepseek-ai_DeepSeek-R1-0528-Qwen3-8B-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":8.7,"filename":"deepseek-ai_DeepSeek-R1-0528-Qwen3-8B-Q8_0.gguf","url":f"{HF}/bartowski/deepseek-ai_DeepSeek-R1-0528-Qwen3-8B-GGUF/resolve/main/deepseek-ai_DeepSeek-R1-0528-Qwen3-8B-Q8_0.gguf" },
                ]},
                { "name": "DeepSeek R1 Distill Llama 70B", "reason": True, "released": "2025-01", "quants": [
                    { "tag":"IQ2_M", "gb":24.1,"filename":"DeepSeek-R1-Distill-Llama-70B-IQ2_M.gguf","url":f"{HF}/bartowski/DeepSeek-R1-Distill-Llama-70B-GGUF/resolve/main/DeepSeek-R1-Distill-Llama-70B-IQ2_M.gguf" },
                    { "tag":"Q3_K_M","gb":34.3,"filename":"DeepSeek-R1-Distill-Llama-70B-Q3_K_M.gguf","url":f"{HF}/bartowski/DeepSeek-R1-Distill-Llama-70B-GGUF/resolve/main/DeepSeek-R1-Distill-Llama-70B-Q3_K_M.gguf" },
                    { "tag":"Q4_K_M","gb":42.5,"filename":"DeepSeek-R1-Distill-Llama-70B-Q4_K_M.gguf","url":f"{HF}/bartowski/DeepSeek-R1-Distill-Llama-70B-GGUF/resolve/main/DeepSeek-R1-Distill-Llama-70B-Q4_K_M.gguf" },
                ]},
                { "name": "DeepSeek R1 Distill Llama 8B", "reason": True, "released": "2025-01", "quants": [
                    { "tag":"Q4_K_M","gb":4.9,"filename":"DeepSeek-R1-Distill-Llama-8B-Q4_K_M.gguf","url":f"{HF}/bartowski/DeepSeek-R1-Distill-Llama-8B-GGUF/resolve/main/DeepSeek-R1-Distill-Llama-8B-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":5.7,"filename":"DeepSeek-R1-Distill-Llama-8B-Q5_K_M.gguf","url":f"{HF}/bartowski/DeepSeek-R1-Distill-Llama-8B-GGUF/resolve/main/DeepSeek-R1-Distill-Llama-8B-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":6.6,"filename":"DeepSeek-R1-Distill-Llama-8B-Q6_K.gguf","url":f"{HF}/bartowski/DeepSeek-R1-Distill-Llama-8B-GGUF/resolve/main/DeepSeek-R1-Distill-Llama-8B-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":8.5,"filename":"DeepSeek-R1-Distill-Llama-8B-Q8_0.gguf","url":f"{HF}/bartowski/DeepSeek-R1-Distill-Llama-8B-GGUF/resolve/main/DeepSeek-R1-Distill-Llama-8B-Q8_0.gguf" },
                ]},
                { "name": "DeepSeek R1 Distill Qwen 1.5B", "reason": True, "released": "2025-01", "quants": [
                    { "tag":"Q4_K_M","gb":1.1,"filename":"DeepSeek-R1-Distill-Qwen-1.5B-Q4_K_M.gguf","url":f"{HF}/bartowski/DeepSeek-R1-Distill-Qwen-1.5B-GGUF/resolve/main/DeepSeek-R1-Distill-Qwen-1.5B-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":1.3,"filename":"DeepSeek-R1-Distill-Qwen-1.5B-Q5_K_M.gguf","url":f"{HF}/bartowski/DeepSeek-R1-Distill-Qwen-1.5B-GGUF/resolve/main/DeepSeek-R1-Distill-Qwen-1.5B-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":1.5,"filename":"DeepSeek-R1-Distill-Qwen-1.5B-Q6_K.gguf","url":f"{HF}/bartowski/DeepSeek-R1-Distill-Qwen-1.5B-GGUF/resolve/main/DeepSeek-R1-Distill-Qwen-1.5B-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":1.9,"filename":"DeepSeek-R1-Distill-Qwen-1.5B-Q8_0.gguf","url":f"{HF}/bartowski/DeepSeek-R1-Distill-Qwen-1.5B-GGUF/resolve/main/DeepSeek-R1-Distill-Qwen-1.5B-Q8_0.gguf" },
                ]},
                { "name": "DeepSeek R1 Distill Qwen 14B", "reason": True, "released": "2025-01", "quants": [
                    { "tag":"Q4_K_M","gb":9.0,"filename":"DeepSeek-R1-Distill-Qwen-14B-Q4_K_M.gguf","url":f"{HF}/bartowski/DeepSeek-R1-Distill-Qwen-14B-GGUF/resolve/main/DeepSeek-R1-Distill-Qwen-14B-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":10.5,"filename":"DeepSeek-R1-Distill-Qwen-14B-Q5_K_M.gguf","url":f"{HF}/bartowski/DeepSeek-R1-Distill-Qwen-14B-GGUF/resolve/main/DeepSeek-R1-Distill-Qwen-14B-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":12.1,"filename":"DeepSeek-R1-Distill-Qwen-14B-Q6_K.gguf","url":f"{HF}/bartowski/DeepSeek-R1-Distill-Qwen-14B-GGUF/resolve/main/DeepSeek-R1-Distill-Qwen-14B-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":15.7,"filename":"DeepSeek-R1-Distill-Qwen-14B-Q8_0.gguf","url":f"{HF}/bartowski/DeepSeek-R1-Distill-Qwen-14B-GGUF/resolve/main/DeepSeek-R1-Distill-Qwen-14B-Q8_0.gguf" },
                ]},
                { "name": "DeepSeek R1 Distill Qwen 32B", "reason": True, "released": "2025-01", "quants": [
                    { "tag":"Q4_K_M","gb":19.9,"filename":"DeepSeek-R1-Distill-Qwen-32B-Q4_K_M.gguf","url":f"{HF}/bartowski/DeepSeek-R1-Distill-Qwen-32B-GGUF/resolve/main/DeepSeek-R1-Distill-Qwen-32B-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":23.3,"filename":"DeepSeek-R1-Distill-Qwen-32B-Q5_K_M.gguf","url":f"{HF}/bartowski/DeepSeek-R1-Distill-Qwen-32B-GGUF/resolve/main/DeepSeek-R1-Distill-Qwen-32B-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":26.9,"filename":"DeepSeek-R1-Distill-Qwen-32B-Q6_K.gguf","url":f"{HF}/bartowski/DeepSeek-R1-Distill-Qwen-32B-GGUF/resolve/main/DeepSeek-R1-Distill-Qwen-32B-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":34.8,"filename":"DeepSeek-R1-Distill-Qwen-32B-Q8_0.gguf","url":f"{HF}/bartowski/DeepSeek-R1-Distill-Qwen-32B-GGUF/resolve/main/DeepSeek-R1-Distill-Qwen-32B-Q8_0.gguf" },
                ]},
                { "name": "DeepSeek R1 Distill Qwen 7B", "reason": True, "released": "2025-01", "quants": [
                    { "tag":"Q4_K_M","gb":4.7,"filename":"DeepSeek-R1-Distill-Qwen-7B-Q4_K_M.gguf","url":f"{HF}/bartowski/DeepSeek-R1-Distill-Qwen-7B-GGUF/resolve/main/DeepSeek-R1-Distill-Qwen-7B-Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":5.4,"filename":"DeepSeek-R1-Distill-Qwen-7B-Q5_K_M.gguf","url":f"{HF}/bartowski/DeepSeek-R1-Distill-Qwen-7B-GGUF/resolve/main/DeepSeek-R1-Distill-Qwen-7B-Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":6.3,"filename":"DeepSeek-R1-Distill-Qwen-7B-Q6_K.gguf","url":f"{HF}/bartowski/DeepSeek-R1-Distill-Qwen-7B-GGUF/resolve/main/DeepSeek-R1-Distill-Qwen-7B-Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":8.1,"filename":"DeepSeek-R1-Distill-Qwen-7B-Q8_0.gguf","url":f"{HF}/bartowski/DeepSeek-R1-Distill-Qwen-7B-GGUF/resolve/main/DeepSeek-R1-Distill-Qwen-7B-Q8_0.gguf" },
                ]},
                { "name": "DeepSeek V2 Lite 16B A2.4B (MoE) Base", "base": True, "released": "2024-05", "quants": [
                    { "tag":"Q4_K_M","gb":10.4,"filename":"DeepSeek-V2-Lite.Q4_K_M.gguf","url":f"{HF}/mradermacher/DeepSeek-V2-Lite-GGUF/resolve/main/DeepSeek-V2-Lite.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":11.9,"filename":"DeepSeek-V2-Lite.Q5_K_M.gguf","url":f"{HF}/mradermacher/DeepSeek-V2-Lite-GGUF/resolve/main/DeepSeek-V2-Lite.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":14.1,"filename":"DeepSeek-V2-Lite.Q6_K.gguf","url":f"{HF}/mradermacher/DeepSeek-V2-Lite-GGUF/resolve/main/DeepSeek-V2-Lite.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":16.7,"filename":"DeepSeek-V2-Lite.Q8_0.gguf","url":f"{HF}/mradermacher/DeepSeek-V2-Lite-GGUF/resolve/main/DeepSeek-V2-Lite.Q8_0.gguf" },
                ]},
                { "name": "DeepSeek V2 Lite 16B A2.4B Chat (MoE)", "released": "2024-05", "quants": [
                    { "tag":"Q4_K_M","gb":10.4,"filename":"DeepSeek-V2-Lite-Chat.Q4_K_M.gguf","url":f"{HF}/mradermacher/DeepSeek-V2-Lite-Chat-GGUF/resolve/main/DeepSeek-V2-Lite-Chat.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":11.9,"filename":"DeepSeek-V2-Lite-Chat.Q5_K_M.gguf","url":f"{HF}/mradermacher/DeepSeek-V2-Lite-Chat-GGUF/resolve/main/DeepSeek-V2-Lite-Chat.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":14.1,"filename":"DeepSeek-V2-Lite-Chat.Q6_K.gguf","url":f"{HF}/mradermacher/DeepSeek-V2-Lite-Chat-GGUF/resolve/main/DeepSeek-V2-Lite-Chat.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":16.7,"filename":"DeepSeek-V2-Lite-Chat.Q8_0.gguf","url":f"{HF}/mradermacher/DeepSeek-V2-Lite-Chat-GGUF/resolve/main/DeepSeek-V2-Lite-Chat.Q8_0.gguf" },
                ]},
                { "name": "DeepSeek Coder 1.3B Base", "base": True, "code": True, "released": "2023-10", "quants": [
                    { "tag":"Q4_K_M","gb":0.9,"filename":"deepseek-coder-1.3b-base.Q4_K_M.gguf","url":f"{HF}/mradermacher/deepseek-coder-1.3b-base-GGUF/resolve/main/deepseek-coder-1.3b-base.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":1.0,"filename":"deepseek-coder-1.3b-base.Q5_K_M.gguf","url":f"{HF}/mradermacher/deepseek-coder-1.3b-base-GGUF/resolve/main/deepseek-coder-1.3b-base.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":1.2,"filename":"deepseek-coder-1.3b-base.Q6_K.gguf","url":f"{HF}/mradermacher/deepseek-coder-1.3b-base-GGUF/resolve/main/deepseek-coder-1.3b-base.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":1.4,"filename":"deepseek-coder-1.3b-base.Q8_0.gguf","url":f"{HF}/mradermacher/deepseek-coder-1.3b-base-GGUF/resolve/main/deepseek-coder-1.3b-base.Q8_0.gguf" },
                ]},
                { "name": "DeepSeek Coder 1.3B Instruct", "code": True, "released": "2023-10", "quants": [
                    { "tag":"Q4_K_M","gb":0.9,"filename":"deepseek-coder-1.3b-instruct.Q4_K_M.gguf","url":f"{HF}/mradermacher/deepseek-coder-1.3b-instruct-GGUF/resolve/main/deepseek-coder-1.3b-instruct.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":1.0,"filename":"deepseek-coder-1.3b-instruct.Q5_K_M.gguf","url":f"{HF}/mradermacher/deepseek-coder-1.3b-instruct-GGUF/resolve/main/deepseek-coder-1.3b-instruct.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":1.2,"filename":"deepseek-coder-1.3b-instruct.Q6_K.gguf","url":f"{HF}/mradermacher/deepseek-coder-1.3b-instruct-GGUF/resolve/main/deepseek-coder-1.3b-instruct.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":1.4,"filename":"deepseek-coder-1.3b-instruct.Q8_0.gguf","url":f"{HF}/mradermacher/deepseek-coder-1.3b-instruct-GGUF/resolve/main/deepseek-coder-1.3b-instruct.Q8_0.gguf" },
                ]},
                { "name": "DeepSeek Coder 33B Base", "base": True, "code": True, "released": "2023-10", "quants": [
                    { "tag":"Q4_K_M","gb":19.9,"filename":"deepseek-coder-33b-base.Q4_K_M.gguf","url":f"{HF}/mradermacher/deepseek-coder-33b-base-GGUF/resolve/main/deepseek-coder-33b-base.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":23.5,"filename":"deepseek-coder-33b-base.Q5_K_M.gguf","url":f"{HF}/mradermacher/deepseek-coder-33b-base-GGUF/resolve/main/deepseek-coder-33b-base.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":27.4,"filename":"deepseek-coder-33b-base.Q6_K.gguf","url":f"{HF}/mradermacher/deepseek-coder-33b-base-GGUF/resolve/main/deepseek-coder-33b-base.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":35.4,"filename":"deepseek-coder-33b-base.Q8_0.gguf","url":f"{HF}/mradermacher/deepseek-coder-33b-base-GGUF/resolve/main/deepseek-coder-33b-base.Q8_0.gguf" },
                ]},
                { "name": "DeepSeek Coder 33B Instruct", "code": True, "released": "2023-11", "quants": [
                    { "tag":"Q4_K_M","gb":19.9,"filename":"deepseek-coder-33b-instruct.Q4_K_M.gguf","url":f"{HF}/mradermacher/deepseek-coder-33b-instruct-GGUF/resolve/main/deepseek-coder-33b-instruct.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":23.5,"filename":"deepseek-coder-33b-instruct.Q5_K_M.gguf","url":f"{HF}/mradermacher/deepseek-coder-33b-instruct-GGUF/resolve/main/deepseek-coder-33b-instruct.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":27.4,"filename":"deepseek-coder-33b-instruct.Q6_K.gguf","url":f"{HF}/mradermacher/deepseek-coder-33b-instruct-GGUF/resolve/main/deepseek-coder-33b-instruct.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":35.4,"filename":"deepseek-coder-33b-instruct.Q8_0.gguf","url":f"{HF}/mradermacher/deepseek-coder-33b-instruct-GGUF/resolve/main/deepseek-coder-33b-instruct.Q8_0.gguf" },
                ]},
                { "name": "DeepSeek Coder 6.7B Base", "base": True, "code": True, "released": "2023-10", "quants": [
                    { "tag":"Q4_K_M","gb":4.1,"filename":"deepseek-coder-6.7b-base.Q4_K_M.gguf","url":f"{HF}/mradermacher/deepseek-coder-6.7b-base-GGUF/resolve/main/deepseek-coder-6.7b-base.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":4.8,"filename":"deepseek-coder-6.7b-base.Q5_K_M.gguf","url":f"{HF}/mradermacher/deepseek-coder-6.7b-base-GGUF/resolve/main/deepseek-coder-6.7b-base.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":5.5,"filename":"deepseek-coder-6.7b-base.Q6_K.gguf","url":f"{HF}/mradermacher/deepseek-coder-6.7b-base-GGUF/resolve/main/deepseek-coder-6.7b-base.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":7.2,"filename":"deepseek-coder-6.7b-base.Q8_0.gguf","url":f"{HF}/mradermacher/deepseek-coder-6.7b-base-GGUF/resolve/main/deepseek-coder-6.7b-base.Q8_0.gguf" },
                ]},
                { "name": "DeepSeek Coder 6.7B Instruct", "code": True, "released": "2023-10", "quants": [
                    { "tag":"Q4_K_M","gb":4.1,"filename":"deepseek-coder-6.7b-instruct.Q4_K_M.gguf","url":f"{HF}/mradermacher/deepseek-coder-6.7b-instruct-GGUF/resolve/main/deepseek-coder-6.7b-instruct.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":4.8,"filename":"deepseek-coder-6.7b-instruct.Q5_K_M.gguf","url":f"{HF}/mradermacher/deepseek-coder-6.7b-instruct-GGUF/resolve/main/deepseek-coder-6.7b-instruct.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":5.5,"filename":"deepseek-coder-6.7b-instruct.Q6_K.gguf","url":f"{HF}/mradermacher/deepseek-coder-6.7b-instruct-GGUF/resolve/main/deepseek-coder-6.7b-instruct.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":7.2,"filename":"deepseek-coder-6.7b-instruct.Q8_0.gguf","url":f"{HF}/mradermacher/deepseek-coder-6.7b-instruct-GGUF/resolve/main/deepseek-coder-6.7b-instruct.Q8_0.gguf" },
                ]},
                { "name": "DeepSeek Coder 7B Base v1.5", "base": True, "code": True, "released": "2024-01", "quants": [
                    { "tag":"Q4_K_M","gb":4.2,"filename":"deepseek-coder-7b-base-v1.5.Q4_K_M.gguf","url":f"{HF}/mradermacher/deepseek-coder-7b-base-v1.5-GGUF/resolve/main/deepseek-coder-7b-base-v1.5.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":4.9,"filename":"deepseek-coder-7b-base-v1.5.Q5_K_M.gguf","url":f"{HF}/mradermacher/deepseek-coder-7b-base-v1.5-GGUF/resolve/main/deepseek-coder-7b-base-v1.5.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":5.7,"filename":"deepseek-coder-7b-base-v1.5.Q6_K.gguf","url":f"{HF}/mradermacher/deepseek-coder-7b-base-v1.5-GGUF/resolve/main/deepseek-coder-7b-base-v1.5.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":7.3,"filename":"deepseek-coder-7b-base-v1.5.Q8_0.gguf","url":f"{HF}/mradermacher/deepseek-coder-7b-base-v1.5-GGUF/resolve/main/deepseek-coder-7b-base-v1.5.Q8_0.gguf" },
                ]},
                { "name": "DeepSeek Coder 7B Instruct v1.5", "code": True, "released": "2024-01", "quants": [
                    { "tag":"Q4_K_M","gb":4.2,"filename":"deepseek-coder-7b-instruct-v1.5.Q4_K_M.gguf","url":f"{HF}/mradermacher/deepseek-coder-7b-instruct-v1.5-GGUF/resolve/main/deepseek-coder-7b-instruct-v1.5.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":4.9,"filename":"deepseek-coder-7b-instruct-v1.5.Q5_K_M.gguf","url":f"{HF}/mradermacher/deepseek-coder-7b-instruct-v1.5-GGUF/resolve/main/deepseek-coder-7b-instruct-v1.5.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":5.7,"filename":"deepseek-coder-7b-instruct-v1.5.Q6_K.gguf","url":f"{HF}/mradermacher/deepseek-coder-7b-instruct-v1.5-GGUF/resolve/main/deepseek-coder-7b-instruct-v1.5.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":7.3,"filename":"deepseek-coder-7b-instruct-v1.5.Q8_0.gguf","url":f"{HF}/mradermacher/deepseek-coder-7b-instruct-v1.5-GGUF/resolve/main/deepseek-coder-7b-instruct-v1.5.Q8_0.gguf" },
                ]},
                { "name": "DeepSeek LLM 67B Base", "base": True, "released": "2023-11", "quants": [
                    { "tag":"Q3_K_M","gb":32.7,"filename":"deepseek-llm-67b-base.Q3_K_M.gguf","url":f"{HF}/mradermacher/deepseek-llm-67b-base-GGUF/resolve/main/deepseek-llm-67b-base.Q3_K_M.gguf" },
                    { "tag":"Q4_K_M","gb":40.4,"filename":"deepseek-llm-67b-base.Q4_K_M.gguf","url":f"{HF}/mradermacher/deepseek-llm-67b-base-GGUF/resolve/main/deepseek-llm-67b-base.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":47.7,"filename":"deepseek-llm-67b-base.Q5_K_M.gguf","url":f"{HF}/mradermacher/deepseek-llm-67b-base-GGUF/resolve/main/deepseek-llm-67b-base.Q5_K_M.gguf" },
                ]},
                { "name": "DeepSeek LLM 67B Chat", "released": "2023-11", "quants": [
                    { "tag":"Q3_K_M","gb":32.7,"filename":"deepseek-llm-67b-chat.Q3_K_M.gguf","url":f"{HF}/mradermacher/deepseek-llm-67b-chat-GGUF/resolve/main/deepseek-llm-67b-chat.Q3_K_M.gguf" },
                    { "tag":"Q4_K_M","gb":40.4,"filename":"deepseek-llm-67b-chat.Q4_K_M.gguf","url":f"{HF}/mradermacher/deepseek-llm-67b-chat-GGUF/resolve/main/deepseek-llm-67b-chat.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":47.7,"filename":"deepseek-llm-67b-chat.Q5_K_M.gguf","url":f"{HF}/mradermacher/deepseek-llm-67b-chat-GGUF/resolve/main/deepseek-llm-67b-chat.Q5_K_M.gguf" },
                ]},
                { "name": "DeepSeek LLM 7B Base", "base": True, "released": "2023-11", "quants": [
                    { "tag":"Q4_K_M","gb":4.2,"filename":"deepseek-llm-7b-base.Q4_K_M.gguf","url":f"{HF}/mradermacher/deepseek-llm-7b-base-GGUF/resolve/main/deepseek-llm-7b-base.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":4.9,"filename":"deepseek-llm-7b-base.Q5_K_M.gguf","url":f"{HF}/mradermacher/deepseek-llm-7b-base-GGUF/resolve/main/deepseek-llm-7b-base.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":5.7,"filename":"deepseek-llm-7b-base.Q6_K.gguf","url":f"{HF}/mradermacher/deepseek-llm-7b-base-GGUF/resolve/main/deepseek-llm-7b-base.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":7.3,"filename":"deepseek-llm-7b-base.Q8_0.gguf","url":f"{HF}/mradermacher/deepseek-llm-7b-base-GGUF/resolve/main/deepseek-llm-7b-base.Q8_0.gguf" },
                ]},
                { "name": "DeepSeek LLM 7B Chat", "released": "2023-11", "quants": [
                    { "tag":"Q4_K_M","gb":4.2,"filename":"deepseek-llm-7b-chat.Q4_K_M.gguf","url":f"{HF}/mradermacher/deepseek-llm-7b-chat-GGUF/resolve/main/deepseek-llm-7b-chat.Q4_K_M.gguf" },
                    { "tag":"Q5_K_M","gb":4.9,"filename":"deepseek-llm-7b-chat.Q5_K_M.gguf","url":f"{HF}/mradermacher/deepseek-llm-7b-chat-GGUF/resolve/main/deepseek-llm-7b-chat.Q5_K_M.gguf" },
                    { "tag":"Q6_K",  "gb":5.7,"filename":"deepseek-llm-7b-chat.Q6_K.gguf","url":f"{HF}/mradermacher/deepseek-llm-7b-chat-GGUF/resolve/main/deepseek-llm-7b-chat.Q6_K.gguf" },
                    { "tag":"Q8_0",  "gb":7.3,"filename":"deepseek-llm-7b-chat.Q8_0.gguf","url":f"{HF}/mradermacher/deepseek-llm-7b-chat-GGUF/resolve/main/deepseek-llm-7b-chat.Q8_0.gguf" },
                ]},
            ]},
        ]

    # ───────────────────────────────────────────────────────────────────
    #  MODEL LIBRARY — discovery page
    #  (hardware card → picks for you → intent tags → card grid)
    # ───────────────────────────────────────────────────────────────────
    _FIT_META = {
        "gpu":   ("GPU'da hızlı",             "#4ade80"),
        "cpu":   ("Çalışır · yavaş olabilir", "#fbbf24"),
        "tight": ("Sınırda",                  "#fb923c"),
        "big":   ("Bilgisayarına büyük",      "#f87171"),
    }
    _FIT_RANK = {"gpu": 0, "unknown": 0, "cpu": 1, "tight": 2, "big": 3}
    _QUANT_QUALITY = {"Q8_0": 8, "Q6_K": 6, "Q5_K_M": 5, "Q5_K_S": 5, "Q4_K_M": 4, "Q4_K_S": 4, "Q4_0": 4}
    _INTENTS = [
        ("for_you",   "Sana uygun",     "star"),
        ("all",       "Hepsi",          "layers"),
        ("fast",      "Hızlı & hafif",  "zap"),
        ("code",      "Kod",            "code-2"),
        ("reason",    "Akıl yürütme",   "brain"),
        ("vision",    "Görsel anlama",  "eye"),
        ("tr",        "Türkçe",         "globe"),
        ("big",       "Güçlü modeller", "award"),
        ("base",      "Base modeller",  "square"),
        ("installed", "İndirilenler",   "download"),
    ]
    _SORTS = [
        ("recommended", "Önerilen"),
        ("newest",      "En yeni"),
        ("popular",     "En popüler"),
        ("size_asc",    "Boyut: küçükten büyüğe"),
        ("size_desc",   "Boyut: büyükten küçüğe"),
        ("name",        "A → Z"),
    ]

    def _library_hw(self):
        cached = getattr(self, "_library_hw_cache", None)
        if cached is not None:
            return cached
        ram = vram = 0.0
        gpu = cpu = ""
        threads = os.cpu_count() or 0
        try:
            prof = self._get_system_profile()
            ram = float(prof.get("ram_gb") or 0)
            vram = float(prof.get("gpu_vram_gb") or 0)
            gpu = prof.get("gpu_name") or ""
            cpu = prof.get("cpu_name") or ""
            threads = prof.get("cpu_threads") or threads
        except Exception:
            pass
        if HAS_PYNVML:
            try:
                handle = pynvml.nvmlDeviceGetHandleByIndex(0)
                vram = pynvml.nvmlDeviceGetMemoryInfo(handle).total / (1024 ** 3)
                nm = pynvml.nvmlDeviceGetName(handle)
                gpu = nm.decode("utf-8", "ignore") if isinstance(nm, bytes) else str(nm)
            except Exception:
                pass
        if not ram and HAS_PSUTIL:
            try:
                ram = psutil.virtual_memory().total / (1024 ** 3)
            except Exception:
                pass
        gpu = re.sub(r"^(NVIDIA|AMD)\s+(GeForce\s+)?", "", gpu).strip()
        self._library_hw_cache = {"ram": ram, "vram": vram, "gpu": gpu, "cpu": cpu, "threads": threads,
                                  "cores": _physical_cores(), "gpu_ok": _gpu_offload_available()}
        return self._library_hw_cache

    def _quant_fit(self, gb):
        hw = self._library_hw()
        ram = hw["ram"]
        vram = hw["vram"] if hw["gpu_ok"] else 0.0     # a card that this install cannot use does not count
        if not ram and not vram:
            return "unknown"
        need = gb * 1.08 + 0.9 + _context_extra_gb(gb)     # model + context (KV cache) + a small margin
        if vram >= 2 and need <= vram * 0.95:
            return "gpu"
        on_gpu = vram * 0.95 if vram >= 2 else 0.0     # model layers that do not fit are split between card and RAM
        if ram and need <= ram * 0.65 + on_gpu:
            # If too much is left to the CPU for its core count, answers come very slowly
            return "tight" if need - on_gpu > hw["cores"] * 1.5 else "cpu"
        if ram and need <= ram * 0.85 + on_gpu:
            return "tight"
        return "big"

    def _recommended_quant(self, model):
        quants = model["quants"]
        if not quants:
            return None
        scored = [(q, self._quant_fit(q["gb"])) for q in quants]
        best_rank = min(self._FIT_RANK[f] for _, f in scored)
        pool = [q for q, f in scored if self._FIT_RANK[f] == best_rank]
        hw = self._library_hw()
        cap = hw["vram"] if (best_rank == 0 and hw["vram"] and hw["gpu_ok"]) else (hw["ram"] or 0)

        def quality(q):
            return self._QUANT_QUALITY.get(q["tag"], 2)

        good = [q for q in pool if quality(q) >= 4]
        roomy = [q for q in good if cap and q["gb"] * 1.08 + 0.9 <= cap * 0.7 and quality(q) <= 6]
        if roomy:
            return max(roomy, key=lambda q: (quality(q), q["gb"]))
        q4 = [q for q in good if q["tag"] == "Q4_K_M"]
        if q4:
            return q4[0]
        return min(pool, key=lambda q: q["gb"])

    def _library_entries(self):
        entries = []
        for company in self._model_catalog():
            for model in company["models"]:
                if not model["quants"]:
                    continue
                param_str = self._extract_param_size(model["name"])
                param_b = self._param_size_to_billions(param_str)
                min_gb = min(q["gb"] for q in model["quants"])
                power = param_b if param_b else min_gb / 0.6
                rq = self._recommended_quant(model)
                fit = self._quant_fit(rq["gb"]) if rq else "unknown"
                repo_id = self._hf_repo_id_from_url(model["quants"][0]["url"])
                info = self._hf_info_cache.get(repo_id) if repo_id else None
                name_l = model["name"].lower()
                entries.append({
                    "model": model, "company": company, "name": model["name"],
                    "param_str": param_str, "param_b": param_b, "power": power,
                    "quant": rq, "fit": fit,
                    "installed": any(os.path.exists(os.path.join(AI_MODELS_DIR, q["filename"])) for q in model["quants"]),
                    "downloads": (info or {}).get("downloads"),
                    "langs": set((info or {}).get("languages", [])),
                    "is_base": model.get("base", False),
                    "is_vision": bool(model.get("vision")),
                    "released": int(model.get("released", "").replace("-", "") or 0),  # 2025-04 → 202504
                    "is_code": model.get("code", "coder" in name_l),
                    "is_reason": model.get("reason", any(k in name_l for k in ("r1", "qwq", "reasoning"))),
                })
        return entries

    def _entry_matches_intent(self, e, intent):
        fit_ok = e["fit"] in ("gpu", "cpu", "unknown")
        if intent == "for_you":
            return fit_ok and not e["is_base"]
        if intent == "all":
            return True
        if intent == "fast":
            return fit_ok and e["power"] <= 4.5 and not e["is_base"]
        if intent == "vision":
            return e["is_vision"]
        if intent == "base":
            return e["is_base"]
        if intent == "code":
            return e["is_code"]
        if intent == "reason":
            return e["is_reason"]
        if intent == "tr":
            return "tr" in e["langs"]
        if intent == "big":
            return e["power"] >= 14
        if intent == "installed":
            return e["installed"]
        return True

    def _entry_haystack(self, e):
        parts = [e["name"].lower(), e["company"]["name"].lower()]
        if e["is_code"]:
            parts.append("kod code coder yazılım")
        if e["is_reason"]:
            parts.append("akıl yürütme reasoning düşünme thinking")
        if "tr" in e["langs"]:
            parts.append("türkçe turkce turkish")
        if e["power"] <= 4.5:
            parts.append("hızlı hafif küçük fast light small")
        if e["installed"]:
            parts.append("yüklü indirilen installed downloaded")
        parts.append("base ham temel" if e["is_base"] else "instruct sohbet chat")
        if e["is_vision"]:
            parts.append("görsel resim fotoğraf ekran görüntüsü image vision")
        return " ".join(parts)

    def _filtered_entries(self, entries):
        query = self._company_search_input.text().strip().lower() if hasattr(self, "_company_search_input") else ""
        words = query.split()
        _, _, lo, hi = next(b for b in self._param_buckets() if b[0] == self._filter_param_bucket)
        lang_filter_active = (hasattr(self, "_filter_languages") and hasattr(self, "_available_languages")
                              and self._filter_languages != self._available_languages)
        out = []
        for e in entries:
            if not self._entry_matches_intent(e, self._library_intent):
                continue
            if e["company"]["name"] not in self._filter_companies:
                continue
            if words:
                hay = self._entry_haystack(e)
                if not all(w in hay for w in words):
                    continue
            if self._filter_param_bucket != "all":
                size = e["param_b"]
                if size is None:
                    continue
                if lo is not None and size < lo:
                    continue
                if hi is not None and size >= hi:
                    continue
            if lang_filter_active and not (e["langs"] & self._filter_languages):
                continue
            out.append(e)
        return out

    def _sorted_entries(self, items):
        mode = self._library_sort
        rank = lambda e: self._FIT_RANK.get(e["fit"], 3)
        dl = lambda e: e["downloads"] or 0
        if mode == "popular":
            key = lambda e: (-dl(e), rank(e), -e["power"])
        elif mode == "size_asc":
            key = lambda e: (e["power"], rank(e))
        elif mode == "size_desc":
            key = lambda e: (-e["power"], rank(e))
        elif mode == "name":
            key = lambda e: e["name"].lower()
        elif mode == "newest":
            key = lambda e: (-e["released"], rank(e), -e["power"])
        else:
            key = lambda e: (rank(e), -e["power"], -e["released"], -dl(e))
        return sorted(items, key=key)

    # ── small components ──
    def _pill_label(self, text, fg, bg, size=10):
        lbl = QLabel(text)
        lbl.setAlignment(Qt.AlignCenter)
        lbl.setStyleSheet(
            f"color:{fg};background:{bg};border-radius:9px;padding:2px 9px;"
            f"font-size:{size}px;font-weight:bold;"
        )
        return lbl

    def _fit_badge(self, fit):
        if fit not in self._FIT_META:
            return None
        text, color = self._FIT_META[fit]
        text = L(text)
        lbl = QLabel(f"●  {text}")
        lbl.setStyleSheet(f"color:{color};font-size:11px;font-weight:bold;background:transparent;")
        return lbl

    def _format_count(self, n):
        if n is None:
            return ""
        if n >= 1_000_000:
            return f"{n / 1_000_000:.1f}M"
        if n >= 1_000:
            return f"{n / 1_000:.0f}K"
        return str(n)

    def _style_pill_button(self, btn, active=False):
        btn.setFixedHeight(34)
        if active:
            btn.setStyleSheet(
                "QPushButton{background:rgba(59,130,246,0.22);color:#cfe0ff;border:1px solid #3b82f6;"
                "border-radius:17px;padding:0 16px;font-size:12px;}"
            )
        else:
            btn.setStyleSheet(
                "QPushButton{background:rgba(255,255,255,0.06);color:#c8c8c8;"
                "border:1px solid rgba(255,255,255,0.10);border-radius:17px;padding:0 16px;font-size:12px;}"
                "QPushButton:hover{background:rgba(255,255,255,0.10);}"
            )

    # ── intent tags ──
    def _rebuild_intent_chips(self, entries):
        self._clear_layout_deep(self._intent_flow)
        self._intent_buttons = {}
        ready = getattr(self, "_library_langs_ready", False)
        for key, label, icon in self._INTENTS:
            if key == "tr" and not ready:
                count = "…"
            else:
                count = str(sum(1 for e in entries if self._entry_matches_intent(e, key)))
            btn = QPushButton(f"{L(label).replace('&', '&&')}   {count}")
            btn.setCursor(Qt.PointingHandCursor)
            btn.setIconSize(QSize(14, 14))
            btn.clicked.connect(lambda _, k=key: self._on_intent_selected(k))
            self._intent_flow.addWidget(btn)
            self._intent_buttons[key] = (btn, icon)
        self._restyle_intent_chips()

    def _restyle_intent_chips(self):
        for key, (btn, icon) in self._intent_buttons.items():
            active = key == self._library_intent
            btn.setFixedHeight(34)
            if active:
                btn.setIcon(_svg_icon(icon, 14, "#ffffff"))
                btn.setStyleSheet(
                    "QPushButton{background:#3b82f6;color:white;border:none;border-radius:17px;"
                    "padding:0 16px;font-size:12px;font-weight:bold;}"
                )
            else:
                btn.setIcon(_svg_icon(icon, 14, "#c8c8c8"))
                btn.setStyleSheet(
                    "QPushButton{background:rgba(255,255,255,0.06);color:#c8c8c8;"
                    "border:1px solid rgba(255,255,255,0.10);border-radius:17px;padding:0 16px;font-size:12px;}"
                    "QPushButton:hover{background:rgba(255,255,255,0.10);}"
                )

    def _on_intent_selected(self, key):
        self._library_intent = key
        self._restyle_intent_chips()
        self._refresh_filtered_results()

    # ── hardware card ──
    def _build_library_hero(self, entries):
        hw = self._library_hw()
        known = bool(hw["ram"] or hw["vram"])
        frame = QFrame()
        frame.setObjectName("reco_hero")
        frame.setStyleSheet(
            "#reco_hero{background:qlineargradient(x1:0,y1:0,x2:1,y2:1,"
            "stop:0 rgba(59,130,246,0.24),stop:0.6 rgba(59,130,246,0.08),stop:1 #242424);"
            "border:1px solid rgba(255,255,255,0.10);border-radius:18px;}"
        )
        lay = QHBoxLayout(frame)
        lay.setContentsMargins(24, 20, 26, 20)
        lay.setSpacing(18)

        icon = SvgLabel("monitor", 38, "#8ab4ff")
        lay.addWidget(icon, 0, Qt.AlignTop)

        left = QVBoxLayout()
        left.setSpacing(6)
        cap = QLabel(L("BİLGİSAYARIN"))
        cap.setStyleSheet("color:#8ab4ff;font-size:10px;font-weight:bold;letter-spacing:1px;background:transparent;")
        left.addWidget(cap)
        name_text = hw["gpu"] or hw["cpu"] or L("Donanım bilgisi algılanamadı")
        name = QLabel(name_text)
        name.setWordWrap(True)
        name.setStyleSheet("color:#ffffff;font-size:17px;font-weight:bold;background:transparent;")
        left.addWidget(name)
        chips = QHBoxLayout()
        chips.setSpacing(6)
        if hw["vram"]:
            chips.addWidget(self._pill_label(f"{hw['vram']:.0f} GB VRAM", "#cfe0ff", "rgba(59,130,246,0.16)", 11))
        if hw["ram"]:
            chips.addWidget(self._pill_label(f"{hw['ram']:.0f} GB RAM", "#cfe0ff", "rgba(59,130,246,0.16)", 11))
        if hw["threads"]:
            chips.addWidget(self._pill_label(L("{0} iş parçacığı").format(hw['threads']), "#cfe0ff", "rgba(59,130,246,0.16)", 11))
        if hw["gpu"] and not hw["gpu_ok"]:
            chips.addWidget(self._pill_label(L("Bu kurulum GPU kullanmıyor"), "#fbbf24", "rgba(251,191,36,0.14)", 11))
        chips.addStretch()
        left.addLayout(chips)
        lay.addLayout(left, 1)

        right = QVBoxLayout()
        right.setSpacing(4)
        if known and entries:
            gpu_entries = [e for e in entries if e["fit"] == "gpu"]
            fit_entries = [e for e in entries if e["fit"] in ("gpu", "cpu")]
            if gpu_entries:
                best = max(gpu_entries, key=lambda e: e["power"])
                headline = L("~{0}'a kadar").format(best['param_str'] or str(round(best['power'])) + 'B')
                sub = L("model GPU'nda rahatça çalışır")
            elif fit_entries:
                best = max(fit_entries, key=lambda e: e["power"])
                headline = L("~{0}'a kadar").format(best['param_str'] or str(round(best['power'])) + 'B')
                sub = L("model RAM ile çalışır (yavaş olabilir)")
            else:
                headline, sub = L("Küçük modeller"), L("bu bilgisayar için en uygunları")
            big = QLabel(headline)
            big.setAlignment(Qt.AlignRight)
            big.setStyleSheet("color:#4ade80;font-size:22px;font-weight:bold;background:transparent;")
            right.addWidget(big)
            sm = QLabel(sub)
            sm.setAlignment(Qt.AlignRight)
            sm.setStyleSheet("color:#9a9a9a;font-size:11px;background:transparent;")
            right.addWidget(sm)
            bar = QProgressBar()
            bar.setRange(0, 100)
            bar.setValue(int(len(fit_entries) / len(entries) * 100))
            bar.setTextVisible(False)
            bar.setFixedHeight(6)
            bar.setFixedWidth(210)
            bar.setStyleSheet(
                "QProgressBar{background:rgba(255,255,255,0.10);border:none;border-radius:3px;}"
                "QProgressBar::chunk{background:#4ade80;border-radius:3px;}"
            )
            right.addSpacing(4)
            right.addWidget(bar, 0, Qt.AlignRight)
            cnt = QLabel(L("{0} / {1} model bilgisayarına uygun").format(len(fit_entries), len(entries)))
            cnt.setAlignment(Qt.AlignRight)
            cnt.setStyleSheet("color:#9a9a9a;font-size:11px;background:transparent;")
            right.addWidget(cnt)
        else:
            note = QLabel(L("Donanımın algılanamadı — tüm modeller listeleniyor"))
            note.setWordWrap(True)
            note.setAlignment(Qt.AlignRight)
            note.setStyleSheet("color:#9a9a9a;font-size:12px;background:transparent;")
            right.addWidget(note)
        right.addStretch()
        lay.addLayout(right)
        return frame

    # ── picks for you ──
    def _compute_picks(self, entries):
        fit_ok = [e for e in entries if e["fit"] in ("gpu", "cpu", "unknown") and not e["is_base"]]
        if not fit_ok:
            return []
        hw = self._library_hw()
        rank = lambda e: self._FIT_RANK.get(e["fit"], 3)
        dl = lambda e: e["downloads"] or 0

        def base_reason(e):
            if e["fit"] == "gpu":
                return L("{0} belleğine ({1:.0f} GB) sığar, tamamen GPU'da çalışır.").format(hw['gpu'] or 'GPU', hw['vram'])
            if e["fit"] == "cpu" and not hw["gpu_ok"]:
                return L("{0:.0f} GB RAM'inle işlemcide çalışır.").format(hw['ram'])
            if e["fit"] == "cpu":
                return L("{0:.0f} GB RAM'inle çalışır; GPU'ya sığmadığı için biraz yavaş olabilir.").format(hw['ram'])
            return L("Birçok bilgisayarda sorunsuz çalışır.")

        picks, used = [], set()

        def take(cands, badge, extra):
            for e in cands:
                if e["name"] in used:
                    continue
                used.add(e["name"])
                picks.append((e, badge, f"{extra} {base_reason(e)}"))
                return

        take(sorted(fit_ok, key=lambda e: (rank(e), -e["power"], -e["released"], -dl(e))),
             L("EN GÜÇLÜ SEÇENEK"), L("Bilgisayarına sığan en yetenekli model."))
        take(sorted([e for e in fit_ok if e["power"] <= 4.5], key=lambda e: (rank(e), -e["power"], -e["released"], -dl(e))),
             L("HIZLI & HAFİF"), L("Küçük boyutuyla anında cevap verir."))
        take(sorted([e for e in fit_ok if e["is_code"]], key=lambda e: (rank(e), -e["power"], -e["released"], -dl(e))),
             L("KOD İÇİN"), L("Kod yazma ve açıklama için geliştirilmiş."))
        take(sorted([e for e in fit_ok if "tr" in e["langs"]], key=lambda e: (rank(e), -e["power"], -e["released"], -dl(e))),
             L("TÜRKÇE İÇİN"), L("Hugging Face model kartında Türkçe desteği belirtilmiş."))
        take(sorted([e for e in fit_ok if e["is_reason"]], key=lambda e: (rank(e), -e["power"], -e["released"], -dl(e))),
             L("AKIL YÜRÜTME"), L("Adım adım düşünerek cevap verir."))
        return picks[:4]

    def _build_library_picks(self, picks):
        self._clear_layout_deep(self._library_picks_lay)
        self._library_featured_cards = {}
        if not picks:
            return
        head = QVBoxLayout()
        head.setSpacing(2)
        t = QLabel(L("Senin için seçtiklerimiz"))
        t.setStyleSheet("font-size:15px;font-weight:bold;background:transparent;")
        s = QLabel(L("Bilgisayarına ve kullanım amaçlarına göre elle seçildi"))
        s.setStyleSheet("font-size:11px;color:#9a9a9a;background:transparent;")
        head.addWidget(t)
        head.addWidget(s)
        self._library_picks_lay.addLayout(head)
        box = QWidget()
        box.setStyleSheet("background:transparent;")
        flow = FlowLayout(box, margin=0, spacing=14)
        for e, badge, reason in picks:
            card = self._build_library_card(e, featured=True, badge=badge, reason=reason)
            flow.addWidget(card)
            self._library_featured_cards[e["name"]] = card
        self._library_picks_lay.addWidget(box)

    # ── cards ──
    def _style_library_card(self, card, color, selected, featured):
        qc = QColor(color)
        if featured:
            bg = (f"qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 rgba({qc.red()},{qc.green()},{qc.blue()},0.20),"
                  "stop:1 #1a1a1a)")
        else:
            bg = "#242424"
        if selected:
            card.setStyleSheet(f"#reco_card{{background:{bg};border:2px solid {color};border-radius:16px;}}")
        else:
            card.setStyleSheet(
                f"#reco_card{{background:{bg};border:1px solid rgba(255,255,255,0.10);border-radius:16px;}}"
                f"#reco_card:hover{{border:1px solid {color};}}"
            )

    def _build_library_card(self, e, featured=False, badge=None, reason=None):
        company, model = e["company"], e["model"]
        color = SETTINGS_ACCENT  # the brand colour stays on the logo only
        card = QFrame()
        card.setObjectName("reco_card")
        card.setCursor(Qt.PointingHandCursor)
        card.setFixedWidth(412 if featured else 316)
        card.setMinimumHeight(186 if featured else 190)
        lay = QVBoxLayout(card)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(6)

        top = QHBoxLayout()
        top.setSpacing(8)
        top.addWidget(self._company_badge(company, 30 if featured else 26, 10))
        co = QLabel(company["name"])
        co.setStyleSheet("color:#9a9a9a;font-size:11px;background:transparent;")
        top.addWidget(co)
        top.addStretch()
        if featured and badge:
            top.addWidget(self._pill_label(badge, color, f"rgba({QColor(color).red()},{QColor(color).green()},{QColor(color).blue()},0.18)", 9))
        elif e["installed"]:
            top.addWidget(self._pill_label(L("✓ Yüklü"), "#4ade80", "rgba(74,222,128,0.15)", 10))
        lay.addLayout(top)

        name = QLabel(model["name"])
        name.setWordWrap(True)
        name.setStyleSheet(f"color:#ffffff;font-size:{16 if featured else 14}px;font-weight:bold;background:transparent;")
        lay.addWidget(name)

        if featured and reason:
            rl = QLabel(reason)
            rl.setWordWrap(True)
            rl.setStyleSheet("color:#c8c8c8;font-size:11px;background:transparent;")
            lay.addWidget(rl)
        else:
            info = QHBoxLayout()
            info.setSpacing(6)
            if e["param_str"]:
                info.addWidget(self._pill_label(e["param_str"], "#c8c8c8", "rgba(255,255,255,0.10)"))
            if e["downloads"]:
                info.addWidget(self._pill_label(f"↓ {self._format_count(e['downloads'])}", "#9a9a9a", "rgba(255,255,255,0.06)"))
            if e["is_vision"]:
                vision_pill = self._pill_label(L("Görsel"), "#67e8f9", "rgba(103,232,249,0.14)")
                vision_pill.setToolTip(L("Resimleri görebilir: ekran görüntüsü, fotoğraf veya belge resmi ekleyip soru sorabilirsin."))
                info.addWidget(vision_pill)
            if e["is_base"]:
                base_pill = self._pill_label("Base", "#c8c8c8", "rgba(255,255,255,0.06)")
                base_pill.setToolTip(L("Ham (base) model: sohbet için eğitilmedi, metni devam ettirir. "
                                       "İnce ayar ve deney için uygundur; sohbet için Instruct sürümünü seç."))
                info.addWidget(base_pill)
            if e["is_code"]:
                info.addWidget(self._pill_label(L("Kod"), "#8ab4ff", "rgba(59,130,246,0.16)"))
            elif e["is_reason"]:
                info.addWidget(self._pill_label(L("Akıl yürütme"), "#c4a8ff", "rgba(167,139,250,0.16)"))
            elif "tr" in e["langs"]:
                info.addWidget(self._pill_label("TR", "#ffb86b", "rgba(255,160,60,0.16)"))
            info.addStretch()
            lay.addLayout(info)

        fit = self._fit_badge(e["fit"])
        if fit is not None:
            lay.addWidget(fit)
        lay.addStretch()
        if e["quant"]:
            lay.addWidget(self._build_quant_row(e["quant"], model, company, compact=True))

        card._lib_color = color
        card._lib_featured = featured
        card.mousePressEvent = lambda ev, m=model, c=company: self._open_model_detail(m, c)
        self._style_library_card(card, color, e["name"] == self._selected_model_name and not self._model_detail_panel.isHidden(), featured)
        return card

    def _library_get_card(self, e):
        card = self._library_card_cache.get(e["name"])
        if card is None or _qt_deleted(card):
            card = self._build_library_card(e)
            self._library_card_cache[e["name"]] = card
        return card

    def _invalidate_library_cards(self):
        for card in self._library_card_cache.values():
            if not _qt_deleted(card):
                card.setParent(None)
        self._library_card_cache = {}

    def _set_selected_card(self, name):
        self._selected_model_name = name
        groups = (self._library_card_cache.items(), getattr(self, "_library_featured_cards", {}).items())
        for items in groups:
            for n, card in list(items):
                if _qt_deleted(card):
                    continue
                self._style_library_card(card, card._lib_color, n == name, card._lib_featured)

    # ── refresh ──
    def _active_filter_count(self):
        n = 0
        if self._filter_param_bucket != "all":
            n += 1
        if self._filter_companies != {c["name"] for c in self._model_catalog()}:
            n += 1
        if (hasattr(self, "_available_languages") and hasattr(self, "_filter_languages")
                and self._filter_languages != self._available_languages):
            n += 1
        return n

    def _update_library_toolbar_state(self):
        if not hasattr(self, "_library_sort_btn"):
            return
        self._library_sort_btn.setText(L("Sırala: {0}").format(L(dict(self._SORTS)[self._library_sort])))
        self._style_pill_button(self._library_sort_btn, False)
        n = self._active_filter_count()
        self._library_filter_btn.setText(f"{L('Filtreler')} · {n}" if n else L("Filtreler"))
        self._style_pill_button(self._library_filter_btn, (not self._company_list_widget.isHidden()) or n > 0)

    def _refresh_library_header(self, entries):
        self._clear_layout_deep(self._library_hero_lay)
        self._library_hero_lay.addWidget(self._build_library_hero(entries))
        picks = self._compute_picks(entries)
        self._library_picks_has = bool(picks)
        self._build_library_picks(picks)
        self._rebuild_intent_chips(entries)

    def _refresh_library_all(self, keep_scroll=False):
        if not hasattr(self, "_library_grid"):
            return
        entries = self._library_entries()
        self._invalidate_library_cards()
        self._refresh_library_header(entries)
        self._refresh_filtered_results(keep_scroll=keep_scroll, entries=entries)

    def _refresh_filtered_results(self, keep_scroll=False, entries=None):
        if not hasattr(self, "_library_grid"):
            return
        if entries is None:
            entries = self._library_entries()
        shown = self._sorted_entries(self._filtered_entries(entries))
        sb = self._library_scroll.verticalScrollBar()
        old_scroll = sb.value()

        while self._library_grid.count():
            self._library_grid.takeAt(0)
        shown_names = set()
        for e in shown:
            card = self._library_get_card(e)
            self._library_grid.addWidget(card)
            card.setVisible(True)
            shown_names.add(e["name"])
        for name, card in self._library_card_cache.items():
            if name not in shown_names and not _qt_deleted(card):
                card.setVisible(False)
        # FlowLayout does not lay itself out again when the same cards come back in a new order
        # (sorting): without this the screen kept the old order. The box's real rect is used,
        # the layout's remembered geometry can be stale and narrow.
        self._library_grid.invalidate()
        self._library_grid.setGeometry(self._library_grid_box.contentsRect())

        query = self._company_search_input.text().strip()
        intro = (not query) and self._library_intent == "for_you" and self._active_filter_count() == 0
        self._library_hero_box.setVisible(intro)
        self._library_picks_box.setVisible(intro and getattr(self, "_library_picks_has", False))
        self._library_empty.setVisible(not shown)
        self._library_grid_box.setVisible(bool(shown))

        label = L(dict((k, l) for k, l, _ in self._INTENTS).get(self._library_intent, ""))
        if self._library_intent == "for_you":
            self._library_count_lbl.setText(L("{0} model bilgisayarına uygun").format(len(shown)))
        else:
            self._library_count_lbl.setText(L("{0} model  ·  {1}").format(len(shown), label))
        if not shown:
            if self._library_intent == "installed":
                self._library_empty_lbl.setText(L("Henüz hiç model indirmedin. Bir model seçip İndir'e bas."))
            elif self._library_intent == "tr":
                self._library_empty_lbl.setText(L("Türkçe desteği belirtilen model bulunamadı (dil bilgisi yükleniyor olabilir)."))
            else:
                self._library_empty_lbl.setText(L("Bu seçimlere uyan model bulunamadı."))
        self._update_library_toolbar_state()
        if keep_scroll:
            QTimer.singleShot(0, lambda v=old_scroll: sb.setValue(v))

    def _refresh_library_views(self):
        try:
            if not hasattr(self, "_library_grid"):
                return
            self._refresh_library_all(keep_scroll=True)
            if self._detail_ref and not self._model_detail_panel.isHidden():
                self._show_model_detail(*self._detail_ref)
        except RuntimeError:
            pass

    def _on_bulk_hf_fetch_done(self):
        self._library_langs_ready = True
        self._refresh_language_filter_section()
        try:
            self._refresh_library_all(keep_scroll=True)
        except RuntimeError:
            pass

    # ── detail drawer / toolbar actions ──
    def _open_model_detail(self, model, company):
        self._show_model_detail(model, company)
        if self.recommendations_panel.width() < 1500 and not self._company_list_widget.isHidden():
            self._company_list_widget.setVisible(False)
            self._update_library_toolbar_state()
        self._model_detail_panel.setVisible(True)
        self._model_detail_scroll.verticalScrollBar().setValue(0)
        self._set_selected_card(model["name"])

    def _close_model_detail(self):
        self._model_detail_panel.setVisible(False)
        self._set_selected_card(None)

    def _toggle_library_filters(self):
        opening = self._company_list_widget.isHidden()
        if opening and self.recommendations_panel.width() < 1500 and not self._model_detail_panel.isHidden():
            self._close_model_detail()
        self._company_list_widget.setVisible(opening)
        self._update_library_toolbar_state()

    def _show_library_sort_menu(self):
        menu = QMenu(self)
        menu.setStyleSheet(
            "QMenu{background:#242424;color:#e6e6e6;border:1px solid #3d3d3d;padding:6px;}"
            "QMenu::item{padding:7px 24px 7px 14px;border-radius:6px;}"
            "QMenu::item:selected{background:#3b82f6;color:white;}"
        )
        for key, label in self._SORTS:
            act = menu.addAction(("✓  " if key == self._library_sort else "     ") + L(label))
            act.triggered.connect(lambda _, k=key: self._set_library_sort(k))
        menu.exec(self._library_sort_btn.mapToGlobal(QPoint(0, self._library_sort_btn.height() + 4)))

    def _set_library_sort(self, key):
        self._library_sort = key
        self._refresh_filtered_results()

    def _reset_library_filters(self):
        self._filter_param_bucket = "all"
        self._filter_companies = {c["name"] for c in self._model_catalog()}
        if hasattr(self, "_available_languages"):
            self._filter_languages = set(self._available_languages)
        self._refresh_recommendations_panel(force=True)

    def _reset_library_all(self):
        self._library_intent = "all"
        self._company_search_input.blockSignals(True)
        self._company_search_input.clear()
        self._company_search_input.blockSignals(False)
        self._reset_library_filters()

    _PARAM_TICK_SHORT = {"all": "Tümü", "lt3": "<3B", "3to8": "3–8B", "8to16": "8–16B",
                         "16to32": "16–32B", "32plus": "32B+"}

    def _param_buckets(self):
        return [
            ("all",    "Tümü",         None, None),
            ("lt3",    "< 3B",         None, 3),
            ("3to8",   "3B – 8B",      3,    8),
            ("8to16",  "8B – 16B",     8,    16),
            ("16to32", "16B – 32B",    16,   32),
            ("32plus", "32B ve üzeri", 32,   None),
        ]

    def _param_size_to_billions(self, size_str):
        if not size_str:
            return None
        s = size_str.upper().replace("B", "")
        try:
            if "X" in s:
                a, b = s.split("X")
                return float(a) * float(b)
            return float(s)
        except Exception:
            return None

    _CHIP_ACCENT = "#3b82f6"
    _CHIP_HEIGHT = 28

    def _style_chip_button(self, btn, active, accent=None):
        accent = accent or self._CHIP_ACCENT
        btn.setFixedHeight(self._CHIP_HEIGHT)
        radius = self._CHIP_HEIGHT // 2
        if active:
            btn.setStyleSheet(
                f"QPushButton{{background:{accent};color:white;border:none;"
                f"border-radius:{radius}px;font-size:11px;padding:0 14px;}}"
            )
        else:
            btn.setStyleSheet(
                "QPushButton{background:rgba(255,255,255,0.06);color:#c8c8c8;"
                "border:1px solid rgba(255,255,255,0.10);"
                f"border-radius:{radius}px;font-size:11px;padding:0 14px;}}"
                "QPushButton:hover{background:rgba(255,255,255,0.10);}"
            )

    def _param_slider_qss(self):
        accent = self._CHIP_ACCENT
        return f"""
            QSlider::groove:horizontal {{
                height: 4px; background: rgba(255,255,255,0.10); border-radius: 2px;
            }}
            QSlider::handle:horizontal {{
                width: 16px; height: 16px; margin: -6px 0; border-radius: 8px;
                background: {accent}; border: 2px solid white;
            }}
            QSlider::sub-page:horizontal {{
                background: {accent}; border-radius: 2px;
            }}
        """

    def _build_param_slider(self):
        container = QWidget()
        container.setStyleSheet("background:transparent;")
        col = QVBoxLayout(container)
        col.setContentsMargins(6, 6, 6, 4)
        col.setSpacing(6)

        buckets = self._param_buckets()
        slider = QSlider(Qt.Horizontal)
        slider.setMinimum(0)
        slider.setMaximum(len(buckets) - 1)
        slider.setSingleStep(1)
        slider.setPageStep(1)
        idx = next((i for i, b in enumerate(buckets) if b[0] == self._filter_param_bucket), 0)
        slider.setValue(idx)
        slider.setStyleSheet(self._param_slider_qss())
        slider.setCursor(Qt.PointingHandCursor)
        slider.valueChanged.connect(self._on_param_slider_changed)
        col.addWidget(slider)

        ticks_row = QHBoxLayout()
        ticks_row.setContentsMargins(0, 0, 0, 0)
        ticks_row.setSpacing(0)
        self._param_tick_labels = []
        for key, label, lo, hi in buckets:
            tick_lbl = QLabel(L(self._PARAM_TICK_SHORT.get(key, label)))
            tick_lbl.setToolTip(L(label))
            tick_lbl.setAlignment(Qt.AlignCenter)
            ticks_row.addWidget(tick_lbl)
            self._param_tick_labels.append((key, tick_lbl))
        col.addLayout(ticks_row)
        self._restyle_param_tick_labels()

        self._param_slider = slider
        return container

    def _on_param_slider_changed(self, value):
        buckets = self._param_buckets()
        if 0 <= value < len(buckets):
            self._filter_param_bucket = buckets[value][0]
            self._restyle_param_tick_labels()
            self._refresh_filtered_results()

    def _restyle_param_tick_labels(self):
        for key, lbl in getattr(self, "_param_tick_labels", []):
            active = key == self._filter_param_bucket
            color = self._CHIP_ACCENT if active else current_theme.get("text_muted", "#9a9a9a")
            weight = "bold" if active else "normal"
            lbl.setStyleSheet(f"color:{color};font-size:9px;font-weight:{weight};background:transparent;")

    def _on_company_filter_toggled(self, company_name, state):
        if state:
            self._filter_companies.add(company_name)
        else:
            self._filter_companies.discard(company_name)
        self._refresh_filtered_results()

    def _build_company_chip(self, company):
        btn = QPushButton(company["name"])
        btn.setCursor(Qt.PointingHandCursor)
        btn.setCheckable(True)
        checked = company["name"] in self._filter_companies
        btn.setChecked(checked)
        logo = company.get("logo")
        if logo:
            btn.setIconSize(QSize(14, 14))
            self._set_chip_company_icon(btn, logo, company["color"], checked)
        self._style_chip_button(btn, checked, company["color"])
        btn.toggled.connect(
            lambda ch, c=company["name"], b=btn, col=company["color"], lg=logo: self._on_company_chip_toggled(c, ch, b, col, lg)
        )
        return btn

    def _set_chip_company_icon(self, btn, logo, accent, checked):
        icon_color = "#ffffff" if checked else accent
        btn.setIcon(QIcon(_svg_pixmap(logo, 14, icon_color)))

    def _on_company_chip_toggled(self, company_name, checked, btn, accent, logo=None):
        self._style_chip_button(btn, checked, accent)
        if logo:
            self._set_chip_company_icon(btn, logo, accent, checked)
        self._on_company_filter_toggled(company_name, 1 if checked else 0)

    _LANGUAGE_NAMES = {
        "en": "İngilizce", "de": "Almanca", "fr": "Fransızca", "it": "İtalyanca",
        "pt": "Portekizce", "es": "İspanyolca", "hi": "Hintçe", "th": "Tayca",
        "zh": "Çince", "ja": "Japonca", "ko": "Korece", "ar": "Arapça",
        "ru": "Rusça", "tr": "Türkçe", "nl": "Felemenkçe", "pl": "Lehçe",
        "vi": "Vietnamca", "id": "Endonezce", "sv": "İsveççe", "uk": "Ukraynaca",
        "cs": "Çekçe", "el": "Yunanca", "fa": "Farsça", "he": "İbranice",
        "ro": "Rumence", "multilingual": "Çok Dilli",
    }

    def _language_display_name(self, code):
        return L(self._LANGUAGE_NAMES.get(code, code.upper()))

    def _on_language_filter_toggled(self, lang, state):
        if state:
            self._filter_languages.add(lang)
        else:
            self._filter_languages.discard(lang)
        self._refresh_filtered_results()

    def _build_language_chip(self, lang):
        btn = QPushButton(self._language_display_name(lang))
        btn.setCursor(Qt.PointingHandCursor)
        btn.setCheckable(True)
        checked = lang in self._filter_languages
        btn.setChecked(checked)
        self._style_chip_button(btn, checked)
        btn.toggled.connect(lambda ch, l=lang, b=btn: self._on_language_chip_toggled(l, ch, b))
        return btn

    def _on_language_chip_toggled(self, lang, checked, btn):
        self._style_chip_button(btn, checked)
        self._on_language_filter_toggled(lang, 1 if checked else 0)

    def _start_bulk_hf_language_fetch(self):
        if getattr(self, "_bulk_hf_fetch_started", False):
            return
        self._bulk_hf_fetch_started = True
        self._available_languages = set()
        catalog = self._model_catalog()
        self._bulk_hf_queue = []
        for company in catalog:
            for model in company["models"]:
                repo_id = self._hf_repo_id_from_url(model["quants"][0]["url"]) if model["quants"] else None
                if repo_id and repo_id not in self._hf_info_cache:
                    self._bulk_hf_queue.append(repo_id)
                elif repo_id:
                    for lang in self._hf_info_cache[repo_id].get("languages", []):
                        self._available_languages.add(lang)
        self._bulk_hf_pending = 0
        for _ in range(min(6, len(self._bulk_hf_queue))):
            self._bulk_hf_fetch_next()
        if not self._bulk_hf_queue and self._bulk_hf_pending == 0:
            self._on_bulk_hf_fetch_done()

    def _bulk_hf_fetch_next(self):
        if not self._bulk_hf_queue:
            if self._bulk_hf_pending == 0:
                self._on_bulk_hf_fetch_done()
            return
        repo_id = self._bulk_hf_queue.pop(0)
        self._bulk_hf_pending += 1
        thread = HfModelInfoThread(repo_id)
        thread.finished.connect(lambda rid, info: self._on_bulk_hf_info(rid, info))
        thread.error.connect(lambda rid, err: self._on_bulk_hf_info_error(rid, err))
        self._hf_threads.append(thread)
        thread.start()

    def _on_bulk_hf_info(self, repo_id, info):
        self._hf_info_cache[repo_id] = info
        # If the user has not touched the language filter, newly arrived languages count as selected;
        # otherwise the filter looks "active" during loading and hides models.
        follow = getattr(self, "_filter_languages", None) == self._available_languages
        for lang in info.get("languages", []):
            self._available_languages.add(lang)
        if follow:
            self._filter_languages = set(self._available_languages)
        self._bulk_hf_pending -= 1
        self._bulk_hf_fetch_next()

    def _on_bulk_hf_info_error(self, repo_id, err):
        self._bulk_hf_pending -= 1
        self._bulk_hf_fetch_next()

    _LANGUAGES_COLLAPSED_COUNT = 4

    def _toggle_languages_expanded(self):
        self._languages_expanded = not getattr(self, "_languages_expanded", False)
        self._refresh_language_filter_section()

    def _refresh_language_filter_section(self):
        if not hasattr(self, "_language_list_layout"):
            return
        if not hasattr(self, "_filter_languages"):
            self._filter_languages = set(self._available_languages)
        else:
            self._filter_languages |= self._available_languages
        if not hasattr(self, "_languages_expanded"):
            self._languages_expanded = False
        self._clear_layout_deep(self._language_list_layout)
        if not self._available_languages:
            empty_lbl = QLabel(L("Dil bilgisi bulunamadı."))
            empty_lbl.setStyleSheet(
                f"color:{current_theme.get('text_muted','#6f6f6f')};font-size:10px;background:transparent;padding:0 8px;"
            )
            self._language_list_layout.addWidget(empty_lbl)
            return

        langs_sorted = sorted(self._available_languages, key=lambda l: (l != "en", self._language_display_name(l)))
        shown = langs_sorted if self._languages_expanded else langs_sorted[:self._LANGUAGES_COLLAPSED_COUNT]
        for lang in shown:
            chip = self._build_language_chip(lang)
            self._language_list_layout.addWidget(chip)

        remaining = len(langs_sorted) - len(shown)
        if remaining > 0 or self._languages_expanded:
            toggle_btn = QPushButton(
                L("Daha az göster") if self._languages_expanded else L("+{0} daha").format(remaining)
            )
            toggle_btn.setCursor(Qt.PointingHandCursor)
            toggle_btn.setIcon(_svg_icon("chevron-down", 12, current_theme.get("text_muted", "#9a9a9a")))
            toggle_btn.setIconSize(QSize(12, 12))
            toggle_btn.setFixedHeight(self._CHIP_HEIGHT)
            toggle_btn.setStyleSheet(
                "QPushButton{background:transparent;color:#9a9a9a;border:1px dashed rgba(255,255,255,0.18);"
                f"border-radius:{self._CHIP_HEIGHT // 2}px;font-size:11px;padding:0 14px;}}"
                "QPushButton:hover{background:rgba(255,255,255,0.10);}"
            )
            toggle_btn.clicked.connect(self._toggle_languages_expanded)
            self._language_list_layout.addWidget(toggle_btn)

    def _hf_repo_id_from_url(self, url):
        try:
            after = url.split("huggingface.co/", 1)[1]
            return after.split("/resolve/", 1)[0]
        except Exception:
            return None

    def _format_hf_updated(self, iso_str):
        try:
            dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
            days = (datetime.now(timezone.utc) - dt).days
            if days < 1:
                return L("bugün güncellendi")
            if days == 1:
                return L("1 gün önce güncellendi")
            if days < 30:
                return L("{0} gün önce güncellendi").format(days)
            if days < 365:
                return L("{0} ay önce güncellendi").format(days // 30)
            return L("{0} yıl önce güncellendi").format(days // 365)
        except Exception:
            return ""

    def _fetch_hf_model_info(self, repo_id, label, tags_row=None, model=None):
        cached = self._hf_info_cache.get(repo_id)
        if cached is not None:
            self._apply_hf_info_to_label(label, cached)
            if tags_row is not None:
                self._apply_hf_info_to_tags_row(tags_row, model, cached)
            return
        if getattr(label, "_hf_fetch_started", False):
            return
        label._hf_fetch_started = True
        label.setText(L("Hugging Face bilgisi yükleniyor..."))
        thread = HfModelInfoThread(repo_id)
        thread.finished.connect(lambda rid, info, lbl=label, tr=tags_row, m=model: self._on_hf_info_ready(rid, info, lbl, tr, m))
        thread.error.connect(lambda rid, err, lbl=label: self._on_hf_info_error(rid, err, lbl))
        self._hf_threads.append(thread)
        thread.start()

    def _apply_hf_info_to_label(self, label, info):
        if _qt_deleted(label):
            return
        downloads = info.get("downloads", 0)
        likes = info.get("likes", 0)
        updated = self._format_hf_updated(info.get("lastModified", ""))
        parts = [L("⬇ {0:,} indirme").format(downloads), L("★ {0:,} beğeni").format(likes)]
        if updated:
            parts.append(updated)
        label.setText("  ·  ".join(parts))

    def _apply_hf_info_to_tags_row(self, tags_row, model, info):
        if _qt_deleted(tags_row):
            return
        pipeline_tag = info.get("pipeline_tag", "")
        if pipeline_tag:
            tasks = {"text-generation": L("Metin üretimi"), "image-text-to-text": L("Resim ve metin"),
                     "text2text-generation": L("Metin üretimi")}
            tags_row.addWidget(self._build_detail_chip(L("Görev"), tasks.get(pipeline_tag, pipeline_tag)))
        # Hugging Face's library_name comes from the original model card ("transformers");
        # DeskLLM runs the GGUF file of the repo with llama.cpp.
        tags_row.addWidget(self._build_detail_chip(L("Biçim"), "GGUF · llama.cpp"))

    def _on_hf_info_ready(self, repo_id, info, label, tags_row=None, model=None):
        self._hf_info_cache[repo_id] = info
        self._apply_hf_info_to_label(label, info)
        if tags_row is not None:
            self._apply_hf_info_to_tags_row(tags_row, model, info)

    def _on_hf_info_error(self, repo_id, err, label):
        if _qt_deleted(label):
            return
        label.setText(L("Hugging Face bilgisi alınamadı."))

    def _build_detail_chip(self, title, value):
        chip = QWidget()
        chip.setStyleSheet("background:transparent;")
        row = QHBoxLayout(chip)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        muted = current_theme.get("text_muted", "#9a9a9a")
        title_lbl = QLabel(f"{title}:")
        title_lbl.setStyleSheet(f"color:{muted};font-size:11px;background:transparent;")
        row.addWidget(title_lbl)
        value_lbl = QLabel(str(value))
        value_lbl.setStyleSheet(
            "color:#c8c8c8;background:rgba(255,255,255,0.10);"
            "font-size:11px;border-radius:8px;padding:2px 8px;"
        )
        row.addWidget(value_lbl)
        return chip

    def _extract_param_size(self, model_name):
        m = re.search(r'(?<![\d.])(?:\d+x)?\d+(?:\.\d+)?[Bb]\b', model_name)
        return m.group(0).upper() if m else None

    def _fetch_hf_readme(self, repo_id, label):
        cached = self._hf_readme_cache.get(repo_id)
        if cached is not None:
            self._apply_hf_readme_to_label(label, cached)
            return
        if getattr(label, "_hf_readme_fetch_started", False):
            return
        label._hf_readme_fetch_started = True
        label.setText(L("README yükleniyor..."))
        thread = HfReadmeThread(repo_id)
        thread.finished.connect(lambda rid, text, lbl=label: self._on_hf_readme_ready(rid, text, lbl))
        thread.error.connect(lambda rid, err, lbl=label: self._on_hf_readme_error(rid, err, lbl))
        self._hf_threads.append(thread)
        thread.start()

    def _format_readme_html(self, raw_text):
        text = raw_text
        # Drop the leading YAML "front matter" block (--- ... ---); the
        # Details section already shows it with real data.
        text = re.sub(r'^\s*---\s*\n.*?\n---\s*\n', '', text, count=1, flags=re.DOTALL)
        # Drop badge/image lines
        text = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', text)
        # [text](url) -> text
        text = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', text)
        # Drop raw HTML tags
        text = re.sub(r'<[^>]+>', '', text)
        # Drop code block markers, keep the content as plain text
        text = re.sub(r'```[a-zA-Z]*\n?', '', text)
        # Drop everything from the "Download a file..." heading on — that is the raw
        # file table we already show in our own "Download Options" section,
        # no need to repeat it here.
        text = re.split(r'\n#{1,4}\s*Download a file.*', text, maxsplit=1, flags=re.IGNORECASE)[0]
        # Drop the "Run in LM Studio" and torrent file lines
        lines = text.split("\n")
        lines = [
            ln for ln in lines
            if "run them in lm studio" not in ln.lower() and "torrent" not in ln.lower()
        ]
        text = "\n".join(lines)
        text = text.strip()
        if len(text) > 2500:
            text = text[:2500].rsplit("\n", 1)[0] + "\n\n…"
        return markdown_to_html(text) if text else ""

    def _apply_hf_readme_to_label(self, label, raw_text):
        if _qt_deleted(label):
            return
        html = self._format_readme_html(raw_text)
        label.setText(html if html else L("README bulunamadı."))

    def _on_hf_readme_ready(self, repo_id, raw_text, label):
        self._hf_readme_cache[repo_id] = raw_text
        self._apply_hf_readme_to_label(label, raw_text)

    def _on_hf_readme_error(self, repo_id, err, label):
        if _qt_deleted(label):
            return
        label.setText(L("README yüklenemedi."))

    def _company_badge(self, company, size, font_size):
        """Returns the company's real logo without a background if there is one, otherwise
        a badge showing its first letter in a coloured box."""
        logo = company.get("logo")
        if logo:
            lbl = QLabel()
            lbl.setPixmap(_svg_pixmap(logo, size, company["color"]))
            lbl.setFixedSize(size, size)
            lbl.setStyleSheet("background:transparent;")
            return lbl
        lbl = QLabel(company["letter"])
        lbl.setFixedSize(size, size)
        lbl.setAlignment(Qt.AlignCenter)
        radius = max(4, int(size * 0.28))
        lbl.setStyleSheet(
            f"background:{company['color']};color:white;border-radius:{radius}px;"
            f"font-size:{font_size}px;font-weight:bold;"
        )
        return lbl

    def _show_model_detail(self, model, company):
        text  = current_theme.get("text", "#fff")
        muted = current_theme.get("text_muted", "#9a9a9a")

        self._detail_ref = (model, company)

        self._clear_layout_deep(self._model_detail_layout)

        # ── Top header: badge + name + repo path ──
        header_row = QHBoxLayout()
        header_row.setSpacing(10)
        badge = self._company_badge(company, 48, 14)
        header_row.addWidget(badge)

        repo_id = self._hf_repo_id_from_url(model["quants"][0]["url"]) if model["quants"] else None

        name_col = QVBoxLayout()
        name_col.setSpacing(1)
        name_lbl = QLabel(model["name"])
        name_lbl.setWordWrap(True)
        name_lbl.setStyleSheet(f"color:{text};font-size:19px;font-weight:bold;background:transparent;")
        name_col.addWidget(name_lbl)
        if repo_id:
            path_lbl = QLabel(repo_id)
            path_lbl.setStyleSheet(f"color:{muted};font-size:10px;background:transparent;")
            name_col.addWidget(path_lbl)
        header_row.addLayout(name_col)
        header_row.addStretch()

        if repo_id:
            open_web_btn = QPushButton(L("Web'de Aç"))
            open_web_btn.setCursor(Qt.PointingHandCursor)
            open_web_btn.setFixedHeight(26)
            open_web_btn.setStyleSheet(
                f"QPushButton{{background:transparent;color:{muted};border:1px solid {current_theme.get('border','#333333')};"
                "border-radius:8px;font-size:11px;padding:0 12px;}"
                f"QPushButton:hover{{color:{text};border-color:{company['color']};}}"
            )
            open_web_btn.clicked.connect(
                lambda _, rid=repo_id: QDesktopServices.openUrl(QUrl(f"https://huggingface.co/{rid}"))
            )
            header_row.addWidget(open_web_btn)

        self._model_detail_layout.addLayout(header_row)

        # ── Real Hugging Face statistics ──
        stats_lbl = None
        if repo_id:
            stats_lbl = QLabel("")
            stats_lbl.setWordWrap(True)
            stats_lbl.setStyleSheet(f"color:{muted};font-size:11px;background:transparent;")
            self._model_detail_layout.addWidget(stats_lbl)

        # ── Fit-your-computer band ──
        rec_quant = self._recommended_quant(model)
        fit = self._quant_fit(rec_quant["gb"]) if rec_quant else "unknown"
        if fit in self._FIT_META:
            fit_text, fit_color = self._FIT_META[fit]
            fit_text = L(fit_text)
            fqc = QColor(fit_color)
            banner = QLabel(
                L("●  Bilgisayarında: {0}   ·   önerilen sürüm: {1} ({2:.1f} GB)").format(fit_text, rec_quant['tag'], rec_quant['gb'])
            )
            banner.setWordWrap(True)
            banner.setStyleSheet(
                f"color:{fit_color};background:rgba({fqc.red()},{fqc.green()},{fqc.blue()},0.12);"
                "border-radius:10px;padding:9px 12px;font-size:11px;font-weight:bold;"
            )
            self._model_detail_layout.addWidget(banner)

        self._model_detail_layout.addWidget(self._divider())

        # ── Details: parameter/format/task/library tags ──
        details_lbl = QLabel(L("Detaylar"))
        details_lbl.setStyleSheet(f"color:{text};font-size:13px;font-weight:bold;background:transparent;")
        self._model_detail_layout.addWidget(details_lbl)

        tags_box = QWidget()
        tags_box.setStyleSheet("background:transparent;")
        tags_row = FlowLayout(tags_box, margin=0, spacing=14)
        param_size = self._extract_param_size(model["name"])
        if param_size:
            tags_row.addWidget(self._build_detail_chip(L("Parametre"), param_size))
        tags_row.addWidget(self._build_detail_chip("Format", "GGUF"))
        self._model_detail_layout.addWidget(tags_box)

        if repo_id:
            self._fetch_hf_model_info(repo_id, stats_lbl, tags_row=tags_row, model=model)

        self._model_detail_layout.addWidget(self._divider())

        # ── Download options ──
        options_lbl = QLabel(L("İndirme Seçenekleri"))
        options_lbl.setStyleSheet(f"color:{text};font-size:13px;font-weight:bold;background:transparent;")
        self._model_detail_layout.addWidget(options_lbl)

        options_col = QVBoxLayout()
        options_col.setSpacing(6)
        for quant in model["quants"]:
            is_rec = rec_quant is not None and quant["tag"] == rec_quant["tag"]
            options_col.addWidget(self._build_quant_row(quant, model, company, recommended=is_rec))
        self._model_detail_layout.addLayout(options_col)

        # ── README ──
        if repo_id:
            self._model_detail_layout.addWidget(self._divider())
            readme_lbl = QLabel("README")
            readme_lbl.setStyleSheet(f"color:{text};font-size:13px;font-weight:bold;background:transparent;")
            self._model_detail_layout.addWidget(readme_lbl)

            readme_content_lbl = QLabel("")
            readme_content_lbl.setWordWrap(True)
            readme_content_lbl.setTextFormat(Qt.RichText)
            readme_content_lbl.setOpenExternalLinks(True)
            readme_content_lbl.setStyleSheet(f"color:{muted};font-size:12px;background:transparent;")
            self._model_detail_layout.addWidget(readme_content_lbl)
            self._fetch_hf_readme(repo_id, readme_content_lbl)

    def _build_quant_row(self, quant, model, company, compact=False, recommended=False):
        bg_quant = "#171717" if compact else current_theme.get("bg", "#121212")
        muted    = current_theme.get("text_muted", "#9a9a9a")

        dest_path = os.path.join(AI_MODELS_DIR, quant["filename"])

        row = QWidget()
        row.setStyleSheet(f"background:{bg_quant};border:none;border-radius:14px;")
        row_layout = QVBoxLayout(row)
        margins = (12, 6, 6, 6) if compact else (14, 8, 8, 8)
        row_layout.setContentsMargins(*margins)
        row_layout.setSpacing(6)

        # ── Top row: tag | gb | stretch | button ──
        top_w = QWidget()
        top_w.setStyleSheet("background:transparent;")
        rl = QHBoxLayout(top_w)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(10)

        company = dict(company, color=SETTINGS_ACCENT)  # button/label/progress share one accent colour
        tag_color = QColor(company["color"])
        tag_lbl = QLabel(quant["tag"])
        tag_lbl.setFixedWidth(72)
        tag_lbl.setAlignment(Qt.AlignCenter)
        tag_lbl.setStyleSheet(
            f"color:{company['color']};background:rgba({tag_color.red()},{tag_color.green()},{tag_color.blue()},0.15);"
            "font-size:10px;font-weight:bold;border-radius:8px;padding:3px 0;"
        )
        rl.addWidget(tag_lbl)

        gb_lbl = QLabel(f"{quant['gb']:.1f} GB")
        gb_lbl.setFixedWidth(52)
        gb_lbl.setStyleSheet(f"color:{muted};font-size:11px;background:transparent;")
        rl.addWidget(gb_lbl)
        if not compact:
            q_fit = self._quant_fit(quant["gb"])
            if q_fit in self._FIT_META:
                fit_text, fit_color = self._FIT_META[q_fit]
                fit_text = L(fit_text)
                dot = QLabel("●")
                dot.setToolTip(fit_text)
                dot.setStyleSheet(f"color:{fit_color};font-size:11px;background:transparent;")
                rl.addWidget(dot)
            if recommended:
                rl.addWidget(self._pill_label(L("Önerilen"), "#4ade80", "rgba(74,222,128,0.16)", 9))
        rl.addStretch()

        dl_btn = QPushButton()
        dl_btn.setFixedSize(76, 28)
        dl_btn.setCursor(Qt.PointingHandCursor)
        rl.addWidget(dl_btn)
        row_layout.addWidget(top_w)

        # ── Bottom progress (hidden, full width, centered) ──
        prog_container = QWidget()
        prog_container.setStyleSheet("background:transparent;")
        prog_container.setVisible(False)
        pc_layout = QVBoxLayout(prog_container)
        pc_layout.setContentsMargins(6, 0, 6, 0)
        pc_layout.setSpacing(3)

        prog_bar = QProgressBar()
        prog_bar.setRange(0, 100)
        prog_bar.setValue(0)
        prog_bar.setTextVisible(False)
        prog_bar.setFixedHeight(5)
        prog_bar.setStyleSheet(
            f"QProgressBar{{background:#333333;border:none;border-radius:3px;}}"
            f"QProgressBar::chunk{{background:{company['color']};border-radius:3px;}}"
        )
        prog_lbl = QLabel("")
        prog_lbl.setAlignment(Qt.AlignCenter)
        prog_lbl.setStyleSheet(f"color:{muted};font-size:10px;background:transparent;")
        pc_layout.addWidget(prog_bar)
        pc_layout.addWidget(prog_lbl)
        row_layout.addWidget(prog_container)

        def _refresh_btn(btn=dl_btn, path=dest_path):
            if os.path.exists(path):
                btn.setText(L("✓ Yüklü"))
                btn.setStyleSheet(
                    "QPushButton{background:transparent;color:#4ade80;"
                    "border:1px solid #4ade80;border-radius:14px;font-size:11px;}"
                )
            else:
                btn.setText(L("İndir"))
                btn.setStyleSheet(
                    f"QPushButton{{background:{company['color']};color:white;"
                    "border:none;border-radius:14px;font-size:11px;font-weight:bold;}"
                )

        _refresh_btn()

        existing = self._active_downloads.get(dest_path)
        if existing is not None:
            existing.setdefault("widgets_list", []).append((dl_btn, prog_bar, prog_lbl, prog_container))
            prog_container.setVisible(True)
            done  = existing.get("downloaded", 0)
            total = existing.get("total", 0)
            self._update_dl_progress_widgets(dest_path, done, total)
            dl_btn.setText(L("✕ İptal"))
            dl_btn.setStyleSheet(
                "QPushButton{background:transparent;color:#f87171;"
                "border:1px solid #f87171;border-radius:14px;font-size:11px;}"
            )

        def _on_progress(done, total, path=dest_path):
            entry = self._active_downloads.get(path)
            if entry:
                entry["downloaded"] = done
                entry["total"]      = total
            self._update_dl_progress_widgets(path, done, total)

        def _on_status(text, path=dest_path):
            for _btn, _bar, lbl, _box in (self._active_downloads.get(path) or {}).get("widgets_list") or []:
                try:
                    lbl.setText(text)
                except RuntimeError:
                    pass

        def _on_finished(path=dest_path, qname=f"{model['name']} {quant['tag']}"):
            self._active_downloads.pop(path, None)
            self._mark_sidebar_download_done(path, qname)
            try:
                prog_container.setVisible(False)
                _refresh_btn()
                dl_btn.clicked.disconnect()
                dl_btn.clicked.connect(lambda _, p=path: self._load_downloaded_model(p))
            except RuntimeError:
                pass
            self._refresh_library_views()
            vision = model.get("vision")
            if vision and not _find_mmproj_for(path):
                self._start_aux_download(vision["url"], _vision_target_path(path),
                                         L("{0} · görsel modülü").format(model["name"]),
                                         lambda _p: self._release_vision_handler(), int(vision["gb"] * 1e9))
            self.notify(L("{0} indirildi, şimdi yükleniyor.").format(qname), "success", detail=path)
            self._load_downloaded_model(path)

        def _on_error(err, path=dest_path):
            self._active_downloads.pop(path, None)
            self._refresh_sidebar_downloads()
            try:
                prog_container.setVisible(False)
                _refresh_btn()
            except RuntimeError:
                pass
            self._refresh_library_views()
            if err != L("İndirme iptal edildi."):
                self._notify_error("model-download", err, L("İndirme başarısız"))

        def _on_click(checked=False, path=dest_path, q=quant, m=model):
            # Check for an active download first — a partial file may be on disk,
            # so this check must come BEFORE os.path.exists
            entry = self._active_downloads.get(path)
            if entry and entry["thread"].isRunning():
                entry["thread"].cancel()
                return
            # Load the file if it is fully downloaded
            if os.path.exists(path):
                self._load_downloaded_model(path)
                return
            if not self._has_disk_space(path, int(q["gb"] * 1000 ** 3)):
                return
            reply = QMessageBox.question(
                None, L("Model İndir"),
                L("{0} — {1} ({2:.1f} GB) indirilecek.\nKonum: {3}\n\nDevam etmek istiyor musun?").format(
                    m['name'], q['tag'], q['gb'], path),
                QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes
            )
            if reply != QMessageBox.Yes:
                return
            prog_bar.setValue(0)
            prog_lbl.setText(L("Bağlanıyor..."))
            prog_container.setVisible(True)
            dl_btn.setText(L("✕ İptal"))
            dl_btn.setStyleSheet(
                "QPushButton{background:transparent;color:#f87171;"
                "border:1px solid #f87171;border-radius:14px;font-size:11px;}"
            )
            thread = ModelDownloadThread(q["url"], path)
            self._active_downloads[path] = {
                "thread": thread, "name": f"{m['name']} {q['tag']}",
                "downloaded": 0, "total": 0, "expected": int(q["gb"] * 1000 ** 3),
                "widgets_list": [(dl_btn, prog_bar, prog_lbl, prog_container)],
            }
            thread.progress.connect(_on_progress)
            thread.status.connect(_on_status)
            thread.finished.connect(_on_finished)
            thread.error.connect(_on_error)
            thread.start()
            self._refresh_sidebar_downloads()

        dl_btn.clicked.connect(_on_click)
        rl.addWidget(dl_btn)
        return row











    def _refresh_recommendations_panel(self, force=False):
        if not hasattr(self, "_company_list_layout"):
            return
        # Skip the heavy work if the panel is not visible; it refreshes the next time it opens.
        if not self.recommendations_panel.isVisibleTo(self):
            self._library_needs_rebuild = True
            return
        if not force and not getattr(self, "_library_needs_rebuild", True):
            return
        self._library_needs_rebuild = False
        catalog = self._model_catalog()
        if not hasattr(self, "_filter_companies"):
            self._filter_companies = {c["name"] for c in catalog}
        if not hasattr(self, "_filter_param_bucket"):
            self._filter_param_bucket = "all"

        self._clear_layout_deep(self._company_list_layout)

        section_style = (
            f"color:{current_theme.get('text_muted','#9a9a9a')};font-size:10px;font-weight:bold;"
            "background:transparent;padding:10px 8px 4px 8px;"
        )

        size_title = QLabel(L("PARAMETRE BÜYÜKLÜĞÜ"))
        size_title.setStyleSheet(section_style)
        self._company_list_layout.addWidget(size_title)

        self._company_list_layout.addWidget(self._build_param_slider())

        prov_title = QLabel(L("MARKALAR"))
        prov_title.setStyleSheet(section_style)
        self._company_list_layout.addWidget(prov_title)

        company_container = QWidget()
        company_container.setStyleSheet("background:transparent;")
        company_flow = FlowLayout(company_container, margin=0, spacing=6)
        self._company_list_layout.addWidget(company_container)

        for company in catalog:
            chip = self._build_company_chip(company)
            company_flow.addWidget(chip)

        lang_title = QLabel(L("DİLLER"))
        lang_title.setStyleSheet(section_style)
        self._company_list_layout.addWidget(lang_title)

        language_container = QWidget()
        language_container.setStyleSheet("background:transparent;")
        self._language_list_layout = FlowLayout(language_container, margin=0, spacing=6)
        self._company_list_layout.addWidget(language_container)

        if hasattr(self, "_available_languages"):
            self._refresh_language_filter_section()
        else:
            loading_lbl = QLabel(L("Dil bilgisi yükleniyor..."))
            loading_lbl.setStyleSheet(
                f"color:{current_theme.get('text_muted','#6f6f6f')};font-size:10px;background:transparent;padding:0 8px;"
            )
            self._language_list_layout.addWidget(loading_lbl)
            self._start_bulk_hf_language_fetch()

        self._refresh_library_all()

    def _filter_model_library(self, text):
        self._refresh_filtered_results()

    def _set_settings_category(self, category_key):
        if not hasattr(self, "_settings_category_pages") or category_key not in self._settings_category_pages:
            return
        self._settings_active_category = category_key
        if category_key == "storage":
            self._populate_storage_models_list()    # downloads may have finished or been removed since
        for key, page in self._settings_category_pages.items():
            page.setVisible(key == category_key)
        for key, btn in self._settings_category_buttons.items():
            active = key == category_key
            btn.setChecked(active)
            btn.setStyleSheet(self._settings_category_btn_style(active))
            btn.set_icon_color(SETTINGS_ACCENT if active else "#9a9a9a")

    def _is_turkish_ui(self):
        default_lang = next(iter(LANGUAGES.values()))
        lang_code = LANGUAGES.get(self._current_lang, default_lang).get("code", "en")
        return lang_code == "tr"

    def _clean_hardware_name(self, value):
        if value is None:
            return ""
        text = re.sub(r"\s+", " ", str(value)).strip()
        return text

    def _get_windows_cpu_name(self):
        if os.name != "nt":
            return self._clean_hardware_name(platform.processor())
        try:
            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"HARDWARE\DESCRIPTION\System\CentralProcessor\0",
            ) as key:
                value, _ = winreg.QueryValueEx(key, "ProcessorNameString")
                name = self._clean_hardware_name(value)
                if name:
                    return name
        except Exception:
            pass
        return self._clean_hardware_name(platform.processor())

    def _get_windows_gpu_profile(self):
        if os.name != "nt":
            return {"gpu_name": "", "gpu_vram_gb": None}
        best_name = ""
        best_vram = None
        try:
            base_path = r"SYSTEM\CurrentControlSet\Control\Video"
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base_path) as base_key:
                index = 0
                while True:
                    try:
                        adapter_key_name = winreg.EnumKey(base_key, index)
                    except OSError:
                        break
                    index += 1
                    try:
                        with winreg.OpenKey(
                            winreg.HKEY_LOCAL_MACHINE,
                            fr"{base_path}\{adapter_key_name}\0000",
                        ) as adapter_key:
                            name, _ = winreg.QueryValueEx(adapter_key, "DriverDesc")
                            try:
                                raw_vram, _ = winreg.QueryValueEx(adapter_key, "HardwareInformation.qwMemorySize")
                            except OSError:
                                raw_vram = None
                            clean_name = self._clean_hardware_name(name)
                            vram = float(raw_vram) / (1024 ** 3) if raw_vram else None
                            score = vram if vram is not None else -1
                            best_score = best_vram if best_vram is not None else -1
                            if clean_name and (not best_name or score > best_score):
                                best_name = clean_name
                                best_vram = vram
                    except Exception:
                        continue
            if best_name:
                return {"gpu_name": best_name, "gpu_vram_gb": best_vram}
        except Exception:
            pass
        try:
            command = (
                "Get-ItemProperty 'HKLM:\\SYSTEM\\CurrentControlSet\\Control\\Video\\*\\0000' | "
                "Select-Object DriverDesc, 'HardwareInformation.qwMemorySize' | ConvertTo-Json -Compress"
            )
            result = subprocess.run(
                ["powershell", "-NoProfile", "-Command", command],
                capture_output=True,
                text=True,
                timeout=4,
                check=True,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            payload = (result.stdout or "").strip()
            if payload:
                entries = json.loads(payload)
                if isinstance(entries, dict):
                    entries = [entries]
                for entry in entries or []:
                    clean_name = self._clean_hardware_name(entry.get("DriverDesc"))
                    raw_vram = entry.get("HardwareInformation.qwMemorySize")
                    try:
                        vram = float(raw_vram) / (1024 ** 3) if raw_vram else None
                    except Exception:
                        vram = None
                    score = vram if vram is not None else -1
                    best_score = best_vram if best_vram is not None else -1
                    if clean_name and (not best_name or score > best_score):
                        best_name = clean_name
                        best_vram = vram
        except Exception:
            pass
        return {"gpu_name": best_name, "gpu_vram_gb": best_vram}

    def _get_system_profile(self):
        if self._system_profile_cache is not None:
            return dict(self._system_profile_cache)
        gpu_profile = self._get_windows_gpu_profile()
        profile = {
            "os": _os_label(),
            "cpu_name": self._get_windows_cpu_name(),
            "cpu_threads": os.cpu_count() or 0,
            "ram_gb": self._system_ram_total_gb,
            "gpu_name": gpu_profile.get("gpu_name", ""),
            "gpu_vram_gb": gpu_profile.get("gpu_vram_gb"),
            "arch": self._clean_hardware_name(platform.machine()),
        }
        self._system_profile_cache = dict(profile)
        return profile


    def _dismiss_home_recommendation_card(self):
        self._home_recommend_dismissed = True
        if hasattr(self, "home_recommend_card"):
            self.home_recommend_card.setVisible(False)

    def _refresh_home_recommendation_card(self):
        if not hasattr(self, "home_recommend_card"):
            return
        self.home_recommend_card.setVisible(False)

    def _style_home_screen(self):
        self.home_title.setStyleSheet("background:transparent;")
        self.home_subtitle.setStyleSheet(
            f"background:transparent;color:{current_theme.get('text_muted', '#9a9a9a')};"
            "font-size:13px;padding-bottom:10px;"
        )
        accent_soft = current_accent + "22"
        self.home_recommend_card.setStyleSheet("background:transparent;border:none;")
        self.home_recommend_header.setStyleSheet(
            f"background:transparent;border-bottom:1px solid {current_theme['border']};"
        )
        self.home_recommend_title_lbl.setStyleSheet(
            f"background:transparent;color:{current_theme['text']};"
            "font-size:15px;font-weight:700;padding:0;"
        )
        self.home_recommend_close_btn.setStyleSheet(
            f"background:transparent;color:{current_theme.get('text_muted', '#9a9a9a')};"
            f"border:1px solid {current_theme['border']};border-radius:15px;padding:0;"
        )
        self.home_recommend_close_btn.set_icon_color(current_theme.get("text_muted", "#9a9a9a"))
        self.home_system_title_lbl.setStyleSheet(
            f"background:transparent;color:{current_theme['text']};"
            "font-size:13px;font-weight:700;padding:2px 0;"
        )
        self.home_recommend_note_lbl.setStyleSheet(
            f"background:transparent;color:{current_theme.get('text_muted', '#9a9a9a')};"
            "font-size:11px;padding-top:2px;padding-bottom:2px;"
        )
        for tier_key, frame in self.home_tier_frames.items():
            frame.setStyleSheet(
                f"background:{current_theme['bg_input']};"
                f"border:1px solid {current_theme['border']};border-radius:18px;"
            )
            self.home_tier_title_labels[tier_key].setStyleSheet(
                f"background:{accent_soft};color:{current_accent};border:none;border-radius:10px;"
                "font-size:11px;font-weight:700;padding:5px 10px;"
            )
            self.home_tier_detail_labels[tier_key].setStyleSheet(
                f"background:transparent;color:{current_theme['text']};"
                "font-size:12px;line-height:1.45;padding-top:2px;"
            )
        self.home_system_specs_frame.setStyleSheet(
            f"background:{current_theme['bg_input']};"
            f"border:1px solid {current_theme['border']};border-radius:18px;"
        )
        self.home_system_specs_lbl.setStyleSheet(
            f"background:transparent;color:{current_theme['text']};"
            "font-size:12px;line-height:1.5;"
        )
        self._refresh_home_recommendation_card()

    def _style_recommendations_panel(self):
        pass  # the new system manages its own style

    def _recommendation_score_colors(self, score):
        return ("#333333", "#9a9a9a", "#3d3d3d")



    def _clear_layout(self, layout):
        while layout.count():
            layout.takeAt(0)

    _COMPOSER_TOOLBAR_H = 34   # the button row under the box

    def _adjust_composer_input_height(self):
        content_height = int(self.input.document().size().height())
        line_height = self.input.fontMetrics().height()
        is_multiline = content_height > line_height + 4

        new_height = max(52, min(content_height + 8, 120))
        # A widget aligned with AlignBottom is sized by sizeHint() inside a QLayout;
        # fixing min and max to the same value forces the real height
        # (otherwise the fixed sizeHint() value can win).
        self.input.setMinimumHeight(new_height)
        self.input.setMaximumHeight(new_height)

        extra = max(0, new_height - content_height)
        if is_multiline:
            # When multi-line: pin the text and the send button to the BOTTOM edge, spare
            # space collects only at the TOP (upward growth, chat-app style).
            bottom_margin = min(8, extra)
            top_margin = extra - bottom_margin
            row_align = Qt.AlignBottom
        else:
            # When single-line: put the text and the send button in the exact center of the box.
            top_margin = extra // 2
            bottom_margin = extra - top_margin
            row_align = Qt.AlignVCenter
        self.input.setViewportMargins(0, top_margin, 0, bottom_margin)
        if getattr(self, "_composer_right_row", None) is not None:
            for item in (self.input, self._composer_right_row):
                self.composer_layout.setAlignment(item, row_align)

        # composer_box's static minimumHeight does not follow the input as it grows,
        # so the box height is updated by hand to match the input.
        margins = self.composer_layout.contentsMargins()
        box_height = max(68, new_height + margins.top() + margins.bottom())
        self.composer_box.setMinimumHeight(box_height)
        self.composer_box.setMaximumHeight(box_height)

    def _style_composer(self, home_mode: bool):
        self.sidebar_toggle_btn.setVisible(True)
        self.plus_button.setFixedSize(32, 32)
        self.mic_button.setFixedSize(32, 32)
        self.think_button.setFixedSize(32, 32)
        self.send_button.setFixedSize(34, 34)
        self.send_button.setText("")
        self.input.setMinimumHeight(36)
        self.input.setMaximumHeight(120)
        self._adjust_composer_input_height()
        self.composer_box.setStyleSheet(
            f"background:{current_theme['bg_input']};"
            f"border:1px solid {current_theme['border']};border-radius:18px;"
        )
        self.input.setStyleSheet(
            f"background:transparent;border:none;color:{current_theme['text']};"
            "padding:0 2px;font-size:14px;"
        )
        self.plus_button.setStyleSheet(
            "background:transparent;border:none;border-radius:16px;padding:0;"
        )
        self.mic_button.setStyleSheet(
            "background:transparent;border:none;border-radius:16px;padding:0;"
        )
        self.think_button.setStyleSheet(
            "background:transparent;border:none;border-radius:16px;padding:0;"
        )
        self.send_button.setStyleSheet(
            "background:#3b82f6;color:white;border:none;border-radius:17px;padding:0;"
        )

    def _arrange_composer(self, home_mode: bool):
        self._clear_layout(self.input_layout)
        self._clear_layout(self.composer_layout)

        # Inside the box: the text and the send button. As the text turns multi-line and grows
        # upward, the send button stays pinned to the BOTTOM edge of the row.
        self.composer_layout.setContentsMargins(14, 9, 10, 9)   # equal top and bottom: one line sits in the middle
        self.composer_layout.setSpacing(6)
        self.composer_layout.addWidget(self.input, 1)
        self._composer_right_row = QHBoxLayout()
        self._composer_right_row.setContentsMargins(0, 0, 0, 0)
        self._composer_right_row.addWidget(self.send_button)
        self.composer_layout.addLayout(self._composer_right_row)

        # Just under the box, outside it: attach, mic and thinking on the left, the model picker on the right
        self.input_layout.addWidget(self.composer_box)
        self.input_layout.addWidget(self._composer_toolbar())
        self._style_composer(home_mode)

    _COMPOSER_SIDE_W = 170   # both ends of the row under the box: the same width keeps the warning centred

    def _composer_toolbar(self):
        """The row under the message box; built once, the box is rearranged on every screen change."""
        if getattr(self, "_composer_toolbar_box", None) is not None:
            self._update_composer_model_btn()
            return self._composer_toolbar_box
        left_box = QWidget()
        left_box.setStyleSheet("background:transparent;border:none;")
        left_box.setFixedWidth(self._COMPOSER_SIDE_W)
        left = QHBoxLayout(left_box)
        left.setContentsMargins(0, 0, 0, 0)
        left.setSpacing(4)
        left.addWidget(self.plus_button)
        left.addWidget(self.mic_button)
        left.addWidget(self.think_button)
        left.addStretch(1)

        # Model picker: always the same width, a long name is shortened (the full name is in the tooltip)
        self._composer_model_btn = QPushButton("Model  ▾")
        self._composer_model_btn.setCursor(Qt.PointingHandCursor)
        self._composer_model_btn.setFixedSize(self._COMPOSER_SIDE_W, 28)
        self._composer_model_btn.clicked.connect(self._show_model_switcher_menu_from_composer)
        self._update_composer_model_btn()

        box = QWidget()
        box.setStyleSheet("background:transparent;border:none;")
        box.setFixedHeight(self._COMPOSER_TOOLBAR_H)
        row = QHBoxLayout(box)
        row.setContentsMargins(4, 0, 4, 0)
        row.setSpacing(0)
        row.addWidget(left_box)
        # Between the buttons and the model picker, as in other chat apps
        self._composer_disclaimer = QLabel(L("Yapay zekâ hata yapabilir. Önemli bilgileri kontrol et."))
        self._composer_disclaimer.setAlignment(Qt.AlignCenter)
        self._composer_disclaimer.setStyleSheet("color:#6f6f6f;font-size:11px;background:transparent;")
        row.addWidget(self._composer_disclaimer, 1)
        row.addWidget(self._composer_model_btn)
        self._composer_toolbar_box = box
        return box

    def _update_composer_model_btn(self):
        if not hasattr(self, "_composer_model_btn"):
            return
        btn = self._composer_model_btn
        name = os.path.basename(MODEL_PATH) if MODEL_PATH else L("Model Seçilmedi")
        btn.setStyleSheet(
            "QPushButton{background:transparent;color:#ffffff;border:none;"
            "font-size:12px;" + ("" if MODEL_PATH else "font-weight:bold;")
            + "padding:0 8px;border-radius:8px;text-align:right;}"
            "QPushButton:hover{color:#ffffff;background:#333333;}"
        )
        btn.ensurePolished()
        arrow = "  ▾"
        room = self._COMPOSER_SIDE_W - 18 - btn.fontMetrics().horizontalAdvance(arrow)
        btn.setText(btn.fontMetrics().elidedText(name, Qt.ElideRight, room) + arrow)
        btn.setToolTip(name if MODEL_PATH else "")

    def _show_model_switcher_menu_from_composer(self):
        """Opens a menu from the model button inside the composer."""
        # Open the menu above the composer button
        btn = self._composer_model_btn
        self._show_model_switcher_menu_at(btn)

    def _welcome_pack(self):
        default_lang = next(iter(LANGUAGES.values()))
        lang_code = LANGUAGES.get(self._current_lang, default_lang).get("code", "en")
        return WELCOME_CONTENT.get(lang_code, WELCOME_CONTENT["en"])

    def _time_greeting(self):
        hour = datetime.now().hour
        if 5 <= hour < 11:
            return L("Günaydın")
        if 11 <= hour < 17:
            return L("İyi günler")
        if 17 <= hour < 22:
            return L("İyi akşamlar")
        return L("İyi geceler")

    def _refresh_welcome_message(self):
        pack = self._welcome_pack()
        key = "code" if self._chat_mode == "code" else "normal"
        messages = pack.get(key) or WELCOME_CONTENT["en"]["normal"]
        choices = [m for m in messages if m != self._last_welcome_message] or messages
        self._last_welcome_message = random.choice(choices)
        self.home_title.animations_enabled = self._animations_enabled
        ThinkingHeader.animations_enabled = self._animations_enabled
        self.home_title.setGreeting(self._time_greeting())
        self.home_title.setText(self._last_welcome_message)
        self._refresh_home_recommendation_card()
        self._style_home_screen()

    def _apply_font_size_to_messages(self):
        for i in range(self.chat_layout.count()):
            frame = self.chat_layout.itemAt(i).widget()
            if not isinstance(frame, QFrame) or not frame.layout():
                continue
            for j in range(frame.layout().count()):
                item = frame.layout().itemAt(j)
                widget = item.widget() if item else None
                if isinstance(widget, MessageBubble):
                    widget.apply_font_size(self._font_size)

    def _apply_font_size_to_inputs(self):
        base_input_style = self.input.styleSheet()
        if "font-size:" in base_input_style:
            base_input_style = re.sub(r"font-size:\s*\d+px;", f"font-size:{self._font_size}px;", base_input_style)
        self.input.setStyleSheet(base_input_style)
        self.search_input.setFont(QFont("Segoe UI", max(10, self._font_size - 1)))
        self.base_url_input.setFont(QFont("Segoe UI", max(10, self._font_size - 1)))
        self.model_combo.setFont(QFont("Segoe UI", max(10, self._font_size - 1)))
        self.backend_combo.setFont(QFont("Segoe UI", max(10, self._font_size - 1)))
        for i in range(self.saved_list_layout.count()):
            card = self.saved_list_layout.itemAt(i).widget()
            if card and card.layout() and card.layout().count():
                btn = card.layout().itemAt(0).widget()
                if isinstance(btn, QPushButton):
                    btn.setFont(QFont("Segoe UI", max(10, self._font_size - 1), QFont.DemiBold))
        if hasattr(self, "_settings_category_buttons"):
            for btn in self._settings_category_buttons.values():
                btn.setFont(QFont("Segoe UI", max(10, self._font_size - 1), QFont.DemiBold))
        if hasattr(self, "settings_title_lbl"):
            self.settings_title_lbl.setFont(QFont("Segoe UI", max(14, self._font_size + 5), QFont.Bold))

    def _apply_font_size_to_ui(self):
        global current_ui_font_size
        current_ui_font_size = self._font_size
        self.home_title.setFont(QFont("Segoe UI", max(18, self._font_size + 11), QFont.DemiBold))
        self.home_badge.setFont(QFont("Segoe UI", max(10, self._font_size - 1), QFont.Bold))
        self.home_subtitle.setFont(QFont("Segoe UI", max(11, self._font_size), QFont.Normal))
        self.home_recommend_title_lbl.setFont(QFont("Segoe UI", max(11, self._font_size), QFont.Bold))
        self.home_system_title_lbl.setFont(QFont("Segoe UI", max(10, self._font_size), QFont.Bold))
        self.home_recommend_note_lbl.setFont(QFont("Segoe UI", max(9, self._font_size - 1), QFont.Normal))
        self.home_system_specs_lbl.setFont(QFont("Segoe UI", max(10, self._font_size), QFont.Normal))
        for tier_key in ("fast", "smooth", "strong"):
            self.home_tier_title_labels[tier_key].setFont(QFont("Segoe UI", max(9, self._font_size - 1), QFont.Bold))
            self.home_tier_detail_labels[tier_key].setFont(QFont("Segoe UI", max(10, self._font_size - 1), QFont.Normal))
        if hasattr(self, "reco_hero_title_lbl"):
            self.reco_hero_title_lbl.setFont(QFont("Segoe UI", max(15, self._font_size + 4), QFont.Bold))
            self.reco_hero_subtitle_lbl.setFont(QFont("Segoe UI", max(10, self._font_size - 1), QFont.Normal))
            self.reco_section_title_lbl.setFont(QFont("Segoe UI", max(13, self._font_size + 2), QFont.Bold))
            self.reco_reason_title_lbl.setFont(QFont("Segoe UI", max(11, self._font_size), QFont.Bold))
            self.reco_reason_desc_lbl.setFont(QFont("Segoe UI", max(10, self._font_size - 1), QFont.Normal))
            self.reco_system_title_lbl.setFont(QFont("Segoe UI", max(12, self._font_size + 1), QFont.Bold))
            self.reco_system_specs_lbl.setFont(QFont("Segoe UI", max(10, self._font_size - 1), QFont.Normal))
            self.reco_perf_title_lbl.setFont(QFont("Segoe UI", max(12, self._font_size + 1), QFont.Bold))
            self.reco_perf_score_lbl.setFont(QFont("Segoe UI", max(18, self._font_size + 10), QFont.Bold))
            self.reco_perf_status_lbl.setFont(QFont("Segoe UI", max(10, self._font_size), QFont.DemiBold))
            self.reco_perf_notes_lbl.setFont(QFont("Segoe UI", max(10, self._font_size - 1), QFont.Normal))
        if hasattr(self, "font_val_lbl"):
          try:
             self.font_val_lbl.setText(f"{self._font_size}px")
          except RuntimeError:
           pass
        self._apply_font_size_to_inputs()
        self._apply_font_size_to_messages()

    def _dock_composer(self, target: str):
        target_layout = self.home_composer_layout if target == "home" else self.bottom_composer_layout
        target_parent = target_layout.parentWidget()
        if self.input_shell.parentWidget() is not target_parent:
            if self.chip_container.parentWidget() is not target_parent:
                target_layout.addWidget(self.chip_container, alignment=Qt.AlignHCenter)
            target_layout.addWidget(self.input_shell, alignment=Qt.AlignHCenter)
        self.home_composer_wrap.setVisible(target == "home")
        self.bottom_composer_wrap.setVisible(target != "home")

    def _arm_composer_slide(self):
        """Prepares the message box's slide-down effect on the home screen for the next
        _sync_center_view call — must be called only from the real send flow
        (ask_ai), not triggered from other paths such as loading or switching chats."""
        if not self._animations_enabled:
            return
        if not self.input_shell.isVisible():
            return
        self._composer_slide_pending   = True
        self._composer_ghost_start     = self.input_shell.mapToGlobal(QPoint(0, 0))
        self._composer_ghost_size      = self.input_shell.size()
        self._composer_ghost_pixmap    = self.input_shell.grab()

    def _sync_center_view(self):
        show_recommendations = self._recommendations_open and (not self._settings_open)
        show_home = (not self.chat_history) and (not self._settings_open) and (not show_recommendations)

        play_ghost = self._composer_slide_pending and not show_home
        self._composer_slide_pending = False

        self.home_panel.setVisible(show_home)
        self.recommendations_panel.setVisible(show_recommendations)
        self.chat_panel.setVisible((not show_home) and (not show_recommendations) and (not self._settings_open))
        self.settings_panel.setVisible(self._settings_open)
        self._dock_composer("home" if show_home else "bottom")
        self._arrange_composer(show_home)
        self.bottom_composer_wrap.setVisible((not show_home) and (not self._settings_open) and (not show_recommendations))
        self.home_composer_wrap.setVisible(show_home and (not self._settings_open))
        if show_home:
            self._style_home_screen()
        if show_recommendations:
            self._refresh_recommendations_panel()
        self._refresh_sidebar_action_styles()
        QTimer.singleShot(0, self._update_composer_halo)  # after the layout settles

        if play_ghost:
            QApplication.processEvents()
            self._play_composer_slide_ghost(
                self._composer_ghost_start, self._composer_ghost_size, self._composer_ghost_pixmap
            )

    def _play_composer_slide_ghost(self, start_global, start_size, pixmap):
        """Visual effect of the message box 'sliding' from the welcome screen to the bottom of the chat."""
        if not self.input_shell.isVisible():
            return
        end_global = self.input_shell.mapToGlobal(QPoint(0, 0))
        end_size = self.input_shell.size()
        start_local = self.mapFromGlobal(start_global)
        end_local = self.mapFromGlobal(end_global)

        # The real box stays hidden until the ghost lands — otherwise two boxes show at once.
        was_chip_visible = self.chip_container.isVisible()
        self.input_shell.setVisible(False)
        self.chip_container.setVisible(False)

        ghost = QLabel(self)
        ghost.setPixmap(pixmap)
        ghost.setScaledContents(True)
        ghost.setGeometry(QRect(start_local, start_size))
        ghost.raise_()
        ghost.show()

        def _reveal_real_composer():
            self.input_shell.setVisible(True)
            self.chip_container.setVisible(was_chip_visible)
            ghost.deleteLater()

        anim = QPropertyAnimation(ghost, b"geometry", self)
        anim.setDuration(320)
        anim.setStartValue(QRect(start_local, start_size))
        anim.setEndValue(QRect(end_local, end_size))
        anim.setEasingCurve(QEasingCurve.OutCubic)
        anim.finished.connect(_reveal_real_composer)
        self._composer_slide_anim = anim
        anim.start()

    def _migrate_old_ai_models_dir(self):
        """Moves models from the old ~/ai_models into the app's model folder."""
        old_dir = _os.path.join(_os.path.expanduser("~"), "ai_models")
        if _os.path.abspath(old_dir) == _os.path.abspath(AI_MODELS_DIR):
            return
        if not _os.path.isdir(old_dir):
            return
        try:
            import shutil
            _os.makedirs(AI_MODELS_DIR, exist_ok=True)
            for fname in _os.listdir(old_dir):
                src = _os.path.join(old_dir, fname)
                dst = _os.path.join(AI_MODELS_DIR, fname)
                if _os.path.isfile(src) and not _os.path.exists(dst):
                    try:
                        shutil.move(src, dst)
                    except Exception:
                        pass
        except Exception:
            pass

    def _load_config(self):
        self._migrate_old_ai_models_dir()
        global AI_TEMPERATURE, AI_MAX_TOKENS, AI_MODELS_DIR, GPU_MODE, GPU_SHARE
        try:
            if not os.path.exists(CONFIG_PATH): return
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            if cfg.get("theme") in THEMES: self._current_theme_name = cfg["theme"]
            if cfg.get("accent") in ACCENT_COLORS: self._current_accent_name = cfg["accent"]
            if cfg.get("font_size"): self._font_size = int(cfg["font_size"])
            if cfg.get("language") in LANGUAGES: self._current_lang = cfg["language"]
            # "speech_lang" since Whisper (0.9.1); the old "voice_lang" picked a Vosk pack and is not carried over
            if cfg.get("speech_lang") in ("auto", "tr", "en"): self._voice_lang = cfg["speech_lang"]
            if cfg.get("speech_model") in ("turbo", "small"): self._whisper_choice = cfg["speech_model"]
            self._saved_chats_collapsed = bool(cfg.get("saved_chats_collapsed", False))
            if isinstance(cfg.get("mic_device"), str): self._mic_device = cfg["mic_device"]
            if "voice_auto_send" in cfg: self._voice_auto_send = bool(cfg["voice_auto_send"])
            if cfg.get("tts_lang_mode") in ("auto", "tr", "en"): self._tts_lang_mode = cfg["tts_lang_mode"]
            for _lg in ("tr", "en"):
                if isinstance(cfg.get(f"tts_voice_{_lg}"), str): self._tts_voices[_lg] = cfg[f"tts_voice_{_lg}"]
            if isinstance(cfg.get("tts_rate"), int): self._tts_rate = max(-5, min(5, cfg["tts_rate"]))
            if isinstance(cfg.get("tts_volume"), int): self._tts_volume = max(0, min(100, cfg["tts_volume"]))
            if "tts_auto_read" in cfg: self._tts_auto_read = bool(cfg["tts_auto_read"])
            if cfg.get("ai_temperature") is not None: AI_TEMPERATURE = float(cfg["ai_temperature"])
            if cfg.get("ai_max_tokens"): AI_MAX_TOKENS = min(int(cfg["ai_max_tokens"]), MAX_TOKEN_PRESETS[-1])
            self._thinking_enabled = bool(cfg.get("thinking_enabled", False))
            if cfg.get("gpu_mode") in ("auto", "gpu", "split", "cpu"): GPU_MODE = cfg["gpu_mode"]
            if isinstance(cfg.get("gpu_share"), int): GPU_SHARE = max(10, min(90, cfg["gpu_share"] // 10 * 10))
            if cfg.get("backend") in BACKENDS: self._active_backend = cfg["backend"]
            self._active_model = cfg.get("model", "")
            self._base_url     = cfg.get("base_url", "")
            self._show_hw_monitor = bool(cfg.get("show_hw_monitor", False))
            self._auto_load_last_model = bool(cfg.get("auto_load_last_model", True))
            self._animations_enabled = bool(cfg.get("animations_enabled", True))
            self._is_fullscreen = bool(cfg.get("fullscreen", False))
            self._embed_offer_shown = bool(cfg.get("embed_offer_shown", False))
            self._tour_done = bool(cfg.get("tour_done", False))
            self._remember_window = bool(cfg.get("remember_window", True))
            self._window_geometry = cfg.get("window_geometry", "") or ""
            self._notify_on_done = bool(cfg.get("notify_on_done", True))
            self._auto_save_chats = bool(cfg.get("auto_save_chats", True))
            self._check_updates = bool(cfg.get("check_updates", True))
            if isinstance(cfg.get("last_update_check"), (int, float)):
                self._last_update_check = float(cfg["last_update_check"])
            custom_models_dir = cfg.get("models_dir")
            if custom_models_dir and os.path.isdir(custom_models_dir):
                AI_MODELS_DIR = custom_models_dir
            loaded = cfg.get("loaded_models", [])
            if isinstance(loaded, list):
                self._loaded_models = []
                for p in loaded:
                    if not isinstance(p, str):
                        continue
                    moved = os.path.join(AI_MODELS_DIR, os.path.basename(p))    # the model folder may have moved
                    if os.path.exists(p) or os.path.exists(moved):
                        self._loaded_models.append(p if os.path.exists(p) else moved)
        except Exception:
            pass

    def _save_config(self):
        try:
            os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
            cfg = {
                "theme": self._current_theme_name, "accent": self._current_accent_name,
                "font_size": self._font_size, "language": self._current_lang,
                "ai_temperature": AI_TEMPERATURE,
                "ai_max_tokens": AI_MAX_TOKENS,
                "thinking_enabled": self._thinking_enabled,
                "gpu_mode": GPU_MODE,
                "gpu_share": GPU_SHARE,
                "backend": self._active_backend,
                "model": self._active_model,
                "base_url": self._base_url,
                "loaded_models": self._loaded_models,
                "show_hw_monitor": self._show_hw_monitor,
                "auto_load_last_model": self._auto_load_last_model,
                "animations_enabled": self._animations_enabled,
                "fullscreen": self._is_fullscreen,
                "embed_offer_shown": self._embed_offer_shown,
                "tour_done": self._tour_done,
                "remember_window": self._remember_window,
                "window_geometry": self._window_geometry,
                "notify_on_done": self._notify_on_done,
                "auto_save_chats": self._auto_save_chats,
                "check_updates": self._check_updates,
                "last_update_check": self._last_update_check,
                "speech_lang": self._voice_lang,
                "speech_model": self._whisper_choice,
                "saved_chats_collapsed": self._saved_chats_collapsed,
                "mic_device": self._mic_device,
                "voice_auto_send": self._voice_auto_send,
                "tts_lang_mode": self._tts_lang_mode,
                "tts_voice_tr": self._tts_voices.get("tr", ""),
                "tts_voice_en": self._tts_voices.get("en", ""),
                "tts_rate": self._tts_rate,
                "tts_volume": self._tts_volume,
                "tts_auto_read": self._tts_auto_read,
                "models_dir": AI_MODELS_DIR,
            }
            _write_json(CONFIG_PATH, cfg)
            return True
        except Exception:
            return False

    # ─────────────── BACKEND ───────────────
    def _on_backend_changed(self, idx):
        name = self.backend_combo.itemData(idx)
        if not name: return
        self._active_backend = name
        info = BACKENDS[name]
        bid  = info["id"]

        self.backend_desc_lbl.setText(L(info["description"]))

        # Fill the model combo
        self.model_combo.clear()
        for m in info.get("default_models", []):
            self.model_combo.addItem(m)
        if self._active_model and self._active_backend == name:
            i = self.model_combo.findText(self._active_model)
            if i >= 0:
                self.model_combo.setCurrentIndex(i)
            else:
                self.model_combo.setEditText(self._active_model)

        # Base URL visibility
        needs_url = info["needs_base_url"]
        self.base_url_lbl.setVisible(needs_url)
        self.base_url_input.setVisible(needs_url)
        if needs_url:
            default_url = info.get("default_base_url", "")
            if not self.base_url_input.text():
                self.base_url_input.setText(default_url)

        # GGUF section visibility — with a single container
        is_gguf = bid == "gguf"
        self.gguf_container.setVisible(is_gguf)

        # Ollama refresh button
        self.refresh_models_btn.setVisible(bid == "ollama")

        # model combo visibility — a file picker replaces the combo under GGUF
        self.model_combo_lbl.setVisible(not is_gguf)
        self.model_combo.setVisible(not is_gguf)

        # Test button caption
        if bid == "ollama":
            self.test_btn.setText(L("Ollama'ya Bağlan & Modelleri Getir").replace("&", "&&"))
        else:
            self.test_btn.setText(L("Bağlantıyı Test Et"))
        self._sync_settings_rows()
        self._refresh_think_button()

    def _fetch_ollama_models(self):
        url = self.base_url_input.text().strip() or "http://localhost:11434"
        self.test_result_lbl.setText(L("Ollama modelleri alınıyor..."))
        self.test_result_lbl.setStyleSheet("color:#fbbf24;font-size:11px;")
        t = OllamaModelFetchThread(url)
        t.models_ready.connect(self._on_ollama_models)
        t.start()
        self._ollama_fetch_thread = t

    def _on_ollama_models(self, models):
        if models:
            self.model_combo.clear()
            for m in models:
                self.model_combo.addItem(m)
            self.test_result_lbl.setText(L("{0} model bulundu.").format(len(models)))
            self.test_result_lbl.setStyleSheet("color:#4ade80;font-size:11px;")
        else:
            self.test_result_lbl.setText(L("Model bulunamadı. Ollama çalışıyor mu?"))
            self.test_result_lbl.setStyleSheet("color:#fbbf24;font-size:11px;")

    def _test_connection(self):
        info = BACKENDS[self._active_backend]
        bid  = info["id"]
        self.test_result_lbl.setText(L("Test ediliyor..."))
        self.test_result_lbl.setStyleSheet("color:#fbbf24;font-size:11px;")

        if bid == "ollama":
            self._fetch_ollama_models()
            return

        ready = llm is not None
        self.test_result_lbl.setText(L("Model hazır.") if ready else L("Henüz model yüklenmedi."))
        self.test_result_lbl.setStyleSheet(f"color:{'#4ade80' if ready else '#fbbf24'};font-size:11px;")

    # ─────────────── GGUF ───────────────
    def _change_models_dir(self):
        global AI_MODELS_DIR
        tr_ui = self._is_turkish_ui()
        new_dir = QFileDialog.getExistingDirectory(
            self,
            "Model İndirme Klasörünü Seç" if tr_ui else "Choose Model Download Folder",
            AI_MODELS_DIR,
        )
        if not new_dir or os.path.abspath(new_dir) == os.path.abspath(AI_MODELS_DIR):
            return
        AI_MODELS_DIR = new_dir
        self.storage_models_hint_lbl.set_full_text(
            f"Klasör: {AI_MODELS_DIR}" if tr_ui else f"Folder: {AI_MODELS_DIR}"
        )
        self.storage_models_hint_lbl.setToolTip(AI_MODELS_DIR)
        self._save_config()
        self._populate_storage_models_list()

    # ── Storage: everything the app downloaded ──
    def _model_company(self, path):
        """The catalog company of a model file: by its exact file name, otherwise by its family name."""
        if self._company_index is None:
            by_file, by_name = {}, {}
            for company in self._model_catalog():
                by_name[company["name"]] = company
                for model in company["models"]:
                    for quant in model.get("quants", []):
                        by_file[quant["filename"].lower()] = company
            self._company_index = (by_file, by_name)
        by_file, by_name = self._company_index
        name = os.path.basename(path).lower()
        if name in by_file:
            return by_file[name]
        for pattern, company in ((r"gemma", "Google"), (r"llama", "Meta"), (r"qwen|qwq", "Alibaba (Qwen)"),
                                 (r"mistral|ministral|mixtral|codestral|devstral|magistral", "Mistral AI"),
                                 (r"(?<![a-z])phi", "Microsoft"), (r"deepseek", "DeepSeek")):
            if re.search(pattern, name) and company in by_name:
                return by_name[company]
        return None

    def _company_pixmap(self, company, size):
        """The company's logo, or its letter on a coloured tile when there is no logo."""
        if company.get("logo"):
            return _svg_pixmap(company["logo"], size, company["color"])
        pm = QPixmap(size * 2, size * 2)
        pm.setDevicePixelRatio(2)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(company["color"]))
        p.drawRoundedRect(QRectF(0, 0, size, size), size * 0.28, size * 0.28)
        p.setPen(QColor("white"))
        p.setFont(QFont("Segoe UI", max(6, int(size * 0.42)), QFont.Bold))
        p.drawText(QRectF(0, 0, size, size), Qt.AlignCenter, company["letter"])
        p.end()
        return pm

    @staticmethod
    def _path_size(path):
        if os.path.isfile(path):
            return os.path.getsize(path)
        total = 0
        for folder, _, files in os.walk(path):
            for f in files:
                try:
                    total += os.path.getsize(os.path.join(folder, f))
                except OSError:
                    pass
        return total

    @staticmethod
    def _size_text(size):
        return f"{size / 1000 ** 3:.2f} GB" if size >= 1000 ** 3 else f"{max(size, 1) / 1000 ** 2:.0f} MB"

    def _downloaded_items(self):
        """[(section title, [item])], item: dict(name, path, size, delete, icon, company, badge)."""
        def files_in(folder):
            try:
                return [os.path.join(folder, f) for f in sorted(os.listdir(folder))
                        if os.path.isfile(os.path.join(folder, f))]
            except OSError:
                return []

        active = os.path.abspath(MODEL_PATH) if MODEL_PATH else ""
        downloading = {os.path.abspath(k) for k in self._active_downloads}
        downloading |= {os.path.abspath(d["thread"].part_path) for d in self._voice_downloads.values()
                        if isinstance(d.get("thread"), ModelDownloadThread) and d["thread"].isRunning()}
        sections = []

        models = []
        for path in files_in(AI_MODELS_DIR):
            name = os.path.basename(path)
            if name.lower().endswith((".gguf", ".bin")) and not _is_aux_gguf(name):
                models.append(dict(name=name, path=path, size=self._path_size(path), icon="cpu",
                                   company=self._model_company(path),
                                   badge=L("aktif") if os.path.abspath(path) == active else None,
                                   delete=lambda p=path, n=name: self._delete_storage_model(p, n)))
        sections.append((L("Yapay zekâ modelleri"), models))

        vision = []
        for path in files_in(_vision_dir()) + [p for p in files_in(AI_MODELS_DIR) if _is_aux_gguf(p)]:
            if path.lower().endswith(".gguf"):
                name = os.path.basename(path).replace(".mmproj.gguf", "")
                vision.append(dict(name=name, path=path, size=self._path_size(path), icon="eye",
                                   company=self._model_company(name), badge=None,
                                   delete=lambda p=path, n=name: self._delete_download(p, n, "vision")))
        sections.append((L("Görsel modülleri (resim anlama)"), vision))

        voices = []
        active = self._active_whisper()
        for m in self._WHISPER_MODELS:
            if self._whisper_installed(m["id"]):
                path = self._whisper_model_path(m["id"])
                voices.append(dict(name=m["label"], path=path, size=self._path_size(path), icon="mic", company=None,
                                   badge=L("aktif") if m["id"] == active else None,
                                   delete=lambda x=m["id"]: (self._delete_voice_model(x), self._populate_storage_models_list())))
        for path in self._old_vosk_dirs():
            voices.append(dict(name=L("Eski ses paketi: {0}").format(os.path.basename(path)), path=path,
                               size=self._path_size(path), icon="mic", company=None, badge=L("kullanılmıyor"),
                               delete=lambda p=path: self._delete_old_vosk_dir(p)))
        sections.append((L("Konuşma tanıma"), voices))

        search = []
        if os.path.exists(EMBED_MODEL_PATH):
            search.append(dict(name=EMBED_MODEL["name"], path=EMBED_MODEL_PATH, size=self._path_size(EMBED_MODEL_PATH),
                               icon="search", company=None, badge=None,
                               delete=lambda: self._delete_download(EMBED_MODEL_PATH, EMBED_MODEL["name"], "embed")))
        sections.append((L("Belge arama modeli"), search))

        partial = []
        folders = [AI_MODELS_DIR, _vision_dir(), os.path.dirname(EMBED_MODEL_PATH),
                   os.path.join(BASE_DIR, "models", "_downloads")]
        for path in [p for folder in folders for p in files_in(folder)]:
            if path.endswith(".part") or (path.endswith(".zip") and "_downloads" in path):
                busy = os.path.abspath(path) in downloading or os.path.abspath(path[:-5]) in downloading
                name = os.path.basename(path)[:-5] if path.endswith(".part") else os.path.basename(path)
                partial.append(dict(name=name, path=path, size=self._path_size(path), icon="download",
                                    company=None, badge=L("indiriliyor") if busy else None,
                                    delete=None if busy else (lambda p=path, n=name: self._delete_download(p, n, "partial"))))
        sections.append((L("Yarım kalan indirmeler"), partial))

        if getattr(sys, "frozen", False) and os.path.isdir(CUDA_ENGINE_DIR):
            sections.append((L("NVIDIA CUDA motoru"), [dict(
                name=L("Kurulumla eklendi; kaldırmak için kurulumu yeniden çalıştır."), path=CUDA_ENGINE_DIR,
                size=self._path_size(CUDA_ENGINE_DIR), icon="cpu", company=None,
                badge=L("kullanılıyor") if CUDA_ACTIVE else None, delete=None)]))
        return sections

    def _storage_row(self, item):
        row = QHBoxLayout()
        row.setContentsMargins(12, 8, 8, 8)
        row.setSpacing(10)
        if item["company"]:
            icon = QLabel()
            icon.setPixmap(self._company_pixmap(item["company"], 18))
            icon.setFixedSize(18, 18)
            icon.setStyleSheet("background:transparent;")
        else:
            icon = SvgLabel(item["icon"], 16, "#9a9a9a")
        row.addWidget(icon)
        name_lbl = ElidedLabel(item["name"])
        name_lbl.setToolTip(item["path"])
        name_lbl.setStyleSheet("color:#e6e6e6;font-size:12px;background:transparent;"
                               + ("font-weight:bold;" if item["badge"] == L("aktif") else ""))
        row.addWidget(name_lbl, 1)
        if item["badge"]:
            badge = QLabel(item["badge"])
            badge.setStyleSheet("color:#8ab4ff;background:rgba(59,130,246,0.16);border-radius:8px;"
                                "padding:2px 8px;font-size:10px;font-weight:bold;")
            row.addWidget(badge)
        size_lbl = QLabel(self._size_text(item["size"]))
        size_lbl.setStyleSheet("color:#9a9a9a;font-size:12px;background:transparent;")
        row.addWidget(size_lbl)
        if item["delete"]:
            del_btn = SvgButton("trash-2", icon_size=14, icon_color="#f87171")
            del_btn.setToolTip(L("Sil"))
            del_btn.clicked.connect(lambda _, f=item["delete"]: f())
        else:
            del_btn = QWidget()
        del_btn.setFixedSize(32, 32)
        if isinstance(del_btn, QPushButton):
            del_btn.setCursor(Qt.PointingHandCursor)
            del_btn.setStyleSheet(
                "QPushButton{background:transparent;border:1px solid #333333;border-radius:8px;}"
                "QPushButton:hover{background:rgba(248,113,113,0.12);border:1px solid #f87171;}")
        else:
            del_btn.setStyleSheet("background:transparent;")
        row.addWidget(del_btn)
        w = QWidget()
        w.setObjectName("store_row")
        w.setAttribute(Qt.WA_StyledBackground, True)
        w.setStyleSheet("#store_row{background:#1a1a1a;border:1px solid #333333;border-radius:10px;}")
        w.setLayout(row)
        return w

    def _populate_storage_models_list(self):
        # While the settings panel is rebuilt, the old (deleted) list may not be replaced yet
        if not hasattr(self, "_storage_models_layout") or _qt_deleted(self._storage_models_layout):
            return
        lay = self._storage_models_layout
        while lay.count():
            w = lay.takeAt(0).widget()
            if w:
                w.setParent(None)
        sections = self._downloaded_items()
        items = [item for _, rows in sections for item in rows]
        total = QLabel(L("Toplam {0} · {1} öğe").format(self._size_text(sum(i["size"] for i in items)), len(items))
                       if items else L("Henüz indirilmiş bir şey yok."))
        total.setStyleSheet("color:#c8c8c8;font-size:12px;font-weight:bold;background:transparent;padding:2px 2px 4px 2px;")
        lay.addWidget(total)
        for title, rows in sections:
            if not rows:
                continue
            head = QLabel(f"{title} · {self._size_text(sum(i['size'] for i in rows))}")
            head.setStyleSheet("color:#9a9a9a;font-size:11px;font-weight:bold;background:transparent;padding:10px 2px 2px 2px;")
            lay.addWidget(head)
            for item in rows:
                lay.addWidget(self._storage_row(item))

    def _delete_download(self, path, name, kind):
        """Vision modules, the search model and partial downloads; whatever holds the file lets it go first."""
        reply = QMessageBox.question(
            self, L("Sil"), L("'{0}' bilgisayarından silinecek. Emin misin?").format(name),
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply != QMessageBox.Yes:
            return
        if kind == "vision":
            self._release_vision_handler()
        elif kind == "embed":
            if self._doc_thread is not None and self._doc_thread.isRunning():
                self.notify(L("Belgeler hazırlanırken arama modeli silinemez. Biraz sonra tekrar dene."), "warning")
                return
            self._embedder = None
        gc.collect()
        try:
            os.remove(path)
        except OSError as e:
            self._notify_error("storage-delete", e, L("Dosya silinemedi"))
        self._populate_storage_models_list()

    def _delete_storage_model(self, path, fname):
        tr_ui = self._is_turkish_ui()
        reply = QMessageBox.question(
            self,
            "Modeli Sil" if tr_ui else "Delete Model",
            (f"'{fname}' dosyası kalıcı olarak silinecek. Onaylıyor musun?" if tr_ui
             else f"'{fname}' will be permanently deleted. Are you sure?"),
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        global llm, MODEL_PATH
        abspath = os.path.abspath(path)
        was_active = bool(MODEL_PATH) and os.path.abspath(MODEL_PATH) == abspath

        if was_active:
            # The file stays open while the model is in memory; Windows refuses to delete it
            self._finish_generation_now()
            self._release_vision_handler()
            llm = None
            MODEL_PATH = None
            gc.collect()
        try:
            if os.path.exists(path):
                os.remove(path)
        except OSError as e:
            if was_active:
                self._show_no_model()
            self._notify_error("model-delete", e, L("Dosya silinemedi"))
            return
        try:
            vision_file = _vision_target_path(path)
            if os.path.exists(vision_file):
                os.remove(vision_file)
        except OSError:
            pass

        # Remove from the loaded model list
        self._loaded_models = [m for m in self._loaded_models if os.path.abspath(m) != abspath]

        # If it is the active model, unload it from memory
        if was_active:
            self._show_no_model()
            if hasattr(self, "model_combo"):
                self.model_combo.setEditText("")

        self._save_config()
        self._populate_model_list()
        self._populate_storage_models_list()

    def _set_fullscreen(self, on, save=True):
        self._is_fullscreen = bool(on)
        if self._is_fullscreen:
            self.showFullScreen()
        else:
            self.showNormal()
        toggle = getattr(self, "fullscreen_toggle_btn", None)
        if toggle is not None and not _qt_deleted(toggle) and toggle.isChecked() != self._is_fullscreen:
            toggle.blockSignals(True)
            toggle.setChecked(self._is_fullscreen)
            toggle.blockSignals(False)
        if save:
            self._save_config()

    def _toggle_fullscreen(self):
        self._set_fullscreen(not self._is_fullscreen)

    # ── Window / system ──
    _RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"

    def _autostart_command(self):
        if getattr(sys, "frozen", False):
            return f'"{sys.executable}"'
        exe = sys.executable
        pythonw = os.path.join(os.path.dirname(exe), "pythonw.exe")
        if os.path.exists(pythonw):
            exe = pythonw  # no console window
        return f'"{exe}" "{os.path.abspath(__file__)}"'

    def _autostart_enabled(self):
        if winreg is None:
            return False
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self._RUN_KEY) as key:
                winreg.QueryValueEx(key, "DeskLLM")
            return True
        except OSError:
            return False

    def _set_autostart(self, on):
        if winreg is None:
            return False
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self._RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
                if on:
                    winreg.SetValueEx(key, "DeskLLM", 0, winreg.REG_SZ, self._autostart_command())
                else:
                    try:
                        winreg.DeleteValue(key, "DeskLLM")
                    except FileNotFoundError:
                        pass
            return True
        except OSError:
            return False

    def _bring_to_front(self):
        if self.isMinimized():
            if self._is_fullscreen:
                self.showFullScreen()
            else:
                self.showNormal()
        self.raise_()
        self.activateWindow()

    def _notify_response_done(self, text):
        if not self._notify_on_done or (self.isActiveWindow() and not self.isMinimized()):
            return
        QApplication.alert(self)  # the taskbar icon flashes
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        if getattr(self, "_tray", None) is None:
            self._tray = QSystemTrayIcon(QApplication.windowIcon(), self)
            self._tray.setToolTip("DeskLLM")
            self._tray.messageClicked.connect(self._bring_to_front)
            self._tray.activated.connect(lambda _reason: self._bring_to_front())
        self._tray.show()
        preview = " ".join(text.split())
        if len(preview) > 140:
            preview = preview[:140].rstrip() + "…"
        self._tray.showMessage(L("Cevap hazır"), preview or L("Model cevabını tamamladı."),
                               QSystemTrayIcon.Information, 6000)

    def closeEvent(self, event):
        self._finish_generation_now()
        _cuda_trial_end()
        if self._remember_window:
            self._window_geometry = bytes(self.saveGeometry().toHex()).decode()
            self._save_config()
        if getattr(self, "_tray", None) is not None:
            self._tray.hide()
        super().closeEvent(event)

    def _show_model_switcher_menu_at(self, btn):
        menu = QMenu(self)
        menu.setStyleSheet(f"""
            QMenu {{
                background:#1e1e1e;
                border:1px solid #333333;
                border-radius:8px;
                padding:4px;
            }}
            QMenu::item {{
                color:#c8c8c8;
                padding:8px 16px;
                border-radius:6px;
                font-size:12px;
            }}
            QMenu::item:selected {{
                background:{current_accent};
                color:white;
            }}
            QMenu::separator {{
                height:1px;
                background:#333333;
                margin:4px 0;
            }}
        """)
        models = [os.path.abspath(m) for m in self._loaded_models]
        if os.path.isdir(AI_MODELS_DIR):
            for f in sorted(os.listdir(AI_MODELS_DIR)):
                fp = os.path.abspath(os.path.join(AI_MODELS_DIR, f))
                if f.lower().endswith((".gguf", ".bin")) and fp not in models:
                    models.append(fp)

        if not models:
            action = menu.addAction(L("Yüklü model yok — Ayarlar'dan ekle"))
            action.setEnabled(False)
        else:
            for path in models:
                name = os.path.basename(path)
                is_active = bool(MODEL_PATH) and os.path.abspath(path) == os.path.abspath(MODEL_PATH)
                label = f"✓  {name}" if is_active else f"     {name}"
                action = menu.addAction(label)
                action.setData(path)
                if is_active:
                    action.setEnabled(False)
            menu.addSeparator()

        browse = menu.addAction(L("📂  Bilgisayardan seç..."))
        browse.setData("__browse__")

        # Open the menu above the button
        pos = btn.mapToGlobal(btn.rect().topLeft())
        pos.setY(pos.y() - menu.sizeHint().height())
        chosen = menu.exec(pos)
        if chosen:
            data = chosen.data()
            if data == "__browse__":
                self._settings_open = True
                self._set_settings_category("model")
                self._refresh_sidebar_action_styles()
                self._sync_center_view()
            elif data and os.path.exists(data):
                self._switch_model(data)

    def _populate_model_list(self):
        self._populate_storage_models_list()
        if not hasattr(self, "_model_list_layout"):
            return
        for i in reversed(range(self._model_list_layout.count())):
            w = self._model_list_layout.itemAt(i).widget()
            if w: w.setParent(None)

        # Merge _loaded_models with the contents of the ai_models folder
        all_models = list(self._loaded_models)
        if os.path.isdir(AI_MODELS_DIR):
            for f in sorted(os.listdir(AI_MODELS_DIR)):
                fp = os.path.join(AI_MODELS_DIR, f)
                if f.lower().endswith((".gguf", ".bin")):
                    if not any(os.path.abspath(fp) == os.path.abspath(m) for m in all_models):
                        all_models.append(fp)

        if not all_models:
            lbl = QLabel(L("Henüz model eklenmedi. Aşağıdaki düğmeyle bir .gguf dosyası seç."))
            lbl.setWordWrap(True)
            lbl.setStyleSheet("color:#9a9a9a;font-size:12px;background:transparent;")
            self._model_list_layout.addWidget(lbl)
            return

        active = os.path.abspath(MODEL_PATH) if MODEL_PATH else ""
        for path in all_models:
            fname = os.path.basename(path)
            is_active = os.path.abspath(path) == active
            row = QHBoxLayout()
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(6)
            ic = "play" if is_active else "cpu"
            ic_col = "#ffffff" if is_active else "#9a9a9a"
            btn = SvgButton(ic, fname, icon_size=14, icon_color=ic_col)
            company = self._model_company(path)
            if company:
                btn.setIcon(QIcon(self._company_pixmap(company, 16)))
                btn.setIconSize(QSize(16, 16))
            btn.setCursor(Qt.PointingHandCursor)
            btn.setFixedHeight(36)
            btn.setToolTip(L("Bu modele geç") if not is_active else L("Şu an kullanılan model"))
            if is_active:
                btn.setStyleSheet(
                    "QPushButton{background:rgba(59,130,246,0.16);color:#ffffff;border:1px solid " + SETTINGS_ACCENT + ";"
                    "border-radius:9px;font-size:12px;font-weight:bold;text-align:left;padding:0 12px;}"
                )
            else:
                btn.setStyleSheet(
                    "QPushButton{background:#1a1a1a;color:#c8c8c8;border:1px solid #333333;border-radius:9px;"
                    "font-size:12px;text-align:left;padding:0 12px;}"
                    "QPushButton:hover{border:1px solid #4a4a4a;color:#ffffff;}"
                )
            btn.clicked.connect(lambda _, p=path: self._switch_model(p))
            row.addWidget(btn, 1)
            del_btn = SvgButton("trash-2", icon_size=14, icon_color="#9a9a9a")
            del_btn.setFixedSize(36, 36)
            del_btn.setCursor(Qt.PointingHandCursor)
            del_btn.setToolTip(L("Listeden kaldır (dosya silinmez)"))
            del_btn.setStyleSheet(
                "QPushButton{background:transparent;border:1px solid #333333;border-radius:9px;}"
                "QPushButton:hover{background:rgba(248,113,113,0.12);border:1px solid #f87171;}"
            )
            del_btn.clicked.connect(lambda _, p=path: self._remove_model_from_list(p))
            row.addWidget(del_btn)
            w = QWidget()
            w.setStyleSheet("background:transparent;")
            w.setLayout(row)
            self._model_list_layout.addWidget(w)

    def _remove_model_from_list(self, path):
        abspath = os.path.abspath(path)
        self._loaded_models = [m for m in self._loaded_models if os.path.abspath(m) != abspath]
        self._populate_model_list()

    def _browse_model(self):
        start_dir = os.path.dirname(MODEL_PATH) if MODEL_PATH else BASE_DIR
        path, _ = QFileDialog.getOpenFileName(self, L("Model Seç"), start_dir, L("GGUF Modeller") + " (*.gguf);;" + L("Tüm Dosyalar") + " (*)")
        if not path: return
        path = os.path.abspath(path)
        if not os.path.isfile(path):
            self.notify(L("Dosya bulunamadı. Taşınmış ya da silinmiş olabilir."), "error", detail=path)
            return
        if not any(os.path.abspath(m) == path for m in self._loaded_models):
            self._loaded_models.append(path)
            self._populate_model_list()
        self._load_gguf_model(path)

    def _switch_model(self, path):
        self._load_gguf_model(path)

    def _load_gguf_model(self, path, reload=False):
        global llm, MODEL_PATH
        if not HAS_LLAMA_CPP:
            message = L("llama-cpp-python kurulu değil.\nKurmak için: pip install llama-cpp-python")
            if LLAMA_LOAD_ERROR:
                message = L("Kurulu llama-cpp-python bu bilgisayarda açılamadı. Büyük ihtimalle ekran kartına uymayan bir sürüm kurulu; README'deki kurulum adımlarına bak.\n\n{0}").format(LLAMA_LOAD_ERROR)
            self.notify(message, "error", title=L("Eksik Paket"))
            return
        path = os.path.abspath(path)
        if not reload and MODEL_PATH and os.path.abspath(path) == os.path.abspath(MODEL_PATH):
            self.model_status_lbl.setText(L("Bu model zaten aktif."))
            return
        self.model_status_lbl.setText(L("Yükleniyor: {0}").format(os.path.basename(path)))
        self.model_status_lbl.setStyleSheet("color:#fbbf24;font-size:11px;")
        self.send_button.setEnabled(False)
        self._release_vision_handler()
        try: del llm
        except:
            pass
        llm = None
        MODEL_PATH = None
        self._model_load_thread = ModelLoadThread(path)
        self._model_load_thread.finished.connect(lambda new_llm: self._on_gguf_loaded(new_llm, path))
        self._model_load_thread.error.connect(self._on_model_error)
        self._model_load_thread.finished.connect(lambda *_: self._refresh_sidebar_model_status())
        self._model_load_thread.error.connect(lambda *_: QTimer.singleShot(0, self._refresh_sidebar_model_status))
        self._model_load_thread.start()
        self._refresh_sidebar_model_status()

    def _on_gguf_loaded(self, new_llm, path):
        global llm, MODEL_PATH
        llm = new_llm
        MODEL_PATH = path
        fname = os.path.basename(path)
        self._active_model = fname
        self.active_model_lbl.setText(self._active_model_text())
        self.active_model_lbl.setStyleSheet("color:#4ade80;font-size:12px;background:transparent;")
        self.warn_icon.set_icon("check", "#4ade80")
        self.model_status_lbl.setText(L("{0} yüklendi!").format(fname))
        self.model_status_lbl.setStyleSheet("color:#4ade80;font-size:11px;")
        self.send_button.setEnabled(True)
        self._populate_model_list()
        self._update_composer_model_btn()
        self._refresh_sidebar_model_status()
        self._refresh_think_button()
        self._save_config()
        QTimer.singleShot(3000, lambda: self.model_status_lbl.setText(""))
        if self._reload_pending:
            QTimer.singleShot(0, self._apply_load_settings)

    def _active_model_text(self):
        text = L("Aktif: {0}").format(os.path.basename(MODEL_PATH))
        device = _device_label(llm)
        return f"{text}  ·  {device}" if device else text

    def _show_no_model(self):
        self.active_model_lbl.setText(L("Henüz GGUF model seçilmedi"))
        self.active_model_lbl.setStyleSheet("color:#fbbf24;font-size:12px;background:transparent;")
        self.warn_icon.set_icon("alert-triangle", "#fbbf24")
        self._populate_model_list()
        self._update_composer_model_btn()
        self._refresh_sidebar_model_status()
        self._refresh_think_button()

    def _on_model_error(self, err):
        self.model_status_lbl.setText(L("Yükleme başarısız!"))
        self.model_status_lbl.setStyleSheet("color:#f87171;font-size:11px;")
        self.send_button.setEnabled(True)
        self._show_no_model()
        self._notify_error("model-load", err, L("Model yüklenemedi"))

    # ─────────────── SETTINGS ───────────────
    def _divider(self):
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setStyleSheet("color:#3d3d3d;background:#3d3d3d;max-height:1px;")
        return line

    def _theme_btn_style(self, active):
        if active:
            return f"background:{current_accent};color:white;border:none;border-radius:8px;font-size:11px;padding:0 10px;"
        return "background:#242424;color:#c8c8c8;border:1px solid #3d3d3d;border-radius:8px;font-size:11px;padding:0 10px;"

    def _apply_accent(self, name):
        global current_accent
        self._current_accent_name = "Mavi"
        current_accent = ACCENT_COLORS["Mavi"]
        self._refresh_stylesheet()
        self._save_config()

    def _choose_theme(self, name):
        """The theme is set once at start, so a new choice takes effect after a restart."""
        self._current_theme_name = name
        for n, btn in self._theme_buttons.items():
            btn.setChecked(n == name)
            btn.setStyleSheet(self._lang_btn_style(n == name))
        self.theme_restart_row.setVisible(name != THEME_NAME)
        self._save_config()

    def _restart_app(self):
        global llm
        if not self.close():
            return
        self._release_vision_handler()
        llm = None
        gc.collect()        # the new window loads the model again; the card must be free by then
        args = [] if getattr(sys, "frozen", False) else [os.path.abspath(__file__)]
        QProcess.startDetached(sys.executable, args, BASE_DIR)
        QApplication.quit()

    def _apply_theme(self, name):
        global current_theme
        self._current_theme_name = "Koyu"
        current_theme = THEMES["Koyu"]
        self._refresh_stylesheet()
        self._save_config()

    def _refresh_stylesheet(self):
        self.setStyleSheet(build_app_stylesheet(current_theme, current_accent))
        self.scroll.setStyleSheet(f"border:none;background:{current_theme['bg']};")
        self.chat_container.setStyleSheet(f"background:{current_theme['bg']};")
        self._style_home_screen()
        self._style_recommendations_panel()
        self._style_composer((not self.chat_history) and (not self._settings_open))
        if hasattr(self, "_settings_category_buttons"):
            self._set_settings_category(self._settings_active_category)
        self._refresh_sidebar_action_styles()
        self._apply_font_size_to_ui()

    def _lang_btn_style(self, active):
        if active:
            return ("QPushButton{background:" + SETTINGS_ACCENT + ";color:white;border:none;border-radius:8px;"
                    "font-size:12px;font-weight:bold;padding:0 16px;}")
        return ("QPushButton{background:transparent;color:#c8c8c8;border:none;border-radius:8px;"
                "font-size:12px;padding:0 16px;}QPushButton:hover{color:#ffffff;}")

    def _on_lang_segment_clicked(self, name, btn):
        if name == self._current_lang:
            btn.setChecked(True)  # pressing the selected language again must not clear the selection
            return
        self._apply_language(name)

    def _toggle_lang_dropdown(self):
        self._lang_open = not self._lang_open
        self._lang_dropdown.setVisible(self._lang_open)
        self.lang_toggle_btn.set_icon("chevron-down" if self._lang_open else "chevron-right", "#9a9a9a")
        self.lang_toggle_btn.setText(self._current_lang)

    def _apply_language(self, lang_name):
        global current_lang_name
        self._current_lang = lang_name
        current_lang_name  = lang_name
        for n, btn in self._lang_buttons.items():
            btn.setChecked(n == lang_name)
            btn.setStyleSheet(self._lang_btn_style(n == lang_name))
        self._lang_open = False
        self._lang_dropdown.setVisible(False)
        self.lang_toggle_btn.set_icon("chevron-right", "#9a9a9a")
        self.lang_toggle_btn.setText(lang_name)
        self._refresh_welcome_message()
        self._update_ui_texts()
        self._save_config()

    def _update_ui_texts(self):
        # Rebuild the panel for the L() texts in the settings panel. The language button is
        # inside this panel; deferred so it is not deleted before its click signal ends.
        QTimer.singleShot(0, self._rebuild_settings_for_language)
        self.recommendations_button.setText(self._recommendations_text("sidebar"))
        self.new_chat_button.setText(T("new_chat"))
        self.save_chat_button.setText(T("save_chat"))
        self.saved_label.setText(T("saved_chats"))
        self.settings_button.setText(T("settings"))
        self.search_input.setPlaceholderText(T("search_placeholder"))
        if getattr(self, "_composer_disclaimer", None) is not None:
            self._composer_disclaimer.setText(L("Yapay zekâ hata yapabilir. Önemli bilgileri kontrol et."))
        self.input.setPlaceholderText(L("Kod sorunuzu yazın...") if self._chat_mode == "code" else T("input_placeholder"))
        self._refresh_welcome_message()
        self._retranslate_static_widgets()
        self._sync_center_view()

    def _rebuild_settings_for_language(self):
        active = self._settings_active_category
        self._rebuild_settings_panel()
        self._on_backend_changed(self.backend_combo.currentIndex())
        self._set_settings_category(active)
        if llm is not None and MODEL_PATH:
            self.active_model_lbl.setText(self._active_model_text())
            self.active_model_lbl.setStyleSheet("color:#4ade80;font-size:12px;background:transparent;")
            self.warn_icon.set_icon("check", "#4ade80")

    def _thinking_unavailable(self):
        """True if the selected model cannot think; with no model loaded the preference can still change."""
        no_model_yet = llm is None and BACKENDS[self._active_backend]["id"] == "gguf"
        return not no_model_yet and not self._model_can_think()

    def _refresh_think_button(self):
        if not hasattr(self, "think_button"):
            return
        unavailable = self._thinking_unavailable()
        on = self._thinking_enabled and not unavailable
        self.think_button.set_icon("brain", "#3b82f6" if on else COMPOSER_ICON_COLOR)
        self.think_button.setCursor(Qt.ArrowCursor if unavailable else Qt.PointingHandCursor)
        if unavailable:
            self.think_button.setToolTip(L("Bu model düşünme modunu desteklemiyor."))
        else:
            self.think_button.setToolTip(L("Düşünme açık. Kapatmak için tıkla.") if on else L("Düşünme kapalı. Açmak için tıkla."))

    def _toggle_thinking(self):
        if self._thinking_unavailable():
            return
        self._thinking_enabled = not self._thinking_enabled
        self._refresh_think_button()
        self._save_config()

    def _retranslate_static_widgets(self):
        self._refresh_think_button()
        """Açılışta bir kez kurulan ve L() ile yazılmış metinleri yeni dile göre günceller."""
        self.new_chat_button.setToolTip(L("Yeni sohbet (Ctrl+N)"))
        self.plus_button.setToolTip(L("Dosya veya resim ekle (ekran görüntüsünü Ctrl+V ile de yapıştırabilirsin)"))
        self._render_saved_chats()
        self._sidebar_dl_title.setText(L("İndirmeler"))
        self._refresh_sidebar_downloads()
        self._refresh_sidebar_model_status()
        self._code_mode_lbl.setText(L("  Kod Asistanı Modu — Sorularınıza kod ile cevap verilir"))
        self._code_mode_exit_btn.setText(L("Normal Moda Dön"))
        self._update_composer_model_btn()

        # Model Library
        self._reco_title_lbl.setText(L("Model Kütüphanesi"))
        self._reco_subtitle_lbl.setText(L("Bilgisayarına en uygun modeli bul, tek tıkla indir"))
        self._library_filters_title.setText(L("Gelişmiş filtreler"))
        self._library_filter_reset_btn.setText(L("Temizle"))
        self._company_search_input.setPlaceholderText(L("Model, marka veya özellik ara…  (ör. qwen kod, türkçe, hafif)"))
        self._library_empty_lbl.setText(L("Bu seçimlere uyan model bulunamadı."))
        self._library_empty_btn.setText(L("Filtreleri ve aramayı temizle"))
        self._model_detail_title.setText(L("Model detayı"))
        self._refresh_recommendations_panel(force=True)
        if self._detail_ref and not self._model_detail_panel.isHidden():
            self._show_model_detail(*self._detail_ref)

    def _on_font_size_changed(self, val):
        self._font_size = val
        self.font_val_lbl.setText(f"{val}px")
        self._apply_font_size_to_ui()
        self._save_config()

    def toggle_sidebar(self):
        opening = not self.left_panel.isVisible()
        if self._sidebar_anim is not None:
            self._sidebar_anim.stop()

        start_width = self.left_panel.width()
        end_width = self._sidebar_width if opening else 0

        if opening:
            self.left_panel.setVisible(True)

        duration = 180 if self._animations_enabled else 0

        min_anim = QPropertyAnimation(self.left_panel, b"minimumWidth", self)
        min_anim.setDuration(duration)
        min_anim.setStartValue(start_width)
        min_anim.setEndValue(end_width)
        min_anim.setEasingCurve(QEasingCurve.OutCubic)

        max_anim = QPropertyAnimation(self.left_panel, b"maximumWidth", self)
        max_anim.setDuration(duration)
        max_anim.setStartValue(start_width)
        max_anim.setEndValue(end_width)
        max_anim.setEasingCurve(QEasingCurve.OutCubic)

        group = QParallelAnimationGroup(self)
        group.addAnimation(min_anim)
        group.addAnimation(max_anim)
        if not opening:
            group.finished.connect(lambda: self.left_panel.setVisible(False))
        self._sidebar_anim = group
        group.start()

        self.sidebar_toggle_btn.set_icon(
            "panel-left-close" if opening else "panel-left-open", "#9a9a9a"
        )

    def toggle_settings(self):
        self._settings_open = not self._settings_open
        if self._settings_open:
            self._recommendations_open = False
        self._sync_center_view()

    def _make_assistant_card_button(self, asst: dict) -> QPushButton:
        """Creates a card button for the assistant list."""
        btn = QPushButton()
        btn.setCursor(Qt.PointingHandCursor)
        btn.setCheckable(True)
        btn.setFixedHeight(56)

        # Icon + title + description — layout trick instead of custom paint
        inner = QWidget()
        inner.setAttribute(Qt.WA_TransparentForMouseEvents)
        row = QHBoxLayout(inner)
        row.setContentsMargins(10, 6, 10, 6)
        row.setSpacing(10)

        icon_lbl = SvgLabel(asst["icon"], 18, asst["color"])
        row.addWidget(icon_lbl)

        text_col = QVBoxLayout()
        text_col.setSpacing(1)
        name_lbl = QLabel(asst["name"])
        name_lbl.setStyleSheet("color:white;font-size:12px;font-weight:bold;background:transparent;")
        name_lbl.setAttribute(Qt.WA_TransparentForMouseEvents)
        desc_lbl = QLabel(asst["desc"])
        desc_lbl.setStyleSheet("color:#9a9a9a;font-size:10px;background:transparent;")
        desc_lbl.setAttribute(Qt.WA_TransparentForMouseEvents)
        text_col.addWidget(name_lbl)
        text_col.addWidget(desc_lbl)
        row.addLayout(text_col)
        row.addStretch()

        # overlay layout inside btn
        overlay = QHBoxLayout(btn)
        overlay.setContentsMargins(0, 0, 0, 0)
        overlay.addWidget(inner)

        btn.setStyleSheet(self._assistant_btn_style(asst["color"], False))
        btn.clicked.connect(lambda checked, a=asst: self._select_assistant(a))
        # store refs for styling
        btn._asst_color = asst["color"]
        btn._asst_name_lbl = name_lbl
        btn._asst_desc_lbl = desc_lbl
        btn._asst_icon_lbl = icon_lbl
        return btn

    def _assistant_btn_style(self, color: str, active: bool) -> str:
        if active:
            return (f"QPushButton{{background:{color}22;border:1.5px solid {color}88;"
                    "border-radius:12px;text-align:left;}}"
                    f"QPushButton:hover{{background:{color}33;}}")
        return ("QPushButton{background:#1a1a1a;border:1px solid #333333;"
                "border-radius:12px;text-align:left;}"
                "QPushButton:hover{background:#2c2c2c;border-color:#4a4a4a;}")

    def _refresh_assistant_button_styles(self):
        for asst in self._assistant_definitions:
            btn = self._assistant_buttons.get(asst["id"])
            if btn:
                active = (asst["id"] == self._active_assistant_id)
                btn.setChecked(active)
                btn.setStyleSheet(self._assistant_btn_style(asst["color"], active))
                # name colour
                color = asst["color"] if active else "white"
                btn._asst_name_lbl.setStyleSheet(
                    f"color:{color};font-size:12px;font-weight:bold;background:transparent;"
                )

    def _select_assistant(self, asst: dict):
        """Switches to an assistant."""
        if not self._confirm_leave_chat():
            return
        self._active_assistant_id = asst["id"]
        mode = asst["mode"]

        # Apply the mode
        if mode == "code":
            self._chat_mode = "code"
            self.mode_bar.setVisible(True)
            self.input.setPlaceholderText(L("Kod sorunuzu yazın..."))
        elif mode == "image":
            self._chat_mode = "image"
            self.mode_bar.setVisible(True)
            self.input.setPlaceholderText(L("Resim tanımını yazın..."))
        else:
            self._chat_mode = "normal"
            self.mode_bar.setVisible(False)
            self.input.setPlaceholderText(T("input_placeholder"))

        self._active_assistant_system_hint = asst.get("system_hint")
        self._refresh_assistant_button_styles()

        # Clear the chat and close the assistants panel
        self._assistants_panel_open = False
        self.assistants_panel_widget.setVisible(False)
        self.assistants_button.setStyleSheet(self._sidebar_action_style(False))
        self.clear_chat()

    def _toggle_assistants_panel(self):
        """Opens/closes the assistant list in the left panel."""
        self._assistants_panel_open = not self._assistants_panel_open
        self.assistants_panel_widget.setVisible(self._assistants_panel_open)
        # Opening the panel closes settings
        if self._assistants_panel_open:
            self._settings_open = False
            self._recommendations_open = False
            self._sync_center_view()
        self._refresh_assistant_button_styles()
        # Show the button style as active/inactive
        self.assistants_button.setStyleSheet(
            self._sidebar_action_style(self._assistants_panel_open)
        )

    def _sidebar_action_style(self, active: bool) -> str:
        if active:
            return (f"QPushButton{{background:{current_accent}22;color:{current_accent};"
                    f"border:1.5px solid {current_accent}66;border-radius:12px;"
                    "padding:10px;font-weight:bold;}}"
                    f"QPushButton:hover{{background:{current_accent}33;}}")
        return ("QPushButton{background:transparent;color:#c8c8c8;border:1px solid #333333;"
                "border-radius:12px;padding:10px;font-weight:bold;}"
                "QPushButton:hover{background:#2c2c2c;color:white;border-color:#4a4a4a;}")

    def _toggle_code_mode(self):
        if not self._confirm_leave_chat():
            return
        if self._chat_mode == "normal":
            self._chat_mode = "code"
            self.code_mode_button.setChecked(True)
            self.mode_bar.setVisible(True)
            self.input.setPlaceholderText(L("Kod sorunuzu yazın..."))
            self.clear_chat()
        else:
            self._chat_mode = "normal"
            self.code_mode_button.setChecked(False)
            self.mode_bar.setVisible(False)
            self.input.setPlaceholderText(T("input_placeholder"))
            self.clear_chat()

    # ─────────────── AUTOSAVE ───────────────
    def _chat_payload(self):
        return {"history": _history_to_serializable(self.chat_history), "documents": list(self._docs_wanted)}

    def _autosave(self):
        if not self.chat_history: return
        has_reply = any(_history_role(e) == "assistant" and _history_content(e).strip() for e in self.chat_history)
        if self._auto_save_chats and has_reply and self._has_unsaved_chat() and self.save_chat():
            return      # save_chat also updates the backup
        try:
            os.makedirs(os.path.dirname(AUTOSAVE_PATH), exist_ok=True)
            _write_json(AUTOSAVE_PATH, {**self._chat_payload(), "path": self._current_chat_path})
        except: pass
        self._update_saved_chat()

    def _update_saved_chat(self):
        """Updates the open chat's file if it is saved; saved chats do not wait for a manual save."""
        path = self._current_chat_path
        if not path or not path.endswith(".json"):
            return False
        try:
            _write_json(path, self._chat_payload())
        except OSError:
            return False
        self.add_saved_chat_button(os.path.basename(path), path)
        return True

    def _has_unsaved_chat(self):
        return bool(self.chat_history) and not (self._current_chat_path or "").endswith(".json")

    def _ask_unsaved_chat(self):
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Question)
        box.setWindowTitle(L("Sohbet Kaydedilmedi"))
        box.setText(L("Bu sohbet henüz kaydedilmedi. Kaydetmezsen silinecek."))
        save = box.addButton(L("Kaydet"), QMessageBox.AcceptRole)
        discard = box.addButton(L("Kaydetme"), QMessageBox.DestructiveRole)
        cancel = box.addButton(L("Vazgeç"), QMessageBox.RejectRole)
        box.setDefaultButton(save)
        box.setEscapeButton(cancel)
        box.exec()
        clicked = box.clickedButton()
        return "save" if clicked == save else "discard" if clicked == discard else "cancel"

    def _confirm_leave_chat(self):
        """Before leaving the open chat: asks if unsaved, stops ongoing generation and keeps the partial answer."""
        unsaved = self._has_unsaved_chat()
        if not unsaved:
            choice = "discard"
        else:
            choice = "save" if self._auto_save_chats else self._ask_unsaved_chat()
        if choice == "cancel":
            return False
        self._finish_generation_now()
        if choice == "save":
            return bool(self.save_chat())
        if unsaved:         # the user chose not to save, and the chat is leaving the screen anyway
            pending = {"images": self._attached_images}
            self._remove_chat_files(self.chat_history + [pending], self._docs_wanted, open_chat=False)
        return True

    def _chat_references(self, open_chat=True):
        """Images and documents the chats use. Returns None if any chat is unreadable:
        its contents are unknown, so nothing must be deleted then."""
        images, documents = set(), set()

        def add(entries, docs):
            documents.update(docs)
            for entry in entries:
                if isinstance(entry, dict):
                    images.update(_norm_path(i) for i in entry.get("images") or [])

        try:
            names = os.listdir(CHATS_DIR)
        except OSError:
            return None
        for name in names:
            if name.startswith("_") or not name.endswith(".json"):
                continue
            try:
                with open(os.path.join(CHATS_DIR, name), "r", encoding="utf-8") as f:
                    data = json.load(f)
                add(data.get("history", []), data.get("documents", []))
            except (OSError, ValueError, AttributeError, TypeError):
                return None
        if open_chat:
            add(self.chat_history + [{"images": self._attached_images}], self._docs_wanted)
        return images, documents

    def _remove_chat_files(self, entries, documents, open_chat=True):
        """Cleans the deleted chat's image copies and document cache; what other chats use stays.
        The original documents are not touched, they are the user's files."""
        used = self._chat_references(open_chat)
        if used is None:
            return
        used_images, used_documents = used
        media_root = _norm_path(MEDIA_DIR) + os.sep
        for entry in entries:
            for image in (entry.get("images") or []) if isinstance(entry, dict) else []:
                full = _norm_path(image)
                if full.startswith(media_root) and full not in used_images:
                    try:
                        os.remove(full)
                    except OSError:
                        pass
        keep = set()
        for document in used_documents:
            try:
                keep.add(_norm_path(_doc_cache_path(document)))
            except OSError:
                pass            # document moved; its cache is unusable anyway
        if os.path.isdir(DOCS_CACHE_DIR):
            for name in os.listdir(DOCS_CACHE_DIR):
                cache = os.path.join(DOCS_CACHE_DIR, name)
                if name.endswith(".npz") and _norm_path(cache) not in keep:
                    try:
                        os.remove(cache)
                    except OSError:
                        pass

    def _finish_generation_now(self):
        """Stops generation and waits until the partial answer is written to its own chat."""
        if not self._is_generating:
            return
        self._stop_generation()
        thread = getattr(self, "ai_thread", None)
        if BACKENDS[self._active_backend]["id"] != "gguf" or thread is None:
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            while thread.isRunning():
                QApplication.processEvents(QEventLoop.ExcludeUserInputEvents, 50)
                thread.wait(20)
            QApplication.processEvents(QEventLoop.ExcludeUserInputEvents)   # last signals
        finally:
            QApplication.restoreOverrideCursor()
        if self._is_generating:
            self._set_generating_state(False)

    def new_chat(self):
        if self._confirm_leave_chat():
            self.clear_chat()

    def _restore_autosave(self):
        if not os.path.exists(AUTOSAVE_PATH): return
        try:
            with open(AUTOSAVE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            history = data.get("history", [])
            if not history: return
            for entry in history:
                message = _extract_saved_thinking(_ensure_history_entry(entry))
                self.chat_history.append(message)
                bubble = self.add_message(message, _history_sender(message))
                tokens, duration = _history_tokens(message), _history_duration(message)
                if _history_type(message) == "text" and tokens is not None and duration is not None:
                    bubble.set_generation_stats(tokens, duration)
            self._add_documents([p for p in data.get("documents", []) if os.path.isfile(p)], announce=False)
            path = data.get("path")
            if path and os.path.isfile(path):       # keep updating if it is a saved chat
                self._current_chat_path = path
                self._render_saved_chats()
            self._sync_center_view()
        except: pass

    # ─────────────── CHAT ───────────────
    def clear_chat(self):
        self._cancel_load_chat_cascade()
        if self._current_chat_path:
            self._current_chat_path = None
            self._render_saved_chats()
        self._recommendations_open = False
        self._settings_open = False
        self.chat_history.clear()
        self._clear_attachment()
        self._clear_documents()
        for i in reversed(range(self.chat_layout.count())):
            w = self.chat_layout.itemAt(i).widget()
            if w: w.setParent(None)
        try:
            if os.path.exists(AUTOSAVE_PATH):
                os.remove(AUTOSAVE_PATH)
        except Exception:
            pass
        self._refresh_welcome_message()
        self._sync_center_view()

    def add_to_history(self, role, text=None, tokens=None, duration=None, attachment_name=None,
                        display_content=None, images=None):
        message = _ensure_history_entry(role, text, tokens=tokens, duration=duration,
                                         attachment_name=attachment_name, display_content=display_content)
        if images:
            message["images"] = list(images)
        self.chat_history.append(message)
        self._sync_center_view()

    def add_message(self, text, sender, auto_scroll=True):
        bubble = MessageBubble(text, sender)
        if sender == "ai":
            bubble.regenerate_requested.connect(self._on_regenerate)
        frame = QFrame()
        frame.setStyleSheet("background:transparent;")
        bubble.delete_requested.connect(lambda: self._on_delete_message(frame, bubble, sender))
        bubble.speak_requested.connect(lambda b=bubble: self._toggle_speak_bubble(b))
        if sender == "user":
            bubble.edit_confirmed.connect(lambda new_text, b=bubble: self._on_edit_message(b, new_text))
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        if sender == "user":
            bubble.setMaximumWidth(500)
            row.addStretch()
            row.addWidget(bubble)
        else:
            row.addWidget(bubble)
        frame.setLayout(row)
        self.chat_layout.addWidget(frame)
        if auto_scroll:
            QTimer.singleShot(10, lambda: self.scroll.verticalScrollBar().setValue(
                self.scroll.verticalScrollBar().maximum()))
        return bubble

    def _on_delete_message(self, frame, bubble, sender):
        role = "user" if sender == "user" else "assistant"
        message_type = getattr(bubble, "_message_type", "text")
        text = getattr(bubble, "_full_text", "")
        image_path = (getattr(bubble, "_message_data", None) or {}).get("image_path", "")
        for i, entry in enumerate(self.chat_history):
            if _history_role(entry) != role or _history_type(entry) != message_type:
                continue
            if message_type == "image" and isinstance(entry, dict) and entry.get("image_path") == image_path:
                self.chat_history.pop(i)
                break
            if message_type == "text" and _history_content(entry) == text:
                self.chat_history.pop(i)
                break
        frame.setParent(None)
        if not self.chat_history:
            self._refresh_welcome_message()
        self._sync_center_view()
        self._autosave()

    def _on_edit_message(self, bubble, new_text):
        bubble_index = None
        for i in range(self.chat_layout.count()):
            frame = self.chat_layout.itemAt(i).widget()
            if isinstance(frame, QFrame):
                for j in range(frame.layout().count()):
                    item = frame.layout().itemAt(j)
                    if item and item.widget() is bubble:
                        bubble_index = i
                        break
        for i, entry in enumerate(self.chat_history):
            if _history_role(entry) == "user" and _history_type(entry) == "text" and _history_content(entry) == bubble._full_text:
                edited = _ensure_history_entry("user", new_text)
                if isinstance(entry, dict) and entry.get("images"):
                    edited["images"] = entry["images"]
                self.chat_history[i] = edited
                break
        if bubble_index is None: return
        frames_to_remove = []
        for i in range(bubble_index + 1, self.chat_layout.count()):
            frame = self.chat_layout.itemAt(i).widget()
            if isinstance(frame, QFrame):
                for j in range(frame.layout().count()):
                    item = frame.layout().itemAt(j)
                    if item and isinstance(item.widget(), MessageBubble) and item.widget().sender == "ai":
                        frames_to_remove.append(frame)
                        ai_text = item.widget()._full_text
                        self.chat_history = [
                            entry for entry in self.chat_history
                            if not (_history_role(entry) == "assistant" and _history_type(entry) == "text" and _history_content(entry) == ai_text)
                        ]
        for f in frames_to_remove:
            f.setParent(None)
        self._send_to_ai()

    # ─────────────── MIC ───────────────
    def start_mic(self):
        if getattr(self, "mic_thread", None) is not None and self.mic_thread.isRunning():
            self.mic_thread.stop()  # second press: stop listening and write down what was said
            return
        if not self._whisper_ready():
            self.notify(L("Ses tanıma modeli yüklü değil. Ayarlar → Ses ve Konuşma bölümünden indirebilirsin."),
                        "warning", action=(L("Ayarları Aç"), lambda: self._show_settings("voice")))
            return
        self._whisper_idle_timer.stop()
        th = MicThread(self._whisper_model_path(self._active_whisper()), self._mic_device_index(), self._voice_lang)
        self.mic_thread = th
        placeholder = self.input.placeholderText()

        def _on_transcribing():
            # Listening is over (the speaker went quiet): the glow goes, the box says the text is coming
            self._set_listening(False)
            self.input.setPlaceholderText(L("Yazıya dökülüyor…"))
            self.mic_button.setEnabled(False)

        def _finish():
            self._set_listening(False)
            self.input.setPlaceholderText(placeholder)
            self.mic_button.setEnabled(True)
            # The model stays loaded for the next press; unused for a while, it gives its memory back
            self._whisper_idle_timer.start()

        def _on_mic_done(t):
            _finish()
            if t.strip():
                self.input.setPlainText(t)
                cursor = self.input.textCursor()
                cursor.movePosition(cursor.MoveOperation.End)
                self.input.setTextCursor(cursor)
                self.input.setFocus()
                if self._voice_auto_send:
                    QTimer.singleShot(0, self.ask_ai)
            elif not th.heard:
                self.notify(L("Ses duyulmadı. Mikrofonun açık mı? Ayarlar → Ses ve Konuşma bölümünden test edebilirsin."),
                            "warning", action=(L("Ayarları Aç"), lambda: self._show_settings("voice")))

        def _on_mic_error(msg):
            _finish()
            self._notify_error("mic", msg, L("Mikrofon"))

        th.text_ready.connect(_on_mic_done)
        th.error.connect(_on_mic_error)
        th.level.connect(self._on_mic_level)
        th.transcribing.connect(_on_transcribing)
        self._set_listening(True)
        th.start()

    def _composer_overlay_host(self, margin):
        """The message box's own container is exactly its size; so that a light layer fits behind it,
        returns the first parent widget with `margin` of free space around it and its direct
        child holding the box (the layer goes right below that child)."""
        host = self.composer_box.parentWidget()
        while host.parentWidget() is not None:
            rect = QRect(self.composer_box.mapTo(host, QPoint(0, 0)), self.composer_box.size())
            if host.rect().contains(rect.adjusted(-margin, -margin, margin, margin)):
                break
            host = host.parentWidget()
        below = self.composer_box
        while below.parentWidget() is not host:
            below = below.parentWidget()
        return host, below

    # ── Light circling the message box on the welcome screen ──
    def _update_composer_halo(self):
        """Decides whether the light shows: only on the welcome screen, with the box empty,
        the microphone not listening and animations on."""
        if not all(hasattr(self, a) for a in ("composer_box", "home_composer_wrap", "input_shell", "input")):
            return
        want = (
            self._animations_enabled
            and not getattr(self, "_listen_effect", None)
            and self.input_shell.parentWidget() is self.home_composer_wrap
            and self.home_composer_wrap.isVisibleTo(self)
            and not self.input.toPlainText().strip()
        )
        self._halo_target = 1.0 if want else 0.0
        if not hasattr(self, "_halo_timer"):
            self._halo_timer = QTimer(self)
            self._halo_timer.setInterval(33)
            self._halo_timer.timeout.connect(self._tick_composer_halo)
            self._halo = None
            self._halo_last = time.time()
        if want:
            m = ComposerHalo.MARGIN
            host, below = self._composer_overlay_host(m)
            if self._halo is None or _qt_deleted(self._halo):
                self._halo = ComposerHalo(host)
            elif self._halo.parentWidget() is not host:
                self._halo.setParent(host)
            self._halo.stackUnder(below)
            self._halo.show()
        if want or (self._halo is not None and not _qt_deleted(self._halo) and self._halo.opacity > 0):
            if not self._halo_timer.isActive():
                self._halo_last = time.time()
                self._halo_timer.start()

    def _tick_composer_halo(self):
        halo = getattr(self, "_halo", None)
        if halo is None or _qt_deleted(halo):
            self._halo_timer.stop()
            return
        now = time.time()
        dt, self._halo_last = now - self._halo_last, now
        halo.angle = (halo.angle - 360.0 * dt / ComposerHalo.SECONDS_PER_TURN) % 360.0
        step = dt / 0.35  # fade in and out in ~0.35 s
        if halo.opacity < self._halo_target:
            halo.opacity = min(self._halo_target, halo.opacity + step)
        else:
            halo.opacity = max(self._halo_target, halo.opacity - step)
        # If the box moved to another container (e.g. the chat started), the position cannot use the old one
        if not halo.parentWidget().isAncestorOf(self.composer_box):
            halo.opacity = 0.0
        if halo.opacity <= 0 and self._halo_target <= 0:
            halo.hide()
            self._halo_timer.stop()
            return
        if not halo.parentWidget().isAncestorOf(self.composer_box):
            return
        m = ComposerHalo.MARGIN
        top_left = self.composer_box.mapTo(halo.parentWidget(), QPoint(0, 0))
        halo.setGeometry(QRect(top_left, self.composer_box.size()).adjusted(-m, -m, m, m))
        halo.update()

    # Blue glow around the message box that grows and shrinks with the voice while listening
    _LISTEN_RGB = (59, 130, 246)

    def _set_listening(self, on):
        if not hasattr(self, "_listen_timer"):
            self._listen_timer = QTimer(self)
            self._listen_timer.setInterval(33)
            self._listen_timer.timeout.connect(self._tick_listen_glow)
        r, g, b = self._LISTEN_RGB
        if on:
            self._mic_level_target = 0.0
            self._mic_glow = 0.0
            self._listen_icon_step = -1
            self._listen_placeholder = self.input.placeholderText()
            self.input.setPlaceholderText(L("Dinleniyor… konuş, susunca kendiliğinden durur."))
            self.mic_button.setToolTip(L("Dinlemeyi bitir"))
            self.composer_box.setStyleSheet(
                f"background:{current_theme['bg_input']};border:1px solid rgb({r},{g},{b});border-radius:18px;"
            )
            host, below = self._composer_overlay_host(ListenGlow.MARGIN)
            glow = ListenGlow(host, (r, g, b))
            glow.stackUnder(below)
            glow.show()
            self._listen_effect = glow
            self._listen_timer.start()
            self._tick_listen_glow()
            self._update_composer_halo()
        else:
            self._listen_timer.stop()
            glow = getattr(self, "_listen_effect", None)
            if glow is not None and not _qt_deleted(glow):
                glow.hide()
                glow.deleteLater()
            self._listen_effect = None
            self.composer_box.setStyleSheet(
                f"background:{current_theme['bg_input']};"
                f"border:1px solid {current_theme['border']};border-radius:18px;"
            )
            self.input.setPlaceholderText(getattr(self, "_listen_placeholder", "") or T("input_placeholder"))
            self.mic_button.setToolTip("")
            self.mic_button.set_icon("mic", COMPOSER_ICON_COLOR)
            self._update_composer_halo()

    def _on_mic_level(self, value):
        self._mic_level_target = value

    def _tick_listen_glow(self):
        effect = getattr(self, "_listen_effect", None)
        if effect is None or _qt_deleted(effect):
            return
        target = getattr(self, "_mic_level_target", 0.0)
        # Fast on the way up, soft on the way down
        speed = 0.45 if target > self._mic_glow else 0.12
        self._mic_glow += (target - self._mic_glow) * speed
        lvl = max(0.0, min(1.0, self._mic_glow))
        # If the box moved to another container (e.g. auto send started a chat), move the glow too
        if not effect.parentWidget().isAncestorOf(self.composer_box):
            host, below = self._composer_overlay_host(ListenGlow.MARGIN)
            effect.setParent(host)
            effect.stackUnder(below)
            effect.show()
        # The glow follows the box if it moves (window size, chat starting)
        m = ListenGlow.MARGIN
        top_left = self.composer_box.mapTo(effect.parentWidget(), QPoint(0, 0))
        effect.setGeometry(QRect(top_left, self.composer_box.size()).adjusted(-m, -m, m, m))
        effect.level = lvl
        effect.update()
        # The mic icon also brightens toward light blue with the voice (4 steps; to avoid drawing SVG every frame)
        step = min(3, int(lvl * 4))
        if step != self._listen_icon_step:
            self._listen_icon_step = step
            self.mic_button.set_icon("mic", ("#3b82f6", "#5b9bff", "#8ab8ff", "#c2dcff")[step])

    # ─────────────── ATTACHMENTS: IMAGE & DOCUMENT ───────────────
    @staticmethod
    def _menu_qss():
        return (
            "QMenu{background:#242424;color:#e6e6e6;border:1px solid #3d3d3d;border-radius:10px;padding:6px;}"
            "QMenu::item{padding:7px 18px 7px 12px;border-radius:6px;font-size:12px;}"
            "QMenu::item:selected{background:rgba(59,130,246,0.16);color:#ffffff;}"
            "QMenu::item:disabled{color:#6f6f6f;}"
            "QMenu::separator{height:1px;background:#333333;margin:5px 4px;}"
        )

    def on_plus_clicked(self):
        self._pick_files()

    def _pick_files(self):
        img_pat = " ".join("*" + e for e in sorted(IMAGE_EXTS))
        doc_pat = " ".join("*" + e for e in sorted(DOC_EXTS))
        txt_pat = " ".join("*" + e for e in sorted(TEXT_FILE_EXTS))
        paths, _ = QFileDialog.getOpenFileNames(
            self, L("Dosya Seç"), "",
            L("Tüm Desteklenen Dosyalar") + f" ({img_pat} {doc_pat});;"
            + L("Resimler") + f" ({img_pat});;"
            "PDF (*.pdf);;"
            + L("Word Belgesi") + " (*.docx);;"
            + L("Metin ve Kod") + f" ({txt_pat});;"
            + L("Tüm Dosyalar") + " (*)"
        )
        if paths:
            self._attach_paths(paths)

    def _pick_folder(self):
        folder = QFileDialog.getExistingDirectory(self, L("Klasör Seç"))
        if not folder:
            return
        skip_dirs = {"node_modules", "venv", ".venv", "__pycache__", "dist", "build", ".git"}
        found = []
        for root, dirs, files in os.walk(folder):
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in skip_dirs]
            for f in files:
                if os.path.splitext(f)[1].lower() in DOC_EXTS:
                    p = os.path.join(root, f)
                    try:
                        if os.path.getsize(p) <= 50 * 1024 * 1024:
                            found.append(p)
                    except OSError:
                        pass
            if len(found) >= 300:
                break
        if not found:
            self.notify(L("Bu klasörde desteklenen bir belge yok."), "info")
            return
        if len(found) > 30:
            reply = QMessageBox.question(
                self, L("Klasör Ekle"),
                L("{0} belge bulundu. Hepsi sohbete eklensin mi?\n\nÇok sayıda belgenin hazırlanması birkaç dakika sürebilir.").format(len(found)),
                QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
            if reply != QMessageBox.Yes:
                return
        self._attach_paths(found[:300])

    def _attach_paths(self, paths):
        images = [p for p in paths if os.path.splitext(p)[1].lower() in IMAGE_EXTS]
        docs = [p for p in paths if os.path.splitext(p)[1].lower() in DOC_EXTS]
        skipped = [os.path.basename(p) for p in paths if p not in images and p not in docs]
        for p in images:
            try:
                self._add_image_attachment(_store_image(p))
            except Exception as e:
                self._notify_error("image", e, L("Resim eklenemedi: {0}").format(os.path.basename(p)))
        if docs:
            self._add_documents(docs)
        if skipped:
            self.notify(L("Bu dosyalar eklenemedi:\n{0}").format("\n".join(skipped[:10])), "warning")
        if images:
            self._check_vision_ready()

    def _attach_qimages(self, images):
        """Images pasted from the clipboard or dragged in."""
        added = False
        for img in images:
            try:
                self._add_image_attachment(_store_image(qimage=img))
                added = True
            except Exception as e:
                self._notify_error("image-paste", e, L("Resim eklenemedi"))
        if added:
            self._check_vision_ready()

    def _add_image_attachment(self, stored_path):
        if len(self._attached_images) >= 4:
            self.notify(L("Bir mesaja en fazla 4 resim eklenebilir."), "info")
            return
        self._attached_images.append(stored_path)
        chip = AttachedImageChip(stored_path)
        chip.removed.connect(lambda p=stored_path: self._remove_image_attachment(p))
        self.chip_layout.addWidget(chip)
        self.chip_container.setVisible(True)

    def _remove_image_attachment(self, path):
        if path in self._attached_images:
            self._attached_images.remove(path)
        QTimer.singleShot(0, self._update_chip_container)

    def _update_chip_container(self):
        has_any = any(self.chip_layout.itemAt(i).widget() is not None for i in range(self.chip_layout.count()))
        self.chip_container.setVisible(has_any)

    def _clear_attachment(self):
        """Removes the images waiting to be sent (the chat's documents stay)."""
        self._attached_images = []
        for i in reversed(range(self.chip_layout.count())):
            w = self.chip_layout.itemAt(i).widget()
            if isinstance(w, AttachedImageChip):
                w.setParent(None)
        self._update_chip_container()
        self.input.setPlaceholderText(T("input_placeholder"))

    # ── Image understanding ──
    def _catalog_model_for_file(self, filename):
        for company in self._model_catalog():
            for model in company["models"]:
                if any(q["filename"] == filename for q in model["quants"]):
                    return model
        return None

    def _vision_status(self):
        """ready | missing (downloadable) | unsupported | no_model | api"""
        if BACKENDS[self._active_backend]["id"] != "gguf":
            return "api"
        if llm is None or not MODEL_PATH:
            return "no_model"
        if not HAS_MTMD:
            return "unsupported"
        if _find_mmproj_for(MODEL_PATH):
            return "ready"
        model = self._catalog_model_for_file(os.path.basename(MODEL_PATH))
        return "missing" if model and model.get("vision") else "unsupported"

    def _check_vision_ready(self):
        status = self._vision_status()
        if status in ("ready", "api", "no_model"):
            return True
        if status == "missing":
            model = self._catalog_model_for_file(os.path.basename(MODEL_PATH))
            vision = model["vision"]
            target = _vision_target_path(MODEL_PATH)
            if target + ".part" in self._active_downloads:
                self.notify(L("Görsel modülü indiriliyor. Bitince resmi gönderebilirsin."), "info")
                return False
            reply = QMessageBox.question(
                self, L("Görsel Modülü Gerekli"),
                L("{0} resimleri görebilir, ama bunun için görsel modülünün ({1:.2f} GB) indirilmesi gerekiyor.\n\nŞimdi indirilsin mi?").format(model["name"], vision["gb"]),
                QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
            if reply == QMessageBox.Yes:
                self._start_aux_download(vision["url"], target, L("{0} · görsel modülü").format(model["name"]),
                                         lambda _p: self._on_vision_module_ready(), int(vision["gb"] * 1e9))
            return False
        self.notify(
            L("Yüklü model ({0}) resimleri anlayamıyor.\n\nResimlerle sohbet için Model Kütüphanesi'nde \"Görsel anlama\" etiketli bir model seç: Gemma 3 / 4, Qwen3.5, Ministral 3 veya Mistral Small 3.1 ve sonrası.").format(os.path.basename(MODEL_PATH or "")),
            "warning", action=(L("Modelleri Göster"), self._show_library))
        return False

    def _on_vision_module_ready(self):
        self._release_vision_handler()
        self.notify(L("Görsel modülü indirildi. Artık resim gönderebilirsin."), "success")

    def _get_vision_handler(self):
        path = _find_mmproj_for(MODEL_PATH)
        if not path or not HAS_MTMD or llm is None:
            return None
        key = (os.path.abspath(MODEL_PATH), path, id(llm))
        if self._vision_handler is None or self._vision_handler_key != key:
            self._release_vision_handler()
            # If the model filled the card, the vision module runs on the CPU: slow, but no error
            free = _gpu_free_gb()
            needs = os.path.getsize(path) / (1024 ** 3) * 1.1 + 0.1
            on_gpu = getattr(llm, "deskllm_gpu_layers", 0) != 0 and (free is None or free >= needs)
            self._vision_handler = MTMDChatHandler(clip_model_path=_native_safe_path(path), verbose=False,
                                                   use_gpu=on_gpu)
            self._vision_handler._get_chat_template = lambda _model: self._think_template(self._thinking_enabled)
            self._vision_handler_key = key
        return self._vision_handler

    def _release_vision_handler(self):
        handler, self._vision_handler, self._vision_handler_key = self._vision_handler, None, None
        if handler is not None:
            try:
                handler._exit_stack.close()   # release the vision module before the model
            except Exception:
                pass

    # ── Background downloads (vision module, search model) ──
    def _has_disk_space(self, dest, needed):
        """Warns if space will not be enough, so a download does not stop halfway and fill the disk."""
        folder = os.path.dirname(dest)
        os.makedirs(folder, exist_ok=True)
        part = dest + ".part"
        if os.path.exists(part):
            needed -= os.path.getsize(part)     # the partial part is already on disk
        try:
            free = shutil.disk_usage(folder).free
        except OSError:
            return True
        if free >= needed + 500 * 1024 * 1024:
            return True
        self.notify(L("Bu indirme için {0:.1f} GB gerekiyor, diskte {1:.1f} GB boş yer var.\nYer açıp tekrar dene.").format(
                                needed / 1000 ** 3, free / 1000 ** 3), "error", title=L("Yetersiz Disk Alanı"))
        return False

    def _start_aux_download(self, url, dest, label, on_done, expected=0):
        part = dest + ".part"   # a partial file must not pass for a finished module
        if part in self._active_downloads or not self._has_disk_space(dest, expected):
            return
        thread = ModelDownloadThread(url, dest)
        self._active_downloads[part] = {"thread": thread, "name": label, "downloaded": 0, "total": 0,
                                        "expected": expected, "widgets_list": []}
        thread.progress.connect(lambda done, total, k=part: self._on_aux_progress(k, done, total))
        thread.finished.connect(lambda _p, k=part: self._on_aux_finished(k, dest, label, on_done))
        thread.error.connect(lambda err, k=part: self._on_aux_error(k, label, err))
        thread.start()
        self._refresh_sidebar_downloads()

    def _on_aux_progress(self, key, done, total):
        entry = self._active_downloads.get(key)
        if entry:
            entry["downloaded"], entry["total"] = done, total
        self._update_dl_progress_widgets(key, done, total)

    def _on_aux_finished(self, key, dest, label, on_done):
        self._active_downloads.pop(key, None)
        self._mark_sidebar_download_done(key, label)
        on_done(dest)

    def _on_aux_error(self, key, label, err):
        self._active_downloads.pop(key, None)
        self._refresh_sidebar_downloads()
        if err != L("İndirme iptal edildi."):
            self._notify_error("download", err, L("{0} indirilemedi").format(label))

    # ── Chatting with documents ──
    def _docs_busy(self):
        return bool(self._docs_pending) or (self._doc_thread is not None and self._doc_thread.isRunning()) \
            or (self._embed_load_thread is not None and self._embed_load_thread.isRunning())

    def _add_documents(self, paths, announce=True):
        new = []
        for p in paths:
            ap = os.path.abspath(p)
            if ap in self._docs_wanted or not os.path.isfile(ap):
                continue
            self._docs_wanted.append(ap)
            self._docs_pending.append(ap)
            new.append(ap)
        if not new:
            return
        if announce:
            self._docs_new_names.extend(os.path.basename(p) for p in new)
        self._refresh_doc_chip()
        if announce:
            self._maybe_offer_embed_model()
        self._start_doc_indexing()

    def _start_doc_indexing(self):
        if self._doc_thread is not None and self._doc_thread.isRunning():
            return   # carries on with the queue when done
        if not self._docs_pending:
            self._refresh_doc_chip()
            return
        if (self._embedder is None and not self._embed_failed and HAS_NUMPY and HAS_LLAMA_CPP
                and os.path.exists(EMBED_MODEL_PATH)):
            if self._embed_load_thread is None or not self._embed_load_thread.isRunning():
                self._embed_load_thread = EmbedLoadThread()
                self._embed_load_thread.finished.connect(self._on_embedder_loaded)
                self._embed_load_thread.error.connect(self._on_embedder_error)
                self._embed_load_thread.start()
            self._refresh_doc_chip()
            return
        paths, self._docs_pending = self._docs_pending, []
        self._doc_progress = {}
        self._doc_thread = DocIndexThread(paths, self._embedder, self._embed_lock)
        self._doc_thread.progress.connect(self._on_doc_progress)
        self._doc_thread.doc_ready.connect(self._on_doc_ready)
        self._doc_thread.doc_failed.connect(self._on_doc_failed)
        self._doc_thread.finished.connect(self._on_doc_thread_done)
        self._doc_thread.start()
        self._refresh_doc_chip()

    def _on_embedder_loaded(self, emb):
        self._embedder = emb
        # Documents prepared with keyword search earlier can now also be searched by meaning
        stale = [d["path"] for d in self._docs.docs if d.get("vecs") is None and d["path"] not in self._docs_pending]
        self._docs_pending.extend(stale)
        self._start_doc_indexing()

    def _on_embedder_error(self, err):
        self._embed_failed = True   # carry on with keyword search
        print("Embedding modeli yüklenemedi:", err)
        self._start_doc_indexing()

    def _on_doc_progress(self, path, done, total):
        self._doc_progress[path] = (done, total)
        self._refresh_doc_chip()

    def _on_doc_ready(self, doc):
        if os.path.abspath(doc["path"]) not in self._docs_wanted:
            return   # removed while being prepared
        self._doc_errors.pop(doc["path"], None)
        self._docs.put(doc)
        self._refresh_doc_chip()

    def _on_doc_failed(self, path, err):
        if os.path.abspath(path) in self._docs_wanted:
            self._doc_errors[path] = err
        self._refresh_doc_chip()

    def _on_doc_thread_done(self):
        self._doc_thread = None
        self._doc_progress = {}
        if self._docs_pending:
            self._start_doc_indexing()
        self._refresh_doc_chip()

    def _remove_document(self, path):
        ap = os.path.abspath(path)
        self._docs_wanted = [p for p in self._docs_wanted if p != ap]
        self._docs_pending = [p for p in self._docs_pending if p != ap]
        self._doc_errors.pop(ap, None)
        self._docs.remove(ap)
        name = os.path.basename(ap)
        if name in self._docs_new_names:
            self._docs_new_names.remove(name)
        self._refresh_doc_chip()

    def _clear_documents(self):
        if self._doc_thread is not None and self._doc_thread.isRunning():
            self._doc_thread.stop()
        self._docs_wanted, self._docs_pending, self._docs_new_names = [], [], []
        self._doc_errors = {}
        self._doc_progress = {}
        self._docs.clear()
        self._refresh_doc_chip()

    def _refresh_doc_chip(self):
        chip = self._doc_chip if (self._doc_chip is not None and not _qt_deleted(self._doc_chip)) else None
        if not self._docs_wanted:
            if chip is not None:
                chip.setParent(None)
            self._doc_chip = None
            self._update_chip_container()
            return
        if chip is None:
            chip = DocChip()
            chip.clicked.connect(self._show_doc_menu)
            chip.remove_all.connect(self._clear_documents)
            self.chip_layout.insertWidget(0, chip)
            self._doc_chip = chip
        self.chip_container.setVisible(True)
        names = [os.path.basename(p) for p in self._docs_wanted]
        title = names[0] if len(names) == 1 else L("{0} belge").format(len(names))
        tip = "\n".join(names[:25]) + ("\n…" if len(names) > 25 else "")
        if self._docs_busy():
            ready = len(self._docs.docs)
            done = sum(d for d, _ in self._doc_progress.values())
            total = sum(t for _, t in self._doc_progress.values())
            status = L("Hazırlanıyor… {0}/{1}").format(min(ready, len(names)), len(names))
            if total:
                status += f" · %{int(done * 100 / total)}" if self._is_turkish_ui() else f" · {int(done * 100 / total)}%"
            chip.set_state(title, status, "#fbbf24", tip)
            return
        if not self._docs:
            chip.set_state(title, L("Okunamadı"), "#f87171",
                           tip + "\n\n" + "\n".join(f"{os.path.basename(p)}: {e}" for p, e in self._doc_errors.items()))
            return
        status = L("{0} parça · sorulara hazır").format(self._docs.n_chunks())
        if self._doc_errors:
            status += " · " + L("{0} okunamadı").format(len(self._doc_errors))
            tip += "\n\n" + "\n".join(f"{os.path.basename(p)}: {e}" for p, e in self._doc_errors.items())
        if not self._docs.has_vectors():
            tip += "\n\n" + L("Kelime eşleştirmesiyle aranıyor. Anlamına göre arama için akıllı arama modelini indirebilirsin.")
        chip.set_state(title, status, "#4ade80", tip)

    def _show_doc_menu(self):
        menu = QMenu(self)
        menu.setStyleSheet(self._menu_qss())
        header = menu.addAction(L("Bu sohbetin belgeleri"))
        header.setEnabled(False)
        for p in self._docs_wanted[:40]:
            name = os.path.basename(p)
            mark = "  ⚠" if p in self._doc_errors else ""
            act = menu.addAction(_svg_icon("x", 12, "#9a9a9a"), name + mark)
            act.setToolTip(L("Sohbetten kaldır"))
            act.triggered.connect(lambda _=False, path=p: self._remove_document(path))
        if len(self._docs_wanted) > 40:
            more = menu.addAction(L("… ve {0} belge daha").format(len(self._docs_wanted) - 40))
            more.setEnabled(False)
        menu.addSeparator()
        menu.addAction(_svg_icon("paperclip", 14, "#c8c8c8"), L("Belge ekle…")).triggered.connect(self._pick_files)
        menu.addAction(_svg_icon("folder-open", 14, "#c8c8c8"), L("Klasör ekle…")).triggered.connect(self._pick_folder)
        if not os.path.exists(EMBED_MODEL_PATH):
            act = menu.addAction(_svg_icon("search", 14, "#8ab4ff"),
                                 L("Akıllı aramayı etkinleştir ({0:.2f} GB)").format(EMBED_MODEL["gb"]))
            act.triggered.connect(self._download_embed_model)
        menu.addSeparator()
        menu.addAction(_svg_icon("trash-2", 14, "#f87171"), L("Tüm belgeleri kaldır")).triggered.connect(self._clear_documents)
        menu.exec(QCursor.pos())

    def _maybe_offer_embed_model(self):
        if os.path.exists(EMBED_MODEL_PATH) or self._embed_offer_shown or not HAS_NUMPY:
            return
        if EMBED_MODEL_PATH + ".part" in self._active_downloads:
            return
        self._embed_offer_shown = True
        self._save_config()
        reply = QMessageBox.question(
            self, L("Akıllı Belge Araması"),
            L("Belgelerde anlamına göre arama yapabilmek için küçük bir arama modeli ({0:.2f} GB) indirilsin mi?\n\n"
              "İndirmezsen de belgelerle sohbet çalışır; bu durumda kelime eşleştirmesiyle aranır. "
              "Daha sonra belge kartına tıklayıp da indirebilirsin.").format(EMBED_MODEL["gb"]),
            QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
        if reply == QMessageBox.Yes:
            self._download_embed_model()

    def _download_embed_model(self):
        self._start_aux_download(EMBED_MODEL["url"], EMBED_MODEL_PATH, L("Akıllı arama modeli"),
                                 lambda _p: self._on_embed_model_ready(), int(EMBED_MODEL["gb"] * 1e9))

    def _on_embed_model_ready(self):
        self._embed_failed = False
        if self._docs_wanted:
            stale = [d["path"] for d in self._docs.docs if d.get("vecs") is None]
            self._docs_pending.extend(p for p in stale if p not in self._docs_pending)
            self._start_doc_indexing()

    def _default_doc_prompt(self, names):
        if len(names) > 1:
            return L("Bu belgeleri özetle ve her birinin ana noktalarını çıkar.")
        ext = os.path.splitext(names[0])[1].lower()
        if ext in (".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".c", ".cpp", ".cs", ".go", ".rb", ".php",
                   ".swift", ".rs", ".dart", ".sh", ".bat", ".lua", ".kt", ".ps1"):
            return L("Bu kod dosyasını incele ve açıkla. Varsa hata ve iyileştirme önerilerini belirt.")
        if ext in (".json", ".yaml", ".yml", ".toml", ".xml", ".ini", ".env"):
            return L("Bu yapılandırma dosyasını açıkla.")
        if ext == ".csv":
            return L("Bu veri dosyasını analiz et ve özetle.")
        return L("Bu belgeyi özetle ve ana noktaları çıkar.")

    def _retrieve_context(self, question, previous_question=""):
        """Builds context from the documents for the last question: all of them if small, the most relevant chunks if large."""
        store = self._docs
        if not store:
            return None, []
        limit_chars = int(DOC_CONTEXT_TOKENS * 3.2)
        blocks, sources = [], []
        if store.total_chars() <= limit_chars:
            for n, d in enumerate(store.docs, 1):
                blocks.append(f"[{n}] {d['name']}:\n{d.get('full_text') or ''}")
                sources.append({"n": n, "name": d["name"], "path": d["path"], "page": None})
            header = L("Aşağıda kullanıcının sohbete eklediği belgelerin tam içeriği var. Cevabını bu belgelere dayandır; "
                       "bir bilgiyi hangi belgeden aldığını [1] gibi numarasıyla belirt.")
        else:
            # for short follow-ups such as "and the second one?" the previous question joins the search
            query = question if (len(question.split()) >= 5 or not previous_question) else previous_question + "\n" + question
            qvec = None
            if self._embedder is not None and store.has_vectors() and self._embed_lock.acquire(timeout=3):
                try:
                    qvec = _embed_normalized(self._embedder, EMBED_MODEL["query"].format(query))
                except Exception:
                    qvec = None
                finally:
                    self._embed_lock.release()
            used = 0
            for d, c in store.search(query, qvec, k=10):
                if blocks and used + len(c["text"]) > limit_chars:
                    break
                n = len(blocks) + 1
                where = d["name"] + (", " + L("sayfa {0}").format(c["page"]) if c.get("page") else "")
                blocks.append(f"[{n}] {where}:\n{c['text']}")
                sources.append({"n": n, "name": d["name"], "path": d["path"], "page": c.get("page")})
                used += len(c["text"])
            if not blocks:
                return (L("Kullanıcı sohbete belgeler ekledi ama bu soruyla eşleşen bir bölüm bulunamadı. "
                          "Bunu kullanıcıya söyle; belgelerde olmayan bilgiyi belgedenmiş gibi sunma.")
                        + "\n\n" + L("Soru: {0}").format(question)), []
            header = L("Aşağıda kullanıcının sohbete eklediği belgelerden bu soruyla ilgili bölümler var. "
                       "Cevabını bu bölümlere dayandır ve kullandığın bölümü [1], [2] gibi numarasıyla belirt. "
                       "Bölümlerde cevap yoksa bunu açıkça söyle, bilgi uydurma.")
        return header + "\n\n" + "\n\n".join(blocks) + "\n\n" + L("Soru: {0}").format(question), sources

    def _prepare_last_user_turn(self):
        """Right before sending: prepares document context for the last user message."""
        self._rag_entry, self._rag_context, self._pending_sources = None, None, []
        users = [e for e in self.chat_history if _history_role(e) == "user" and _history_type(e) == "text"]
        if not users or not self._docs:
            return
        last = users[-1]
        prev = _history_content(users[-2]) if len(users) > 1 else ""
        ctx, sources = self._retrieve_context(_history_content(last), prev)
        if ctx:
            self._rag_entry, self._rag_context, self._pending_sources = last, ctx, sources

    def _entry_model_text(self, entry):
        if isinstance(entry, dict) and entry.get("notice"):
            return ""       # the app's warning, not the model's answer
        return self._rag_context if (entry is self._rag_entry and self._rag_context) else _history_content(entry)

    def _entry_images(self, entry):
        if not isinstance(entry, dict) or _history_role(entry) != "user":
            return []
        return [p for p in (entry.get("images") or []) if os.path.exists(p)]

    def _message_tokens(self, message):
        content = message["content"]
        if isinstance(content, list):
            return sum(self._count_tokens(p.get("text", "")) if p.get("type") == "text" else IMAGE_TOKEN_ESTIMATE
                       for p in content)
        return self._count_tokens(content)

    def _attach_answer_sources(self, bubble):
        sources = self._pending_sources
        self._pending_sources = []
        if not sources:
            return
        answer = _history_content(self.chat_history[-1]) if self.chat_history else ""
        # Only the sections cited in the answer ([1], [2, 3] …); the top three if there are no citations
        cited = {int(n) for group in re.findall(r"\[(\d+(?:\s*[,–-]\s*\d+)*)\]", answer)
                 for n in re.findall(r"\d+", group)}
        sources = [s for s in sources if s["n"] in cited] or sources[:3]
        if self.chat_history and _history_role(self.chat_history[-1]) == "assistant":
            self.chat_history[-1]["sources"] = sources
        bubble.set_sources(sources)
        self._autosave()

    # ─────────────── SEND TO AI ───────────────
    def ask_ai(self):
        if self._is_generating:
            return
        prompt = self.input.toPlainText().strip()
        images = list(self._attached_images)
        new_docs = list(self._docs_new_names)
        if not prompt and new_docs:
            prompt = self._default_doc_prompt(new_docs)
        if not prompt and images:
            prompt = L("Bu resimde ne var? Ayrıntılı açıkla.")
        if not prompt:
            return

        bid = BACKENDS[self._active_backend]["id"]
        if bid == "gguf" and llm is None:
            self.notify(L("Önce bir model seç. Önerilen Modeller'den bilgisayarına uygun bir model indirebilirsin."),
                        "warning", action=(L("Modelleri Göster"), self._show_library))
            return
        if images and not self._check_vision_ready():
            return
        if self._docs_wanted and not self._docs and self._docs_busy():
            self.notify(L("Belgeler hâlâ hazırlanıyor. Birkaç saniye sonra tekrar dene."), "info")
            return

        attachment_name = (new_docs[0] + (f" (+{len(new_docs) - 1})" if len(new_docs) > 1 else "")) if new_docs else None
        self._docs_new_names = []
        self.input.clear()
        self._clear_attachment()
        if not self.chat_history:
            self._arm_composer_slide()
        message = {"type": "text", "role": "user", "content": prompt}
        if attachment_name:
            message["attachment_name"] = attachment_name
        if images:
            message["images"] = images
        self.add_message(message, "user")
        self.add_to_history("user", prompt, attachment_name=attachment_name, images=images)
        self._autosave()
        self._send_to_ai()

    def _on_composer_enter(self):
        if self._is_generating:
            return
        self.ask_ai()

    def _on_send_button_clicked(self):
        if self._is_generating:
            self._stop_generation()
        else:
            self.ask_ai()

    def _set_generating_state(self, generating: bool):
        self._is_generating = generating
        self.send_button.set_icon("square" if generating else "arrow-up", "#ffffff")

    def _stop_generation(self):
        bid = BACKENDS[self._active_backend]["id"]
        if bid == "gguf":
            if hasattr(self, "ai_thread") and self.ai_thread.isRunning():
                self.ai_thread.request_stop()
            # A partially generated answer is saved normally in _on_gguf_done.
        else:
            # The API call returns in one piece, so there is no partial answer; treat this
            # generation as invalid so a late thread result is ignored.
            self._generation_id += 1
            if hasattr(self, "ai_bubble") and self.ai_bubble is not None:
                self.ai_bubble.setText(T("generation_stopped"))
            self._set_generating_state(False)

    def _send_to_ai(self):
        self._generation_id += 1
        self._set_generating_state(True)
        self._prepare_last_user_turn()
        bid = BACKENDS[self._active_backend]["id"]

        if bid == "gguf":
            self._send_gguf()
        else:
            self._send_api()

    def _build_system_prompt(self) -> str:
        return ""

    # ── GGUF Streaming ──
    def _trim_history_to_context(self, system_prompt, reply_reserve):
        """Fills the history from the newest message backward so it fits the GGUF context window
        (n_ctx); the oldest messages that do not fit are left out of this request
        (they stay visible in the chat, they only drop out of the model's "memory")."""
        budget = llm.n_ctx() - reply_reserve - 256
        if system_prompt:
            budget -= self._count_tokens(system_prompt)
        budget = max(budget, 512)

        text_entries = [e for e in self.chat_history if _history_type(e) == "text"]
        kept = []
        used = 0
        for entry in reversed(text_entries):
            text = self._entry_model_text(entry)
            tok = self._count_tokens(text) + IMAGE_TOKEN_ESTIMATE * len(self._entry_images(entry))
            if kept and used + tok > budget:
                break
            used += tok
            kept.append(entry)
        kept.reverse()
        return kept

    def _send_gguf(self):
        messages = []
        system_prompt = self._build_system_prompt()
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        # Max Token's worth of room goes to the answer, history fits in the rest. If the model's own
        # limit is small (n_ctx shortened), history and answer share this room.
        trim_reserve = max(min(AI_MAX_TOKENS, llm.n_ctx() - HISTORY_ROOM), llm.n_ctx() // 2)
        trimmed = self._trim_history_to_context(system_prompt, trim_reserve)
        handler = None
        if any(self._entry_images(e) for e in trimmed) and _find_mmproj_for(MODEL_PATH):
            try:
                handler = self._get_vision_handler()
            except Exception as e:
                print("Görsel modülü açılamadı:", e)
                handler = None
        if handler is None:
            handler = self._think_handler()
        shortened = False
        for entry in trimmed:
            role = _history_role(entry)
            text = self._entry_model_text(entry)
            images = self._entry_images(entry) if handler is not None else []
            if entry is trimmed[-1] and role == "user":
                # For a single message the whole remaining room can be used, leaving a little for the answer
                room = llm.n_ctx() - min(4096, trim_reserve) - 256 - IMAGE_TOKEN_ESTIMATE * len(images)
                text, shortened = self._fit_long_message(text, room)
            # llama-cpp-python expects the "user"/"assistant" roles
            if role == "user" and images:
                parts = [{"type": "image_url", "image_url": {"url": _image_data_url(p)}} for p in images]
                messages.append({"role": "user", "content": parts + [{"type": "text", "text": text}]})
            elif role == "user":
                messages.append({"role": "user", "content": text})
            else:
                messages.append({"role": "assistant", "content": text})

        # The real generation limit is squeezed here so the total prompt (system + history)
        # plus the requested answer length never passes n_ctx —
        # that was the real cause of the "Requested tokens exceed context window" error.
        prompt_tokens = sum(self._message_tokens(m) for m in messages)
        effective_max_tokens = max(64, min(AI_MAX_TOKENS, llm.n_ctx() - prompt_tokens - 64))

        self.ai_bubble      = self.add_message("", "ai")
        if shortened:
            self.ai_bubble.set_notice(L("Mesajın modele tam sığmadı. Başı ve sonu gönderildi, ortası çıkarıldı."))
        self.current_answer = ""
        self._stream_delay = 40
        self._stream_follow = True
        self._gen_start_time = time.time()
        self._think_seconds = None
        self._think_prefilled = self._prompt_opens_thinking()
        if self._think_prefilled:
            self.ai_bubble.set_thinking("", True)
        gen_id = self._generation_id
        vision = handler is not None and hasattr(handler, "clip_model_path")
        self.ai_thread = AIStreamingThread(messages, effective_max_tokens, chat_handler=handler,
                                           formatter=None if vision else self._answer_formatter(),
                                           prefilled=self._think_prefilled)
        self.ai_thread.token_ready.connect(lambda text, gid=gen_id: self._on_gguf_token(text, gid))
        self.ai_thread.done.connect(lambda gid=gen_id: self._on_gguf_done(gid))
        self.ai_thread.start()

    def _fit_long_message(self, text, limit):
        """Keeps the start and end of a message that does not fit: the question is usually at one of them."""
        tokens = self._count_tokens(text)
        if tokens <= limit:
            return text, False
        marker = L("\n\n[... metnin ortası çok uzun olduğu için çıkarıldı ...]\n\n")
        keep = int(len(text) * limit / tokens * 0.95)
        while True:
            short = text[:keep * 2 // 3] + marker + text[-(keep // 3):]
            if self._count_tokens(short) <= limit or keep < 200:
                return short, True
            keep = int(keep * 0.85)

    def _think_template(self, enabled):
        """The library does not pass enable_thinking to the template; we write it at the template's start."""
        template = llm.metadata.get("tokenizer.chat_template") or ""
        if "enable_thinking" in template:
            return "{%- set enable_thinking = " + ("true" if enabled else "false") + " -%}" + template
        return template

    def _model_can_think(self):
        if llm is None or BACKENDS[self._active_backend]["id"] != "gguf":
            return False
        return "enable_thinking" in (llm.metadata.get("tokenizer.chat_template") or "") or self._template_opens_thinking()

    def _answer_formatter(self):
        """The model's chat template with the brain button's state; None for a model with no template."""
        template = self._think_template(self._thinking_enabled)
        if Jinja2ChatFormatter is None or not template:
            return None
        key = (id(llm), self._thinking_enabled)
        if self._think_handler_cache[0] != key:
            eos_id, bos_id = llm.token_eos(), llm.token_bos()
            text = lambda t: llm.detokenize([t], special=True).decode("utf-8", "ignore") if t != -1 else ""
            kind = Jinja2ChatFormatter if self._thinking_enabled else _ClosedThinkFormatter
            formatter = kind(template=template, eos_token=text(eos_id), bos_token=text(bos_id), stop_token_ids=[eos_id])
            handler = formatter.to_chat_handler()
            handler._deskllm_warmed = True      # the warm-up step of chats with images is not needed here
            self._think_handler_cache = (key, formatter, handler)
        return self._think_handler_cache[1]

    def _think_handler(self):
        """Chat template matching the brain button; a model that cannot think keeps its own template."""
        if not self._model_can_think() or self._answer_formatter() is None:
            return None
        return self._think_handler_cache[2]

    def _prompt_opens_thinking(self):
        return self._thinking_enabled and self._template_opens_thinking()

    def _template_opens_thinking(self):
        """Does the model's chat template start the answer with <think>? (The opening tag is not in the output.)"""
        if self._think_prefill_cache[0] == MODEL_PATH:
            return self._think_prefill_cache[1]
        result = False
        try:
            template = self._think_template(True)
            if Jinja2ChatFormatter is not None and "think" in template.lower():
                formatter = Jinja2ChatFormatter(template=template, eos_token="", bos_token="")
                prompt = formatter(messages=[{"role": "user", "content": "x"}]).prompt
                result = prompt.rstrip().endswith(("<think>", "[THINK]"))
        except Exception:
            result = False
        self._think_prefill_cache = (MODEL_PATH, result)
        return result

    def _on_gguf_token(self, text, gen_id):
        if gen_id != self._generation_id:
            return
        self.current_answer += text
        if not self._stream_timer.isActive():
            self._stream_timer.start(self._stream_delay)

    def _on_chat_scrolled(self, value):
        self._stream_follow = value >= self.scroll.verticalScrollBar().maximum() - 4

    def _on_chat_grew(self, _minimum, maximum):
        # If the user scrolled up to read old messages, the stream must not drag them
        # down — follow only if already at the bottom.
        if self._stream_follow and getattr(self, "_is_generating", False):
            self.scroll.verticalScrollBar().setValue(maximum)

    def _render_stream(self):
        started = time.perf_counter()
        thinking, answer, active = _split_thinking(self.current_answer, self._think_prefilled)
        if thinking and not active and self._think_seconds is None:
            self._think_seconds = time.time() - self._gen_start_time
        self.ai_bubble.set_thinking(thinking, active, self._think_seconds)
        self.ai_bubble.setText(self._clean_response(answer))
        # The gap grows with the draw time; the window never freezes however fast the model is
        self._stream_delay = max(40, int((time.perf_counter() - started) * 2000))

    def _on_gguf_done(self, gen_id):
        if gen_id != self._generation_id:
            return
        self._stream_timer.stop()
        _cuda_trial_end(proven=bool(self.current_answer))
        thinking, answer, active = _split_thinking(self.current_answer, self._think_prefilled)
        if thinking and not active and self._think_seconds is None:
            self._think_seconds = time.time() - self._gen_start_time
        thread = self.ai_thread
        error = getattr(thread, "error", None)
        notice = False
        if active:
            # No closing tag came: either it stopped while thinking or the model answered without thinking
            if thread._stop_requested or thread.finish_reason == "length" or error:
                answer = "" if error else L("Model düşünmeyi bitiremeden durdu; cevap üretilemedi.")
                notice = True
            else:
                thinking, answer = "", thinking
        if error:
            _log_error("generation", error)
            notice = notice or not answer.strip()
            answer = f"{answer}\n\n{L('Cevap üretilemedi: {0}').format(_friendly_error(error))}".strip()
        clean = self._clean_response(answer)
        self.ai_bubble.setText(clean)
        self.ai_bubble.set_thinking(thinking, False, self._think_seconds)
        if self._tts_auto_read:
            self._speak_bubble(self.ai_bubble)
        duration = time.time() - self._gen_start_time
        token_count = self._count_tokens(clean)
        self.add_to_history("assistant", clean, tokens=token_count, duration=duration)
        if notice:
            self.chat_history[-1]["notice"] = True
        if thinking:
            self.chat_history[-1]["thinking"] = thinking
            if self._think_seconds:
                self.chat_history[-1]["thinking_seconds"] = round(self._think_seconds, 1)
        self._set_generating_state(False)
        self.ai_bubble.set_generation_stats(token_count, duration)
        self._attach_answer_sources(self.ai_bubble)
        self._autosave()
        self._notify_response_done(clean)
        if self._stream_follow:     # also show the stats line added when the answer ends
            sb = self.scroll.verticalScrollBar()
            QTimer.singleShot(60, lambda: sb.setValue(sb.maximum()))
        if self._reload_pending:
            self._apply_load_settings()

    # ── API backends ──
    def _send_api(self):
        messages = [{"role": "system", "content": self._build_system_prompt()}]
        for entry in self.chat_history[-self.MAX_HISTORY:]:
            if _history_type(entry) != "text":
                continue
            msg = {"role": "user" if _history_role(entry) == "user" else "assistant",
                   "content": self._entry_model_text(entry)}
            images = self._entry_images(entry)
            if images:   # Ollama takes images as a list of base64 strings
                msg["images"] = [_image_data_url(p).split(",", 1)[1] for p in images]
            messages.append(msg)

        backend  = self._active_backend
        model    = self.model_combo.currentText().strip() if hasattr(self, "model_combo") else self._active_model
        base_url = self.base_url_input.text().strip() if hasattr(self, "base_url_input") else self._base_url

        if not model:
            self.notify(L("Lütfen bir model seçin veya yazın."), "warning")
            self._set_generating_state(False)
            return

        self.ai_bubble = self.add_message(L("Yanıt alınıyor..."), "ai")
        self._gen_start_time = time.time()
        gen_id = self._generation_id

        self._api_thread = APICallThread(
            backend, messages, model,
            base_url,
            AI_TEMPERATURE, AI_MAX_TOKENS
        )
        self._api_thread.result_ready.connect(lambda text, gid=gen_id: self._on_api_result(text, gid))
        self._api_thread.error_ready.connect(lambda err, gid=gen_id: self._on_api_error(err, gid))
        self._api_thread.start()

    def _on_api_result(self, text, gen_id):
        if gen_id != self._generation_id:
            return
        thinking, answer, _active = _split_thinking(text)
        if thinking and answer.strip():
            text = answer.strip()
            self.ai_bubble.set_thinking(thinking)
        else:
            thinking = ""
        self.ai_bubble.setText(text)
        if self._tts_auto_read:
            self._speak_bubble(self.ai_bubble)
        duration = time.time() - self._gen_start_time
        token_count = self._count_tokens(text)
        self.add_to_history("assistant", text, tokens=token_count, duration=duration)
        if thinking:
            self.chat_history[-1]["thinking"] = thinking
        self._set_generating_state(False)
        self.ai_bubble.set_generation_stats(token_count, duration)
        self._attach_answer_sources(self.ai_bubble)
        self._autosave()
        self._notify_response_done(text)

    def _count_tokens(self, text: str) -> int:
        if llm is not None:
            try:
                return len(llm.tokenize(text.encode("utf-8"), add_bos=False))
            except TypeError:
                try:
                    return len(llm.tokenize(text.encode("utf-8")))
                except Exception:
                    pass
            except Exception:
                pass
        return len(re.findall(r"\w+|[^\w\s]", text, flags=re.UNICODE))

    def _on_api_error(self, err, gen_id):
        if gen_id != self._generation_id:
            return
        _log_error("ollama", err)
        self.ai_bubble.setText(L("Cevap alınamadı: {0}").format(_friendly_error(err)))
        self._set_generating_state(False)

    # ─────────────── CLEAN ───────────────
    def _clean_response(self, text: str) -> str:
        # Standard chat template leftovers
        text = re.sub(r'<s>.*?</s>', '', text, flags=re.DOTALL)
        text = re.sub(r'<<SYS>>.*?<</SYS>>', '', text, flags=re.DOTALL)
        text = re.sub(r'\[INST\].*?\[/INST\]', '', text, flags=re.DOTALL)
        text = re.sub(r'<\|im_start\|>.*?<\|im_end\|>', '', text, flags=re.DOTALL)
        text = re.sub(r'</?(?:s|system|inst|SYS|Assistant|User|Human|assistant|user)>', '', text)
        # Deepseek / channel / think tags
        text = re.sub(r'<\|channel\|>thought\s*', '', text)
        text = re.sub(r'<channel\|>.*?(?=\n\n|\Z)', '', text, flags=re.DOTALL)
        text = re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL)
        text = re.sub(r'<\|think\|>.*?<\|/think\|>', '', text, flags=re.DOTALL)
        text = re.sub(r'<\|.*?\|>', '', text)   # other <|token|> leftovers
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text.strip()

    # ─────────────── REGENERATE ───────────────
    def _on_regenerate(self):
        if self._is_generating:
            return
        if self.chat_history and _history_role(self.chat_history[-1]) == "assistant":
            self.chat_history.pop()
        for i in reversed(range(self.chat_layout.count())):
            frame = self.chat_layout.itemAt(i).widget()
            if isinstance(frame, QFrame):
                for j in range(frame.layout().count()):
                    item = frame.layout().itemAt(j)
                    if item and isinstance(item.widget(), MessageBubble) and item.widget().sender == "ai":
                        frame.setParent(None)
                        break
                else:
                    continue
                break
        if not any(_history_role(entry) == "user" for entry in self.chat_history): return
        self._send_to_ai()

    # ─────────────── SAVE/LOAD ───────────────
    def save_chat(self):
        if not self.chat_history: return False
        if self._update_saved_chat():
            return True
        os.makedirs(CHATS_DIR, exist_ok=True)
        first_user = next(
            (_history_content(entry) for entry in self.chat_history if _history_role(entry) == "user" and _history_type(entry) == "text"),
            "Yeni Sohbet",
        )
        title = " ".join(first_user.split()[:8])
        safe  = _safe_chat_title(title)
        if not safe or safe.startswith("_"):
            safe = "Sohbet " + safe.lstrip("_")
            safe = safe.strip()
        name  = safe + ".json"
        path  = os.path.join(CHATS_DIR, name)
        i = 1
        while os.path.exists(path):
            name = f"{safe}_{i}.json"; path = os.path.join(CHATS_DIR, name); i += 1
        try:
            _write_json(path, self._chat_payload())
        except OSError as e:
            self._notify_error("chat-save", e, L("Sohbet kaydedilemedi"))
            return False
        self._current_chat_path = path
        self.add_saved_chat_button(name, path)
        self._autosave()
        return True

    def add_saved_chat_button(self, name, path, render=True):
        """Adds a saved chat to the list (updates it if the file already exists)."""
        self._saved_chats = [c for c in self._saved_chats if os.path.abspath(c["path"]) != os.path.abspath(path)]
        try:
            mtime = os.path.getmtime(path)
        except OSError:
            mtime = time.time()
        self._saved_chats.append({"path": path, "title": os.path.splitext(name)[0], "mtime": mtime})
        if render:
            self._render_saved_chats()

    def _chat_group_label(self, mtime):
        days = (datetime.now().date() - datetime.fromtimestamp(mtime).date()).days
        if days <= 0:
            return L("Bugün")
        if days == 1:
            return L("Dün")
        if days < 7:
            return L("Son 7 gün")
        if days < 30:
            return L("Son 30 gün")
        return L("Daha eski")

    def _set_saved_chats_collapsed(self, collapsed, save=True):
        self._saved_chats_collapsed = collapsed
        self._apply_saved_chats_collapsed()
        if save:
            self._save_config()

    def _apply_saved_chats_collapsed(self):
        if not hasattr(self, "_saved_toggle_btn"):
            return
        collapsed = self._saved_chats_collapsed
        self.saved_list_widget.setVisible(not collapsed)
        self._saved_toggle_btn.set_icon("chevron-right" if collapsed else "chevron-down", "#ffffff")
        self._saved_toggle_btn.setToolTip(L("Sohbetleri göster") if collapsed else L("Sohbetleri gizle"))

    def _render_saved_chats(self):
        if not hasattr(self, "saved_list_layout"):
            return
        self._clear_layout_deep(self.saved_list_layout)
        query = self.search_input.text().strip().lower() if hasattr(self, "search_input") else ""
        if query and self._saved_chats_collapsed:
            self._saved_chats_collapsed = False   # a search must show its results
        self._apply_saved_chats_collapsed()
        chats = sorted(self._saved_chats, key=lambda c: c["mtime"], reverse=True)
        if query:
            chats = [c for c in chats if query in c["title"].lower()]
        self._saved_count_lbl.setText(str(len(self._saved_chats)) if self._saved_chats else "")
        self._saved_count_lbl.setVisible(bool(self._saved_chats))
        if not chats:
            empty = QLabel(L("Eşleşen sohbet yok.") if query else L("Henüz kaydedilmiş sohbet yok."))
            empty.setWordWrap(True)
            empty.setContentsMargins(10, 10, 10, 0)
            empty.setStyleSheet("color:#6f6f6f;font-size:11px;background:transparent;")
            self.saved_list_layout.addWidget(empty)
            return
        last_group = None
        for chat in chats:
            group = self._chat_group_label(chat["mtime"])
            if group != last_group:
                head = QLabel(group)
                head.setContentsMargins(10, 10 if last_group is not None else 4, 0, 3)
                head.setStyleSheet("color:#6f6f6f;font-size:10px;font-weight:bold;background:transparent;")
                self.saved_list_layout.addWidget(head)
                last_group = group
            self.saved_list_layout.addWidget(self._build_saved_chat_row(chat))

    def _build_saved_chat_row(self, chat):
        active = bool(self._current_chat_path) and os.path.abspath(self._current_chat_path) == os.path.abspath(chat["path"])
        card = QWidget()
        card.setObjectName("savedChatCard")
        card.setAttribute(Qt.WA_StyledBackground, True)
        card.chat_path = chat["path"]
        card.setCursor(Qt.PointingHandCursor)
        card.setFixedHeight(36)
        card.setToolTip(chat["title"])
        row = QHBoxLayout(card)
        row.setContentsMargins(10, 0, 4, 0)
        row.setSpacing(9)
        title = ElidedLabel(chat["title"])
        title.setAttribute(Qt.WA_TransparentForMouseEvents)
        title.setStyleSheet(
            f"color:{'#ffffff' if active else '#c8c8c8'};font-size:12px;background:transparent;"
            + ("font-weight:bold;" if active else "")
        )
        row.addWidget(title, 1)
        menu_btn = SvgButton("more-horizontal", icon_size=15, icon_color="#c8c8c8")
        menu_btn.setFixedSize(26, 26)
        menu_btn.setCursor(Qt.PointingHandCursor)
        menu_btn.setFocusPolicy(Qt.NoFocus)
        menu_btn.setStyleSheet(
            "QPushButton{background:transparent;border:none;border-radius:7px;}"
            "QPushButton:hover{background:rgba(255,255,255,0.10);}"
        )
        menu_btn.setVisible(False)
        menu_btn.clicked.connect(lambda _=False, c=chat, b=menu_btn: self._show_saved_chat_menu(b, c))
        row.addWidget(menu_btn)
        if active:
            card.setStyleSheet("#savedChatCard{background:rgba(59,130,246,0.16);border-radius:9px;}")
        else:
            card.setStyleSheet(
                "#savedChatCard{background:transparent;border-radius:9px;}"
                "#savedChatCard:hover{background:rgba(255,255,255,0.06);}"
            )

        def _press(e, path=chat["path"]):
            if e.button() == Qt.LeftButton:
                self.load_chat(path)

        card.mousePressEvent = _press
        card.enterEvent = lambda e, b=menu_btn: b.setVisible(True)
        card.leaveEvent = lambda e, b=menu_btn: b.setVisible(False)
        return card

    def _show_saved_chat_menu(self, btn, chat):
        menu = QMenu(self)
        menu.setStyleSheet(
            "QMenu{background:#1a1a1a;border:1px solid #333333;border-radius:10px;padding:5px;}"
            "QMenu::item{color:#c8c8c8;padding:8px 22px 8px 14px;border-radius:7px;font-size:12px;}"
            "QMenu::item:selected{background:" + SETTINGS_ACCENT + ";color:white;}"
        )
        rename_action = menu.addAction(_svg_icon("pencil", 14, "#c8c8c8"), L("Yeniden adlandır"))
        delete_action = menu.addAction(_svg_icon("trash-2", 14, "#f87171"), L("Sil"))
        chosen = menu.exec(btn.mapToGlobal(QPoint(0, btn.height() + 2)))
        if chosen == rename_action:
            self._rename_saved_chat(chat)
        elif chosen == delete_action:
            self._delete_saved_chat(chat)

    def _rename_saved_chat(self, chat):
        new_title, ok = QInputDialog.getText(self, L("Sohbeti yeniden adlandır"), L("Yeni ad:"), text=chat["title"])
        if not ok:
            return
        safe = _safe_chat_title(new_title)
        if not safe or safe == chat["title"]:
            return
        old_path = chat["path"]
        new_path = os.path.join(os.path.dirname(old_path), safe + os.path.splitext(old_path)[1])
        if os.path.exists(new_path):
            self.notify(L("Bu adla bir sohbet zaten var."), "warning")
            return
        try:
            os.rename(old_path, new_path)
        except OSError as e:
            self._notify_error("chat-rename", e, L("Sohbet yeniden adlandırılamadı"))
            return
        if self._current_chat_path and os.path.abspath(self._current_chat_path) == os.path.abspath(old_path):
            self._current_chat_path = new_path
        chat["path"], chat["title"] = new_path, safe
        self._render_saved_chats()

    def _delete_saved_chat(self, chat):
        reply = QMessageBox.question(
            self, L("Sohbeti sil"),
            L("'{0}' sohbeti kalıcı olarak silinecek. Emin misin?").format(chat["title"]),
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return
        is_open = bool(self._current_chat_path) and os.path.abspath(self._current_chat_path) == os.path.abspath(chat["path"])
        if is_open:
            self._finish_generation_now()
        try:
            with open(chat["path"], "r", encoding="utf-8") as f:
                data = json.load(f)
            entries, documents = data.get("history", []), data.get("documents", [])
        except (OSError, ValueError, AttributeError):
            entries, documents = [], []     # old .txt saves have no attachments
        try:
            if os.path.exists(chat["path"]):
                os.remove(chat["path"])
        except OSError as e:
            self._notify_error("chat-delete", e, L("Sohbet silinemedi"))
            return
        if is_open:
            self.clear_chat()       # if it stays on screen, auto-save brings the deleted chat back
        self._remove_chat_files(entries, documents)
        self._saved_chats = [c for c in self._saved_chats if c is not chat]
        self._render_saved_chats()

    def filter_saved_chats(self, text):
        self._render_saved_chats()

    def _focus_chat_search(self):
        if not self.left_panel.isVisible():
            self.toggle_sidebar()
        self.search_input.setFocus()
        self.search_input.selectAll()

    # ── Sidebar: downloads in progress ──
    def _sidebar_download_items(self):
        """[(key, name, downloaded, total, status)] — GGUF models and voice models."""
        items = []
        for path, entry in self._active_downloads.items():
            items.append((path, entry.get("name") or os.path.basename(path),
                          entry.get("downloaded", 0), entry.get("total") or entry.get("expected", 0), "download"))
        for key, dl in getattr(self, "_voice_downloads", {}).items():
            items.append(("voice:" + key, self._whisper_info(key)["label"], dl.get("done", 0), dl.get("total", 0), "download"))
        return items

    def _refresh_sidebar_downloads(self):
        if not hasattr(self, "_sidebar_dl_list"):
            return
        self._clear_layout_deep(self._sidebar_dl_list)
        self._sidebar_dl_rows = {}
        items = self._sidebar_download_items()
        for key, name in list(self._sidebar_dl_finished.items()):
            if not any(k == key for k, *_ in items):
                items.append((key, name, 1, 1, "done"))
        self._sidebar_dl_box.setVisible(bool(items))
        if not items:
            return
        for key, name, done, total, stage in items:
            row = QFrame()
            row.setObjectName("sidebar_dl_row")
            row.setCursor(Qt.PointingHandCursor)
            row.setStyleSheet(
                "#sidebar_dl_row{background:#1a1a1a;border:1px solid #333333;border-radius:10px;}"
                "#sidebar_dl_row:hover{border:1px solid #3d3d3d;}"
            )
            rl = QVBoxLayout(row)
            rl.setContentsMargins(10, 7, 6, 8)
            rl.setSpacing(5)
            top = QHBoxLayout()
            top.setSpacing(6)
            icon = SvgLabel("check" if stage == "done" else "download", 13,
                            "#4ade80" if stage == "done" else SETTINGS_ACCENT)
            top.addWidget(icon)
            name_lbl = QLabel()
            name_lbl.setStyleSheet("color:#e6e6e6;font-size:11px;font-weight:bold;background:transparent;")
            name_lbl.setText(name_lbl.fontMetrics().elidedText(name, Qt.ElideRight, 128))
            top.addWidget(name_lbl, 1)
            pct_lbl = QLabel("")
            pct_lbl.setStyleSheet("color:#c8c8c8;font-size:11px;font-weight:bold;background:transparent;")
            top.addWidget(pct_lbl)
            if stage == "download":
                cancel = SvgButton("x", icon_size=11, icon_color="#9a9a9a")
                cancel.setFixedSize(20, 20)
                cancel.setCursor(Qt.PointingHandCursor)
                cancel.setToolTip(L("İptal"))
                cancel.setStyleSheet(
                    "QPushButton{background:transparent;border:none;border-radius:10px;}"
                    "QPushButton:hover{background:rgba(248,113,113,0.18);}"
                )
                cancel.clicked.connect(lambda _=False, k=key: self._cancel_sidebar_download(k))
                top.addWidget(cancel)
            rl.addLayout(top)
            bar = QProgressBar()
            bar.setTextVisible(False)
            bar.setFixedHeight(4)
            bar.setRange(0, 100)
            chunk = "#4ade80" if stage == "done" else SETTINGS_ACCENT
            bar.setStyleSheet(
                "QProgressBar{background:#333333;border:none;border-radius:2px;}"
                f"QProgressBar::chunk{{background:{chunk};border-radius:2px;}}"
            )
            rl.addWidget(bar)

            def _press(e, k=key):
                if e.button() == Qt.LeftButton:
                    if k.startswith("voice:"):
                        self._settings_open = True
                        self._recommendations_open = False
                        self._sync_center_view()
                        self._set_settings_category("voice")
                    elif not self._recommendations_open:
                        self.toggle_recommendations()

            row.mousePressEvent = _press
            self._sidebar_dl_rows[key] = (bar, pct_lbl, row)
            self._sidebar_dl_list.addWidget(row)
            self._update_sidebar_download(key, done, total, stage)

    def _update_sidebar_download(self, key, done, total, stage="download"):
        widgets = getattr(self, "_sidebar_dl_rows", {}).get(key)
        if not widgets or _qt_deleted(widgets[0]):
            return
        bar, pct_lbl, row = widgets
        if stage == "done":
            bar.setRange(0, 100)
            bar.setValue(100)
            pct_lbl.setText(L("Tamamlandı ✓"))
            pct_lbl.setStyleSheet("color:#4ade80;font-size:10px;font-weight:bold;background:transparent;")
            return
        if stage == "extract":
            bar.setRange(0, 0)
            pct_lbl.setText(L("Kuruluyor…"))
            return
        if total > 0:
            pct = min(100, int(done * 100 / total))
            bar.setRange(0, 100)
            bar.setValue(pct)
            pct_lbl.setText(f"%{pct}" if self._is_turkish_ui() else f"{pct}%")
            row.setToolTip(L("{0} indirildi").format(_fmt_progress(done, total)))
        else:
            bar.setRange(0, 0)
            pct_lbl.setText("…")

    def _cancel_sidebar_download(self, key):
        if key.startswith("voice:"):
            self._cancel_voice_model_download(key.split(":", 1)[1])
            return
        entry = self._active_downloads.get(key)
        if entry and entry["thread"].isRunning():
            entry["thread"].cancel()

    def _mark_sidebar_download_done(self, key, name):
        self._sidebar_dl_finished[key] = name
        self._refresh_sidebar_downloads()

        def _clear(k=key):
            self._sidebar_dl_finished.pop(k, None)
            self._refresh_sidebar_downloads()

        QTimer.singleShot(5000, _clear)

    def _open_model_settings(self):
        self._settings_open = True
        self._recommendations_open = False
        self._sync_center_view()
        self._set_settings_category("model")

    def _refresh_sidebar_model_status(self):
        if not hasattr(self, "_sidebar_model_name"):
            return
        bid = BACKENDS.get(self._active_backend, {}).get("id")
        loading = getattr(self, "_model_load_thread", None) is not None and self._model_load_thread.isRunning()
        if bid == "gguf":
            if loading:
                name, status, color = os.path.basename(MODEL_PATH or "") or "GGUF", L("Yükleniyor…"), "#fbbf24"
            elif llm is not None and MODEL_PATH:
                name, status, color = os.path.splitext(os.path.basename(MODEL_PATH))[0], L("Hazır"), "#4ade80"
            else:
                name, status, color = L("Model yüklü değil"), L("Seçmek için tıkla"), "#6f6f6f"
        else:
            name = self._active_model or self._active_backend
            status, color = self._active_backend, SETTINGS_ACCENT
        fm = self._sidebar_model_name.fontMetrics()
        self._sidebar_model_name.setText(fm.elidedText(name, Qt.ElideRight, 170))
        self._sidebar_model_card_tip = name
        self.sidebar_model_card.setToolTip(name)
        self._sidebar_model_status.setText(status)
        self._sidebar_model_dot.setStyleSheet(f"background:{color};border-radius:4px;")

    def load_saved_chats(self):
        if not os.path.exists(CHATS_DIR): return
        files = [
            f for f in os.listdir(CHATS_DIR)
            if not f.startswith("_") and (f.endswith(".json") or f.endswith(".txt"))
        ]
        for file in files:
            self.add_saved_chat_button(file, os.path.join(CHATS_DIR, file), render=False)
        self._render_saved_chats()

    def _cancel_load_chat_cascade(self):
        """Cancels a running staggered fade-in animation, if any — a new chat load/clear
        disables the old delayed QTimers so they do not touch deleted widgets
        and raise errors."""
        self._cascade_gen += 1
        if self._load_cascade_scroll_timer is not None:
            try:
                self._load_cascade_scroll_timer.stop()
            except RuntimeError:
                pass
            self._load_cascade_scroll_timer = None
        self._load_cascade_anims = []

    def _play_load_chat_cascade(self):
        """When a saved chat opens, its messages appear in turn from oldest to newest
        while the view scrolls down with them."""
        self._cancel_load_chat_cascade()

        if not self._animations_enabled:
            sb = self.scroll.verticalScrollBar()
            QTimer.singleShot(0, lambda: sb.setValue(sb.maximum()))
            return

        gen = self._cascade_gen

        frames = []
        for i in range(self.chat_layout.count()):
            item = self.chat_layout.itemAt(i)
            w = item.widget() if item else None
            if w is not None:
                frames.append(w)
        if not frames:
            return

        sb = self.scroll.verticalScrollBar()
        sb.setValue(0)

        item_duration = 380
        per_item_delay = min(90.0, 900.0 / len(frames))
        total_duration = int((len(frames) - 1) * per_item_delay) + item_duration

        self._load_cascade_anims = []
        for idx, frame in enumerate(frames):
            effect = QGraphicsOpacityEffect(frame)
            effect.setOpacity(0.0)
            frame.setGraphicsEffect(effect)
            anim = QPropertyAnimation(effect, b"opacity", self)
            anim.setDuration(item_duration)
            anim.setStartValue(0.0)
            anim.setEndValue(1.0)
            anim.setEasingCurve(QEasingCurve.OutCubic)
            anim.finished.connect(lambda f=frame: self._clear_cascade_frame_effect(f))
            self._load_cascade_anims.append(anim)
            QTimer.singleShot(int(idx * per_item_delay),
                               lambda a=anim, g=gen: self._start_cascade_item(a, g))

        # The chat scrolls toward the latest messages as they appear. The layout
        # computes the scrollable height late as messages are added, so the current
        # maximum() is read every frame instead of using a fixed target.
        self._start_cascade_scroll(sb, total_duration, gen)

    def _start_cascade_item(self, anim, gen):
        # The chat may have changed or been cleared after this animation was scheduled —
        # the target widget may be deleted by then, so it does not run.
        if gen != self._cascade_gen:
            return
        anim.start()

    def _clear_cascade_frame_effect(self, frame):
        if _qt_deleted(frame):
            return
        frame.setGraphicsEffect(None)

    def _start_cascade_scroll(self, sb, total_duration, gen):
        elapsed = QElapsedTimer()
        elapsed.start()
        timer = QTimer(self)
        timer.setInterval(16)

        def tick():
            if gen != self._cascade_gen or _qt_deleted(sb):
                timer.stop()
                timer.deleteLater()
                return
            t = min(1.0, elapsed.elapsed() / total_duration)
            eased = 1 - (1 - t) ** 3
            sb.setValue(int(eased * sb.maximum()))
            if t >= 1.0:
                timer.stop()
                timer.deleteLater()

        timer.timeout.connect(tick)
        self._load_cascade_scroll_timer = timer
        timer.start()

    def load_chat(self, path):
        if self._current_chat_path and os.path.abspath(self._current_chat_path) == os.path.abspath(path):
            self._recommendations_open = False
            self._settings_open = False
            self._sync_center_view()
            return
        # Read the file first: if it cannot be opened, the chat on screen stays untouched
        data = None
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            if path.endswith(".json"):
                data = json.loads(content)
                messages = [_extract_saved_thinking(_ensure_history_entry(e)) for e in data.get("history", [])]
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            self.notify(L("Bu sohbet dosyası okunamadı. Açık sohbetin olduğu gibi duruyor."), "error",
                        title=os.path.basename(path))
            return
        if not self._confirm_leave_chat():
            return
        self.clear_chat()
        self._current_chat_path = path
        self._render_saved_chats()
        # JSON format (new — keeps code blocks)
        if data is not None:
            for message in messages:
                bubble = self.add_message(message, _history_sender(message), auto_scroll=False)
                self.add_to_history(message)
                tokens, duration = _history_tokens(message), _history_duration(message)
                if _history_type(message) == "text" and tokens is not None and duration is not None:
                    bubble.set_generation_stats(tokens, duration)
            self._add_documents([p for p in data.get("documents", []) if os.path.isfile(p)], announce=False)
            self._play_load_chat_cascade()
            return
        # Old TXT format (backward compatibility)
        for block in content.split("\n\n"):
            if block.startswith("Sen: "):
                t = block[5:]
                self.add_message(t, "user"); self.add_to_history("user", t)
            elif block.startswith("AI: "):
                t = block[4:]
                self.add_message(t, "ai"); self.add_to_history("assistant", t)


# ===================== RUN =====================
def _log_uncaught_exception(exc_type, exc_value, exc_tb):
    """Uncaught errors inside Qt callbacks normally vanish silently (or make the window
    act strangely) — they are written to chats/_error_log.txt so the cause
    can be seen next time."""
    try:
        log_path = os.path.join(CHATS_DIR, "_error_log.txt")
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(f"\n=== {datetime.now().isoformat()} ===\n")
            traceback.print_exception(exc_type, exc_value, exc_tb, file=f)
    except Exception:
        pass
    sys.__excepthook__(exc_type, exc_value, exc_tb)


sys.excepthook = _log_uncaught_exception

# Without an id, the Windows taskbar takes the app for "python.exe" and shows the
# Python icon; with our own id it shows our own icon.
if os.name == "nt":
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("DeskLLM.App")
    except Exception:
        pass
    # While this mutex exists the installer and the uninstaller ask the user to close DeskLLM first
    # (AppMutex in DeskLLM.iss): files of a running app are locked and would stay behind.
    try:
        _RUNNING_MUTEX = ctypes.windll.kernel32.CreateMutexW(None, False, "DeskLLM.Running")
    except Exception:
        _RUNNING_MUTEX = None

# Started at Windows login the working folder is System32; keeps relative paths correct
os.chdir(BASE_DIR)
app = QApplication(sys.argv)
APP_ICON_PATH = os.path.join(BASE_DIR, "assets", "deskllm.ico")
if os.path.exists(APP_ICON_PATH):
    app.setWindowIcon(QIcon(APP_ICON_PATH))
window = ChatApp()
if window._remember_window and window._window_geometry:
    try:
        window.restoreGeometry(QByteArray.fromHex(window._window_geometry.encode()))
    except Exception:
        pass
if window._is_fullscreen:
    window.showFullScreen()
else:
    window.show()
sys.exit(app.exec())
