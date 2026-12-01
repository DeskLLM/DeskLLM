# PyInstaller recipe for the installed folder build. build.ps1 runs it from a copy of the sources.
import os
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, copy_metadata

SYSTEM32 = os.path.join(os.environ["SystemRoot"], "System32")
# The engine links these directly and a clean PC may not have them, so one current set ships with the app.
# PySide6 and shiboken6 bring their own, older copies (PyQt5's 2020 copy made the engine hang),
# so those copies are left out and the System32 set is used by everything.
ENGINE_RUNTIME = [
    "vcruntime140.dll", "vcruntime140_1.dll", "vcruntime140_threads.dll", "vcomp140.dll", "concrt140.dll",
    "msvcp140.dll", "msvcp140_1.dll", "msvcp140_2.dll", "msvcp140_atomic_wait.dll", "msvcp140_codecvt_ids.dll",
    "vulkan-1.dll",
]
# Other Qt bindings must never end up in the package; the PySide6 modules the app does not import are left out too.
UNUSED_QT = ["PyQt5", "PyQt6", "PySide2", *("PySide6." + name for name in (
    "Qt3DCore", "QtBluetooth", "QtCharts", "QtConcurrent", "QtDBus", "QtDesigner", "QtHelp", "QtMultimedia",
    "QtMultimediaWidgets", "QtNetwork", "QtNfc", "QtOpenGL", "QtOpenGLWidgets", "QtPdf", "QtPdfWidgets",
    "QtPositioning", "QtPrintSupport", "QtQml", "QtQuick", "QtQuick3D", "QtQuickControls2", "QtQuickWidgets",
    "QtRemoteObjects", "QtSensors", "QtSerialPort", "QtSql", "QtStateMachine", "QtTest", "QtTextToSpeech",
    "QtUiTools", "QtWebChannel", "QtWebSockets", "QtXml",
))]
# direct_url.json: pip writes where a package was installed from (a local wheel: the build PC's own folders)
UNUSED_FILES = ("opengl32sw.dll", "d3dcompiler_47.dll", "libegl.dll", "libglesv2.dll", "direct_url.json")

a = Analysis(
    ["DeskLLM.py"],
    binaries=collect_dynamic_libs("llama_cpp"),
    # pywhispercpp reads its own version from its metadata when imported
    datas=collect_data_files("docx") + copy_metadata("pywhispercpp"),
    hiddenimports=["_cffi_backend", "win32com.client", "pythoncom", "pywintypes", "pywhispercpp.model"],
    excludes=["tkinter", "unittest", "pydoc_data", "matplotlib", "IPython", "pytest", *UNUSED_QT],
)


def wanted(entry):
    path = entry[0].replace("\\", "/").lower()
    name = os.path.basename(path)
    return name not in UNUSED_FILES and name not in ENGINE_RUNTIME and "/pyside6/translations/" not in "/" + path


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
