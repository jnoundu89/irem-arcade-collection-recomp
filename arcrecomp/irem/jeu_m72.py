#!/usr/bin/env python3
# Copyright (c) 2026, Mudora. GPL-3.0.
"""
Un jeu de la famille M72 (cartes M72, M72 à 8751, M84) décrit en données (refonte, R3, 2026-12-22) : son jeu.toml tient
lieu de tools/<jeu>_rom.py, tools/profil_v30.py, tools/game_profile.py, tools/scenarios.py et ports/sdl/*.c.

- installer(jeu) : pose dans sys.modules les modules que le noyau attend d'un jeu (« <nom>_rom », « profil_v30 »,
  « game_profile »), tirés de jeu.toml, avec les mêmes noms, valeurs et types que ceux qu'on écrivait à la main ;
- ecrire_frontal(jeu, dossier) : la description du jeu pour le port commun (jeu_<nom>.c et .h, roms_<nom>.c et .h,
  main_<nom>.c), écrite à la construction ; compilée, elle donne les mêmes objets que le C écrit à la main ;
- ecrire_scenarios(jeu, dossier) : les scénarios de [scenarios] (graines fixes), les mêmes octets que tools/scenarios.py.

jeu.toml, en plus de ce que lit arcrecomp/jeux.py ([jeu], [regions], [fond], [[roms]]) :
  [jeu]       nom_court (le nom du jeu dans le frontal et les commentaires), cpu
  [ensemble]  ce que les cartes Irem ajoutent (irem/roms.py, EnsembleIrem) : programme, visibles, son, voix, image,
              regions_du_programme, taille_programme, taille_espace, miroir_reset
  [carte]     modele, dsw_repos, voix_directes (true : m72_airduel de MAME, le V30 écrit lui-même le verrou du MCU)
  [v30]       traducteur, garde, zones_code, reset, vecteurs, vecteurs_ignores, cs_pointeurs, temoin_trame, noms_racines, attentes,
              zones_interpretees, racines (le profil du traducteur, tools/profil_v30.py)
  [oracle]    le dictionnaire ORACLE de l'oracle MAME, tel quel (zones et temoins : des n-uplets ; ym et dac aussi)
  [frontal]   zip, haut_parleur, programme_a_plat, police, lecture_fin, lecture (la fonction d'écoute, sinon NULL), version_disque, zones,
              boucle, rotation, police_couchee, vblank_acceleration, puces_son (vide : une seule puce), greffon (nom,
              entete : un greffon du frontal dans extensions/) ; [frontal.dips] liste ; [choix] les listes de choix nommées
  [scenarios] depart, et une table par scénario : genre fichier, fixe, hasard, avance, partie_aidee, seuils ou sensibilite
              (voir ecrire_scenarios)

Utilisation :
  jeu_m72.py comparer JEU          les modules tirés de jeu.toml contre ceux de JEU/tools (tant qu'ils existent)
  jeu_m72.py frontal JEU DOSSIER   écrit le C du frontal dans DOSSIER
  jeu_m72.py scenarios JEU [DOSSIER]   écrit les scénarios (par défaut dans JEU/tests/controls)
  jeu_m72.py zones JEU       les zones de l'interpréteur de secours, « début fin » en hexadécimal (jeu.toml ou tools/)
Code de sortie : 0 si tout va, 1 sinon, 2 en cas d'erreur.
"""
import random
import sys
import tomllib
import types
from pathlib import Path

ICI = Path(__file__).resolve().parent          # arcrecomp/irem
NOYAU = ICI.parent
for _c in (str(NOYAU),):
    if _c not in sys.path:
        sys.path.insert(0, _c)
import jeux  # noqa: E402
from irem import roms  # noqa: E402
from irem.roms import EnsembleIrem  # noqa: E402

# Les régions de MAME dans le frontal (cartes/irem-m72/port/jeu_m72.h, dans l'ordre de l'énumération)
REGIONS_FRONTAL = (("maincpu", "JEU_M72_PROGRAMME"), ("soundcpu", "JEU_M72_SON"), ("samples", "JEU_M72_VOIX"),
                   ("sprites", "JEU_M72_SPRITES"), ("tiles0", "JEU_M72_TUILES_A"), ("tiles1", "JEU_M72_TUILES_B"),
                   ("mcu", "JEU_M72_MCU"))
MODELES = {"m72": "M72_MODELE_M72", "m72_8751": "M72_MODELE_M72_8751", "m84": "M72_MODELE_M84",
           "m81": "M72_MODELE_M81"}
