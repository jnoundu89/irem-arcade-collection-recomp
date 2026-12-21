/*
 * nspirit/ports/sdl : les ROM de l'ensemble MAME « nspirit » (voir roms_nspirit.h).
 * Copyright (c) 2026, ArcRecomp. BSD 3-Clause License.
 */
#include "roms_nspirit.h"

#include "jeu_m72.h"

/* nom, CRC32, taille, région, décalage, second emplacement (ROM_RELOAD), entrelacé */
const frontal_rom ROMS_NSPIRIT[] = {
	{ "nin_c-h0-b.ic40", 0x035692fau, 0x10000, JEU_M72_PROGRAMME, 0x00001, 0, 1 },
	{ "nin_c-l0-b.ic37", 0x9a405898u, 0x10000, JEU_M72_PROGRAMME, 0x00000, 0, 1 },
	{ "nin_c-h1-.ic41", 0xcbc10586u, 0x10000, JEU_M72_PROGRAMME, 0x20001, 0, 1 },
	{ "nin_c-l1-.ic36", 0xb75c9a4du, 0x10000, JEU_M72_PROGRAMME, 0x20000, 0, 1 },
	{ "nin_c-h2-.ic42", 0x8ad818fau, 0x10000, JEU_M72_PROGRAMME, 0x40001, 0, 1 },
	{ "nin_c-l2-.ic35", 0xc52ca78cu, 0x10000, JEU_M72_PROGRAMME, 0x40000, 0, 1 },
	{ "nin_c-h3-b.ic43", 0x501104efu, 0x10000, JEU_M72_PROGRAMME, 0x60001, 0, 1 },
	{ "nin_c-l3-b.ic34", 0xfd7408b8u, 0x10000, JEU_M72_PROGRAMME, 0x60000, 0, 1 },
	{ "nin_c-pr-b.ic1", 0x0f7b2713u, 0x01000, JEU_M72_MCU, 0x00000, 0, 0 },
	{ "nin-r00.ic53", 0x5f61d30bu, 0x20000, JEU_M72_SPRITES, 0x00000, 0, 0 },
	{ "nin-r10.ic51", 0x0caad107u, 0x20000, JEU_M72_SPRITES, 0x20000, 0, 0 },
	{ "nin-r20.ic49", 0xef3617d3u, 0x20000, JEU_M72_SPRITES, 0x40000, 0, 0 },
	{ "nin-r30.ic47", 0x175d2a24u, 0x20000, JEU_M72_SPRITES, 0x60000, 0, 0 },
	{ "nin_b-a0.ic21", 0x63f8f658u, 0x10000, JEU_M72_TUILES_A, 0x00000, 0, 0 },
	{ "nin_b-a1.ic22", 0x75eb8306u, 0x10000, JEU_M72_TUILES_A, 0x10000, 0, 0 },
	{ "nin_b-a2.ic20", 0xdf532172u, 0x10000, JEU_M72_TUILES_A, 0x20000, 0, 0 },
	{ "nin_b-a3.ic23", 0x4dedd64cu, 0x10000, JEU_M72_TUILES_A, 0x30000, 0, 0 },
	{ "b0.ic26", 0x1b0e08a6u, 0x10000, JEU_M72_TUILES_B, 0x00000, 0, 0 },
	{ "b1.ic27", 0x728727f0u, 0x10000, JEU_M72_TUILES_B, 0x10000, 0, 0 },
	{ "b2.ic25", 0xf87efd75u, 0x10000, JEU_M72_TUILES_B, 0x20000, 0, 0 },
	{ "b3.ic24", 0x98856cb4u, 0x10000, JEU_M72_TUILES_B, 0x30000, 0, 0 },
	{ "nin-v0.ic44", 0xa32e8cafu, 0x10000, JEU_M72_VOIX, 0x00000, 0, 0 },
};
const int N_ROMS_NSPIRIT = (int)(sizeof(ROMS_NSPIRIT) / sizeof(ROMS_NSPIRIT[0]));
