"""Mise en page des séquences Kororo : zone d'illustration 1080x1500, bandeau de
repère, mot-clé, éléments étiquetés animés, flèches, filigrane, zoom lent,
sous-titres mot par mot, assemblage de l'image complète 1080x1920."""
import math, re
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import symboles as S
import personnage as P

FONT = "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
FONT_XB = "/usr/share/fonts/truetype/google-fonts/Poppins-ExtraBold.ttf"
W, H_ILLU, H = 1080, 1500, 1920
NBSP = " "
ORANGE = (255, 138, 31)
JAUNE = (255, 205, 40)
SURLIGNE = JAUNE  # mot prononcé et mot-clé en couleur
NOIR = (25, 25, 30)
BLANC = (255, 255, 255)

# une couleur de fond douce par partie (jamais une couleur de parti), et la
# couleur des pastilles du bandeau
PARTIES = {
    "INTRO": ((226, 236, 252), (40, 60, 120)),
    "F1": ((236, 230, 250), (110, 80, 180)),
    "F2": ((222, 244, 232), (30, 130, 90)),
    "F3": ((250, 242, 218), (180, 120, 20)),
    "FIN": ((226, 236, 252), (40, 60, 120)),
}
ETIQUETTES = {"POURQUOI": ("POURQUOI ?", (120, 80, 200)), "CONSEQUENCES": ("CONSÉQUENCES", (30, 140, 80)),
              "SUITE": ("PROCHAINE ÉTAPE", (200, 90, 40)), "DEBAT": ("DEUX AVIS", (90, 90, 110))}


@lru_cache(maxsize=64)
def font(size, xb=False):
    try:
        return ImageFont.truetype(FONT_XB if xb else FONT, size)
    except OSError:
        return ImageFont.truetype(FONT, size)


# ---------- easing ----------
def clamp(x):
    return max(0.0, min(1.0, x))


def ease_out(x):
    x = clamp(x); return 1 - (1 - x) ** 3


def ease_back(x):
    x = clamp(x); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


