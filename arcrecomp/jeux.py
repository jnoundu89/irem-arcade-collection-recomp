#!/usr/bin/env python3
# Copyright (c) 2026, Mudora. GPL-3.0.
"""
Un jeu décrit en données : jeu.toml, dans le dossier du jeu (chantier Puyo, C0, 2026-12-21 ; la refonte en fera la forme
de tous les jeux). Aucun script dans le dépôt du jeu : les outils du noyau prennent son dossier.

jeu.toml :
  [jeu]      nom (l'ensemble de MAME 0.289), titre, annee, carte, pilote (le source de MAME), archives (zip ou dossiers)
  [regions]  « région » = taille ; la région porte l'étiquette de MAME sans le « : » de tête (maincpu, upd ;
             "cslot1:maincpu" entre guillemets) ; tailles mesurées dans MAME (jeux.py mame)
  [fond]     « région » = octet de remplissage, s'il n'est pas 0 (ROMREGION_ERASEFF : 0xFF)
  [programme] le programme du processeur principal, pour les outils du noyau qui attendent un game_profile (l'analyse
             et le lift du 68000) : region, taille (les octets du programme), debut_code (le premier octet de code),
             symboles (le symbols.txt du jeu : ses racines), copies (le code que le jeu copie en RAM et y exécute :
             [[adresse en RAM, adresse en ROM, octets], ...]), zones_code (où une adresse sans racine est encore du code :
             [[première, dernière], ...]) ; jeux.profil(jeu) en fait le module
  [[roms]]   nom, region, decalage, taille, crc, sha1 et, au besoin, charge (octet, entrelace, mot_inverse),
             recharges = [décalage, ...], morceaux = [[décalage, longueur], ...] : les champs de roms.Rom
Aucun octet de ROM : des noms, des tailles, des empreintes et des places. Le chargement est celui du noyau (roms.py).

Utilisation :
  jeux.py verifier JEU                  chaque puce reconnue (taille, CRC32, SHA-1) dans les archives du jeu
  jeux.py region JEU REGION [SORTIE]    écrit la région remplie comme MAME la remplit (par défaut
                                        JEU/build/regions/REGION.bin, hors git)
  jeux.py mame JEU                      l'empreinte de chaque région dans MAME 0.289 (un passage de quelques secondes,
                                        par jeton_mame.sh), rangée dans JEU/build/regions_mame/, comparée aux nôtres
JEU : le dossier du jeu, ou son nom sous ~/ArcRecomp.
Code de sortie : 0 si tout est égal, 1 sinon, 2 en cas d'erreur.
"""
import os
import shutil
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

ICI = Path(__file__).resolve().parent
if str(ICI) not in sys.path:
    sys.path.insert(0, str(ICI))
import roms  # noqa: E402

RACINE = Path(os.environ.get("ARCRECOMP", Path.home() / "ArcRecomp"))
JETON = ICI / "irem" / "reference" / "mame" / "jeton_mame.sh"
LUA_REGIONS = ICI / "jeux_regions.lua"
MAME = ["flatpak", "run", "--command=mame"]
CHAMPS_ROM = {"nom", "region", "decalage", "taille", "crc", "sha1", "charge", "recharges", "morceaux"}


@dataclass(frozen=True)
class Jeu:
    dossier: Path
    nom: str            # l'ensemble de MAME
    titre: str
    carte: str
    archives: tuple     # les sources des ROM (zip ou dossiers)
    ensemble: roms.Ensemble
    oracle: dict        # la section [oracle] de jeu.toml (oracle/oracle.py), vide sinon
    programme: dict     # la section [programme] (profil()), vide sinon
    lisible: dict       # la section [lisible] (z80/decompiler.py), vide sinon


def dossier_du_jeu(nom_ou_chemin):
    chemin = Path(nom_ou_chemin).expanduser()
    if not (chemin / "jeu.toml").is_file():
        chemin = RACINE / "jeux" / str(nom_ou_chemin)
    if not (chemin / "jeu.toml").is_file():
        raise SystemExit(f"jeux : pas de jeu.toml dans {nom_ou_chemin} ni dans {chemin}")
    return chemin.resolve()


