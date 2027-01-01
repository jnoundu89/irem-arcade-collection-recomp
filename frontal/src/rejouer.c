/*
 * frontal : le rejeu d'un scénario de l'oracle par le coeur du frontal (rejouer.h), et le main d'un jeu décrit en données.
 * Copyright (c) 2026, Mudora. GPL-3.0.
 *
 * Il tient les actions press, hold, release, dip et end de arcrecomp/oracle/commun.lua.
 */
#include "frontal/rejouer.h"

#include "frontal/coeur.h"
#include "frontal/duel_essai.h"
#include "frontal/etat.h"
#include "frontal/frontal.h"
#include "frontal/infos.h"
#include "frontal/recettes.h"
#include "frontal/reglages.h"
#include "frontal/rembobinage.h"
#include "frontal/succes.h"

#include <SDL.h>
#include <stdbool.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct { long trame, relache; int entree; } appui;    /* -1 : jamais */
typedef struct { long trame; uint32_t bit; int leve; } dip_change;
typedef struct { long trame, fin; uint32_t adresse; uint8_t valeur; } octet_pose;      /* posé à chaque trame, de l'une à l'autre (fin exclue) */

static const rejouer_carte *carte;

static const struct { const char *nom; int joueur; uint32_t bit; } ENTREES[] = {    /* joueur 2 : la carte */
	{ "up1", 0, FRONTAL_HAUT }, { "down1", 0, FRONTAL_BAS }, { "left1", 0, FRONTAL_GAUCHE }, { "right1", 0, FRONTAL_DROITE },
	{ "a1", 0, FRONTAL_BOUTON1 }, { "b1", 0, FRONTAL_BOUTON2 }, { "c1", 0, FRONTAL_BOUTON3 }, { "coin1", 0, FRONTAL_PIECE }, { "start1", 0, FRONTAL_DEPART },
	{ "up2", 1, FRONTAL_HAUT }, { "down2", 1, FRONTAL_BAS }, { "left2", 1, FRONTAL_GAUCHE }, { "right2", 1, FRONTAL_DROITE },
	{ "a2", 1, FRONTAL_BOUTON1 }, { "b2", 1, FRONTAL_BOUTON2 }, { "c2", 1, FRONTAL_BOUTON3 }, { "coin2", 1, FRONTAL_PIECE }, { "start2", 1, FRONTAL_DEPART },
	{ "service", 2, FRONTAL_SERVICE }, { "test", 2, FRONTAL_TEST },
};
enum { N_ENTREES = sizeof(ENTREES) / sizeof(ENTREES[0]) };

/* Comme l'oracle : un relâchement éteint l'entrée, même si un second appui la tenait encore */
static void entrees_a(const appui *appuis, size_t n, long trame, bool *actives)
{
	size_t i;

	for (i = 0; i < n; i++)
		if (appuis[i].relache == trame)
			actives[appuis[i].entree] = false;
	for (i = 0; i < n; i++)
		if (appuis[i].trame == trame)
			actives[appuis[i].entree] = true;
}

static uint64_t empreinte(const uint8_t *p, size_t n)
{
	uint64_t h = 0xcbf29ce484222325u;
	size_t i;
	int k;

	for (i = 0; i + 8 <= n; i += 8)             /* n est un multiple de 64 ici : pas de reste */
	{
		uint64_t v = 0;

		for (k = 7; k >= 0; k--)
			v = v << 8 | p[i + (size_t)k];
		h = (h ^ v) * 0x100000001b3u;
	}
	return h;
}

static void noter_image(FILE *f, const frontal_machine *m, uint32_t trame, const uint32_t *image)
{
	fprintf(f, "%u %d %d %016llx\n", (unsigned)trame, m->largeur, m->hauteur,
		(unsigned long long)empreinte((const uint8_t *)image, (size_t)m->largeur * (size_t)m->hauteur * 4));
}

/* ---- les épreuves de l'état : toutes les 'pas' trames, l'état est pris, ESSAI_TRAMES trames sont jouées avec d'autres entrées,
 * puis il est remis (genre etat ou rembobinage) ; ou l'état passe par un fichier et la borne en repart (disque). Le reste du
 * scénario doit rester égal à MAME ---- */

#define ESSAI_TRAMES 5

static int rejouer_trame(void)
{
	int code;

	return frontal_coeur_trame(&code) ? 0 : -1;
}

static void jeter_le_son(const frontal_machine *m)
{
	static float x[4096];

	while (m->son(m->contexte, x, sizeof(x) / sizeof(x[0])))
		;
}

