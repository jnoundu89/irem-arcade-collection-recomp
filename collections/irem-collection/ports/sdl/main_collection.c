/*
 * irem-collection/ports/sdl : la collection Irem, Image Fight, Ninja Spirit, Battle Chopper, Legend of Hero Tonma, X Multiply
 * (2026-12-23), Dragon Breed et Hammerin' Harry (2026-12-31, carte M81), Air Duel et In the Hunt (2027-01-01, carte M92) dans un même exécutable (ses choix du 2026-12-17 : les jeux de la carte M72 avec son i8751, un choix du jeu au lancement, une seule entrée
 * Steam, les bornes de la collection R-Type). Chaque jeu y garde sa description (DÉPÔT/ports/sdl/jeu_*.c), ses sauvegardes, ses
 * scores et ses réglages de borne, dans les mêmes dossiers que le jeu seul ; le port commun de la carte (irem-m72/port) le fait
 * tourner, le frontal les réunit.
 * Copyright (c) 2026, Mudora. GPL-3.0.
 *
 *   irem-collection [--jeu imgfight|nspirit|bchopper|loht|xmultiplm72|dbreed|hharry|airduelm72|inthunt] [options du frontal]
 *   irem-collection --jeu loht --scenario FICHIER --sortie DOSSIER [options du rejeu]
 */
#include "bornes.h"
#include "collection_inthunt.h"
#include "jeu_airduelm72.h"
#include "jeu_bchopper.h"
#include "jeu_dbreed.h"
#include "jeu_hharry.h"
#include "jeu_imgfight.h"
#include "jeu_loht.h"
#include "jeu_nspirit.h"
#include "jeu_xmultiplm72.h"

int main(int argc, char *argv[])
{
	frontal_collection_jeu jeux[9];
	jeux[0] = jeu_m72_collection(jeu_imgfight());
	jeux[1] = jeu_m72_collection(jeu_nspirit());
	jeux[2] = jeu_m72_collection(jeu_bchopper());
	jeux[3] = jeu_m72_collection(jeu_loht());
	jeux[4] = jeu_m72_collection(jeu_xmultiplm72());
	jeux[5] = jeu_m72_collection(jeu_dbreed());
	jeux[6] = jeu_m72_collection(jeu_hharry());
	jeux[7] = jeu_m72_collection(jeu_airduelm72());
	jeux[8] = collection_inthunt();
	jeux[0].jeu.borne = &BORNE_IMGFIGHT;
	jeux[1].jeu.borne = &BORNE_NSPIRIT;
	jeux[2].jeu.borne = &BORNE_BCHOPPER;
	jeux[3].jeu.borne = &BORNE_LOHT;
	jeux[4].jeu.borne = &BORNE_XMULTIPLM72;
	jeux[5].jeu.borne = &BORNE_DBREED;
	jeux[6].jeu.borne = &BORNE_HHARRY;
	jeux[7].jeu.borne = &BORNE_AIRDUELM72;
	jeux[8].jeu.borne = &BORNE_INTHUNT;
	return frontal_lancer_jeux("Irem Arcade Collection", "irem-collection", jeux, 9, argc, argv);
}
