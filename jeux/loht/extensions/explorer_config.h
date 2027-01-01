/*
 * loht/ports/explorer : ce que l'explorateur (arcrecomp/irem/explorer) doit savoir de Legend of Hero Tonma, relevé le 2026-12-17.
 * Copyright (c) 2026, Mudora. GPL-3.0.
 */
#include "jeu_loht.h"

#define EXPLORER_JEU jeu_loht
/* le niveau, de 0 à 6 */
#define EXPLORER_ZONE lire(0xA3AE6, 1)
#define EXPLORER_ZONE_MAX 8
/* la position du héros dans le niveau (pas à l'écran) : la caméra ne compte donc pas */
#define EXPLORER_X (int)lire(0xA234E, 2)
#define EXPLORER_Y (int)lire(0xA2352, 2)
#define EXPLORER_CAMERA_X 0
#define EXPLORER_CAMERA_Y 0
#define EXPLORER_TOUR 512
#define EXPLORER_PAS 40
/* les clés : celle du niveau 1 en 0xA3AEC (3 ramassée, 7 servie), celle du niveau 5 en 0xA3B48 (1 tenue) ; un mur ne s'ouvre qu'avec
 * elles, les états qui en tiennent une sont tirés bien plus souvent */
#define EXPLORER_MODE (lire(0xA3AEC, 1) | lire(0xA3B48, 1) << 8)
/* (une clé servie : ce qui est derrière la porte est le plus neuf) */
#define EXPLORER_MODE_POIDS(mode) (((mode) & 0xFF) == 7 || (mode) >> 8 == 2 ? 300 : ((mode) & 0xFF) == 3 || (mode) >> 8 == 1 ? 30 : 1)
/* le score ne dit rien du chemin (les ennemis reviennent sans fin) : l'arrivée la plus rapide est la meilleure */
#define EXPLORER_VALEUR (-(int64_t)t / 300)
#define EXPLORER_GAIN 1
/* les vies (affichées plus une) : aucune perdue */
#define EXPLORER_EN_VIE (lire(0xA3AE4, 1) >= 3)
/* le bouton 2 saute, le bouton 1 attaque */
#define EXPLORER_SAUT 0x40
/* les points de vie du boss : la somme des +0x0E des objets actifs (liste chaînée depuis 0xA2304, le suivant en +2) dont la routine
 * (+4) est de celles des boss, à partir de 1000:9300 (au-dessous, des ennemis ; celui du niveau 1 : 0x9CF8 à 0xA5F1, 40 points) ; plus là, il est battu */
static uint32_t lire(uint32_t a, int n);
static inline int explorer_boss(void)
{
	int pv = -1;
	uint32_t o = lire(0xA2306, 2);
	for (int n = 0; n < 130 && o != 0xFFFF; n++, o = lire(0xA0000 + o + 2, 2))
	{
		const int v = (int)lire(0xA0000 + o + 0x0E, 1);
		if (o < 0x2300 && lire(0xA0000 + o + 4, 2) >= 0x9300 && v > 5 && v < 250)
			pv = (pv < 0 ? 0 : pv) + v;
	}
	return pv;
}
#define EXPLORER_PV explorer_boss()
/* à la fin : chaque objet de plus de cinq points de vie vu dans les états gardés (« objet ROUTINE pv x y », à trier) */
#include <stdio.h>
static inline void explorer_decrire(int x, int y)
{
	uint32_t o = lire(0xA2306, 2);
	for (int n = 0; n < 130 && o != 0xFFFF; n++, o = lire(0xA0000 + o + 2, 2))
		if (o < 0x2300 && lire(0xA0000 + o + 0x0E, 1) > 5)
			printf("objet %04X pv %u en %d %d\n", lire(0xA0000 + o + 4, 2), lire(0xA0000 + o + 0x0E, 1), x, y);
}
#define EXPLORER_DECRIRE(x, y) explorer_decrire(x, y)
