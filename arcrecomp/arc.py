#!/usr/bin/env python3
# Copyright (c) 2026, Mudora. GPL-3.0.
"""
arc : la commande unique d'ArcRecomp (refonte, R3, 2026-12-22). Un jeu décrit en données (JEU/jeu.toml) n'a plus aucun
script à lui : tout passe par ici, et les outils du noyau prennent son dossier.

Usage : arc COMMANDE JEU [ARGUMENTS...]      (JEU : le nom du dossier sous ~/ArcRecomp/jeux, ou un chemin ; pour traduire,
                                              decompiler, analyser, pointeurs et couverture, un chemin relatif donné
                                              en argument part du dossier du jeu)

  traduire JEU [ROMS] [--sortie D] [--v35]   le programme du V30 en C (JEU/build/generated ; carte M92 : le V33 dans
                                     JEU/build/gen, ou avec --v35 le V35 du son dans JEU/build/gen35) ; ROMS : par défaut
                                     l'archive de jeu.toml
  decompiler JEU [...]               le C lisible (decompile.py ; JEU/src, jamais dans git)
  analyser JEU [...]                 l'analyse statique du V30 (irem/racines/analyser.py)
  pointeurs JEU [...]                les pointeurs de code (irem/racines/chercher_pointeurs.py)
  couverture JEU [...]               les adresses couvertes par MAME en racines (irem/racines/importer_couverture.py)
  roms JEU verifier|extraire|regions|banc|programme [DOSSIER] [SOURCE]   (SOURCE, pour extraire : un zip ou un dossier autre
                                     que l'archive) les puces reconnues ; extraites sous leurs noms de MAME (par défaut
                                     JEU/build/roms) ; les régions graphiques (par défaut JEU/build/regions) ; pour les bancs de la
                                     M92, les fichiers m92_*.bin (par défaut JEU/build/rom) ; « programme FICHIER [--v35] » :
                                     l'espace du processeur (1 Mo) ; jamais dans git
  table JEU [irem_cpu.cpp|--mame]    carte M92 : la table de déchiffrement du V35 (JEU/build/v35_dechiffrement.bin, hors git)
  executees JEU                      carte M92 : réécrit le fichier des adresses du V33 exécutées (depuis JEU/build/couverture)
  scenarios JEU                      réécrit tests/controls/ depuis [scenarios] (graines fixes)
  frontal JEU [DOSSIER]              le C du frontal (par défaut JEU/build/frontal/src)
  profil JEU                         les modules tirés de jeu.toml contre ceux de JEU/tools, tant qu'ils existent
  banc JEU [SORTIE] [--son haut_parleur]   le banc traduit (irem/banc/construire.sh) : son « nous », ou le haut-parleur ;
                                     carte M92 : m92_traduit (irem/reference/construire_m92_nous.sh, JEU/build/bin)
  construire JEU [linux|windows|tout]   l'exécutable du jeu (cartes/irem-m72/port/construire_jeu.sh ; carte M92 :
                                     cartes/irem-m92/port/construire_jeu.sh ; Sega C-2 et Tecmo : sega/construire_jeu.py)
  fiche JEU                          l'exécutable démarre deux secondes et doit prendre toute sa fiche (installer le vérifie aussi)
  installer JEU [DEST] [--avant ÉTIQUETTE]   le jeu seul, hors collection : l'exécutable, lancer.sh, LISEZMOI.txt, les
                                     licences (par défaut ~/Games/<[installation] dossier de jeu.toml, ou le titre>) ; --avant garde les
                                     exécutables d'avant, suffixés .avant-ÉTIQUETTE
  porte JEU traduit|jeu|reprise|sauvegarde [...]   une porte commune (irem/portes/porte_*.sh) ; « jeu » et « sauvegarde »
                                     prennent les ROM (par défaut l'archive de jeu.toml), « reprise » le dossier extrait ;
                                     carte M92 : jeu|f2|carte|son|traduit|reprise|etats|disque|defauts_etat
                                     (irem/portes/m92/, leurs cas par défaut dans [portes] du jeu.toml)
  nouveau SET ARCHIVE [--carte CARTE]   la fiche d'un nouveau jeu (jeux/SET/jeu.toml) écrite depuis MAME (fiche_mame.py)
  ajouter SET ARCHIVE [--jusque ÉTAPE]  un jeu d'une carte déjà faite, seul : de l'archive au programme traduit égal à MAME (irem/ajouter.py)
Sans jeu :
  arc bibliotheque DOSSIER... [--tout]  le dossier commun des ROM, rangé ou non : les jeux reconnus, les puces qui manquent (bibliotheque.py)
  arc dette [--fixer|--journal]      la dette du code à côté de ses plafonds (garde/dette.py), et le verdict de la dernière nuit
  arc nuit dus|passer|dernier|installer|retirer   le contrôle de nuit (irem/nuit.py)
Code de sortie : celui de l'outil lancé ; 2 pour un mauvais usage.
"""
import os
import runpy
import subprocess
import sys
from pathlib import Path

