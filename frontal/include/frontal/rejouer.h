/*
 * frontal : le rejeu d'un scénario de l'oracle par le coeur du frontal, sans fenêtre, pour un jeu décrit en données.
 * Copyright (c) 2026, Mudora. GPL-3.0.
 *
 * « --scenario F --sortie D --roms R [--dsw HEXA] » écrit les empreintes des images (images.txt) et le son (son.raw), que
 * construire_jeu.py verifier compare à MAME. En plus : --essai etat, rembobinage ou disque avec --pas N ; --sauver N --sauver-vers F
 * (s'arrête là) ; --reprendre F ; --duel RÉSEAU. Sans --scenario, le jeu démarre.
 */
#ifndef FRONTAL_REJOUER_H
#define FRONTAL_REJOUER_H

#include "frontal/jeu_decrit.h"

typedef struct
{
	const frontal_machine *(*machine)(const jeu_decrit *j);
	int16_t (*en_16bits)(float x);              /* comme MAME arrondit son son */
	const uint32_t *(*image_mame)(void);        /* l'image telle que MAME la rend à la trame suivante ; NULL : celle du jeu */
} rejouer_carte;

/* Le main d'un jeu décrit en données : le rejeu, ou le frontal */
int rejouer_ou_lancer(const rejouer_carte *carte, const jeu_decrit *j, int argc, char *argv[]);

#endif
