/*
 * frontal : l'épreuve du duel (voir duel_essai.h).
 * Copyright (c) 2026, Mudora. GPL-3.0.
 */
#if !defined(_WIN32) && !defined(_POSIX_C_SOURCE)
#define _POSIX_C_SOURCE 199309L
#endif
#include "frontal/duel_essai.h"
#include "frontal/coeur.h"
#include "frontal/en_ligne.h"

#ifdef _WIN32
#include <windows.h>
#else
#include <time.h>
#endif

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define ENVOL 1024                      /* paquets en route, au plus */
#define TRAMES 32                       /* trames gardées en attendant d'être sûres */
#define SON_TRAME 4096

typedef struct { double arrivee; size_t taille; int vers; uint8_t octets[DUEL_PAQUET_MAX]; } paquet;
typedef struct { uint32_t trame; size_t n; float son[SON_TRAME]; uint32_t *image; } garde;
typedef struct {
	int joueur;
	duel *d;
	uint8_t *etat;
	size_t taille, capacite;
	double prochain, periode;
	garde gardes[TRAMES];
	uint32_t derniere_sure;
} pair;

static const duel_essai_config *c;
static pair pairs[2];
static paquet *envol;
static int n_envol, trop;
static double temps, coupure_fin;
static uint32_t alea;

static double hasard(void)
{
	alea ^= alea << 13;
	alea ^= alea >> 17;
	alea ^= alea << 5;
	return alea / 4294967296.0;
}

static void poster(int vers, const uint8_t *octets, size_t taille)
{
	if (n_envol == ENVOL)
	{
		trop = 1;
		return;
	}
	paquet *p = &envol[n_envol++];
	p->arrivee = temps + c->latence_ms + hasard() * c->gigue_ms;
	p->taille = taille;
	p->vers = vers;
	memcpy(p->octets, octets, taille);
}

static void envoyer(void *contexte, const uint8_t *octets, size_t taille)
{
	const pair *p = (const pair *)contexte;
	const int perdu = hasard() < c->pertes, double_ = hasard() < c->doublons;
	if (temps < coupure_fin || perdu)
		return;
	poster(!p->joueur, octets, taille);
	if (double_)
		poster(!p->joueur, octets, taille);
}

static void trame_jouee(void *contexte, uint32_t trame, int rejouee)
{
	pair *p = (pair *)contexte;
	const frontal_machine *m = c->machine;
	garde *g = &p->gardes[trame % TRAMES];
	size_t n;
	(void)rejouee;
	g->trame = trame;
	g->n = 0;
	while (g->n < SON_TRAME && (n = m->son(m->contexte, g->son + g->n, SON_TRAME - g->n)) > 0)
		g->n += n;
	memcpy(g->image, m->image(m->contexte), (size_t)m->largeur * (size_t)m->hauteur * sizeof(uint32_t));
}

static void trame_sure(void *contexte, uint32_t trame)
{
	pair *p = (pair *)contexte;
	const garde *g = &p->gardes[trame % TRAMES];
	if (g->trame != trame || trame != p->derniere_sure + 1)
	{
		fprintf(stderr, "duel : trame sûre %u sans son contenu (joueur %d)\n", (unsigned)trame, p->joueur + 1);
		trop = 1;
		return;
	}
	p->derniere_sure = trame;
	if (trame <= c->fin)
		c->trame(c->contexte, p->joueur, trame, g->image, g->son, g->n);
}

/* La borne du processus devient celle de ce joueur, et l'inverse */
static int prendre(pair *p)
{
	return frontal_coeur_etat_restaurer(p->etat, p->taille);
}

static int rendre(pair *p)
{
	const size_t taille = frontal_coeur_etat_taille();
	if (taille > p->capacite)
	{
		free(p->etat);
		p->capacite = taille + 4096;
		p->etat = (uint8_t *)malloc(p->capacite);
	}
	p->taille = taille;
	return p->etat ? frontal_coeur_etat_sauver(p->etat, taille) : -1;
}

static void livrer(int vers)
{
	for (int i = 0; i < n_envol; )
	{
		if (envol[i].vers != vers || envol[i].arrivee > temps)
		{
			i++;
			continue;
		}
		duel_recevoir(pairs[vers].d, envol[i].octets, envol[i].taille, (uint32_t)temps);
		envol[i] = envol[--n_envol];            /* (l'ordre n'a pas d'importance : le réseau n'en promet pas) */
	}
}

