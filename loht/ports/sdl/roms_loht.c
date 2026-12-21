/*
 * loht/ports/sdl : les ROM de l'ensemble MAME « loht » (voir roms_loht.h).
 * Copyright (c) 2026, ArcRecomp. BSD 3-Clause License.
 */
#include "roms_loht.h"

#include "jeu_m72.h"

/* nom, CRC32, taille, région, décalage, second emplacement (ROM_RELOAD), entrelacé */
const frontal_rom ROMS_LOHT[] = {
	{ "tom_c-h0-b.ic40", 0xa63204b6u, 0x20000, JEU_M72_PROGRAMME, 0x00001, 0, 1 },
	{ "tom_c-l0-b.ic37", 0xe788002fu, 0x20000, JEU_M72_PROGRAMME, 0x00000, 0, 1 },
	{ "tom_c-h3-.ic43", 0x714778b5u, 0x20000, JEU_M72_PROGRAMME, 0x40001, 0, 1 },
	{ "tom_c-l3-.ic34", 0x2f049b03u, 0x20000, JEU_M72_PROGRAMME, 0x40000, 0, 1 },
	{ "tom_c-pr-b.ic1", 0x9c9545f1u, 0x01000, JEU_M72_MCU, 0x00000, 0, 0 },
	{ "tom_m53.ic53", 0x0b83265fu, 0x20000, JEU_M72_SPRITES, 0x00000, 0, 0 },
	{ "tom_m51.ic51", 0x8ec5f6f3u, 0x20000, JEU_M72_SPRITES, 0x20000, 0, 0 },
	{ "tom_m49.ic49", 0xa41d3bfdu, 0x20000, JEU_M72_SPRITES, 0x40000, 0, 0 },
	{ "tom_m47.ic47", 0x9d81a25bu, 0x20000, JEU_M72_SPRITES, 0x60000, 0, 0 },
	{ "tom_m21.ic21", 0x3ca3e771u, 0x10000, JEU_M72_TUILES_A, 0x00000, 0, 0 },
	{ "tom_m22.ic22", 0x7a05ee2fu, 0x10000, JEU_M72_TUILES_A, 0x10000, 0, 0 },
	{ "tom_m20.ic20", 0x79aa2335u, 0x10000, JEU_M72_TUILES_A, 0x20000, 0, 0 },
	{ "tom_m23.ic23", 0x789e8b24u, 0x10000, JEU_M72_TUILES_A, 0x30000, 0, 0 },
	{ "tom_m26.ic26", 0x44626bf6u, 0x10000, JEU_M72_TUILES_B, 0x00000, 0, 0 },
	{ "tom_m27.ic27", 0x464952cfu, 0x10000, JEU_M72_TUILES_B, 0x10000, 0, 0 },
	{ "tom_m25.ic25", 0x3db9b2c7u, 0x10000, JEU_M72_TUILES_B, 0x20000, 0, 0 },
	{ "tom_m24.ic24", 0xf01fe899u, 0x10000, JEU_M72_TUILES_B, 0x30000, 0, 0 },
	{ "tom_m44.ic44", 0x3ed51d1fu, 0x10000, JEU_M72_VOIX, 0x00000, 0, 0 },
};
const int N_ROMS_LOHT = (int)(sizeof(ROMS_LOHT) / sizeof(ROMS_LOHT[0]));
