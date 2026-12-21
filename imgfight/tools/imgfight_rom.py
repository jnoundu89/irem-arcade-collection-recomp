# Image Fight (Irem, 1988, carte M72 avec i8751) : les ROM de l'ensemble MAME « imgfight », telles que l'utilisateur
# les apporte.
# Copyright (c) 2026, ArcRecomp. BSD 3-Clause License.
"""
L'ensemble MAME 0.289 « imgfight », décrit comme ROM_START( imgfight ) de irem/m72.cpp (ENSEMBLE), et ce que le noyau
en attend. Aucun octet de ROM n'est ici : seulement les noms de MAME, les tailles et les empreintes. Le chargement est
celui du noyau (roms.py et irem/roms.py, R2b) : chaque puce est reconnue par son CRC32 et son SHA-1 et non par son nom ;
une puce absente arrête tout.

- load_set(source) : {nom de MAME: octets} des ROM du programme (V30), du microcontrôleur et des voix, lues dans un
  dossier ou dans une archive zip.
- build_program(roms) : l'espace d'adresses du V30 vu par le code, 1 Mo : h0/l0 (64 Ko chacune, entrelacées) en
  0x00000, h3/l3 (128 Ko chacune) en 0x40000. La carte (m72_protected_map : ROM 0x00000-0x7FFFF, puis 0xFFFF0-0xFFFFF)
  ne laisse lire que 0x00000-0x7FFFF et le vecteur de RESET en 0xFFFF0, qui lit 0x7FFF0 (MAME recharge h3/l3 en
  0xC0000). Entre 0x20000 et 0x3FFFF, la région vaut 0, comme MAME la remplit (jamais lu, mesuré en I1). Le reste
  vaut 0xFF : de la RAM, la DPRAM, des registres, ou rien ; jamais du code de la ROM.
- build_mcu(roms) : la ROM interne du i8751 (4 Ko) ; build_voices(roms) : la ROM des voix (128 Ko), que le MCU lit.
- PROGRAM_AREAS : les zones de ROM du programme dans l'espace du V30.
- Les graphismes : GRAPHICS_ROMS (leurs noms de MAME), load_graphics(source), build_graphics(roms) qui rend les trois
  régions de MAME, « sprites » (512 Ko), « tiles0 » et « tiles1 » (256 Ko chacune, un plan chacune, comme R-Type).
- Les PROM et les PAL sont dans le zip ; MAME ne lit jamais ces deux régions.

Vérifier un zip ou un dossier : python3 -I tools/imgfight_rom.py --verifier DOSSIER_OU_ZIP
Écrire toutes les ROM sous leurs noms de MAME 0.289, pour les bancs (hors git) :
  python3 -I tools/imgfight_rom.py --extraire DOSSIER_OU_ZIP DOSSIER
Écrire les régions graphiques (sprites.bin, tiles0.bin, tiles1.bin), pour rtype/ports/banc/rendu_isole --regions (I5,
hors git) :
  python3 -I tools/imgfight_rom.py --regions DOSSIER_OU_ZIP DOSSIER
"""
import importlib.util
import os
import sys
from pathlib import Path


def _noyau_sur_le_chemin():
    """Le noyau n'est pas sur le chemin (un outil du jeu lancé seul) : celui de ARCRECOMP_NOYAU ou du sous-module
    tools/core, puis celui de l'espace de travail (~/ArcRecomp/arcrecomp), en fin de chemin."""
    def trouve():
        try:
            return importlib.util.find_spec("irem.roms") is not None
        except ModuleNotFoundError:
            return False

    outils = Path(__file__).resolve().parent
    for noyau in (Path(os.environ.get("ARCRECOMP_NOYAU", outils / "core")).expanduser(), outils.parents[1] / "arcrecomp"):
        if trouve():
            return
        sys.path.append(str(noyau.resolve()))


_noyau_sur_le_chemin()
from irem import roms  # noqa: E402
from irem.roms import EnsembleIrem, Rom  # noqa: E402

