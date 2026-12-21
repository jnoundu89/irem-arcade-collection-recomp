/*
 * irem-collection/ports/sdl : la collection Irem, Image Fight, Ninja Spirit, Battle Chopper et Legend of Hero Tonma dans un même
 * exécutable (ses choix du 2026-12-17 : les quatre jeux de la carte M72 avec son i8751, un choix du jeu au lancement, une seule entrée
 * Steam, les bornes de la collection R-Type). Chaque jeu y garde sa description (DÉPÔT/ports/sdl/jeu_*.c), ses sauvegardes, ses
 * scores et ses réglages de borne, dans les mêmes dossiers que le jeu seul ; le port commun de la carte (irem-m72/port) le fait
 * tourner, le frontal les réunit.
 * Copyright (c) 2026, ArcRecomp. BSD 3-Clause License.
 *
 *   irem-collection [--jeu imgfight|nspirit|bchopper|loht] [options du frontal]
 *   irem-collection --jeu loht --scenario FICHIER --sortie DOSSIER [options du rejeu]
 */
#include "bornes.h"
#include "jeu_bchopper.h"
#include "jeu_imgfight.h"
#include "jeu_loht.h"
#include "jeu_nspirit.h"

int main(int argc, char *argv[])
{
	frontal_collection_jeu jeux[4];
	jeux[0] = jeu_m72_collection(jeu_imgfight());
	jeux[1] = jeu_m72_collection(jeu_nspirit());
	jeux[2] = jeu_m72_collection(jeu_bchopper());
	jeux[3] = jeu_m72_collection(jeu_loht());
	jeux[0].jeu.borne = &BORNE_IMGFIGHT;
	jeux[1].jeu.borne = &BORNE_NSPIRIT;
	jeux[2].jeu.borne = &BORNE_BCHOPPER;
	jeux[3].jeu.borne = &BORNE_LOHT;
	return frontal_lancer_jeux("Irem Arcade Collection", "irem-collection", jeux, 4, argc, argv);
}
