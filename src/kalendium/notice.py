"""The small card that says the timer is up. On top, at the top of the screen; it does not take the focus. Gone from memory when done.

Like every ium window it is made by QML (see iumkit.window), with an engine of its own that goes with it.
"""

import logging
from pathlib import Path

from iumkit.window import HERE as ENGINE_HERE
from PySide6.QtCore import QCoreApplication, QEvent, QMetaObject, QObject, QRect, Qt, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlComponent, QQmlEngine

log = logging.getLogger("kalendium")
HERE = Path(__file__).resolve().parent
WIDTH, HEIGHT = 440, 112


def notice_area(screen: QRect) -> QRect:
    return QRect(screen.left() + (screen.width() - WIDTH) // 2, screen.top() + 6, WIDTH, HEIGHT)


class Notice(QObject):
    def __init__(self, context: dict[str, object]) -> None:
        super().__init__()
        self._context = context
        self._engine: QQmlEngine | None = None
        self._component: QQmlComponent | None = None
        self.window = None

    def show(self, text: str) -> None:
        self.close_now()
        self._engine = QQmlEngine(self)
        self._engine.addImportPath(str(ENGINE_HERE / "qml"))
        self._engine.warnings.connect(lambda found: [log.warning("QML: %s", w.toString()) for w in found])
        for name, value in self._context.items():
            self._engine.rootContext().setContextProperty(name, value)
        self._component = QQmlComponent(self._engine, QUrl.fromLocalFile(str(HERE / "qml" / "Notice.qml")), self._engine)
        self.window = self._component.create()
        if self.window is None:
            log.error("The notice could not be loaded: %s", self._component.errorString())
            self.close_now()
            return
        self.window.setProperty("text", text)
        self.window.gone.connect(self.close_now, Qt.ConnectionType.QueuedConnection)  # not inside the window's own signal
        self.window.setGeometry(notice_area((QGuiApplication.primaryScreen()).availableGeometry()))
        self.window.show()
        QMetaObject.invokeMethod(self.window, "arrive")

    def leave(self) -> None:
        """Slides away, then goes."""
        if self.window is not None:
            QMetaObject.invokeMethod(self.window, "leave")

    def close_now(self) -> None:
        window, component, engine = self.window, self._component, self._engine
        self.window = self._component = self._engine = None
        if window is not None:
            window.hide()
        for part in (window, component, engine):  # in this order
            if part is not None:
                part.deleteLater()
                QCoreApplication.sendPostedEvents(part, QEvent.Type.DeferredDelete)

    @property
    def shown(self) -> bool:
        return self.window is not None
