# Battle Chopper (Irem, 1988, carte M72 avec un i8751) : ce que le noyau ArcRecomp doit savoir du jeu.
# Copyright (c) 2026, ArcRecomp. BSD 3-Clause License.
import sys
from pathlib import Path

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parent))

from profil_v30 import *  # noqa: E402,F401,F403

ROOT = Path(__file__).resolve().parent.parent
GAME = "bchopper"
ROM_SET_TITLE = "Battle Chopper (World)"
CPU = "V30"

# ---- La carte : MAME 0.289, irem/m72.cpp, configuration m72_8751, la même qu'Image Fight (imgfight/tools/game_profile.py
# décrit ses mémoires et ses ports). Ce qui change : un trou de 128 Ko dans le programme (0x40000), 64 Ko de voix, écran horizontal.
# DSW au repos 0xFDFF (3 vies, sons de démo, vie à 80 000, 1C_1C, mode 1, Normal, continuer, sans arrêt ni invulnérabilité).
CARTE = {
    "modele": "m72_8751",
    "dsw_repos": 0xFDFF,
}

# ---- Oracle MAME (BC1) : MAME 0.289, ensemble « bchopper ». Adresses linéaires du V30. ----
ORACLE = {
    "set": "bchopper",
    "rompath": "~/Downloads/arcade",
    # Empreinte prise à l'entrée de INT 20h (trame) : lecture du vecteur en 0x80 (base du uPD71059 = 0x20)
    "vecteur": 0x80,
    "zones": [
        ("ram", 0xA0000, 0xA3FFF),        # RAM de travail, pile comprise
        ("sprites", 0xC0000, 0xC03FF),
        ("palette1", 0xC8000, 0xC8BFF),   # sprites
        ("palette2", 0xCC000, 0xCCBFF),   # tuiles
        ("plan_a", 0xD0000, 0xD3FFF),
        ("plan_b", 0xD8000, 0xDBFFF),
        ("z80", 0xE0000, 0xEFFFF),        # RAM du Z80 (son), vue par le V30
        ("dpram", 0xB0000, 0xB0FFF),      # la DPRAM, vue par le V30 (lire n'y acquitte que INTL, que rien n'écoute)
        ("mcu_ram", 0x00, 0x7F, "mcu"),   # la RAM interne du MCU (banques de registres et pile comprises)
    ],
    "registres": ["AW", "BW", "CW", "DW", "SP", "BP", "IX", "IY", "PS", "SS", "DS0", "DS1", "PC", "PSW"],
    # Les registres du MCU que Lua voit (P0-P3 : les verrous, P3 avec les lignes INT0 et INT1 ; R0-R7 sont dans sa RAM)
    "registres_mcu": ["PC", "SP", "PSW", "A", "B", "DPTR", "IE", "IP", "TCON", "TMOD", "TL0", "TH0", "TL1", "TH1",
                      "P0", "P1", "P2", "P3"],
    "port_son": 0x00,                     # OUT 0x00 : commande au Z80
    "port_son2": 0xC0,                    # OUT 0xC0 : le numéro de la voix, au Z80 (sa NMI)
    "port_dma": 0x04,                     # OUT 0x04 : copie DMA de la liste de sprites
    "port_dip": ":DSW",
    "ym": (0x00, 0x01),                   # ports du YM2151 côté Z80
    "dac": (0x82, 0x82),                  # le Z80 écrit le numéro de la voix au MCU (« mculatch »)
    "dac_mcu": True,                      # le MCU : adresse de la voix (MOVX 0x0000, 0x0001) et DAC (port 1)
    # Le bloc « common » de MAME, comme R-Type ; « force1 » est le second bouton (le nom des scénarios d'irem-m72)
    "entrees": {
        "coin1": [":IN1", "Coin 1"], "coin2": [":IN1", "Coin 2"],
        "start1": [":IN1", "1 Player Start"], "start2": [":IN1", "2 Players Start"],
        "service": [":IN1", "Service"], "service1": [":IN1", "Service 1"],
        "up1": [":IN0", "P1 Up"], "down1": [":IN0", "P1 Down"], "left1": [":IN0", "P1 Left"],
        "right1": [":IN0", "P1 Right"], "fire1": [":IN0", "P1 Button 1"], "force1": [":IN0", "P1 Button 2"],
        "up2": [":IN0", "P2 Up"], "down2": [":IN0", "P2 Down"], "left2": [":IN0", "P2 Left"],
        "right2": [":IN0", "P2 Right"], "fire2": [":IN0", "P2 Button 1"], "force2": [":IN0", "P2 Button 2"],
        # les deux autres boutons de la carte
        "jump1": [":IN0", "P1 Button 3"], "extra1": [":IN0", "P1 Button 4"],
        "jump2": [":IN0", "P2 Button 3"], "extra2": [":IN0", "P2 Button 4"],
    },
    # Octets relevés à chaque empreinte (hors hachage) : 0xA3740, l'octet de réentrée de INT 20h (profil_v30.py)
    "temoins": [("reentree", 0xA3740)],
}
