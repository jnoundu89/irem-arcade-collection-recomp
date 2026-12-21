# Image Fight (Irem, 1988, carte M72 avec un i8751) : ce que l'analyse statique et la traduction du V30
# (tools/core/v30/) doivent savoir du jeu (phase I4). Le profil du jeu (game_profile.py) le reprend par
# « from profil_v30 import * », comme R-Type II.
# Copyright (c) 2026, ArcRecomp. BSD 3-Clause License.
#
# Faits relevés dans la ROM de l'utilisateur (lue en mémoire par imgfight_rom.py, rien d'extrait) et dans MAME 0.289
# (irem/m72.cpp, m72_8751 ; sondes de I1) :
# - RESET : FFFF:0000 lit 0x7FFF0 (imgfight_rom.py) : DI, puis BR 0040h:0747h. Deux instructions, d'où la zone
#   0xFFFF0-0xFFFFF.
# - La table des vecteurs est en ROM (0x00000-0x003FF), avec la base 20h du uPD71059, comme R-Type : INT 20h (trame) va
#   en 0040:009E, INT 21h en 0040:0098, INT 22h (ligne raster) en 0040:009C, INT 23h en 0040:073A, les 252 autres en
#   0040:009A.
# - La ROM du programme : h0/l0 en 0x00000-0x1FFFF, h3/l3 en 0x40000-0x7FFFF ; 0x20000-0x3FFFF vaut 0 (jamais lu,
#   mesuré en I1) : ce n'est pas une zone de code. Le CS de chaque zone n'est qu'indicatif : ce sont les racines qui
#   décident.
# - De la trame 16 à la trame 481, le V30 exécute du code que le MCU écrit dans la DPRAM (0xB0000-0xB01B6, 242
#   adresses mesurées en I1) : ce code n'est pas dans la ROM, l'analyse ne le voit pas (voir la phase I4 de
#   PLAN-IMAGE-FIGHT.md).
import imgfight_rom as rom  # noqa: F401

TRANSLATOR = "v30.translate"
GUARD = "IMGFIGHT"
CODE_ZONES = (
    (0x0040, 0x00400, 0x20000),       # h0/l0, hors de la table des vecteurs
    (0x0040, 0x40000, 0x80000),       # h3/l3
    (0xFFFF, 0xFFFF0, 0x100000),      # le RESET : DI et BR, lus en 0x7FFF0
)
RESET = (0xFFFF, 0x0000)
VECTORS = 256
# Un pointeur de code rangé dans les données vaut l'adresse linéaire - 0x400 (CS = 0x0040), comme sur R-Type
CODE_POINTER_CS = 0x0040
# Le point d'attente (I5, pour la sauvegarde sur disque du frontal, comme WAITS de R-Type) : {instruction: où elle va
# quand le programme attend sa prochaine interruption}. La boucle de fond (0x0047D-0x00496, après EI en 0x0047C) lit la
# file des tâches ; « be 47Dh » en 0x00485 revient à son début quand la file est vide (0xA206A = 0xA206C), la même
# forme que 0x004DD de R-Type. Trace de m72ref sur demo, VBLANK 3000 à 3002 : 10 996 passages en 0x0047D, 0x00481 et
# 0x00485 sur 41 507 instructions. Elle tourne après la poignée de main en DPRAM (le VBLANK 486) : avant, pas de
# point de reprise.
WAITS = {0x00485: 0x0047D}
# Le banc commun (arcrecomp/irem/banc) : l'octet que le gestionnaire de trame (0040:009E) teste à son entrée ; non nul,
# la trame d'avant n'est pas finie et le jeu ralentit (608 trames sur « partie », mesuré en I1)
TEMOIN_TRAME = 0xA33CE
# Les outils de racines (tools/core/irem/racines, R2a) : le nom du jeu dans l'en-tête de symbols.txt, et les noms des
# gestionnaires des vecteurs et du RESET (adresses linéaires)
NOM_JEU = "Image Fight"
NOMS_RACINES = {0x0049E: "irq_trame", 0x00498: "irq_21", 0x0049C: "irq_raster", 0x00B3A: "irq_23",
                0x0049A: "int_par_defaut", 0xFFFF0: "reset"}
# Le code que le V30 exécute dans la DPRAM (trames 15 à 481, écrit par le MCU pendant qu'il tourne : mesuré en I4) :
# l'interpréteur de secours l'exécute ; les outils de racines n'en font ni racine ni contrôle
ZONES_INTERPRETEES = ((0xB0000, 0xB1000),)
# La sortie de la DPRAM : « br 0040h:0h » en 0xB0065, vers 0x00400 ; un saut direct, que m72ref --couverture ne note
# pas (il ne note que les transferts indirects) et que l'analyse de la ROM ne voit pas
RACINES_PROFIL = ((0x0040, 0x0000, "sortie_dpram"),)
