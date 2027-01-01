/*
 * frontal : la partie en ligne par adresse (voir en_ligne.h).
 * Copyright (c) 2026, Mudora. GPL-3.0.
 *
 * Un paquet d'accueil, en petit-boutiste, 32 octets : signature (4), version (1), genre (1), session tirée par celui qui rejoint
 * (2), interrupteurs (4), raison du refus (4), empreinte du jeu (8), empreinte de sa version (8).
 */
#if !defined(_WIN32) && !defined(_POSIX_C_SOURCE)
#define _POSIX_C_SOURCE 200112L
#endif
#include "frontal/en_ligne.h"
#include "frontal/salon.h"

#ifdef _WIN32
#include <winsock2.h>
#include <ws2tcpip.h>
typedef SOCKET prise_t;
typedef int longueur_t;
#define AUCUNE INVALID_SOCKET
#define fermer_prise closesocket
#else
#include <arpa/inet.h>
#include <fcntl.h>
#include <netdb.h>
#include <netinet/in.h>
#include <sys/socket.h>
#include <unistd.h>
typedef int prise_t;
typedef socklen_t longueur_t;
#define AUCUNE (-1)
#define fermer_prise close
#endif

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define SIGNATURE 0x49414344u
#define VERSION 1
#define TAILLE 32
#define APPEL_MS 200
#define SANS_REPONSE_MS 15000

#define MIROIR_MS 500                   /* une demande STUN toutes les demi-secondes, quatre secondes au plus */
#define MIROIR_FIN_MS 4000
#define MIROIR_GARDE_MS 15000           /* salon ouvert : une demande de temps en temps garde l'ouverture de la box */
#define SONDE_MS 1500                   /* l'hôte demande au service si quelqu'un est venu */
#define SONDES_RATEES 8
#define CHEMINS 3

/* PERCE : l'hôte vers l'invité, pour ouvrir sa box ; personne n'y répond */
enum { BONJOUR = 1, BIENVENUE, REFUS, PERCE };

enum { SANS_SALON, S_NOM, S_MIROIR, S_DEMANDE, S_OUVERT, S_APPEL };

static struct {
	en_ligne_etape etape;
	en_ligne_fin raison;
	const frontal_machine *machine;
	prise_t prise;
	int ouverte, joueur;
	struct sockaddr_in autre;
	uint16_t session;
	uint32_t dsw, depuis, dernier_appel;
	duel *duel;
	duel_bilan bilan;                   /* celui de la dernière partie, une fois finie */
	struct {
		int etape, n, ratees, demande;    /* demande : une réponse du service est attendue */
		char service[200], code[16], secret[40], publique[32];
		struct sockaddr_in miroir, chemins[CHEMINS];
		uint8_t tirage[12];
		uint32_t depuis, dernier;
	} s;
} l;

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

static uint64_t empreinte(const char *texte)
{
	uint64_t h = 0xcbf29ce484222325u;
	for (; *texte; texte++)
		h = (h ^ (uint8_t)*texte) * 0x100000001b3u;
	return h;
}

/* ---- la prise ---- */

static int reseau_pret(void)
{
#ifdef _WIN32
	static int pret;
	WSADATA d;
	if (!pret)
		pret = WSAStartup(MAKEWORD(2, 2), &d) == 0;
	return pret;
#else
	return 1;
#endif
}

static int ouvrir(int port)
{
	struct sockaddr_in ici;
	if (!reseau_pret() || (l.prise = socket(AF_INET, SOCK_DGRAM, 0)) == AUCUNE)
		return -1;
	l.ouverte = 1;
	memset(&ici, 0, sizeof(ici));
	ici.sin_family = AF_INET;
	ici.sin_addr.s_addr = htonl(INADDR_ANY);
	ici.sin_port = htons((uint16_t)port);
#ifdef _WIN32
	u_long oui = 1;
	const int sans_attendre = ioctlsocket(l.prise, FIONBIO, &oui) == 0;
#else
	const int sans_attendre = fcntl(l.prise, F_SETFL, O_NONBLOCK) == 0;
#endif
	return sans_attendre && bind(l.prise, (const struct sockaddr *)&ici, sizeof(ici)) == 0 ? 0 : -1;
}

