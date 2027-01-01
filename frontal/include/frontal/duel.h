/*
 * frontal : le duel, le moteur du jeu en ligne à deux (rollback ; PLAN-PUYO.md, E1), pour toute machine qui sait prendre et
 * remettre son état en mémoire.
 * Copyright (c) 2026, Mudora. GPL-3.0.
 *
 * Chaque joueur fait tourner la borne chez lui ; seules les entrées voyagent. La trame N : la borne est arrêtée au VBLANK N,
 * l'état y est pris, les entrées des deux joueurs y sont posées, puis la borne va au VBLANK N + 1. L'entrée de l'autre qui
 * n'est pas encore venue est devinée (sa dernière connue). Quand la vraie arrive et diffère, l'état de cette trame est remis et
 * la suite rejouée, image et son jetés. Au-delà de DUEL_FENETRE trames devinées, on attend.
 *
 * Le moteur ne connaît pas le réseau : 'envoyer' lui prend un paquet, duel_recevoir lui en donne un. Les paquets peuvent se
 * perdre, se doubler ou se croiser : chacun porte toutes les entrées que l'autre n'a pas encore dit avoir reçues.
 *
 * Toutes les DUEL_CONTROLE trames, les empreintes des deux bornes sont comparées, sur des trames dont toutes les entrées sont
 * connues : un écart arrête le duel au lieu de laisser deux parties différentes.
 */
#ifndef FRONTAL_DUEL_H
#define FRONTAL_DUEL_H

#include "frontal/machine.h"

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define DUEL_FENETRE 8                  /* trames devinées au plus */
#define DUEL_DELAI_MAX 8
#define DUEL_CONTROLE 30
#define DUEL_PAQUET_MAX 256
#define DUEL_SILENCE_MS 8000            /* sans nouvelles de l'autre : perdu */

typedef enum duel_tour_fait {
	DUEL_JOUEE,                         /* une trame de plus */
	DUEL_ATTEND,                        /* rien n'a avancé : l'autre est en retard, ou on est en avance sur lui */
	DUEL_ECART,                         /* les deux bornes ne sont plus dans le même état */
	DUEL_PERDU,                         /* plus de nouvelles */
	DUEL_FINI,                          /* l'autre est parti */
	DUEL_ERREUR                         /* la borne s'est arrêtée, ou son état n'a pu être pris */
} duel_tour_fait;

typedef struct duel_config {
	const frontal_machine *machine;     /* ouverte par le coeur, arrêtée à un VBLANK, le même des deux côtés */
	int joueur;                         /* 0 ou 1 : celui d'ici */
	int delai;                          /* trames entre un geste et son effet, celui d'ici seulement (0 à DUEL_DELAI_MAX) */
	uint16_t session;                   /* la même des deux côtés : un paquet d'une autre partie est ignoré */
	int toutes_images;                  /* (épreuves) les trames rejouées dessinent aussi */
	void *contexte;
	void (*envoyer)(void *contexte, const uint8_t *paquet, size_t taille);
	/* Après chaque trame, la borne arrêtée au VBLANK 'trame' : son image et son son sont à prendre (le son doit être vidé).
	 * rejouee : 1 si elle l'avait déjà été avec de mauvaises entrées ; ce son-là n'est pas à faire entendre. */
	void (*trame_jouee)(void *contexte, uint32_t trame, int rejouee);
	/* La trame ne changera plus (ou NULL) ; appelée une fois par trame, dans l'ordre */
	void (*trame_sure)(void *contexte, uint32_t trame);
} duel_config;

typedef struct duel_bilan {
	uint32_t trame, sure;               /* le VBLANK en cours, et le dernier qui ne changera plus */
	uint32_t retours, rejouees, profondeur_max;
	uint32_t attentes_reseau, attentes_avance;
	uint32_t controles;                 /* empreintes comparées et égales */
	uint32_t ecart_trame;               /* où les empreintes diffèrent */
	int ping_ms;                        /* aller et retour, lissé ; -1 : inconnu */
} duel_bilan;

typedef struct duel duel;

duel *duel_creer(const duel_config *c, uint32_t maintenant_ms);
void duel_detruire(duel *d);
/* Un paquet de l'autre ; ce qui n'en est pas un est ignoré */
void duel_recevoir(duel *d, const uint8_t *paquet, size_t taille, uint32_t maintenant_ms);
/* Un tour, à chaque trame du temps réel : corrige, envoie, puis joue une trame ou attend. 'entree' : les bits FRONTAL_* du
 * joueur d'ici ; pas lue si le tour attend. */
duel_tour_fait duel_tour(duel *d, uint32_t entree, uint32_t maintenant_ms);
/* La trame où vaudra l'entrée donnée au prochain tour qui joue */
uint32_t duel_trame_de_l_entree(const duel *d);
/* Dit à l'autre qu'on part (à envoyer quelques fois : un paquet se perd) */
void duel_quitter(duel *d);
void duel_lire_bilan(const duel *d, duel_bilan *b);

#ifdef __cplusplus
}
#endif

#endif
