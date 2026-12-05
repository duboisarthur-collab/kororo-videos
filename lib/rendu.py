"""Rendu (étape 7) : une vidéo par séquence (images envoyées en rawvideo à
ffmpeg), 2 processus en parallèle, nom temporaire puis renommage, Manim,
concat -c copy, ajout du son, vérifications."""
import os, subprocess, multiprocessing as mp
import numpy as np

FPS = 30
W, H = 1080, 1920
X264 = ["-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p"]


def bornes_images(starts, duree_totale, fps=FPS):
    """Séquence k : de son début de phrase au début de la suivante (1re à 0,
    dernière jusqu'à la fin de la piste). Renvoie [(i0, i1)] en images."""
    b = [0] + [int(round(s * fps)) for s in starts[1:]] + [int(round(duree_totale * fps))]
    return list(zip(b[:-1], b[1:]))


def encoder(frames_iter, n, sortie, w=W, h=H):
    tmp = sortie[:-4] + ".tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-", *X264, "-r", str(FPS), tmp],
                         stdin=subprocess.PIPE)
    k = 0
    for fr in frames_iter:
        p.stdin.write(fr.tobytes() if hasattr(fr, "tobytes") else fr)
        k += 1
        if k >= n:
            break
    p.stdin.close()
    if p.wait() == 0:
        os.replace(tmp, sortie)
        return True
    return False


_TACHES = None


def _travail(i):
    fn, n, sortie = _TACHES[i]
    if os.path.exists(sortie):
        return sortie, True
    return sortie, encoder((fn(j) for j in range(n)), n, sortie)


def rendre_tout(taches, processus=2):
    """taches : liste de (fonction image(j) -> PIL RGB, nb_images, sortie.mp4).
    Rend en 2 processus (fork). Les fichiers déjà présents sont gardés."""
    global _TACHES
    _TACHES = taches
    ctx = mp.get_context("fork")
    with ctx.Pool(processus) as pool:
        res = pool.map(_travail, range(len(taches)), chunksize=1)
    return res


def lire_video(path, w, h):
    """Générateur d'images numpy (h, w, 3) lues avec ffmpeg en rawvideo."""
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         stdout=subprocess.PIPE)
    taille = w * h * 3
    while True:
        b = p.stdout.read(taille)
        if len(b) < taille:
            break
        yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
    p.wait()


def manim(script, scene, dossier):
    """Rend une scène Manim (réglages dans le script) et renvoie le chemin mp4."""
    subprocess.run(["manim", "-q", "h", "--disable_caching", "--media_dir", dossier, script, scene],
                   check=True, capture_output=True)
    for racine, _, fichiers in os.walk(dossier):
        for f in fichiers:
            if f == scene + ".mp4" and "partial" not in racine:
                return os.path.join(racine, f)
    raise FileNotFoundError(scene)


def concat(fichiers, sortie):
    liste = sortie + ".txt"
    with open(liste, "w") as f:
        for x in fichiers:
            f.write(f"file '{os.path.abspath(x)}'\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", liste, "-c", "copy",
                    sortie], check=True)


def ajouter_son(video, audio, sortie):
    tmp = sortie[:-4] + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-i", audio, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", tmp],
                   check=True)
    os.replace(tmp, sortie)


def duree(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def extraire_image(video, sortie, t=None):
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    if t is not None:
        cmd += ["-ss", str(t)]
    cmd += ["-i", video, "-frames:v", "1", sortie]
    subprocess.run(cmd, check=True)
