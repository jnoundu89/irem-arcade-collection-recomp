/*
 * bchopper/ports/sdl : les ROM de l'ensemble MAME « bchopper » (ROM_START( bchopper ) de m72.cpp, MAME 0.289), lues par
 * le chargeur commun du frontal (frontal/roms.h) dans les régions de la famille (irem-m72/port/jeu_m72.h). Les PROM et
 * les PAL ne servent pas au jeu. Rien n'est embarqué dans l'exécutable : seulement les noms, les tailles et les CRC32.
 * Copyright (c) 2026, ArcRecomp. BSD 3-Clause License.
 */
#ifndef BCHOPPER_ROMS_BCHOPPER_H
#define BCHOPPER_ROMS_BCHOPPER_H

#include "frontal/roms.h"

/* Les tailles des régions : « maincpu », 512 Ko entrelacés (h = octets impairs, l = octets pairs) ; « mcu », la ROM
 * interne du i8751 ; « samples », les voix du DAC (64 Ko de ROM, puis 0 : la carte en prend 128 Ko) ; « sprites » ; « tiles0 » et « tiles1 »,
 * les tuiles des plans A et B */
#define BCHOPPER_TAILLE_PROGRAMME 0x80000u
#define BCHOPPER_TAILLE_MCU 0x1000u
#define BCHOPPER_TAILLE_VOIX 0x20000u
#define BCHOPPER_TAILLE_SPRITES 0x80000u
#define BCHOPPER_TAILLE_TUILES 0x40000u

extern const frontal_rom ROMS_BCHOPPER[];
extern const int N_ROMS_BCHOPPER;

#endif
