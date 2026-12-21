/*
 * loht/ports/sdl : le main de Legend of Hero Tonma : le jeu, ou le rejeu d'un scénario (irem-m72/port/rejeu_m72.c).
 * Copyright (c) 2026, ArcRecomp. BSD 3-Clause License.
 */
#include "jeu_loht.h"

int main(int argc, char *argv[])
{
	return jeu_m72_lancer(jeu_loht(), argc, argv);
}