static void fermer(void)
{
	if (l.ouverte)
		fermer_prise(l.prise);
	l.ouverte = 0;
}

static void poster(const struct sockaddr_in *a, const uint8_t *octets, size_t taille)
{
	/* (un envoi refusé est un paquet perdu : le suivant porte tout) */
	(void)sendto(l.prise, (const char *)octets, (int)taille, 0, (const struct sockaddr *)a, sizeof(*a));
}

/* Un paquet arrivé ; -1 : plus rien. Un ancien envoi que personne n'écoutait revient en erreur sous Windows : on continue. */
static int prendre(uint8_t *octets, size_t taille, struct sockaddr_in *de)
{
	for (int essais = 0; essais < 64; essais++)
	{
		longueur_t n = sizeof(*de);
		const int lu = (int)recvfrom(l.prise, (char *)octets, (int)taille, 0, (struct sockaddr *)de, &n);
		if (lu >= 0)
			return lu;
#ifdef _WIN32
		if (WSAGetLastError() == WSAEWOULDBLOCK)
#endif
			return -1;
	}
	return -1;
}

static int meme(const struct sockaddr_in *a, const struct sockaddr_in *b)
{
	return a->sin_addr.s_addr == b->sin_addr.s_addr && a->sin_port == b->sin_port;
}

/* ---- l'accueil ---- */

static void dire(const struct sockaddr_in *a, int genre, uint16_t session, en_ligne_fin raison)
{
	uint8_t p[TAILLE];
	ecrire(p, SIGNATURE, 4);
	p[4] = VERSION;
	p[5] = (uint8_t)genre;
	ecrire(p + 6, session, 2);
	ecrire(p + 8, l.dsw, 4);
	ecrire(p + 12, (uint64_t)raison, 4);
	ecrire(p + 16, empreinte(l.machine->cle), 8);
	ecrire(p + 24, empreinte(l.machine->version), 8);
	poster(a, p, sizeof(p));
}

static void finir(en_ligne_fin raison)
{
	salon_abandonner();
	/* (le salon d'ici, sans invité : fermé tout de suite ; sinon il s'efface seul) */
	if (l.s.etape == S_OUVERT && l.s.code[0] && l.s.secret[0] && l.etape == EN_LIGNE_HEBERGE)
	{
		char texte[128], url[256];
		snprintf(texte, sizeof(texte), "code=%s\nsecret=%s", l.s.code, l.s.secret);
		snprintf(url, sizeof(url), "%s/v1/fermer", l.s.service);
		if (salon_demander(url, texte) == 0)
			salon_abandonner();
	}
	l.s.etape = SANS_SALON;
	l.s.code[0] = 0;
	if (l.duel)
		duel_lire_bilan(l.duel, &l.bilan);
	duel_detruire(l.duel);
	l.duel = NULL;
	fermer();
	l.etape = EN_LIGNE_RIEN;
	l.raison = raison;
}

