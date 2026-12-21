/*
 * nspirit/ports/sdl : le main de Ninja Spirit : le jeu, ou le rejeu d'un scénario (irem-m72/port/rejeu_m72.c).
 * Copyright (c) 2026, ArcRecomp. BSD 3-Clause License.
 */
#include "jeu_nspirit.h"

int main(int argc, char *argv[])
{
	return jeu_m72_lancer(jeu_nspirit(), argc, argv);
}
