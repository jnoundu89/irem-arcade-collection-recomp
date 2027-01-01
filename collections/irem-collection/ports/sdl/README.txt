Irem Arcade Collection Recompiled
=================================

Image Fight (1988), Ninja Spirit (1988), Battle Chopper (1988), Legend of Hero Tonma (1989), X Multiply
(1989), Dragon Breed (1989), Hammerin' Harry (1990), Air Duel (1990) and In the Hunt (1993) in one program, for Windows,
Linux and Steam Deck.

Each arcade game's original program is translated to C and checked frame by frame against MAME 0.289, sound included.
This is an unofficial fan project. It isn't affiliated with or endorsed by Irem. No game files are included: you need
your own ROMs.

Getting started
---------------
Windows: unzip the folder anywhere you can write to, then run irem-collection.exe. Windows may show "Windows protected
your PC" because the program isn't signed: choose More info, then Run anyway.

Linux: extract the archive, then run ./irem-collection. It uses your system's SDL2 library.

Steam Deck: in Desktop Mode, extract the archive, then add irem-collection to Steam ("Add a Non-Steam Game"). Copy your
ROMs to the Downloads folder, and start the game from Game Mode.

Your ROMs
---------
You need these MAME sets, as ZIP files. One game is enough to play.

  imgfight.zip    Image Fight (World)
  nspirit.zip     Ninja Spirit (World)
  bchopper.zip    Battle Chopper (World)
  loht.zip        Legend of Hero Tonma (World)
  xmultipl.zip    X Multiply (Japan, M72 hardware): the merged set
  dbreed.zip      Dragon Breed (World, M81 hardware)
  hharry.zip      Hammerin' Harry (World, M81 hardware)
  airduel.zip     Air Duel (World, M72 hardware): the merged set
  inthunt.zip     In the Hunt (World)

Copy them next to the program, to a folder called "roms" next to it, or to your Downloads folder. On Linux, the EmuDeck and
RetroDECK arcade folders are searched too. If the program doesn't find them, a screen shows which games are ready: drag your
ZIP files onto the window, or copy them to one of these folders and choose "Search again". The same screen opens when you
choose a dark cabinet, a game without ROMs.

ROMs are recognized by their contents, so a renamed ZIP works. If a ZIP is refused, the screen names the first file that
is missing or different: it's another version of the game, or an incomplete set.

Controls
--------
Keys are read by position, so they work on any keyboard layout. The names below are for QWERTY; the menu shows the names
for your keyboard. The nine games share the same buttons. Everything can be changed in Options, Controls.

                        Keyboard, player 1      Gamepad (Xbox names)
  Move                  arrows or WASD          D-pad or left stick
  Button 1              X or J                  A
  Button 2              C or K                  B
  Button 3              V or L                  X
  Auto-fire             B or M                  RB
  Insert coin           5                       Back
  Start                 1 or Enter              Start

  Menu                  Esc or Tab              LB + RB
  Pause                 P                       Start, during a game
  Rewind (hold)         Backspace               LT
  Fast-forward (hold)   Space                   right stick, right
  Quick save, load      F2, F3                  Back + RB, Back + LB
  Screenshot            F9
  Scaling, full screen  F10, F11
  Service switch        9

                        Button 1    Button 2                      Button 3
  Image Fight           Fire        Pod (launch, recall)
  Ninja Spirit          Attack      Jump (hold to jump higher)    Next weapon
  Battle Chopper        Fire        Missile (fires upward)
  Legend of Hero Tonma  Attack      Jump (hold to jump higher)
  X Multiply            Fire        Fire (second button)
  Dragon Breed          Fire        Get off the dragon, or back on (near the ground)
  Hammerin' Harry       Hammer      Jump
  Air Duel              Fire        Bomb
  In the Hunt           Torpedo     Missile and depth charge

To start a game: insert a coin, then press Start. Player 2 uses the numeric keypad or a second gamepad. In Legend of Hero
Tonma, Air Duel and In the Hunt, two players play together.

The arcade screens of Image Fight and Air Duel are vertical, and so are the games: they're shown upright, with bars on
the sides. Options, Video changes the rotation.

The menu
--------
  Saves       9 slots and the quick save. When you quit during a game, it's kept, and you can continue it next time.
  Training    starting stage, infinite lives, and more depending on the game (invincibility, for Image Fight the loop and
              the ship's speed, for In the Hunt the weapons).
  Options     the essentials: video, sound, speed, language. Then Controls, and Advanced for the rest, with the arcade
              board's own settings (lives, difficulty...).
  Extras      Jukebox, Achievements and Statistics; Arcade mode with a set number of credits
              and Second loop (Image Fight).
  Quit        close the program, restart the board, or change game. The current game is kept.

The collection opens on a row of arcade cabinets, one per game: left and right to move, A to play. Each cabinet plays its
own demo. The demos are prepared from your ROMs the first time, in less than a minute.

A game changed by training, rewinding, a loaded save or an instant power-up keeps its scores apart.

Speed and slowdown
------------------
In the Hunt runs at 60 frames per second, the other games at 55. There's nothing to set: the game picks the best refresh
rate your screen offers. On a screen that only does 60 Hz, one frame in 11 is shown twice in the games at 55.

The arcade board slows down when the screen is busy, and so does this program. To turn that off, in every
game but In the Hunt: Options, Timing, "No slowdowns". The speed can also be set from 25% to 400%.

Where your files are
--------------------
              Windows                                 Linux and Steam Deck
  Settings    %APPDATA%\ArcRecomp-irem-collection     ~/.config/arcrecomp-irem-collection
  Saves       %APPDATA%\ArcRecomp-imgfight            ~/.local/share/arcrecomp-imgfight
              %APPDATA%\ArcRecomp-nspirit             ~/.local/share/arcrecomp-nspirit
              %APPDATA%\ArcRecomp-bchopper            ~/.local/share/arcrecomp-bchopper
              %APPDATA%\ArcRecomp-loht                ~/.local/share/arcrecomp-loht
              %APPDATA%\ArcRecomp-xmultiplm72         ~/.local/share/arcrecomp-xmultiplm72
              %APPDATA%\ArcRecomp-dbreed              ~/.local/share/arcrecomp-dbreed
              %APPDATA%\ArcRecomp-hharry              ~/.local/share/arcrecomp-hharry
              %APPDATA%\ArcRecomp-airduelm72          ~/.local/share/arcrecomp-airduelm72
              %APPDATA%\ArcRecomp-inthunt             ~/.local/share/arcrecomp-inthunt

Saves, scores, achievements and screenshots are in the Saves folders. Saved games work on every system.

Options
-------
  --fenetre, --plein-ecran    start in a window, or full screen
  --jeu imgfight              open a game directly (imgfight, nspirit, bchopper, loht, xmultiplm72, dbreed, hharry,
                              airduelm72 or inthunt)
  --roms PATH                 use this ZIP file or folder

Licenses
--------
ArcRecomp: (c) 2026 Mudora, GPL-3.0. SDL2: zlib. Atkinson Hyperlegible font: SIL Open Font License 1.1, Braille Institute of America.
The full texts are next to this file. Image Fight, Ninja Spirit, Battle Chopper, Legend of Hero Tonma, X Multiply,
Dragon Breed, Hammerin' Harry, Air Duel and In the Hunt are the property of Irem.