static void accueil(const uint8_t *p, int taille, const struct sockaddr_in *de)
{
	if (taille < 6 || lire(p, 4) != SIGNATURE)
		return;
	const int complet = taille == TAILLE && p[4] == VERSION;
	const uint16_t session = taille >= 8 ? (uint16_t)lire(p + 6, 2) : 0;
	if (p[5] == BONJOUR && l.joueur == 0)
	{
		if (!complet)
			dire(de, REFUS, session, EN_LIGNE_AUTRE_VERSION);
		else if (l.etape == EN_LIGNE_HEBERGE && lire(p + 16, 8) != empreinte(l.machine->cle))
			dire(de, REFUS, session, EN_LIGNE_AUTRE_JEU);
		else if (l.etape == EN_LIGNE_HEBERGE && lire(p + 24, 8) != empreinte(l.machine->version))
			dire(de, REFUS, session, EN_LIGNE_AUTRE_VERSION);
		else if (l.etape == EN_LIGNE_HEBERGE)
		{
			l.autre = *de;
			l.session = session;
			l.etape = EN_LIGNE_PRET;
			dire(de, BIENVENUE, session, EN_LIGNE_SANS_RAISON);
		}
		else if (meme(de, &l.autre) && session == l.session)
			dire(de, BIENVENUE, session, EN_LIGNE_SANS_RAISON);     /* (la première réponse s'est perdue) */
		else if (session == l.session && l.s.etape)
			return;                           /* (le même joueur, par un autre chemin : le premier est gardé) */
		else
			dire(de, REFUS, session, EN_LIGNE_OCCUPE);
	}
	else if (l.etape == EN_LIGNE_CHERCHE && p[5] != PERCE && session == l.session && (l.s.etape == S_APPEL || meme(de, &l.autre)))
	{
		l.autre = *de;                      /* (par un salon : le chemin qui a répondu) */
		if (p[5] == REFUS || !complet)
		{
			const uint32_t r = taille >= 16 ? (uint32_t)lire(p + 12, 4) : 0;
			finir(complet && r > EN_LIGNE_SANS_RAISON && r <= EN_LIGNE_PAS_DE_CHEMIN ? (en_ligne_fin)r : EN_LIGNE_AUTRE_VERSION);
		}
		else if (p[5] == BIENVENUE)
		{
			l.dsw = (uint32_t)lire(p + 8, 4);
			l.etape = EN_LIGNE_PRET;
		}
	}
}

/* ---- le salon ---- */

/* Une demande STUN (RFC 8489) : « de quelle adresse te vient ce paquet ? » */
static void miroir_demander(void)
{
	uint8_t p[20] = { 0, 1, 0, 0, 0x21, 0x12, 0xA4, 0x42 };
	memcpy(p + 8, l.s.tirage, 12);
	poster(&l.s.miroir, p, sizeof(p));
}

static void miroir_repond(const uint8_t *p, int n)
{
	if (p[0] != 1 || p[1] != 1 || memcmp(p + 8, l.s.tirage, 12) != 0)
		return;
	for (int i = 20; i + 4 <= n;)
	{
		const int genre = p[i] << 8 | p[i + 1], taille = p[i + 2] << 8 | p[i + 3];
		if (genre == 0x0020 && taille >= 8 && i + 12 <= n && p[i + 5] == 1)      /* XOR-MAPPED-ADDRESS, IPv4 */
		{
			const int port = (p[i + 6] << 8 | p[i + 7]) ^ 0x2112;
			snprintf(l.s.publique, sizeof(l.s.publique), "%d.%d.%d.%d:%d", p[i + 8] ^ 0x21, p[i + 9] ^ 0x12, p[i + 10] ^ 0xA4, p[i + 11] ^ 0x42, port);
			return;
		}
		i += 4 + ((taille + 3) & ~3);
	}
}

static int lire_chemins(char *texte)
{
	l.s.n = 0;
	while (*texte && l.s.n < CHEMINS)
	{
		unsigned a[5];
		char *suite = texte + strcspn(texte, ",");
		if (*suite)
			*suite++ = 0;
		if (sscanf(texte, "%3u.%3u.%3u.%3u:%5u", &a[0], &a[1], &a[2], &a[3], &a[4]) == 5 && a[0] < 224 && a[1] < 256 && a[2] < 256 && a[3] < 256
			&& a[4] < 65536)
		{
			struct sockaddr_in *c = &l.s.chemins[l.s.n++];
			memset(c, 0, sizeof(*c));
			c->sin_family = AF_INET;
			c->sin_addr.s_addr = htonl(a[0] << 24 | a[1] << 16 | a[2] << 8 | a[3]);
			c->sin_port = htons((uint16_t)a[4]);
		}
		texte = suite;
	}
	return l.s.n;
}

