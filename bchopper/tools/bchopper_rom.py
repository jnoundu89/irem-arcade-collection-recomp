# Battle Chopper (Irem, 1988, carte M72 avec i8751) : les ROM de l'ensemble MAME « bchopper », telles que l'utilisateur
# les apporte.
# Copyright (c) 2026, ArcRecomp. BSD 3-Clause License.
"""
L'ensemble MAME 0.289 « bchopper », décrit comme ROM_START( bchopper ) de irem/m72.cpp (ENSEMBLE), et ce que le noyau
en attend. Aucun octet de ROM n'est ici : seulement les noms de MAME, les tailles et les empreintes. Le chargement est
celui du noyau (roms.py et irem/roms.py, R2b) : chaque puce est reconnue par son CRC32 et son SHA-1 et non par son nom ;
une puce absente arrête tout.

- load_set(source) : {nom de MAME: octets} des ROM du programme (V30), du microcontrôleur et des voix, lues dans un
  dossier ou dans une archive zip.
- build_program(roms) : l'espace d'adresses du V30 vu par le code, 1 Mo : trois paires de 64 Ko entrelacées, h0/l0 en
  0x00000, h1/l1 en 0x20000 et h3/l3 en 0x60000 ; entre 0x40000 et 0x5FFFF, la région vaut 0. La carte (m72_protected_map : ROM
  0x00000-0x7FFFF, puis 0xFFFF0-0xFFFFF) ne laisse lire que 0x00000-0x7FFFF et le vecteur de RESET en 0xFFFF0, qui
  lit 0x7FFF0 (MAME recharge h3/l3 en 0xE0000). Le reste vaut 0xFF : de la RAM, la DPRAM, des registres, ou rien.
- build_mcu(roms) : la ROM interne du i8751 (4 Ko) ; build_voices(roms) : la région des voix : la ROM de 64 Ko (mh_c-v0-b), puis
  64 Ko à 0. La carte (M72_8751_TAILLE_VOIX) en prend 128 Ko ; MAME n'a que les 64 premiers, et lit sans masque.
- PROGRAM_AREAS : les zones de ROM du programme dans l'espace du V30.
- Les graphismes : GRAPHICS_ROMS (leurs noms de MAME), load_graphics(source), build_graphics(roms) qui rend les trois
  régions de MAME, « sprites » (512 Ko), « tiles0 » et « tiles1 » (256 Ko chacune, un plan chacune, comme R-Type).
- Les PROM et les PAL sont dans le zip ; MAME ne lit jamais ces deux régions.

Vérifier un zip ou un dossier : python3 -I tools/bchopper_rom.py --verifier DOSSIER_OU_ZIP
Écrire toutes les ROM sous leurs noms de MAME 0.289, pour les bancs (hors git) :
  python3 -I tools/bchopper_rom.py --extraire DOSSIER_OU_ZIP DOSSIER
Écrire les régions graphiques (sprites.bin, tiles0.bin, tiles1.bin), pour rtype/ports/banc/rendu_isole --regions (I5,
hors git) :
  python3 -I tools/bchopper_rom.py --regions DOSSIER_OU_ZIP DOSSIER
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

SET_NAME = "bchopper"
E = "entrelace"
ENSEMBLE = EnsembleIrem(
    nom=SET_NAME,
    regions={"maincpu": 0x100000, "mcu": 0x1000, "sprites": 0x80000, "tiles0": 0x40000, "tiles1": 0x40000,
             "samples": 0x20000, "proms": 0x200, "pals": 0x600},
    visibles=((0x00000, 0x80000), (0xFFFF0, 0x100000)),
    voix="samples",
    image=("sprites", "tiles0", "tiles1"),
    roms=(
        Rom("mh_c-h0-b.ic40", "maincpu", 0x00001, 0x10000, 0xF2FEAB16, "03ee874658e0f59957f8425e1ebf9c938737cc19", E),
        Rom("mh_c-l0-b.ic37", "maincpu", 0x00000, 0x10000, 0x9F887096, "4f41ef29580fc026ea91d110ec6b2e6af83dbd9a", E),
        Rom("mh_c-h1-b.ic41", "maincpu", 0x20001, 0x10000, 0xA995D64F, "43eb2eb11e6875298a6ef2b18f0f5e587f1bba16", E),
        Rom("mh_c-l1-b.ic36", "maincpu", 0x20000, 0x10000, 0x41DDA999, "4d07a399aaf16bc37b5488e3e4bb60e78811a099", E),
        Rom("mh_c-h3-b.ic43", "maincpu", 0x60001, 0x10000, 0xAB9451CA, "ec0e0ad592d8b21bb4e6927a452e3b7964cda015", E, (0xE0001,)),
        Rom("mh_c-l3-b.ic34", "maincpu", 0x60000, 0x10000, 0x11562221, "a2f136a487fb6f30350e8d1e26c0729eb0686c7d", E, (0xE0000,)),
        Rom("mh_c-pr-b.ic1", "mcu", 0x00000, 0x1000, 0x9D201FEA, "20fca55c46d756784b341bbe204388b9d836e76d"),
        Rom("mh_c-00-a.ic53", "sprites", 0x00000, 0x10000, 0xF6E6E660, "e066e5ed37719cf2b6fd36e0117f11325bb06f9c"),
        Rom("mh_c-01-b.ic52", "sprites", 0x10000, 0x10000, 0x708CDD37, "24f3fcd381422f0d75410c2af7a56744e3b4a699"),
        Rom("mh_c-10-a.ic51", "sprites", 0x20000, 0x10000, 0x292C8520, "c552090d295ee1c1ca611b0cddee356e509e2045"),
        Rom("mh_c-11-b.ic50", "sprites", 0x30000, 0x10000, 0x20904CF3, "71fe505f2da53c2eb445b7b758d257d6af42e6f1"),
        Rom("mh_c-20-a.ic49", "sprites", 0x40000, 0x10000, 0x1AB50C23, "43e2f11e5bbf157c47764e04e372f40ed68bab59"),
        Rom("mh_c-21-b.ic48", "sprites", 0x50000, 0x10000, 0xC823D34C, "47383214b6a60e0b1b70208b00c291f8ffed36bc"),
        Rom("mh_c-30-a.ic47", "sprites", 0x60000, 0x10000, 0x11F6C56B, "39a2a674698b044c84fea65ae41a9e003a50b639"),
        Rom("mh_c-31-b.ic46", "sprites", 0x70000, 0x10000, 0x23134EC5, "43453f8a13b51310e04729dc828d391ca9c04da2"),
        Rom("mh_b-a0-b.ic21", "tiles0", 0x00000, 0x10000, 0xE46ED7BF, "75abb5f40629f7c40a610a44e068b6c4e3a5126e"),
        Rom("mh_b-a1-b.ic22", "tiles0", 0x10000, 0x10000, 0x590605FF, "fbb5c0cebd28b08d4ce39db4055d6343620e0f1c"),
        Rom("mh_b-a2-b.ic20", "tiles0", 0x20000, 0x10000, 0xF8158226, "bb3a8686cd89bb8265b6b9e03682cc0bf6533793"),
        Rom("mh_b-a3-b.ic23", "tiles0", 0x30000, 0x10000, 0x0F07B9B7, "63dbec17097f07eb39299372b736fbbc1b11b65e"),
        Rom("mh_b-b0-.ic26", "tiles1", 0x00000, 0x10000, 0xB5B95776, "4685b56071b916ce712c45f24da8068dd7e40ed1"),
        Rom("mh_b-b1-.ic27", "tiles1", 0x10000, 0x10000, 0x74CA16EE, "7984bc9a0b46e1b4a8ecac7528d57606305aad73"),
        Rom("mh_b-b2-.ic25", "tiles1", 0x20000, 0x10000, 0xB82CCA04, "c12b95be311205181b01d15021bcf9f01ed3e0a3"),
        Rom("mh_b-b3-.ic24", "tiles1", 0x30000, 0x10000, 0xA7AFC920, "92c75463ada39184e731b82ef2883ae6f1f67482"),
        Rom("mh_c-v0-b.ic44", "samples", 0x00000, 0x10000, 0xD0C27E58, "fec76217cc0c04c723989c3ec127a2bd33d64c60"),
        Rom("m72_a-8l-.ic66", "proms", 0x00000, 0x100, 0xB460C438, "00e20cf754b6fd5138ee4d2f6ec28dff9e292fe6"),
        Rom("m72_a-9l-.ic75", "proms", 0x00100, 0x100, 0xA4F2C4BC, "f13b0a4b52dcc6704063b676f09d83dcba170133"),
        Rom("m72_a-3d-.ic11", "pals", 0x00000, 0x117, 0x8A3732FF, "6e3039e7dc424cbef7156312fa1ce67d7b082d30"),
        Rom("m72_a-4d-.ic19", "pals", 0x00200, 0x117, 0x56C29834, "a66c589845f9995c673325f1161c687eb90d68c1"),
        Rom("mh-c-3f-.ic13", "pals", 0x00400, 0x117, 0x2D774E1E, "373c3cbfaf983961c17ebe96b5aff850f36cb30c"),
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
    raise SystemExit("Usage : python3 -I tools/bchopper_rom.py --verifier DOSSIER_OU_ZIP\n"
                     "        python3 -I tools/bchopper_rom.py --extraire DOSSIER_OU_ZIP DOSSIER\n"
                     "        python3 -I tools/bchopper_rom.py --regions DOSSIER_OU_ZIP DOSSIER")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
