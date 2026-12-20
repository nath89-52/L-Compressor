"""Fonctions utilitaires de L Compressor, sans interface graphique.

Séparées de main.py pour pouvoir être testées (main.py construit la fenêtre
dès qu'on l'importe).
"""

import json
import os
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

NOM_APP = "L-Compressor"
VOLUME_PAR_DEFAUT = 20


def est_compile():
    """True si l'app tourne dans un exécutable PyInstaller."""
    return getattr(sys, "frozen", False)


def racine_projet():
    """Dossier racine : le dossier temporaire PyInstaller, ou la racine du dépôt."""
    if est_compile():
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent.parent


def chemin_ressource(*parties):
    """Chemin vers un fichier embarqué (assets/, vlc/, ...)."""
    return racine_projet().joinpath(*parties)


def trouver_ffmpeg():
    """Retourne le chemin de ffmpeg, ou None s'il est introuvable.

    Ordre : ffmpeg.exe embarqué / ffmpeg/windows/ (Windows), puis le PATH.
    """
    if sys.platform == "win32":
        for candidat in (
            chemin_ressource("ffmpeg.exe"),
            chemin_ressource("ffmpeg", "windows", "ffmpeg.exe"),
        ):
            if candidat.is_file():
                return str(candidat)
    return shutil.which("ffmpeg")


def dossier_config():
    """Dossier de configuration utilisateur, créé au besoin."""
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home()))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    dossier = base / NOM_APP
    dossier.mkdir(parents=True, exist_ok=True)
    return dossier


def chemin_config():
    return dossier_config() / "config.json"


def charger_volume(chemin=None):
    """Charge le volume (0-100) depuis la config, 20 par défaut."""
    try:
        with open(chemin or chemin_config(), "r", encoding="utf-8") as f:
            volume = json.load(f).get("volume", VOLUME_PAR_DEFAUT)
        return max(0, min(100, int(volume)))
    except Exception:
        return VOLUME_PAR_DEFAUT


def sauvegarder_volume(volume, chemin=None):
    """Sauvegarde le volume dans la config (échec silencieux)."""
    try:
        with open(chemin or chemin_config(), "w", encoding="utf-8") as f:
            json.dump({"volume": volume}, f)
    except Exception:
        pass


def qualite_vers_crf(qualite):
    """Convertit la qualité du slider (10-95) en CRF x264 (0-51).

    qualité 95 -> CRF 0 (meilleure qualité), qualité 10 -> CRF 45.
    """
    crf = int(51 - (qualite / 95) * 51)
    return max(0, min(51, crf))


def chemins_depuis_drop(donnees, decouper=None):
    """Extrait les chemins de fichiers d'un événement de drag & drop.

    `donnees` : chaîne reçue de tkinterdnd2 (chemins séparés par des espaces,
    ceux contenant des espaces étant entre accolades, ou URI file://...).
    `decouper` : fonction de découpage Tcl (fenetre.tk.splitlist).
    """
    morceaux = list(decouper(donnees)) if decouper else donnees.split()
    chemins = []
    for m in morceaux:
        m = m.strip()
        if m.startswith("file://"):
            m = unquote(urlparse(m).path)
            if sys.platform == "win32" and len(m) > 2 and m[0] == "/" and m[2] == ":":
                m = m[1:]  # /C:/dossier -> C:/dossier
        if m:
            chemins.append(m)
    return chemins


# ----------------------------------------------------------------------------
# Dialogue de sélection de fichier natif (Linux) et presse-papiers
# ----------------------------------------------------------------------------

def commande_dialogue_natif(titre, groupes, which=shutil.which, env=None):
    """Commande zenity ou kdialog pour choisir un fichier, ou None si absents.

    `groupes` : liste de (nom, [motifs]) ex. [("Images", ["*.jpg", "*.png"])].
    Sous KDE on préfère kdialog (dialogue Dolphin), sinon zenity (GTK / portail).
    """
    env = os.environ if env is None else env
    kde = "KDE" in env.get("XDG_CURRENT_DESKTOP", "").upper()
    ordre = ["kdialog", "zenity"] if kde else ["zenity", "kdialog"]
    for outil in ordre:
        if not which(outil):
            continue
        if outil == "zenity":
            cmd = ["zenity", "--file-selection", f"--title={titre}"]
            for nom, motifs in groupes:
                cmd.append(f"--file-filter={nom} | {' '.join(motifs)}")
            return cmd
        filtre = "\n".join(f"{' '.join(motifs)}|{nom}" for nom, motifs in groupes)
        return ["kdialog", "--title", titre, "--getopenfilename", str(Path.home()), filtre]
    return None


