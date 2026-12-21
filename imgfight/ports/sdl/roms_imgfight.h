/*
 * imgfight/ports/sdl : les ROM de l'ensemble MAME « imgfight » (ROM_START( imgfight ) de m72.cpp, MAME 0.289), lues par
 * le chargeur commun du frontal (frontal/roms.h) dans les régions de la famille (irem-m72/port/jeu_m72.h). Les PROM et
 * les PAL ne servent pas au jeu. Rien n'est embarqué dans l'exécutable : seulement les noms, les tailles et les CRC32.
 * Copyright (c) 2026, ArcRecomp. BSD 3-Clause License.
 */
#ifndef IMGFIGHT_ROMS_IMGFIGHT_H
#define IMGFIGHT_ROMS_IMGFIGHT_H

#include "frontal/roms.h"

/* Les tailles des régions : « maincpu », 512 Ko entrelacés (h = octets impairs, l = octets pairs ; 0x20000-0x3FFFF
 * vaut 0) ; « mcu », la ROM interne du i8751 ; « samples », les voix du DAC ; « sprites » ; « tiles0 » et « tiles1 »,
 * les tuiles des plans A et B */
#define IMGFIGHT_TAILLE_PROGRAMME 0x80000u
#define IMGFIGHT_TAILLE_MCU 0x1000u
#define IMGFIGHT_TAILLE_VOIX 0x20000u
#define IMGFIGHT_TAILLE_SPRITES 0x80000u
#define IMGFIGHT_TAILLE_TUILES 0x40000u

extern const frontal_rom ROMS_IMGFIGHT[];
extern const int N_ROMS_IMGFIGHT;

#endif
