import json

import core


def test_volume_par_defaut_si_fichier_absent(tmp_path):
    assert core.charger_volume(tmp_path / "absent.json") == 20


def test_volume_par_defaut_si_json_invalide(tmp_path):
    f = tmp_path / "config.json"
    f.write_text("pas du json", encoding="utf-8")
    assert core.charger_volume(f) == 20


def test_sauvegarde_puis_chargement_volume(tmp_path):
    f = tmp_path / "config.json"
    core.sauvegarder_volume(42, f)
    assert json.loads(f.read_text(encoding="utf-8")) == {"volume": 42}
    assert core.charger_volume(f) == 42


def test_volume_borne_entre_0_et_100(tmp_path):
    f = tmp_path / "config.json"
    f.write_text(json.dumps({"volume": 500}), encoding="utf-8")
    assert core.charger_volume(f) == 100


def test_qualite_vers_crf_bornes():
    assert core.qualite_vers_crf(95) == 0
    assert core.qualite_vers_crf(10) == 45
    assert 0 <= core.qualite_vers_crf(0) <= 51
    assert 0 <= core.qualite_vers_crf(200) <= 51


def test_qualite_plus_haute_donne_crf_plus_bas():
    assert core.qualite_vers_crf(80) < core.qualite_vers_crf(30)


def test_trouver_ffmpeg_retourne_chemin_ou_none():
    resultat = core.trouver_ffmpeg()
    assert resultat is None or isinstance(resultat, str)


def test_drop_chemin_simple():
    assert core.chemins_depuis_drop("/home/a/photo.png") == ["/home/a/photo.png"]


def test_drop_chemin_avec_espaces_et_accolades():
    import tkinter
    tk = tkinter.Tcl()
    assert core.chemins_depuis_drop("{/home/a/ma photo.png} /tmp/b.mp4", tk.splitlist) == [
        "/home/a/ma photo.png", "/tmp/b.mp4"]


def test_drop_uri_file():
    assert core.chemins_depuis_drop("file:///home/a/ma%20photo.png") == ["/home/a/ma photo.png"]


GROUPES = [("Images", ["*.png", "*.jpg"]), ("Vidéos", ["*.mp4"])]


def _which(*dispos):
    return lambda nom: f"/usr/bin/{nom}" if nom in dispos else None


def test_dialogue_zenity():
    cmd = core.commande_dialogue_natif("T", GROUPES, _which("zenity"), env={})
    assert cmd[:2] == ["zenity", "--file-selection"]
    assert "--file-filter=Images | *.png *.jpg" in cmd


def test_dialogue_kdialog_prefere_sous_kde():
    cmd = core.commande_dialogue_natif("T", GROUPES, _which("zenity", "kdialog"),
                                       env={"XDG_CURRENT_DESKTOP": "KDE"})
    assert cmd[0] == "kdialog"
    assert "*.png *.jpg|Images" in cmd[-1]


def test_dialogue_absent():
    assert core.commande_dialogue_natif("T", GROUPES, _which(), env={}) is None


def test_presse_papiers_uri_list(monkeypatch):
    monkeypatch.setattr(core.shutil, "which", lambda n: "/usr/bin/wl-paste" if n == "wl-paste" else None)
    sortie = lambda cmd: "file:///home/a/ma%20photo.png\r\nfile:///tmp/v.mp4\r\n"
    assert core.chemins_presse_papiers(sortie) == ["/home/a/ma photo.png", "/tmp/v.mp4"]


def test_presse_papiers_vide(monkeypatch):
    monkeypatch.setattr(core.shutil, "which", lambda n: "/usr/bin/wl-paste")
    assert core.chemins_presse_papiers(lambda cmd: "du texte quelconque") == []


def test_choix_fps_source_30():
    assert core.choix_fps(30) == ["Original", "30", "25", "24", "20", "15", "12", "10", "5"]


def test_choix_fps_jamais_au_dessus_de_la_source():
    for source in (12, 23.976, 25, 29.97, 59.94, 144):
        for v in core.choix_fps(source)[1:]:
            assert int(v) <= source + 0.1


def test_choix_fps_tolerance_29_97_et_23_976():
    assert "30" in core.choix_fps(29.97)
    assert "24" in core.choix_fps(23.976)
    assert "60" not in core.choix_fps(29.97)


def test_choix_fps_inconnu_propose_tout():
    assert core.choix_fps(None) == ["Original"] + [str(f) for f in core.FPS_STANDARDS]


def test_choix_fps_source_tres_basse():
    assert core.choix_fps(4) == ["Original"]


def test_extraire_fps():
    sortie = "  Stream #0:0: Video: h264 (High), yuv420p, 1920x1080, 4500 kb/s, 29.97 fps, 29.97 tbr, 1k tbn\n"
    assert core.extraire_fps(sortie) == 29.97


def test_extraire_fps_repli_tbr():
    sortie = "  Stream #0:0: Video: vp9, yuv420p, 1280x720, 25 tbr, 1k tbn\n"
    assert core.extraire_fps(sortie) == 25.0


def test_extraire_fps_absent():
    assert core.extraire_fps("Stream #0:1: Audio: aac, 44100 Hz\n") is None


def test_choix_fps_source_120():
    assert core.choix_fps(120)[:5] == ["Original", "120", "100", "90", "75"]
    assert "120" not in core.choix_fps(100)


def test_extraire_duree():
    assert core.extraire_duree("  Duration: 00:01:23.45, start: 0.0, bitrate: 4500 kb/s") == 83.45
    assert core.extraire_duree("  Duration: 01:00:00.00, start") == 3600.0


def test_extraire_duree_absente_ou_na():
    assert core.extraire_duree("Duration: N/A, bitrate: N/A") is None
    assert core.extraire_duree("rien") is None


def test_lire_temps_progression():
    assert core.lire_temps_progression("out_time_us=2500000") == 2.5
    assert core.lire_temps_progression("out_time_ms=2500000") == 2.5   # en réalité des microsecondes
    assert core.lire_temps_progression("out_time_us=N/A") is None
    assert core.lire_temps_progression("frame=12") is None


def test_est_ligne_progression():
    assert core.est_ligne_progression("speed=1.5x")
    assert core.est_ligne_progression("progress=continue")
    assert not core.est_ligne_progression("Error while opening encoder")
    assert not core.est_ligne_progression("[libx264] option=bad")


def test_estimer_progression_milieu():
    pct, eta = core.estimer_progression(30, 60, ecoule=10)
    assert pct == 50
    assert eta == 10


def test_estimer_progression_debut_sans_eta():
    pct, eta = core.estimer_progression(0.1, 60, ecoule=1)
    assert eta is None and pct < 1


def test_estimer_progression_bornes_et_duree_inconnue():
    assert core.estimer_progression(90, 60, ecoule=5)[0] == 100
    assert core.estimer_progression(5, None, ecoule=5) == (None, None)


def test_formater_temps():
    assert core.formater_temps(0) == "00:00"
    assert core.formater_temps(90) == "01:30"
    assert core.formater_temps(3725) == "1h02"
