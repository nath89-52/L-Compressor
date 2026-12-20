# ============================================================================
# L COMPRESSOR - Application de compression d'images et vidéos (Windows/Linux)
# ============================================================================
# Dépendances Python : voir requirements.txt
#   customtkinter, Pillow, tkinterdnd2 (glisser-déposer), python-vlc (aperçu vidéo)
# Dépendances système :
#   - ffmpeg (Windows : ffmpeg.exe embarqué ; Linux : paquet système)
#   - VLC (Linux : paquet système ; Windows : DLL dans vlc/ pour l'exécutable)
# Les modules optionnels sont utilisés si disponibles, sinon la fonctionnalité
# correspondante est désactivée.
# ============================================================================

import os
import subprocess
import tempfile
import threading
import time
import sys
import re
import platform

import customtkinter as ctk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk

from core import (
    chemin_ressource,
    choix_fps,
    chemins_presse_papiers,
    commande_dialogue_natif,
    chemins_depuis_drop,
    charger_volume,
    est_compile,
    est_ligne_progression,
    estimer_progression,
    extraire_duree,
    extraire_fps,
    formater_temps,
    lire_temps_progression,
    qualite_vers_crf,
    sauvegarder_volume,
    trouver_ffmpeg,
)

# ----------------------------------------------------------------------------
# IMPORTS OPTIONNELS
# ----------------------------------------------------------------------------

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    TKINTERDND2_DISPONIBLE = True
except ImportError:
    TKINTERDND2_DISPONIBLE = False
    print("tkinterdnd2 non installé. Installation recommandée: pip install tkinterdnd2")

# Windows (exécutable PyInstaller) : VLC est embarqué dans le dossier vlc/
if platform.system() == "Windows" and est_compile():
    vlc_path = str(chemin_ressource("vlc"))
    os.environ['PYTHON_VLC_MODULE_PATH'] = vlc_path
    os.environ['PYTHON_VLC_LIB_PATH'] = os.path.join(vlc_path, 'libvlc.dll')

try:
    import vlc
    VLC_DISPONIBLE = True
except (ImportError, OSError):
    # OSError : python-vlc est installé mais libvlc est introuvable
    VLC_DISPONIBLE = False

# ============================================================================
# CONFIGURATION ET CONSTANTES
# ============================================================================

COULEUR_BG = "#1A1A1B"
COULEUR_CADRE = "#2B2B2B"
COULEUR_TEXTE = "#FFFFFF"
COULEUR_TEXTE_GRIS = "#AAAAAA"
COULEUR_TEXTE_COMPRESSION = "#FFFFFF"

FFMPEG_PATH = trouver_ffmpeg() or "ffmpeg"   # "ffmpeg" -> erreur claire si absent
FFMPEG_DISPONIBLE = trouver_ffmpeg() is not None

# LC_DEBUG=1 python src/main.py  -> affiche les logs VLC et les événements de drag & drop
DEBUG = bool(os.environ.get("LC_DEBUG"))

# Options VLC. Sous Linux : pas de décodage matériel (écran noir fréquent avec
# NVIDIA / Wayland) et pas d'Xlib (plus stable quand VLC est intégré dans Tk).
ARGS_VLC = [] if sys.platform == "win32" else ["--avcodec-hw=none", "--no-xlib"]
if DEBUG:
    ARGS_VLC.append("--verbose=2")

# Évite l'ouverture d'une console noire sous Windows
CREATION_FLAGS = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0

EXTENSIONS_IMAGE = ('.jpg', '.jpeg', '.png', '.webp')
EXTENSIONS_VIDEO = ('.mp4', '.mkv', '.mov', '.avi')

# ============================================================================
# GESTION DES TÂCHES EN ARRIÈRE-PLAN
# ============================================================================

def executer_en_arriere_plan(fonction):
    """Exécute une fonction dans un thread séparé pour ne pas geler l'UI."""
    thread = threading.Thread(target=fonction)
    thread.daemon = True
    thread.start()

# ============================================================================
# VARIABLES GLOBALES
# ============================================================================

fichier_selectionne = None
type_fichier = None
fps_source = None   # FPS de la vidéo sélectionnée (None = inconnu / image)
duree_source = None # durée de la vidéo sélectionnée en secondes (None = inconnue / image)
_processus_ffmpeg = None   # processus ffmpeg en cours (pour le fermer avec la fenêtre)
_compression_en_cours = False   # empêche les clics répétés pendant la compression

# ============================================================================
# TRAITEMENT DES FICHIERS
# ============================================================================

