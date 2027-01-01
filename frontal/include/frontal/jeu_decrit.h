/*
 * frontal : un jeu décrit en données. Sa description en C (ROM, interrupteurs, fiche) est écrite depuis son jeu.toml par
 * arcrecomp/sega/construire_jeu.py : le jeu n'a pas de C à lui. La machine, dans cartes/NOM/port, la lit.
 * Copyright (c) 2026, Mudora. GPL-3.0.
 */
#ifndef FRONTAL_JEU_DECRIT_H
#define FRONTAL_JEU_DECRIT_H

#include "frontal/machine.h"
#include "frontal/roms.h"

#define JEU_REGIONS 8

/* (68000, jukebox) Les commandes de 'premiere' à 'derniere' : un appel à la routine du jeu en 'adresse', D0, D1 et D2 posés ; JEU_NUMERO :
   la commande moins 'premiere' */
#define JEU_NUMERO 0xFFFFFFFFu
typedef struct
{
	uint8_t premiere, derniere;
	uint32_t adresse, d[3];
} jeu_son_appel;

typedef struct
{
	const char *nom, *cle, *fiche, *zip, *version;
	int n_regions;
	uint32_t regions[JEU_REGIONS];              /* leurs tailles, dans l'ordre de jeu.toml */
	const frontal_rom *roms;
	int n_roms;
	const frontal_dip *dips;                    /* bits 0 à 7 : le premier port d'interrupteurs ; 8 à 15 : le second */
	int n_dips;
	uint32_t dsw_repos;
	uint32_t son_file, son_compte;              /* (68000) la file des demandes de son en RAM et son compte sur 16 bits ; 0 : aucune */
	uint32_t son_pilote[2];                     /* (68000) un pilote sans file : ses entrées (première, dernière), fermées aux appels du jeu quand le jukebox joue */
	const jeu_son_appel *son_appels;
	int n_son_appels;
	const uint8_t *protection;                  /* (Sega C-2) les 256 réponses de la puce de protection, ou NULL */
	const char *modele;                         /* celui de la carte, quand elle en a plusieurs (Tecmo) */
	uint8_t direction_ignoree;                  /* (Sega C-2) les ports lus toujours comme des entrées */
	uint32_t ecriture_ignoree;                  /* (Sega C-2) l'adresse dont les écritures se perdent, ou 0 */
} jeu_decrit;

extern const jeu_decrit JEU;                    /* celui que construire_jeu.py écrit ; seul le port d'une carte le lit */

/* Lit les ROM dans regions[], réservées au premier appel. Rend 0, sinon écrit le message dans 'erreur'. */
int jeu_decrit_charger(const jeu_decrit *j, uint8_t *regions[JEU_REGIONS], const char *chemin, char *erreur, size_t taille);

#endif