def chemins_presse_papiers(lancer=None):
    """Chemins de fichiers copiés dans le gestionnaire de fichiers (Ctrl+C).

    Essaie wl-paste (Wayland) puis xclip (X11). Liste vide si rien d'exploitable.
    """
    import subprocess

    lancer = lancer or (lambda cmd: subprocess.run(
        cmd, capture_output=True, text=True, timeout=2).stdout)
    commandes = []
    if shutil.which("wl-paste"):
        commandes.append(["wl-paste", "--no-newline", "--type", "text/uri-list"])
    if shutil.which("xclip"):
        commandes.append(["xclip", "-selection", "clipboard", "-t", "text/uri-list", "-o"])
    for cmd in commandes:
        try:
            texte = lancer(cmd)
        except Exception:
            continue
        chemins = [p for p in chemins_depuis_drop(texte or "") if p.startswith("/")]
        if chemins:
            return chemins
    return []


# ----------------------------------------------------------------------------
# FPS
# ----------------------------------------------------------------------------

FPS_STANDARDS = [120, 100, 90, 75, 60, 50, 48, 30, 25, 24, 20, 15, 12, 10, 5]


def extraire_fps(sortie_ffmpeg):
    """FPS de la première piste vidéo d'après la sortie de `ffmpeg -i`, ou None.

    Cherche « xx fps », sinon « xx tbr » (utile pour certaines vidéos à FPS variable).
    """
    for ligne in sortie_ffmpeg.split("\n"):
        if "Stream" in ligne and "Video:" in ligne:
            for motif in (r"(\d+(?:\.\d+)?)\s*fps", r"(\d+(?:\.\d+)?)\s*tbr"):
                m = re.search(motif, ligne, re.IGNORECASE)
                if m:
                    valeur = float(m.group(1))
                    return valeur if valeur > 0 else None
    return None


def choix_fps(fps_source):
    """Valeurs proposées dans le menu FPS : « Original » + les FPS <= à ceux de la source.

    Une petite tolérance évite d'exclure 30 pour une source à 29.97, ou 24 pour 23.976.
    Si le FPS de la source est inconnu, tous les choix sont proposés.
    """
    if not fps_source:
        return ["Original"] + [str(f) for f in FPS_STANDARDS]
    return ["Original"] + [str(f) for f in FPS_STANDARDS if f <= fps_source + 0.1]


# ----------------------------------------------------------------------------
# Progression de la compression vidéo
# ----------------------------------------------------------------------------

_LIGNE_PROGRESSION = re.compile(
    r"^(frame|fps|stream_\d+_\d+_q|bitrate|total_size|out_time_us|out_time_ms|out_time|"
    r"dup_frames|drop_frames|speed|progress)=")


def extraire_duree(sortie_ffmpeg):
    """Durée en secondes d'après la sortie de `ffmpeg -i` (« Duration: 00:01:23.45 »), ou None."""
    m = re.search(r"Duration:\s*(\d+):(\d{2}):(\d{2}(?:\.\d+)?)", sortie_ffmpeg)
    if not m:
        return None
    h, mn, s = int(m.group(1)), int(m.group(2)), float(m.group(3))
    duree = h * 3600 + mn * 60 + s
    return duree if duree > 0 else None


def est_ligne_progression(ligne):
    """True si la ligne vient de `-progress` (clé=valeur) et non d'un message d'erreur."""
    return bool(_LIGNE_PROGRESSION.match(ligne.strip()))


def lire_temps_progression(ligne):
    """Temps déjà encodé (secondes) d'après une ligne `-progress`, ou None.

    Attention : `out_time_ms` est en réalité exprimé en microsecondes dans ffmpeg.
    """
    m = re.match(r"^out_time_(?:us|ms)=(-?\d+)$", ligne.strip())
    if not m:
        return None
    return max(0.0, int(m.group(1)) / 1_000_000)


def estimer_progression(temps_encode, duree_totale, ecoule):
    """Retourne (pourcentage 0-100, secondes restantes ou None).

    Le temps restant n'est donné qu'une fois l'estimation exploitable
    (au moins 1 % fait et 2 s écoulées), pour éviter des valeurs absurdes au début.
    """
    if not duree_totale or duree_totale <= 0:
        return None, None
    fraction = max(0.0, min(1.0, temps_encode / duree_totale))
    pourcentage = fraction * 100
    if fraction < 0.01 or ecoule < 2:
        return pourcentage, None
    return pourcentage, ecoule * (1 - fraction) / fraction


def formater_temps(secondes):
    """90 -> « 01:30 », 3725 -> « 1h02 »."""
    secondes = max(0, int(round(secondes)))
    h, reste = divmod(secondes, 3600)
    m, s = divmod(reste, 60)
    return f"{h}h{m:02d}" if h else f"{m:02d}:{s:02d}"