def traiter_fichier(fichier):
    """
    Traite le fichier sélectionné:
    - Détecte le type (image ou vidéo)
    - Affiche la prévisualisation
    - Montre les informations du fichier
    - Affiche les options de compression
    """
    global fichier_selectionne, type_fichier, fps_source, duree_source
    
    if not fichier or not os.path.exists(fichier):
        return
    
    fichier_selectionne = fichier
    fps_source = None
    duree_source = None
    ext = os.path.splitext(fichier)[1].lower()

    if ext in EXTENSIONS_IMAGE:
        type_fichier = "image"
        afficher_preview_image(fichier)
        afficher_infos_image(fichier)
        afficher_options_image()
    elif ext in EXTENSIONS_VIDEO:
        type_fichier = "video"
        afficher_preview_video(fichier)
        afficher_infos_video(fichier)
        afficher_options_video()
    else:
        messagebox.showwarning("Format non supporté", "Veuillez sélectionner une image ou une vidéo.")
        return

    # On vérifie si le bouton est déjà affiché avant de le pack() à nouveau
    btn_compresser.configure(state="normal")
    if not btn_compresser.winfo_ismapped():
        btn_compresser.pack(fill="x", pady=(8, 0))
    label_drop.pack_forget()

GROUPES_FICHIERS = [
    ("Tous les médias", ["*.jpg", "*.jpeg", "*.png", "*.webp", "*.mp4", "*.mkv", "*.mov", "*.avi"]),
    ("Images", ["*.jpg", "*.jpeg", "*.png", "*.webp"]),
    ("Vidéos", ["*.mp4", "*.mkv", "*.mov", "*.avi"]),
]
_dialogue_en_cours = False

def _selection_tk():
    """Ancien dialogue Tk (Windows, ou Linux sans zenity/kdialog)."""
    fichier = filedialog.askopenfilename(filetypes=[
        (nom, " ".join(motifs)) for nom, motifs in GROUPES_FICHIERS
    ])
    if fichier:
        traiter_fichier(fichier)

def selectionner_fichier():
    """Ouvre le sélecteur de fichier : dialogue du système sous Linux, Tk sinon."""
    global _dialogue_en_cours
    if _dialogue_en_cours:
        return
    cmd = None if sys.platform == "win32" else commande_dialogue_natif(
        "Choisir un fichier", GROUPES_FICHIERS)
    if cmd is None:
        _selection_tk()
        return
    try:
        # GTK_USE_PORTAL : utilise le sélecteur de fichiers du bureau (xdg-desktop-portal)
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                text=True, env={**os.environ, "GTK_USE_PORTAL": "1"})
    except OSError:
        _selection_tk()
        return
    _dialogue_en_cours = True

    def attendre():
        global _dialogue_en_cours
        if proc.poll() is None:
            fenetre.after(100, attendre)   # l'interface reste réactive pendant le dialogue
            return
        _dialogue_en_cours = False
        chemin = proc.stdout.read().strip()
        if proc.returncode == 0 and chemin:
            traiter_fichier(chemin)
        elif proc.returncode not in (0, 1):   # 1 = annulé ; autre = échec de l'outil
            _selection_tk()

    attendre()

def coller_fichier(event=None):
    """Ctrl+V : ouvre le fichier copié dans le gestionnaire de fichiers."""
    for chemin in chemins_presse_papiers():
        if os.path.isfile(chemin):
            traiter_fichier(chemin)
            return

def on_drop(event):
    """Gère le glisser-déposer de fichiers depuis le gestionnaire de fichiers."""
    if DEBUG:
        print("[drop] données reçues :", repr(event.data))
    chemins = chemins_depuis_drop(event.data, fenetre.tk.splitlist)
    for chemin in chemins:
        if os.path.isfile(chemin):
            traiter_fichier(chemin)
            return
    messagebox.showwarning("Glisser-déposer",
                           "Aucun fichier valide reçu. Utilisez le bouton de sélection.")

# ============================================================================
# PRÉVISUALISATION
# ============================================================================

def afficher_preview_image(fichier):
    """Affiche l'image sélectionnée dans la zone de prévisualisation."""
    vider_preview()
    try:
        img = Image.open(fichier)
        img.thumbnail((460, 260))
        photo = ImageTk.PhotoImage(img)
        lbl = ctk.CTkLabel(frame_preview, image=photo, text="")
        lbl.image = photo
        lbl.pack(expand=True)
    except Exception as e:
        ctk.CTkLabel(frame_preview, text=f"Impossible d'afficher l'image\n{e}",
                     text_color="gray").pack(expand=True)

