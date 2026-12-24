"""Kalendium's window and its notice inside a host, on Qt's offscreen platform: nothing appears on the screen, nothing sounds."""

import json
import os
import subprocess
import sys
import textwrap


def test_the_window_and_the_notice(tmp_path):
    script = tmp_path / "offscreen.py"
    script.write_text(textwrap.dedent("""
        import json, os, time
        from datetime import date, timedelta
        from pathlib import Path
        from PySide6.QtCore import QPointF, Qt, qInstallMessageHandler
        from PySide6.QtGui import QGuiApplication
        from PySide6.QtTest import QTest
        app = QGuiApplication([])
        warnings = []
        qInstallMessageHandler(lambda kind, where, text: warnings.append(text))
        from iumkit.theme import Theme
        import iumkit.outside
        iumkit.outside.OutsideClicks.start = lambda self: None  # it reads the real mouse: a click on the real screen would close this window
        from kalendium.main import Kalendium

        class Host:
            theme = Theme()

        class Sound:
            played = 0
            def play(self): Sound.played += 1
            def stop(self): pass

        def events(seconds):
            end = time.monotonic() + seconds
            while time.monotonic() < end:
                app.processEvents()

        def tree(item):
            yield item
            for child in item.childItems():
                yield from tree(child)

        module = Kalendium(app, host=Host(), old_notes=Path("missing.json"), sound=Sound())
        module.i18n.use("tr")
        module.handle("show")
        events(1.2)
        root = module.window.root()
        window = root.window()
        named = lambda name: [i for i in tree(root) if i.objectName() == name]
        at = lambda item, x=None, y=None: item.mapToScene(QPointF(item.width() / 2 if x is None else x, item.height() / 2 if y is None else y)).toPoint()
        click = lambda item: QTest.mouseClick(window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, at(item))
        result = {"clock": named("clock")[0].property("text"), "month": named("monthName")[0].property("text")}

        shot = lambda name: window.grabWindow().save(str(Path(os.environ["IUM_SHOTS"]) / name)) if "IUM_SHOTS" in os.environ else None
        today = date.today()
        away = {}
        for days in (0, 1, -1, 9, -40):
            root.setProperty("chosen", (today + timedelta(days=days)).isoformat())
            away[days] = named("away")[0].property("text")
            events(0.1)
            shot(f"away{days}.png")
        result["away"] = away
        target = today.replace(day=1 if today.day != 1 else 2).isoformat()
        click(named("day " + target)[0])
        result["chosen"] = root.property("chosen") == target
        entry = named("noteEntry")[0]
        click(entry)
        for char in "Kalendium denemesi":  # keyClicks takes only widgets
            QTest.keyClick(window, char)
        QTest.keyClick(window, Qt.Key.Key_Return)
        events(0.2)
        result["notes"] = module.planner.notes
        result["note_rows"] = len(named("note"))

        click(named("preset10")[0])
        click(named("timerStart")[0])
        events(0.3)
        result["timer"] = [module.planner.timer["total"], bool(module.planner.timer["ends"]), named("timeLeft")[0].property("text")]
        click(named("tab1")[0])
        events(0.4)
        result["stopwatch_shown"] = named("stopwatch")[0].isVisible() and not named("timer")[0].isVisible()

        module.planner.finished.emit("10 dakika doldu")
        events(0.8)
        notice = module.notice.window
        result["notice"] = [notice is not None and notice.isVisible(), notice.property("text") if notice else ""]
        ok = [i for i in tree(notice.contentItem()) if i.objectName() == "ok"][0]
        QTest.mouseClick(notice, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, ok.mapToScene(QPointF(10, 10)).toPoint())
        events(0.6)
        result["notice_gone"] = module.notice.window is None

        module.window.call("dismiss")
        events(0.5)
        result["closed"] = not module.window.isVisible()
        result["warnings"] = [w for w in warnings if "qml" in w.lower() or "binding" in w.lower()]
        module.stop()
        print(json.dumps(result, ensure_ascii=False))
    """))
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen", "IUM_HOME": str(tmp_path / "ium"), "PYTHONIOENCODING": "utf-8"}
    done = subprocess.run([sys.executable, str(script)], env=env, capture_output=True, text=True, encoding="utf-8", timeout=90, check=False)
    assert done.returncode == 0, done.stderr
    result = json.loads(done.stdout.strip().splitlines()[-1])
    assert result["warnings"] == [], result["warnings"]
    assert len(result["clock"]) == 5 and result["month"], result
    assert result["away"] == {"0": "· bugün", "1": "· yarın", "-1": "· dün", "9": "· 9 gün sonra", "-40": "· 40 gün önce"}
    assert result["chosen"]
    assert list(result["notes"].values()) == [["Kalendium denemesi"]] and result["note_rows"] == 1
    assert result["timer"][:2] == [600, True] and result["timer"][2] in ("10:00", "09:59")
    assert result["stopwatch_shown"]
    assert result["notice"] == [True, "10 dakika doldu"] and result["notice_gone"]
    assert result["closed"]
