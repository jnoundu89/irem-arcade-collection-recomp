/*
 * frontal : parler au service des salons (voir salon.h).
 * Copyright (c) 2026, Mudora. GPL-3.0.
 */
#if !defined(_WIN32) && !defined(_POSIX_C_SOURCE)
#define _POSIX_C_SOURCE 200112L
#endif
#include "frontal/salon.h"

#ifdef _WIN32
#include <winsock2.h>
#include <ws2tcpip.h>
#include <windows.h>
#include <winhttp.h>
#else
#include <arpa/inet.h>
#include <netdb.h>
#include <netinet/in.h>
#include <sys/socket.h>
#endif

#include <SDL.h>

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define ATTENTE_S 8

typedef struct demande {
	SDL_atomic_t tenue;                 /* le fil et le jeu ; le dernier libère */
	SDL_atomic_t fini;
	int reussi, par_url;
	char url[256], texte[SALON_TEXTE], reponse[SALON_TEXTE];
	size_t recus;
} demande;

static demande *courante;

static const char *choisi(const char *variable, const char *defaut)
{
	const char *v = SDL_getenv(variable);
	return v && *v ? v : defaut;
}

const char *salon_service(void) { return choisi("ARCRECOMP_SALONS", SALON_SERVICE); }
const char *salon_miroir(void) { return choisi("ARCRECOMP_MIROIR", SALON_MIROIR); }

static void lacher(demande *d)
{
	if (SDL_AtomicAdd(&d->tenue, -1) == 1)
		free(d);
}

/* (le C strict ne convertit pas un pointeur de donnée en pointeur de fonction) */
static int fonction(void *bibliotheque, const char *nom, void *ou)
{
	void *f = SDL_LoadFunction(bibliotheque, nom);
	memcpy(ou, &f, sizeof(f));
	return f != NULL;
}

static size_t recevoir(demande *d, const char *octets, size_t n)
{
	if (n > sizeof(d->reponse) - 1 - d->recus)
		return 0;                         /* (une réponse trop longue n'est pas la nôtre) */
	memcpy(d->reponse + d->recus, octets, n);
	d->recus += n;
	return n;
}

#ifdef _WIN32
#define FONCTION(type, nom, arguments) typedef type (WINAPI *t_##nom) arguments; static t_##nom p_##nom
FONCTION(HINTERNET, WinHttpOpen, (LPCWSTR, DWORD, LPCWSTR, LPCWSTR, DWORD));
FONCTION(BOOL, WinHttpSetTimeouts, (HINTERNET, int, int, int, int));
FONCTION(BOOL, WinHttpCrackUrl, (LPCWSTR, DWORD, DWORD, LPURL_COMPONENTS));
FONCTION(HINTERNET, WinHttpConnect, (HINTERNET, LPCWSTR, INTERNET_PORT, DWORD));
FONCTION(HINTERNET, WinHttpOpenRequest, (HINTERNET, LPCWSTR, LPCWSTR, LPCWSTR, LPCWSTR, LPCWSTR *, DWORD));
FONCTION(BOOL, WinHttpSendRequest, (HINTERNET, LPCWSTR, DWORD, LPVOID, DWORD, DWORD, DWORD_PTR));
FONCTION(BOOL, WinHttpReceiveResponse, (HINTERNET, LPVOID));
FONCTION(BOOL, WinHttpReadData, (HINTERNET, LPVOID, DWORD, LPDWORD));
FONCTION(BOOL, WinHttpCloseHandle, (HINTERNET));