def afficher_preview_video(fichier):
    """Affiche la vidéo avec VLC intégré."""
    vider_preview()

    if VLC_DISPONIBLE:
        try:
            instance = vlc.Instance(*ARGS_VLC)
            player = instance.media_player_new()

            video_frame = ctk.CTkFrame(frame_preview, fg_color="black")
            video_frame.pack(expand=True, fill="both")

            fenetre.update_idletasks()
            handle = video_frame.winfo_id()

            if sys.platform == "win32":
                player.set_hwnd(handle)
            else:
                player.set_xwindow(handle)

            media = instance.media_new(fichier)
            player.set_media(media)

            controls = ctk.CTkFrame(frame_preview)
            controls.pack(fill="x", pady=4)

            lbl_etat = ctk.CTkLabel(frame_preview, text="", text_color="gray", font=("Arial", 10))
            lbl_etat.pack()

            def verifier_lecture():
                """Signale un échec de lecture au lieu d'afficher un cadre noir muet."""
                etat = player.get_state()
                if DEBUG:
                    print("[vlc] état :", etat, "| taille vidéo :", player.video_get_size(0))
                if etat == vlc.State.Error:
                    lbl_etat.configure(text="⚠ VLC n'a pas pu lire cette vidéo (lancez avec LC_DEBUG=1)")
                elif etat in (vlc.State.Playing, vlc.State.Paused) and player.video_get_size(0) == (0, 0):
                    lbl_etat.configure(text="⚠ Audio OK mais aucune image : sortie vidéo VLC indisponible")
                else:
                    lbl_etat.configure(text="")

            def jouer():
                player.play()
                fenetre.after(2500, verifier_lecture)

            ctk.CTkButton(controls, text="▶ Play", command=jouer).pack(side="left", padx=5)
            ctk.CTkButton(controls, text="⏸ Pause", command=player.pause).pack(side="left", padx=5)
            ctk.CTkButton(controls, text="⏹ Stop", command=player.stop).pack(side="left", padx=5)

            volume_frame = ctk.CTkFrame(frame_preview)
            volume_frame.pack(fill="x", padx=10, pady=(0, 5))

            ctk.CTkLabel(volume_frame, text="🔊 Volume").pack(side="left", padx=5)

            slider_volume = ctk.CTkSlider(volume_frame, from_=0, to=100)
            slider_volume.pack(side="left", fill="x", expand=True, padx=5)

            label_volume = ctk.CTkLabel(volume_frame, text="")
            label_volume.pack(side="right", padx=5)

            volume_defaut = charger_volume()
            player.audio_set_volume(volume_defaut)
            slider_volume.set(volume_defaut)
            label_volume.configure(text=f"{volume_defaut}%")

            def changer_volume(val):
                volume = int(val)
                player.audio_set_volume(volume)
                label_volume.configure(text=f"{volume}%")
                sauvegarder_volume(volume)

            slider_volume.configure(command=changer_volume)

            def toggle_mute():
                player.audio_toggle_mute()

            ctk.CTkButton(volume_frame, text="🔇", width=40, command=toggle_mute).pack(side="right", padx=5)

        except Exception as e:
            ctk.CTkLabel(frame_preview, text=f"Erreur VLC\n{e}", text_color="gray").pack(expand=True)

    else:
        afficher_miniature_video(fichier)

