/*
 * frontal : les ROM d'un jeu décrit en données (jeu_decrit.h).
 * Copyright (c) 2026, Mudora. GPL-3.0.
 */
#include "frontal/jeu_decrit.h"

#include <stdio.h>
#include <stdlib.h>

int jeu_decrit_charger(const jeu_decrit *j, uint8_t *regions[JEU_REGIONS], const char *chemin, char *erreur, size_t taille)
{
	size_t tailles[JEU_REGIONS];
	int i;

	for (i = 0; i < j->n_regions; i++)
	{
		tailles[i] = j->regions[i];
		if (!regions[i] && !(regions[i] = (uint8_t *)malloc(tailles[i])))
		{
			snprintf(erreur, taille, "plus de mémoire pour les ROM / out of memory for the ROMs");
			return 1;
		}
	}
	return frontal_roms_charger(j->roms, j->n_roms, regions, tailles, j->n_regions, j->zip, chemin, erreur, taille);
}