static int service_demander(const char *quoi, const char *texte)
{
	char url[256];
	snprintf(url, sizeof(url), "%s/v1/%s", l.s.service, quoi);
	l.s.demande = 1;
	return salon_demander(url, texte);
}

/* Créer ou rejoindre, avec les adresses d'ici : celle d'Internet, puis la maison, puis Tailscale */
static void service_presenter(void)
{
	struct sockaddr_in a;
	longueur_t taille = sizeof(a);
	char ici[2][EN_LIGNE_ADRESSE], adresses[128], une[EN_LIGNE_ADRESSE + 8], texte[SALON_TEXTE];
	size_t n = (size_t)snprintf(adresses, sizeof(adresses), "%s", l.s.publique);
	const int nombre = getsockname(l.prise, (struct sockaddr *)&a, &taille) == 0 ? en_ligne_adresses(ici) : 0;
	for (int i = 0; i < nombre; i++)
	{
		snprintf(une, sizeof(une), "%.15s:%d", ici[i], (int)ntohs(a.sin_port));
		if (!strstr(adresses, une) && n + strlen(une) + 2 < sizeof(adresses))
			n += (size_t)snprintf(adresses + n, sizeof(adresses) - n, "%s%s", n ? "," : "", une);
	}
	snprintf(texte, sizeof(texte), "%s%s%sjeu=%016llx\nversion=%016llx\nadresses=%s", l.joueur ? "code=" : "", l.joueur ? l.s.code : "", l.joueur ? "\n" : "",
		(unsigned long long)empreinte(l.machine->cle), (unsigned long long)empreinte(l.machine->version), adresses);
	if (!n || service_demander(l.joueur ? "rejoindre" : "creer", texte) != 0)
		finir(EN_LIGNE_SERVICE_MUET);
	else
		l.s.etape = S_DEMANDE;
}

/* Une réponse du service qui dit non */
static en_ligne_fin refus_du_service(const char *reponse)
{
	char e[16];
	if (!salon_valeur(reponse, "erreur", e, sizeof(e)))
		return EN_LIGNE_SANS_RAISON;
	return !strcmp(e, "code") ? EN_LIGNE_CODE_FAUX : !strcmp(e, "jeu") ? EN_LIGNE_AUTRE_JEU : !strcmp(e, "version") ? EN_LIGNE_AUTRE_VERSION
		: !strcmp(e, "occupe") ? EN_LIGNE_OCCUPE : EN_LIGNE_SERVICE_MUET;
}

