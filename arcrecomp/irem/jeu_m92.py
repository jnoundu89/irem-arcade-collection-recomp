#!/usr/bin/env python3
# Copyright (c) 2026, Mudora. GPL-3.0.
"""
Un jeu de la carte M92 (Irem : un V33 pour le jeu, un V35 chiffré pour le son) décrit en données (refonte, R3, 2026-12-22) :
son jeu.toml tient lieu de tools/<jeu>_rom.py, profil_v30.py, game_profile.py, v35.py, obtenir_table_v35.py et ports/sdl/*.c.
La lecture du jeu.toml, l'oracle et les scénarios sont ceux de la famille M72 (jeu_m72.py).

- installer(jeu, cpu) : pose dans sys.modules « <nom>_rom », « profil_v30 » et « game_profile » (mêmes noms, valeurs et types
  que ceux qu'on écrivait à la main) ; cpu « V35 » (ou ARC_CPU=V35 dans l'environnement) : le profil du programme du son ;
- ecrire_frontal(jeu, dossier) : la description du jeu pour le port commun de la M92 (cartes/irem-m92/port/jeu_m92.h) ;
- table_v35(jeu) : build/v35_dechiffrement.bin, la table de déchiffrement des opcodes du V35, celle de MAME 0.289 (lue dans
  irem_cpu.cpp, ou demandée à son cœur compilé), vérifiée par son SHA-256 ; hors git, et jamais dans le jeu ;
- ecrire_executees(jeu) : le fichier des adresses du V33 exécutées dans les scénarios (build/couverture), pour qu'une copie neuve
  du dépôt traduise à l'identique.

jeu.toml, en plus de ce que lit jeu_m72.py :
  [ensemble]  regions_graphiques, miroir_ith (le miroir des 64 premiers Ko en 0xC0000)
  [v30]       decompilateur, vecteurs_carte (début, fin), vecteurs_ignores, executees (le fichier), trampolines
  [v35]       garde, nom_court, zones_code, vecteurs, noms_racines, symboles, attentes, table_mame, table_sha256
  [frontal]   zip, police (signes, fond, ombre, deux_points), version_disque, vblank_acceleration, puces_son, ordre_roms

Utilisation :
  jeu_m92.py comparer JEU           les modules tirés de jeu.toml contre ceux de JEU/tools (V33 et V35)
  jeu_m92.py frontal JEU DOSSIER    écrit le C du frontal dans DOSSIER
  jeu_m92.py table JEU [irem_cpu.cpp | --mame]   écrit JEU/build/v35_dechiffrement.bin
  jeu_m92.py executees JEU          réécrit le fichier des adresses exécutées depuis JEU/build/couverture
Code de sortie : 0 si tout va, 1 sinon, 2 en cas d'erreur.
"""
import hashlib
import os
import re
import subprocess
import sys
import types
import urllib.request
from pathlib import Path

ICI = Path(__file__).resolve().parent          # arcrecomp/irem
NOYAU = ICI.parent
if str(NOYAU) not in sys.path:
    sys.path.insert(0, str(NOYAU))
from irem import jeu_m72, roms  # noqa: E402
from irem.jeu_m72 import _c, _h, _n_uplets, lire  # noqa: E402
from irem.roms import EnsembleIrem  # noqa: E402

# Les régions de MAME dans le frontal (cartes/irem-m92/port/jeu_m92.h, dans l'ordre de l'énumération)
REGIONS_FRONTAL = (("maincpu", "JEU_M92_PROGRAMME"), ("soundcpu", "JEU_M92_SON"), ("gfx1", "JEU_M92_TUILES"),
                   ("gfx2", "JEU_M92_SPRITES"), ("irem", "JEU_M92_ECHANTILLONS"))
# Le source de MAME 0.289 qui porte les tables de déchiffrement des V35 d'Irem (BSD-3-Clause, Bryan McPhail)
IREM_CPU = "https://raw.githubusercontent.com/mamedev/mame/mame0289/src/mame/irem/irem_cpu.cpp"


# ---- les modules du noyau ----