# le corps de preparer_carte, par modèle (irem-m72 : m72_charger_programme, m72_charger_8751, m72_charger_m84)
PREPARER = {
    "m72": ["\tconst uint8_t *p = regions[JEU_M72_PROGRAMME];", "\tm72_initialiser(carte);",
            "\tm72_charger_programme(carte, p, p + 0x10000, p + 0x20000, p + 0x30000);"],
    "m72_8751": ["\tm72_initialiser_modele(carte, M72_MODELE_M72_8751);",
                 "\tm72_charger_8751(carte, regions[JEU_M72_PROGRAMME], regions[JEU_M72_MCU], regions[JEU_M72_VOIX]);"],
    "m84": ["\tm72_initialiser_modele(carte, M72_MODELE_M84);",
            "\tm72_charger_m84(carte, regions[JEU_M72_PROGRAMME], regions[JEU_M72_SON], regions[JEU_M72_VOIX]);"],
    "m81": ["\tm72_initialiser_modele(carte, M72_MODELE_M81);",
            "\tm72_charger_m81(carte, regions[JEU_M72_PROGRAMME], regions[JEU_M72_SON], regions[JEU_M72_VOIX]);"],
}
# les zones de l'empreinte du rejeu (cartes/irem-m72/include/irem/empreinte.h) et leur nombre
ZONES = {"M72_ZONES_IMGFIGHT": 9, "M72_ZONES_RTYPE": 7, "M72_ZONES_RTYPE2": 7}


ESPACES = {"son": 1, "mcu": 2}


def zones_c(zones):
    """Les zones de l'oracle, en lignes d'un tableau de m72_zone (espace 1 : le Z80 de la M84, 2 : la RAM du MCU)."""
    return [f'\t{{ "{z[0]}", 0x{z[1]:05X}u, 0x{z[2]:05X}u, {ESPACES.get(z[3], 0) if len(z) > 3 else 0} }},' for z in zones]


def _n_uplets(valeur):
    return tuple(tuple(x) for x in valeur)


def lire(jeu):
    """(Jeu de jeux.py, dictionnaire de jeu.toml)."""
    j = jeux.charger(jeu)
    return j, tomllib.loads((j.dossier / "jeu.toml").read_text(encoding="utf-8"))


# ---- les modules du noyau ----