static void salon_suivre(uint32_t t)
{
	char r[SALON_TEXTE], valeur[128];
	int recu;
	switch (l.s.etape)
	{
	case S_NOM:
		if ((recu = salon_reponse(r, sizeof(r))) == 0)
			break;
		if (recu < 0 || !lire_chemins(r))
		{
			service_presenter();              /* (sans miroir : la maison seulement) */
			break;
		}
		l.s.miroir = l.s.chemins[0];
		l.s.etape = S_MIROIR;
		l.s.depuis = t;
		l.s.dernier = t - MIROIR_MS;
		break;
	case S_MIROIR:
		if (l.s.publique[0] || t - l.s.depuis > MIROIR_FIN_MS)
			service_presenter();
		else if (t - l.s.dernier >= MIROIR_MS)
		{
			l.s.dernier = t;
			miroir_demander();
		}
		break;
	case S_DEMANDE:
	{
		if ((recu = salon_reponse(r, sizeof(r))) == 0)
			break;
		const en_ligne_fin non = recu < 0 ? EN_LIGNE_SERVICE_MUET : refus_du_service(r);
		if (non != EN_LIGNE_SANS_RAISON)
			finir(non);
		else if (!l.joueur && salon_valeur(r, "code", l.s.code, sizeof(l.s.code)) && salon_valeur(r, "secret", l.s.secret, sizeof(l.s.secret)))
		{
			l.s.etape = S_OUVERT;
			l.s.depuis = l.s.dernier = t;
			l.s.demande = 0;
		}
		else if (l.joueur && salon_valeur(r, "adresses", valeur, sizeof(valeur)) && lire_chemins(valeur))
		{
			l.s.etape = S_APPEL;
			l.depuis = t;
			l.dernier_appel = t - APPEL_MS;
		}
		else
			finir(EN_LIGNE_SERVICE_MUET);
		break;
	}
	case S_OUVERT:
		if (l.s.demande)
		{
			if ((recu = salon_reponse(r, sizeof(r))) == 0)
				break;
			l.s.demande = 0;
			l.s.ratees = recu < 0 ? l.s.ratees + 1 : 0;
			const en_ligne_fin non = recu > 0 ? refus_du_service(r) : EN_LIGNE_SANS_RAISON;
			if (non == EN_LIGNE_CODE_FAUX || l.s.ratees >= SONDES_RATEES)
				finir(non == EN_LIGNE_CODE_FAUX ? non : EN_LIGNE_SERVICE_MUET);
			else if (recu > 0 && salon_valeur(r, "adresses", valeur, sizeof(valeur)) && lire_chemins(valeur))
			{
				l.s.etape = S_APPEL;
				l.depuis = t;
				l.dernier_appel = t - APPEL_MS;
			}
		}
		else if (t - l.s.dernier >= SONDE_MS)
		{
			snprintf(r, sizeof(r), "code=%s\nsecret=%s", l.s.code, l.s.secret);
			l.s.dernier = t;
			if (service_demander("attendre", r) != 0)
				l.s.demande = 0;
		}
		if (l.s.etape == S_OUVERT && l.s.miroir.sin_port && t - l.s.depuis >= MIROIR_GARDE_MS)
		{
			l.s.depuis = t;
			miroir_demander();
		}
		break;
	case S_APPEL:
		if (t - l.depuis > SANS_REPONSE_MS)
			finir(EN_LIGNE_PAS_DE_CHEMIN);
		else if (t - l.dernier_appel >= APPEL_MS)
		{
			l.dernier_appel = t;
			for (int i = 0; i < l.s.n; i++)
				dire(&l.s.chemins[i], l.joueur ? BONJOUR : PERCE, l.session, EN_LIGNE_SANS_RAISON);
		}
		break;
	default: break;
	}
}

static void relever(uint32_t maintenant)
{
	uint8_t p[DUEL_PAQUET_MAX];
	struct sockaddr_in de;
	int n;
	/* (au plus 256 par appel : un flot de paquets ne fige pas le jeu) */
	for (int k = 0; k < 256 && l.ouverte && (n = prendre(p, sizeof(p), &de)) >= 0; k++)
	{
		if (n >= 4 && lire(p, 4) == SIGNATURE)
			accueil(p, n, &de);
		else if (l.s.etape && !l.duel && n >= 20 && meme(&de, &l.s.miroir))
			miroir_repond(p, n);
		else if (l.duel && meme(&de, &l.autre))
			duel_recevoir(l.duel, p, (size_t)n, maintenant);
	}
}

int en_ligne_possible(const frontal_machine *m)
{
	return m->version && m->empreinte && m->etat_taille;
}

static int preparer(const frontal_machine *m, int joueur, int port, uint32_t maintenant)
{
	en_ligne_arreter();
	l.machine = m;
	l.joueur = joueur;
	l.raison = EN_LIGNE_SANS_RAISON;
	l.depuis = maintenant;
	if (en_ligne_possible(m) && ouvrir(port) == 0)
		return 0;
	finir(EN_LIGNE_PORT_PRIS);
	return -1;
}

int en_ligne_heberger(const frontal_machine *m, int port, uint32_t dsw, uint32_t maintenant)
{
	if (preparer(m, 0, port, maintenant) != 0)
		return -1;
	l.dsw = dsw;
	l.etape = EN_LIGNE_HEBERGE;
	return 0;
}

/* (pas un secret : distingue deux appels) */
static uint32_t tirer(uint32_t maintenant)
{
	static uint32_t tirages;
	return (uint32_t)time(NULL) * 2654435761u ^ maintenant * 40503u ^ (uint32_t)clock() * 69069u ^ ++tirages * 7919u;
}