def _executees(dossier, fichier, versionne=False):
    """Les adresses du V33 exécutées dans les scénarios : build/couverture (m92ref --couverture), ou à défaut le fichier versionné
    qui les résume (une ligne par suite : l'adresse de la première instruction, puis l'écart jusqu'à chaque suivante)."""
    couverture = dossier / "build" / "couverture"
    adresses = set()
    if versionne or not couverture.is_dir():
        for ligne in (dossier / fichier).read_text(encoding="utf-8").splitlines():
            if ligne.startswith("#"):
                continue
            debut, _, ecarts = ligne.partition(" ")
            adresse = int(debut, 16)
            adresses.add(adresse)
            for ecart in ecarts:
                adresse += int(ecart)
                adresses.add(adresse)
        return adresses
    for f in sorted(couverture.glob("*.txt")):
        for ligne in f.read_text(encoding="utf-8").splitlines():
            if ligne.startswith("X "):
                adresses.add(int(ligne.split()[2], 16))
    return adresses or None


def installer(jeu, cpu=None):
    """Pose « <nom>_rom », « profil_v30 » et « game_profile » dans sys.modules ; rend game_profile. cpu : « V33 » (par défaut,
    ou ARC_CPU) ou « V35 »."""
    cpu = cpu or os.environ.get("ARC_CPU") or "V33"
    j, d = lire(jeu)
    e = d["ensemble"]
    nom = j.nom

    rom = types.ModuleType(f"{nom}_rom")
    rom.SET_NAME = nom
    rom.ENSEMBLE = EnsembleIrem(nom=nom, regions=dict(d["regions"]), roms=j.ensemble.roms, fond=dict(d.get("fond", {})),
                                programme=e.get("programme", "maincpu"), visibles=_n_uplets(e["visibles"]),
                                son=e.get("son"), voix=e.get("voix"), image=tuple(e.get("image", ())))
    rom.REGIONS_DU_PROGRAMME = tuple(e["regions_du_programme"])
    rom.REGIONS_GRAPHIQUES = tuple(e["regions_graphiques"])
    rom.PROGRAM_SIZE = e["taille_programme"]
    rom.RESET_MIRROR = tuple(e["miroir_reset"])
    rom.PROGRAM_AREAS = ((0x00000, rom.PROGRAM_SIZE), (rom.RESET_MIRROR[0], rom.RESET_MIRROR[2]))
    rom.ITH_MIRROR = tuple(e["miroir_ith"])

    def canonical_address(address):
        """L'adresse de la ROM d'une adresse du V33 (les miroirs sont des copies), ou None."""
        if 0 <= address < rom.PROGRAM_SIZE:
            return address
        for cible, origine, longueur in (rom.ITH_MIRROR, rom.RESET_MIRROR):
            if cible <= address < cible + longueur:
                return origine + address - cible
        return None

    def load_set(source):
        """{nom de MAME: octets} des ROM du programme du V33, du son, des échantillons et des graphismes."""
        return roms.reconnaitre(rom.ENSEMBLE, source, rom.REGIONS_DU_PROGRAMME + rom.REGIONS_GRAPHIQUES)

    def build_program(puces):
        """L'espace du V33 (1 Mo) : la ROM, ses miroirs, 0xFF ailleurs."""
        region = roms.region(rom.ENSEMBLE, puces, rom.ENSEMBLE.programme)
        image = bytearray(b"\xff" * 0x100000)
        image[:rom.PROGRAM_SIZE] = region[:rom.PROGRAM_SIZE]
        for debut, source, longueur in (rom.ITH_MIRROR, rom.RESET_MIRROR):
            image[debut:debut + longueur] = region[source:source + longueur]
        return bytes(image)

    rom.canonical_address, rom.load_set, rom.build_program = canonical_address, load_set, build_program

    v = d["v30"]
    profil = types.ModuleType("profil_v30")
    profil.rom = rom
    profil.TRANSLATOR = v["traducteur"]
    profil.DECOMPILER = v["decompilateur"]
    profil.BOARD_VECTORS = range(*v["vecteurs_carte"])
    profil.GUARD = v["garde"]
    profil.CPU = d["jeu"]["cpu"]
    profil.CODE_ZONES = _n_uplets(v["zones_code"])
    profil.RESET = tuple(v["reset"])
    profil.VECTORS = v["vecteurs"]
    profil.VECTEURS_IGNORES = tuple(v.get("vecteurs_ignores", ()))
    profil.WAITS = {a: b for a, b in v.get("attentes", ())}
    profil.SORTIES = {a: b for a, b in v.get("sorties", ())}
    profil.RACINES_PROFIL = _n_uplets(v.get("racines", ()))
    profil.POINTEURS_ECARTES = {a: pourquoi for a, pourquoi in v.get("pointeurs_ecartes", ())}
    profil.TEMOIN_TRAME = v.get("temoin_trame")
    profil.NOM_JEU = d["jeu"]["nom_court"]
    profil.NOMS_RACINES = {a: n for a, n in v["noms_racines"]}
    profil.EXECUTEES = _executees(j.dossier, v["executees"]) if "executees" in v else None
    if cpu == "V35":
        s = d["v35"]
        table = j.dossier / "build" / "v35_dechiffrement.bin"
        if not table.is_file():
            raise SystemExit(f"{table} absente : arc table {nom}")
        profil.CPU = "V35"
        profil.TABLE = table.read_bytes()
        profil.GUARD = s["garde"]
        profil.CODE_ZONES = _n_uplets(s["zones_code"])
        profil.VECTORS = s["vecteurs"]
        profil.VECTEURS_IGNORES = tuple(s.get("vecteurs_ignores", ()))
        profil.NOM_JEU = s["nom_court"]
        profil.NOMS_RACINES = {a: n for a, n in s["noms_racines"]}
        profil.SYMBOLES = j.dossier / s["symboles"]
        profil.WAITS = {a: b for a, b in s["attentes"]}
        profil.SORTIES = {a: b for a, b in s.get("sorties", ())}
        profil.RACINES_PROFIL = _n_uplets(s.get("racines", ()))

        def build_v35(puces):
            """L'espace du V35 (1 Mo) : sa ROM chiffrée, et son RESET, le miroir de ses 16 derniers octets ; 0xFF ailleurs."""
            region = roms.region(rom.ENSEMBLE, puces, rom.ENSEMBLE.son)
            image = bytearray(b"\xff" * 0x100000)
            image[:len(region)] = region
            image[0xFFFF0:0x100000] = region[len(region) - 16:]
            return bytes(image)

        # tout le code que l'analyse atteint, pas seulement ce que les scénarios ont exécuté : le jeu n'a pas d'interpréteur de
        # secours pour le V35 (sans la table, qui sort de MAME)
        profil.rom = types.SimpleNamespace(load_set=load_set, build_program=build_v35)
        profil.EXECUTEES = None
    elif cpu != "V33":
        raise SystemExit(f"processeur {cpu} : V33 ou V35")

    gp = types.ModuleType("game_profile")
    for k, val in vars(profil).items():
        if not k.startswith("_"):
            setattr(gp, k, val)
    gp.ROOT = j.dossier
    gp.GAME = nom
    gp.ROM_SET_TITLE = j.titre
    gp.ORACLE = jeu_m72.oracle(d["oracle"])
    gp.DECOMPILE_TRAMPOLINES = tuple(v.get("trampolines", ()))

    sys.modules[rom.__name__] = rom
    sys.modules["profil_v30"] = profil
    sys.modules["game_profile"] = gp
    return gp


