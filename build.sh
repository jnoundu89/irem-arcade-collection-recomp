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
GAMES="imgfight nspirit bchopper loht xmultiplm72 dbreed hharry"
# The ROM file of a game: X Multiply is in the merged set of its parent
zip_of() { case "$1" in xmultiplm72) echo xmultipl.zip ;; *) echo "$1.zip" ;; esac; }
for set in $GAMES; do
	[ -f "$ROMS/$(zip_of "$set")" ] || fail "$(zip_of "$set") isn't in $ROMS (the build needs all seven games, see ROMS.md)"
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
	if [ -f "$ROOT/jeux/$set/jeu.toml" ]; then
		python3 -I "$ROOT/arcrecomp/arc.py" traduire "$ROOT/jeux/$set" "$ROMS/$(zip_of "$set")" --sortie build/generated
	else
		(cd "$ROOT/jeux/$set" && python3 -I tools/recompile.py "$ROMS/$(zip_of "$set")" --sortie build/generated)
	fi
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