SET_NAME = "imgfight"
E = "entrelace"
ENSEMBLE = EnsembleIrem(
    nom=SET_NAME,
    regions={"maincpu": 0x100000, "mcu": 0x1000, "sprites": 0x80000, "tiles0": 0x40000, "tiles1": 0x40000,
             "samples": 0x20000, "proms": 0x200, "pals": 0x600},
    visibles=((0x00000, 0x80000), (0xFFFF0, 0x100000)),
    voix="samples",
    image=("sprites", "tiles0", "tiles1"),
    roms=(
        Rom("if_c-h0-a.ic40", "maincpu", 0x00001, 0x10000, 0xF5C94464, "5964a00d21ebb358eecc0f10f6221fb684f284df", E),
        Rom("if_c-l0-a.ic37", "maincpu", 0x00000, 0x10000, 0x87C534FE, "10c231a2b3046a711a1fdcc6c1631a7378295f2f", E),
        Rom("if_c-h3-.ic43", "maincpu", 0x40001, 0x20000, 0xEA030541, "ee4c12773ecced2d755443ce0ca78fb2b2c04805", E,
            (0xC0001,)),
        Rom("if_c-l3-.ic34", "maincpu", 0x40000, 0x20000, 0xC66AE348, "eca5096ebd5bffc6e68f3fc9969cda9679bd921f", E,
            (0xC0000,)),
        Rom("if_c-pr-a.ic1", "mcu", 0x0000, 0x1000, 0x55F10458, "d520ec2b075c94d76d97e0105644ff96384b378c"),
        Rom("if-c-00.ic53", "sprites", 0x00000, 0x20000, 0x745E6638, "43fb1f9da4190fea67eee3aee8caf4219becc21b"),
        Rom("if-c-10.ic51", "sprites", 0x20000, 0x20000, 0xB7108449, "1f41ebe7164fab86958caaf6749b99425e682657"),
        Rom("if-c-20.ic49", "sprites", 0x40000, 0x20000, 0xAEF33CBA, "2d8a8458207d0c790c81b1285366463c8540d190"),
        Rom("if-c-30.ic47", "sprites", 0x60000, 0x20000, 0x1F98E695, "5fddcfb17523f8e96f4b85f0cb15d837b81f2bd4"),
        Rom("if_b-a0.ic21", "tiles0", 0x00000, 0x10000, 0x34EE2D77, "38826e0318aa8da893fa4c93f217288c015df606"),
        Rom("if_b-a1.ic22", "tiles0", 0x10000, 0x10000, 0x6BD2845B, "149cf14f919590da88b9a8e254690da010709862"),
        Rom("if_b-a2.ic20", "tiles0", 0x20000, 0x10000, 0x090D50E5, "4f2a7c76320b3f8dafae90a246187e034fe7562b"),
        Rom("if_b-a3.ic23", "tiles0", 0x30000, 0x10000, 0x3A8E3083, "8a75d556790b6bea41ead1a5f95589dd293bdf4e"),
        Rom("if_b-b0.ic26", "tiles1", 0x00000, 0x10000, 0xB425C829, "0ccd487dba00bb7cb0ff5d1c67f8fee3e68df5d8"),
        Rom("if_b-b1.ic27", "tiles1", 0x10000, 0x10000, 0xE9BFE23E, "f97a68dbdce7e06d07faab19acf7625cdc8eeaa8"),
        Rom("if_b-b2.ic25", "tiles1", 0x20000, 0x10000, 0x256E50F2, "9e9fda4f1f1449548942c0da4478f61fe0d263d1"),
        Rom("if_b-b3.ic24", "tiles1", 0x30000, 0x10000, 0x4C682785, "f61f1227e0ad629fdfca106306b17a9f6a9959e3"),
        Rom("if_c-v0.ic44", "samples", 0x00000, 0x10000, 0xCB64A194, "940fad6b9147bccc8290e112f5973f8ea062b52f"),
        Rom("if_c-v1.ic45", "samples", 0x10000, 0x10000, 0x45B68BF5, "2fb28793019ca85b3b6d7c4c31eedff1d71f2d83"),
        Rom("m72_a-8l-.ic66", "proms", 0x0000, 0x100, 0xB460C438, "00e20cf754b6fd5138ee4d2f6ec28dff9e292fe6"),
        Rom("m72_a-9l-.ic75", "proms", 0x0100, 0x100, 0xA4F2C4BC, "f13b0a4b52dcc6704063b676f09d83dcba170133"),
        Rom("m72_a-3d-.ic11", "pals", 0x0000, 0x117, 0x8A3732FF, "6e3039e7dc424cbef7156312fa1ce67d7b082d30"),
        Rom("m72_a-4d-.ic19", "pals", 0x0200, 0x117, 0x56C29834, "a66c589845f9995c673325f1161c687eb90d68c1"),
        Rom("if-c-3f-.ic13", "pals", 0x0400, 0x117, 0x2D774E1E, "373c3cbfaf983961c17ebe96b5aff850f36cb30c"),
    ),
)
REGIONS_DU_PROGRAMME = ("maincpu", "mcu", "samples")    # ce que load_set lit : le V30, le MCU et les voix
GRAPHICS_REGIONS = ("sprites", "tiles0", "tiles1")
GRAPHICS_ROMS = tuple(r.nom for r in ENSEMBLE.roms_de(GRAPHICS_REGIONS))
PROGRAM_SIZE = 0x80000
SPACE_SIZE = 0x100000
RESET_MIRROR = (0xFFFF0, 0x7FFF0, 16)     # (adresse du V30, adresse dans la ROM, longueur)
PROGRAM_AREAS = ((0x00000, PROGRAM_SIZE), (RESET_MIRROR[0], RESET_MIRROR[2]))