def charger(nom_ou_chemin):
    """Le jeu décrit par JEU/jeu.toml."""
    dossier = dossier_du_jeu(nom_ou_chemin)
    d = tomllib.loads((dossier / "jeu.toml").read_text(encoding="utf-8"))
    j = d["jeu"]
    regions = dict(d["regions"])
    puces = []
    for r in d.get("roms", ()):
        inconnus = set(r) - CHAMPS_ROM
        if inconnus:
            raise SystemExit(f"jeu.toml, {r.get('nom')} : champs inconnus {sorted(inconnus)}")
        if r["region"] not in regions:
            raise SystemExit(f"jeu.toml, {r['nom']} : région {r['region']} absente de [regions]")
        r = dict(r, recharges=tuple(r.get("recharges", ())), morceaux=tuple(tuple(m) for m in r.get("morceaux", ())))
        puces.append(roms.Rom(**r))
    ensemble = roms.Ensemble(j["nom"], regions, tuple(puces), dict(d.get("fond", {})))
    return Jeu(dossier, j["nom"], j.get("titre", j["nom"]), j.get("carte", ""),
               tuple(Path(a).expanduser() for a in j["archives"]), ensemble, dict(d.get("oracle", {})),
               dict(d.get("programme", {})), dict(d.get("lisible", {})))


def section_carte(jeu):
    """[carte] de la fiche : ce que la carte du jeu a de propre."""
    return tomllib.loads((jeu.dossier / "jeu.toml").read_text(encoding="utf-8")).get("carte", {})


def modele(jeu):
    """Le modèle de la carte ([carte] modele), ou le nom du jeu : une carte câblée autrement d'un jeu à l'autre (Tecmo)."""
    return section_carte(jeu).get("modele", jeu.nom)


def protection(jeu):
    """Les 256 réponses de la puce de protection d'un jeu Sega C-2 ([carte] protection : un chiffre hexadécimal chacune), ou b""."""
    texte = section_carte(jeu).get("protection", "")
    table = bytes(int(x, 16) for x in "".join(texte.split()))
    if len(table) not in (0, 256):
        raise SystemExit(f"jeu.toml, [carte] protection : {len(table)} valeurs, 256 attendues")
    return table


def profil(jeu):
    """(module, image) : un game_profile pour les outils du noyau qui en attendent un (m68000/analysis.py, lift.py,
    disassemble.py), tiré de [programme] de jeu.toml et posé dans sys.modules ; l'image est le programme, octet pour
    octet comme le processeur le voit (la région remplie comme MAME). Le module n'a que ce dont ces outils se servent."""
    import types
    p = jeu.programme
    if not p:
        raise SystemExit(f"{jeu.dossier}/jeu.toml : pas de section [programme]")
    taille = p["taille"]
    image = region(jeu, p["region"])[:taille]
    module = types.ModuleType("game_profile")
    module.ROOT = jeu.dossier
    module.CODE_START = p.get("debut_code", 0x1000)
    module.BINARY = jeu.nom
    module.TIMING_MODEL = True
    module.ROM_SET_TITLE = jeu.titre
    module.rom = types.SimpleNamespace(PROGRAM_SIZE=taille, PROGRAM_AREAS=[(0, taille)],
                                       canonical_address=lambda a: a if 0 <= a < taille else None)
    sys.modules["game_profile"] = module
    return module, image


def region(jeu, nom, trouvees=None):
    """La région 'nom' remplie comme MAME la remplit."""
    if trouvees is None:
        trouvees = roms.reconnaitre(jeu.ensemble, jeu.archives, (nom,))
    return roms.region(jeu.ensemble, trouvees, nom)


