"""Notes for each day, the timer and the stopwatch. Kept on disk, so they go on when the program starts again.

In QML: `planner.notes` ({"2026-12-18": ["text", ...]}), `planner.timer` ({total, ends, left}: ends while it runs, left while paused),
`planner.stopwatch` ({started, gathered, laps}: laps newest first, as the time since the start), `planner.ringing`, and the slots below.
"""

import json
import logging
import os
import sys
import time
from pathlib import Path

from iumkit.store import write_json
from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

log = logging.getLogger("kalendium")
WINDOWS = sys.platform == "win32"
NOTE_LENGTH = 200
LAPS_KEPT = 50
AWAY = 90.0  # s: a timer that ended longer ago than this ended while the computer slept or was off: no sound
RING_FOR = 30_000  # ms
TIMER_LIMITS = (60.0, 86400.0 - 60)


def read_json(path: Path, default):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, type(default)) else default
    except (OSError, ValueError):
        return default


def clean_notes(data) -> dict[str, list[str]]:
    """Only days ("2026-12-18") with lists of texts."""
    if not isinstance(data, dict):
        return {}
    out = {}
    for day, notes in data.items():
        if isinstance(day, str) and len(day) == 10 and day[4] == day[7] == "-" and isinstance(notes, list):
            texts = [" ".join(str(n).split())[:NOTE_LENGTH] for n in notes if str(n).strip()]
            if texts:
                out[day] = texts
    return out


class Sound:
    """The alarm: Windows' own sound, again and again until it is silenced."""

    def play(self) -> None:
        if not WINDOWS:
            return
        import winsound

        alarm = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Media" / "Alarm01.wav"
        try:
            winsound.PlaySound(str(alarm), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_LOOP | winsound.SND_NODEFAULT)
        except RuntimeError:
            winsound.MessageBeep()

    def stop(self) -> None:
        if WINDOWS:
            import winsound

            winsound.PlaySound(None, 0)


