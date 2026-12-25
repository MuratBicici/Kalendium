import QtQuick
import Ium

// Kalendium: the clock with a timer and a stopwatch on the left, the months and the notes of the chosen day on the right.
Item {
    id: root
    readonly property var t: i18n.t
    readonly property var c: theme.colors
    readonly property var locale: Qt.locale(i18n.language)
    property bool fromBottom: false
    property string panel: ""                 // "" or "settings"
    readonly property int weekStart: settings.values.week_start === "sunday" ? 0 : 1
    function weekend(column) { return (column + weekStart) % 7 % 6 === 0 }  // Saturday is 6, Sunday 0
    property bool active: false
    property real shown: 0
    property real arrival: 0
    property date now: new Date()
    property date today: new Date()
    property string chosen: key(new Date())
    readonly property date chosenDay: new Date(chosen + "T12:00:00")
    property bool onStopwatch: false

    function key(d) { return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0") }
    function faded(hex, a) { const q = Qt.color(hex); return Qt.rgba(q.r, q.g, q.b, a) }
    function two(n) { return String(Math.floor(n)).padStart(2, "0") }
    function span(s) { s = Math.max(0, s); const h = Math.floor(s / 3600); return (h ? h + ":" : "") + two(s / 60 % 60) + ":" + two(s % 60) }
    function fill(text, name, value) { return text.replace("{" + name + "}", value) }
    function away(day) {  // how far from today
        const n = Math.round((day - new Date(key(today) + "T12:00:00")) / 86400000)
        return n === 0 ? t.day_today : n === 1 ? t.day_tomorrow : n === -1 ? t.day_yesterday : fill(n > 0 ? t.days_ahead : t.days_ago, "n", Math.abs(n))
    }
    // The list of months: 0 is January 1970
    function monthIndex(d) { return (d.getFullYear() - 1970) * 12 + d.getMonth() }
    function tick() { now = new Date(); if (key(now) !== key(today)) today = now }
    function goToday() { chosen = key(today); months.currentIndex = monthIndex(today) }
    function choose(d) { chosen = key(d); months.currentIndex = monthIndex(d) }
    function step(days) { const d = new Date(chosenDay); d.setDate(d.getDate() + days); choose(d) }
    function late(i) { const k = Math.max(0, Math.min(1, (arrival - i * 0.07) / 0.6)); return Math.pow(1 - k, 4) }

    // --- called by the window ---
    function prepare() {
        closing.stop(); shown = 0; arrival = 0; panel = ""; active = true; tick()
        chosen = key(today); entry.clear()
        months.highlightMoveDuration = 0; months.currentIndex = monthIndex(today); months.positionViewAtIndex(months.currentIndex, ListView.Beginning); months.highlightMoveDuration = 460
        if (planner.stopwatch.started && !planner.timer.ends) onStopwatch = true
        else if (planner.timer.ends) onStopwatch = false
        forceActiveFocus(); opening.restart()
    }
    function dismiss() { if (!active) return; active = false; opening.stop(); closing.restart() }
    function focusLost() { if (active && shown > 0.9) dismiss() }

    ParallelAnimation {
        id: opening
        NumberAnimation { target: root; property: "shown"; to: 1; duration: 480; easing.type: Easing.OutQuint }
        NumberAnimation { target: root; property: "arrival"; from: 0; to: 1; duration: 850 }
    }
    SequentialAnimation {
        id: closing
        NumberAnimation { target: root; property: "shown"; to: 0; duration: 230; easing.type: Easing.InCubic }
        ScriptAction { script: kalendium.closed() }
    }
    Timer { interval: 250; repeat: true; running: root.active; onTriggered: root.tick() }

    // A line drawing from a path, as SVG: sharp at every scale
    component Glyph: Crisp {
        property string path
        property color ink: root.c.text
        size: 16
        source: !path ? "" : "data:image/svg+xml;utf8," + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="' + path
            + '" fill="none" stroke="' + String(Qt.rgba(ink.r, ink.g, ink.b, 1)) + '" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>')
    }
    component Button: Rectangle {
        id: button
        property string path: ""
        property string icon: ""              // one of the engine's, as in every other module
        property string text: ""
        property bool strong: false
        property color plain: root.c.surface
        signal pressed()
        width: text ? label.implicitWidth + 28 : height; height: 38; radius: mouse.containsMouse ? 12 : height / 2
        opacity: enabled ? 1 : 0.4
        color: strong ? (mouse.containsMouse ? root.c.accent2 : root.c.accent) : (mouse.containsMouse ? root.c.border : plain)
        scale: mouse.pressed ? 0.94 : 1
        Behavior on radius { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
        Behavior on color { ColorAnimation { duration: 160 } }
        Behavior on scale { NumberAnimation { duration: 200; easing.type: Easing.OutBack } }
        Label { id: label; anchors.centerIn: parent; visible: !button.path && !button.icon; text: button.text; font.pixelSize: 13; color: button.strong ? root.c.base : root.c.text }
        Glyph { anchors.centerIn: parent; visible: button.path !== ""; path: button.path; ink: button.strong ? root.c.base : root.c.text }
        Icon { id: sign; anchors { centerIn: parent; alignWhenCentered: false } visible: name !== ""; name: button.icon; size: 18; color: button.strong ? root.c.base : root.c.text }
        MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { root.forceActiveFocus(); button.pressed() } onContainsMouseChanged: if (button.icon) sign.turn(containsMouse) }
    }
    readonly property var paths: ({
        previous: "M14.5 5 L8 12 L14.5 19", next: "M9.5 5 L16 12 L9.5 19", plus: "M12 5 V19 M5 12 H19", close: "M7 7 L17 17 M17 7 L7 17",
        reset: "M5.5 13 A7 7 0 1 0 7.5 7 M5 4.5 V9 H9.5"
    })

    MouseArea { anchors.fill: parent; onClicked: root.dismiss() }
    Rectangle {
        id: card
        objectName: "card"
        x: 10; width: parent.width - 20; height: parent.height - 12
        y: root.fromBottom ? 4 + (1 - root.shown) * 46 : 8 - (1 - root.shown) * 46
        opacity: Math.min(1, root.shown * 1.3); scale: 0.94 + 0.06 * root.shown
        transformOrigin: root.fromBottom ? Item.Bottom : Item.Top
        radius: 30; color: root.c.base; border { width: 1; color: root.c.border }
        MouseArea { anchors.fill: parent; onClicked: root.forceActiveFocus() }

        // ================= left: the clock, the timer and the stopwatch =================
        Rectangle {
            id: side
            x: 14; y: 14; width: 284; height: parent.height - 28; radius: 22
            transform: Translate { x: -root.late(0) * 13 }  // not past the card's edge
            opacity: 1 - root.late(0)
            gradient: Gradient {
                GradientStop { position: 0; color: Qt.tint(root.c.surface, root.faded(root.c.accent, 0.20)) }
                GradientStop { position: 0.55; color: root.c.surface }
            }
            Text {
                anchors { right: parent.right; rightMargin: 14; top: parent.top; topMargin: 8 }
                text: "日月火水木金土".charAt(root.now.getDay()); color: root.faded(root.c.accent, 0.30)  // beside the clock, not under it
                font { family: "Yu Gothic UI"; pixelSize: 54; weight: Font.Bold }
            }
            Label { id: clock; objectName: "clock"; x: 20; y: 12; text: Qt.formatTime(root.now, "HH:mm"); font { pixelSize: 62; weight: Font.Bold } }
            Label { anchors { left: clock.right; leftMargin: 6; baseline: clock.baseline } text: Qt.formatTime(root.now, "ss"); font.pixelSize: 20; color: root.c.accent }
            Label { x: 22; y: 88; dim: true; font.pixelSize: 14; text: root.now.toLocaleDateString(root.locale, "d MMMM yyyy, dddd") }

            Rectangle {  // the two tabs
                id: tabs
                x: 16; y: 124; width: parent.width - 32; height: 38; radius: 19; color: root.c.base
                Rectangle {
                    x: 3 + (root.onStopwatch ? width : 0); y: 3; width: (parent.width - 6) / 2; height: 32; radius: 16; color: root.c.accent
                    Behavior on x { NumberAnimation { duration: 320; easing.type: Easing.OutCubic } }
                }
                Repeater {
                    model: [root.t.timer, root.t.stopwatch]
                    Item {
                        required property int index
                        required property string modelData
                        objectName: "tab" + index
                        x: 3 + index * width; width: (tabs.width - 6) / 2; height: 38
                        Label {
                            anchors.centerIn: parent; text: parent.modelData; font.pixelSize: 13
                            color: (parent.index === 1) === root.onStopwatch ? root.c.base : root.c.muted
                            Behavior on color { ColorAnimation { duration: 200 } }
                        }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: root.onStopwatch = parent.index === 1 }
                    }
                }
            }

            Item {  // --- the timer ---
                id: timer
                objectName: "timer"
                anchors { top: tabs.bottom; topMargin: 14; left: parent.left; right: parent.right; bottom: parent.bottom; bottomMargin: 16 }
                opacity: root.onStopwatch ? 0 : 1; visible: opacity > 0
                transform: Translate { x: (1 - timer.opacity) * -30 }
                Behavior on opacity { NumberAnimation { duration: 240; easing.type: Easing.OutCubic } }
                readonly property var s: planner.timer
                readonly property bool running: !!s.ends
                property real remaining: s.left
                property real part: 1
                property real wanted: 1
                function measure() { remaining = running ? Math.max(0, s.ends - Date.now() / 1000) : s.left; wanted = s.total ? remaining / s.total : 0 }
                onSChanged: measure()
                Component.onCompleted: measure()
                FrameAnimation {
                    running: root.active && timer.visible && (timer.running || Math.abs(timer.part - timer.wanted) > 0.0005)
                    onTriggered: { timer.measure(); timer.part += (timer.wanted - timer.part) * (1 - Math.exp(-10 * Math.min(frameTime, 0.05))) }
                }
                Item {
                    id: ring
                    anchors.horizontalCenter: parent.horizontalCenter
                    width: 176; height: 176
                    Canvas {  // drawn at the screen's real pixels, then scaled down: sharp on HiDPI
                        id: canvas
                        readonly property real sharp: Screen.devicePixelRatio
                        readonly property real part: Math.round(timer.part * 1400) / 1400  // not drawn again for less than half a pixel
                        readonly property var colors: root.c
                        width: ring.width * sharp; height: ring.height * sharp
                        scale: 1 / sharp; transformOrigin: Item.TopLeft
                        onPartChanged: requestPaint()
                        onColorsChanged: requestPaint()
                        onSharpChanged: requestPaint()
                        onPaint: {
                            const g = getContext("2d"), m = ring.width / 2, r = m - 8, top = -Math.PI / 2
                            g.reset(); g.scale(sharp, sharp); g.lineWidth = 10; g.lineCap = "round"
                            g.strokeStyle = root.c.hover; g.beginPath(); g.arc(m, m, r, 0, 2 * Math.PI); g.stroke()
                            if (part > 0.001) {
                                const shade = g.createLinearGradient(0, 0, ring.width, ring.height); shade.addColorStop(0, root.c.accent); shade.addColorStop(1, root.c.accent2)
                                g.strokeStyle = shade; g.beginPath(); g.arc(m, m, r, top, top + 2 * Math.PI * Math.min(0.9999, part)); g.stroke()
                            }
                        }
                    }
                    Label {
                        objectName: "timeLeft"
                        anchors.centerIn: parent; text: root.span(Math.ceil(timer.remaining - 0.02))
                        font { pixelSize: text.length > 5 ? 32 : 40; weight: Font.Bold }
                    }
                    Label {
                        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 38 } dim: true; font.pixelSize: 11
                        text: timer.running ? root.fill(root.t.ends_at, "time", Qt.formatTime(new Date(timer.s.ends * 1000), "HH:mm")) : root.t.use_wheel
                    }
                    MouseArea {
                        anchors.fill: parent; enabled: !timer.running
                        onWheel: e => planner.setTimer(Math.round(timer.s.total / 60 + (e.angleDelta.y > 0 ? 1 : -1)) * 60)
                    }
                }
                Row {
                    anchors { top: ring.bottom; topMargin: 14; horizontalCenter: parent.horizontalCenter }
                    spacing: 6
                    Repeater {
                        model: [5, 10, 25, 45, 60]
                        Rectangle {
                            id: preset
                            required property int modelData
                            objectName: "preset" + modelData
                            readonly property bool picked: timer.s.total === modelData * 60
                            width: 45; height: 32; radius: presetMouse.containsMouse ? 10 : 16
                            color: picked ? root.faded(root.c.accent, 0.28) : presetMouse.containsMouse ? root.c.hover : root.faded(root.c.base, 0.55)
                            Behavior on radius { NumberAnimation { duration: 180 } }
                            Label { anchors.centerIn: parent; text: root.fill(root.t.minutes_short, "n", preset.modelData); font.pixelSize: 12; color: preset.picked ? root.c.accent : root.c.text }
                            MouseArea { id: presetMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: planner.setTimer(preset.modelData * 60) }
                        }
                    }
                }
                Row {
                    anchors { bottom: parent.bottom; horizontalCenter: parent.horizontalCenter }
                    spacing: 10
                    Button {
                        objectName: "timerStart"; height: 46; width: 150; strong: true; onPressed: planner.toggleTimer()
                        text: timer.running ? root.t.pause : timer.s.left < timer.s.total ? root.t.resume : root.t.start
                    }
                    Button { height: 46; plain: root.c.hover; path: root.paths.reset; enabled: timer.running || timer.s.left < timer.s.total; onPressed: planner.resetTimer() }
                }
            }

            Item {  // --- the stopwatch ---
                id: watch
                objectName: "stopwatch"
                anchors.fill: timer
                opacity: root.onStopwatch ? 1 : 0; visible: opacity > 0
                transform: Translate { x: (1 - watch.opacity) * 30 }
                Behavior on opacity { NumberAnimation { duration: 240; easing.type: Easing.OutCubic } }
                readonly property var k: planner.stopwatch
                readonly property bool running: !!k.started
                property real elapsed: 0
                function measure() { elapsed = k.gathered + (running ? Date.now() / 1000 - k.started : 0) }
                onKChanged: measure()
                Component.onCompleted: measure()
                FrameAnimation { running: root.active && watch.visible && watch.running; onTriggered: watch.measure() }
                Row {
                    id: big
                    anchors.horizontalCenter: parent.horizontalCenter; y: 14
                    Label { id: bigTime; text: root.span(watch.elapsed); font { pixelSize: 52; weight: Font.Bold } }
                    Label { anchors.baseline: bigTime.baseline; width: 34; text: "." + root.two(watch.elapsed * 100 % 100); font.pixelSize: 22; color: root.c.accent }
                }
                Edges { flick: laps; ground: root.c.surface; depth: 24 }
                ListView {
                    id: laps
                    anchors { top: big.bottom; topMargin: 8; bottom: watchButtons.top; bottomMargin: 12; left: parent.left; right: parent.right; leftMargin: 22; rightMargin: 22 }
                    clip: true; model: watch.k.laps; boundsBehavior: Flickable.StopAtBounds
                    delegate: Item {
                        required property int index
                        required property var modelData
                        readonly property var laps: watch.k.laps
                        readonly property real gap: modelData - (laps[index + 1] || 0)
                        width: ListView.view.width; height: 30
                        Label { anchors.verticalCenter: parent.verticalCenter; dim: true; font.pixelSize: 13; text: root.fill(root.t.lap_n, "n", parent.laps.length - parent.index) }
                        Label { anchors { right: parent.right; verticalCenter: parent.verticalCenter } text: root.span(parent.gap) + "." + root.two(parent.gap * 100 % 100); font.pixelSize: 13 }
                    }
                    Label { anchors.centerIn: parent; visible: watch.k.laps.length === 0; dim: true; text: root.t.laps_here }
                }
                Row {
                    id: watchButtons
                    anchors { bottom: parent.bottom; horizontalCenter: parent.horizontalCenter }
                    spacing: 10
                    Button {
                        objectName: "watchStart"; height: 46; width: 130; strong: true; onPressed: planner.toggleStopwatch()
                        text: watch.running ? root.t.pause : watch.elapsed > 0 ? root.t.resume : root.t.start
                    }
                    Button {
                        objectName: "watchLap"; height: 46; width: 92; plain: root.c.hover; onPressed: planner.lapOrReset()
                        text: watch.running ? root.t.lap : root.t.reset; enabled: watch.running || watch.elapsed > 0
                    }
                }
            }
        }

        // ================= right: the month and the notes =================
        Item {
            id: page
            anchors { left: side.right; leftMargin: 22; right: parent.right; rightMargin: 22; top: parent.top; topMargin: 18; bottom: parent.bottom; bottomMargin: 18 }
            transform: Translate { x: root.late(1) * 21 }
            opacity: 1 - root.late(1)
            readonly property date month: new Date(1970 + Math.floor(months.currentIndex / 12), months.currentIndex % 12, 1)

            Item {
                anchors.fill: parent
                opacity: root.panel ? 0 : 1; visible: opacity > 0
                Behavior on opacity { NumberAnimation { duration: 160 } }
                Label {
                    objectName: "monthName"
                    x: 8; height: 38; verticalAlignment: Text.AlignVCenter; textFormat: Text.StyledText; font { pixelSize: 23; weight: Font.Bold }
                    text: page.month.toLocaleDateString(root.locale, "MMMM") + " <font color='" + root.c.accent + "'>" + page.month.getFullYear() + "</font>"
                }
                Row {
                    anchors.right: parent.right; spacing: 6
                    Button { text: root.t.today; visible: months.currentIndex !== root.monthIndex(root.today) || root.chosen !== root.key(root.today); onPressed: root.goToday() }
                    Button { objectName: "previousMonth"; path: root.paths.previous; onPressed: months.decrementCurrentIndex() }
                    Button { objectName: "nextMonth"; path: root.paths.next; onPressed: months.incrementCurrentIndex() }
                    Button { objectName: "settingsButton"; icon: "settings"; onPressed: root.panel = "settings" }
                }
                Row {
                    id: dayNames
                    y: 46; width: parent.width
                    Repeater {
                        model: 7
                        Label {
                            required property int index
                            width: page.width / 7; horizontalAlignment: Text.AlignHCenter; font.pixelSize: 12
                            text: root.locale.dayName((index + root.weekStart) % 7, Locale.ShortFormat); color: root.weekend(index) ? root.c.accent2 : root.c.muted
                        }
                    }
                }
                ListView {
                    id: months
                    objectName: "months"
                    anchors { top: dayNames.bottom; topMargin: 4 }
                    width: parent.width; height: 264; clip: true
                    orientation: ListView.Vertical; interactive: false; cacheBuffer: 0
                    model: 200 * 12
                    highlightRangeMode: ListView.StrictlyEnforceRange; preferredHighlightBegin: 0; preferredHighlightEnd: height
                    highlightMoveDuration: 460
                    property real wheel: 0
                    MouseArea {
                        anchors.fill: parent; acceptedButtons: Qt.NoButton
                        onWheel: e => {
                            months.wheel += e.angleDelta.y
                            if (Math.abs(months.wheel) >= 120) { if (months.wheel > 0) months.decrementCurrentIndex(); else months.incrementCurrentIndex(); months.wheel = 0 }
                        }
                    }
                    delegate: Grid {
                        id: month
                        required property int index
                        readonly property int year: 1970 + Math.floor(index / 12)
                        readonly property int number: index % 12
                        readonly property int blank: (new Date(year, number, 1).getDay() + 7 - root.weekStart) % 7
                        width: months.width; height: months.height; columns: 7
                        opacity: Math.max(0, 1 - Math.abs(y - months.contentY) / (height * 0.8))
                        Repeater {
                            model: 42
                            Item {
                                id: day
                                required property int index
                                readonly property date date: new Date(month.year, month.number, index - month.blank + 1, 12)
                                readonly property string k: root.key(date)
                                readonly property bool inside: date.getMonth() === month.number
                                readonly property bool isToday: k === root.key(root.today)
                                readonly property bool picked: k === root.chosen && inside
                                readonly property int noted: (planner.notes[k] || []).length
                                objectName: inside ? "day " + k : ""
                                width: month.width / 7; height: month.height / 6
                                Rectangle {
                                    anchors.centerIn: parent
                                    width: day.picked || dayMouse.containsMouse || day.isToday ? 42 : 30; height: width === 42 ? 40 : width - 2
                                    radius: day.picked && !day.isToday ? 14 : height / 2
                                    color: day.isToday && day.inside ? root.c.accent : day.picked ? root.faded(root.c.accent, 0.22) : dayMouse.containsMouse ? root.c.surface : "transparent"
                                    border { width: day.picked ? 2 : 0; color: day.isToday ? root.c.text : root.c.accent }
                                    Behavior on width { NumberAnimation { duration: 200; easing.type: Easing.OutBack } }
                                    Behavior on radius { NumberAnimation { duration: 200 } }
                                }
                                Label {
                                    anchors.centerIn: parent; text: day.date.getDate(); font.pixelSize: 15; opacity: day.inside ? 1 : 0.28
                                    color: day.isToday && day.inside ? root.c.base : root.weekend(day.index) ? root.c.accent2 : root.c.text
                                }
                                Row {
                                    anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 6 }
                                    spacing: 3; visible: day.inside
                                    Repeater { model: Math.min(3, day.noted); Rectangle { width: 4; height: 4; radius: 2; color: day.isToday ? root.c.base : root.c.accent } }
                                }
                                MouseArea {
                                    id: dayMouse
                                    anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                    onClicked: { root.forceActiveFocus(); root.choose(day.date) }
                                    onDoubleClicked: entry.forceActiveFocus()
                                }
                            }
                        }
                    }
                }

                Rectangle {  // --- the notes of the chosen day ---
                    id: notes
                    objectName: "notes"
                    anchors { top: months.bottom; topMargin: 10; left: parent.left; right: parent.right; bottom: parent.bottom }
                    radius: 20; color: root.c.surface
                    readonly property var list: planner.notes[root.chosen] || []
                    Label { id: notesTitle; x: 18; y: 11; text: root.chosenDay.toLocaleDateString(root.locale, "d MMMM dddd"); font.pixelSize: 13; color: root.c.accent }
                    Label { objectName: "away"; anchors { left: notesTitle.right; leftMargin: 6; baseline: notesTitle.baseline } dim: true; font.pixelSize: 13; text: "· " + root.away(root.chosenDay) }
                    Label { anchors { right: parent.right; rightMargin: 18; baseline: notesTitle.baseline } visible: notes.list.length === 0; dim: true; text: root.t.no_notes }
                    Edges { flick: noteList; ground: root.c.surface; depth: 18 }
                    ListView {
                        id: noteList
                        anchors { top: notesTitle.bottom; topMargin: 5; left: parent.left; right: parent.right; leftMargin: 18; rightMargin: 10; bottom: box.top; bottomMargin: 6 }
                        clip: true; model: notes.list; boundsBehavior: Flickable.StopAtBounds
                        delegate: Item {
                            id: note
                            required property int index
                            required property string modelData
                            objectName: "note"
                            width: ListView.view.width; height: 28
                            HoverHandler { id: noteHover }
                            Rectangle { width: 5; height: 5; radius: 3; color: root.c.accent2; anchors.verticalCenter: parent.verticalCenter }
                            Label { x: 14; width: parent.width - 50; anchors.verticalCenter: parent.verticalCenter; text: note.modelData; font.pixelSize: 13; elide: Text.ElideRight }
                            Glyph {
                                anchors { right: parent.right; rightMargin: 6; verticalCenter: parent.verticalCenter }
                                path: root.paths.close; size: 14; ink: removeMouse.containsMouse ? root.c.accent2 : root.c.muted; opacity: noteHover.hovered ? 1 : 0
                                Behavior on opacity { NumberAnimation { duration: 120 } }
                                MouseArea { id: removeMouse; anchors { fill: parent; margins: -7 } hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: planner.removeNote(root.chosen, note.index) }
                            }
                        }
                    }
                    Rectangle {
                        id: box
                        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 10 }
                        height: 38; radius: 14; color: root.c.base; border { width: entry.activeFocus ? 1.5 : 0; color: root.c.accent }
                        TextInput {
                            id: entry
                            objectName: "noteEntry"
                            anchors { left: parent.left; right: add.left; leftMargin: 14; rightMargin: 8; verticalCenter: parent.verticalCenter }
                            clip: true; color: root.c.text; selectionColor: root.c.accent; selectedTextColor: root.c.base; selectByMouse: true; maximumLength: 200
                            font { family: "Segoe UI Variable"; pixelSize: 14 }
                            function send() { if (text.trim()) { planner.addNote(root.chosen, text); clear() } }
                            onAccepted: send()
                            Keys.onEscapePressed: { if (text) clear(); else root.dismiss() }
                            Label { anchors.verticalCenter: parent.verticalCenter; visible: !entry.text; dim: true; font.pixelSize: 14; font.weight: Font.Normal; text: root.t.add_note }
                        }
                        MouseArea { anchors.fill: parent; z: -1; cursorShape: Qt.IBeamCursor; onClicked: entry.forceActiveFocus() }
                        Button {
                            id: add
                            anchors { right: parent.right; rightMargin: 4; verticalCenter: parent.verticalCenter }
                            height: 30; path: root.paths.plus; strong: entry.text.trim() !== ""; onPressed: entry.send()
                        }
                    }
                }
            }

            // --- settings ---
            SettingsPage {
                id: settingsPage
                objectName: "settingsPage"
                anchors.fill: parent; settingsCorner: 16
                opacity: root.panel ? 1 : 0; visible: opacity > 0
                Behavior on opacity { NumberAnimation { duration: 160 } }
                onBack: { root.panel = ""; root.forceActiveFocus() }
                SettingsGroup {
                    title: root.t.calendar
                    SettingChoice { key: "week_start"; text: root.t.week_start; options: ["monday", "sunday"].map(d => ({ id: d, name: root.t[d] })) }
                    SettingChoice { visible: system.hosted; key: "clock"; text: root.t.bar_clock; options: ["full", "date", "time"].map(k => ({ id: k, name: root.t["clock_" + k] })) }
                    SettingSwitch { visible: system.hosted; key: "seconds"; text: root.t.clock_seconds }
                }
                SettingsGroup {
                    title: root.t.timer_settings
                    SettingSwitch { key: "sound"; text: root.t.timer_sound; hint: root.t.timer_sound_hint }
                    SettingChoice { key: "snooze"; text: root.t.snooze_for; options: [1, 5, 10, 15].map(n => ({ id: n, name: root.t.minutes_n.replace("{n}", n) })) }
                }
            }
        }
    }

    focus: true
    Keys.onEscapePressed: { if (panel) { panel = ""; forceActiveFocus() } else dismiss() }
    Keys.onLeftPressed: step(-1)
    Keys.onRightPressed: step(1)
    Keys.onUpPressed: step(-7)
    Keys.onDownPressed: step(7)
    Keys.onPressed: e => {
        if (e.key === Qt.Key_PageUp) months.decrementCurrentIndex()
        else if (e.key === Qt.Key_PageDown) months.incrementCurrentIndex()
        else if (e.key === Qt.Key_Home) goToday()
        else if (e.key === Qt.Key_Return || e.key === Qt.Key_Enter) entry.forceActiveFocus()
    }
}