def installer(jeu):
    """Pose « <nom>_rom », « profil_v30 » et « game_profile » dans sys.modules ; rend game_profile."""
    j, d = lire(jeu)
    e = d["ensemble"]
    nom = j.nom

    rom = types.ModuleType(f"{nom}_rom")
    rom.SET_NAME = nom
    rom.ENSEMBLE = EnsembleIrem(nom=nom, regions=dict(d["regions"]), roms=j.ensemble.roms, fond=dict(d.get("fond", {})),
                                programme=e.get("programme", "maincpu"), visibles=_n_uplets(e["visibles"]),
                                son=e.get("son"), voix=e.get("voix"), image=tuple(e.get("image", ())))
    if "regions_du_programme" in e:     # (sans elle : la seule région du programme, comme R-Type)
        rom.REGIONS_DU_PROGRAMME = tuple(e["regions_du_programme"])
    rom.GRAPHICS_REGIONS = tuple(e.get("image", ()))
    rom.GRAPHICS_ROMS = tuple(r.nom for r in rom.ENSEMBLE.roms_de(rom.GRAPHICS_REGIONS))
    rom.PROGRAM_SIZE = e["taille_programme"]
    if "taille_espace" in e:
        rom.SPACE_SIZE = e["taille_espace"]
    rom.RESET_MIRROR = tuple(e["miroir_reset"])
    rom.PROGRAM_AREAS = (_n_uplets(e["zones_programme"]) if "zones_programme" in e
                         else ((0x00000, rom.PROGRAM_SIZE), (rom.RESET_MIRROR[0], rom.RESET_MIRROR[2])))
    rom.load_set, rom.build_program = roms.interface(rom.ENSEMBLE, getattr(rom, "REGIONS_DU_PROGRAMME", None))

    def canonical_address(address):
        """L'adresse de la ROM d'une adresse du V30 (le vecteur de RESET est une copie), ou None hors de la ROM
        (disassemble.py et decompile.py, le C lisible)."""
        if 0 <= address < rom.PROGRAM_SIZE:
            return address
        cible, origine, longueur = rom.RESET_MIRROR
        if cible <= address < cible + longueur:
            return origine + address - cible
        return None

    rom.canonical_address = canonical_address
    rom.load_graphics = lambda source: roms.reconnaitre(rom.ENSEMBLE, source, rom.GRAPHICS_REGIONS)
    rom.build_graphics = lambda puces: {n: roms.region(rom.ENSEMBLE, puces, n) for n in rom.GRAPHICS_REGIONS}
    if "mcu" in d["regions"]:
        rom.build_mcu = lambda puces: roms.region(rom.ENSEMBLE, puces, "mcu")
    if e.get("voix"):
        rom.build_voices = lambda puces: roms.region(rom.ENSEMBLE, puces, e["voix"])

    v = d["v30"]
    profil = types.ModuleType("profil_v30")
    profil.rom = rom
    profil.TRANSLATOR = v["traducteur"]
    if "decompilateur" in v:
        profil.DECOMPILER = v["decompilateur"]
    profil.GUARD = v["garde"]
    profil.CODE_ZONES = _n_uplets(v["zones_code"])
    profil.RESET = tuple(v["reset"])
    profil.VECTORS = v["vecteurs"]
    if "vecteurs_ignores" in v:
        profil.VECTEURS_IGNORES = tuple(v["vecteurs_ignores"])
    if "cs_pointeurs" in v:
        profil.CODE_POINTER_CS = v["cs_pointeurs"]
    if "pointeurs_ecartes" in v:
        profil.POINTEURS_ECARTES = {a: pourquoi for a, pourquoi in v["pointeurs_ecartes"]}
    profil.TEMOIN_TRAME = v["temoin_trame"]
    profil.NOM_JEU = d["jeu"]["nom_court"]
    profil.NOMS_RACINES = {a: n for a, n in v.get("noms_racines", ())}
    if "noms_registres" in v:          # (noise_report.py, le C lisible)
        profil.REGISTER_NAMES = tuple(v["noms_registres"])
    if "attentes" in v:
        profil.WAITS = {a: b for a, b in v["attentes"]}
    if "sorties" in v:
        profil.SORTIES = {a: b for a, b in v["sorties"]}
    if "zones_interpretees" in v:
        profil.ZONES_INTERPRETEES = _n_uplets(v["zones_interpretees"])
    if "racines" in v:
        profil.RACINES_PROFIL = _n_uplets(v["racines"])

    gp = types.ModuleType("game_profile")
    for k, val in vars(profil).items():
        if not k.startswith("_"):
            setattr(gp, k, val)
    gp.ROOT = j.dossier
    gp.GAME = nom
    gp.ROM_SET_TITLE = j.titre
    gp.CPU = d["jeu"].get("cpu", "V30")
    gp.CARTE = dict(d["carte"])
    gp.ORACLE = oracle(d["oracle"])

    sys.modules[rom.__name__] = rom
    sys.modules["profil_v30"] = profil
    sys.modules["game_profile"] = gp
    return gp


def profil(jeu):
    """Le game_profile d'un jeu, posé dans sys.modules : tiré de JEU/jeu.toml s'il a une section [v30] (un jeu en
    données), sinon importé de JEU/tools/ (un jeu pas encore passé en données ; tools/ mis en tête du chemin)."""
    import importlib
    dossier = Path(jeu).expanduser().resolve()
    if (dossier / "jeu.toml").is_file():
        d = tomllib.loads((dossier / "jeu.toml").read_text(encoding="utf-8"))
        if d.get("carte", {}).get("modele") == "m92":       # la carte M92 (V33 et V35) : son propre lecteur
            from irem import jeu_m92
            return jeu_m92.installer(dossier)
        if "v30" in d:
            return installer(dossier)
    outils = str(dossier / "tools")
    if outils in sys.path:
        sys.path.remove(outils)
    sys.path.insert(0, outils)
    for n in [n for n in sys.modules if n in ("game_profile", "profil_v30") or n.endswith("_rom")]:
        del sys.modules[n]
    return importlib.import_module("game_profile")


def ecrire_m72ref(jeu, dossier):
    """La description du jeu pour m72ref, à côté de ses puces (DOSSIER/m72ref.txt) : m72ref ne nomme aucun jeu lui-même. Seulement
    la carte à i8751 et la M81, qui en portent plusieurs ; rend le fichier, ou None."""
    j, d = lire(jeu)
    if d["carte"]["modele"] not in ("m72_8751", "m81"):
        return None
    e, o = d["ensemble"], d["oracle"]
    numeros = {e["programme"]: 0, "mcu": 1, e["voix"]: 2, e.get("son"): 3}
    lignes = []
    for r in j.ensemble.roms:
        if r.region in numeros:
            suite = roms.suite(r)
            lignes.append(f"puce {r.nom} {r.taille:X} {numeros[r.region]} {r.decalage:X}" + ("" if suite is None else f" {suite:X}"))
    lignes += [f"ram {next(z[1] for z in o['zones'] if z[0] == 'ram'):X}", f"reset {e['miroir_reset'][1]:X}", f"vecteur {o['vecteur']:X}",
               f"dsw {d['carte']['dsw_repos']:X}", "temoins " + ",".join(f"{n}={a:X}" for n, a in o["temoins"])]
    if d["carte"].get("voix_directes"):
        lignes.append("voix_directes 1")
    chemin = Path(dossier) / "m72ref.txt"
    chemin.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    return chemin


