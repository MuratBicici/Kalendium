"""Puts the engine, the planner, the notice and the window together."""

from pathlib import Path
from typing import ClassVar

from iumkit.manifest import Manifest
from iumkit.module import Module, run
from iumkit.paths import module_root
from PySide6.QtCore import QRect
from PySide6.QtGui import QCursor, QGuiApplication

from .notice import Notice
from .planner import Planner

HERE = Path(__file__).resolve().parent
WIDTH, HEIGHT = 820, 560
CARD = "kalendium/timer"  # the key of our card on Nuntium
# The calendar this one replaces kept its notes here (the author's own YASB gallery). Read once, at the very first start; never written.
OLD_NOTES = Path.home() / ".config" / "yasb" / "galeri" / "notlar.json"


def place(anchor: QRect, screen: QRect) -> tuple[QRect, dict]:
    """Centred on the anchor, on the side of the screen that is closer. Both in the same coordinates."""
    width, height = min(WIDTH, screen.width()), min(HEIGHT, screen.height())
    below = anchor.center().y() > screen.center().y()
    left = max(screen.left(), min(anchor.center().x() - width // 2, screen.right() + 1 - width))
    top = screen.bottom() + 1 - height if below else screen.top()
    return QRect(left, top, width, height), {"fromBottom": below}


class Kalendium(Module):
    defaults: ClassVar[dict] = {"shortcut": "ctrl+alt+k", "week_start": "monday", "clock": "full", "seconds": False, "sound": True, "snooze": 5}

    def __init__(self, qt, manifest=None, folder=HERE, host=None, old_notes: Path = OLD_NOTES, now=None, sound=None) -> None:
        super().__init__(qt, manifest or Manifest.load(HERE / "module.json"), folder, host=host)
        extra = {k: v for k, v in (("now", now), ("sound", sound)) if v is not None}
        extra["silent"] = lambda: not self.settings.get("sound")
        self.planner = Planner(module_root(self.manifest.id), self.i18n, **extra)
        self.planner.take_old_notes(old_notes)
        self.notice = Notice({"theme": self.theme, "i18n": self.i18n, "planner": self.planner, "settings": self.settings})  # used when Nuntium is not there
        self._cards = None  # Nuntium's cards while one of ours is shown on them
        self.planner.finished.connect(self._finished)
        self.planner.silenced.connect(self._silenced)
        self.planner.ringingChanged.connect(self._ringing)

    # --- the card that says the timer is up: Nuntium's when it runs in the same host, else our own ---
    def _finished(self, text: str) -> None:
        nuntium = self.neighbour("nuntium")
        cards = getattr(nuntium, "cards", None)
        if cards is None:
            self.notice.show(text)
            return
        if cards is not self._cards:
            cards.acted.connect(self._acted)
            self._cards = cards
        cards.show(CARD, {"text": text, "glyph": "時", "busy": self.planner.ringing, "actions": [
            {"id": "snooze", "label": self.i18n.text("snooze_n", n=self.settings.get("snooze"))}, {"id": "ok", "label": self.i18n.text("ok"), "strong": True}]})

    def _acted(self, key: str, action: str) -> None:
        if key != CARD:
            return
        if action == "snooze":
            self.planner.snooze(self.settings.get("snooze") * 60)
        else:
            self.planner.silence()

    def _silenced(self) -> None:
        self.notice.leave()
        if self._cards is not None and self.neighbour("nuntium") is not None:
            self._cards.withdraw(CARD)

    def _ringing(self) -> None:
        if self._cards is not None and self.neighbour("nuntium") is not None:
            self._cards.update(CARD, {"busy": self.planner.ringing})

    def context(self):
        return {"planner": self.planner, "kalendium": self}

    def area(self, command: str):
        if self.anchor is not None:  # the bar piece that was clicked
            screen = QGuiApplication.screenAt(self.anchor.center()) or QGuiApplication.primaryScreen()
            return place(self.anchor, screen.availableGeometry())
        screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        free = screen.availableGeometry()
        if command == "here":
            return place(QRect(QCursor.pos(), QCursor.pos()), free)
        icon = self.tray.geometry() if self.tray else QRect()
        if icon.isValid() and screen.geometry().contains(icon.center()):
            return place(icon, free)
        top = QRect(free.center().x(), free.top(), 1, 1)
        return place(top, free)

    def stop(self) -> None:
        self.planner.stop()
        self.notice.close_now()
        super().stop()


def main() -> int:
    return run(Kalendium, HERE)
