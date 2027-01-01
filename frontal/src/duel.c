/*
 * frontal : le moteur du jeu en ligne à deux (voir duel.h).
 * Copyright (c) 2026, Mudora. GPL-3.0.
 *
 * Un paquet, en petit-boutiste : signature (4), version, genre, session (2), trame en cours (4), trame jusqu'où les entrées de
 * l'autre sont connues, non comprise (4), première entrée (4), leur nombre (2), avance sur l'autre en seizièmes de trame (2),
 * heure d'ici (4), dernière heure de l'autre avancée du temps qu'elle a attendu ici (4), trame contrôlée (4), son empreinte (8),
 * puis les entrées (2 chacune).
 */
#include "frontal/duel.h"
#include "frontal/coeur.h"
#include "frontal/hors_partie.h"

#include <stdlib.h>
#include <string.h>

#define SIGNATURE 0x4C455544u
#define VERSION 1
#define ENTETE 44
#define PORTEES 64                      /* entrées par paquet, au plus */
#define ANNEAU 256                      /* entrées et empreintes gardées ; une puissance de deux */
#define PLACES (DUEL_FENETRE + 2)
#define BITS_JOUEUR 0x3FFu              /* FRONTAL_HAUT à FRONTAL_DEPART */

enum { GENRE_ENTREES = 1, GENRE_DEPART = 2 };

typedef struct { uint8_t *octets; size_t taille, capacite; uint32_t trame; } place;

struct duel {
	duel_config c;
	uint32_t debut, trame;              /* le VBLANK du départ ; celui où la borne est arrêtée */
	uint16_t ici[ANNEAU], autre[ANNEAU], posee[ANNEAU];     /* par trame ; posee : ce qu'on a cru de l'autre */
	uint32_t ici_fin, autre_fin;        /* connues jusqu'à cette trame, non comprise */
	uint32_t recues;                    /* celles d'ici que l'autre dit avoir */
	uint32_t fausse;                    /* la première trame mal devinée ; UINT32_MAX : aucune */
	uint32_t sure;                      /* la dernière annoncée par trame_sure */
	place places[PLACES];
	uint64_t empreintes[ANNEAU];
	uint32_t controle_trame;            /* le dernier contrôle reçu */
	int controle_fait;                  /* déjà comparé */
	uint64_t controle;
	uint32_t autre_trame, autre_quand;  /* sa trame, et quand on l'a su */
	uint32_t derniere_nouvelle, autre_heure;
	int entendu, parti, casse;
	double avance_ici, avance_autre;    /* lissées, en trames */
	uint32_t derniere_attente;
	duel_bilan bilan;
};

/* ---- les octets ---- */

static void ecrire(uint8_t *p, uint64_t v, int n)
{
	for (int i = 0; i < n; i++)
		p[i] = (uint8_t)(v >> 8 * i);
}

static uint64_t lire(const uint8_t *p, int n)
{
	uint64_t v = 0;
	for (int i = n - 1; i >= 0; i--)
		v = v << 8 | p[i];
	return v;
}

/* ---- l'état ---- */

static int garder(duel *d)
{
	place *p = &d->places[d->trame % PLACES];
	const size_t taille = frontal_coeur_etat_taille();
	if (!taille)
		return -1;
	if (taille > p->capacite)
	{
		uint8_t *o = (uint8_t *)realloc(p->octets, taille + 4096);
		if (!o)
			return -1;
		p->octets = o;
		p->capacite = taille + 4096;
	}
	p->taille = taille;
	p->trame = d->trame;
	d->empreintes[d->trame % ANNEAU] = d->c.machine->empreinte(d->c.machine->contexte);
	return frontal_coeur_etat_sauver(p->octets, taille);
}

static uint16_t entree_autre(const duel *d, uint32_t trame)
{
	if (trame < d->autre_fin)
		return d->autre[trame % ANNEAU];
	return d->autre_fin > d->debut ? d->autre[(d->autre_fin - 1) % ANNEAU] : 0;
}

/* La trame en cours : l'état pris, les entrées posées, puis la borne va au VBLANK suivant */
static int jouer(duel *d, int rejouee, int dessiner)
{
	const frontal_machine *m = d->c.machine;
	uint32_t joueurs[FRONTAL_JOUEURS] = { 0 };
	int code = 0;
	if (garder(d) != 0)
		return -1;
	d->posee[d->trame % ANNEAU] = entree_autre(d, d->trame);
	joueurs[d->c.joueur] = d->ici[d->trame % ANNEAU];
	joueurs[!d->c.joueur] = d->posee[d->trame % ANNEAU];
	if (m->sans_image)
		m->sans_image(m->contexte, !dessiner);
	m->entrees(m->contexte, joueurs, 0);
	if (rejouee)
		frontal_hors_partie(1);
	const uint32_t numero = frontal_coeur_trame(&code);
	if (rejouee)
		frontal_hors_partie(0);
	if (numero != d->trame + 1)
		return -1;
	d->trame = numero;
	d->c.trame_jouee(d->c.contexte, numero, rejouee);
	return 0;
}

