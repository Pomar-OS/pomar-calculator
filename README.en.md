[🇧🇷 Português](README.md) · 🇺🇸 English

# Pomar Calculator

The macOS calculator: Basic, Scientific and Programmer, with the expression on screen, history and conversions.

Part of **[Pomar OS](https://github.com/Pomar-OS/pomar-os)**, which brings the Mac way of working to any computer running Ubuntu 24.04, especially old Macs. Development happens in `pomar-os`; this repository is a copy synced on every release, for anyone who wants to study or reuse just this program. The interface is in Brazilian Portuguese (in Pomar OS this app is called **Calculadora**).

![Calculator](https://raw.githubusercontent.com/Pomar-OS/pomar-os/main/docs/imagens/calculadora.webp)

## What it does

- Basic (⌘1), Scientific (⌘2) and Programmer (⌘3), with the Mac's round keys
- The expression shows while you type and follows operator precedence (2+3×4 = 14); pressing = again repeats
- Scientific: memory, 2nd, degrees or radians, powers, roots, logarithms, trigonometry, x!, EE and Rand
- Programmer: bases 8, 10 and 16, 8- to 64-bit words, clickable bits, AND/OR/XOR/NOR, shifts and ASCII/Unicode
- History in a sidebar (⇧⌘H) and conversions for length, mass, temperature, volume, area, speed, time, data, energy, pressure and angle
- Portuguese number format (1.234,56) and exact arithmetic: 0.1 + 0.2 gives 0.3

## Shortcuts

| Shortcut | What it does |
|---|---|
| ⌘1 / ⌘2 / ⌘3 | Basic / Scientific / Programmer |
| ⇧⌘H | history |
| Esc | clear all (AC) |
| ⌫ | delete the last digit |
| ⌘C / ⌘V | copy the result / paste a number |

## Use

The easiest way is to install the whole of Pomar OS: see the [install guide](https://github.com/Pomar-OS/pomar-os/blob/main/docs/INSTALL.en.md).

To study or run just this program on Ubuntu 24.04 with KDE Plasma 5, the code is in `src/` (with `src/comum/`, the library shared by the apps). Dependencies for each app are listed in step `75-macos.sh` of pomar-os.

The names shown on screen come from the brand package (`src/comum/marca.py`).

## Tests

The `teste_*.py` files run headless (`QT_QPA_PLATFORM=offscreen`) with fake data and services.

## License and authors

GPL-3.0. Created by **Alan Grossi** and **Claude** (Anthropic), 2026.