static int fichier_ecrire(const frontal_machine *m, const char *chemin, uint32_t trame, char *erreur, size_t taille_erreur)
{
	frontal_sections s;
	frontal_etat_entete t;
	size_t taille = 0;
	uint8_t *bloc;
	int code;

	sections_ouvrir(&s);
	m->disque_ecrire(m->contexte, &s);
	bloc = sections_prendre(&s, &taille);
	memset(&t, 0, sizeof(t));
	snprintf(t.jeu, sizeof(t.jeu), "%s", m->cle);
	t.version_machine = m->version_disque;
	t.trame = trame;
	code = bloc ? etat_fichier_ecrire(chemin, &t, m->image(m->contexte), m->largeur, m->hauteur, bloc, taille, erreur,
		taille_erreur) : -1;
	free(bloc);
	return code;
}

static int fichier_reprendre(const frontal_machine *m, const char *chemin, uint32_t dsw, uint32_t *trame, char *erreur,
	size_t taille_erreur)
{
	frontal_etat_entete t;
	size_t taille = 0;
	uint8_t *bloc = etat_fichier_lire(chemin, m->cle, &t, &taille, erreur, taille_erreur);
	int code;

	if (!bloc)
		return -1;
	*trame = t.trame;
	code = frontal_coeur_ouvrir_reprise(m, dsw, bloc, taille, erreur, taille_erreur);
	free(bloc);
	return code;
}

/* Va au point de reprise demandé et y écrit l'état ; la borne y reste arrêtée */
static int sauver_au_point(const frontal_machine *m, const char *chemin, uint32_t trame, char *erreur, size_t taille_erreur)
{
	int code;

	if (!frontal_coeur_demander_reprise() || !frontal_coeur_trame(&code) || !frontal_coeur_au_point_de_reprise())
	{
		snprintf(erreur, taille_erreur, "la borne n'est pas passée par son point de reprise");
		return -1;
	}
	return fichier_ecrire(m, chemin, trame, erreur, taille_erreur);
}

static int eprouver(const frontal_machine *m, const char *genre, const char *sortie, uint32_t trame, uint32_t dsw, char *erreur,
	size_t taille_erreur)
{
	static uint32_t alea = 1;
	static uint8_t *tampon;
	const size_t taille = frontal_coeur_etat_taille();
	char chemin[1024];
	uint32_t relue;
	int i;

	snprintf(erreur, taille_erreur, "l'état n'a pas été pris ou remis");
	if (!strcmp(genre, "disque"))
	{
		snprintf(chemin, sizeof(chemin), "%s/essai.etat", sortie);
		return sauver_au_point(m, chemin, trame, erreur, taille_erreur) != 0
			|| fichier_reprendre(m, chemin, dsw, &relue, erreur, taille_erreur) != 0 || relue != trame;
	}
	if (!strcmp(genre, "etat") && (!(tampon = (uint8_t *)realloc(tampon, taille)) || frontal_coeur_etat_sauver(tampon, taille) != 0))
		return -1;
	for (i = 0; i < ESSAI_TRAMES; i++)
	{
		uint32_t bits[2];

		if (rejouer_trame() != 0)
			return -1;
		jeter_le_son(m);
		alea = alea * 1664525u + 1013904223u;
		bits[0] = alea >> 8 & 0xFFu;
		bits[1] = alea >> 16 & 0xFFu;
		m->entrees(m->contexte, bits, 0);
		if (strcmp(genre, "etat"))
			rembobinage_retenir();
	}
	if (!strcmp(genre, "etat"))
		return frontal_coeur_etat_restaurer(tampon, taille);
	for (i = 0; i < ESSAI_TRAMES; i++)
		if (rembobinage_reculer(rejouer_trame) != 0)
			return -1;
	return 0;
}

static int option_nombre(const char *const *o, const char *nom)
{
	for (; *o; o += 2)
		if (!strcmp(o[0], nom))
			return atoi(o[1]);
	return 0;
}

static const char *option_texte(const char *const *o, const char *nom)
{
	for (; *o; o += 2)
		if (!strcmp(o[0], nom))
			return o[1];
	return NULL;
}

/* ---- l'épreuve du duel : chaque joueur donne les entrées du scénario pour la trame où elles vaudront ; chacun écrit ses images et
 * son son, à comparer à MAME ---- */

typedef struct { const frontal_machine *m; uint32_t *bits[2]; uint32_t fin; FILE *images[2], *son[2]; } duel_rejoue;