def comparer(jeu):
    """Les modules tirés de jeu.toml contre ceux de JEU/tools, pour le V33 puis pour le V35 (RTYPELEO_CPU=V35 pour les anciens)."""
    j, _ = lire(jeu)
    ecarts = 0
    for cpu in ("V33", "V35"):
        print(f"-- {cpu}")
        ancien = os.environ.get("RTYPELEO_CPU")
        if cpu == "V35":
            os.environ["RTYPELEO_CPU"] = "V35"
        try:
            ecarts += jeu_m72.comparer(j.dossier, installer=lambda x, c=cpu: installer(x, c), retires=("JAPON_CRC",),
                                       fonctions=("load_set", "build_program", "canonical_address"))
        finally:
            os.environ.pop("RTYPELEO_CPU", None)
            if ancien is not None:
                os.environ["RTYPELEO_CPU"] = ancien
    return 1 if ecarts else 0


# ---- le C du frontal ----

def ecrire_frontal(jeu, dossier):
    """jeu_<nom>.c et .h, roms_<nom>.c et .h, main_<nom>.c, collection_<nom>.h dans DOSSIER. Rend la liste des fichiers."""
    j, d = lire(jeu)
    nom, f, e = j.nom, d["frontal"], d["ensemble"]
    NOM = nom.upper()
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    entete = f"/* Écrit par arcrecomp/irem/jeu_m92.py depuis {nom}/jeu.toml ({d['jeu']['nom_court']}). Ne pas modifier. */\n"
    tailles = {cle: (e["taille_programme"] if region == "maincpu" else d["regions"][region]) for region, cle in REGIONS_FRONTAL}

    # roms_<nom>.h et .c
    (dossier / f"roms_{nom}.h").write_text("\n".join([
        entete, f"#ifndef {NOM}_ROMS_{NOM}_H", f"#define {NOM}_ROMS_{NOM}_H", "", '#include "frontal/roms.h"', "",
        f"extern const frontal_rom ROMS_{NOM}[];", f"extern const int N_ROMS_{NOM};", "", "#endif", ""]), encoding="utf-8")
    regions = dict(REGIONS_FRONTAL)
    puces = [r for r in j.ensemble.roms if r.region in regions]
    if "ordre_roms" in f:
        rang = {n: i for i, n in enumerate(f["ordre_roms"])}
        if set(rang) != {r.nom for r in puces}:
            raise SystemExit(f"{nom}/jeu.toml : [frontal] ordre_roms ne nomme pas exactement les puces du frontal")
        puces.sort(key=lambda r: rang[r.nom])
    lignes = []
    for r in puces:
        cle = regions[r.region]
        recopie = r.recharges[0] if r.recharges and r.recharges[0] < tailles[cle] else 0
        lignes.append(f"\t{{ {_c(r.nom)}, 0x{r.crc:08x}u, 0x{r.taille:05x}, {cle}, 0x{r.decalage:06x}, {recopie}, "
                      f"{1 if r.charge == 'entrelace' else 0} }},")
    (dossier / f"roms_{nom}.c").write_text("\n".join(
        [entete, f'#include "roms_{nom}.h"', "", '#include "jeu_m92.h"', "", f"const frontal_rom ROMS_{NOM}[] = {{"] + lignes
        + ["};", f"const int N_ROMS_{NOM} = (int)(sizeof(ROMS_{NOM}) / sizeof(ROMS_{NOM}[0]));", ""]), encoding="utf-8")

    # jeu_<nom>.h, collection_<nom>.h, main_<nom>.c
    (dossier / f"jeu_{nom}.h").write_text("\n".join([
        entete, f"#ifndef {NOM}_JEU_{NOM}_H", f"#define {NOM}_JEU_{NOM}_H", "", '#include "jeu_m92.h"', "",
        f"const jeu_m92 *jeu_{nom}(void);", "", "#endif", ""]), encoding="utf-8")
    # (pour le main d'une collection, sans aucun en-tête de la M92 : le runtime porte les mêmes noms dans les deux familles)
    (dossier / f"collection_{nom}.h").write_text("\n".join([
        entete, f"#ifndef {NOM}_COLLECTION_{NOM}_H", f"#define {NOM}_COLLECTION_{NOM}_H", "", '#include "frontal/frontal.h"', "",
        f"frontal_collection_jeu collection_{nom}(void);", "", "#endif", ""]), encoding="utf-8")
    (dossier / f"main_{nom}.c").write_text("\n".join([
        entete, f'#include "jeu_{nom}.h"', "", "int main(int argc, char *argv[])", "{",
        f"\treturn jeu_m92_lancer(jeu_{nom}(), argc, argv);", "}", ""]), encoding="utf-8")

    # jeu_<nom>.c
    c = [entete, f'#include "jeu_{nom}.h"', f'#include "collection_{nom}.h"', "", '#include "programme.h"',
         f'#include "roms_{nom}.h"', "", f"extern const char FICHE_{NOM}[];",
         "/* le programme du V35, renommé v35p_ par la construction */",
         "extern const v30_entree v35p_programme_entrees[];", "extern const size_t v35p_programme_nombre_entrees;",
         "extern const v30_reprise v35p_programme_reprises[];", "extern const size_t v35p_programme_nombre_reprises;", "",
         "#define CHOIX(nom, fr, en, v) { nom, { fr, en }, v }"]
    for tab, choix in d["choix"].items():
        c.append(f"static const frontal_choix {tab}[] = {{")
        c += [f"\tCHOIX({_c(n)}, {_c(fr)}, {_c(en)}, {_h(val)})," for n, fr, en, val in choix]
        c.append("};")
    c += ["#undef CHOIX", "", "#define N(t) ((int)(sizeof(t) / sizeof((t)[0])))", "static const frontal_dip DIPS[] = {"]
    for cle, fr, en, empl, masque, cm, cv, tab, change, demarrage in f["dips"]["liste"]:
        c.append(f"\t{{ {_c(cle)}, {{ {_c(fr)}, {_c(en)} }}, {_c(empl)}, {_h(masque)}, {_h(cm) if cm else 0}, "
                 f"{_h(cv) if cv else 0}, {tab}, N({tab}), {change}, {demarrage} }},")
    c += ["};", "", "static const frontal_puce_son PUCES_SON[] = {"]
    c += [f"\t{{ {_c(k)}, {{ {_c(fr)}, {_c(en)} }}, {db} }}," for k, fr, en, db in f["puces_son"]]
    p = f["police"]
    attente = next(iter(d["v35"]["attentes"]))[0]
    c += ["};", "", f"static const char SIGNES[] = {_c(p['signes'])};", "",
          f"static const jeu_m92 JEU_{NOM} = {{",
          f"\t{_c(d['jeu']['nom_court'])}, {_c(nom)}, FICHE_{NOM}, NULL,",
          "\t{ " + ", ".join(f"0x{tailles[cle]:X}u" for _, cle in REGIONS_FRONTAL) + " },",
          f"\tROMS_{NOM}, 0, {_c(f['zip'])},",
          f"\tDIPS, N(DIPS), 0x{d['carte']['dsw_repos']:X}u,",
          "\tprogramme_entrees, 0, programme_reprises, 0,",
          "\tv35p_programme_entrees, 0, v35p_programme_reprises, 0,",
          f"\tNULL, 0x{attente:X}, 0x{d['oracle']['vecteur']:X},",
          f"\tSIGNES, 0x{p['fond']:X}, 0x{p['ombre']:X}, {p['deux_points']},",
          f"\t{f['version_disque']},",
          "\tPUCES_SON, N(PUCES_SON),",
          f"\t{f['vblank_acceleration']},",
          "};", "",
          f"const jeu_m92 *jeu_{nom}(void)", "{", "\tstatic jeu_m92 jeu;", "\tif (!jeu.nom)", "\t{", f"\t\tjeu = JEU_{NOM};",
          f"\t\tjeu.n_roms = N_ROMS_{NOM};", "\t\tjeu.n_entrees_v33 = programme_nombre_entrees;",
          "\t\tjeu.n_reprises_v33 = programme_nombre_reprises;", "\t\tjeu.n_entrees_v35 = v35p_programme_nombre_entrees;",
          "\t\tjeu.n_reprises_v35 = v35p_programme_nombre_reprises;", "\t}", "\treturn &jeu;", "}", "",
          f"frontal_collection_jeu collection_{nom}(void)", "{", f"\treturn jeu_m92_collection(jeu_{nom}());", "}", ""]
    (dossier / f"jeu_{nom}.c").write_text("\n".join(c), encoding="utf-8")
    return [dossier / x for x in (f"jeu_{nom}.c", f"jeu_{nom}.h", f"roms_{nom}.c", f"roms_{nom}.h", f"main_{nom}.c",
                                  f"collection_{nom}.h")]


