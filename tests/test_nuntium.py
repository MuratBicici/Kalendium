"""When Nuntium runs in the same host, the timer's card is Nuntium's; otherwise Kalendium's own. Offscreen, with a stand-in for Nuntium."""

import json
import os
import subprocess
import sys
import textwrap


def test_the_timer_card_goes_to_nuntium_when_it_is_there(tmp_path):
    script = tmp_path / "offscreen.py"
    script.write_text(textwrap.dedent("""
        import json, time
        from pathlib import Path
        from PySide6.QtCore import QObject, Signal
        from PySide6.QtGui import QGuiApplication
        app = QGuiApplication([])
        from iumkit.theme import Theme
        from kalendium.main import Kalendium

        class Cards(QObject):
            acted = Signal(str, str)
            def __init__(self):
                super().__init__()
                self.seen = []
            def show(self, key, card): self.seen.append(["show", key, card["glyph"], card["busy"], [a["id"] for a in card["actions"]]])
            def update(self, key, changes): self.seen.append(["update", key, changes])
            def withdraw(self, key): self.seen.append(["withdraw", key])

        class Nuntium:
            cards = Cards()

        class Host:
            theme = Theme()
            there = True
            def neighbour(self, module_id):
                return Nuntium if module_id == "nuntium" and self.there else None

        class Clock:
            at = 1_000_000.0
            def __call__(self): return self.at

        class Sound:
            def play(self): pass
            def stop(self): pass

        host, clock = Host(), Clock()
        module = Kalendium(app, host=host, old_notes=Path("missing.json"), now=clock, sound=Sound())
        planner, cards = module.planner, Nuntium.cards
        planner.setTimer(60)
        planner.toggleTimer()
        clock.at += 61
        planner.check()
        result = {"first": list(cards.seen), "own_notice": module.notice.shown}
        cards.acted.emit("kalendium/timer", "snooze")  # the +5 min button on Nuntium's card
        result["snoozed"] = [bool(planner.timer["ends"]), planner.remaining(), planner.ringing]
        clock.at += 301
        planner.check()
        cards.acted.emit("someone/else", "ok")  # not ours
        result["still_ringing"] = planner.ringing
        cards.acted.emit("kalendium/timer", "ok")
        result["after_ok"] = [planner.ringing, cards.seen[-1]]
        host.there = False  # Nuntium switched off: our own card again
        planner.setTimer(60)
        planner.toggleTimer()
        clock.at += 61
        planner.check()
        time.sleep(0.2)
        app.processEvents()
        result["alone"] = module.notice.shown
        module.stop()
        print(json.dumps(result))
    """), encoding="utf-8")
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen", "IUM_HOME": str(tmp_path / "ium"), "PYTHONIOENCODING": "utf-8"}
    done = subprocess.run([sys.executable, str(script)], env=env, capture_output=True, text=True, encoding="utf-8", timeout=60, check=False)
    assert done.returncode == 0, done.stderr
    result = json.loads(done.stdout.strip().splitlines()[-1])
    assert result["first"][0] == ["show", "kalendium/timer", "時", True, ["snooze", "ok"]], result
    assert not result["own_notice"]
    assert result["snoozed"] == [True, 300, False]
    assert result["still_ringing"]
    assert result["after_ok"] == [False, ["withdraw", "kalendium/timer"]]
    assert result["alone"]
