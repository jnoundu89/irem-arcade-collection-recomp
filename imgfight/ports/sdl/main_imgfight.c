/*
 * imgfight/ports/sdl : le main d'Image Fight : le jeu, ou le rejeu d'un scénario (irem-m72/port/rejeu_m72.c).
 * Copyright (c) 2026, ArcRecomp. BSD 3-Clause License.
 */
#include "jeu_imgfight.h"

int main(int argc, char *argv[])
{
	return jeu_m72_lancer(jeu_imgfight(), argc, argv);
}
