/*
 * nspirit/ports/sdl : Ninja Spirit, le jeu. Sa description pour le port commun de la famille M72
 * (irem-m72/port/jeu_m72.h) : la carte M72 avec son i8751 et ses ROM, les interrupteurs, le programme du V30 traduit par
 * ArcRecomp (le C exact, build/generated/, avec le point d'attente d'NS2 et l'interpréteur de secours pour le code que le
 * MCU écrit dans la DPRAM), le son par le haut-parleur (le YM2151 et les voix du DAC, que le MCU écrit par son port 1),
 * la police de la borne et ce que le rejeu compare à l'oracle de MAME. Tout le reste (machine, son,
 * image, rejeu) est commun (dettes de code et Ninja Spirit, 2026-12-14).
 * Copyright (c) 2026, ArcRecomp. BSD 3-Clause License.
 *
 * Les interrupteurs DIP sont ceux de Ninja Spirit dans MAME 0.289 (INPUT_PORTS nspirit, COIN_MODE_1 et COIN_MODE_2_A de
 * m72.cpp), avec les mêmes valeurs par défaut (M72_8751_DSW_REPOS, 0xF5FF, la même qu'Image Fight). Écran horizontal.
 *
 * La police de la borne : les tuiles du plan A (« tiles0 ») aux codes ASCII 0x20 à 0x5F, relevées le 2026-12-16. Stylos :
 * 2 le fond (transparent dans le menu), 13 le trait, 11 l'ombre.
 */
#include "jeu_nspirit.h"
#include "programme.h"
#include "roms_nspirit.h"

/* La fiche du jeu (nspirit/fiche.txt), compilée par construire.sh */
extern const char FICHE_NSPIRIT[];

/* ---- interrupteurs DIP ---- */

#define CHOIX(nom, fr, en, v) { nom, { fr, en }, v }
static const frontal_choix VIES[] = {
	CHOIX("3", "3", "3", 0x0003), CHOIX("2", "2", "2", 0x0002), CHOIX("4", "4", "4", 0x0001), CHOIX("5", "5", "5", 0x0000),
};
static const frontal_choix DIFFICULTE[] = {
	CHOIX("normal", "normale", "normal", 0x000C), CHOIX("facile", "facile", "easy", 0x0008),
	CHOIX("difficile", "difficile", "hard", 0x0004), CHOIX("tres_difficile", "très difficile", "hardest", 0x0000),
};
static const frontal_choix NON_BAS[] = { CHOIX("non", "non", "off", 0xFFFF), CHOIX("oui", "oui", "on", 0x0000) };
static const frontal_choix OUI_HAUT[] = { CHOIX("oui", "oui", "on", 0xFFFF), CHOIX("non", "non", "off", 0x0000) };
static const frontal_choix OUI_BAS[] = { CHOIX("oui", "oui", "on", 0x0000), CHOIX("non", "non", "off", 0xFFFF) };
static const frontal_choix MODE_PIECES[] = {
	CHOIX("1", "1 (un réglage)", "1 (one setting)", 0x0400), CHOIX("2", "2 (pièces A et B)", "2 (coins A and B)", 0x0000),
};
static const frontal_choix PIECES[] = {
	CHOIX("1C_1C", "1 pièce, 1 crédit", "1 coin 1 credit", 0x00F0),
	CHOIX("2C_1C", "2 pièces, 1 crédit", "2 coins 1 credit", 0x00E0),
	CHOIX("3C_1C", "3 pièces, 1 crédit", "3 coins 1 credit", 0x00D0),
	CHOIX("4C_1C", "4 pièces, 1 crédit", "4 coins 1 credit", 0x00C0),
	CHOIX("5C_1C", "5 pièces, 1 crédit", "5 coins 1 credit", 0x00B0),
	CHOIX("6C_1C", "6 pièces, 1 crédit", "6 coins 1 credit", 0x00A0),
	CHOIX("8C_3C", "8 pièces, 3 crédits", "8 coins 3 credits", 0x0010),
	CHOIX("5C_3C", "5 pièces, 3 crédits", "5 coins 3 credits", 0x0020),
	CHOIX("3C_2C", "3 pièces, 2 crédits", "3 coins 2 credits", 0x0030),
	CHOIX("2C_3C", "2 pièces, 3 crédits", "2 coins 3 credits", 0x0040),
	CHOIX("1C_2C", "1 pièce, 2 crédits", "1 coin 2 credits", 0x0090),
	CHOIX("1C_3C", "1 pièce, 3 crédits", "1 coin 3 credits", 0x0080),
	CHOIX("1C_4C", "1 pièce, 4 crédits", "1 coin 4 credits", 0x0070),
	CHOIX("1C_5C", "1 pièce, 5 crédits", "1 coin 5 credits", 0x0060),
	CHOIX("1C_6C", "1 pièce, 6 crédits", "1 coin 6 credits", 0x0050),
	CHOIX("gratuit", "jeu gratuit", "free play", 0x0000),
};
static const frontal_choix PIECE_A[] = {
	CHOIX("1C_1C", "1 pièce, 1 crédit", "1 coin 1 credit", 0x0030),
	CHOIX("2C_1C", "2 pièces, 1 crédit", "2 coins 1 credit", 0x0020),
	CHOIX("3C_1C", "3 pièces, 1 crédit", "3 coins 1 credit", 0x0010),
	CHOIX("5C_1C", "5 pièces, 1 crédit", "5 coins 1 credit", 0x0000),
};
static const frontal_choix PIECE_B[] = {
	CHOIX("1C_2C", "1 pièce, 2 crédits", "1 coin 2 credits", 0x00C0),
	CHOIX("1C_3C", "1 pièce, 3 crédits", "1 coin 3 credits", 0x0080),
	CHOIX("1C_5C", "1 pièce, 5 crédits", "1 coin 5 credits", 0x0040),
	CHOIX("1C_6C", "1 pièce, 6 crédits", "1 coin 6 credits", 0x0000),
};
static const frontal_choix MEUBLE[] = {
	CHOIX("debout", "debout", "upright", 0x0000), CHOIX("cocktail", "cocktail", "cocktail", 0x0200),
};
#undef CHOIX