NOYAU = Path(__file__).resolve().parent
RACINE = NOYAU.parent
sys.path.insert(0, str(NOYAU))
import jeux  # noqa: E402
from irem import jeu_m72, jeu_m92  # noqa: E402

OUTILS = {"traduire": "recompile.py", "decompiler": "decompile.py", "analyser": "irem/racines/analyser.py",
          "pointeurs": "irem/racines/chercher_pointeurs.py", "couverture": "irem/racines/importer_couverture.py"}


def dossier(nom):
    return jeux.dossier_du_jeu(nom)


def outil_python(script, jeu, arguments):
    """Lance un outil du noyau qui importe game_profile, avec le profil du jeu tiré de jeu.toml, depuis son dossier."""
    jeu_m72.profil(jeu)
    os.chdir(jeu)       # (les chemins relatifs donnés à l'outil partent du dossier du jeu)
    sys.argv = [str(NOYAU / script)] + arguments
    runpy.run_path(sys.argv[0], run_name="__main__")
    return 0


def shell(commande, env=None, cwd=None):
    e = dict(os.environ)
    e.setdefault("ARCRECOMP_NOYAU", str(NOYAU))
    e.update(env or {})
    return subprocess.run(commande, env=e, cwd=cwd).returncode


def archive(jeu):
    return str(jeux.charger(jeu).archives[0])


def m92(jeu):
    """Vrai pour un jeu de la carte M92 (son propre lecteur, sa propre construction)."""
    import tomllib
    return tomllib.loads((jeu / "jeu.toml").read_text(encoding="utf-8")).get("carte", {}).get("modele") == "m92"


def en_donnees(jeu):
    """Vrai pour un jeu dont la construction est celle de sega/construire_jeu.py (Sega C-2, Tecmo)."""
    return jeux.charger(jeu).carte in ("sega-c2", "tecmo")


def fiche_acceptee(jeu):
    """L'exécutable démarre deux secondes, sans écran ni son : ce qu'il refuse de sa fiche (une section mal écrite : pas de jukebox, pas de
    succès...), il ne le dit que là. Rend 0 s'il prend tout."""
    import tempfile
    exe = Path(os.environ.get("BIN", jeu / "build" / "jeu")) / "linux" / jeu.name
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run([exe, "--roms", archive(jeu), "--donnees", d, "--reglages", f"{d}/r.ini", "--fenetre", "--duree", "2"], capture_output=True, text=True,
                           env={**os.environ, "SDL_VIDEODRIVER": "offscreen", "SDL_RENDER_DRIVER": "software", "SDL_AUDIODRIVER": "dummy"})
    refus = [x for x in r.stderr.splitlines() if "fiche" in x]
    print("\n".join(refus) or f"{jeu.name} : sa fiche est acceptée" if not r.returncode else f"{jeu.name} s'est arrêté (code {r.returncode})\n{r.stderr[-600:]}")
    return 1 if refus or r.returncode else 0