load_set, build_program = roms.interface(ENSEMBLE, REGIONS_DU_PROGRAMME)


def load_graphics(source):
    """{nom de MAME: octets} des ROM graphiques, reconnues par leur contenu."""
    return roms.reconnaitre(ENSEMBLE, source, GRAPHICS_REGIONS)


def build_graphics(puces):
    """Les régions de MAME : {"sprites": 512 Ko, "tiles0": 256 Ko, "tiles1": 256 Ko}."""
    return {nom: roms.region(ENSEMBLE, puces, nom) for nom in GRAPHICS_REGIONS}


def build_mcu(puces):
    return roms.region(ENSEMBLE, puces, "mcu")


def build_voices(puces):
    return roms.region(ENSEMBLE, puces, "samples")


def main(argv):
    if len(argv) == 3 and argv[0] == "--extraire":
        trouvees = roms.extraire(ENSEMBLE, argv[1], argv[2])
        print(f"{argv[2]} : {len(trouvees)} ROM sous leurs noms de MAME (ne jamais les mettre dans git)")
        return 0
    if len(argv) == 3 and argv[0] == "--regions":
        dossier = Path(argv[2])
        dossier.mkdir(parents=True, exist_ok=True)
        for nom, octets in build_graphics(load_graphics(argv[1])).items():
            (dossier / f"{nom}.bin").write_bytes(octets)
        print(f"{dossier} : sprites.bin, tiles0.bin et tiles1.bin (ne jamais les mettre dans git)")
        return 0
    if len(argv) == 2 and argv[0] == "--verifier":
        trouvees = roms.reconnaitre(ENSEMBLE, argv[1])
        print(f"{argv[1]} : les {len(trouvees)} ROM de l'ensemble « {SET_NAME} » sont reconnues (taille, CRC32, SHA-1)")
        return 0
    raise SystemExit("Usage : python3 -I tools/imgfight_rom.py --verifier DOSSIER_OU_ZIP\n"
                     "        python3 -I tools/imgfight_rom.py --extraire DOSSIER_OU_ZIP DOSSIER\n"
                     "        python3 -I tools/imgfight_rom.py --regions DOSSIER_OU_ZIP DOSSIER")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