def afficher_miniature_video(fichier):
    """Extrait une miniature de la vidéo avec ffmpeg."""
    try:
        miniature_path = os.path.join(tempfile.gettempdir(), "_lcompressor_miniature.jpg")
        commande = [
            FFMPEG_PATH, '-y', '-i', fichier,
            '-vframes', '1', '-q:v', '2', miniature_path
        ]
        subprocess.run(commande, check=True, creationflags=CREATION_FLAGS,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        img = Image.open(miniature_path)
        img.thumbnail((460, 240))
        photo = ImageTk.PhotoImage(img)
        lbl = ctk.CTkLabel(frame_preview, image=photo, text="")
        lbl.image = photo
        lbl.pack(expand=True)
        ctk.CTkLabel(frame_preview,
                     text="⚠ Installez vlc pour la lecture vidéo (pip install python-vlc)",
                     text_color="gray", font=("Arial", 10)).pack()
    except Exception:
        ctk.CTkLabel(frame_preview, text="📹 Vidéo sélectionnée\n(prévisualisation indisponible)",
                     text_color="gray", font=("Arial", 13)).pack(expand=True)

def vider_preview():
    """Supprime tous les éléments de la zone de prévisualisation."""
    for widget in frame_preview.winfo_children():
        widget.destroy()

# ============================================================================
# INFORMATIONS SUR LES FICHIERS
# ============================================================================

def afficher_infos_image(fichier):
    """Affiche les informations du fichier image (taille, dimensions, format)."""
    try:
        taille = os.path.getsize(fichier) / 1024
        unite = "Ko"
        if taille > 1024:
            taille /= 1024
            unite = "Mo"
        img = Image.open(fichier)
        w, h = img.size
        ext = os.path.splitext(fichier)[1].upper().replace(".", "")
        label_infos.configure(text=f"Taille : {taille:.1f} {unite}   •   {w}x{h}px   •   {ext}")
    except Exception:
        label_infos.configure(text="Infos indisponibles")

def afficher_infos_video(fichier):
    """
    Affiche les informations du fichier vidéo.
    En mode normal: taille, résolution, durée, format.
    En mode avancé: ajoute le bitrate et les FPS extraits via ffmpeg.
    """
    try:
        taille = os.path.getsize(fichier) / (1024 * 1024)
        ext = os.path.splitext(fichier)[1].upper().replace(".", "")

        result = subprocess.run(
            [FFMPEG_PATH, '-i', fichier],
            stderr=subprocess.PIPE, stdout=subprocess.DEVNULL,
            creationflags=CREATION_FLAGS
        )
        output = result.stderr.decode('utf-8', errors='ignore')

        duree = "?"
        for ligne in output.split('\n'):
            if 'Duration:' in ligne:
                duree = ligne.strip().split('Duration:')[1].split(',')[0].strip()
                break

        dims = "?"
        match = re.search(r'(\d{2,5}x\d{2,5})', output)
        if match:
            dims = match.group(1)

        bitrate = "?"
        for ligne in output.split('\n'):
            if 'bitrate:' in ligne:
                match_br = re.search(r'bitrate:\s*(\d+(?:\.\d+)?)\s*kb/s', ligne, re.IGNORECASE)
                if match_br:
                    bitrate = match_br.group(1)
                    break
        if bitrate == "?":
            for ligne in output.split('\n'):
                if 'Stream' in ligne and 'Video:' in ligne:
                    match_br = re.search(r'(\d+(?:\.\d+)?)\s*kb/s', ligne)
                    if match_br:
                        bitrate = match_br.group(1)
                        break

        global fps_source, duree_source
        fps_source = extraire_fps(output)
        duree_source = extraire_duree(output)
        fps = f"{fps_source:g}" if fps_source else "?"

        infos_base = f"Taille : {taille:.1f} Mo   •   {dims}px   •   Durée : {duree}   •   {ext}"

        if mode_avance.get():
            infos_base += f"   •   Bitrate : {bitrate} kb/s   •   FPS : {fps}"

        label_infos.configure(text=infos_base)
    except Exception as e:
        label_infos.configure(text=f"Infos indisponibles\n({str(e)})")

# ============================================================================
# OPTIONS DE COMPRESSION
# ============================================================================

def afficher_options_image():
    """Affiche les options de compression pour les images."""
    vider_options()
    if mode_avance.get():
        _options_image_avance()
    else:
        _options_image_simple()

def afficher_options_video():
    """Affiche les options de compression pour les vidéos."""
    vider_options()
    if mode_avance.get():
        _options_video_avance()
    else:
        _options_video_simple()

def vider_options():
    """Efface les options précédentes avant d'en afficher de nouvelles."""
    for widget in frame_options.winfo_children():
        try:
            widget.pack_forget()
        except Exception:
            pass

def _options_image_simple():
    """Options simples pour images: un seul slider de qualité."""
    global slider_qualite
    ctk.CTkLabel(frame_options, text="Qualité (10-95)", font=("Arial", 12), text_color=COULEUR_TEXTE).pack(pady=(8, 0))
    slider_qualite = ctk.CTkSlider(frame_options, from_=10, to=95)
    slider_qualite.set(70)
    slider_qualite.pack(fill="x", padx=40, pady=4)
    lbl = ctk.CTkLabel(frame_options, text="Qualité : 70", text_color=COULEUR_TEXTE)
    lbl.pack()
    slider_qualite.configure(command=lambda v: lbl.configure(text=f"Qualité : {int(v)}"))
    make_label_editable(lbl, slider_qualite)

def _options_video_simple():
    """Options simples pour vidéos: un seul slider de qualité (converti en CRF)."""
    global slider_qualite
    ctk.CTkLabel(frame_options, text="Qualité (10-95)", font=("Arial", 12), text_color=COULEUR_TEXTE).pack(pady=(8, 0))
    slider_qualite = ctk.CTkSlider(frame_options, from_=10, to=95)
    slider_qualite.set(70)
    slider_qualite.pack(fill="x", padx=40, pady=4)
    lbl = ctk.CTkLabel(frame_options, text="Qualité : 70", text_color=COULEUR_TEXTE)
    lbl.pack()
    slider_qualite.configure(command=lambda v: lbl.configure(text=f"Qualité : {int(v)}"))
    make_label_editable(lbl, slider_qualite)

def _options_image_avance():
    """Options avancées pour images: qualité minimum, résolution, taille cible."""
    global slider_qualite, resolution_var, slider_taille

    ctk.CTkLabel(frame_options, text="Qualité minimum (10-95)", font=("Arial", 12), text_color=COULEUR_TEXTE).pack(pady=(8, 0))
    slider_qualite = ctk.CTkSlider(frame_options, from_=10, to=95)
    slider_qualite.set(30)
    slider_qualite.pack(fill="x", padx=40, pady=4)
    lbl_q = ctk.CTkLabel(frame_options, text="Qualité minimum : 30", text_color=COULEUR_TEXTE)
    lbl_q.pack()
    slider_qualite.configure(command=lambda v: lbl_q.configure(text=f"Qualité minimum : {int(v)}"))
    make_label_editable(lbl_q, slider_qualite)

    row1 = ctk.CTkFrame(frame_options, fg_color=COULEUR_BG)
    row1.pack(fill="x", padx=40, pady=(8, 0))
    ctk.CTkLabel(row1, text="Résolution", font=("Arial", 12), text_color=COULEUR_TEXTE).pack(side="left")
    resolution_var = ctk.CTkOptionMenu(row1,
        values=["Original", "1920x1080", "1280x720", "854x480", "640x360"], width=160,
        fg_color=COULEUR_CADRE, text_color=COULEUR_TEXTE)
    resolution_var.set("Original")
    resolution_var.pack(side="right")

    ctk.CTkLabel(frame_options, text="Taille cible (Mo)", font=("Arial", 12), text_color=COULEUR_TEXTE).pack(pady=(8, 0))
    slider_taille = ctk.CTkSlider(frame_options, from_=0.1, to=10)
    slider_taille.set(2.0)
    slider_taille.pack(fill="x", padx=40, pady=4)
    lbl_t = ctk.CTkLabel(frame_options, text="Taille cible : 2.0 Mo", text_color=COULEUR_TEXTE)
    lbl_t.pack()
    # Le label affiche directement la valeur du slider (pas de division)
    slider_taille.configure(command=lambda v: lbl_t.configure(text=f"Taille cible : {v:.1f} Mo"))
    make_label_editable(lbl_t, slider_taille)

def _options_video_avance():
    """Options avancées pour vidéos: résolution, FPS, bitrate personnalisé avec checkbox."""
    afficher_options_video_avance()

# ============================================================================
# COMPRESSION
# ============================================================================

def compresser():
    """Démarre la compression du fichier sélectionné."""
    global _compression_en_cours
    if _compression_en_cours:
        return
    if not fichier_selectionne:
        return

    sortie = filedialog.asksaveasfilename(
        defaultextension=(".jpg" if type_fichier == "image" else ".mp4"),
        filetypes=(
            [("JPEG", "*.jpg"), ("WebP", "*.webp")] if type_fichier == "image"
            else [("MP4 Video", "*.mp4")]
        )
    )
    if not sortie:
        return

    btn_compresser.configure(state="normal", text="⏳  Compression en cours...", text_color=COULEUR_TEXTE_COMPRESSION)
    _compression_en_cours = True

    if type_fichier == "image":
        if mode_avance.get():
            executer_en_arriere_plan(lambda: _compresser_image_avance(sortie))
        else:
            executer_en_arriere_plan(lambda: _compresser_image_simple(sortie))
    elif type_fichier == "video":
        if mode_avance.get():
            executer_en_arriere_plan(lambda: _compresser_video_avance(sortie))
        else:
            executer_en_arriere_plan(lambda: _compresser_video_simple(sortie))

def _compresser_image_simple(sortie):
    """Compression d'image avec qualité simple (PIL, format JPEG/WebP)."""
    try:
        img = Image.open(fichier_selectionne)
        if img.mode in ("RGBA", "P") and sortie.lower().endswith(".jpg"):
            img = img.convert("RGB")
        img.save(sortie, quality=int(slider_qualite.get()), optimize=True)
        finaliser(fichier_selectionne, sortie)
    except Exception as e:
        messagebox.showerror("Erreur", str(e))
    finally:
        _compression_en_cours = False
        fenetre.after(0, lambda: btn_compresser.configure(state="normal", text="✅  Compresser", text_color=COULEUR_TEXTE))

def _compresser_image_avance(sortie):
    """Compression d'image avec taille cible et redimensionnement."""
    try:
        img = Image.open(fichier_selectionne)
        if img.mode in ("RGBA", "P") and sortie.lower().endswith(".jpg"):
            img = img.convert("RGB")

        res = resolution_var.get()
        if res != "Original":
            largeur, hauteur = map(int, res.split("x"))
            img = img.resize((largeur, hauteur), Image.LANCZOS)

        taille_cible_octets = slider_taille.get() * 1024 * 1024
        qualite_min = int(slider_qualite.get())
        qualite = 95
        img.save(sortie, quality=qualite, optimize=True)

        while os.path.getsize(sortie) > taille_cible_octets and qualite > qualite_min:
            qualite -= 5
            img.save(sortie, quality=qualite, optimize=True)

        finaliser(fichier_selectionne, sortie)
    except Exception as e:
        messagebox.showerror("Erreur", str(e))
    finally:
        _compression_en_cours = False
        fenetre.after(0, lambda: btn_compresser.configure(state="normal", text="✅  Compresser", text_color=COULEUR_TEXTE))

def executer_ffmpeg(commande):
    """Lance ffmpeg en affichant le % et le temps restant sur le bouton de compression.

    Lève RuntimeError (avec le message d'erreur de ffmpeg) si l'encodage échoue.
    """
    global _processus_ffmpeg
    cmd = [commande[0], '-nostdin', '-progress', 'pipe:1', '-nostats',
           '-loglevel', 'error'] + commande[1:]
    debut = time.monotonic()
    duree = duree_source
    erreurs = []

    def afficher(texte):
        fenetre.after(0, lambda: btn_compresser.configure(text=texte, text_color=COULEUR_TEXTE_COMPRESSION))

    afficher("⏳  0 %  •  calcul du temps restant…" if duree else "⏳  Compression en cours...")

    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, errors="replace", creationflags=CREATION_FLAGS)
    _processus_ffmpeg = proc
    try:
        for ligne in proc.stdout:
            ligne = ligne.strip()
            if not ligne:
                continue
            if not est_ligne_progression(ligne):
                erreurs.append(ligne)
                continue
            temps = lire_temps_progression(ligne)
            if temps is None:
                continue
            ecoule = time.monotonic() - debut
            pct, reste = estimer_progression(temps, duree, ecoule)
            if pct is None:
                afficher(f"⏳  Compression en cours...  ({formater_temps(ecoule)})")
            elif reste is None:
                afficher(f"⏳  {pct:.0f} %  •  calcul du temps restant…")
            else:
                afficher(f"⏳  {pct:.0f} %  •  reste {formater_temps(reste)}")
        proc.wait()
    finally:
        _processus_ffmpeg = None
    if proc.returncode != 0:
        raise RuntimeError("\n".join(erreurs[-5:]) or f"FFmpeg a échoué (code {proc.returncode}).")