def oracle(o):
    """Le dictionnaire ORACLE, avec les n-uplets qu'on écrivait à la main."""
    o = dict(o)
    for k in ("zones", "temoins"):
        if k in o:
            o[k] = [tuple(x) for x in o[k]]
    for k in ("ym", "dac", "ga", "controles_memoire"):
        if k in o:
            o[k] = tuple(o[k])
    if "entrees" in o:
        o["entrees"] = {k: list(val) for k, val in o["entrees"].items()}
    return o


def comparer(jeu, installer=installer, retires=(), fonctions=("load_set", "build_program", "load_graphics", "build_graphics",
                                                                   "build_mcu", "build_voices", "canonical_address"),
             ajouts=()):
    """Les modules tirés de jeu.toml contre ceux de JEU/tools : mêmes noms publics, mêmes valeurs, mêmes types. retires : des
    constantes des anciens modules que rien ne lisait, laissées de côté ; ajouts : des constantes en plus, voulues (les
    deux sont dites). Un ancien module qui n'existe pas (R-Type n'a que game_profile.py) n'est pas comparé. Rend 0 si
    tout est égal."""
    import importlib
    j, _ = lire(jeu)
    outils = j.dossier / "tools"
    nouveaux = {}
    installer(j.dossier)
    for n in (f"{j.nom}_rom", "profil_v30", "game_profile"):
        nouveaux[n] = sys.modules.pop(n)
    sys.path[:0] = [str(outils)]
    for n in nouveaux:
        sys.modules.pop(n, None)
    anciens = {n: importlib.import_module(n) for n in nouveaux if (outils / f"{n}.py").is_file()}
    sys.path.remove(str(outils))
    for n in anciens:
        sys.modules.pop(n, None)
    ecarts = 0
    for n, ancien in anciens.items():
        publics = {k for k in vars(ancien) if ((k.isupper() and k != "E") or k in ("rom",)) and k not in retires}   # (E : un alias)
        for k in sorted(set(retires) & set(vars(ancien))):
            print(f"  {n}.{k} : retiré (rien ne le lisait)")
        publics |= {k for k, x in vars(ancien).items() if callable(x) and k in fonctions}
        manque = sorted(k for k in publics if not hasattr(nouveaux[n], k))
        de_trop = sorted(k for k in vars(nouveaux[n]) if (k.isupper() and k != "E" or k == "rom") and k not in publics
                         and k not in ajouts)
        for k in sorted(set(ajouts) & set(vars(nouveaux[n])) - publics):
            print(f"  {n}.{k} : en plus (voulu)")
        for k in manque + de_trop:
            print(f"  {n}.{k} : {'absent de jeu.toml' if k in manque else 'en plus'}")
            ecarts += 1
        for k in sorted(publics - set(manque)):
            a, b = getattr(ancien, k), getattr(nouveaux[n], k)
            if callable(a) or isinstance(a, (types.ModuleType, types.SimpleNamespace)):   # (leurs fonctions : plus bas)
                continue
            if a != b or type(a) is not type(b) or _types(a) != _types(b):
                print(f"  {n}.{k} : DIFFÉRENT\n    à la main : {a!r}\n    jeu.toml  : {b!r}")
                ecarts += 1
    # les fonctions : mêmes octets sur les ROM de l'utilisateur (celles du profil : le V35 a les siennes)
    source = j.archives
    profil_ancien = anciens.get("profil_v30", anciens["game_profile"])
    for a, b in ((anciens[f"{j.nom}_rom"], nouveaux[f"{j.nom}_rom"]), (profil_ancien.rom, nouveaux["profil_v30"].rom)):
        puces = a.load_set(source)
        if puces != b.load_set(source) or a.build_program(puces) != b.build_program(puces):
            print("  load_set ou build_program : DIFFÉRENT")
            ecarts += 1
        if hasattr(a, "canonical_address") and "canonical_address" in fonctions:
            if any(a.canonical_address(x) != b.canonical_address(x) for x in range(-1, 0x100001)):
                print("  canonical_address : DIFFÉRENT")
                ecarts += 1
    a, b = anciens[f"{j.nom}_rom"], nouveaux[f"{j.nom}_rom"]
    if hasattr(a, "load_graphics") and "load_graphics" in fonctions:
        g = a.load_graphics(source)
        if g != b.load_graphics(source) or a.build_graphics(g) != b.build_graphics(g):
            print("  load_graphics ou build_graphics : DIFFÉRENT")
            ecarts += 1
    tout = roms.reconnaitre(a.ENSEMBLE, source)
    for f in ("build_mcu", "build_voices"):
        if hasattr(a, f) and f in fonctions and getattr(a, f)(tout) != getattr(b, f)(tout):
            print(f"  {f} : DIFFÉRENT")
            ecarts += 1
    total = sum(len([k for k in vars(m) if k.isupper()]) for m in anciens.values())
    print(f"{j.nom} : modules tirés de jeu.toml {'ÉGAUX' if not ecarts else 'DIFFÉRENTS'} à ceux de tools/ "
          f"({total} constantes, types compris ; fonctions de ROM égales sur les ROM de l'utilisateur)")
    return 1 if ecarts else 0


