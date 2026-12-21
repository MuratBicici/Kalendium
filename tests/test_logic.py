"""Kalendium without the screen: notes, the timer, the stopwatch and where the window goes."""

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from iumkit.manifest import Manifest
from PySide6.QtCore import QCoreApplication, QRect

from kalendium.main import HERE, place
from kalendium.planner import Planner, clean_notes

app = QCoreApplication.instance() or QCoreApplication([])
TEXTS = {"timer_done": "{minutes} minutes are up", "timer_done_away": "The {minutes}-minute timer ended while you were away ({time})"}
I18N = SimpleNamespace(text=lambda key, **values: TEXTS[key].format(**values))


class Clock:
    def __init__(self, at=1_000_000.0):
        self.at = at

    def __call__(self):
        return self.at


class Sound:
    def __init__(self):
        self.played = self.stopped = 0

    def play(self):
        self.played += 1

    def stop(self):
        self.stopped += 1


def planner(folder, clock=None, sound=None):
    return Planner(folder, I18N, now=clock or Clock(), sound=sound or Sound())


def test_notes_are_added_removed_and_kept(tmp_path):
    p = planner(tmp_path)
    p.addNote("2026-12-18", "  Groovium   linux portu  ")
    p.addNote("2026-12-18", "   ")
    p.addNote("2026-12-18", "x" * 300)
    assert p.notes == {"2026-12-18": ["Groovium linux portu", "x" * 200]}
    p.removeNote("2026-12-18", 0)
    assert p.notes == {"2026-12-18": ["x" * 200]}
    p.removeNote("2026-12-18", 0)
    assert p.notes == {}  # an empty day is not kept
    p.addNote("2026-12-19", "Kalendium")
    assert planner(tmp_path).notes == {"2026-12-19": ["Kalendium"]}  # read again at the next start


def test_old_notes_are_taken_once(tmp_path):
    old = tmp_path / "notlar.json"
    old.write_text(json.dumps({"2026-12-17": ["Sunum tamamlandı."], "bad": ["x"], "2026-12-18": []}), encoding="utf-8")
    folder = tmp_path / "kalendium"
    folder.mkdir()
    p = planner(folder)
    assert p.take_old_notes(old) == 1 and p.notes == {"2026-12-17": ["Sunum tamamlandı."]}
    p.removeNote("2026-12-17", 0)
    assert planner(folder).take_old_notes(old) == 0  # our own file is there now: not again
    assert json.loads(old.read_text(encoding="utf-8"))["2026-12-17"] == ["Sunum tamamlandı."]  # the old file is only read
    assert planner(tmp_path / "missing").take_old_notes(tmp_path / "none.json") == 0


def test_only_days_with_texts_are_notes():
    assert clean_notes({"2026-12-18": ["a", " ", 5], "2026-1-1": ["b"], "x": "y"}) == {"2026-12-18": ["a", "5"]}
    assert clean_notes(["not", "a", "dict"]) == {}


def test_the_timer_runs_pauses_and_rings(tmp_path):
    clock, sound = Clock(), Sound()
    p = planner(tmp_path, clock, sound)
    said = []
    p.finished.connect(said.append)
    p.setTimer(10)  # at least a minute
    assert p.timer["total"] == 60 and p.remaining() == 60
    p.setTimer(25 * 60)
    p.toggleTimer()
    clock.at += 600
    assert p.remaining() == 900
    p.toggleTimer()  # pause
    clock.at += 5000
    assert p.timer["ends"] == 0 and p.remaining() == 900
    p.toggleTimer()  # resume
    clock.at += 899
    p.check()
    assert said == [] and p.timer["ends"]
    clock.at += 2
    p.check()
    assert said == ["25 minutes are up"] and p.ringing and sound.played == 1
    assert p.timer["ends"] == 0 and p.remaining() == 1500  # ready to start again
    p.silence()
    assert not p.ringing and sound.stopped >= 1


def test_a_timer_that_ended_while_away_does_not_ring(tmp_path):
    clock, sound = Clock(), Sound()
    p = planner(tmp_path, clock, sound)
    said = []
    p.finished.connect(said.append)
    p.setTimer(300)
    p.toggleTimer()
    clock.at += 3600
    p.check()
    assert len(said) == 1 and said[0].startswith("The 5-minute timer ended while you were away") and sound.played == 0 and not p.ringing


def test_snooze_starts_five_more_minutes(tmp_path):
    clock, sound = Clock(), Sound()
    p = planner(tmp_path, clock, sound)
    gone = []
    p.silenced.connect(lambda: gone.append(1))
    p.setTimer(60)
    p.toggleTimer()
    clock.at += 61
    p.check()
    p.snooze(300)
    assert gone == [1] and not p.ringing and p.remaining() == 300 and p.timer["ends"]


def test_a_silent_timer_still_says_it_is_up(tmp_path):
    clock, sound, up, silent = Clock(), Sound(), [], [True]
    p = Planner(tmp_path, I18N, now=clock, sound=sound, silent=lambda: silent[0])
    p.finished.connect(up.append)
    for played in (0, 1):
        p.setTimer(60)
        p.toggleTimer()
        clock.at += 61
        p.check()
        assert p.ringing and sound.played == played
        p.silence()
        silent[0] = False
    assert up == ["1 minutes are up"] * 2


def test_the_timer_and_the_stopwatch_go_on_after_a_restart(tmp_path):
    clock = Clock()
    p = planner(tmp_path, clock)
    p.setTimer(600)
    p.toggleTimer()
    p.toggleStopwatch()
    clock.at += 100
    again = planner(tmp_path, clock)
    assert again.remaining() == 500 and again.elapsed() == 100
    assert again._check.isActive()  # it watches the running timer
    again.stop()


def test_the_stopwatch_counts_laps_and_resets(tmp_path):
    clock = Clock()
    p = planner(tmp_path, clock)
    p.toggleStopwatch()
    clock.at += 10
    p.lapOrReset()
    clock.at += 5
    p.lapOrReset()
    assert p.stopwatch["laps"] == [15, 10]  # newest first
    p.toggleStopwatch()
    clock.at += 100
    assert p.elapsed() == 15
    p.toggleStopwatch()
    clock.at += 5
    assert p.elapsed() == 20
    p.toggleStopwatch()
    p.lapOrReset()  # standing: back to zero
    assert p.elapsed() == 0 and p.stopwatch["laps"] == []


@pytest.mark.parametrize(("anchor", "below"), [(QRect(800, 0, 120, 28), False), (QRect(1650, 1040, 20, 20), True)])
def test_window_stays_on_the_screen(anchor, below):
    screen = QRect(0, 36, 1707, 1031)
    area, properties = place(anchor, screen)
    assert properties == {"fromBottom": below} and screen.contains(area) and area.width() == 820


def test_every_text_exists_in_every_language():
    folder = HERE / "lang"
    languages = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in folder.glob("*.json")}
    keys = set(languages["en"])
    assert all(set(texts) == keys for texts in languages.values())
    qml = "".join(p.read_text(encoding="utf-8") for p in (HERE / "qml").glob("*.qml"))
    python = (HERE / "planner.py").read_text(encoding="utf-8")
    chosen = {"monday", "sunday", "clock_full", "clock_date", "clock_time"}  # looked up by the choice
    unused = {k for k in keys - {"_name", "tray_open"} - chosen if f"t.{k}" not in qml and f'"{k}"' not in python}
    assert unused == set()


def test_manifest():
    manifest = Manifest.load(HERE / "module.json")
    assert manifest.entry == "kalendium.main:Kalendium" and Path(HERE / manifest.icon).is_file()