def _compresser_video_simple(sortie):
    """Compression vidéo avec qualité CRF (Constant Rate Factor)."""
    try:
        # qualite 95 → CRF ~0 (meilleure qualité)
        # qualite 10 → CRF ~46 (qualité basse)
        valeur_crf = qualite_vers_crf(slider_qualite.get())
        commande = [
            FFMPEG_PATH, '-y', '-i', fichier_selectionne,
            '-vcodec', 'libx264', '-crf', str(valeur_crf),
            '-preset', 'fast', '-acodec', 'aac',
            '-pix_fmt', 'yuv420p', sortie
        ]
        executer_ffmpeg(commande)
        finaliser(fichier_selectionne, sortie)
    except FileNotFoundError:
        messagebox.showerror("Erreur", "FFmpeg non trouvé.")
    except Exception as e:
        messagebox.showerror("Erreur", str(e))
    finally:
        _compression_en_cours = False
        fenetre.after(0, lambda: btn_compresser.configure(state="normal", text="✅  Compresser", text_color=COULEUR_TEXTE))

def _compresser_video_avance(sortie):
    """Compression vidéo : qualité constante (CRF) ou bitrate moyen, résolution et FPS."""
    try:
        res = resolution_var.get()
        fps = fps_var.get()
        
        commande = [FFMPEG_PATH, '-y', '-i', fichier_selectionne]

        if res != "Original":
            largeur, hauteur = res.split("x")
            commande += ['-vf', f'scale={largeur}:{hauteur}']

        commande += ['-vcodec', 'libx264', '-preset', 'fast']

        if mode_encodage.get() == MODE_BITRATE:
            commande += ['-b:v', f'{int(slider_bitrate.get())}k']
        else:
            commande += ['-crf', str(qualite_vers_crf(slider_qualite.get()))]

        if fps != "Original":
            commande += ['-r', fps]

        commande += ['-acodec', 'aac', '-pix_fmt', 'yuv420p', sortie]

        executer_ffmpeg(commande)
        finaliser(fichier_selectionne, sortie)
    except FileNotFoundError:
        messagebox.showerror("Erreur", "FFmpeg non trouvé.")
    except Exception as e:
        messagebox.showerror("Erreur", str(e))
    finally:
        _compression_en_cours = False
        fenetre.after(0, lambda: btn_compresser.configure(state="normal", text="✅  Compresser", text_color=COULEUR_TEXTE))