def _types(x):
    """La forme des types d'une valeur (tuple contre list, jusqu'au fond)."""
    if isinstance(x, (list, tuple)):
        return (type(x).__name__, tuple(_types(y) for y in x))
    if isinstance(x, dict):
        return ("dict", tuple(sorted((repr(k), _types(v)) for k, v in x.items())))   # (l'ordre des clés ne compte pas)
    return type(x).__name__


# ---- le C du frontal ----

def _c(texte):
    return '"' + texte.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _h(n, chiffres=4):
    return f"0x{n:0{chiffres}X}"


def ecrire_frontal(jeu, dossier):
    """jeu_<nom>.c et .h, roms_<nom>.c et .h, main_<nom>.c dans DOSSIER. Rend la liste des fichiers."""
    j, d = lire(jeu)
    nom, f, e = j.nom, d["frontal"], d["ensemble"]
    NOM = nom.upper()
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    entete = f"/* Écrit par arcrecomp/irem/jeu_m72.py depuis {nom}/jeu.toml ({d['jeu']['nom_court']}). Ne pas modifier. */\n"
    tailles = {}
    for region, cle in REGIONS_FRONTAL:
        if region == "maincpu":
            tailles[cle] = e["taille_programme"]
        else:
            tailles[cle] = d["regions"].get(region, 0)
    macros = {cle: f"{NOM}_TAILLE_{cle[len('JEU_M72_'):]}" for cle, t in tailles.items() if t}

    # roms_<nom>.h et .c
    h = [entete, f"#ifndef {NOM}_ROMS_{NOM}_H", f"#define {NOM}_ROMS_{NOM}_H", "", '#include "frontal/roms.h"', ""]
    h += [f"#define {macros[cle]} 0x{t:X}u" for cle, t in tailles.items() if t]
    h += ["", f"extern const frontal_rom ROMS_{NOM}[];", f"extern const int N_ROMS_{NOM};", "", "#endif", ""]
    (dossier / f"roms_{nom}.h").write_text("\n".join(h), encoding="utf-8")
    regions = dict(REGIONS_FRONTAL)
    lignes = []
    puces = [r for r in j.ensemble.roms if r.region in regions]
    if "ordre_roms" in f:        # l'ordre de la table du frontal, s'il n'est pas celui de l'ensemble (R-Type II : les voix d'abord)
        rang = {n: i for i, n in enumerate(f["ordre_roms"])}
        if set(rang) != {r.nom for r in puces}:
            raise SystemExit(f"{nom}/jeu.toml : [frontal] ordre_roms ne nomme pas exactement les puces du frontal")
        puces.sort(key=lambda r: rang[r.nom])
    # programme_a_plat (R-Type) : les puces du programme posées l'une après l'autre, dans l'ordre de l'ensemble, sans les
    # entrelacer ; c'est preparer_carte qui les donne à la carte (m72_charger_programme)
    a_plat, place = f.get("programme_a_plat", False), 0
    for r in puces:
        cle = regions[r.region]
        recopie = r.recharges[0] if r.recharges and r.recharges[0] < tailles[cle] else 0
        decalage, entrelace = r.decalage, 1 if r.charge == "entrelace" else 0
        if roms.suite(r) is not None:      # (ROM_CONTINUE : la seconde moitié va à « recopie »)
            recopie, entrelace = roms.suite(r), 2
        if a_plat and r.region == e.get("programme", "maincpu"):
            decalage, recopie, entrelace, place = place, 0, 0, place + r.taille
        lignes.append(f"\t{{ {_c(r.nom)}, 0x{r.crc:08x}u, 0x{r.taille:05x}, {cle}, 0x{decalage:05x}, "
                      f"{f'0x{recopie:05x}' if recopie else 0}, {entrelace} }},")
    c = [entete, f'#include "roms_{nom}.h"', "", '#include "jeu_m72.h"', "", f"const frontal_rom ROMS_{NOM}[] = {{"]
    c += lignes + ["};", f"const int N_ROMS_{NOM} = (int)(sizeof(ROMS_{NOM}) / sizeof(ROMS_{NOM}[0]));", ""]
    (dossier / f"roms_{nom}.c").write_text("\n".join(c), encoding="utf-8")

    # jeu_<nom>.h, main_<nom>.c
    (dossier / f"jeu_{nom}.h").write_text("\n".join([
        entete, f"#ifndef {NOM}_JEU_{NOM}_H", f"#define {NOM}_JEU_{NOM}_H", "", '#include "jeu_m72.h"', "",
        f"const jeu_m72 *jeu_{nom}(void);", "", "#endif", ""]), encoding="utf-8")
    (dossier / f"main_{nom}.c").write_text("\n".join([
        entete, f'#include "jeu_{nom}.h"', "", "int main(int argc, char *argv[])", "{",
        f"\treturn jeu_m72_lancer(jeu_{nom}(), argc, argv);", "}", ""]), encoding="utf-8")

    # jeu_<nom>.c (greffon : un greffon du frontal écrit dans extensions/, avec son en-tête, comme l'affichage d'entraînement de
    # R-Type)
    c = [entete] + ([f'#include "{f["greffon"]["entete"]}"'] if "greffon" in f else []) + [
         f'#include "jeu_{nom}.h"', '#include "programme.h"', f'#include "roms_{nom}.h"', "",
         f"extern const char FICHE_{NOM}[];", "", "#define CHOIX(nom, fr, en, v) { nom, { fr, en }, v }"]
    for tab, choix in d["choix"].items():
        c.append(f"static const frontal_choix {tab}[] = {{")
        c += [f"\tCHOIX({_c(n)}, {_c(fr)}, {_c(en)}, {_h(val)})," for n, fr, en, val in choix]
        c.append("};")
    c += ["#undef CHOIX", "", "#define N(t) ((int)(sizeof(t) / sizeof((t)[0])))", "static const frontal_dip DIPS[] = {"]
    for cle, fr, en, empl, masque, cm, cv, tab, change, demarrage in d["frontal"]["dips"]["liste"]:
        c.append(f"\t{{ {_c(cle)}, {{ {_c(fr)}, {_c(en)} }}, {_c(empl)}, {_h(masque)}, {_h(cm) if cm else 0}, "
                 f"{_h(cv) if cv else 0}, {tab}, N({tab}), {change}, {demarrage} }},")
    c.append("};")
    if f.get("puces_son"):          # (sans : le mélange direct, une seule puce du son)
        c += ["", "static const frontal_puce_son PUCES_SON[] = {"]
        c += [f"\t{{ {_c(k)}, {{ {_c(fr)}, {_c(en)} }}, {db} }}," for k, fr, en, db in f["puces_son"]]
        c.append("};")
    c += ["", "static void preparer_carte(m72_carte *carte, uint8_t *const regions[JEU_M72_REGIONS])", "{"]
    modele = MODELES[d["carte"]["modele"]]
    if d["carte"]["modele"] not in PREPARER:
        raise SystemExit(f"jeu_m72 : modèle {d['carte']['modele']} pas encore décrit")
    c += PREPARER[d["carte"]["modele"]]
    ram, reset = next(z[1] for z in d["oracle"]["zones"] if z[0] == "ram"), e["miroir_reset"][1]
    if d["carte"]["modele"] in ("m72_8751", "m81") and (ram, reset) != (0xA0000, 0x7FFF0):      # (les places du jeu, sinon celles d'Image Fight)
        c.append(f"\tm72_placer_8751(carte, 0x{ram:05X}, 0x{reset:05X});")
    if d["carte"].get("voix_directes"):
        c.append("\tm72_voix_directes(carte);")
    c += ["}", ""]
    temoins = d["oracle"].get("temoins", [])
    c.append("static const m72_temoin TEMOINS[] = { " + ", ".join(f"{{ {_c(n)}, 0x{a:X} }}" for n, a in temoins) + " };")
    p = f["police"]
    # (sans MCU, sa taille reste implicite, comme dans le C écrit à la main : un initialiseur complet change la façon dont gcc
    # recopie la description, et l'objet n'est plus le même)
    cles = [cle for cle in tailles if not (cle == "JEU_M72_MCU" and not tailles[cle])]
    tailles_c = ", ".join(macros.get(cle, "0") for cle in cles)
    if "zones" in f:
        zones, n_zones = f["zones"], ZONES[f["zones"]]
    else:                           # (sans : celles de l'oracle, telles quelles)
        zones, n_zones = "ZONES", len(d["oracle"]["zones"])
        c += ["static const m72_zone ZONES[] = {", *zones_c(d["oracle"]["zones"]), "};"]
    ps, ip_debut, ip_fin = f["boucle"]
    c += ["", f"static const jeu_m72 JEU_{NOM} = {{",
          f"\t{_c(d['jeu']['nom_court'])}, {_c(nom)}, FICHE_{NOM}, {'&' + f['greffon']['nom'] if 'greffon' in f else 'NULL'},",
          f"\t{modele},",
          f"\t{{ {tailles_c} }},",
          f"\tROMS_{NOM}, 0, {_c(f['zip'])}, preparer_carte,",
          f"\tDIPS, N(DIPS), 0x{d['carte']['dsw_repos']:X},",
          "\tprogramme_entrees, 0, programme_reprises, 0,",
          f"\t{f['haut_parleur']}, " + ("PUCES_SON, N(PUCES_SON)," if f.get("puces_son") else "NULL, 0,"),
          f"\t{_c(p['signes'])}, {p['fond']}, {p['trait']}, {p['ombre']}, {p['deux_points']},",
          f"\t0x{f['lecture_fin']:X}, {f.get('lecture', 'NULL')},",
          f"\t{f['version_disque']},",
          f"\t{zones}, {n_zones}, TEMOINS, N(TEMOINS), 0x{d['v30']['temoin_trame']:X},",
          f"\t0x{ps:04X}, 0x{ip_debut:04X}, 0x{ip_fin:04X},",
          f"\t{f['rotation']}, {f['police_couchee']},",
          f"\t{f['vblank_acceleration']}, 0x{d['oracle']['vecteur']:X}, 0x{p.get('base', 0):X},",
          "};", "",
          f"const jeu_m72 *jeu_{nom}(void)", "{", "\tstatic jeu_m72 jeu;"]
    boutons = f.get("boutons")
    if boutons:
        c.append("\tstatic const uint8_t boutons[4] = { " + ", ".join(_h(b, 2) if b else "0" for b in boutons) + " };")
    c += ["\tif (!jeu.nom)", "\t{", f"\t\tjeu = JEU_{NOM};", f"\t\tjeu.n_roms = N_ROMS_{NOM};",
          "\t\tjeu.n_entrees = programme_nombre_entrees;", "\t\tjeu.n_reprises = programme_nombre_reprises;"]
    if boutons:
        c.append("\t\tjeu_m72_cabler_boutons(&jeu, boutons);")
    c += ["\t}", "\treturn &jeu;", "}", ""]
    (dossier / f"jeu_{nom}.c").write_text("\n".join(c), encoding="utf-8")
    return [dossier / x for x in (f"jeu_{nom}.c", f"jeu_{nom}.h", f"roms_{nom}.c", f"roms_{nom}.h", f"main_{nom}.c")]


