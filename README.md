# Kalendium

Months, notes for each day, a timer and a stopwatch. Part of the ium family; runs on its own or inside Corium.

- The clock, with the timer and the stopwatch under it. The timer is set with the wheel or the ready buttons (5 to 60 minutes).
- When the timer is up, Windows' alarm sounds for up to 30 seconds and a small card at the top of the screen offers five more minutes.
  It does not take the focus. If the computer was asleep or off at that moment, the card says so and nothing sounds.
- The timer and the stopwatch go on when the program starts again.
- The months scroll with the wheel. Dots under a day show its notes; click a day to read them and add more. Next to it stands how far away the day is.
- Keys: arrows move the chosen day, Page Up / Page Down the month, Home goes to today, Enter writes a note, Esc closes.

Open it from its tray icon, with Ctrl+Alt+K, or with `kalendium --show` (`--here` opens it at the pointer).

At the very first start the notes of the calendar it replaces (the author's own YASB gallery, `~/.config/yasb/galeri/notlar.json`)
are copied once, if that file is there. That file is only read.

## Installing it

Windows 10 (1809) or later, 64-bit. Download `Kalendium-<version>-setup.exe` from the latest release and open it; no administrator rights are needed.
The files are not signed, so Windows may say that it does not know the publisher. The portable zip runs from any folder and keeps its data there.

## Settings and updates

The first day of the week, what the clock on the bar shows, the timer's sound and its extra minutes. Alone, the settings also hold the shortcut, the language, the look of
the ium family (dark or light, the wallpaper's colours or your own) and the updates; inside Corium those last two are in Corium's settings.

An installed Kalendium looks once a day on GitHub for a new version and changes over while its window is closed. The settings can turn that into a question, or off.
It is a plain download: nothing about you or your computer is sent. Run from source, it looks for nothing.

## Development

    py -3.12 -m venv .venv
    .venv\Scripts\pip install -e ..\iumkit -e .[dev]
    .venv\Scripts\python -m kalendium --show
    .venv\Scripts\python -m pytest -q
    .venv\Scripts\pyinstaller --noconfirm packaging\kalendium.spec

MIT licence. See THIRD_PARTY.md for the software in the released files.
