/*
 * frontal : l'épreuve du duel (duel.h) : les deux joueurs dans un même processus, chacun avec son état de la borne, sur un réseau
 * simulé et reproductible (latence, gigue, pertes, doublons, paquets croisés, coupure, horloges qui dérivent). Rien n'attend le
 * temps réel.
 * Copyright (c) 2026, Mudora. GPL-3.0.
 */
#ifndef FRONTAL_DUEL_ESSAI_H
#define FRONTAL_DUEL_ESSAI_H

#include "frontal/duel.h"

typedef struct duel_essai_config {
	const frontal_machine *machine;     /* pas encore ouverte */
	uint32_t dsw, fin;                  /* s'arrête quand la trame 'fin' est sûre des deux côtés */
	uint32_t graine;
	double latence_ms, gigue_ms;        /* aller simple ; la gigue s'ajoute, au hasard de 0 à 'gigue_ms' */
	double pertes, doublons;            /* de 0 à 1 */
	double derive;                      /* l'horloge du joueur 2 : 0,003, elle va 0,3 % plus vite */
	uint32_t coupure_trame, coupure_ms; /* plus aucun paquet à partir de là, pendant ce temps (0 : pas de coupure) */
	uint32_t fausser;                   /* change un octet de la mémoire du joueur 2 à cette trame (0 : non) */
	uint32_t adresse;                   /* lequel */
	int delais[2];
	int toutes_images;
	void *contexte;
	uint32_t (*entree)(void *contexte, int joueur, uint32_t trame);
	/* Une trame sûre d'un joueur, dans l'ordre : son image et le son de la dernière fois où elle a été jouée */
	void (*trame)(void *contexte, int joueur, uint32_t trame, const uint32_t *image, const float *son, size_t n);
} duel_essai_config;

/* Rend 0 si les deux joueurs vont au bout ; 1 : écart ou arrêt, dit sur la sortie d'erreur ; écrit les bilans sur la sortie */
int duel_essayer(const duel_essai_config *c);

/* Un seul des deux joueurs, l'autre dans un autre processus, par la vraie prise (en_ligne.h) : 'hote' NULL : héberge sur 'port' ;
 * sinon rejoint. Au rythme de la borne, 'vitesse' fois plus vite. De la configuration servent machine, dsw, fin, delais, entree et
 * trame. Rend 0 si la partie va au bout. */
int duel_essayer_en_ligne(const duel_essai_config *c, const char *hote, int port, double vitesse);

#endif
