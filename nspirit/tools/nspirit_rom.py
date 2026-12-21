# Ninja Spirit (Irem, 1988, carte M72 avec i8751) : les ROM de l'ensemble MAME « nspirit », telles que l'utilisateur
# les apporte.
# Copyright (c) 2026, ArcRecomp. BSD 3-Clause License.
"""
L'ensemble MAME 0.289 « nspirit », décrit comme ROM_START( nspirit ) de irem/m72.cpp (ENSEMBLE), et ce que le noyau
en attend. Aucun octet de ROM n'est ici : seulement les noms de MAME, les tailles et les empreintes. Le chargement est
celui du noyau (roms.py et irem/roms.py, R2b) : chaque puce est reconnue par son CRC32 et son SHA-1 et non par son nom ;
une puce absente arrête tout.

- load_set(source) : {nom de MAME: octets} des ROM du programme (V30), du microcontrôleur et des voix, lues dans un
  dossier ou dans une archive zip.
- build_program(roms) : l'espace d'adresses du V30 vu par le code, 1 Mo : quatre paires de 64 Ko entrelacées (h0/l0 à
  h3/l3) en 0x00000, 0x20000, 0x40000 et 0x60000, soit 512 Ko pleins. La carte (m72_protected_map : ROM
  0x00000-0x7FFFF, puis 0xFFFF0-0xFFFFF) ne laisse lire que 0x00000-0x7FFFF et le vecteur de RESET en 0xFFFF0, qui
  lit 0x7FFF0 (MAME recharge h3/l3 en 0xE0000). Le reste vaut 0xFF : de la RAM, la DPRAM, des registres, ou rien.
- build_mcu(roms) : la ROM interne du i8751 (4 Ko) ; build_voices(roms) : la région des voix : la ROM de 64 Ko (nin-v0), puis
  64 Ko à 0. La carte (M72_8751_TAILLE_VOIX) en prend 128 Ko ; MAME n'a que les 64 premiers, et lit sans masque.
- PROGRAM_AREAS : les zones de ROM du programme dans l'espace du V30.
- Les graphismes : GRAPHICS_ROMS (leurs noms de MAME), load_graphics(source), build_graphics(roms) qui rend les trois
  régions de MAME, « sprites » (512 Ko), « tiles0 » et « tiles1 » (256 Ko chacune, un plan chacune, comme R-Type).
- Les PROM et les PAL sont dans le zip ; MAME ne lit jamais ces deux régions.

Vérifier un zip ou un dossier : python3 -I tools/nspirit_rom.py --verifier DOSSIER_OU_ZIP
Écrire toutes les ROM sous leurs noms de MAME 0.289, pour les bancs (hors git) :
  python3 -I tools/nspirit_rom.py --extraire DOSSIER_OU_ZIP DOSSIER
Écrire les régions graphiques (sprites.bin, tiles0.bin, tiles1.bin), pour rtype/ports/banc/rendu_isole --regions (I5,
hors git) :
  python3 -I tools/nspirit_rom.py --regions DOSSIER_OU_ZIP DOSSIER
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

SET_NAME = "nspirit"
E = "entrelace"
ENSEMBLE = EnsembleIrem(
    nom=SET_NAME,
    regions={"maincpu": 0x100000, "mcu": 0x1000, "sprites": 0x80000, "tiles0": 0x40000, "tiles1": 0x40000,
             "samples": 0x20000, "proms": 0x200, "pals": 0x600},
    visibles=((0x00000, 0x80000), (0xFFFF0, 0x100000)),
    voix="samples",
    image=("sprites", "tiles0", "tiles1"),
    roms=(
        Rom("nin_c-h0-b.ic40", "maincpu", 0x00001, 0x10000, 0x035692FA, "d5ab54488344bf405063737ed55d68ff1e64b55f", E),
        Rom("nin_c-l0-b.ic37", "maincpu", 0x00000, 0x10000, 0x9A405898, "b28d71c1a6410720a37e6b6518b3cc66d4c32972", E),
        Rom("nin_c-h1-.ic41", "maincpu", 0x20001, 0x10000, 0xCBC10586, "9b1935ea9ebb21fe42ee3a57d6c10f1e8516f23c", E),
        Rom("nin_c-l1-.ic36", "maincpu", 0x20000, 0x10000, 0xB75C9A4D, "03c28896cbe0c9f778c259d59d2e69796902daa8", E),
        Rom("nin_c-h2-.ic42", "maincpu", 0x40001, 0x10000, 0x8AD818FA, "dd25e79b656b7fc6c31d1f8971fd0916295ccdb0", E),
        Rom("nin_c-l2-.ic35", "maincpu", 0x40000, 0x10000, 0xC52CA78C, "2b40cce5a1f5c588b49634e7fd4bc28c9160fe43", E),
        Rom("nin_c-h3-b.ic43", "maincpu", 0x60001, 0x10000, 0x501104EF, "e44e060c072affd359e52bf6606b1dd565368d44", E, (0xE0001,)),
        Rom("nin_c-l3-b.ic34", "maincpu", 0x60000, 0x10000, 0xFD7408B8, "3cbe72835a561c50265a047f0f5cd62db48378fd", E, (0xE0000,)),
        Rom("nin_c-pr-b.ic1", "mcu", 0x00000, 0x1000, 0x0F7B2713, "d56d73dc023df65ba178e9453a17770be4286023"),
        Rom("nin-r00.ic53", "sprites", 0x00000, 0x20000, 0x5F61D30B, "7754697e43f6117fa604f50885b76014b1dc5760"),
        Rom("nin-r10.ic51", "sprites", 0x20000, 0x20000, 0x0CAAD107, "c4eff00327313e05ac8f7c6dbee3a0de1c83fadd"),
        Rom("nin-r20.ic49", "sprites", 0x40000, 0x20000, 0xEF3617D3, "16c175cf45559aacdea6e4002dd8a87f16817cfb"),
        Rom("nin-r30.ic47", "sprites", 0x60000, 0x20000, 0x175D2A24, "d1887efd4d8e74c38c53dbbc541ca8d17f29eb59"),
        Rom("nin_b-a0.ic21", "tiles0", 0x00000, 0x10000, 0x63F8F658, "82c02d0f7a2d95dfd8d300c46312d511524775ce"),
        Rom("nin_b-a1.ic22", "tiles0", 0x10000, 0x10000, 0x75EB8306, "2abc359a0bb2863759a68ed60e730761b9751829"),
        Rom("nin_b-a2.ic20", "tiles0", 0x20000, 0x10000, 0xDF532172, "58b5a79a57e71405b3e1abd41d54cf6a4d12873a"),
        Rom("nin_b-a3.ic23", "tiles0", 0x30000, 0x10000, 0x4DEDD64C, "8a5c73a024d95e6fe3ab70daafcd5b235418ad36"),
        Rom("b0.ic26", "tiles1", 0x00000, 0x10000, 0x1B0E08A6, "892686594970c264babbe8673c258929a5e480f6"),
        Rom("b1.ic27", "tiles1", 0x10000, 0x10000, 0x728727F0, "2f594c77a847ebee71c9da8a644f83ea2a1313d7"),
        Rom("b2.ic25", "tiles1", 0x20000, 0x10000, 0xF87EFD75, "16474c7ab57b4fbb5cb50799ea6a2326c66706b5"),
        Rom("b3.ic24", "tiles1", 0x30000, 0x10000, 0x98856CB4, "aa4fbae972d2e827c75650a71ab4ef73a33cd018"),
        Rom("nin-v0.ic44", "samples", 0x00000, 0x10000, 0xA32E8CAF, "63d56ad3a63fb089056e4a170159120287594ea8"),
        Rom("m72_a-8l-.ic66", "proms", 0x00000, 0x100, 0xB460C438, "00e20cf754b6fd5138ee4d2f6ec28dff9e292fe6"),
        Rom("m72_a-9l-.ic75", "proms", 0x00100, 0x100, 0xA4F2C4BC, "f13b0a4b52dcc6704063b676f09d83dcba170133"),
        Rom("m72_a-3d-.ic11", "pals", 0x00000, 0x117, 0x8A3732FF, "6e3039e7dc424cbef7156312fa1ce67d7b082d30"),
        Rom("m72_a-4d-.ic19", "pals", 0x00200, 0x117, 0x56C29834, "a66c589845f9995c673325f1161c687eb90d68c1"),
        Rom("nin-c-3f.ic13", "pals", 0x00400, 0x117, 0xD1F3A2E2, "b84d734d3cd6b4ab656fbfe686daf857d61aff31"),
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
    raise SystemExit("Usage : python3 -I tools/nspirit_rom.py --verifier DOSSIER_OU_ZIP\n"
                     "        python3 -I tools/nspirit_rom.py --extraire DOSSIER_OU_ZIP DOSSIER\n"
                     "        python3 -I tools/nspirit_rom.py --regions DOSSIER_OU_ZIP DOSSIER")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