int en_ligne_salon(const frontal_machine *m, const char *service, const char *miroir, const char *code, uint32_t dsw, uint32_t maintenant)
{
	/* (le port habituel, pour une box réglée à la main ; pris, un autre va aussi) */
	if (preparer(m, code != NULL, code ? 0 : EN_LIGNE_PORT, maintenant) != 0 && (code || preparer(m, 0, 0, maintenant) != 0))
		return -1;
	memset(&l.s, 0, sizeof(l.s));
	snprintf(l.s.service, sizeof(l.s.service), "%s", service);
	if (code)
		snprintf(l.s.code, sizeof(l.s.code), "%s", code);
	for (int i = 0; i < 12; i += 4)
		ecrire(l.s.tirage + i, tirer(maintenant), 4);
	l.session = (uint16_t)(tirer(maintenant) >> 8);
	l.dsw = dsw;
	l.etape = code ? EN_LIGNE_CHERCHE : EN_LIGNE_HEBERGE;
	l.s.etape = S_NOM;
	if (salon_demander(NULL, miroir) != 0)
		service_presenter();
	return l.etape == EN_LIGNE_RIEN ? -1 : 0;
}

int en_ligne_par_salon(void) { return l.s.etape != SANS_SALON; }
const char *en_ligne_code(void) { return l.joueur == 0 ? l.s.code : ""; }

int en_ligne_rejoindre(const frontal_machine *m, const char *adresse, uint32_t maintenant)
{
	char hote[EN_LIGNE_ADRESSE], port[16];
	struct addrinfo voulu, *trouve = NULL;
	if (preparer(m, 1, 0, maintenant) != 0)
		return -1;
	snprintf(hote, sizeof(hote), "%s", adresse);
	snprintf(port, sizeof(port), "%d", EN_LIGNE_PORT);
	char *deux_points = strchr(hote, ':');
	if (deux_points)
	{
		*deux_points = 0;
		snprintf(port, sizeof(port), "%.8s", deux_points + 1);
	}
	memset(&voulu, 0, sizeof(voulu));
	voulu.ai_family = AF_INET;
	voulu.ai_socktype = SOCK_DGRAM;
	if (!hote[0] || getaddrinfo(hote, port, &voulu, &trouve) != 0 || !trouve)
	{
		finir(EN_LIGNE_ADRESSE_FAUSSE);
		return -1;
	}
	memcpy(&l.autre, trouve->ai_addr, sizeof(l.autre));
	freeaddrinfo(trouve);
	l.session = (uint16_t)(tirer(maintenant) >> 8);
	l.etape = EN_LIGNE_CHERCHE;
	l.dernier_appel = maintenant - APPEL_MS;
	return 0;
}

en_ligne_etape en_ligne_suivre(uint32_t maintenant)
{
	if (l.ouverte)
		relever(maintenant);
	if (l.s.etape && l.etape != EN_LIGNE_RIEN && l.etape < EN_LIGNE_PRET)
		salon_suivre(maintenant);
	else if (l.etape == EN_LIGNE_CHERCHE)
	{
		if (maintenant - l.depuis > SANS_REPONSE_MS)
			finir(EN_LIGNE_PAS_DE_REPONSE);
		else if (maintenant - l.dernier_appel >= APPEL_MS)
		{
			l.dernier_appel = maintenant;
			dire(&l.autre, BONJOUR, l.session, EN_LIGNE_SANS_RAISON);
		}
	}
	return l.etape;
}

en_ligne_etape en_ligne_ou(void) { return l.etape; }
uint32_t en_ligne_dsw(void) { return l.dsw; }
int en_ligne_joueur(void) { return l.joueur; }
en_ligne_fin en_ligne_raison(void) { return l.raison; }

/* ---- la partie ---- */

static void envoyer(void *contexte, const uint8_t *paquet, size_t taille)
{
	(void)contexte;
	poster(&l.autre, paquet, taille);
}

