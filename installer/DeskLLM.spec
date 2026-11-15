# PyInstaller recipe for the installed folder build. build.ps1 runs it from a copy of the sources.
import os
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

SYSTEM32 = os.path.join(os.environ["SystemRoot"], "System32")
# The engine links these directly and a clean PC may not have them, so one current set ships with the app.
# PyQt5 brings a 2020 copy of the same runtime: the engine hangs on it, so that copy is left out.
ENGINE_RUNTIME = [
    "vcruntime140.dll", "vcruntime140_1.dll", "vcruntime140_threads.dll", "vcomp140.dll", "concrt140.dll",
    "msvcp140.dll", "msvcp140_1.dll", "msvcp140_2.dll", "msvcp140_atomic_wait.dll", "msvcp140_codecvt_ids.dll",
    "vulkan-1.dll",
]
UNUSED_QT = ("PyQt5." + name for name in (
    "QtBluetooth", "QtDBus", "QtDesigner", "QtHelp", "QtLocation", "QtMultimedia", "QtMultimediaWidgets",
    "QtNetwork", "QtNfc", "QtOpenGL", "QtPositioning", "QtPrintSupport", "QtQml", "QtQuick", "QtQuick3D",
    "QtQuickWidgets", "QtRemoteObjects", "QtSensors", "QtSerialPort", "QtSql", "QtTest", "QtTextToSpeech",
    "QtWebChannel", "QtWebSockets", "QtXmlPatterns",
))
UNUSED_FILES = ("opengl32sw.dll", "d3dcompiler_47.dll", "libegl.dll", "libglesv2.dll")

a = Analysis(
    ["DeskLLM.py"],
    binaries=collect_dynamic_libs("llama_cpp") + collect_dynamic_libs("vosk"),
    datas=collect_data_files("docx"),
    hiddenimports=["_cffi_backend", "win32com.client", "pythoncom", "pywintypes"],
    excludes=["tkinter", "unittest", "pydoc_data", "matplotlib", "IPython", "pytest", *UNUSED_QT],
)


def wanted(entry):
    path = entry[0].replace("\\", "/").lower()
    name = os.path.basename(path)
    return name not in UNUSED_FILES and name not in ENGINE_RUNTIME and "/qt5/translations/" not in "/" + path


a.binaries = [e for e in a.binaries if wanted(e)]
a.binaries += [(name, os.path.join(SYSTEM32, name), "BINARY") for name in ENGINE_RUNTIME]
a.datas = [e for e in a.datas if wanted(e)]

pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="DeskLLM",
    console=False,
    upx=False,
    icon="assets/deskllm.ico",
    version="version_info.txt",
)
coll = COLLECT(exe, a.binaries, a.datas, upx=False, name="DeskLLM")
