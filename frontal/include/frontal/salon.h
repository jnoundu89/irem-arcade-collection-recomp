/*
 * frontal : parler au service des salons (service/salons.js), sans jamais faire attendre le jeu.
 * Copyright (c) 2026, Mudora. GPL-3.0.
 *
 * Une demande à la fois, dans un fil à part : une adresse à trouver par son nom, ou un POST. Le HTTPS est celui du système
 * (libcurl sous Linux, WinHTTP sous Windows), ouvert à l'exécution : rien à livrer avec le jeu, et sans lui il n'y a que les
 * parties par adresse.
 */
#ifndef FRONTAL_SALON_H
#define FRONTAL_SALON_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define SALON_TEXTE 512
/* Le service et le serveur STUN du jeu ; les variables ARCRECOMP_SALONS et ARCRECOMP_MIROIR les remplacent (épreuves). Service vide :
 * pas de codes, le menu ne montre que les parties par adresse. */
#define SALON_SERVICE "https://arcrecomp-salons.arcrecomp-salons.workers.dev"
#define SALON_MIROIR "stun.cloudflare.com:3478"
/* Un code : ceux de service/salons.js */
#define SALON_SIGNES "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
#define SALON_LONGUEUR 6

const char *salon_service(void);
const char *salon_miroir(void);

/* 'url' NULL : cherche seulement l'adresse IPv4 de 'texte' (« nom:port »), rendue « a.b.c.d:port ». Sinon envoie 'texte'.
 * Une demande encore en cours est abandonnée. Rend 0, ou -1. */
int salon_demander(const char *url, const char *texte);
/* 1 : la réponse est dans 'reponse' ; 0 : pas encore ; -1 : ratée, ou rien de demandé */
int salon_reponse(char *reponse, size_t taille);
/* Oublie la demande en cours ; elle finit seule */
void salon_abandonner(void);
/* La valeur de « cle=... » dans une réponse ; rend 0 si elle n'y est pas */
int salon_valeur(const char *reponse, const char *cle, char *valeur, size_t taille);

#ifdef __cplusplus
}
#endif

#endif
