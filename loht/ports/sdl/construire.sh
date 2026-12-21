#!/bin/sh
# Copyright (c) 2026, ArcRecomp. BSD 3-Clause License.
#
# Construit le jeu Legend of Hero Tonma (par la construction commune de la famille M72,
# irem-m72/port/construire_jeu.sh) : le frontal commun, le port commun de la famille M72, la description de Legend of Hero Tonma
# (ports/sdl/ : jeu_loht.c, roms_loht.c), le modèle de la carte M72 avec son i8751 et notre MCS-51, le C traduit
# (build/generated/, écrit par tools/recompile.py depuis les ROM de l'utilisateur, avec le point d'attente), la
# fiche du jeu et notre synthèse du YM2151 (port/synthese_fm.c).
#
# Usage : construire.sh [linux|windows|tout]   (par défaut : linux)
#   linux   : build/jeu/linux/loht ; windows : build/jeu/windows/loht.exe et SDL2.dll, plus les licences
# Variables : celles de construire_jeu.sh (M72, FRONTAL, GENERE, YMFM, OPT, EN_PLUS), et SORTIE (par défaut
# loht/build/jeu).
set -eu

ICI=$(cd "$(dirname "$0")" && pwd)
JEU=$(cd "$ICI/../.." && pwd)
M72="${M72:-$(cd "$JEU/.." && pwd)/irem-m72}"
export M72 JEU
export NOM=loht FICHE_SYMBOLE=FICHE_LOHT
export SORTIE="${SORTIE:-$JEU/build/jeu}"
exec sh "$M72/port/construire_jeu.sh" "${1:-linux}"
