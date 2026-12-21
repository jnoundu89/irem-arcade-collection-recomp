# Battle Chopper (Irem, 1987, carte M72 avec un i8751) : ce que l'analyse statique et la traduction du V30 (tools/core/v30/)
# doivent savoir du jeu. Le profil du jeu (game_profile.py) le reprend par « from profil_v30 import * ».
# Copyright (c) 2026, ArcRecomp. BSD 3-Clause License.
#
# Faits relevés dans la ROM de l'utilisateur (lue en mémoire par bchopper_rom.py) :
# - RESET : FFFF:0000 lit 0x7FFF0 : DI, puis BR 0040h:0Eh (0x0040E).
# - La table des vecteurs est en ROM, base 20h du uPD71059 : INT 20h (trame) va en 0040:0384, INT 21h en 0040:0339, INT 22h
#   (ligne raster) en 0040:033A, INT 23h en 0040:0001, les 252 autres en 0040:0338.
# - Le programme : 0x00000-0x3FFFF et 0x60000-0x7FFFF ; 0x40000-0x5FFFF vaut 0. Le mode test est dans un autre segment (2C00:031A).
# - Le V30 appelle du code que le MCU écrit dans la DPRAM en deux endroits (« call 0B000h:0 ») : 0x00499 au démarrage, et 0x022DF.
import bchopper_rom as rom  # noqa: F401

TRANSLATOR = "v30.translate"
GUARD = "BCHOPPER"
# Le CS de chaque zone n'est qu'indicatif : ce sont les racines qui décident
CODE_ZONES = (
    (0x0040, 0x00400, 0x40000),       # h0/l0 et h1/l1, hors de la table des vecteurs
    (0x0040, 0x60000, 0x80000),       # h3/l3
    (0xFFFF, 0xFFFF0, 0x100000),      # le RESET : DI et BR, lus en 0x7FFF0
)
RESET = (0xFFFF, 0x0000)
VECTORS = 256
# Un pointeur de code rangé dans les données vaut l'adresse linéaire - 0x400 (CS = 0x0040), comme sur R-Type
CODE_POINTER_CS = 0x0040
# Le mot que le gestionnaire de trame (0x00784) teste à son entrée : non nul, la trame d'avant n'est pas finie (un ralentissement)
TEMOIN_TRAME = 0xA3740
NOM_JEU = "Battle Chopper"
NOMS_RACINES = {0x00784: "irq_trame", 0x00739: "irq_21", 0x0073A: "irq_raster", 0x00401: "irq_23",
                0x00738: "int_par_defaut", 0xFFFF0: "reset"}
# Le point d'attente (la sauvegarde sur disque du frontal) : la boucle de fond (0x005F2-0x00620, après EI en 0x005F1) appelle la
# tâche de fond (0xA3712), puis lit la file des tâches ; vide (0xA27C2 = 0xA27C0), elle revient au début par « br 5F2h »
WAITS = {0x00620: 0x005F2}
# Le code que le MCU écrit dans la DPRAM (entrée au VBLANK 15, sortie au VBLANK 479 : mesuré par m72ref) : l'interpréteur de secours l'exécute
ZONES_INTERPRETEES = ((0xB0000, 0xB1000),)
# La sortie de la DPRAM : un saut direct de 0xB0010 vers 0x00568, que l'analyse de la ROM ne voit pas. Puis le menu du mode test :
# il empile l'adresse de son début (0x2C484) et saute par une table de cinq mots (0x2C4DF) ; chaque écran y revient par RET
RACINES_PROFIL = ((0x0040, 0x0168, "sortie_dpram"), (0x2C00, 0x0484, "test_menu")) + tuple(
    (0x2C00, ip, f"test_ecran_{i}") for i, ip in enumerate((0x04E9, 0x051F, 0x05D7, 0x060E, 0x068F), 1))