static int http_pret(void)
{
	static int etat;                    /* 1 : prêt, -1 : absent */
	void *b;
	if (!etat)
		etat = (b = SDL_LoadObject("winhttp.dll")) && fonction(b, "WinHttpOpen", &p_WinHttpOpen)
			&& fonction(b, "WinHttpSetTimeouts", &p_WinHttpSetTimeouts) && fonction(b, "WinHttpCrackUrl", &p_WinHttpCrackUrl)
			&& fonction(b, "WinHttpConnect", &p_WinHttpConnect) && fonction(b, "WinHttpOpenRequest", &p_WinHttpOpenRequest)
			&& fonction(b, "WinHttpSendRequest", &p_WinHttpSendRequest) && fonction(b, "WinHttpReceiveResponse", &p_WinHttpReceiveResponse)
			&& fonction(b, "WinHttpReadData", &p_WinHttpReadData) && fonction(b, "WinHttpCloseHandle", &p_WinHttpCloseHandle) ? 1 : -1;
	return etat == 1;
}

static int poster(demande *d)
{
	wchar_t url[256], hote[200];
	URL_COMPONENTS u;
	HINTERNET s = NULL, c = NULL, r = NULL;
	int ok = 0;
	memset(&u, 0, sizeof(u));
	u.dwStructSize = sizeof(u);
	u.dwHostNameLength = u.dwUrlPathLength = (DWORD)-1;
	if (MultiByteToWideChar(CP_UTF8, 0, d->url, -1, url, 256) && p_WinHttpCrackUrl(url, 0, 0, &u) && u.dwHostNameLength < 200)
	{
		memcpy(hote, u.lpszHostName, u.dwHostNameLength * sizeof(wchar_t));
		hote[u.dwHostNameLength] = 0;
		s = p_WinHttpOpen(L"arcrecomp", WINHTTP_ACCESS_TYPE_DEFAULT_PROXY, NULL, NULL, 0);
	}
	if (s && p_WinHttpSetTimeouts(s, ATTENTE_S * 1000, ATTENTE_S * 1000, ATTENTE_S * 1000, ATTENTE_S * 1000))
		c = p_WinHttpConnect(s, hote, u.nPort, 0);
	if (c)
		r = p_WinHttpOpenRequest(c, L"POST", u.lpszUrlPath, NULL, NULL, NULL, u.nScheme == INTERNET_SCHEME_HTTPS ? WINHTTP_FLAG_SECURE : 0);
	if (r && p_WinHttpSendRequest(r, NULL, 0, d->texte, (DWORD)strlen(d->texte), (DWORD)strlen(d->texte), 0) && p_WinHttpReceiveResponse(r, NULL))
	{
		char morceau[256];
		DWORD n = 0;
		while ((ok = p_WinHttpReadData(r, morceau, sizeof(morceau), &n)) && n)
			if (!recevoir(d, morceau, n))
			{
				ok = 0;
				break;
			}
	}
	if (r) p_WinHttpCloseHandle(r);
	if (c) p_WinHttpCloseHandle(c);
	if (s) p_WinHttpCloseHandle(s);
	return ok;
}
#else
/* libcurl, par son interface binaire (stable depuis la version 7.16) : les numéros de ses options */
enum { C_URL = 10002, C_CORPS = 10015, C_TAILLE = 60, C_ECRIRE = 20011, C_DONNEE = 10001, C_ATTENTE = 13, C_SANS_SIGNAL = 99,
	C_AGENT = 10018 };
static void *(*curl_ouvrir)(void);
static int (*curl_option)(void *, int, ...);
static int (*curl_faire)(void *);
static void (*curl_fermer)(void *);

static int http_pret(void)
{
	static int etat;
	int (*preparer)(long);
	void *b;
	if (!etat)
		etat = ((b = SDL_LoadObject("libcurl.so.4")) || (b = SDL_LoadObject("libcurl-gnutls.so.4"))) && fonction(b, "curl_global_init", &preparer)
			&& fonction(b, "curl_easy_init", &curl_ouvrir) && fonction(b, "curl_easy_setopt", &curl_option)
			&& fonction(b, "curl_easy_perform", &curl_faire) && fonction(b, "curl_easy_cleanup", &curl_fermer) && preparer(3L) == 0 ? 1 : -1;
	return etat == 1;
}

