# Legend of Hero Tonma (Irem, 1989, carte M72 avec un i8751) : ce que l'analyse statique et la traduction du V30 (tools/core/v30/)
# doivent savoir du jeu. Le profil du jeu (game_profile.py) le reprend par « from profil_v30 import * ».
# Copyright (c) 2026, ArcRecomp. BSD 3-Clause License.
#
# Faits relevés dans la ROM de l'utilisateur (lue en mémoire par loht_rom.py) :
# - RESET : FFFF:0000 lit 0x7FFF0 : DI, puis BR 0000h:0400h (0x00400).
# - La table des vecteurs est en ROM, base 20h du uPD71059 : INT 20h (trame) va en 1000:03D5, INT 22h (ligne raster) en 1000:0589, INT
#   21h, 23h et les autres en 1000:0588 (RETI), sauf le vecteur 4 (débordement) en 0000:0D61.
# - Le moteur n'est pas celui de R-Type : deux segments de code, CS = 0x0000 (0x00400 et la suite) et CS = 0x1000 (0x10000 à 0x1FFFF, le
#   jeu) ; données en 2000:, 3000: ; le programme du Z80 en 0x70000. SS = DS0 = 0xA000 (la RAM de travail).
# - Le V30 appelle du code que le MCU écrit dans la DPRAM en un seul endroit (« call 0B000h:0 ») : 0x0048E, au démarrage.
import loht_rom as rom  # noqa: F401

TRANSLATOR = "v30.translate"
GUARD = "LOHT"
# Le CS de chaque zone n'est qu'indicatif : ce sont les racines qui décident
CODE_ZONES = (
    (0x0000, 0x00400, 0x10000),
    (0x1000, 0x10000, 0x20000),
    (0xFFFF, 0xFFFF0, 0x100000),      # le RESET : DI et BR, lus en 0x7FFF0
)
RESET = (0xFFFF, 0x0000)
VECTORS = 256
# Un pointeur de code rangé dans les données vaut l'adresse linéaire - 0x10000 (CS = 0x1000, le segment du jeu)
CODE_POINTER_CS = 0x1000
# L'octet dont le gestionnaire de trame (0x103D5) teste le bit 7 en 0x104D2 : à 1, la trame d'avant n'est pas finie (un ralentissement)
TEMOIN_TRAME = 0xA230E
NOM_JEU = "Legend of Hero Tonma"
NOMS_RACINES = {0x103D5: "irq_trame", 0x10589: "irq_raster", 0x10588: "int_par_defaut", 0x00D61: "int_debordement",
                0xFFFF0: "reset"}
# Le point d'attente (la sauvegarde sur disque du frontal) : la boucle de fond (0x10012-0x10020, après EI en 0x10011) appelle la tâche de
# fond (0000:0734), empile l'adresse 0012h, puis lit la file des tâches (0x1005E) ; vide, « bne » n'est pas pris et le RET de 0x10020
# revient au début
WAITS = {0x1001E: 0x10020}
# Le code que le MCU écrit dans la DPRAM : l'interpréteur de secours l'exécute
ZONES_INTERPRETEES = ((0xB0000, 0xB1000),)
# La sortie de la DPRAM : un saut que l'analyse de la ROM ne voit pas. Puis le menu du mode test : il empile l'adresse de son début
# (0x012A4) et saute par une table de cinq mots (0x012FF) ; chaque écran y revient par RET
RACINES_PROFIL = ((0x0000, 0x055D, "sortie_dpram"), (0x0000, 0x12A4, "test_menu")) + tuple(
    (0x0000, ip, f"test_ecran_{i}") for i, ip in enumerate((0x1309, 0x133F, 0x13F5, 0x142C, 0x14AD), 1))