static void son_ecrire(FILE *f, const float *x, size_t n)
{
	size_t k;

	for (k = 0; k < n; k++)
	{
		const int16_t e = carte->en_16bits(x[k]);

		fputc(e & 0xFF, f);
		fputc(e >> 8 & 0xFF, f);
	}
}

static uint32_t duel_entree(void *c, int joueur, uint32_t trame)
{
	const duel_rejoue *d = (const duel_rejoue *)c;

	return trame < d->fin ? d->bits[joueur][trame] : 0;
}

static void duel_trame(void *c, int joueur, uint32_t trame, const uint32_t *image, const float *son, size_t n)
{
	const duel_rejoue *d = (const duel_rejoue *)c;

	son_ecrire(d->son[joueur], son, n);
	if (trame < d->fin)
		noter_image(d->images[joueur], d->m, trame, image);
}

/* 'reseau' : graine,latence,gigue,pertes %,doublons %,dérive en millièmes,délai 1,délai 2,trame et ms de la coupure,trame faussée,
 * toutes les images (0 ou 1), l'octet faussé (dans la RAM) */
static int rejouer_duel(const frontal_machine *m, const char *reseau, const appui *appuis, size_t n, long fin, const char *sortie,
	uint32_t dsw)
{
	bool actives[N_ENTREES] = { false };
	double v[13] = { 1 };
	const char *hote = NULL;
	const int en_ligne = !strncmp(reseau, "ligne:", 6);
	duel_essai_config c;
	duel_rejoue d;
	char chemin[1024];
	int i, j, code;
	long t;

	memset(&c, 0, sizeof(c));
	memset(&d, 0, sizeof(d));
	/* ligne:PORT,VITESSE,DÉLAI héberge ; ligne:0,VITESSE,DÉLAI,ADRESSE rejoint (l'autre joueur est un autre processus) */
	if (en_ligne)
		reseau += 6;
	for (i = 0; i < (en_ligne ? 3 : 13) && *reseau; i++)
	{
		char *suite;

		v[i] = strtod(reseau, &suite);
		reseau = *suite ? suite + 1 : suite;
	}
	d.m = m;
	d.fin = (uint32_t)fin;
	for (j = 0; j < 2; j++)
	{
		d.bits[j] = (uint32_t *)calloc((size_t)fin + 1, sizeof(uint32_t));
		snprintf(chemin, sizeof(chemin), "%s/%d/images.txt", sortie, j);
		d.images[j] = fopen(chemin, "w");
		snprintf(chemin, sizeof(chemin), "%s/%d/son.raw", sortie, j);
		d.son[j] = fopen(chemin, "wb");
		if (!d.bits[j] || !d.images[j] || !d.son[j])
			return fprintf(stderr, "rejeu : %s : impossible d'écrire\n", sortie), 2;
	}
	for (t = 1; t < fin; t++)
	{
		entrees_a(appuis, n, t, actives);
		for (i = 0; i < N_ENTREES; i++)
			if (actives[i] && ENTREES[i].joueur == 2)
				return fprintf(stderr, "duel : ce scénario touche Service ou Test (trame %ld), que le duel n'envoie pas\n", t), 2;
			else if (actives[i])
				d.bits[ENTREES[i].joueur][t] |= ENTREES[i].bit;
	}
	c.machine = m;
	c.dsw = dsw;
	c.fin = d.fin;
	if (en_ligne && *reseau)
		hote = reseau;
	c.graine = (uint32_t)v[0];
	c.latence_ms = v[1];
	c.gigue_ms = v[2];
	c.pertes = v[3] / 100;
	c.doublons = v[4] / 100;
	c.derive = v[5] / 1000;
	c.delais[0] = (int)v[6];
	c.delais[1] = (int)v[7];
	c.coupure_trame = (uint32_t)v[8];
	c.coupure_ms = (uint32_t)v[9];
	c.fausser = (uint32_t)v[10];
	c.adresse = 0xFF0000u + (uint32_t)v[12];
	c.toutes_images = (int)v[11];
	c.contexte = &d;
	c.entree = duel_entree;
	c.trame = duel_trame;
	if (en_ligne)
		c.delais[0] = c.delais[1] = (int)v[2];
	code = en_ligne ? duel_essayer_en_ligne(&c, hote, (int)v[0], v[1]) : duel_essayer(&c);
	for (j = 0; j < 2; j++)
	{
		code |= fclose(d.images[j]) | fclose(d.son[j]);
		free(d.bits[j]);
	}
	return code;
}

