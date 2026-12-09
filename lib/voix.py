"""Voix Kororo : budget de crédits (5A), timing local des phrases et des mots (5C),
montage (5D) et ouverture de la bouche. Aucune transcription, aucun appel réseau."""
import re, unicodedata, subprocess
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import numpy as np
import soundfile as sf

PARIS = ZoneInfo("Europe/Paris")
CRENEAUX = [(7, 20), (9, 20), (15, 20), (17, 20)]  # Kororo 7h20/17h20, Kuroro 9h20/15h20
NBSP = " "


# ---------- 5A budget ----------
def budget(character_limit, character_count, reset_unix, now=None, reserve=1500, cmin=950, cmax=1300):
    """Renvoie dict R, T, N, B, C, ok (False si R < 1150)."""
    now = now or datetime.now(PARIS)
    R = character_limit - character_count
    T = datetime.fromtimestamp(reset_unix, PARIS)
    n, d = 0, now.date()
    while d <= T.date():
        for h, m in CRENEAUX:
            t = datetime(d.year, d.month, d.day, h, m, tzinfo=PARIS)
            if now - timedelta(hours=1) <= t <= T:
                n += 1
        d += timedelta(days=1)
    n = max(n, 1)
    B = (R - reserve) // n
    C = max(cmin, min(cmax, B))
    return dict(R=R, T=T, N=n, B=B, C=C, ok=R >= 1150)


# ---------- phonèmes et poids ----------
_tok = None
VOY = set("aɑeɛəioɔuyøœ")


def _tokenizer():
    global _tok
    if _tok is None:
        from kokoro_onnx.tokenizer import Tokenizer
        _tok = Tokenizer()
    return _tok


def poids_mot(mot_voix):
    """0,6 par consonne, 1,6 par voyelle, x1,25 si ponctuation finale."""
    propre = re.sub(r"[^\w'\-]", " ", mot_voix).strip()
    w = 0.0
    if propre:
        ph = _tokenizer().phonemize(propre, "fr-fr")
        ph = unicodedata.normalize("NFD", ph)
        ph = "".join(c for c in ph if c not in "ˈˌ̃ː ")
        for c in ph:
            if c in VOY:
                w += 1.6
            elif c.isalpha():
                w += 0.6
    w = max(w, 0.6)
    if re.search(r"[,:;!?.]\s*$", mot_voix):
        w *= 1.25
    return w


def mots_affiches(texte):
    """Coupe le texte affiché en mots, colle les signes isolés au mot d'avant
    (espace insécable) et « au mot suivant."""
    brut = texte.replace(NBSP, " ").split(" ")
    out = []
    pend = ""
    for t in brut:
        if not t:
            continue
        if t == "«":
            pend = "«" + NBSP
            continue
        if out and re.fullmatch(r"\d{3}[,.!?]?", t) and re.fullmatch(r"\d{1,3}", out[-1]):
            out[-1] += NBSP + t  # « 44 000 » reste un seul mot
            continue
        if out and (t in ("!", "?", ":", ";", "»", ".") or re.fullmatch(r"[%€][,.!?;:]?", t)):
            out[-1] += NBSP + t
            continue
        out.append(pend + t)
        pend = ""
    return out


def _chiffres_affiches(mot):
    return bool(re.search(r"\d", mot))


