#!/bin/sh
# Copyright (c) 2026, ArcRecomp. BSD 3-Clause License.
#
# Construit la collection Irem (Image Fight, Ninja Spirit, Battle Chopper et Legend of Hero Tonma dans un même exécutable) par la
# construction commune de la famille M72 (irem-m72/port/construire_jeu.sh, COLLECTION) : les descriptions des quatre jeux
# (DÉPÔT/ports/sdl), leurs fiches et leurs C traduits (DÉPÔT/build/generated), chacun sous ses propres noms.
#
# Usage : construire.sh [linux|windows|tout]   (par défaut : linux)
#   linux   : build/collection/linux/irem-collection ; windows : build/collection/windows/irem-collection.exe et SDL2.dll, plus
#             les licences
# Variables : IMGFIGHT, NSPIRIT, BCHOPPER, LOHT (les dépôts des jeux, par défaut à côté de celui-ci), celles de construire_jeu.sh
# (M72, FRONTAL, YMFM, OPT, EN_PLUS), et SORTIE (par défaut irem-collection/build/collection).
set -eu

ICI=$(cd "$(dirname "$0")" && pwd)
DEPOT=$(cd "$ICI/../.." && pwd)
ARC=$(cd "$DEPOT/.." && pwd)
IMGFIGHT="${IMGFIGHT:-$ARC/imgfight}"
NSPIRIT="${NSPIRIT:-$ARC/nspirit}"
BCHOPPER="${BCHOPPER:-$ARC/bchopper}"
LOHT="${LOHT:-$ARC/loht}"
M72="${M72:-$ARC/irem-m72}"
export M72
export NOM=irem-collection COLLECTION="$ICI/main_collection.c"
export JEUX="imgfight:$IMGFIGHT:$IMGFIGHT/build/generated:FICHE_IMGFIGHT nspirit:$NSPIRIT:$NSPIRIT/build/generated:FICHE_NSPIRIT bchopper:$BCHOPPER:$BCHOPPER/build/generated:FICHE_BCHOPPER loht:$LOHT:$LOHT/build/generated:FICHE_LOHT"
export SORTIE="${SORTIE:-$DEPOT/build/collection}"
exec sh "$M72/port/construire_jeu.sh" "${1:-linux}"
