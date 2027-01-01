/*
 * bchopper/ports/explorer : ce que l'explorateur (arcrecomp/irem/explorer) doit savoir de Battle Chopper, relevé le 2026-12-17.
 * Copyright (c) 2026, Mudora. GPL-3.0.
 */
#include "jeu_bchopper.h"

#define EXPLORER_JEU jeu_bchopper
#define EXPLORER_ZONE lire(0xA296E, 1)
#define EXPLORER_ZONE_MAX 40
/* la position à l'écran, et la caméra, qui repart de zéro tous les 512 pixels */
#define EXPLORER_X (int)lire(0xA0044, 2)
#define EXPLORER_Y (int)lire(0xA0048, 2)
#define EXPLORER_CAMERA_X lire(0xA2902, 2)
#define EXPLORER_CAMERA_Y lire(0xA2900, 2)
#define EXPLORER_TOUR 512
#define EXPLORER_PAS 40
#define EXPLORER_MODE lire(0xA0000, 2)
/* le score, en dizaines de points : des murs et des ennemis détruits */
#define EXPLORER_VALEUR bcd(lire(0xA37B2, 4))
#define EXPLORER_GAIN 4
#define EXPLORER_EN_VIE (lire(0xA2964, 1) >= 1)
/* les boss sont le premier objet des ennemis (64 octets à 0xA0B00), points de vie en +0x3E, comme l'énergie du joueur ; leurs zones sont
 * les dernières de chaque niveau */
#define EXPLORER_BOSS(z) ((z) == 4 || (z) == 10 || (z) == 17 || (z) == 23 || (z) == 28)
/* le dernier (zone 33, la tête au bout de la Lune) prend une place libre : on le trouve par sa routine ; plus là, il est battu */
static uint32_t lire(uint32_t a, int n);
static inline int explorer_tete(void)
{
	for (uint32_t o = 0xA0B00; o < 0xA2300; o += 0x40)
	{
		const uint32_t r = lire(o, 2);
		if (r >= 0xF600 && r < 0xF7F0)
			return (int)lire(o + 0x3E, 2);
	}
	return 0;
}
#define EXPLORER_PV (EXPLORER_BOSS(lire(0xA296E, 1)) ? (int)lire(0xA0B3E, 2) : lire(0xA296E, 1) == 33 ? explorer_tete() : -1)