class Planner(QObject):
    notesChanged = Signal()
    timerChanged = Signal()
    stopwatchChanged = Signal()
    ringingChanged = Signal()
    finished = Signal(str)  # the timer is up: what the notice says
    silenced = Signal()

    def __init__(self, folder: Path, i18n, now=time.time, sound=None, silent=lambda: False) -> None:
        super().__init__()
        self._notes_file, self._clock_file = folder / "notes.json", folder / "timer.json"
        self._i18n, self._now, self._sound, self._silent = i18n, now, sound or Sound(), silent
        self._notes = clean_notes(read_json(self._notes_file, {}))
        saved = read_json(self._clock_file, {})
        self._timer = {"total": 300.0, "ends": 0.0, "left": 300.0, **saved.get("timer", {})}
        self._stopwatch = {"started": 0.0, "gathered": 0.0, "laps": [], **saved.get("stopwatch", {})}
        self._ringing = False
        self._check = QTimer(self, interval=200)
        self._check.timeout.connect(self.check)
        self._quiet = QTimer(self, singleShot=True, interval=RING_FOR)
        self._quiet.timeout.connect(self._stop_sound)
        if self._timer["ends"]:
            self._check.start()

    def take_old_notes(self, source: Path) -> int:
        """Once, at the very first start: the notes of the calendar this one replaces. Returns how many days came."""
        if self._notes_file.exists():
            return 0
        old = clean_notes(read_json(source, {}))
        if old:
            self._notes = {**old, **self._notes}
            write_json(self._notes_file, self._notes)
            self.notesChanged.emit()
            log.info("Took the notes of %d days from %s", len(old), source)
        return len(old)

    # --- notes ---
    @Property("QVariantMap", notify=notesChanged)
    def notes(self):
        return self._notes

    @Slot(str, str)
    def addNote(self, day: str, text: str) -> None:
        text = " ".join(text.split())[:NOTE_LENGTH]
        if text:
            self._notes = {**self._notes, day: [*self._notes.get(day, []), text]}
            write_json(self._notes_file, self._notes)
            self.notesChanged.emit()

    @Slot(str, int)
    def removeNote(self, day: str, number: int) -> None:
        left = [n for i, n in enumerate(self._notes.get(day, [])) if i != number]
        self._notes = {k: v for k, v in {**self._notes, day: left}.items() if v}
        write_json(self._notes_file, self._notes)
        self.notesChanged.emit()

    # --- timer ---
    def _save(self) -> None:
        write_json(self._clock_file, {"timer": self._timer, "stopwatch": self._stopwatch})

    def _set_timer(self, **values) -> None:
        self._timer = {**self._timer, **values}
        self._save()
        self._check.start() if self._timer["ends"] else self._check.stop()
        self.timerChanged.emit()

    @Property("QVariantMap", notify=timerChanged)
    def timer(self):
        return self._timer

    @Slot(float)
    def setTimer(self, seconds: float) -> None:
        seconds = max(TIMER_LIMITS[0], min(TIMER_LIMITS[1], float(seconds)))
        self._set_timer(total=seconds, left=seconds, ends=0.0)

    @Slot()
    def toggleTimer(self) -> None:
        """Start or pause."""
        if self._timer["ends"]:
            self._set_timer(left=max(0.0, self._timer["ends"] - self._now()), ends=0.0)
        else:
            self._set_timer(ends=self._now() + (self._timer["left"] or self._timer["total"]))

    @Slot()
    def resetTimer(self) -> None:
        self._set_timer(left=self._timer["total"], ends=0.0)

    def remaining(self) -> float:
        return max(0.0, self._timer["ends"] - self._now()) if self._timer["ends"] else self._timer["left"]

    @Slot()
    def check(self) -> None:
        ends = self._timer["ends"]
        if not ends or self._now() < ends:
            return
        late = self._now() - ends
        minutes = round(self._timer["total"] / 60)
        self._set_timer(left=self._timer["total"], ends=0.0)
        if late > AWAY:
            self.finished.emit(self._i18n.text("timer_done_away", minutes=minutes, time=time.strftime("%H:%M", time.localtime(ends))))
            return
        self._ringing = True
        self.ringingChanged.emit()
        if not self._silent():
            self._sound.play()
        self._quiet.start()
        self.finished.emit(self._i18n.text("timer_done", minutes=minutes))

    def _stop_sound(self) -> None:
        self._quiet.stop()
        self._sound.stop()
        if self._ringing:
            self._ringing = False
            self.ringingChanged.emit()

    @Property(bool, notify=ringingChanged)
    def ringing(self):
        return self._ringing

    @Slot()
    def silence(self) -> None:
        self._stop_sound()
        self.silenced.emit()

    @Slot(float)
    def snooze(self, seconds: float) -> None:
        self.silence()
        self._set_timer(total=seconds, left=seconds, ends=self._now() + seconds)

    def stop(self) -> None:
        self._check.stop()
        self._stop_sound()

    # --- stopwatch ---
    def _set_stopwatch(self, **values) -> None:
        self._stopwatch = {**self._stopwatch, **values}
        self._save()
        self.stopwatchChanged.emit()

    @Property("QVariantMap", notify=stopwatchChanged)
    def stopwatch(self):
        return self._stopwatch

    def elapsed(self) -> float:
        s = self._stopwatch
        return s["gathered"] + (self._now() - s["started"] if s["started"] else 0.0)

    @Slot()
    def toggleStopwatch(self) -> None:
        if self._stopwatch["started"]:
            self._set_stopwatch(gathered=self.elapsed(), started=0.0)
        else:
            self._set_stopwatch(started=self._now())

    @Slot()
    def lapOrReset(self) -> None:
        """A lap while it runs; back to zero while it stands."""
        if self._stopwatch["started"]:
            self._set_stopwatch(laps=[self.elapsed(), *self._stopwatch["laps"]][:LAPS_KEPT])
        else:
            self._set_stopwatch(gathered=0.0, laps=[])