#define N(t) ((int)(sizeof(t) / sizeof((t)[0])))
/* clé, textes, emplacement, masque, condition (masque, valeur), choix, change le jeu, lu au démarrage seulement */
static const frontal_dip DIPS[] = {
	{ "vies", { "Vies", "Lives" }, "SW1:1,2", 0x0003, 0, 0, VIES, N(VIES), 0, 0 },
	{ "difficulte", { "Difficulté", "Difficulty" }, "SW1:3,4", 0x000C, 0, 0, DIFFICULTE, N(DIFFICULTE), 0, 0 },
	{ "sons_demo", { "Son de la démonstration", "Demo sounds" }, "SW2:4", 0x0800, 0, 0, OUI_BAS, N(OUI_BAS), 0, 0 },
	{ "continuer", { "Continuer la partie", "Allow continue" }, "SW2:5", 0x1000, 0, 0, OUI_HAUT, N(OUI_HAUT), 0, 0 },
	{ "mode_pieces", { "Mode du monnayeur", "Coin mode" }, "SW2:3", 0x0400, 0, 0, MODE_PIECES, N(MODE_PIECES), 0, 0 },
	{ "pieces", { "Monnayeur", "Coinage" }, "SW1:5-8", 0x00F0, 0x0400, 0x0400, PIECES, N(PIECES), 0, 0 },
	{ "piece_a", { "Pièce A", "Coin A" }, "SW1:5,6", 0x0030, 0x0400, 0x0000, PIECE_A, N(PIECE_A), 0, 0 },
	{ "piece_b", { "Pièce B", "Coin B" }, "SW1:7,8", 0x00C0, 0x0400, 0x0000, PIECE_B, N(PIECE_B), 0, 0 },
	{ "ecran_retourne", { "Écran retourné", "Flip screen" }, "SW2:1", 0x0100, 0, 0, NON_BAS, N(NON_BAS), 0, 0 },
	{ "meuble", { "Meuble", "Cabinet" }, "SW2:2", 0x0200, 0, 0, MEUBLE, N(MEUBLE), 0, 0 },
	{ "mode_arret", { "Mode arrêt (départ 2 arrête, 1 relance)", "Stop mode (start 2 stops, 1 resumes)" }, "SW2:6",
	  0x2000, 0, 0, NON_BAS, N(NON_BAS), 0, 0 },
	{ "invulnerable", { "Invulnérabilité (interrupteur de la borne)", "Invulnerability (cabinet switch)" }, "SW2:7", 0x4000,
	  0, 0, NON_BAS, N(NON_BAS), 1, 0 },
	{ "mode_test", { "Mode de test de la carte", "Service mode" }, "SW2:8", 0x8000, 0, 0, NON_BAS, N(NON_BAS), 0, 1 },
};