def associer_voix(aff, voix):
    """Associe chaque mot affiché à un ou plusieurs mots voix. Les mots identiques
    s'alignent un par un ; un mot à chiffres prend les mots voix jusqu'au prochain
    mot commun. Renvoie une liste de chaînes voix (une par mot affiché)."""
    mv = mots_affiches(voix)
    norm = lambda s: re.sub(r"[^\w]", "", s.lower())
    res, j = [], 0
    for i, a in enumerate(aff):
        if not _chiffres_affiches(a) and j < len(mv) and norm(mv[j]) == norm(a):
            res.append(mv[j]); j += 1
            continue
        # sigle épelé (« AFP » dit « A F P ») : une lettre voix par lettre affichée
        lettres = re.sub(r"[^A-Z]", "", a)
        if re.fullmatch(r"[A-Z]{2,}", re.sub(r"[^\w]", "", a)) and j < len(mv) and len(norm(mv[j])) == 1:
            k = min(len(mv), j + len(lettres))
            res.append(" ".join(mv[j:k])); j = k
            continue
        # prochain mot affiché sans chiffre pour savoir où s'arrêter
        nxt = next((norm(x) for x in aff[i + 1:] if not _chiffres_affiches(x) and norm(x)), None)
        k = j + 1
        while k < len(mv) and (nxt is None or norm(mv[k]) != nxt):
            k += 1
        if nxt is None:
            k = len(mv) - (len(aff) - i - 1)
        res.append(" ".join(mv[j:k]) if k > j else a); j = max(k, j)
    return res


# ---------- énergie ----------
def energie(x, sr, pas=0.010):
    h = int(round(sr * pas))
    n = len(x) // h
    e = np.sqrt(np.mean(x[: n * h].reshape(n, h) ** 2, axis=1) + 1e-12)
    return e, h


def silences(e, seuil, min_pas, a=0, b=None):
    b = len(e) if b is None else b
    out, i = [], a
    while i < b:
        if e[i] < seuil:
            j = i
            while j < b and e[j] < seuil:
                j += 1
            if j - i >= min_pas:
                out.append((i, j))
            i = j
        else:
            i += 1
    return out


def lire_wav(path):
    x, sr = sf.read(path, dtype="float32")
    if x.ndim > 1:
        x = x.mean(axis=1)
    return x, sr