# ---- la table de déchiffrement du V35, et les adresses exécutées ----

def table_de_mame(texte, nom):
    """Les 256 octets de la table NOM, lus dans le texte d'irem_cpu.cpp."""
    inconnu = re.search(r"#define\s+xxxx\s+(0x[0-9a-fA-F]+)", texte)
    corps = re.search(nom + r"_decryption_table\[256\]\s*=\s*\{(.*?)\};", texte, re.S)
    if not inconnu or not corps:
        raise SystemExit("irem_cpu.cpp : table introuvable (une autre version de MAME ?)")
    sans_notes = re.sub(r"/\*.*?\*/|//[^\n]*", "", corps.group(1), flags=re.S)
    return bytes(int(inconnu.group(1) if mot == "xxxx" else mot, 16) for mot in re.findall(r"xxxx|0x[0-9a-fA-F]+", sans_notes))


def table_v35(jeu, source=None):
    """Écrit JEU/build/v35_dechiffrement.bin : la table [v35] table_mame de MAME 0.289, lue dans irem_cpu.cpp (téléchargé à la
    demande, ou SOURCE), ou demandée à son cœur compilé (SOURCE = « --mame » : arcrecomp/irem/reference/v35_table_dump.cpp,
    dans le conteneur). Vérifiée par [v35] table_sha256. Elle ne sert qu'à traduire le programme du son et aux bancs de
    référence : ni dans git, ni dans le jeu."""
    j, d = lire(jeu)
    nom_table, attendu = d["v35"]["table_mame"], d["v35"]["table_sha256"]
    sortie = j.dossier / "build" / "v35_dechiffrement.bin"
    sortie.parent.mkdir(parents=True, exist_ok=True)
    if source == "--mame":
        ref = ICI / "reference"
        arc = NOYAU.parent
        binaire = j.dossier / "build" / "bin" / "v35_table_dump"
        binaire.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["podman", "run", "--rm", "-v", f"{arc}:{arc}", "-w", str(ref), "localhost/arcrecomp-build:1", "sh", "-c",
                        f"g++ -std=c++20 -O2 -Istub -Imame/irem v35_table_dump.cpp mame/irem/irem_cpu.cpp -o {binaire} && "
                        f"{binaire} {nom_table} {sortie}"], check=True)
        table = sortie.read_bytes()
    else:
        if source:
            texte = Path(source).read_text(encoding="utf-8", errors="replace")
        else:
            with urllib.request.urlopen(IREM_CPU, timeout=60) as reponse:
                texte = reponse.read().decode("utf-8", errors="replace")
        table = table_de_mame(texte, nom_table)
    if len(table) != 256 or hashlib.sha256(table).hexdigest() != attendu:
        sortie.unlink(missing_ok=True)
        raise SystemExit(f"table inattendue ({len(table)} octets) : celle de MAME 0.289 est attendue ([v35] table_sha256)")
    sortie.write_bytes(table)
    print(f"{sortie} : 256 octets (ne jamais le mettre dans git)")
    return 0