def fnv64(octets):
    """FNV-1a sur 64 bits, octet par octet : l'empreinte que jeux_regions.lua calcule dans MAME."""
    h = 0xCBF29CE484222325
    for b in octets:
        h = ((h ^ b) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


def lua(valeur):
    return "{" + ", ".join(f"[{lua(k)}] = {lua(v)}" for k, v in valeur.items()) + "}" if isinstance(valeur, dict) \
        else '"' + str(valeur).replace("\\", "\\\\").replace('"', '\\"') + '"'


def commande_mame(jeu, dossier, demarrage, options=(), acces=()):
    """La commande qui lance MAME 0.289 sur le jeu, par jeton_mame.sh (JETONS de l'environnement), sans fenêtre ni son,
    sans lire de configuration, avec des dossiers cfg, nvram et diff neufs sous DOSSIER (créés ici, vides), le script
    de démarrage DEMARRAGE, et les OPTIONS de MAME en plus. ACCES : d'autres dossiers que MAME doit voir (Flatpak)."""
    for d in ("cfg", "nvram", "diff"):
        shutil.rmtree(dossier / d, ignore_errors=True)   # neufs : la NVRAM d'un passage ne doit pas servir au suivant
        (dossier / d).mkdir(parents=True)
    rompath = []
    for a in jeu.archives:
        d = a if a.is_dir() else a.parent
        if d not in rompath:
            rompath.append(d)
    vus = [f"--filesystem={p}" for p in dict.fromkeys([jeu.dossier, ICI, dossier, *acces, *rompath])]
    return ["sh", str(JETON)] + MAME + vus + [
        "org.mamedev.MAME", jeu.nom, "-noreadconfig", "-rompath", ";".join(map(str, rompath)), "-video", "none",
        "-sound", "none", "-nothrottle", "-skip_gameinfo", "-cfg_directory", str(dossier / "cfg"),
        "-nvram_directory", str(dossier / "nvram"), "-diff_directory", str(dossier / "diff"),
        "-autoboot_script", str(demarrage), *options]


def regions_mame(jeu):
    """Fait relever par MAME 0.289 chaque région de la machine : {étiquette: (taille, largeur, boutisme, fnv64)}."""
    sortie = jeu.dossier / "build" / "regions_mame"
    sortie.mkdir(parents=True, exist_ok=True)
    releve = sortie / "regions.tsv"
    releve.unlink(missing_ok=True)
    demarrage = sortie / "demarrage.lua"
    demarrage.write_text(f"PARAMETRES = {lua({'sortie': str(releve)})}\n"
                         f"assert(loadfile({lua(str(LUA_REGIONS))}, \"t\", _ENV))()\n", encoding="utf-8")
    r = subprocess.run(commande_mame(jeu, sortie, demarrage), capture_output=True, text=True)
    if not releve.is_file():
        raise SystemExit(f"jeux : MAME n'a pas écrit {releve} (code {r.returncode})\n{r.stderr[-2000:]}")
    lignes = {}
    for ligne in releve.read_text().splitlines():
        etiquette, taille, largeur, boutisme, empreinte = ligne.split("\t")
        lignes[etiquette] = (int(taille), largeur, boutisme, int(empreinte, 16))
    return lignes


def comparer_a_mame(jeu):
    mame = regions_mame(jeu)
    trouvees = roms.reconnaitre(jeu.ensemble, jeu.archives)
    ecarts = egales = 0
    decrites = set(jeu.ensemble.regions)
    for etiquette, (taille, largeur, boutisme, empreinte) in sorted(mame.items()):
        nom = etiquette[1:] if etiquette.startswith(":") else etiquette
        if nom not in decrites:
            print(f"  {etiquette} : région de MAME ({taille:#x} octets, largeur {largeur}, {boutisme}) absente de jeu.toml")
            ecarts += 1
            continue
        decrites.discard(nom)
        nous = region(jeu, nom, trouvees)
        if len(nous) == taille and fnv64(nous) == empreinte:
            print(f"  {nom} : égale ({taille:#x} octets, largeur {largeur}, {boutisme})")
            egales += 1
            continue
        ecarts += 1
        if len(nous) != taille:
            print(f"  {nom} : DIFFÉRENTE, {len(nous):#x} octets chez nous, {taille:#x} dans MAME")
        elif fnv64(roms_permutees(nous)) == empreinte:
            print(f"  {nom} : DIFFÉRENTE, égale seulement en mots de 16 bits inversés")
        else:
            print(f"  {nom} : DIFFÉRENTE")
    for nom in sorted(decrites):
        print(f"  {nom} : dans jeu.toml, absente de MAME")
        ecarts += 1
    print(f"régions égales à celles de MAME 0.289 : {egales} sur {egales + ecarts} "
          f"(relevé : {jeu.dossier / 'build' / 'regions_mame' / 'regions.tsv'})")
    return 1 if ecarts else 0


def roms_permutees(octets):
    b = bytearray(octets)
    b[0::2], b[1::2] = octets[1::2], octets[0::2]
    return bytes(b)


def main(argv):
    if len(argv) < 2 or argv[0] not in ("verifier", "region", "mame"):
        print(__doc__, file=sys.stderr)
        return 2
    jeu = charger(argv[1])
    if argv[0] == "verifier":
        trouvees = roms.reconnaitre(jeu.ensemble, jeu.archives)
        print(f"{jeu.nom} : {len(trouvees)} ROM reconnues sur {len(jeu.ensemble.roms)} (taille, CRC32, SHA-1)")
        return 0
    if argv[0] == "region":
        if len(argv) < 3 or argv[2] not in jeu.ensemble.regions:
            print(f"jeux : région inconnue ; celles de {jeu.nom} : {', '.join(jeu.ensemble.regions)}", file=sys.stderr)
            return 2
        chemin = Path(argv[3]).expanduser() if len(argv) > 3 else jeu.dossier / "build" / "regions" / f"{argv[2]}.bin"
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_bytes(region(jeu, argv[2]))
        print(f"{chemin} ({chemin.stat().st_size:#x} octets, hors git)")
        return 0
    return comparer_a_mame(jeu)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