static size_t curl_recevoir(char *octets, size_t un, size_t n, void *d)
{
	return recevoir((demande *)d, octets, un * n);
}

static int poster(demande *d)
{
	void *c = curl_ouvrir();
	if (!c)
		return 0;
	curl_option(c, C_URL, d->url);
	curl_option(c, C_CORPS, d->texte);
	curl_option(c, C_TAILLE, (long)strlen(d->texte));
	curl_option(c, C_ECRIRE, curl_recevoir);
	curl_option(c, C_DONNEE, (void *)d);
	curl_option(c, C_ATTENTE, (long)ATTENTE_S);
	curl_option(c, C_SANS_SIGNAL, 1L);
	curl_option(c, C_AGENT, "arcrecomp");
	const int ok = curl_faire(c) == 0;
	curl_fermer(c);
	return ok;
}
#endif

static int resoudre(demande *d)
{
	struct addrinfo voulu, *trouve = NULL;
	char *port = strrchr(d->texte, ':');
	int ok = 0;
	if (!port)
		return 0;
	*port++ = 0;
	memset(&voulu, 0, sizeof(voulu));
	voulu.ai_family = AF_INET;
	voulu.ai_socktype = SOCK_DGRAM;
	if (getaddrinfo(d->texte, port, &voulu, &trouve) == 0 && trouve)
	{
		struct sockaddr_in a;
		memcpy(&a, trouve->ai_addr, sizeof(a));
		const uint32_t v = ntohl(a.sin_addr.s_addr);
		snprintf(d->reponse, sizeof(d->reponse), "%u.%u.%u.%u:%u", (unsigned)(v >> 24), (unsigned)(v >> 16 & 255), (unsigned)(v >> 8 & 255),
			(unsigned)(v & 255), (unsigned)ntohs(a.sin_port));
		ok = 1;
	}
	if (trouve)
		freeaddrinfo(trouve);
	return ok;
}

static int fil(void *p)
{
	demande *d = (demande *)p;
	d->reussi = d->par_url ? poster(d) : resoudre(d);
	d->reponse[d->par_url ? d->recus : sizeof(d->reponse) - 1] = 0;
	SDL_AtomicSet(&d->fini, 1);
	lacher(d);
	return 0;
}

int salon_demander(const char *url, const char *texte)
{
	demande *d;
	SDL_Thread *t;
	salon_abandonner();
	if ((url && (!http_pret() || strlen(url) >= sizeof(d->url))) || strlen(texte) >= sizeof(d->texte) || !(d = (demande *)calloc(1, sizeof(*d))))
		return -1;
	d->par_url = url != NULL;
	if (url)
		snprintf(d->url, sizeof(d->url), "%s", url);
	snprintf(d->texte, sizeof(d->texte), "%s", texte);
	SDL_AtomicSet(&d->tenue, 2);
	if (!(t = SDL_CreateThread(fil, "salon", d)))
	{
		free(d);
		return -1;
	}
	SDL_DetachThread(t);
	courante = d;
	return 0;
}

int salon_reponse(char *reponse, size_t taille)
{
	if (!courante)
		return -1;
	if (!SDL_AtomicGet(&courante->fini))
		return 0;
	const int reussi = courante->reussi;
	snprintf(reponse, taille, "%s", courante->reponse);
	salon_abandonner();
	return reussi ? 1 : -1;
}

void salon_abandonner(void)
{
	if (courante)
		lacher(courante);
	courante = NULL;
}

int salon_valeur(const char *reponse, const char *cle, char *valeur, size_t taille)
{
	const size_t n = strlen(cle);
	for (const char *p = reponse; p && *p; p = strchr(p, '\n') ? strchr(p, '\n') + 1 : NULL)
		if (!strncmp(p, cle, n) && p[n] == '=')
		{
			const size_t k = strcspn(p + n + 1, "\r\n");
			if (k >= taille)
				return 0;
			memcpy(valeur, p + n + 1, k);
			valeur[k] = 0;
			return 1;
		}
	return 0;
}
