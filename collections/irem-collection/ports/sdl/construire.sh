#!/bin/sh
# Copyright (c) 2026, Mudora. GPL-3.0.
#
# Construit la collection Irem (Image Fight, Ninja Spirit, Battle Chopper, Legend of Hero Tonma, X Multiply, Dragon Breed, Hammerin' Harry,
# Air Duel et In the Hunt dans un même exécutable) par la
# construction commune de la famille M72 (irem-m72/port/construire_jeu.sh, COLLECTION) : les descriptions des neuf jeux
# (DÉPÔT/ports/sdl), leurs fiches et leurs C traduits (DÉPÔT/build/generated), chacun sous ses propres noms.
#
# Usage : construire.sh [linux|windows|tout]   (par défaut : linux)
#   linux   : build/collection/linux/irem-collection ; windows : build/collection/windows/irem-collection.exe et SDL2.dll, plus
#             les licences
# Variables : IMGFIGHT, NSPIRIT, BCHOPPER, LOHT, XMULTIPLY, DBREED, HHARRY, AIRDUEL, INTHUNT (les dépôts des jeux, par défaut à côté de celui-ci), celles de construire_jeu.sh
# (M72, FRONTAL, YMFM, OPT, EN_PLUS), et SORTIE (par défaut irem-collection/build/collection).
set -eu

ICI=$(cd "$(dirname "$0")" && pwd)
DEPOT=$(cd "$ICI/../.." && pwd)
ARC=$(cd "$DEPOT/../.." && pwd)
IMGFIGHT="${IMGFIGHT:-$ARC/jeux/imgfight}"
NSPIRIT="${NSPIRIT:-$ARC/jeux/nspirit}"
BCHOPPER="${BCHOPPER:-$ARC/jeux/bchopper}"
LOHT="${LOHT:-$ARC/jeux/loht}"
XMULTIPLY="${XMULTIPLY:-$ARC/jeux/xmultiplm72}"
DBREED="${DBREED:-$ARC/jeux/dbreed}"
HHARRY="${HHARRY:-$ARC/jeux/hharry}"
AIRDUEL="${AIRDUEL:-$ARC/jeux/airduelm72}"
INTHUNT="${INTHUNT:-$ARC/jeux/inthunt}"
# In the Hunt est de la carte M92 : ses objets sont faits par irem-m92/port/construire_jeu.sh
export JEUX_M92="inthunt:$INTHUNT:FICHE_INTHUNT"
M72="${M72:-$ARC/cartes/irem-m72}"
export M72
export NOM=irem-collection COLLECTION="$ICI/main_collection.c"
export JEUX="imgfight:$IMGFIGHT:$IMGFIGHT/build/generated:FICHE_IMGFIGHT nspirit:$NSPIRIT:$NSPIRIT/build/generated:FICHE_NSPIRIT bchopper:$BCHOPPER:$BCHOPPER/build/generated:FICHE_BCHOPPER loht:$LOHT:$LOHT/build/generated:FICHE_LOHT xmultiplm72:$XMULTIPLY:$XMULTIPLY/build/generated:FICHE_XMULTIPLM72 dbreed:$DBREED:$DBREED/build/generated:FICHE_DBREED hharry:$HHARRY:$HHARRY/build/generated:FICHE_HHARRY airduelm72:$AIRDUEL:$AIRDUEL/build/generated:FICHE_AIRDUELM72"
export SORTIE="${SORTIE:-$DEPOT/build/collection}"
# Les bornes du choix du jeu, écrites depuis bornes/*.png (hors git, R4 de la refonte)
python3 -I "${FRONTAL:-$ARC/frontal}/outils/bornes_c.py" "$DEPOT/bornes" "$ICI/bornes.h" imgfight nspirit bchopper loht xmultiplm72 dbreed hharry airduelm72 inthunt > /dev/null
exec sh "$M72/port/construire_jeu.sh" "${1:-linux}"
