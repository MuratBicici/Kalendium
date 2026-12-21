# pyinstaller packaging/kalendium.spec   ->   dist/Kalendium
from pathlib import Path

import iumkit
import kalendium

engine, module = Path(iumkit.__file__).parent, Path(kalendium.__file__).parent
here = Path(SPECPATH)

a = Analysis(
    [str(here / "run.py")],
    datas=[(str(module / "qml"), "kalendium/qml"), (str(module / "lang"), "kalendium/lang"), (str(module / "module.json"), "kalendium"),
           (str(module / "icon.png"), "kalendium"), (str(engine / "qml"), "iumkit/qml"), (str(engine / "lang"), "iumkit/lang"),
           (str(here.parent / "LICENSE"), "."), (str(here.parent / "THIRD_PARTY.md"), ".")],
    hiddenimports=["PySide6.QtQuick", "PySide6.QtQml"],
    excludes=["tkinter", "PySide6.QtTest", "PySide6.QtSql", "PySide6.QtDesigner", "PySide6.QtHelp", "PySide6.QtUiTools"],
)
# Parts of Qt that the window never loads
unused = ("QtQuick/VirtualKeyboard", "QtQuick3D", "QtTest", "QtQuick/LocalStorage", "QtQuick/Particles", "VirtualKeyboard", "Qt6Designer", "libQt6Designer", "/translations/")
keep = lambda entry: not any(part in entry[0].replace("\\", "/") for part in unused)
a.binaries = [e for e in a.binaries if keep(e)]
a.datas = [e for e in a.datas if keep(e)]

exe = EXE(PYZ(a.pure), a.scripts, exclude_binaries=True, name="Kalendium", console=False, upx=False, icon=str(here / "kalendium.ico"))
COLLECT(exe, a.binaries, a.datas, name="Kalendium", upx=False)