static int corriger(duel *d)
{
	const uint32_t depuis = d->fausse, vers = d->trame;
	d->fausse = UINT32_MAX;
#ifdef DEFAUT_DUEL_RETOUR                       /* défaut injecté : la mauvaise entrée n'est jamais corrigée */
	return 0;
#endif
	if (depuis >= vers)
		return 0;
	const place *p = &d->places[depuis % PLACES];
	if (p->trame != depuis || frontal_coeur_etat_restaurer(p->octets, p->taille) != 0)
		return -1;
	d->trame = depuis;
	d->bilan.retours++;
	d->bilan.rejouees += vers - depuis;
	if (vers - depuis > d->bilan.profondeur_max)
		d->bilan.profondeur_max = vers - depuis;
	while (d->trame < vers)
		if (jouer(d, 1, d->c.toutes_images || d->trame + 1 == vers) != 0)
			return -1;
	return 0;
}

/* ---- les paquets ---- */

/* Le dernier VBLANK qui ne changera plus : toutes les entrées d'avant sont connues, et il est joué */
static uint32_t derniere_sure(const duel *d)
{
	return d->autre_fin < d->trame ? d->autre_fin : d->trame;
}

static void envoyer(duel *d, int genre, uint32_t maintenant)
{
	uint8_t p[DUEL_PAQUET_MAX];
	const uint32_t debut = d->recues, n = d->ici_fin - debut < PORTEES ? d->ici_fin - debut : PORTEES;
	/* une empreinte n'est sûre qu'à une trame dont l'état a été pris après la dernière correction : celle d'avant */
	const uint32_t sure = derniere_sure(d), k = sure ? (sure - 1) / DUEL_CONTROLE * DUEL_CONTROLE : 0;
	const int controle = k > d->debut && k + ANNEAU > d->trame + 1;
	ecrire(p, SIGNATURE, 4);
	p[4] = VERSION;
	p[5] = (uint8_t)genre;
	ecrire(p + 6, d->c.session, 2);
	ecrire(p + 8, d->trame, 4);
	ecrire(p + 12, d->autre_fin, 4);
	ecrire(p + 16, debut, 4);
	ecrire(p + 20, n, 2);
	double avance = d->avance_ici * 16;
	avance = avance > 32000 ? 32000 : avance < -32000 ? -32000 : avance;
	ecrire(p + 22, (uint16_t)(int16_t)avance, 2);
	ecrire(p + 24, maintenant, 4);
	ecrire(p + 28, d->entendu ? d->autre_heure + (maintenant - d->derniere_nouvelle) : 0, 4);
	ecrire(p + 32, controle ? k : 0, 4);
	ecrire(p + 36, controle ? d->empreintes[k % ANNEAU] : 0, 8);
	for (uint32_t i = 0; i < n; i++)
		ecrire(p + ENTETE + 2 * i, d->ici[(debut + i) % ANNEAU], 2);
	d->c.envoyer(d->c.contexte, p, ENTETE + 2 * n);
}

void duel_recevoir(duel *d, const uint8_t *p, size_t taille, uint32_t maintenant)
{
	if (taille < ENTETE || lire(p, 4) != SIGNATURE || p[4] != VERSION || lire(p + 6, 2) != d->c.session)
		return;
	const uint32_t trame = (uint32_t)lire(p + 8, 4), recues = (uint32_t)lire(p + 12, 4), debut = (uint32_t)lire(p + 16, 4),
		n = (uint32_t)lire(p + 20, 2), heure = (uint32_t)lire(p + 24, 4), echo = (uint32_t)lire(p + 28, 4),
		controle = (uint32_t)lire(p + 32, 4);
	/* rien d'impossible : ni entrées que nous n'avons pas envoyées, ni trames plus loin que l'autre ne peut l'être */
	if (n > PORTEES || taille < ENTETE + 2 * (size_t)n || recues > d->ici_fin || debut > d->autre_fin
		|| debut + n > d->trame + 2 * DUEL_FENETRE + 2 * DUEL_DELAI_MAX + 2)
		return;
	if (p[5] == GENRE_DEPART)
	{
		d->parti = 1;
		return;
	}
	if (p[5] != GENRE_ENTREES)
		return;
	if (recues > d->recues)
		d->recues = recues;
	/* un paquet doublé par un plus récent n'apprend plus rien sur le temps */
	if (!d->entendu || (int32_t)(heure - d->autre_heure) > 0)
	{
		const int nouveau = !d->entendu;
		d->autre_heure = heure;
		d->derniere_nouvelle = maintenant;
		d->entendu = 1;
		if (echo)
		{
			const int32_t ping = (int32_t)(maintenant - echo);
			if (ping >= 0 && ping < 10000)
				d->bilan.ping_ms = d->bilan.ping_ms < 0 ? ping : (7 * d->bilan.ping_ms + ping + 4) / 8;
		}
		d->autre_trame = trame;
		d->autre_quand = maintenant;
		const double autre = (int16_t)(uint16_t)lire(p + 22, 2) / 16.0;
		d->avance_autre = nouveau ? autre : 0.9 * d->avance_autre + 0.1 * autre;
	}
	for (uint32_t i = 0; i < n; i++)
	{
		const uint32_t t = debut + i;
		if (t != d->autre_fin)
			continue;
		const uint16_t e = (uint16_t)(lire(p + ENTETE + 2 * i, 2) & BITS_JOUEUR);
		d->autre[t % ANNEAU] = e;
		d->autre_fin++;
		if (t < d->trame && d->posee[t % ANNEAU] != e && t < d->fausse)
			d->fausse = t;
	}
	if (controle > d->controle_trame)
	{
		d->controle_trame = controle;
		d->controle_fait = 0;
		d->controle = lire(p + 36, 8);
	}
}

