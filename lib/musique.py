"""Musique de fond Kororo (étape 6) : ambiance « conte » douce, générée avec numpy.
Nappe + arpège pizzicato/marimba + basse discrète. Variation d'accords aux
instants donnés (« Pourquoi ? », « Et ça a changé quoi ? »)."""
import numpy as np
import subprocess

# grilles d'accords (fréquences MIDI) : partie normale, variation 1, variation 2
GRILLES = [
    [[60, 64, 67, 72], [57, 60, 64, 69], [53, 57, 60, 65], [55, 59, 62, 67]],  # C Am F G
    [[57, 60, 64, 69], [53, 57, 60, 65], [50, 53, 57, 62], [52, 55, 59, 64]],  # Am F Dm Em
    [[53, 57, 60, 65], [55, 59, 62, 67], [60, 64, 67, 72], [57, 60, 64, 69]],  # F G C Am
]


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def generer(duree, sr=44100, bpm=92, changements=(), seed=7):
    """changements : liste d'instants (s) où l'on passe à la grille suivante."""
    rng = np.random.default_rng(seed)
    n = int(duree * sr)
    out = np.zeros(n)
    t_beat = 60 / bpm
    mesure = 4 * t_beat
    bornes = [0.0] + sorted(changements) + [duree + 10]

    def grille_a(t):
        for i in range(len(bornes) - 1):
            if bornes[i] <= t < bornes[i + 1]:
                return GRILLES[i % len(GRILLES)]
        return GRILLES[0]

    k = 0
    t = 0.0
    while t < duree:
        acc = grille_a(t)[k % 4]
        L = int(mesure * sr)
        i0 = int(t * sr)
        tt = np.arange(L) / sr
        # nappe douce
        env = np.minimum(1, tt / 0.6) * np.minimum(1, (mesure - tt) / 0.4).clip(0, 1)
        pad = sum(np.sin(2 * np.pi * hz(m) * tt) + 0.3 * np.sin(2 * np.pi * hz(m) * 2.001 * tt) for m in acc[:3])
        seg = 0.05 * pad * env
        # basse
        b = hz(acc[0] - 12)
        seg += 0.10 * np.sin(2 * np.pi * b * tt) * np.exp(-tt * 1.5)
        # arpège marimba en croches
        motif = [0, 1, 2, 3, 2, 1, 2, 3]
        for j, idx in enumerate(motif):
            s = int(j * t_beat / 2 * sr)
            if rng.random() < 0.15:
                continue
            f = hz(acc[idx] + 12)
            ln = int(0.5 * sr)
            tn = np.arange(ln) / sr
            note = (np.sin(2 * np.pi * f * tn) + 0.25 * np.sin(2 * np.pi * f * 4 * tn) * np.exp(-tn * 30)) * np.exp(-tn * 7)
            e = min(L, s + ln)
            seg[s:e] += 0.09 * note[: e - s]
        e = min(n, i0 + L)
        out[i0:e] += seg[: e - i0]
        t += mesure
        k += 1
    # fondus 0,4 s / 1,5 s
    fi, fo = int(0.4 * sr), int(1.5 * sr)
    out[:fi] *= np.linspace(0, 1, fi)
    out[-fo:] *= np.linspace(1, 0, fo)
    # niveau moyen ~ -31 dB
    rms = np.sqrt(np.mean(out ** 2))
    out *= 10 ** (-31 / 20) / rms
    pk = np.max(np.abs(out))
    if pk > 10 ** (-20 / 20):
        out *= 10 ** (-20 / 20) / pk
    return out.astype(np.float32)


def volumedetect(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True)
    return [l.split("] ")[-1] for l in r.stderr.splitlines() if "mean_volume" in l or "max_volume" in l]


def mixer(voix_wav, musique_wav, sortie_wav):
    """Voix +3 dB, musique baissée par sidechain (~8 dB sous la voix), puis +5 dB
    et limiteur à 0,95."""
    fc = ("[0:a]volume=3dB,asplit=2[v][sc];"
          "[1:a][sc]sidechaincompress=threshold=0.02:ratio=6:attack=20:release=300:makeup=1[m];"
          "[v][m]amix=inputs=2:duration=first:normalize=0,volume=5dB,alimiter=limit=0.95:level=false[out]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", voix_wav, "-i", musique_wav,
                    "-filter_complex", fc, "-map", "[out]", "-ar", "44100", sortie_wav], check=True)
