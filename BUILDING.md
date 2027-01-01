# Building

The build translates your ROMs to C, then compiles the result. It runs on Linux and makes both the Linux and the Windows version.

## What you need

- All nine ROM sets in one folder: `imgfight.zip`, `nspirit.zip`, `bchopper.zip`, `loht.zip`, `xmultipl.zip` (the merged set), `dbreed.zip`, `hharry.zip`, `airduel.zip` (the merged set) and `inthunt.zip` (see [ROMS.md](ROMS.md))
- Python 3.11 or newer, and curl
- Podman or Docker: the compilers run in a container, described in [Containerfile](Containerfile)
- About 3 GB of free disk space

## Build

```sh
git clone https://github.com/jnoundu89/irem-arcade-collection-recomp.git
cd irem-arcade-collection-recomp
./build.sh ~/roms            # Linux
./build.sh ~/roms windows    # Windows
./build.sh ~/roms all        # both
```

The result is in `dist/linux` and `dist/windows`.

The first build creates the container image and downloads two files, both checked by their SHA-256:

- the Atkinson Hyperlegible font;
- MAME's `irem_cpu.cpp`, for the 256-byte table that decodes In the Hunt's sound program. It's used for the translation only and isn't part of the game.

## Don't share what the build makes from your ROMs

The folders named `build/` hold C code translated from your ROMs. They're ignored by git. Never commit them or attach them to an issue.

## What's where

| Folder | Contents |
|---|---|
| `arcrecomp/` | The translator, from the arcade program to C |
| `cartes/irem-m72/` | The M72 board, its i8751 microcontroller, the shared processor runtime and the YM2151 sound chip |
| `cartes/irem-m92/` | The M92 board (In the Hunt) |
| `frontal/` | Window, menu, controls, saves and everything else around the games |
| `jeux/imgfight/`, `jeux/nspirit/`, `jeux/bchopper/`, `jeux/loht/`, `jeux/xmultiplm72/`, `jeux/dbreed/`, `jeux/hharry/`, `jeux/airduelm72/`, `jeux/inthunt/` | What is specific to each game: names, ROM list, settings |
| `collections/irem-collection/` | The nine games put together |

Comments and names are in French.