int duel_essayer(const duel_essai_config *config)
{
	const frontal_machine *m = config->machine;
	const size_t points = (size_t)m->largeur * (size_t)m->hauteur;
	int code = 0, echec = 0;
	c = config;
	alea = c->graine ? c->graine : 1;
	temps = 1000;
	coupure_fin = 0;
	n_envol = trop = 0;
	envol = (paquet *)malloc(ENVOL * sizeof(*envol));
	if (!envol || frontal_coeur_ouvrir(m, c->dsw) != 0 || frontal_coeur_trame(&code) != 1)
		return 1;
	for (int j = 0; j < 2; j++)
	{
		pair *p = &pairs[j];
		memset(p, 0, sizeof(*p));
		p->joueur = j;
		p->periode = 1000.0 / m->frequence_trames / (j ? 1 + c->derive : 1);
		p->prochain = temps + j * 7.3;
		for (int i = 0; i < TRAMES; i++)
			if (!(p->gardes[i].image = (uint32_t *)calloc(points, sizeof(uint32_t))))
				return 1;
		const duel_config dc = { m, j, c->delais[j], 0x5A5A, c->toutes_images, p, envoyer, trame_jouee, trame_sure };
		if (j == 0)
			trame_jouee(p, 1, 0);           /* la trame 1 est jouée avant le duel, une fois pour les deux */
		else
			memcpy(p->gardes[1].image, pairs[0].gardes[1].image, points * sizeof(uint32_t)), p->gardes[1].trame = 1,
				p->gardes[1].n = pairs[0].gardes[1].n, memcpy(p->gardes[1].son, pairs[0].gardes[1].son, sizeof(p->gardes[1].son));
		trame_sure(p, 1);
		if (!(p->d = duel_creer(&dc, (uint32_t)temps)) || rendre(p) != 0)
		{
			fprintf(stderr, "duel : impossible de commencer\n");
			return 1;
		}
	}
	int faussee = 0, coupee = 0;
	while (!echec && !trop && (pairs[0].derniere_sure < c->fin || pairs[1].derniere_sure < c->fin))
	{
		pair *p = &pairs[pairs[1].prochain < pairs[0].prochain];
		duel_bilan b;
		temps = p->prochain;
		p->prochain += p->periode;
		if (prendre(p) != 0)
			return 1;
		livrer(p->joueur);
		duel_lire_bilan(p->d, &b);
		if (c->coupure_trame && !coupee && b.trame >= c->coupure_trame)
		{
			coupee = 1;
			coupure_fin = temps + c->coupure_ms;
		}
		if (c->fausser && !faussee && p->joueur == 1 && b.trame >= c->fausser)
		{
			faussee = 1;
			m->ecrire(m->contexte, c->adresse, (uint8_t)(m->lire(m->contexte, c->adresse) ^ 1));
		}
		const duel_tour_fait fait = duel_tour(p->d, c->entree(c->contexte, p->joueur, duel_trame_de_l_entree(p->d)),
			(uint32_t)temps);
		if (fait != DUEL_JOUEE && fait != DUEL_ATTEND)
		{
			duel_lire_bilan(p->d, &b);
			fprintf(stderr, "duel : joueur %d arrêté à la trame %u : %s", p->joueur + 1, (unsigned)b.trame,
				fait == DUEL_ECART ? "les deux bornes diffèrent" : fait == DUEL_PERDU ? "l'autre s'est tu" : "erreur");
			fprintf(stderr, fait == DUEL_ECART ? " (trame %u)\n" : "\n", (unsigned)b.ecart_trame);
			echec = 1;
		}
		if (rendre(p) != 0)
			return 1;
	}
	for (int j = 0; j < 2; j++)
	{
		duel_bilan b;
		duel_lire_bilan(pairs[j].d, &b);
		printf("joueur %d : trame %u, %u retours (%u trames rejouées, %u au plus), attentes %u réseau et %u avance, %u contrôles, ping %d ms\n",
			j + 1, (unsigned)b.trame, (unsigned)b.retours, (unsigned)b.rejouees, (unsigned)b.profondeur_max, (unsigned)b.attentes_reseau,
			(unsigned)b.attentes_avance, (unsigned)b.controles, b.ping_ms);
		duel_detruire(pairs[j].d);
		free(pairs[j].etat);
		for (int i = 0; i < TRAMES; i++)
			free(pairs[j].gardes[i].image);
	}
	free(envol);
	if (trop)
		fprintf(stderr, "duel : épreuve arrêtée (trop de paquets en route, ou trame sûre manquante)\n");
	frontal_coeur_fermer();
	return echec || trop;
}

/* ---- par la vraie prise ---- */

static double horloge_ms(void)
{
#ifdef _WIN32
	LARGE_INTEGER t, f;
	QueryPerformanceCounter(&t);
	QueryPerformanceFrequency(&f);
	return (double)t.QuadPart * 1000.0 / (double)f.QuadPart;
#else
	struct timespec t;
	clock_gettime(CLOCK_MONOTONIC, &t);
	return (double)t.tv_sec * 1000.0 + (double)t.tv_nsec / 1e6;
#endif
}

static void dormir_ms(double ms)
{
	if (ms <= 0)
		return;
#ifdef _WIN32
	Sleep((DWORD)(ms + 0.5));
#else
	const struct timespec t = { (time_t)(ms / 1000), (long)((ms - 1000 * (double)(long)(ms / 1000)) * 1e6) };
	nanosleep(&t, NULL);
#endif
}

