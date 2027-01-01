#!/bin/sh
# Builds Irem Arcade Collection Recompiled from your own ROMs. See BUILDING.md.
# Copyright (c) 2026, Mudora. GPL-3.0.
#
# Usage: ./build.sh ROM_FOLDER [linux|windows|all]
set -eu
ROOT=$(cd "$(dirname "$0")" && pwd)
fail() { echo "build.sh: $*" >&2; exit 1; }

[ $# -ge 1 ] || fail "usage: ./build.sh ROM_FOLDER [linux|windows|all]"
ROMS=$(cd "$1" 2> /dev/null && pwd) || fail "$1 isn't a folder"
TARGET="${2:-linux}"
case "$TARGET" in
linux | windows) BUILD="$TARGET" ;;
all) BUILD=tout ;;
*) fail "unknown target: $TARGET (linux, windows or all)" ;;
esac
GAMES="imgfight nspirit bchopper loht xmultiplm72 dbreed hharry airduelm72 inthunt"
# The ROM file of a game: X Multiply and Air Duel are in the merged set of their parent
zip_of() { case "$1" in xmultiplm72) echo xmultipl.zip ;; airduelm72) echo airduel.zip ;; *) echo "$1.zip" ;; esac; }
for set in $GAMES; do
	[ -f "$ROMS/$(zip_of "$set")" ] || fail "$(zip_of "$set") isn't in $ROMS (the build needs all nine games, see ROMS.md)"
done
python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' || fail "Python 3.11 or newer is needed"
command -v curl > /dev/null || fail "curl is needed"

# Podman, or Docker (with your user, so that the files it writes are yours)
if [ -z "${CONTENEUR:-}" ]; then
	if command -v podman > /dev/null; then CONTENEUR=podman
	elif command -v docker > /dev/null; then CONTENEUR="docker"; CONTENEUR_OPTIONS="--user $(id -u):$(id -g)"
	else fail "Podman or Docker is needed"; fi
fi
export CONTENEUR CONTENEUR_OPTIONS="${CONTENEUR_OPTIONS:-}" CONTENEUR_IMAGE="${CONTENEUR_IMAGE:-localhost/irem-collection-build:1}"
$CONTENEUR image inspect "$CONTENEUR_IMAGE" > /dev/null 2>&1 || {
	echo "== Creating the build environment (once)"
	$CONTENEUR build -t "$CONTENEUR_IMAGE" -f "$ROOT/Containerfile" "$ROOT"
}

export ARCRECOMP_NOYAU="$ROOT/arcrecomp"
for set in $GAMES; do
	echo "== Translating $set"
	game="$ROOT/jeux/$set"
	case "$set" in
	inthunt)        # M92 hardware: a V33, and a V35 for the sound, whose program is encoded
		[ -f "$game/build/v35_dechiffrement.bin" ] || python3 -I "$ROOT/arcrecomp/arc.py" table "$game"
		python3 -I "$ROOT/arcrecomp/arc.py" traduire "$game" "$ROMS/$(zip_of "$set")"
		python3 -I "$ROOT/arcrecomp/arc.py" traduire "$game" "$ROMS/$(zip_of "$set")" --v35
		mkdir -p "$game/build/formes"
		for cpu in V33 V35; do
			(cd "$ARCRECOMP_NOYAU" && python3 -m v30.interprete --cpu $cpu "$game/build/formes/nec_formes_$cpu.inc")
		done ;;
	*) python3 -I "$ROOT/arcrecomp/arc.py" traduire "$game" "$ROMS/$(zip_of "$set")" --sortie build/generated ;;
	esac
done

echo "== Compiling"
SORTIE="$ROOT/collections/irem-collection/build/collection" sh "$ROOT/collections/irem-collection/ports/sdl/construire.sh" "$BUILD"
for os in linux windows; do
	case "$BUILD" in tout | "$os") ;; *) continue ;; esac
	mkdir -p "$ROOT/dist/$os"
	cp "$ROOT/collections/irem-collection/build/collection/$os/"* "$ROOT/dist/$os/"
	cp "$ROOT/collections/irem-collection/ports/sdl/README.txt" "$ROOT/LICENSE" "$ROOT/dist/$os/"
	echo "Done: dist/$os"
done