/* ---- la fiche dans un rejeu : --recettes depart=N,vies_infinies=oui... pose l'entraînement (les clés du fichier des réglages) ;
 * --journal-succes FICHIER note les évènements et les succès ---- */

static frontal_fiche fiche;
static frontal_reglages reglages_fiche;
static int fiche_active;
static FILE *journal;

static int fiche_ouvrir(const frontal_machine *m, const char *texte, const char *sortie, const char *const *options)
{
	frontal_contexte_reglages contexte = { m, &fiche, NULL };
	const char *recettes = option_texte(options, "--recettes"), *succes = option_texte(options, "--journal-succes");
	char erreur[300], liste[512], *cle;

	if (!recettes && !succes)
		return 0;
	if (fiche_lire(&fiche, texte, erreur, sizeof(erreur)) != 0)
		return fprintf(stderr, "fiche : %s\n", erreur), 2;
	fiche_active = 1;
	reglages_brancher(&contexte);
	recettes_defaut(&reglages_fiche.entrainement);
	recettes_brancher(m, &fiche);
	infos_brancher(m, &fiche);
	snprintf(liste, sizeof(liste), "%s", recettes ? recettes : "");
	for (cle = strtok(liste, ","); cle; cle = strtok(NULL, ","))
	{
		char *valeur = strchr(cle, '=');

		if (valeur)
			*valeur++ = 0;
		if (!valeur || reglages_lire_entrainement(&reglages_fiche, cle, valeur) != 0)
			return fprintf(stderr, "--recettes : « %s » refusé\n", cle), 2;
	}
	if (!succes)
		return 0;
	if (succes_brancher(m, texte, sortie, erreur, sizeof(erreur)) != 0 || !(journal = fopen(succes, "w")))
		return fprintf(stderr, "--journal-succes : %s\n", erreur), 2;
	succes_journal(journal);
	succes_mise_sous_tension();
	return 0;
}

static void fiche_trame(const frontal_machine *m, uint32_t numero)
{
	if (!fiche_active)
		return;
	recettes_trame(&reglages_fiche.entrainement, numero);
	if (journal)
		succes_trame(numero, recettes_partie_commence(), m->dsw_repos);
}

/* Pour mesurer les sons d'un jeu : --son-commandes TRAME:COMMANDE,... les envoie comme le jukebox ; --ram ADRESSE:TAILLE:FICHIER y écrit
 * ce morceau de la mémoire à chaque trame, bout à bout */
static void ecouter(const frontal_machine *m, const char *const *options, uint32_t numero)
{
	static FILE *f;
	const char *p = option_texte(options, "--son-commandes"), *ram = option_texte(options, "--ram");
	char *fin, chemin[1024];

	for (; p && *p; p += strcspn(p, ","), p += *p == ',')
	{
		const unsigned long t = strtoul(p, &fin, 0);

		if (*fin == ':' && t == numero && m->son_commande)
			m->son_commande(m->contexte, (uint8_t)strtoul(fin + 1, NULL, 0));
	}
	unsigned debut, taille, k;
	if (!ram || sscanf(ram, "%x:%x:%1023s", &debut, &taille, chemin) != 3 || (!f && !(f = fopen(chemin, "wb"))))
		return;
	for (k = 0; k < taille; k++)
		fputc(m->lire(m->contexte, debut + k), f);
	fflush(f);
}