int duel_essayer_en_ligne(const duel_essai_config *config, const char *hote, int port, double vitesse)
{
	const frontal_machine *m = config->machine;
	const size_t points = (size_t)m->largeur * (size_t)m->hauteur;
	const double depart = horloge_ms(), periode = 1000.0 / m->frequence_trames;
	pair *p = &pairs[0];
	int code = 0, echec = 0, pret, dit = 0;
	en_ligne_etape e;
	duel_bilan b;
	c = config;
	trop = 0;
#define MAINTENANT ((horloge_ms() - depart) * vitesse + 1000)
	memset(p, 0, sizeof(*p));
	for (int i = 0; i < TRAMES; i++)
		if (!(p->gardes[i].image = (uint32_t *)calloc(points, sizeof(uint32_t))))
			return 1;
	if (hote && !strncmp(hote, "salon=", 6))
	{
		char service[200], miroir[64], code_salon[16] = "";
		if (sscanf(hote, "salon=%199[^;];%63[^;];%15s", service, miroir, code_salon) < 2)
			return fprintf(stderr, "en ligne : salon mal écrit\n"), 2;
		pret = en_ligne_salon(m, service, miroir, code_salon[0] ? code_salon : NULL, c->dsw, (uint32_t)MAINTENANT);
	}
	else
		pret = hote ? en_ligne_rejoindre(m, hote, (uint32_t)MAINTENANT) : en_ligne_heberger(m, port, c->dsw, (uint32_t)MAINTENANT);
	if (pret != 0)
		return fprintf(stderr, "en ligne : raison %d\n", (int)en_ligne_raison()), 1;
	while ((e = en_ligne_suivre((uint32_t)MAINTENANT)) == EN_LIGNE_HEBERGE || e == EN_LIGNE_CHERCHE)
	{
		if (!dit && en_ligne_code()[0])
			dit = 1, printf("code=%s\n", en_ligne_code()), fflush(stdout);
		if (MAINTENANT > 60000 * vitesse)
			return fprintf(stderr, "en ligne : personne\n"), 1;
		dormir_ms(2);
	}
	if (e != EN_LIGNE_PRET)
		return fprintf(stderr, "en ligne : raison %d\n", (int)en_ligne_raison()), 1;
	p->joueur = en_ligne_joueur();
	if (frontal_coeur_ouvrir(m, en_ligne_dsw()) != 0 || frontal_coeur_trame(&code) != 1)
		return 1;
	trame_jouee(p, 1, 0);
	trame_sure(p, 1);
	if (en_ligne_commencer(c->delais[p->joueur], p, trame_jouee, trame_sure, (uint32_t)MAINTENANT) != 0)
		return fprintf(stderr, "en ligne : impossible de commencer\n"), 1;
	double prochain = MAINTENANT;
	en_ligne_bilan(&b);
	while (!echec && !trop && p->derniere_sure < c->fin)
	{
		dormir_ms((prochain - MAINTENANT) / vitesse);
		prochain += periode;
		en_ligne_bilan(&b);
		const duel_tour_fait fait = en_ligne_tour(c->entree(c->contexte, p->joueur, en_ligne_trame_de_l_entree()), (uint32_t)MAINTENANT);
		/* (l'autre, arrivé au bout le premier, s'en va : nous avons alors ses dernières entrées, ou presque) */
		if (fait != DUEL_JOUEE && fait != DUEL_ATTEND)
			echec = !(fait == DUEL_FINI && p->derniere_sure + 60 >= c->fin);
		if (fait == DUEL_FINI)
			break;
	}
	if (echec)
		fprintf(stderr, "en ligne : joueur %d arrêté à la trame %u, raison %d\n", p->joueur + 1, (unsigned)b.trame, (int)en_ligne_raison());
	/* le dernier paquet de l'autre peut avoir besoin d'une réponse : encore une demi-seconde avant de partir */
	for (int k = 0; k < 30 && !echec && en_ligne_ou() == EN_LIGNE_JOUE; k++)
	{
		dormir_ms(periode / vitesse);
		en_ligne_tour(0, (uint32_t)MAINTENANT);
	}
	printf("joueur %d : trame sûre %u, %u retours (%u trames rejouées, %u au plus), attentes %u réseau et %u avance, %u contrôles, ping %d ms\n",
		p->joueur + 1, (unsigned)p->derniere_sure, (unsigned)b.retours, (unsigned)b.rejouees, (unsigned)b.profondeur_max,
		(unsigned)b.attentes_reseau, (unsigned)b.attentes_avance, (unsigned)b.controles, b.ping_ms);
#undef MAINTENANT
	en_ligne_arreter();
	for (int i = 0; i < TRAMES; i++)
		free(p->gardes[i].image);
	frontal_coeur_fermer();
	return echec || trop;
}