def finaliser(avant, apres):
    """Affiche un message de confirmation avec les tailles avant/après compression."""
    t_avant = os.path.getsize(avant) // 1024
    t_apres = os.path.getsize(apres) // 1024
    messagebox.showinfo("Terminé", f"Succès !\nAvant : {t_avant} Ko\nAprès : {t_apres} Ko")

def on_toggle_mode():
    """
    Callback appelé quand l'utilisateur active/désactive le mode avancé.
    Recharge les options ET rafraîchit les infos vidéo pour afficher/masquer bitrate & FPS.
    """
    if fichier_selectionne:
        if type_fichier == "image":
            afficher_options_image()
        elif type_fichier == "video":
            afficher_options_video()
            afficher_infos_video(fichier_selectionne)

# ============================================================================
# CRÉATION DE L'INTERFACE GRAPHIQUE
# ============================================================================

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

if TKINTERDND2_DISPONIBLE:
    fenetre = TkinterDnD.Tk()
else:
    fenetre = ctk.CTk()

fenetre.configure(bg=COULEUR_BG)
fenetre.title("L Compressor")

# Icône de l'application (.ico sous Windows, .png ailleurs)
try:
    if platform.system() == "Windows":
        fenetre.iconbitmap(str(chemin_ressource("assets", "logo.ico")))
    else:
        _icone = Image.open(chemin_ressource("assets", "logo.png"))
        _photo_icone = ImageTk.PhotoImage(_icone)
        fenetre.iconphoto(True, _photo_icone)