static int rejouer(const frontal_machine *m, const char *texte_fiche, const char *scenario, const char *sortie, const char *roms, uint32_t dsw,
	const char *const *options)
{
	dip_change dips[32];
	size_t n_dips = 0, n_poses = 0;
	octet_pose *poses = NULL;
	static float son[8192];
	bool actives[N_ENTREES] = { false };
	appui *appuis = NULL;
	size_t n = 0, i;
	long derniere = 0, fin = 0;
	char ligne[512], chemin[1024], erreur[512];
	uint32_t numero;
	int code = 0;
	const char *genre = option_texte(options, "--essai"), *reprise = option_texte(options, "--reprendre"),
		*vers = option_texte(options, "--sauver-vers");
	const uint32_t pas = (uint32_t)option_nombre(options, "--pas"), sauver = (uint32_t)option_nombre(options, "--sauver");
	uint32_t depuis = 0, essais = 0;
	FILE *f = fopen(scenario, "r"), *f_images, *f_son;

	if (!f)
		return fprintf(stderr, "scénario illisible : %s\n", scenario), 2;
	while (fgets(ligne, sizeof(ligne), f))
	{
		char quand[32], action[32], nom[32] = "";
		int duree = 4, e;                       /* celle de l'oracle quand la ligne n'en dit rien */
		long t;

		ligne[strcspn(ligne, "#")] = 0;
		if (sscanf(ligne, "%31s %31s %31s %d", quand, action, nom, &duree) < 2)
			continue;
		derniere = t = quand[0] == '+' ? derniere + atol(quand + 1) : atol(quand);
		if (!strcmp(action, "end"))
		{
			fin = t;
			continue;
		}
		if (!strcmp(action, "dip"))             /* dip BLOC COMMUTATEUR on|off : « on » met le bit à 0 */
		{
			char etat[8] = "";

			if (n_dips == sizeof(dips) / sizeof(dips[0]) || sscanf(ligne, "%*s %*s %*s %d %7s", &duree, etat) != 2)
				return fprintf(stderr, "rejeu : ligne non tenue : %s", ligne), 2;
			dips[n_dips++] = (dip_change){ t, 1u << (8 * (atoi(nom) - 1) + duree - 1), !strcmp(etat, "off") };
			continue;
		}
		if (!strcmp(action, "poke") || !strcmp(action, "tenir"))        /* ADRESSE OCTET, en hexadécimal, comme l'oracle ; tenir : à chaque trame */
		{
			unsigned a, v;

			poses = (octet_pose *)realloc(poses, (n_poses + 1) * sizeof(*poses));
			if (!poses || sscanf(ligne, "%*s %*s %x %x", &a, &v) != 2 || v > 0xFF)
				return fprintf(stderr, "rejeu : ligne non tenue : %s", ligne), 2;
			poses[n_poses++] = (octet_pose){ t, action[0] == 't' ? LONG_MAX : t + 1, a, (uint8_t)v };
			continue;
		}
		if (!strcmp(action, "lacher"))
		{
			for (i = 0; i < n_poses; i++)
				if (poses[i].adresse == strtoul(nom, NULL, 16) && poses[i].fin == LONG_MAX)
					poses[i].fin = t;
			continue;
		}
		for (e = 0; e < N_ENTREES && strcmp(ENTREES[e].nom, nom); e++)
			;
		if (e == N_ENTREES)
			return fprintf(stderr, "rejeu : ligne non tenue : %s", ligne), 2;
		appuis = (appui *)realloc(appuis, (n + 1) * sizeof(*appuis));
		if (!appuis)
			return 2;
		if (!strcmp(action, "press"))
			appuis[n++] = (appui){ t, t + duree, e };
		else if (!strcmp(action, "hold"))
			appuis[n++] = (appui){ t, -1, e };
		else if (!strcmp(action, "release"))
			appuis[n++] = (appui){ -1, t, e };
		else
			return fprintf(stderr, "rejeu : action non tenue : %s\n", action), 2;
	}
	fclose(f);
	if (m->charger(m->contexte, roms, erreur, sizeof(erreur)) != 0)
		return fprintf(stderr, "%s\n", erreur), 2;
	if (fiche_ouvrir(m, texte_fiche, sortie, options) != 0)
		return 2;
	if (option_texte(options, "--duel") && n_poses)
		return fprintf(stderr, "duel : ce scénario écrit en mémoire, ce que le duel n'envoie pas\n"), 2;
	if (option_texte(options, "--duel"))
		return rejouer_duel(m, option_texte(options, "--duel"), appuis, n, fin, sortie, dsw);
	snprintf(chemin, sizeof(chemin), "%s/images.txt", sortie);
	f_images = fopen(chemin, "w");
	snprintf(chemin, sizeof(chemin), "%s/son.raw", sortie);
	f_son = fopen(chemin, "wb");
	if (!f_images || !f_son || (!reprise && frontal_coeur_ouvrir(m, dsw) != 0))
		return fprintf(stderr, "rejeu : %s : impossible d'écrire ou de démarrer\n", sortie), 2;
	if (reprise && fichier_reprendre(m, reprise, dsw, &depuis, erreur, sizeof(erreur)) != 0)
		return fprintf(stderr, "rejeu : %s\n", erreur), 2;
	/* (repris) les entrées tenues à cette trame, comme si le scénario avait été joué depuis le début */
	for (numero = 1; numero <= depuis; numero++)
		entrees_a(appuis, n, (long)numero, actives);
	if (genre && !strcmp(genre, "rembobinage") && rembobinage_ouvrir(m, 60, 32u << 20) != 0)
		return fprintf(stderr, "rejeu : pas de rembobinage\n"), 2;
	while ((numero = frontal_coeur_trame(&code)) != 0)
	{
		uint32_t bits[3] = { 0, 0, 0 };
		size_t k, pris;

		while ((pris = m->son(m->contexte, son, sizeof(son) / sizeof(son[0]))) != 0)
			for (k = 0; k < pris; k++)
			{
				const int16_t x = carte->en_16bits(son[k]);

				fputc(x & 0xFF, f_son);
				fputc(x >> 8 & 0xFF, f_son);
			}
		if (carte->image_mame && numero > 1)
			noter_image(f_images, m, numero - 1, carte->image_mame());
		if ((long)numero >= fin)
			break;
		if (!carte->image_mame)
			noter_image(f_images, m, numero, m->image(m->contexte));
		entrees_a(appuis, n, (long)numero, actives);
		for (i = 0; i < N_ENTREES; i++)
			if (actives[i])
				bits[ENTREES[i].joueur] |= ENTREES[i].bit;
		m->entrees(m->contexte, bits, bits[2]);
		for (k = 0; k < n_poses; k++)
			if (poses[k].trame <= (long)numero && (long)numero < poses[k].fin
				&& m->ecrire(m->contexte, poses[k].adresse, poses[k].valeur) != 0)
				return fprintf(stderr, "rejeu : %06X n'est pas en RAM\n", (unsigned)poses[k].adresse), 2;
		ecouter(m, options, numero);
		fiche_trame(m, numero);
		for (i = 0; i < n_dips; i++)
			if (dips[i].trame == (long)numero)
				m->poser_dsw(m->contexte, dsw = dips[i].leve ? dsw | dips[i].bit : dsw & ~dips[i].bit);
		if (genre && !strcmp(genre, "rembobinage"))
			rembobinage_retenir();
		if (genre && pas && numero % pas == 0)
		{
			if (eprouver(m, genre, sortie, numero, dsw, erreur, sizeof(erreur)) != 0)
				return fprintf(stderr, "rejeu, trame %u : %s\n", (unsigned)numero, erreur), 2;
			essais++;
		}
		if (vers && numero == sauver)
		{
			if (sauver_au_point(m, vers, numero, erreur, sizeof(erreur)) != 0)
				return fprintf(stderr, "rejeu : %s\n", erreur), 2;
			break;
		}
	}
	frontal_coeur_fermer();
	free(appuis);
	free(poses);
	code |= fclose(f_images) | fclose(f_son) | (journal ? fclose(journal) : 0);
	printf("vblank=%u essais=%u état=%zu\n", (unsigned)numero, (unsigned)essais, m->etat_taille(m->contexte));
	return code ? code : frontal_coeur_pile_max() > FRONTAL_PILE_NORMALE ? 5 : 0;      /* (la pile qui grandit : coeur.h) */
}

