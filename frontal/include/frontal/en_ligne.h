/*
 * frontal : la partie en ligne à deux, par adresse (PLAN-PUYO.md, E2) : la prise UDP, l'accueil, puis le duel (duel.h).
 * Copyright (c) 2026, Mudora. GPL-3.0.
 *
 * L'un héberge (joueur 1), l'autre rejoint à son adresse (joueur 2). À l'accueil, l'hôte refuse un autre jeu ou une autre
 * version : les deux machines doivent calculer la même chose. Les interrupteurs de la borne sont ceux de l'hôte. Ensuite les
 * deux bornes sont mises sous tension, et le duel part de leur premier VBLANK.
 *
 * Rien n'attend ici : en_ligne_suivre et en_ligne_tour lisent ce qui est arrivé et rendent la main. Les temps sont donnés, en
 * millisecondes. IPv4 seulement. Un paquet qui ne vient pas de l'autre joueur est ignoré pendant la partie.
 */
#ifndef FRONTAL_EN_LIGNE_H
#define FRONTAL_EN_LIGNE_H

#include "frontal/duel.h"

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define EN_LIGNE_PORT 47800
#define EN_LIGNE_ADRESSE 64

typedef enum en_ligne_etape {
	EN_LIGNE_RIEN,
	EN_LIGNE_HEBERGE,                   /* attend un joueur */
	EN_LIGNE_CHERCHE,                   /* appelle l'hôte */
	EN_LIGNE_PRET,                      /* trouvés : mettre la borne sous tension (en_ligne_dsw), puis en_ligne_commencer */
	EN_LIGNE_JOUE
} en_ligne_etape;

typedef enum en_ligne_fin {             /* pourquoi c'est fini */
	EN_LIGNE_SANS_RAISON, EN_LIGNE_PORT_PRIS, EN_LIGNE_ADRESSE_FAUSSE, EN_LIGNE_PAS_DE_REPONSE, EN_LIGNE_AUTRE_VERSION, EN_LIGNE_AUTRE_JEU,
	EN_LIGNE_OCCUPE, EN_LIGNE_PARTI, EN_LIGNE_PERDU, EN_LIGNE_ECART, EN_LIGNE_ERREUR,
	EN_LIGNE_SERVICE_MUET, EN_LIGNE_CODE_FAUX, EN_LIGNE_PAS_DE_CHEMIN       /* (salons) le troisième : aucune des deux box ne laisse passer */
} en_ligne_fin;

/* 1 si cette machine sait jouer en ligne (état, empreinte et version) */
int en_ligne_possible(const frontal_machine *m);
/* Rendent 0, ou -1 (en_ligne_raison) */
int en_ligne_heberger(const frontal_machine *m, int port, uint32_t dsw, uint32_t maintenant_ms);
int en_ligne_rejoindre(const frontal_machine *m, const char *adresse, uint32_t maintenant_ms);     /* « 192.168.1.20 », « nom:47800 » */

/* Par un salon (E3) : 'service' est l'URL du service (service/salons.js), 'miroir' le serveur STUN qui dit l'adresse vue d'Internet
 * (« nom:port »). 'code' NULL : crée un salon et l'héberge ; sinon rejoint celui-là. Chacun donne au service ses adresses, celle
 * d'Internet et celles de la maison, puis les deux s'appellent en même temps, à toutes, pour ouvrir leurs box. */
int en_ligne_salon(const frontal_machine *m, const char *service, const char *miroir, const char *code, uint32_t dsw, uint32_t maintenant_ms);
int en_ligne_par_salon(void);           /* l'accueil en cours passe par un salon */
const char *en_ligne_code(void);        /* le code du salon d'ici, « » tant qu'il n'est pas créé */
en_ligne_etape en_ligne_suivre(uint32_t maintenant_ms);          /* l'accueil ; à appeler souvent jusqu'à EN_LIGNE_PRET */
en_ligne_etape en_ligne_ou(void);
uint32_t en_ligne_dsw(void);
int en_ligne_joueur(void);              /* 0 ou 1 : celui d'ici */

/* La borne est arrêtée à son premier VBLANK. trame_jouee et trame_sure : voir duel.h. */
int en_ligne_commencer(int delai, void *contexte, void (*trame_jouee)(void *, uint32_t, int), void (*trame_sure)(void *, uint32_t),
	uint32_t maintenant_ms);
duel_tour_fait en_ligne_tour(uint32_t entree, uint32_t maintenant_ms);
uint32_t en_ligne_trame_de_l_entree(void);
void en_ligne_bilan(duel_bilan *b);     /* de la partie en cours, ou de la dernière */

/* Arrête tout ; pendant la partie, l'autre en est prévenu */
void en_ligne_arreter(void);
en_ligne_fin en_ligne_raison(void);
/* Les adresses de cette machine à donner à l'autre : le réseau de la maison, puis Tailscale s'il y en a un ; rend combien. Rien
 * n'est envoyé. */
int en_ligne_adresses(char adresses[2][EN_LIGNE_ADRESSE]);

#ifdef __cplusplus
}
#endif

#endif