# ---------- fond statique ----------
def ombre(im, dx=8, dy=10, flou=8, alpha=90):
    a = im.split()[-1].point(lambda v: v * alpha // 255)
    sh = Image.new("RGBA", (im.width + 2 * flou + dx, im.height + 2 * flou + dy), (0, 0, 0, 0))
    noir = Image.new("RGBA", im.size, (0, 0, 0, 255)); noir.putalpha(a)
    sh.alpha_composite(noir, (flou + dx, flou + dy))
    sh = sh.filter(ImageFilter.GaussianBlur(flou / 2))
    sh.alpha_composite(im, (flou, flou))
    return sh, flou


def texte_contour(d, xy, t, f, fill, contour=NOIR, w=5, anchor="la"):
    d.text(xy, t, font=f, fill=fill, stroke_width=w, stroke_fill=contour, anchor=anchor)


def pastille(d, x, y, texte, taille, fond, couleur=BLANC, droite=False, pad=22):
    f = font(taille, True)
    tw = d.textlength(texte, font=f)
    w = tw + 2 * pad; h = taille + 26
    x0 = x - w if droite else x
    d.rounded_rectangle([x0, y, x0 + w, y + h], radius=h // 2, fill=fond, outline=NOIR, width=4)
    d.text((x0 + pad, y + h / 2), texte, font=f, fill=couleur, anchor="lm")
    return x0, x0 + w


def fond_scene(partie, gauche, filigrane=(), mot_cle=None, mot_cle_jaune=None, etiquette=None):
    """Image 1080x1500 RGBA : couleur de la partie, filigrane (symboles très
    pâles), bandeau (pastille « FAIT 1/3 » à gauche, étiquette POURQUOI /
    CONSEQUENCES / SUITE / DEBAT à droite) et mot-clé en gros."""
    coul, coul_p = PARTIES[partie]
    im = Image.new("RGBA", (W, H_ILLU), coul + (255,))
    calque = Image.new("RGBA", (W, H_ILLU), (0, 0, 0, 0))
    for item in filigrane:
        nom, x, y, t = item[:4]
        o = item[4] if len(item) > 4 else {}
        s = S.symbole(nom, t, **o).copy()
        s.putalpha(s.split()[-1].point(lambda v: v * 30 // 255))
        calque.alpha_composite(s, (int(x - t / 2), int(y - t / 2)))
    im.alpha_composite(calque)
    d = ImageDraw.Draw(im)
    for i in range(0, W, 60):
        d.ellipse([i + 20, 1160, i + 26, 1166], fill=tuple(max(0, c - 25) for c in coul))
    pastille(d, 30, 36, gauche, 40, coul_p, BLANC)
    if etiquette:
        t, c = ETIQUETTES[etiquette]
        pastille(d, W - 30, 36, t, 40, c, BLANC, droite=True)
    if mot_cle:
        dessiner_mot_cle(d, mot_cle, mot_cle_jaune)
    return im


def dessiner_mot_cle(d, texte, jaune=None, y=200, max_w=1000):
    """Mot-clé très gros (2 à 4 mots), centré, contour sombre. Les mots de
    `jaune` sont écrits en jaune."""
    taille = 112
    while taille > 50 and d.textlength(texte, font=font(taille, True)) > max_w:
        taille -= 4
    f = font(taille, True)
    tw = d.textlength(texte, font=f)
    x = (W - tw) / 2
    for mot in texte.split(" "):
        col = SURLIGNE if jaune and mot.strip(",.!?") in jaune.split() else BLANC
        texte_contour(d, (x, y), mot, f, col, NOIR, 7, "lm")
        x += d.textlength(mot + " ", font=f)


# ---------- éléments ----------
def etiquette(texte, taille=40, fond=BLANC, couleur=NOIR, max_w=470):
    f = font(taille, True)
    d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    while taille > 26 and d0.textlength(texte, font=f) > max_w:
        taille -= 2; f = font(taille, True)
    tw = d0.textlength(texte, font=f)
    w, h = int(tw + 40), int(taille * 1.45)
    im = Image.new("RGBA", (w + 8, h + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([4, 4, w + 4, h + 4], radius=16, fill=fond, outline=NOIR, width=4)
    d.text((w / 2 + 4, h / 2 + 4), texte, font=f, fill=couleur, anchor="mm")
    return im


class Element:
    """Un symbole (ou une image) centré en (x, y), avec étiquette dessous,
    qui apparaît à l'instant t0 avec un effet : pop, glisse_g, glisse_d, chute,
    monte (barre), fondu."""

    def __init__(self, img, x, y, label=None, t0=0.0, effet="pop", label_taille=40, label_fond=BLANC,
                 label_couleur=NOIR, label_dy=None):
        self.img, self.sh_pad = ombre(img)
        self.x, self.y, self.t0, self.effet = x, y, t0, effet
        self.lab = etiquette(label, label_taille, label_fond, label_couleur) if label else None
        self.label_dy = label_dy if label_dy is not None else img.height // 2 + 18

    def dessiner(self, fond, t):
        p = (t - self.t0) / 0.45
        if p <= 0:
            return
        e = ease_back(p) if self.effet == "pop" else ease_out(p)
        im = self.img
        x, y = self.x, self.y
        if self.effet == "pop":
            sc = max(0.05, e)
            if abs(sc - 1) > 0.01:
                im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BILINEAR)
        elif self.effet == "glisse_g":
            x -= (1 - e) * 500
        elif self.effet == "glisse_d":
            x += (1 - e) * 500
        elif self.effet == "chute":
            y -= (1 - ease_out(p)) * 400
        elif self.effet == "fondu":
            im = im.copy(); im.putalpha(im.split()[-1].point(lambda v: int(v * clamp(p))))
        if self.effet == "monte":
            # la barre monte du bas : on révèle de bas en haut
            h = max(1, int(im.height * e))
            im = im.crop((0, im.height - h, im.width, im.height))
            fond.alpha_composite(im, (int(x - im.width / 2), int(y + self.img.height / 2 - h)))
        else:
            fond.alpha_composite(im, (int(x - im.width / 2), int(y - im.height / 2)))
        if self.lab:
            pl = clamp((t - self.t0 - 0.15) / 0.3)
            if pl > 0:
                lab = self.lab
                if pl < 1:
                    lab = lab.copy(); lab.putalpha(lab.split()[-1].point(lambda v: int(v * pl)))
                lx = int(min(max(self.x - lab.width / 2, 12), W - 12 - lab.width))  # jamais coupée au bord
                fond.alpha_composite(lab, (lx, int(self.y + self.label_dy)))


class Fleche:
    """Flèche épaisse qui se dessine de (x0,y0) à (x1,y1) à partir de t0."""

    def __init__(self, x0, y0, x1, y1, t0=0.0, couleur=JAUNE, duree=0.5, epais=18):
        self.a = (x0, y0); self.b = (x1, y1); self.t0 = t0; self.c = couleur; self.du = duree; self.ep = epais

    def dessiner(self, fond, t):
        p = ease_out((t - self.t0) / self.du)
        if p <= 0:
            return
        d = ImageDraw.Draw(fond)
        x0, y0 = self.a; x1 = x0 + (self.b[0] - x0) * p; y1 = y0 + (self.b[1] - y0) * p
        ang = math.atan2(y1 - y0, x1 - x0)
        L = math.hypot(x1 - x0, y1 - y0)
        tete = min(46, L * 0.6)
        xb, yb = x1 - tete * math.cos(ang), y1 - tete * math.sin(ang)
        d.line([(x0, y0), (xb, yb)], fill=NOIR, width=self.ep + 8)
        d.line([(x0, y0), (xb, yb)], fill=self.c, width=self.ep)
        nx, ny = -math.sin(ang), math.cos(ang)
        pts = [(x1, y1), (xb + nx * tete * 0.7, yb + ny * tete * 0.7), (xb - nx * tete * 0.7, yb - ny * tete * 0.7)]
        d.polygon(pts, fill=self.c, outline=NOIR, width=4)


class Texte:
    """Gros texte (chiffre, signe =, etc.) qui apparaît en pop."""

    def __init__(self, texte, x, y, taille, t0=0.0, couleur=JAUNE, contour=NOIR):
        f = font(taille, True)
        d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        bb = d0.textbbox((0, 0), texte, font=f, stroke_width=6)
        im = Image.new("RGBA", (bb[2] - bb[0] + 20, bb[3] - bb[1] + 20), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((10 - bb[0], 10 - bb[1]), texte, font=f, fill=couleur, stroke_width=6,
                                stroke_fill=contour)
        self.el = Element(im, x, y, None, t0, "pop")

    def dessiner(self, fond, t):
        self.el.dessiner(fond, t)


def zoom(im, p, amp=0.03):
    """Zoom lent centré (0 -> 3 %) selon la progression p (0..1)."""
    s = 1 + amp * clamp(p)
    if s <= 1.0005:
        return im
    w, h = im.size
    cw, ch = w / s, h / s
    x0, y0 = (w - cw) / 2, (h - ch) / 2
    return im.resize((w, h), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))


# ---------- sous-titres ----------
def grouper(mots, taille=58, max_w=930, max_lignes=2):
    """Coupe la liste de mots [(mot, d, f)] en groupes de 2 lignes max.
    Renvoie [[lignes...]] où chaque ligne est une liste d'indices."""
    f = font(taille, True)
    d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    larg = lambda idx: d0.textlength(" ".join(mots[j][0] for j in idx), font=f)
    n = len(mots)
    if larg(range(n)) <= max_w:
        return [[list(range(n))]]
    # deux lignes équilibrées si possible
    best = None
    # jamais de retour à la ligne juste après un nombre (« 2 / mai », « 18 / avril »)
    colle = lambda c: bool(re.fullmatch(r"\d+(er|e)?", mots[c - 1][0]))
    for c in range(1, n):
        a, b = larg(range(c)), larg(range(c, n))
        cout = max(a, b) + (10000 if colle(c) else 0)
        if a <= max_w and b <= max_w and (best is None or cout < best[0]):
            best = (cout, c)
    if best:
        return [[list(range(best[1])), list(range(best[1], n))]]
    groupes, lignes, cur = [], [], []
    for i in range(n):
        if cur and larg(cur + [i]) > max_w:
            lignes.append(cur); cur = []
            if len(lignes) == max_lignes:
                groupes.append(lignes); lignes = []
        cur.append(i)
    if cur:
        lignes.append(cur)
    if lignes:
        groupes.append(lignes)
    return groupes


@lru_cache(maxsize=64)
def taille_sous_titres(mots, tailles=(62, 58, 54, 50)):
    for t in tailles:
        if len(grouper(mots, t)) == 1:
            return t
    return tailles[-1]


def dessiner_sous_titres(img, mots, t, y0=1200, taille=None):
    """mots : [(mot, debut, fin)] en temps de séquence. Le mot prononcé est en
    jaune. Un groupe disparaît 0,35 s après son dernier mot (ou au groupe suivant)."""
    if not mots:
        return
    taille = taille_sous_titres(tuple(mots))
    groupes = grouper(mots, taille)
    actif = None
    for gi, g in enumerate(groupes):
        idx = [i for l in g for i in l]
        deb = mots[idx[0]][1] if gi > 0 else min(mots[idx[0]][1], 0.0)
        fin = mots[idx[-1]][2] + 0.35
        if gi + 1 < len(groupes):
            nxt = groupes[gi + 1][0][0]
            fin = min(fin, mots[nxt][1])
        if deb <= t < fin:
            actif = g
    if actif is None:
        return
    f = font(taille, True)
    d = ImageDraw.Draw(img)
    hl = int(taille * 1.32)
    hauteur = hl * len(actif) + 40
    calque = Image.new("RGBA", (W, hauteur), (0, 0, 0, 0))
    ImageDraw.Draw(calque).rounded_rectangle([40, 0, W - 40, hauteur], radius=28, fill=(10, 14, 20, 205))
    img.alpha_composite(calque, (0, y0))
    courant = None
    for i, (m, a, b) in enumerate(mots):
        if a <= t:
            courant = i
    for li, ligne in enumerate(actif):
        texte = " ".join(mots[i][0] for i in ligne)
        x = (W - d.textlength(texte, font=f)) / 2
        y = y0 + 20 + li * hl
        for i in ligne:
            col = SURLIGNE if i == courant else BLANC
            d.text((x, y), mots[i][0], font=f, fill=col, stroke_width=5, stroke_fill=NOIR)
            x += d.textlength(mots[i][0] + " ", font=f)


# ---------- image complète ----------
def image_complete(illu, edition_label, date_label, t_global, niveau_bouche, mots_seq, t_seq):
    """illu : zone 1080x1500 (déjà zoomée). Renvoie l'image RGB 1080x1920."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    im.alpha_composite(illu, (0, 0))
    dessiner_sous_titres(im, mots_seq, t_seq)
    im.alpha_composite(P.composer_bande(edition_label, date_label, t_global, niveau_bouche), (0, H_ILLU))
    return im.convert("RGB")


def carte(lignes, largeur=440, taille=40, bord=(40, 60, 120), titre=None, icone=None, fond=BLANC):
    """Carte blanche à bord coloré, avec titre optionnel (bandeau coloré),
    icône optionnelle à gauche et lignes de texte (retour à la ligne auto,
    la carte s'agrandit en hauteur pour ne jamais couper le texte)."""
    d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    f = font(taille, True)
    ico = S.symbole(icone, 110) if icone else None
    xt = 26 + (125 if ico else 0)
    wmax = largeur - xt - 22
    # un mot plus large que la carte : on réduit la police (jamais de texte coupé)
    while taille > 26 and max(d0.textlength(m, font=f) for l in lignes for m in l.split(" ")) > wmax:
        taille -= 2; f = font(taille, True)
    out = []
    for l in lignes:
        mots, cur = l.split(" "), ""
        for m in mots:
            test = (cur + " " + m).strip()
            if d0.textlength(test, font=f) <= wmax or not cur:
                cur = test
            else:
                out.append(cur); cur = m
        out.append(cur)
    ht = int(taille * 1.25)
    hb = 70 if titre else 0
    h = max(hb + 30 + ht * len(out), hb + (140 if ico else 0) + 10)
    im = Image.new("RGBA", (largeur + 8, h + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([4, 4, largeur + 4, h + 4], radius=22, fill=fond, outline=bord, width=7)
    if titre:
        d.rounded_rectangle([4, 4, largeur + 4, hb + 4], radius=22, fill=bord)
        d.rectangle([4, hb - 18, largeur + 4, hb + 4], fill=bord)
        ft = font(36, True)
        tt = titre
        while d.textlength(tt, font=ft) > largeur - 30 and ft.size > 24:
            ft = font(ft.size - 2, True)
        d.text((largeur / 2 + 4, hb / 2 + 4), tt, font=ft, fill=BLANC, anchor="mm")
    if ico:
        im.alpha_composite(ico, (18, hb + max(15, (h - hb - 110) // 2)))
    y = hb + 18 + (h - hb - 30 - ht * len(out)) // 2
    for l in out:
        d.text((xt, y), l, font=f, fill=NOIR)
        y += ht
    return im


def controle_chevauchements(els, bas=1180, marge=6):
    """Liste les problèmes de mise en page d'une séquence sans regarder d'image :
    étiquettes ou cartes qui se chevauchent, sortent de l'écran ou passent sous
    les sous-titres. Les superpositions voulues (croix) sont à ignorer."""
    boites, pb = [], []
    for n, e in enumerate(els):
        e = getattr(e, "el", e)
        if not isinstance(e, Element):
            continue
        bb = e.img.split()[-1].point(lambda v: 255 if v > 200 else 0).getbbox()
        x0, y0 = e.x - e.img.width / 2, e.y - e.img.height / 2
        boites.append((n, "image", x0 + bb[0], y0 + bb[1], x0 + bb[2], y0 + bb[3]))
        if e.lab:
            lx = min(max(e.x - e.lab.width / 2, 12), W - 12 - e.lab.width)
            boites.append((n, "label", lx, e.y + e.label_dy, lx + e.lab.width, e.y + e.label_dy + e.lab.height))
    for i, a in enumerate(boites):
        if a[2] < 0 or a[4] > W or a[5] > bas or a[3] < 260:
            pb.append(("hors zone", a[0], a[1], [int(v) for v in a[2:]]))
        for b in boites[i + 1:]:
            if a[0] != b[0] and min(a[4], b[4]) - max(a[2], b[2]) > marge and min(a[5], b[5]) - max(a[3], b[3]) > marge:
                pb.append(("chevauchement", a[:2], b[:2]))
    return pb
