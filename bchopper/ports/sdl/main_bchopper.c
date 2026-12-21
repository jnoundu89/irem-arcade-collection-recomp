/*
 * bchopper/ports/sdl : le main de Battle Chopper : le jeu, ou le rejeu d'un scénario (irem-m72/port/rejeu_m72.c).
 * Copyright (c) 2026, ArcRecomp. BSD 3-Clause License.
 */
#include "jeu_bchopper.h"

int main(int argc, char *argv[])
{
	return jeu_m72_lancer(jeu_bchopper(), argc, argv);
}
