import QtQuick
import Ium

// Kalendium's bar piece: the day and the time, and while the timer runs, what is left of it. A click opens Kalendium under it.
Item {
    id: clock
    objectName: "kalendiumClock"
    property date now: new Date()
    readonly property var locale: Qt.locale(i18n.language === "tr" ? "tr_TR" : "en_GB")
    readonly property bool counting: !!planner.timer.ends
    readonly property real remaining: counting ? Math.max(0, planner.timer.ends - now.getTime() / 1000) : 0
    function two(n) { return String(Math.floor(n)).padStart(2, "0") }
    function span(s) { const h = Math.floor(s / 3600); return (h ? h + ":" : "") + two(s / 60 % 60) + ":" + two(s % 60) }

    implicitWidth: row.implicitWidth + 16
    height: bar.height
    Timer { interval: clock.counting ? 250 : 1000; running: true; repeat: true; triggeredOnStart: true; onTriggered: clock.now = new Date() }
    Row {
        id: row
        anchors.centerIn: parent
        spacing: 8
        Label { id: time; objectName: "time"; text: clock.now.toLocaleString(clock.locale, ({ full: "ddd d MMM   ", date: "d MMM   " }[settings.values.clock] || "") + (settings.values.seconds ? "HH:mm:ss" : "HH:mm")) }
        Rectangle {  // the timer: shows up while it runs, rings while it is up
            id: timer
            objectName: "timerLeft"
            anchors.verticalCenter: parent.verticalCenter
            visible: width > 0.5
            width: clock.counting || planner.ringing ? count.implicitWidth + 14 : 0
            height: 20; radius: 10; clip: true
            readonly property color tint: theme.colors.accent  // the theme's colours come as text: made a colour here, or it draws black
            color: Qt.rgba(tint.r, tint.g, tint.b, planner.ringing ? 0.9 : 0.22)
            Behavior on width { NumberAnimation { duration: 240; easing.type: Easing.OutCubic } }
            SequentialAnimation on opacity {
                running: planner.ringing; loops: Animation.Infinite
                onRunningChanged: if (!running) timer.opacity = 1
                NumberAnimation { to: 0.35; duration: 420; easing.type: Easing.InOutSine }
                NumberAnimation { to: 1; duration: 420; easing.type: Easing.InOutSine }
            }
            Label {
                id: count
                anchors.centerIn: parent
                font.pixelSize: 12
                color: planner.ringing ? theme.colors.base : theme.colors.accent
                text: planner.ringing ? "00:00" : clock.span(Math.ceil(clock.remaining - 0.02))
            }
        }
    }
    MouseArea {
        anchors.fill: parent
        cursorShape: Qt.PointingHandCursor
        onClicked: {
            if (planner.ringing) { planner.silence(); return }  // a click on the ringing clock quiets it
            const p = clock.mapToGlobal(0, 0)
            module.open("show", p.x, p.y, clock.width, clock.height)
        }
    }
}
