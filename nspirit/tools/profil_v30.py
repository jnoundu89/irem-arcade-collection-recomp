# Ninja Spirit (Irem, 1988, carte M72 avec un i8751) : ce que l'analyse statique et la traduction du V30
# (tools/core/v30/) doivent savoir du jeu (NS2). Le profil du jeu (game_profile.py) le reprend par
# « from profil_v30 import * », comme Image Fight.
# Copyright (c) 2026, ArcRecomp. BSD 3-Clause License.
#
# Faits relevés dans la ROM de l'utilisateur (lue en mémoire par nspirit_rom.py) :
# - RESET : FFFF:0000 lit 0x7FFF0 : DI, puis BR 0040h:0FCB6h (0x100B6).
# - La table des vecteurs est en ROM, base 20h du uPD71059 : INT 20h (trame) va en 0040:01D3, INT 21h en 0040:01D1,
#   INT 22h (ligne raster) en 0040:04E8, qui saute par le pointeur en RAM 0xA388A, INT 23h en 0040:FCA9, les 252 autres
#   en 0040:01D2.
# - Les 512 Ko sont pleins. Le mode test est dans un autre segment (2040:29A5, soit 0x22DA5).
# - Au démarrage, le V30 appelle du code que le MCU écrit dans la DPRAM (« call 0B000h:0 » en 0x10141, le seul).
#   Il n'en revient pas : il en sort par un saut vers 0x00400.
import nspirit_rom as rom  # noqa: F401

TRANSLATOR = "v30.translate"
GUARD = "NSPIRIT"
# Le CS de chaque zone n'est qu'indicatif : ce sont les racines qui décident
CODE_ZONES = (
    (0x0040, 0x00400, 0x80000),       # les quatre paires, hors de la table des vecteurs
    (0xFFFF, 0xFFFF0, 0x100000),      # le RESET : DI et BR, lus en 0x7FFF0
)
RESET = (0xFFFF, 0x0000)
VECTORS = 256
# Un pointeur de code rangé dans les données vaut l'adresse linéaire - 0x400 (CS = 0x0040), comme sur R-Type
CODE_POINTER_CS = 0x0040
# L'octet que le gestionnaire de trame (0x005D3) teste à son entrée : il garde le bit 0 de l'ancienne valeur, y met 1,
# puis EI ; s'il était déjà à 1, la trame d'avant n'est pas finie (un ralentissement)
TEMOIN_TRAME = 0xA390D
NOM_JEU = "Ninja Spirit"
NOMS_RACINES = {0x005D3: "irq_trame", 0x005D1: "irq_21", 0x008E8: "irq_raster", 0x100A9: "irq_23",
                0x005D2: "int_par_defaut", 0xFFFF0: "reset"}
# Le point d'attente (la sauvegarde sur disque du frontal) : la boucle de fond (0x00481-0x0048E, après EI en 0x00480)
# appelle la tâche de fond (0xA384A ; au repos 0x100A2, qui ne fait rien), puis lit la file des tâches ; « be 481h » en
# 0x0048E revient au début quand la file est vide (0xA3828 = 0xA382A), la même forme que 0x004DD de R-Type
WAITS = {0x0048E: 0x00481}
# Le code que le MCU écrit dans la DPRAM (une entrée, au VBLANK 15 ; une sortie, au VBLANK 498 : mesuré par m72ref) : l'interpréteur de secours l'exécute
ZONES_INTERPRETEES = ((0xB0000, 0xB1000),)
# La sortie de la DPRAM : un saut direct de 0xB0065 vers 0x00400, que l'analyse de la ROM ne voit pas. Puis les routines de
# placement des fiches des boss et des reprises (0x1E3A6 à 0x1E90C, 29 fiches : le mot 0x38BC, un pointeur de données, un
# pointeur de code, 0xFFFF) : une partie ne prend que celles des endroits où l'on reprend ; relevées dans la ROM le
# 2026-12-16, après que des parties au hasard en ont pris quatre par l'interpréteur
RACINES_PROFIL = ((0x0040, 0x0000, "sortie_dpram"),) + tuple(
    (0x0040, ip, f"placement_{ip + 0x400:05X}") for ip in (
        0x538C, 0x5392, 0x53A4, 0x5416, 0x541C, 0x5422, 0x5428, 0x5521, 0x5527, 0x552D, 0x5533, 0x553F, 0x5671, 0x5677))
