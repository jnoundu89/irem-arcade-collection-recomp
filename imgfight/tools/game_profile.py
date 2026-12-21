# Image Fight (Irem, 1988, carte M72 avec un i8751) : ce que le noyau ArcRecomp doit savoir du jeu.
# Copyright (c) 2026, ArcRecomp. BSD 3-Clause License.
#
# Phase I1 (l'oracle) ; I4 (la traduction du V30) : profil_v30.py. La carte (I3) viendra compléter ce fichier.
import sys
from pathlib import Path

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parent))

# L'analyse et la traduction du V30 (I4) : dans profil_v30.py, repris ici tel quel, comme R-Type II
from profil_v30 import *  # noqa: E402,F401,F403

ROOT = Path(__file__).resolve().parent.parent
GAME = "imgfight"
ROM_SET_TITLE = "Image Fight (World)"
CPU = "V30"

# ---- La carte : MAME 0.289, irem/m72.cpp, configuration m72_8751 (m72_protected_map, m72_protected_portmap,
# sound_protected_portmap, mcu_data_map) ; mesuré dans MAME (I1, imgfight/build/sonde/) :
# - V30 à 8 MHz : ROM 0x00000-0x7FFFF (0x20000-0x3FFFF vaut 0, jamais lu), 0xFFFF0 lit 0x7FFF0 ; RAM de travail
#   0xA0000-0xA3FFF ; DPRAM (MB8421, 2 K × 16) en 0xB0000-0xB0FFF ; le reste comme R-Type (sprites, palettes, plans,
#   RAM du Z80 en 0xE0000). Ports comme R-Type, plus 0xC0 : le second verrou du son (« soundlatch2 »), qui fait la
#   NMI du Z80.
# - Le code est dans CS = 0x0040, comme R-Type. INT 20h (0x0049E) est la trame, INT 22h (0x0049C) la ligne raster.
# - Démarrage : le V30 exécute du code que le MCU écrit dans la DPRAM, de la trame 16 à la trame 481 (environ 20
#   millions de lectures, des dizaines de blocs successifs dans B000:0000-01FF) ; pas d'interruption de trame avant
#   la trame 486 (deux lectures du vecteur à la trame 350 : la somme de contrôle de la ROM, comme R-Type).
# - Ensuite, à chaque trame, le V30 écrit le dernier mot de la DPRAM (0xB0FFE, INT0 du MCU) et le MCU en lit les deux
#   octets (0xCFFE-0xCFFF, ce qui baisse INT0).
# - Les voix : le V30 écrit le numéro au port 0xC0 ; le Z80, réveillé par sa NMI, le lit au port 0x84 et l'écrit au
#   port 0x82 (« mculatch », INT1 du MCU) ; le MCU pose l'adresse (MOVX 0x0000 et 0x0001), lit les octets (MOVX
#   0x0000, environ 146 par trame, à 8 kHz) et les sort sur son port 1 (le DAC). INT0 et INT1 sont prises sur le
#   niveau (IT0 = IT1 = 0) ; les minuteurs 0 et 1 tournent (TCON = 0x50 pendant une voix).
# - Le MCU (8 MHz, 12 périodes par cycle machine) : Lua voit ses registres (sauf SCON, PCON, SBUF), sa RAM interne
#   (espace « idata », 0x00-0x7F ; 0x80-0xFF lit 0) et ses espaces « xdata » et « sfr » (écoutes possibles).
# - DSW au repos 0xF5FF (3 vies, Normal, 1C_1C, mode 1, sons de démo, droite, sans arrêt).
CARTE = {
    "modele": "m72_8751",
    "dsw_repos": 0xF5FF,
}

# ---- Oracle MAME (I1) : MAME 0.289, ensemble « imgfight ». Adresses linéaires du V30. ----
ORACLE = {
    "set": "imgfight",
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
    },
    # Octets relevés à chaque empreinte (hors hachage), trouvés en I1 (vidages de la RAM et écoutes dans MAME) :
    # - 0xA33CE : l'octet de réentrée de INT 20h (0040:009E fait « test byte [33CEh],0FFh / mov byte [33CEh],1 / ei »,
    #   DS = A000h) : non nul à l'entrée, c'est une trame de ralentissement, comme 0x42F18 sur R-Type ;
    # - 0xA333C : les vies (3 au départ, baisse 84 trames après la mort, à la réapparition) ;
    # - 0xA32ED : change à chaque étape (0, 2, 6, 8, 18, 20 : pas un simple compteur) ;
    # - 0xA33DD : 0xFF quand le vaisseau n'est pas en jeu (départ, explosion), 0 sinon.
    # L'aide (« tenir A0042 10 ») : 0xA0042 est la minuterie d'invulnérabilité après la réapparition. La routine du
    # vaisseau (0040:3B56, objet en DS:0040) ne regarde pas les collisions tant qu'elle n'est pas nulle (elle la
    # décrémente à chaque trame). Tenue à 0x10, le vaisseau ne meurt plus (mesuré sur 60 000 trames, 7 étapes).
    # Le jeu a aussi un interrupteur d'invulnérabilité (bit 0x4000 de la copie des DSW en 0xA3292, testé en
    # 0040:3C3A), mais il est effacé à chaque trame (« and word [3292h],0BFF3h ») : inutilisable.
    "temoins": [("reentree", 0xA33CE), ("vies", 0xA333C), ("etape", 0xA32ED), ("hors_jeu", 0xA33DD)],
}