except Exception:
    pass  # l'icône n'est pas indispensable

fenetre.geometry("570x750")
fenetre.minsize(460, 650)
fenetre.resizable(True, True)

main_container = ctk.CTkFrame(fenetre, fg_color=COULEUR_BG)
main_container.pack(fill="both", expand=True, padx=20, pady=15)

header = ctk.CTkFrame(main_container, fg_color=COULEUR_BG)
header.pack(fill="x", pady=(0, 10))
ctk.CTkLabel(header, text="Local Compressor", font=("Arial", 22, "bold"), text_color=COULEUR_TEXTE).pack(side="left")
mode_avance = ctk.BooleanVar(value=False)
ctk.CTkSwitch(header, text="Mode avancé", variable=mode_avance,
              command=on_toggle_mode).pack(side="right", pady=5)

btn_selection = ctk.CTkButton(main_container, text="📂  Sélectionner un fichier",
              command=selectionner_fichier, height=38,
              fg_color=COULEUR_CADRE, text_color=COULEUR_TEXTE,
              hover_color="#3A3A3A")
btn_selection.pack(fill="x", pady=(0, 8))

frame_preview = ctk.CTkFrame(main_container, fg_color=COULEUR_CADRE, corner_radius=8)
frame_preview.pack(fill="both", expand=True, pady=(0, 4))

if TKINTERDND2_DISPONIBLE:
    for _cible in (fenetre, frame_preview):
        _cible.drop_target_register(DND_FILES)
        _cible.dnd_bind('<<Drop>>', on_drop)

label_drop = ctk.CTkLabel(frame_preview, text=("Glissez un fichier ici, collez-le (Ctrl+V)\nou cliquez pour sélectionner" if sys.platform != "win32" else "Glissez un fichier ici ou cliquez pour sélectionner"),
                          text_color=COULEUR_TEXTE_GRIS, font=("Arial", 13))
label_drop.pack(expand=True)

label_infos = ctk.CTkLabel(main_container, text="", font=("Arial", 11), text_color=COULEUR_TEXTE_GRIS)
label_infos.pack(pady=(2, 4))

ctk.CTkFrame(main_container, height=1, fg_color=COULEUR_CADRE).pack(fill="x", pady=2)

frame_options = ctk.CTkFrame(main_container, fg_color=COULEUR_BG)
frame_options.pack(fill="x", pady=2)

btn_compresser = ctk.CTkButton(main_container, text="✅  Compresser",
                                command=compresser, height=42,
                                state="disabled",
                                fg_color="#27ae60", hover_color="#1e8449",
                                text_color=COULEUR_TEXTE,
                                font=("Arial", 15, "bold"))

# Variables pour les options
slider_qualite = None
resolution_var = None
slider_taille = None
fps_var = None
slider_bitrate = None
label_bitrate = None
mode_encodage = None   # bouton segmenté : qualité constante / bitrate moyen
MODE_QUALITE = "Qualité constante"
MODE_BITRATE = "Bitrate moyen"

# ============================================================================
# OPTIONS VIDÉO AVANCÉES (qualité constante OU bitrate moyen, comme HandBrake)
# ============================================================================

