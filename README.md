# Irem Arcade Collection Recompiled

Native Windows, Linux and Steam Deck versions of four Irem arcade games from 1988 and 1989, in one program:

- **Image Fight** (1988)
- **Ninja Spirit** (1988)
- **Battle Chopper** (1988)
- **Legend of Hero Tonma** (1989)

All four run on the same arcade board, the Irem M72 with its i8751 microcontroller. Each game's original arcade program is translated to C ahead of time, then compiled. It isn't an emulator running a ROM's code, and it isn't a remake: the game logic is the arcade board's own, slowdown included.

**You need your own ROMs.** This project contains no game files. It's an unofficial fan project, not affiliated with or endorsed by Irem.

![The game selection screen: four arcade cabinets](docs/screenshots/1-cabinets.png)

| Image Fight | Ninja Spirit |
|---|---|
| ![Stage 1 of Image Fight](docs/screenshots/2-image-fight.png) | ![Stage 1 of Ninja Spirit](docs/screenshots/3-ninja-spirit.png) |

| Battle Chopper | Legend of Hero Tonma |
|---|---|
| ![Stage 1 of Battle Chopper](docs/screenshots/4-battle-chopper.png) | ![Stage 1 of Legend of Hero Tonma](docs/screenshots/5-legend-of-hero-tonma.png) |

## Download and play

1. Download the latest version from [Releases](../../releases/latest).
2. Start the game (see your system below).
3. If it doesn't find your ROMs by itself, a screen shows which games are ready. Drag your ROM ZIP files onto it, then choose **Play**.
4. Pick a game from the row of arcade cabinets: left and right to move, A or Enter to play. A dark cabinet is a game without ROMs: choose it to add them.

The demos shown on the cabinets are prepared from your ROMs the first time. It takes less than a minute.

| System | File | How to start |
|---|---|---|
| Windows 10 or 11, 64-bit | `…-windows-x64.zip` | Unzip it, then run `irem-collection.exe`. If Windows says it protected your PC, choose **More info**, then **Run anyway**: the program isn't signed. |
| Linux, 64-bit | `…-linux-x64.tar.gz` | Extract it, then run `./irem-collection`. It needs SDL2 (`libsdl2-2.0-0` on Debian and Ubuntu, `SDL2` on Fedora, `sdl2` on Arch) and glibc 2.35 or newer. |
| Steam Deck | `…-linux-x64.tar.gz` | In Desktop Mode, extract it and add `irem-collection` to Steam as a non-Steam game. Copy your ROMs to `Downloads`, then play in Game Mode. |

There's no macOS version.

## ROMs

One game is enough to start playing. You need these MAME sets:

| File | Game | Won't work |
|---|---|---|
| `imgfight.zip` | Image Fight (World) | The Japan versions on their own |
| `nspirit.zip` | Ninja Spirit (World) | The Japan version on its own |
| `bchopper.zip` | Battle Chopper (World) | Mr. HELI no Daibouken (Japan) on its own |
| `loht.zip` | Legend of Hero Tonma (World) | The Japan version and the bootlegs on their own |

ROMs are recognized by their contents, so file names don't matter, and merged sets work. [ROMS.md](ROMS.md) lists every file with its CRC32.

The game looks for them:

- next to the program, and in a `roms` folder next to it;
- in your Downloads folder;
- on Linux, in the arcade folders of EmuDeck and RetroDECK.

## Controls

Keys are read by position, so they work on any keyboard layout. The four games share the same buttons, named by position. Everything can be changed in **Options › Controls**.

| | Keyboard | Gamepad (Xbox names) |
|---|---|---|
| Move | Arrows or WASD | D-pad or left stick |
| Button 1 | X or J | A |
| Button 2 | C or K | B |
| Button 3 | V or L | X |
| Auto-fire | B or M | RB |
| Insert coin | 5 | Back |
| Start, pause | 1 or Enter, P | Start |
| Menu | Esc or Tab | LB + RB |
| Rewind (hold) | Backspace | LT |
| Fast-forward (hold) | Space | Right stick, right |
| Quick save, quick load | F2, F3 | Back + RB, Back + LB |
| Screenshot | F9 | |
| Full screen | F11 | |