/* (duel.h ne laisse qu'un contexte pour tout : 'envoyer' n'en a pas besoin) */
int en_ligne_commencer(int delai, void *contexte, void (*trame_jouee)(void *, uint32_t, int), void (*trame_sure)(void *, uint32_t),
	uint32_t maintenant)
{
	const duel_config c = { l.machine, l.joueur, delai, l.session, 0, contexte, envoyer, trame_jouee, trame_sure };
	if (l.etape != EN_LIGNE_PRET || !(l.duel = duel_creer(&c, maintenant)))
	{
		finir(EN_LIGNE_ERREUR);
		return -1;
	}
	l.etape = EN_LIGNE_JOUE;
	return 0;
}

duel_tour_fait en_ligne_tour(uint32_t entree, uint32_t maintenant)
{
	if (l.etape != EN_LIGNE_JOUE)
		return DUEL_ERREUR;
	relever(maintenant);
	const duel_tour_fait fait = duel_tour(l.duel, entree, maintenant);
	switch (fait)
	{
	case DUEL_JOUEE:
	case DUEL_ATTEND: break;
	case DUEL_ECART:
	{
		/* (l'autre le verra aussi à son prochain contrôle, ou nous croira partis) */
		duel_bilan b;
		duel_lire_bilan(l.duel, &b);
		fprintf(stderr, "en ligne : les deux bornes diffèrent à la trame %u\n", (unsigned)b.ecart_trame);
		duel_quitter(l.duel);
		finir(EN_LIGNE_ECART);
		break;
	}
	case DUEL_PERDU: finir(EN_LIGNE_PERDU); break;
	case DUEL_FINI: finir(EN_LIGNE_PARTI); break;
	default: finir(EN_LIGNE_ERREUR); break;
	}
	return fait;
}

uint32_t en_ligne_trame_de_l_entree(void)
{
	return l.duel ? duel_trame_de_l_entree(l.duel) : 0;
}

void en_ligne_bilan(duel_bilan *b)
{
	*b = l.bilan;
	if (l.duel)
		duel_lire_bilan(l.duel, b);
}

void en_ligne_arreter(void)
{
	if (l.duel)
		for (int k = 0; k < 5; k++)     /* (un paquet se perd ; sans aucun, l'autre attend DUEL_SILENCE_MS) */
			duel_quitter(l.duel);
	finir(EN_LIGNE_SANS_RAISON);
}

/* L'adresse d'ici par où passerait un paquet pour 'vers' : relier une prise UDP n'envoie rien */
static int adresse_vers(const char *vers, char *texte)
{
	struct sockaddr_in a;
	longueur_t n = sizeof(a);
	const prise_t s = reseau_pret() ? socket(AF_INET, SOCK_DGRAM, 0) : AUCUNE;
	if (s == AUCUNE)
		return 0;
	memset(&a, 0, sizeof(a));
	a.sin_family = AF_INET;
	a.sin_port = htons(9);
	a.sin_addr.s_addr = inet_addr(vers);
	const int su = connect(s, (const struct sockaddr *)&a, sizeof(a)) == 0 && getsockname(s, (struct sockaddr *)&a, &n) == 0;
	fermer_prise(s);
	if (su)
	{
		const uint32_t v = ntohl(a.sin_addr.s_addr);
		snprintf(texte, EN_LIGNE_ADRESSE, "%u.%u.%u.%u", (unsigned)(v >> 24), (unsigned)(v >> 16 & 255), (unsigned)(v >> 8 & 255), (unsigned)(v & 255));
	}
	return su;
}

int en_ligne_adresses(char adresses[2][EN_LIGNE_ADRESSE])
{
	/* 192.0.2.1 : une adresse de documentation, donc la route par défaut ; 100.100.100.100 : le service de Tailscale */
	int n = adresse_vers("192.0.2.1", adresses[0]);
	if (adresse_vers("100.100.100.100", adresses[n]) && !(n && !strcmp(adresses[0], adresses[1])))
		n++;
	return n;
}