def installer(jeu, reste):
    """Reprise des ports/sdl/installer.sh des jeux (identiques au nom près) : le jeu seul, hors collection."""
    import shutil
    import tomllib
    d = tomllib.loads((jeu / "jeu.toml").read_text(encoding="utf-8"))
    nom = jeu.name
    court = d["jeu"].get("nom_court") or d["jeu"]["titre"].split(" (")[0]
    avant = reste[reste.index("--avant") + 1] if "--avant" in reste else os.environ.get("AVANT")
    reste = [x for i, x in enumerate(reste) if x != "--avant" and (i == 0 or reste[i - 1] != "--avant")]
    dest = Path(reste[0]).expanduser() if reste else Path.home() / "Games" / d.get("installation", {}).get("dossier", court.replace(" ", "-") + "-ArcRecomp")
    binaires = Path(os.environ.get("BIN", jeu / "build" / "jeu"))
    exe = binaires / "linux" / nom
    if not exe.is_file():
        print(f"pas d'exécutable {exe} : lancer d'abord arc construire {nom}", file=sys.stderr)
        return 1
    if fiche_acceptee(jeu):
        return 1
    dest.mkdir(parents=True, exist_ok=True)
    if avant and (dest / nom).is_file():
        shutil.copy2(dest / nom, dest / f"{nom}.avant-{avant}")
        if (dest / "windows" / f"{nom}.exe").is_file():
            shutil.copy2(dest / "windows" / f"{nom}.exe", dest / "windows" / f"{nom}.exe.avant-{avant}")
    shutil.copy(exe, dest / nom)
    roms = str(jeux.charger(jeu).archives[0]).replace(str(Path.home()), "$HOME")
    (dest / "lancer.sh").write_text(
        "#!/bin/sh\n"
        f"# {court} (ArcRecomp) : le lanceur, pour le bureau et pour Steam (« Ajouter un jeu non-Steam »).\n"
        "# Copyright (c) 2026, Mudora. GPL-3.0.\n#\n"
        f"# Les ROM ne sont pas dans ce dossier : le jeu lit celles de l'ensemble MAME « {nom} » (un zip ou un dossier) au\n"
        "# chemin ci-dessous. Les options données au lanceur passent au jeu (--plein-ecran, --fenetre...).\n"
        f'ROMS="{roms}"\n\n'
        'ICI=$(cd "$(dirname "$0")" && pwd)\n'
        f'exec "$ICI/{nom}" --roms "$ROMS" "$@"\n', encoding="utf-8")
    for f in (dest / nom, dest / "lancer.sh"):
        f.chmod(0o755)
    if (jeu / "LISEZMOI.txt").is_file():
        shutil.copy(jeu / "LISEZMOI.txt", dest / "LISEZMOI.txt")
    for f in ("LICENCE-SDL2.txt", "LICENCE-Atkinson-Hyperlegible.txt"):
        shutil.copy(binaires / "linux" / f, dest / f)
    if (binaires / "icone.png").is_file():
        shutil.copy(binaires / "icone.png", dest / "icone.png")
    if (binaires / "windows" / f"{nom}.exe").is_file():
        (dest / "windows").mkdir(exist_ok=True)
        for f in [binaires / "windows" / f"{nom}.exe", binaires / "windows" / "SDL2.dll"] + sorted((binaires / "windows").glob("*.txt")):
            shutil.copy(f, dest / "windows" / f.name)
    print(f"posé dans {dest} :")
    for f in sorted(dest.iterdir()):
        print(f"  {f.name}")
    return 0