def afficher_options_video_avance():
    """
    Options avancées pour vidéos : résolution, FPS, puis le choix du mode d'encodage.
    Les deux sliders (qualité et bitrate) restent toujours visibles ; celui du mode
    non choisi est grisé.
    """
    global resolution_var, fps_var, slider_qualite, slider_bitrate, mode_encodage

    row1 = ctk.CTkFrame(frame_options, fg_color=COULEUR_BG)
    row1.pack(fill="x", padx=40, pady=(12, 0))
    ctk.CTkLabel(row1, text="Résolution", font=("Arial", 12), text_color=COULEUR_TEXTE).pack(side="left")
    resolution_var = ctk.CTkOptionMenu(row1,
        values=["Original", "1920x1080", "1280x720", "854x480", "640x360"], width=160,
        fg_color=COULEUR_CADRE, text_color=COULEUR_TEXTE)
    resolution_var.set("Original")
    resolution_var.pack(side="right")

    row2 = ctk.CTkFrame(frame_options, fg_color=COULEUR_BG)
    row2.pack(fill="x", padx=40, pady=(8, 0))
    ctk.CTkLabel(row2, text="FPS", font=("Arial", 12), text_color=COULEUR_TEXTE).pack(side="left")
    fps_var = ctk.CTkOptionMenu(row2, values=choix_fps(fps_source), width=160,
        fg_color=COULEUR_CADRE, text_color=COULEUR_TEXTE)
    fps_var.set("Original")
    fps_var.pack(side="right")

    # --- Mode d'encodage
    mode_encodage = ctk.CTkSegmentedButton(frame_options, values=[MODE_QUALITE, MODE_BITRATE])
    mode_encodage.pack(fill="x", padx=40, pady=(14, 0))

    # --- Slider de qualité (toujours visible) : 52 ≈ CRF 23, le réglage par défaut
    slider_qualite = ctk.CTkSlider(frame_options, from_=10, to=95)
    slider_qualite.set(52)
    slider_qualite.pack(fill="x", padx=40, pady=(10, 0))
    label_qualite = ctk.CTkLabel(frame_options, text="", text_color=COULEUR_TEXTE)
    label_qualite.pack()
    slider_qualite.configure(command=lambda v: label_qualite.configure(
        text=f"Qualité : {int(v)}   (CRF {qualite_vers_crf(v)})"))
    label_qualite.configure(text=f"Qualité : 52   (CRF {qualite_vers_crf(52)})")
    make_label_editable(label_qualite, slider_qualite)

    # --- Slider de bitrate (toujours visible)
    slider_bitrate = ctk.CTkSlider(frame_options, from_=250, to=8000)
    slider_bitrate.set(2000)
    slider_bitrate.pack(fill="x", padx=40, pady=(10, 0))
    label_bitrate = ctk.CTkLabel(frame_options, text="Bitrate : 2000 kbps", text_color=COULEUR_TEXTE)
    label_bitrate.pack()
    slider_bitrate.configure(command=lambda v: label_bitrate.configure(text=f"Bitrate : {int(v)} kbps"))
    make_label_editable(label_bitrate, slider_bitrate)

    def appliquer_mode(valeur):
        """Grise le slider qui n'est pas utilisé par le mode choisi."""
        actif_qualite = (valeur == MODE_QUALITE)
        for slider, label, actif in ((slider_qualite, label_qualite, actif_qualite),
                                     (slider_bitrate, label_bitrate, not actif_qualite)):
            slider.configure(state="normal" if actif else "disabled")
            label.configure(text_color=COULEUR_TEXTE if actif else COULEUR_TEXTE_GRIS)

    mode_encodage.configure(command=appliquer_mode)
    mode_encodage.set(MODE_QUALITE)
    appliquer_mode(MODE_QUALITE)

# ============================================================================
# ÉDITION PAR DOUBLE-CLIC
# ============================================================================

def make_label_editable(label_widget, slider_widget):
    """
    Rend un label éditable en double-cliquant dessus.
    Ouvre une boîte de dialogue pour entrer la nouvelle valeur.
    """
    def on_label_click(event=None):
        if str(slider_widget.cget("state")) == "disabled":
            return   # slider grisé (mode d'encodage non actif)
        try:
            from tkinter import simpledialog
            nouvelle_valeur = simpledialog.askfloat(
                "Éditer valeur",
                f"Entrez la nouvelle valeur:\n(Plage: {slider_widget.cget('from_')} - {slider_widget.cget('to')})"
            )
            
            if nouvelle_valeur is not None:
                val_min = float(slider_widget.cget('from_'))
                val_max = float(slider_widget.cget('to'))
                
                if val_min <= nouvelle_valeur <= val_max:
                    slider_widget.set(nouvelle_valeur)
                    commande = slider_widget.cget("command")
                    if commande:
                        commande(nouvelle_valeur)   # met à jour le texte à côté du slider
                else:
                    messagebox.showerror("Erreur", f"Veuillez entrer une valeur entre {val_min} et {val_max}")
        except Exception as e:
            messagebox.showerror("Erreur", f"Valeur invalide: {str(e)}")
    
    label_widget.bind("<Double-Button-1>", on_label_click)
    label_widget.configure(cursor="hand2")

# ============================================================================
# LANCEMENT DE L'APPLICATION
# ============================================================================

def fermer_application():
    """Arrête ffmpeg s'il tourne encore, puis ferme la fenêtre."""
    if _processus_ffmpeg is not None:
        try:
            _processus_ffmpeg.terminate()
        except Exception:
            pass
    fenetre.destroy()

fenetre.protocol("WM_DELETE_WINDOW", fermer_application)
fenetre.bind("<Control-v>", coller_fichier)

if len(sys.argv) > 1 and os.path.isfile(sys.argv[1]):
    fenetre.after(200, lambda: traiter_fichier(sys.argv[1]))

if not FFMPEG_DISPONIBLE:
    fenetre.after(300, lambda: messagebox.showwarning(
        "FFmpeg introuvable",
        "FFmpeg n'a pas été trouvé : la compression vidéo ne fonctionnera pas.\n\n"
        "Linux : installez le paquet « ffmpeg » (ex. sudo pacman -S ffmpeg).\n"
        "Windows : placez ffmpeg.exe dans ffmpeg/windows/ ou ajoutez-le au PATH."))

fenetre.mainloop()