# ---- les scénarios ----

def _hasard(graine, debut, fin, poids):
    """Entrées au hasard de 'debut' à 'fin' : 'poids' donne (entrée, poids, durée la plus courte, la plus longue)."""
    r = random.Random(graine)
    lignes, t = [], debut
    while t < fin - 100:
        entree, _, court, long_ = r.choices(poids, [p[1] for p in poids])[0]
        lignes.append(f"{t} press {entree} {r.randint(court, long_)}")
        t += r.randint(2, 24)
    return lignes


def ecrire_scenarios(jeu, dossier=None):
    """Les scénarios de [scenarios], dans leur ordre ; rend {nom: nombre de lignes}."""
    j, d = lire(jeu)
    s = dict(d["scenarios"])
    depart = s.pop("depart", [])
    dossier = Path(dossier) if dossier else j.dossier / "tests" / "controls"
    dossier.mkdir(parents=True, exist_ok=True)
    ecrits = {}

    def ecrire(nom, entete, lignes):
        lignes = sorted(lignes, key=lambda x: int(x.split()[0]))
        (dossier / f"{nom}.txt").write_text("".join(f"# {x}\n" for x in entete) + "\n".join(lignes) + "\n", encoding="utf-8")
        ecrits[nom] = len(lignes)

    for nom, sc in s.items():
        genre = sc["genre"]
        av = list(sc.get("avant", [])) + (list(depart) if sc.get("depart") else [])
        graine = sc.get("graine")
        if genre == "fichier":
            # écrit une fois par du code propre au jeu (son choix du 2026-12-22) : le fichier de tests/controls est la source,
            # sous le crochet des références ; rien n'est réécrit
            if not (dossier / f"{nom}.txt").is_file() and not (j.dossier / "tests" / "controls" / f"{nom}.txt").is_file():
                raise SystemExit(f"{nom}.txt : scénario « fichier » absent de tests/controls")
            continue
        if genre == "fixe":
            ecrire(nom, sc["entete"], list(sc["lignes"]))
        elif genre == "hasard":
            poids = [tuple(p) for p in sc["poids"]]
            if sc.get("deux_manettes"):
                poids = [(e + m, p, a, b) for m in "12" for e, p, a, b in poids]
            ecrire(nom, [x.format(graine=graine) for x in sc["entete"]],
                   av + _hasard(graine, sc["debut"], sc["fin"], poids) + [f"{sc['fin']} end"])
        elif genre == "avance":
            droite, gauche = [tuple(p) for p in sc["poids_droite"]], [tuple(p) for p in sc["poids_gauche"]]
            fin, lignes = sc["fin"], []
            for k, t in enumerate(range(sc["debut"], fin, sc["periode"])):
                lignes += _hasard(graine + 2 * k, t, min(t + sc["droite"], fin), droite)
                lignes += _hasard(graine + 2 * k + 1, t + sc["droite"], min(t + sc["periode"], fin), gauche)
            ecrire(nom, [x.format(graine=graine) for x in sc["entete"]], av + lignes + [f"{fin} end"])
        elif genre == "partie_aidee":
            # une partie avec l'aide (Image Fight) : un tir périodique, un second bouton périodique, des directions au hasard
            r = random.Random(graine)
            fin, l = sc["fin"], av
            for debut, periode, duree, entree in sc["periodiques"]:
                l += [f"{t} press {entree} {duree}" for t in range(debut, fin - 10, periode)]
            t, (dmin, dmax), (pmin, pmax) = sc["directions_debut"], sc["durees"], sc["pauses"]
            while t < fin - 100:
                d = r.randint(dmin, dmax)
                l.append(f"{t} press {r.choice(sc['sens'])} {d}")
                t += d + r.randint(pmin, pmax)
            ecrire(nom, [x.format(graine=graine, fin=fin) for x in sc["entete"]], l + [f"{fin} end"])
        elif genre == "seuils":
            # au hasard par seuils (Image Fight) : un tirage dans [0, 1) choisit l'entrée ; « direction » : une des quatre
            r = random.Random(graine)
            fin, l, t = sc["fin"], av, sc["debut"]
            while t < fin:
                k = r.random()
                for seuil, entree, a, b in sc["seuils"]:
                    if k < seuil:
                        if entree == "direction":
                            l.append(f"{t} press {r.choice(sc['sens'])} {r.randint(a, b)}")
                        else:
                            l.append(f"{t} press {entree} {r.randint(a, b)}")
                        break
                t += r.randint(*sc["pas"])
            ecrire(nom, [x.format(graine=graine) for x in sc["entete"]], l + [f"{fin} end"])
        elif genre == "sensibilite":
            lignes = [x for x in (dossier / f"{sc['source']}.txt").read_text(encoding="utf-8").splitlines()
                      if x and not x.startswith("#") and x.split()[1] != "end"]
            entrees = [sc["entree"]] if isinstance(sc["entree"], str) else sc["entree"]
            retire = next(x for x in lignes if int(x.split()[0]) > sc["apres"] and x.split()[2] in entrees)
            ecrire(nom, [x.format(retire=retire) for x in sc["entete"]],
                   [x for x in lignes if x is not retire and int(x.split()[0]) < sc["coupe"]] + [f"{sc['coupe']} end"])
        else:
            raise SystemExit(f"jeu.toml : scénario {nom}, genre {genre} inconnu (fichier, fixe, hasard, avance, partie_aidee, "
                             "seuils, sensibilite)")
    return ecrits


def main(argv):
    if len(argv) >= 2 and argv[0] == "comparer":
        return comparer(argv[1])
    if len(argv) == 2 and argv[0] == "zones":       # (pour les portes en shell) les zones de l'interpréteur de secours
        for debut, fin in getattr(profil(argv[1]), "ZONES_INTERPRETEES", ()):
            print(f"{debut:X} {fin:X}")
        return 0
    if len(argv) == 3 and argv[0] == "frontal":
        for f in ecrire_frontal(argv[1], argv[2]):
            print(f)
        return 0
    if len(argv) in (2, 3) and argv[0] == "scenarios":
        for nom, n in ecrire_scenarios(argv[1], argv[2] if len(argv) == 3 else None).items():
            print(f"{nom}.txt : {n} lignes")
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
