import QtQuick
import QtQuick.Window
import Ium

// The timer is up: a small card at the top of the screen, when Nuntium is not there to show one. It does not take the focus.
Window {
    id: notice
    objectName: "notice"
    property string text: ""
    property real shown: 0
    readonly property var c: theme.colors
    signal gone()
    function arrive() { leaving.stop(); arriving.restart() }
    function leave() { arriving.stop(); leaving.restart() }
    flags: Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.WindowDoesNotAcceptFocus
    color: "transparent"
    title: "Kalendium"

    NumberAnimation { id: arriving; target: notice; property: "shown"; to: 1; duration: 620; easing.type: Easing.OutBack; easing.overshoot: 1.1 }
    SequentialAnimation {
        id: leaving
        NumberAnimation { target: notice; property: "shown"; to: 0; duration: 240; easing.type: Easing.InCubic }
        ScriptAction { script: notice.gone() }
    }

    component Button: Rectangle {
        id: button
        property string text
        property bool strong: false
        signal pressed()
        width: label.implicitWidth + 30; height: 40; radius: mouse.containsMouse ? 13 : 20
        color: strong ? (mouse.containsMouse ? notice.c.accent2 : notice.c.accent) : (mouse.containsMouse ? notice.c.hover : notice.c.surface)
        Behavior on radius { NumberAnimation { duration: 200 } }
        Behavior on color { ColorAnimation { duration: 150 } }
        Label { id: label; anchors.centerIn: parent; text: button.text; font.pixelSize: 13; color: button.strong ? notice.c.base : notice.c.text }
        MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: button.pressed() }
    }

    Rectangle {
        objectName: "noticeCard"
        x: 2; width: parent.width - 4; height: 86; radius: 26
        y: 2 - (1 - notice.shown) * 70; opacity: Math.min(1, notice.shown * 1.4)
        color: notice.c.base; border { width: 1; color: notice.c.border }
        Rectangle {
            id: bell
            x: 18; anchors.verticalCenter: parent.verticalCenter; width: 48; height: 48; radius: 24; color: notice.c.accent
            Text { anchors.centerIn: parent; text: "時"; color: notice.c.base; font { family: "Yu Gothic UI"; pixelSize: 23; weight: Font.Bold } }
            SequentialAnimation on scale {
                running: planner.ringing; loops: Animation.Infinite
                NumberAnimation { to: 1.1; duration: 420; easing.type: Easing.InOutSine }
                NumberAnimation { to: 1; duration: 420; easing.type: Easing.InOutSine }
            }
        }
        Label {
            anchors { left: bell.right; leftMargin: 14; right: buttons.left; rightMargin: 10; verticalCenter: parent.verticalCenter }
            wrapMode: Text.WordWrap; maximumLineCount: 2; elide: Text.ElideRight; text: notice.text; font { pixelSize: 15; weight: Font.Bold }
        }
        Row {
            id: buttons
            spacing: 8
            anchors { right: parent.right; rightMargin: 18; verticalCenter: parent.verticalCenter }
            Button { objectName: "snooze"; text: i18n.t.snooze_n.replace("{n}", settings.values.snooze); onPressed: planner.snooze(settings.values.snooze * 60) }
            Button { objectName: "ok"; text: i18n.t.ok; strong: true; onPressed: planner.silence() }
        }
    }
}
