# Legend of Hero Tonma (Irem, 1989, carte M72 avec i8751) : les ROM de l'ensemble MAME « loht », telles que l'utilisateur
# les apporte.
# Copyright (c) 2026, ArcRecomp. BSD 3-Clause License.
"""
L'ensemble MAME 0.289 « loht », décrit comme ROM_START( loht ) de irem/m72.cpp (ENSEMBLE), et ce que le noyau
en attend. Aucun octet de ROM n'est ici : seulement les noms de MAME, les tailles et les empreintes. Le chargement est
celui du noyau (roms.py et irem/roms.py, R2b) : chaque puce est reconnue par son CRC32 et son SHA-1 et non par son nom ;
une puce absente arrête tout.

- load_set(source) : {nom de MAME: octets} des ROM du programme (V30), du microcontrôleur et des voix, lues dans un
  dossier ou dans une archive zip.
- build_program(roms) : l'espace d'adresses du V30 vu par le code, 1 Mo : deux paires de 128 Ko entrelacées, h0/l0 en
  0x00000 et h3/l3 en 0x40000, 512 Ko pleins. La carte (m72_protected_map : ROM
  0x00000-0x7FFFF, puis 0xFFFF0-0xFFFFF) ne laisse lire que 0x00000-0x7FFFF et le vecteur de RESET en 0xFFFF0, qui
  lit 0x7FFF0 (MAME recharge h3/l3 en 0xC0000). Le reste vaut 0xFF : de la RAM, la DPRAM, des registres, ou rien.
- build_mcu(roms) : la ROM interne du i8751 (4 Ko) ; build_voices(roms) : la région des voix : la ROM de 64 Ko (tom_m44), puis
  64 Ko à 0. La carte (M72_8751_TAILLE_VOIX) en prend 128 Ko ; MAME n'a que les 64 premiers, et lit sans masque.
- PROGRAM_AREAS : les zones de ROM du programme dans l'espace du V30.
- Les graphismes : GRAPHICS_ROMS (leurs noms de MAME), load_graphics(source), build_graphics(roms) qui rend les trois
  régions de MAME, « sprites » (512 Ko), « tiles0 » et « tiles1 » (256 Ko chacune, un plan chacune, comme R-Type).
- Les PROM et les PAL sont dans le zip ; MAME ne lit jamais ces deux régions.

Vérifier un zip ou un dossier : python3 -I tools/loht_rom.py --verifier DOSSIER_OU_ZIP
Écrire toutes les ROM sous leurs noms de MAME 0.289, pour les bancs (hors git) :
  python3 -I tools/loht_rom.py --extraire DOSSIER_OU_ZIP DOSSIER
Écrire les régions graphiques (sprites.bin, tiles0.bin, tiles1.bin), pour rtype/ports/banc/rendu_isole --regions (I5,
hors git) :
  python3 -I tools/loht_rom.py --regions DOSSIER_OU_ZIP DOSSIER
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

SET_NAME = "loht"
E = "entrelace"
ENSEMBLE = EnsembleIrem(
    nom=SET_NAME,
    regions={"maincpu": 0x100000, "mcu": 0x1000, "sprites": 0x80000, "tiles0": 0x40000, "tiles1": 0x40000,
             "samples": 0x20000, "proms": 0x200, "pals": 0x600},
    visibles=((0x00000, 0x80000), (0xFFFF0, 0x100000)),
    voix="samples",
    image=("sprites", "tiles0", "tiles1"),
    roms=(
        Rom("tom_c-h0-b.ic40", "maincpu", 0x00001, 0x20000, 0xA63204B6, "d217bc70650a1a1bbe0cf536ec3bb678f670718d", E),
        Rom("tom_c-l0-b.ic37", "maincpu", 0x00000, 0x20000, 0xE788002F, "35f509976b342fd47e645453381faa3d86645876", E),
        Rom("tom_c-h3-.ic43", "maincpu", 0x40001, 0x20000, 0x714778B5, "e2eaa35d6b5fa5df5163fe0d7b45fa66667f9947", E, (0xC0001,)),
        Rom("tom_c-l3-.ic34", "maincpu", 0x40000, 0x20000, 0x2F049B03, "21047cb10912b1fc23795673af3ea7de249328b7", E, (0xC0000,)),
        Rom("tom_c-pr-b.ic1", "mcu", 0x00000, 0x1000, 0x9C9545F1, "ca800ce7467efb877d0fff4c47d72478a991e2a9"),
        Rom("tom_m53.ic53", "sprites", 0x00000, 0x20000, 0x0B83265F, "b31918d6442b79c9fe4f20410189788b050a994e"),
        Rom("tom_m51.ic51", "sprites", 0x20000, 0x20000, 0x8EC5F6F3, "210f2753f5eeb06396758d21ab1778d459add247"),
        Rom("tom_m49.ic49", "sprites", 0x40000, 0x20000, 0xA41D3BFD, "536fb7c0321dbbc1a8b73e9647fba9c53a253fcc"),
        Rom("tom_m47.ic47", "sprites", 0x60000, 0x20000, 0x9D81A25B, "a354537c2fbba85f06485aa8487d7583a7133357"),
        Rom("tom_m21.ic21", "tiles0", 0x00000, 0x10000, 0x3CA3E771, "be052e01c5429ee89057c9d408794f2c7744047c"),
        Rom("tom_m22.ic22", "tiles0", 0x10000, 0x10000, 0x7A05EE2F, "7d1ca5db9a5a85610129e3bc6c640ade036fe7f9"),
        Rom("tom_m20.ic20", "tiles0", 0x20000, 0x10000, 0x79AA2335, "6b70c79d800a7b755aa7c9a368c4ea74029aaa1e"),
        Rom("tom_m23.ic23", "tiles0", 0x30000, 0x10000, 0x789E8B24, "e957cd25c3c155ca295ab1aea03d610f91562cfb"),
        Rom("tom_m26.ic26", "tiles1", 0x00000, 0x10000, 0x44626BF6, "571ef74d42d30a272ff0fb33f830652b4a4bad29"),
        Rom("tom_m27.ic27", "tiles1", 0x10000, 0x10000, 0x464952CF, "6b99360b6ba1ed5a72c257f51291f9f7a1ddf363"),
        Rom("tom_m25.ic25", "tiles1", 0x20000, 0x10000, 0x3DB9B2C7, "02a318ffc459c494b7f40827eff5f89b41ac0426"),
        Rom("tom_m24.ic24", "tiles1", 0x30000, 0x10000, 0xF01FE899, "c5ab967b7af55a757638bcdc9975f4b15064022d"),
        Rom("tom_m44.ic44", "samples", 0x00000, 0x10000, 0x3ED51D1F, "84f3aa17d640df91387e5f1f5b5971cf8dcd4e17"),
        Rom("m72_a-8l-.ic66", "proms", 0x00000, 0x100, 0xB460C438, "00e20cf754b6fd5138ee4d2f6ec28dff9e292fe6"),
        Rom("m72_a-9l-.ic75", "proms", 0x00100, 0x100, 0xA4F2C4BC, "f13b0a4b52dcc6704063b676f09d83dcba170133"),
        Rom("m72_a-3d-.ic11", "pals", 0x00000, 0x117, 0x8A3732FF, "6e3039e7dc424cbef7156312fa1ce67d7b082d30"),
        Rom("m72_a-4d-.ic19", "pals", 0x00200, 0x117, 0x56C29834, "a66c589845f9995c673325f1161c687eb90d68c1"),
        Rom("tom-c-3f.ic13", "pals", 0x00400, 0x117, 0x2D774E1E, "373c3cbfaf983961c17ebe96b5aff850f36cb30c"),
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
    raise SystemExit("Usage : python3 -I tools/loht_rom.py --verifier DOSSIER_OU_ZIP\n"
                     "        python3 -I tools/loht_rom.py --extraire DOSSIER_OU_ZIP DOSSIER\n"
                     "        python3 -I tools/loht_rom.py --regions DOSSIER_OU_ZIP DOSSIER")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