# ---------- 5C découpage en phrases ----------
def decouper_phrases(x, sr, poids_phrases, verbose=True, pauses=None):
    """pauses (optionnel) : nombre de pauses attendues dans chaque phrase
    (ponctuation interne). Sert à corriger les frontières mal placées, par
    exemple après un « Pourquoi ? » en début de phrase."""
    e, h = energie(x, sr)
    p95 = np.percentile(e, 95)
    act = np.where(e > 0.04 * p95)[0]
    a, b = act[0], act[-1] + 1
    sil = silences(e, 0.08 * p95, 15, a, b)
    cum = np.cumsum(poids_phrases) / np.sum(poids_phrases)
    nb = len(poids_phrases) - 1
    used, fronts = set(), []
    for k in range(nb):
        prev = fronts[-1] if fronts else a
        prevu = a + cum[k] * (b - a)
        cands = [(abs((s0 + s1) / 2 - prevu), -(s1 - s0), idx) for idx, (s0, s1) in enumerate(sil)
                 if idx not in used and abs((s0 + s1) / 2 - prevu) <= 120 and (s0 + s1) / 2 > prev]
        if cands:
            cands.sort()
            best = cands[0]
            for c in cands[1:]:
                if c[0] - best[0] < 30 and c[1] < best[1]:
                    best = c
            used.add(best[2]); s0, s1 = sil[best[2]]
            fronts.append(int((s0 + s1) // 2))
        else:
            lo, hi = int(max(prev + 1, prevu - 60)), int(min(b - 1, prevu + 60))
            fronts.append(lo + int(np.argmin(e[lo:hi])))
    bornes = [a] + fronts + [b]
    if pauses is not None or max(abs(z) for z in _ecarts(bornes, poids_phrases)) > 0.45:
        dp = _dp_frontieres(sil, a, b, poids_phrases, pauses)
        if dp and _cout_total(dp, sil, poids_phrases, pauses) < _cout_total(bornes, sil, poids_phrases, pauses) - 1e-9:
            if verbose:
                print("correction : frontières reprises avec d'autres silences")
            bornes = dp
    # contrôle des écarts
    tot = b - a
    for k in range(len(poids_phrases)):
        reel = bornes[k + 1] - bornes[k]
        prevu = (poids_phrases[k] / sum(poids_phrases)) * tot
        ecart = (reel - prevu) / prevu
        if verbose:
            print(f"phrase {k+1:2d} réel {reel*h/sr:5.2f}s prévu {prevu*h/sr:5.2f}s écart {ecart*100:+4.0f}%")
    return [(bornes[k] * h, bornes[k + 1] * h) for k in range(len(poids_phrases))]


def _ecarts(bornes, poids):
    tot = bornes[-1] - bornes[0]
    return [((bornes[k + 1] - bornes[k]) - p / sum(poids) * tot) / (p / sum(poids) * tot) for k, p in enumerate(poids)]


def _cout_total(bornes, sil, poids, pauses):
    tot = bornes[-1] - bornes[0]
    prev = [p / sum(poids) * tot for p in poids]
    mil = [(s0 + s1) / 2 for s0, s1 in sil]
    c = 0.0
    for k in range(len(poids)):
        d = bornes[k + 1] - bornes[k]
        c += np.log(max(d, 1) / prev[k]) ** 2
        if pauses is not None:
            n_in = sum(1 for v in mil if bornes[k] + 2 < v < bornes[k + 1] - 2)
            c += 0.5 * abs(n_in - pauses[k])
    return c


def _dp_frontieres(sil, a, b, poids, pauses=None):
    """Choisit, parmi les silences, exactement len(poids)-1 frontières dans
    l'ordre, en minimisant la somme des (log(durée réelle / durée prévue))²,
    plus 0,5 par pause interne manquante ou en trop si `pauses` est donné."""
    c = [int((s0 + s1) // 2) for s0, s1 in sil]
    c = [v for v in c if a < v < b]
    n, m = len(poids) - 1, len(c)
    if m < n:
        return None
    tot = b - a
    prev = [p / sum(poids) * tot for p in poids]
    pts = [a] + c + [b]

    def cout(d, k, i0=None, i1=None):
        r = np.log(max(d, 1) / prev[k]) ** 2
        if pauses is not None and i0 is not None:
            r += 0.5 * abs((i1 - i0 - 1) - pauses[k])
        return r
    INF = 1e18
    best = [[INF] * m for _ in range(n)]
    arg = [[-1] * m for _ in range(n)]
    # indices dans pts : silence j <-> pts[j + 1]
    for j in range(m):
        best[0][j] = cout(c[j] - a, 0, 0, j + 1)
    for i in range(1, n):
        for j in range(i, m):
            for q in range(i - 1, j):
                v = best[i - 1][q] + cout(c[j] - c[q], i, q + 1, j + 1)
                if v < best[i][j]:
                    best[i][j] = v; arg[i][j] = q
    fin = min(range(n - 1, m), key=lambda j: best[n - 1][j] + cout(b - c[j], n, j + 1, m + 1))
    res = [fin]
    for i in range(n - 1, 0, -1):
        res.append(arg[i][res[-1]])
    return [a] + [c[j] for j in reversed(res)] + [b]


def pauses_attendues(texte_voix):
    """Nombre de ponctuations internes (, : ; ? ! .) d'une phrase voix."""
    mots = mots_affiches(texte_voix)
    return sum(1 for m in mots[:-1] if re.search(r"[,:;!?.]$", m.replace(NBSP, "")))


def ecarts_phrases(bornes, poids):
    tot = bornes[-1][1] - bornes[0][0]
    return [((b1 - b0) - p / sum(poids) * tot) / (p / sum(poids) * tot) for (b0, b1), p in zip(bornes, poids)]


# ---------- 5C mots dans une phrase ----------
def timing_mots(seg, sr, aff, voix_par_mot):
    """seg : échantillons de la phrase (déjà coupée). Renvoie [(mot, debut, fin)] en s."""
    e, h = energie(seg, sr)
    p95 = np.percentile(e, 95)
    act = np.where(e > 0.04 * p95)[0]
    a, b = (act[0], act[-1] + 1) if len(act) else (0, len(e))
    w = np.array([poids_mot(v) for v in voix_par_mot])
    cum = np.concatenate([[0], np.cumsum(w)]) / w.sum()
    fins = a + cum * (b - a)  # frontières prévues (len n+1)
    n = len(aff)
    fixe = {0: (a, a), n: (b, b)}  # index frontière -> (fin mot, début suivant)
    sil = silences(e, 0.08 * p95, 8, a, b)
    used = set()
    for i in range(1, n):
        if re.search(r"[,:;!?.]$", aff[i - 1].replace(NBSP, "")):
            best = None
            for idx, (s0, s1) in enumerate(sil):
                if idx in used:
                    continue
                d = abs((s0 + s1) / 2 - fins[i])
                if d <= 45 and (best is None or d < best[0]):
                    best = (d, idx)
            if best:
                used.add(best[1]); s0, s1 = sil[best[1]]
                fixe[i] = (s0, s1)
    # répartir entre frontières calées
    keys = sorted(fixe)
    debut, fin = [0.0] * n, [0.0] * n
    for k0, k1 in zip(keys, keys[1:]):
        t0 = fixe[k0][1]; t1 = fixe[k1][0]
        ws = w[k0:k1]; c = np.concatenate([[0], np.cumsum(ws)]) / ws.sum()
        for j in range(k0, k1):
            debut[j] = t0 + c[j - k0] * (t1 - t0)
            fin[j] = t0 + c[j - k0 + 1] * (t1 - t0)
    # frontières non calées -> creux d'énergie ±60 ms, min 80 ms par mot
    for i in range(1, n):
        if i in fixe:
            continue
        t = fin[i - 1]
        lo, hi = int(max(debut[i - 1] + 8, t - 6)), int(min(fin[i] - 8, t + 6))
        if hi > lo:
            t = lo + int(np.argmin(e[lo:hi + 1]))
            fin[i - 1] = debut[i] = t
    out = []
    for j in range(n):
        out.append([aff[j], debut[j] * h / sr, fin[j] * h / sr])
    # garantir 80 ms
    for j in range(n - 1):
        if out[j][2] - out[j][1] < 0.08:
            out[j][2] = out[j][1] + 0.08; out[j + 1][1] = max(out[j + 1][1], out[j][2])
    return out


def couper_normaliser(seg, sr, cible_db=-18.0):
    """Coupe les silences de bord (seuil 4 %, garde 40 ms), normalise ~-18 dBFS,
    pics sous -1 dB. Renvoie (seg, décalage en s)."""
    e, h = energie(seg, sr)
    p95 = np.percentile(e, 95)
    act = np.where(e > 0.04 * p95)[0]
    g = int(0.04 * sr)
    i0 = max(0, act[0] * h - g); i1 = min(len(seg), (act[-1] + 1) * h + g)
    s = seg[i0:i1].astype(np.float64)
    rms = np.sqrt(np.mean(s ** 2)) + 1e-9
    gain = 10 ** (cible_db / 20) / rms
    pk = np.max(np.abs(s)) * gain
    lim = 10 ** (-1 / 20)
    if pk > lim:
        gain *= lim / pk
    return (s * gain).astype(np.float32), i0 / sr


# ---------- 5D montage ----------
def monter(phrases, parties, sr, p_intra=0.3, p_partie=0.7, debut=0.35, fin=0.9):
    """phrases : liste de tableaux. parties : liste de noms de partie par phrase.
    Renvoie (piste, starts) ; starts = instant de début de chaque phrase."""
    out = [np.zeros(int(debut * sr), np.float32)]
    starts, t = [], debut
    for k, ph in enumerate(phrases):
        if k > 0:
            p = p_partie if parties[k] != parties[k - 1] else p_intra
            out.append(np.zeros(int(round(p * sr)), np.float32)); t += int(round(p * sr)) / sr
        starts.append(t)
        out.append(ph); t += len(ph) / sr
    out.append(np.zeros(int(fin * sr), np.float32))
    return np.concatenate(out), starts


def montage_auto(phrases, parties, sr, dmin=61.0, dmax=90.0):
    """Applique les règles 5D pour tenir entre 61 et 90 s (sans toucher à la voix)."""
    reglages = [(0.3, 0.7, 0.9), (0.4, 0.85, 0.9), (0.5, 1.0, 0.9)]
    for pi, pp, f in reglages:
        piste, starts = monter(phrases, parties, sr, pi, pp, 0.35, f)
        if len(piste) / sr >= dmin:
            return piste, starts, (pi, pp, f)
    piste, starts = monter(phrases, parties, sr, 0.5, 1.0, 0.35, 0.9)
    manque = dmin - len(piste) / sr
    f = min(2.5, 0.9 + manque + 0.05)
    piste, starts = monter(phrases, parties, sr, 0.5, 1.0, 0.35, f)
    if len(piste) / sr >= dmin:
        return piste, starts, (0.5, 1.0, f)
    # Hors règle (à signaler à Arthur) : la voix est trop courte même avec les
    # réglages maximum. On dépasse un peu les pauses (0,55 / 1,0) puis la fin.
    piste, starts = monter(phrases, parties, sr, 0.55, 1.0, 0.35, 2.5)
    f = 2.5 + max(0.0, dmin + 0.2 - len(piste) / sr)
    piste, starts = monter(phrases, parties, sr, 0.55, 1.05, 0.35, f)
    return piste, starts, (0.55, 1.05, round(f, 2), "HORS_REGLE")


def bouche(piste, sr, fps=30, nb_images=None):
    """Niveaux 0..3 par image (fermée, petite, grande, très ouverte), médian sur 3."""
    n = nb_images or int(np.ceil(len(piste) / sr * fps))
    w = int(0.02 * sr)
    env = np.array([np.sqrt(np.mean(piste[max(0, int(i / fps * sr) - w): int(i / fps * sr) + w] ** 2) + 1e-12)
                    for i in range(n)])
    e, _ = energie(piste, sr)
    ref = np.percentile(e[e > 0.04 * np.percentile(e, 95)], 90)
    r = env / ref
    lv = np.where(r < 0.10, 0, np.where(r < 0.32, 1, np.where(r < 0.68, 2, 3)))
    sm = lv.copy()
    for i in range(1, n - 1):
        sm[i] = int(np.median(lv[i - 1:i + 2]))
    return sm


def ecrire_wav(path, x, sr):
    sf.write(path, x, sr, subtype="PCM_16")


def duree_ffprobe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def bornes_depuis_temps(x, sr, temps):
    """Contrôle manuel (5C) : temps = instants approximatifs des frontières entre
    phrases (en s, len = nb phrases - 1), choisis après lecture de la liste des
    silences (ex. un « Pourquoi ? » est suivi d'un silence ~0,5 s après le début
    de sa phrase). Chaque temps est collé au milieu du silence le plus proche.
    Renvoie les bornes (début, fin) en échantillons, comme decouper_phrases."""
    e, h = energie(x, sr)
    p95 = np.percentile(e, 95)
    act = np.where(e > 0.04 * p95)[0]
    a, b = act[0], act[-1] + 1
    sil = silences(e, 0.08 * p95, 15, a, b)
    mil = [(s0 + s1) // 2 for s0, s1 in sil]
    fr = [min(mil, key=lambda m: abs(m - t * sr / h)) for t in temps]
    bornes = [a] + fr + [b]
    return [(bornes[k] * h, bornes[k + 1] * h) for k in range(len(bornes) - 1)]