/* ---- le tour ---- */

/* Compare l'empreinte reçue quand la trame est sûre ici aussi ; rend 1 si elles diffèrent */
static int controler(duel *d)
{
	const uint32_t k = d->controle_trame;
	if (!k || d->controle_fait || k >= derniere_sure(d))
		return 0;
	d->controle_fait = 1;
	if (k <= d->debut || k + ANNEAU <= d->trame + 1)
		return 0;
	if (d->empreintes[k % ANNEAU] != d->controle)
	{
		d->bilan.ecart_trame = k;
		return 1;
	}
	d->bilan.controles++;
	return 0;
}

duel_tour_fait duel_tour(duel *d, uint32_t entree, uint32_t maintenant)
{
	const double periode = 1000.0 / d->c.machine->frequence_trames;
	if (d->casse)
		return DUEL_ERREUR;
	if (d->parti)
		return DUEL_FINI;
	if (d->fausse != UINT32_MAX && corriger(d) != 0)
	{
		d->casse = 1;
		return DUEL_ERREUR;
	}
	for (const uint32_t sure = derniere_sure(d); d->sure < sure; )
	{
		d->sure++;
		if (d->c.trame_sure)
			d->c.trame_sure(d->c.contexte, d->sure);
	}
	if (controler(d))
		return DUEL_ECART;
	if (maintenant - d->derniere_nouvelle > DUEL_SILENCE_MS)
		return DUEL_PERDU;
	if (d->entendu)
	{
		/* où en est l'autre en ce moment : sa trame, plus le temps de son paquet et celui passé depuis */
		const double ping = d->bilan.ping_ms > 0 ? d->bilan.ping_ms : 0;
		const double autre = d->autre_trame + (ping / 2 + (double)(maintenant - d->autre_quand)) / periode;
		d->avance_ici = 0.9 * d->avance_ici + 0.1 * ((double)d->trame - autre);
	}
	if (d->trame >= d->autre_fin + DUEL_FENETRE)
	{
		d->bilan.attentes_reseau++;
		envoyer(d, GENRE_ENTREES, maintenant);
		return DUEL_ATTEND;
	}
	/* en avance sur l'autre : une trame d'attente, de loin en loin, partage les retours en arrière entre les deux */
	d->derniere_attente++;
	/* (les cinq premières secondes, l'écran de démarrage : l'écart du départ se rend vite, avant que quelqu'un joue) */
	if (d->entendu && d->derniere_attente >= (d->trame < 300 ? 6 : 20) && d->avance_ici - d->avance_autre > 2.0)
	{
		d->derniere_attente = 0;
		d->avance_ici -= 1;
		d->bilan.attentes_avance++;
		envoyer(d, GENRE_ENTREES, maintenant);
		return DUEL_ATTEND;
	}
	d->ici[d->ici_fin % ANNEAU] = (uint16_t)(entree & BITS_JOUEUR);
	d->ici_fin++;
	envoyer(d, GENRE_ENTREES, maintenant);
	if (jouer(d, 0, 1) != 0)
	{
		d->casse = 1;
		return DUEL_ERREUR;
	}
	return DUEL_JOUEE;
}

/* ---- le début et la fin ---- */

duel *duel_creer(const duel_config *c, uint32_t maintenant)
{
	if (!c->machine->empreinte || !frontal_coeur_etat_taille() || c->delai < 0 || c->delai > DUEL_DELAI_MAX)
		return NULL;
	duel *d = (duel *)calloc(1, sizeof(*d));
	if (!d)
		return NULL;
	d->c = *c;
	d->debut = d->trame = d->sure = frontal_coeur_numero();
	d->autre_fin = d->recues = d->debut;
	d->ici_fin = d->debut + (uint32_t)c->delai;     /* les trames du délai : rien d'appuyé (calloc) */
	d->fausse = UINT32_MAX;
	d->derniere_nouvelle = maintenant;
	d->bilan.ping_ms = -1;
	return d;
}

void duel_detruire(duel *d)
{
	if (!d)
		return;
	if (d->c.machine->sans_image)
		d->c.machine->sans_image(d->c.machine->contexte, 0);
	for (int i = 0; i < PLACES; i++)
		free(d->places[i].octets);
	free(d);
}

uint32_t duel_trame_de_l_entree(const duel *d)
{
	return d->ici_fin;
}

void duel_quitter(duel *d)
{
	envoyer(d, GENRE_DEPART, 0);
}

void duel_lire_bilan(const duel *d, duel_bilan *b)
{
	*b = d->bilan;
	b->trame = d->trame;
	b->sure = d->sure;
}
