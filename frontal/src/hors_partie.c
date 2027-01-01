/*
 * frontal : les trames hors partie (voir hors_partie.h).
 * Copyright (c) 2026, Mudora. GPL-3.0.
 */
#include "frontal/hors_partie.h"

static int compteur;

void frontal_hors_partie(int oui)
{
	if (oui)
		compteur++;
	else if (compteur > 0)
		compteur--;
}

int frontal_est_hors_partie(void)
{
	return compteur;
}