def main(argv):
    if argv[:1] == ["nuit"]:
        return subprocess.run([sys.executable, "-I", NOYAU / "irem" / "nuit.py", *argv[1:]]).returncode
    if argv[:1] == ["dette"]:
        code = subprocess.run([sys.executable, "-I", NOYAU / "garde" / "dette.py", *argv[1:]], cwd=NOYAU).returncode
        nuit = Path(os.environ.get("ARCRECOMP", RACINE)) / ".plan_controles" / "nuit.txt"
        lignes = nuit.read_text(encoding="utf-8").strip().splitlines() if nuit.is_file() else []
        if len(argv) == 1 and lignes:
            print("\n" + lignes[0] + "\n" + "\n".join(x for x in lignes if " ROUGE " in x and "PLAN" not in x) + "\n" + lignes[-1])
        return code
    if argv[:1] == ["ajouter"]:
        from irem import ajouter
        return ajouter.main(argv[1:])
    if argv[:1] == ["bibliotheque"]:
        import bibliotheque
        return bibliotheque.main(argv[1:])
    if argv[:1] == ["nouveau"]:
        import fiche_mame
        return fiche_mame.main(argv)
    if len(argv) < 2 or argv[0] in ("-h", "--help", "aide"):
        print(__doc__, file=sys.stderr)
        return 2 if len(argv) < 2 and argv[:1] != ["aide"] else 0
    commande, jeu, reste = argv[0], dossier(argv[1]), argv[2:]
    nom = jeu.name

    if commande == "traduire":
        if "--v35" in reste:            # (carte M92) le programme du son
            reste.remove("--v35")
            os.environ["ARC_CPU"] = "V35"
        if not reste or reste[0].startswith("--"):
            reste = [archive(jeu)] + reste
        if m92(jeu) and "--sortie" not in reste:
            reste += ["--sortie", str(jeu / "build" / ("gen35" if os.environ.get("ARC_CPU") == "V35" else "gen"))]
        return outil_python(OUTILS[commande], jeu, reste)
    if commande in OUTILS:
        return outil_python(OUTILS[commande], jeu, reste)
    if commande == "roms":
        if "--v35" in reste:
            reste.remove("--v35")
            os.environ["ARC_CPU"] = "V35"
        profil = jeu_m72.profil(jeu)
        rom = sys.modules[f"{nom}_rom"]
        quoi = reste[0] if reste else "verifier"
        source = archive(jeu)
        if quoi == "programme" and len(reste) == 2:
            Path(reste[1]).write_bytes(profil.rom.build_program(profil.rom.load_set(source)))
            print(f"{reste[1]} : l'espace du {profil.CPU}, 1 Mo (ne jamais le mettre dans git)")
            return 0
        if quoi == "banc" and m92(jeu):
            # les fichiers des bancs de référence de la M92 (m92ref, m92_traduit) : le V33, le V35 (chiffré), les échantillons,
            # les tuiles et les sprites
            sortie = Path(reste[1] if len(reste) > 1 else jeu / "build" / "rom")
            sortie.mkdir(parents=True, exist_ok=True)
            puces = rom.load_set(source)
            (sortie / "m92_v33.bin").write_bytes(rom.build_program(puces)[:rom.PROGRAM_SIZE])
            for fichier, region in (("m92_v35.bin", "soundcpu"), ("m92_ech.bin", "irem"), ("m92_tuiles.bin", "gfx1"),
                                    ("m92_sprites.bin", "gfx2")):
                (sortie / fichier).write_bytes(jeu_m72.roms.region(rom.ENSEMBLE, puces, region))
            print(f"{sortie} : m92_v33.bin, m92_v35.bin, m92_ech.bin, m92_tuiles.bin, m92_sprites.bin (ne jamais les mettre dans git)")
            return 0
        if quoi == "verifier":
            puces = jeu_m72.roms.reconnaitre(rom.ENSEMBLE, source)
            print(f"{source} : les {len(puces)} ROM de l'ensemble « {nom} » sont reconnues (taille, CRC32, SHA-1)")
            return 0
        if quoi == "extraire":
            sortie = reste[1] if len(reste) > 1 else str(jeu / "build" / "roms")
            source = reste[2] if len(reste) > 2 else source
            puces = jeu_m72.roms.extraire(rom.ENSEMBLE, source, sortie)
            if not m92(jeu):
                jeu_m72.ecrire_m72ref(jeu, sortie)
            print(f"{sortie} : {len(puces)} ROM sous leurs noms de MAME (ne jamais les mettre dans git)")
            return 0
        if quoi == "regions":
            sortie = Path(reste[1] if len(reste) > 1 else jeu / "build" / "regions")
            sortie.mkdir(parents=True, exist_ok=True)
            for n, octets in rom.build_graphics(rom.load_graphics(source)).items():
                (sortie / f"{n}.bin").write_bytes(octets)
            print(f"{sortie} : {', '.join(f'{n}.bin' for n in rom.GRAPHICS_REGIONS)} (ne jamais les mettre dans git)")
            return 0
        print("arc roms JEU verifier|extraire [DOSSIER]|regions [DOSSIER]|banc [DOSSIER]|programme FICHIER [--v35]", file=sys.stderr)
        return 2
    if commande == "scenarios":
        for n, lignes in jeu_m72.ecrire_scenarios(jeu).items():
            print(f"{n}.txt : {lignes} lignes")
        return 0
    if commande == "frontal":
        lecteur = jeu_m92 if m92(jeu) else jeu_m72
        for f in lecteur.ecrire_frontal(jeu, reste[0] if reste else jeu / "build" / "frontal" / "src"):
            print(f)
        return 0
    if commande == "profil":
        return jeu_m92.comparer(jeu) if m92(jeu) else jeu_m72.comparer(jeu)
    if commande == "table":
        return jeu_m92.table_v35(jeu, reste[0] if reste else None)
    if commande == "executees":
        return jeu_m92.ecrire_executees(jeu)
    if commande == "banc" and m92(jeu):
        sortie = reste[0] if reste else str(jeu / "build" / "bin" / "m92_traduit")
        return shell(["sh", str(NOYAU / "irem" / "reference" / "construire_m92_nous.sh"), sortie],
                     {"GENERE": os.environ.get("GENERE", str(jeu / "build" / "gen")),
                      "GENERE35": os.environ.get("GENERE35", str(jeu / "build" / "gen35"))})
    if commande == "banc":
        # --son haut_parleur : le banc avec le haut-parleur entier (la synthèse de ymfm, cartes/irem-m72/port/synthese.cpp), pour les
        # portes de l'image et du son (porte_image_son.sh) ; par défaut, « nous » (le Z80 et le temps du YM2151)
        son = reste[reste.index("--son") + 1] if "--son" in reste else "nous"
        reste = [x for i, x in enumerate(reste) if x != "--son" and (i == 0 or reste[i - 1] != "--son")]
        nom = {"nous": "banc_traduit_nous", "haut_parleur": "banc_traduit_haut_parleur"}[son]
        sortie = reste[0] if reste else str(jeu / "build" / "banc" / "bin")
        env = {"JEU": str(jeu), "SON": son, "NOM": nom, "GENERE": os.environ.get("GENERE", str(jeu / "build" / "generated")),
               "OBJ": os.environ.get("OBJ", str(jeu / "build" / "banc" / f"obj_{nom}"))}
        if son == "haut_parleur":
            env["SYNTHESE"] = os.environ.get("SYNTHESE", str(RACINE / "cartes" / "irem-m72" / "port" / "synthese.cpp"))
        return shell(["sh", str(NOYAU / "irem" / "banc" / "construire.sh"), sortie], env)
    if commande == "construire" and m92(jeu):
        if (jeu / "jeu.toml").is_file() and not jeu_m92.executees_a_jour(jeu):
            print(f"{nom} : executees_v33.txt n'est plus celui de build/couverture ; le refaire : arc executees {nom}", file=sys.stderr)
            return 1
        for cpu in ("V33", "V35"):      # les formes de l'interpréteur de secours, tirées de nos tables
            formes = jeu / "build" / "formes" / f"nec_formes_{cpu}.inc"
            if not formes.is_file():
                formes.parent.mkdir(parents=True, exist_ok=True)
                shell([sys.executable, "-m", "v30.interprete", "--cpu", cpu, str(formes)], cwd=NOYAU)
        return shell(["sh", str(RACINE / "cartes" / "irem-m92" / "port" / "construire_jeu.sh"), reste[0] if reste else "linux"],
                     {"JEU": str(jeu), "NOM": nom, "FICHE_SYMBOLE": f"FICHE_{nom.upper()}",
                      "SORTIE": os.environ.get("SORTIE", str(jeu / "build" / "jeu"))})
    if commande == "construire" and en_donnees(jeu):
        cibles = ["linux", "windows"] if reste[:1] == ["tout"] else reste[:1] or ["linux"]
        return max(shell([sys.executable, "-I", str(NOYAU / "sega" / "construire_jeu.py"), "construire", nom, c]) for c in cibles)
    if commande == "construire":
        return shell(["sh", str(RACINE / "cartes" / "irem-m72" / "port" / "construire_jeu.sh"), reste[0] if reste else "linux"],
                     {"M72": os.environ.get("M72", str(RACINE / "cartes" / "irem-m72")), "JEU": str(jeu), "NOM": nom,
                      "FICHE_SYMBOLE": f"FICHE_{nom.upper()}", "SORTIE": os.environ.get("SORTIE", str(jeu / "build" / "jeu"))})
    if commande == "fiche":
        return fiche_acceptee(jeu)
    if commande == "installer":
        return installer(jeu, reste)
    if commande == "porte" and m92(jeu):
        portes = ("jeu", "f2", "carte", "son", "traduit", "reprise", "etats", "disque", "defauts_etat")
        if not reste or reste[0] not in portes:
            print(f"arc porte JEU {'|'.join(portes)} [...]", file=sys.stderr)
            return 2
        script = "defauts_etat.sh" if reste[0] == "defauts_etat" else f"porte_{reste[0]}.sh"
        return shell(["sh", str(NOYAU / "irem" / "portes" / "m92" / script), str(jeu)] + reste[1:], cwd=jeu)
    if commande == "porte":
        if not reste or reste[0] not in ("traduit", "jeu", "reprise", "sauvegarde"):
            print("arc porte JEU traduit|jeu|reprise|sauvegarde [...]", file=sys.stderr)
            return 2
        p, args = reste[0], reste[1:]
        if p in ("jeu", "sauvegarde") and (not args or not (Path(args[0]).exists())):
            args = [archive(jeu)] + args
        if p == "reprise" and (not args or ":" in args[0]):
            args = [str(jeu / "build" / "roms")] + args
        return shell(["sh", str(NOYAU / "irem" / "portes" / f"porte_{p}.sh"), str(jeu)] + args, cwd=jeu)
    print(f"arc : commande inconnue « {commande} »\n{__doc__}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