| Game | Button 1 | Button 2 | Button 3 |
|---|---|---|---|
| Image Fight | Fire | Pod (launch, recall) | |
| Ninja Spirit | Attack | Jump (hold to jump higher) | Next weapon |
| Battle Chopper | Fire | Missile (fires upward) | |
| Legend of Hero Tonma | Attack | Jump (hold to jump higher) | |

To start a game, insert a coin, then press Start. Player 2 uses the numeric keypad or a second gamepad. In Legend of Hero Tonma, two players play together.

Image Fight's arcade screen is vertical, and so is the game: it's shown upright, with bars on the sides. **Options › Video** changes the rotation.

## Features

In all four games:

- Saves: 9 slots, a quick save, and a game kept when you quit
- Rewind, a return to a marked point, speed from 25% to 400%
- The arcade board's own high score table, kept between sessions
- The arcade board's settings: lives, difficulty, continues…
- Two players, remappable controls, screen filters, English and French menus
- Refresh rate chosen by the game: the board runs at 55 frames per second, and the game asks your screen for it when it can

The extras are not the same in every game yet:

| | Image Fight | Ninja Spirit | Battle Chopper | Legend of Hero Tonma |
|---|:---:|:---:|:---:|:---:|
| Training (start at any stage, infinite lives) | ✓ | ✓ | | |
| Achievements and statistics | ✓ | ✓ | | |
| Jukebox | ✓ | ✓ | | |
| Arcade mode with set credits, second loop | ✓ | | | |
| Instant speed-up (F4, Back + Y) | ✓ | | | |
| No slowdowns | | ✓ | ✓ | ✓ |

A game changed by training, rewinding, a loaded save or an instant power-up keeps its scores apart.

## Troubleshooting

| Problem | What to do |
|---|---|
| A ZIP is refused | The screen names the first file that is missing or different. It's usually another version of the game. Compare it with [ROMS.md](ROMS.md). |
| The game doesn't start on Linux | Run it from a terminal to see the message. The usual cause is that SDL2 isn't installed. |
| One frame in 11 is shown twice | The board runs at 55 frames per second. A screen that only does 60 Hz can't show that evenly. |
| I want to start over with default settings | Delete `%APPDATA%\ArcRecomp-irem-collection` on Windows, or `~/.config/arcrecomp-irem-collection` on Linux. Your saves are kept elsewhere. |

Found a bug? [Open an issue](../../issues) with the game, your system, what happened, and the text shown in the terminal if there is any. Please don't attach ROMs.

## How accurate is it?

Each game is compared with MAME 0.289 on recorded play sessions, frame by frame: memory, picture and sound. They include a full playthrough of each of the four games. All of them match, except for one sound sample in Battle Chopper, 1652 instead of 1649, two samples after a write to the board's sound DAC.

The microcontroller and the Z80 sound processor run on our own interpreters, checked against MAME's instruction by instruction. If a game ever reaches main-processor code that wasn't translated, a small built-in interpreter runs it, checked the same way.

## Building it yourself

See [BUILDING.md](BUILDING.md). You need your own ROMs for that too: the C code of the games is made from them and is never part of this repository.

## How AI was used

Most of the code and documentation was written with AI (Claude, by Anthropic), under the maintainer's direction. The comparison with MAME described above is what the results are judged by.

Comments and names in the source code are in French.

## Credits

- [arcade-decomp](https://github.com/cheviman/arcade-decomp) by Sebastian Toyos, which the translator is built on
- [MAME](https://www.mamedev.org/), the reference for every comparison, and the source of parts of the translator
- [PixelLab](https://www.pixellab.ai/), which the arcade cabinets of the game selection screen were generated with
- [SDL](https://www.libsdl.org/), and the [Atkinson Hyperlegible](https://www.brailleinstitute.org/freefont/) font by the Braille Institute

Legend of Hero Tonma also has its own recompiled port, [LOHT-Recomp](https://github.com/Syncr0ndi/LOHT-Recomp) by Syncr0ndi. This collection is a separate work.

[NOTICES.md](NOTICES.md) has the details and licenses. Our [R-Type Collection Recompiled](https://github.com/jnoundu89/rtype-collection-recomp) is made the same way.

## License and legal

The code of this repository is under the [BSD 3-Clause License](LICENSE). That license doesn't cover the games: Image Fight, Ninja Spirit, Battle Chopper and Legend of Hero Tonma, their programs, graphics, music and names are the property of Irem. Please support the official releases.
