"""Kalendium's clock on the bar, inside a host, on Qt's offscreen platform: nothing appears on the screen, nothing sounds."""

import json
import os
import subprocess
import sys
import textwrap

from iumkit.manifest import Manifest

from kalendium.main import HERE


def test_manifest_brings_the_clock():
    manifest = Manifest.load(HERE / "module.json")
    assert [(p.id, p.capsule) for p in manifest.bar] == [("clock", "center")]
    assert all((HERE / p.qml).is_file() for p in manifest.bar)


def test_the_clock_shows_the_timer_and_opens_kalendium(tmp_path):
    script = tmp_path / "offscreen.py"
    script.write_text(textwrap.dedent("""
        import json, time
        from pathlib import Path
        import iumkit
        from PySide6.QtCore import Property, QObject, QPointF, Qt, QUrl, qInstallMessageHandler
        from PySide6.QtGui import QGuiApplication
        from PySide6.QtQml import QQmlComponent, QQmlContext, QQmlEngine
        from PySide6.QtQuick import QQuickWindow
        from PySide6.QtTest import QTest
        app = QGuiApplication([])
        warnings = []
        qInstallMessageHandler(lambda kind, where, text: warnings.append(text))
        from iumkit.theme import Theme
        from kalendium.main import HERE, Kalendium

        class Host:
            theme = Theme()

        class Bar(QObject):
            height = Property(int, lambda self: 28, constant=True)

        class Sound:
            def play(self): pass
            def stop(self): pass

        def events(seconds):
            end = time.monotonic() + seconds
            while time.monotonic() < end:
                app.processEvents()

        host, bar = Host(), Bar()
        module = Kalendium(app, host=host, old_notes=Path("missing.json"), sound=Sound())
        opened = []
        module.open_at = lambda command, anchor: opened.append(command)
        engine = QQmlEngine()
        engine.addImportPath(str(Path(iumkit.__file__).parent / "qml"))
        context = QQmlContext(engine.rootContext())
        for name, value in {**module.piece_context(), "bar": bar}.items():
            context.setContextProperty(name, value)
        component = QQmlComponent(engine, QUrl.fromLocalFile(str(HERE / module.manifest.bar[0].qml)))
        clock = component.create(context)
        if clock is None:
            raise SystemExit(component.errorString())
        window = QQuickWindow()
        window.resize(400, 36)
        clock.setParentItem(window.contentItem())
        events(0.4)
        find = lambda name: next(k for k in clock.findChildren(QObject) if k.objectName() == name)
        timer = find("timerLeft")
        result = {"errors": component.errorString(), "time": find("time").property("text"), "idle": timer.width()}
        module.planner.setTimer(300)
        module.planner.toggleTimer()
        events(0.6)
        result["counting"] = [timer.width() > 20, timer.childItems()[0].property("text")]
        QTest.mouseClick(window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, clock.mapToScene(QPointF(10, 10)).toPoint())
        module.planner._ringing = True
        module.planner.ringingChanged.emit()
        QTest.mouseClick(window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, clock.mapToScene(QPointF(10, 10)).toPoint())
        result["opened"] = opened
        result["quiet"] = not module.planner.ringing
        result["warnings"] = [w for w in warnings if "qml" in w.lower()]
        module.stop()
        print(json.dumps(result, ensure_ascii=False))
    """))
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen", "IUM_HOME": str(tmp_path / "ium"), "PYTHONIOENCODING": "utf-8"}
    done = subprocess.run([sys.executable, str(script)], env=env, capture_output=True, text=True, encoding="utf-8", timeout=60, check=False)
    assert done.returncode == 0, done.stderr
    result = json.loads(done.stdout.strip().splitlines()[-1])
    assert result["errors"] == "" and result["warnings"] == [], result
    assert ":" in result["time"] and result["idle"] == 0
    assert result["counting"][0] and result["counting"][1] in ("05:00", "04:59"), result
    assert result["opened"] == ["show"] and result["quiet"]  # the first click opens; a click while it rings only quiets it
