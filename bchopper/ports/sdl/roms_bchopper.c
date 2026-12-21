/*
 * bchopper/ports/sdl : les ROM de l'ensemble MAME « bchopper » (voir roms_bchopper.h).
 * Copyright (c) 2026, ArcRecomp. BSD 3-Clause License.
 */
#include "roms_bchopper.h"

#include "jeu_m72.h"

/* nom, CRC32, taille, région, décalage, second emplacement (ROM_RELOAD), entrelacé */
const frontal_rom ROMS_BCHOPPER[] = {
	{ "mh_c-h0-b.ic40", 0xf2feab16u, 0x10000, JEU_M72_PROGRAMME, 0x00001, 0, 1 },
	{ "mh_c-l0-b.ic37", 0x9f887096u, 0x10000, JEU_M72_PROGRAMME, 0x00000, 0, 1 },
	{ "mh_c-h1-b.ic41", 0xa995d64fu, 0x10000, JEU_M72_PROGRAMME, 0x20001, 0, 1 },
	{ "mh_c-l1-b.ic36", 0x41dda999u, 0x10000, JEU_M72_PROGRAMME, 0x20000, 0, 1 },
	{ "mh_c-h3-b.ic43", 0xab9451cau, 0x10000, JEU_M72_PROGRAMME, 0x60001, 0, 1 },
	{ "mh_c-l3-b.ic34", 0x11562221u, 0x10000, JEU_M72_PROGRAMME, 0x60000, 0, 1 },
	{ "mh_c-pr-b.ic1", 0x9d201feau, 0x01000, JEU_M72_MCU, 0x00000, 0, 0 },
	{ "mh_c-00-a.ic53", 0xf6e6e660u, 0x10000, JEU_M72_SPRITES, 0x00000, 0, 0 },
	{ "mh_c-01-b.ic52", 0x708cdd37u, 0x10000, JEU_M72_SPRITES, 0x10000, 0, 0 },
	{ "mh_c-10-a.ic51", 0x292c8520u, 0x10000, JEU_M72_SPRITES, 0x20000, 0, 0 },
	{ "mh_c-11-b.ic50", 0x20904cf3u, 0x10000, JEU_M72_SPRITES, 0x30000, 0, 0 },
	{ "mh_c-20-a.ic49", 0x1ab50c23u, 0x10000, JEU_M72_SPRITES, 0x40000, 0, 0 },
	{ "mh_c-21-b.ic48", 0xc823d34cu, 0x10000, JEU_M72_SPRITES, 0x50000, 0, 0 },
	{ "mh_c-30-a.ic47", 0x11f6c56bu, 0x10000, JEU_M72_SPRITES, 0x60000, 0, 0 },
	{ "mh_c-31-b.ic46", 0x23134ec5u, 0x10000, JEU_M72_SPRITES, 0x70000, 0, 0 },
	{ "mh_b-a0-b.ic21", 0xe46ed7bfu, 0x10000, JEU_M72_TUILES_A, 0x00000, 0, 0 },
	{ "mh_b-a1-b.ic22", 0x590605ffu, 0x10000, JEU_M72_TUILES_A, 0x10000, 0, 0 },
	{ "mh_b-a2-b.ic20", 0xf8158226u, 0x10000, JEU_M72_TUILES_A, 0x20000, 0, 0 },
	{ "mh_b-a3-b.ic23", 0x0f07b9b7u, 0x10000, JEU_M72_TUILES_A, 0x30000, 0, 0 },
	{ "mh_b-b0-.ic26", 0xb5b95776u, 0x10000, JEU_M72_TUILES_B, 0x00000, 0, 0 },
	{ "mh_b-b1-.ic27", 0x74ca16eeu, 0x10000, JEU_M72_TUILES_B, 0x10000, 0, 0 },
	{ "mh_b-b2-.ic25", 0xb82cca04u, 0x10000, JEU_M72_TUILES_B, 0x20000, 0, 0 },
	{ "mh_b-b3-.ic24", 0xa7afc920u, 0x10000, JEU_M72_TUILES_B, 0x30000, 0, 0 },
	{ "mh_c-v0-b.ic44", 0xd0c27e58u, 0x10000, JEU_M72_VOIX, 0x00000, 0, 0 },
};
const int N_ROMS_BCHOPPER = (int)(sizeof(ROMS_BCHOPPER) / sizeof(ROMS_BCHOPPER[0]));