int rejouer_ou_lancer(const rejouer_carte *c, const jeu_decrit *j, int argc, char *argv[])
{
	const frontal_machine *m = c->machine(j);
	const frontal_jeu jeu = { m, j->fiche, NULL, NULL };
	const char *scenario = NULL, *sortie = ".", *roms = NULL;
	const char *options[17] = { NULL };
	char chemin[1024];
	uint32_t dsw = j->dsw_repos;
	int n_options = 0;
	int i;

	for (i = 1; i + 1 < argc; i++)
	{
		if (!strcmp(argv[i], "--scenario")) scenario = argv[i + 1];
		else if (!strcmp(argv[i], "--sortie")) sortie = argv[i + 1];
		else if (!strcmp(argv[i], "--roms")) roms = argv[i + 1];
		else if (!strcmp(argv[i], "--dsw")) dsw = (uint32_t)strtoul(argv[i + 1], NULL, 16);
		else if (strstr("--essai --pas --sauver --sauver-vers --reprendre --duel --recettes --journal-succes --son-commandes --ram", argv[i]) && argv[i][0] == '-' && n_options < 16)
		{
			options[n_options++] = argv[i];
			options[n_options++] = argv[i + 1];
		}
	}
	carte = c;
	if (!scenario)
		return frontal_lancer(&jeu, argc, argv);
	if (!roms)
	{
		frontal_chemin_roms(m, NULL, chemin, sizeof(chemin));
		roms = chemin;
	}
	return rejouer(m, j->fiche, scenario, sortie, roms, dsw, options);
}