/* ---- les puces du son : la musique (YM2151) et les voix (DAC), réglables à part (son_m72.c, son_m72_gains) ---- */

static const frontal_puce_son PUCES_SON[] = {
	{ "musique", { "Musique", "Music" }, 0 },
	{ "voix", { "Voix", "Voices" }, 0 },
};

/* ---- la carte : la M72 avec son i8751 ---- */

static void preparer_carte(m72_carte *carte, uint8_t *const regions[JEU_M72_REGIONS])
{
	m72_initialiser_modele(carte, M72_MODELE_M72_8751);
	m72_charger_8751(carte, regions[JEU_M72_PROGRAMME], regions[JEU_M72_MCU], regions[JEU_M72_VOIX]);
}

/* ---- ce que le rejeu compare à l'oracle de MAME (tools/game_profile.py) : les témoins ---- */

static const m72_temoin TEMOINS[] = { { "reentree", 0xA390D } };

static const jeu_m72 JEU_NSPIRIT = {
	"Ninja Spirit", "nspirit", FICHE_NSPIRIT, NULL,
	M72_MODELE_M72_8751,
	{ NSPIRIT_TAILLE_PROGRAMME, 0, NSPIRIT_TAILLE_VOIX, NSPIRIT_TAILLE_SPRITES, NSPIRIT_TAILLE_TUILES,
	  NSPIRIT_TAILLE_TUILES, NSPIRIT_TAILLE_MCU },
	ROMS_NSPIRIT, 0, "nspirit.zip", preparer_carte,
	DIPS, N(DIPS), M72_8751_DSW_REPOS,
	programme_entrees, 0, programme_reprises, 0,
	1, PUCES_SON, N(PUCES_SON),          /* le haut-parleur : la musique (YM2151) et les voix (DAC du MCU) */
	" !\"'(),-./0123456789:?ABCDEFGHIJKLMNOPQRSTUVWXYZ", 2, 13, 11, -1,
	0x81, NULL,                          /* l'écoute en lecture : le seul vecteur de l'interruption de trame */
	1,
	M72_ZONES_IMGFIGHT, 9, TEMOINS, N(TEMOINS), 0xA390D,   /* (les zones de l'empreinte : la même carte, donc celles d'Image Fight) */
	0x0040, 0x0081, 0x008E,              /* la boucle de fond (0040:0081 à 008E, le point d'attente) */
	0, 0,                                /* l'écran horizontal ; la police droite */
	600,                                 /* « Sans ralentissements » après la poignée de main du 8751 (finie au VBLANK 498) */
};

const jeu_m72 *jeu_nspirit(void)
{
	/* (les nombres des tables écrites ailleurs ne sont pas des constantes en C : posés ici) */
	static jeu_m72 jeu;
	/* [boutons] de la fiche : l'attaque (BUTTON2 de MAME), le saut (BUTTON3), l'arme suivante (BUTTON1) */
	static const uint8_t boutons[4] = { 0x40, 0x20, 0x80, 0 };
	if (!jeu.nom)
	{
		jeu = JEU_NSPIRIT;
		jeu.n_roms = N_ROMS_NSPIRIT;
		jeu.n_entrees = programme_nombre_entrees;
		jeu.n_reprises = programme_nombre_reprises;
		jeu_m72_cabler_boutons(&jeu, boutons);
	}
	return &jeu;
}