def executees_a_jour(jeu):
    """Le fichier versionné dit-il la même chose que build/couverture ? Périmé, l'atelier ne le voit pas (il lit la couverture), mais une
    copie neuve ne traduit plus le jeu (In the Hunt, 2027-01-01)."""
    j, d = lire(jeu)
    fichier = d["v30"].get("executees")
    return not fichier or ((j.dossier / fichier).is_file() and
                           _executees(j.dossier, fichier) in (None, _executees(j.dossier, fichier, versionne=True)))


def ecrire_executees(jeu):
    """Réécrit le fichier [v30] executees depuis JEU/build/couverture/*.txt (m92ref --couverture). À relancer quand la
    couverture change. Des adresses seulement, aucun octet de ROM."""
    j, d = lire(jeu)
    adresses = set()
    for f in sorted((j.dossier / "build" / "couverture").glob("*.txt")):
        for ligne in f.read_text(encoding="utf-8").splitlines():
            if ligne.startswith("X "):
                adresses.add(int(ligne.split()[2], 16))
    if not adresses:
        raise SystemExit("build/couverture : aucune adresse exécutée")
    lignes, avant = [], None
    for a in sorted(adresses):
        if avant is not None and a - avant <= 9 and len(lignes[-1]) < 110:
            lignes[-1] += str(a - avant)
        else:
            lignes.append(f"{a:05X} ")
        avant = a
    sortie = j.dossier / d["v30"]["executees"]
    sortie.write_text("# Écrit par arc executees : les adresses du V33 exécutées dans les scénarios (m92ref --couverture), une "
                      "ligne par suite :\n# l'adresse de la première instruction, puis l'écart jusqu'à chaque suivante.\n"
                      + "\n".join(ligne.rstrip() for ligne in lignes) + "\n", encoding="utf-8")
    print(f"{sortie} : {len(adresses)} adresses, {len(lignes)} suites")
    return 0


def main(argv):
    if len(argv) == 2 and argv[0] == "comparer":
        return comparer(argv[1])
    if len(argv) == 3 and argv[0] == "frontal":
        for f in ecrire_frontal(argv[1], argv[2]):
            print(f)
        return 0
    if len(argv) in (2, 3) and argv[0] == "table":
        return table_v35(argv[1], argv[2] if len(argv) == 3 else None)
    if len(argv) == 2 and argv[0] == "executees":
        return ecrire_executees(argv[1])
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
