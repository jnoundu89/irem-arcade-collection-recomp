/*
 * imgfight/ports/sdl : les ROM de l'ensemble MAME « imgfight » (voir roms_imgfight.h).
 * Copyright (c) 2026, ArcRecomp. BSD 3-Clause License.
 */
#include "roms_imgfight.h"

#include "jeu_m72.h"

/* nom, CRC32, taille, région, décalage, second emplacement (ROM_RELOAD), entrelacé */
const frontal_rom ROMS_IMGFIGHT[] = {
	{ "if_c-h0-a.ic40", 0xf5c94464u, 0x10000, JEU_M72_PROGRAMME, 0x00001, 0, 1 },
	{ "if_c-l0-a.ic37", 0x87c534feu, 0x10000, JEU_M72_PROGRAMME, 0x00000, 0, 1 },
	{ "if_c-h3-.ic43", 0xea030541u, 0x20000, JEU_M72_PROGRAMME, 0x40001, 0, 1 },
	{ "if_c-l3-.ic34", 0xc66ae348u, 0x20000, JEU_M72_PROGRAMME, 0x40000, 0, 1 },
	{ "if_c-pr-a.ic1", 0x55f10458u, 0x01000, JEU_M72_MCU, 0x00000, 0, 0 },
	{ "if-c-00.ic53", 0x745e6638u, 0x20000, JEU_M72_SPRITES, 0x00000, 0, 0 },
	{ "if-c-10.ic51", 0xb7108449u, 0x20000, JEU_M72_SPRITES, 0x20000, 0, 0 },
	{ "if-c-20.ic49", 0xaef33cbau, 0x20000, JEU_M72_SPRITES, 0x40000, 0, 0 },
	{ "if-c-30.ic47", 0x1f98e695u, 0x20000, JEU_M72_SPRITES, 0x60000, 0, 0 },
	{ "if_b-a0.ic21", 0x34ee2d77u, 0x10000, JEU_M72_TUILES_A, 0x00000, 0, 0 },
	{ "if_b-a1.ic22", 0x6bd2845bu, 0x10000, JEU_M72_TUILES_A, 0x10000, 0, 0 },
	{ "if_b-a2.ic20", 0x090d50e5u, 0x10000, JEU_M72_TUILES_A, 0x20000, 0, 0 },
	{ "if_b-a3.ic23", 0x3a8e3083u, 0x10000, JEU_M72_TUILES_A, 0x30000, 0, 0 },
	{ "if_b-b0.ic26", 0xb425c829u, 0x10000, JEU_M72_TUILES_B, 0x00000, 0, 0 },
	{ "if_b-b1.ic27", 0xe9bfe23eu, 0x10000, JEU_M72_TUILES_B, 0x10000, 0, 0 },
	{ "if_b-b2.ic25", 0x256e50f2u, 0x10000, JEU_M72_TUILES_B, 0x20000, 0, 0 },
	{ "if_b-b3.ic24", 0x4c682785u, 0x10000, JEU_M72_TUILES_B, 0x30000, 0, 0 },
	{ "if_c-v0.ic44", 0xcb64a194u, 0x10000, JEU_M72_VOIX, 0x00000, 0, 0 },
	{ "if_c-v1.ic45", 0x45b68bf5u, 0x10000, JEU_M72_VOIX, 0x10000, 0, 0 },
};
const int N_ROMS_IMGFIGHT = (int)(sizeof(ROMS_IMGFIGHT) / sizeof(ROMS_IMGFIGHT[0]));
