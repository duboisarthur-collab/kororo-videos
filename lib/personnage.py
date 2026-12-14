"""Kororo le lapin rose : dessin (à 2x puis réduit), poses en cache, bande du bas
(420 px, bleu nuit, bureau blanc bordé de jaune) et fond de l'image d'aperçu."""
import math
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_BOLD = "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
FONT_XB = "/usr/share/fonts/truetype/google-fonts/Poppins-ExtraBold.ttf"
NOIR = (25, 25, 40)
BLANC = (255, 255, 255)
JAUNE = (255, 205, 40)
BLEU_NUIT = (18, 28, 64)
BLEU_HALO = (60, 96, 170)
BLEU_CLAIR = (120, 180, 245)
ROSE = (255, 150, 190)
ROSE_CLAIR = (255, 205, 222)
ROSE_JOUE = (255, 110, 150)

PW, PH = 380, 470  # taille d'une pose à 1x


def font(size, xb=False):
    try:
        return ImageFont.truetype(FONT_XB if xb else FONT_BOLD, size)
    except OSError:
        return ImageFont.truetype(FONT_BOLD, size)


def _ell(d, cx, cy, rx, ry, fill, w=0, outline=NOIR):
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=fill, outline=outline if w else None, width=w)


def _oreille(S, cx, cy, ang):
    """Oreille (ellipse longue) dessinée à part puis tournée."""
    s = lambda v: int(v * S)
    o = Image.new("RGBA", (s(80), s(190)), (0, 0, 0, 0))
    d = ImageDraw.Draw(o)
    d.ellipse([s(4), s(4), s(76), s(186)], fill=ROSE, outline=NOIR, width=s(4))
    d.ellipse([s(22), s(26), s(58), s(160)], fill=ROSE_CLAIR)
    o = o.rotate(ang, expand=True, resample=Image.BICUBIC)
    return o, (s(cx) - o.width // 2, s(cy) - o.height // 2)


@lru_cache(maxsize=64)
def pose(bouche=0, cligne=False, bras=0, oreille=0):
    """bouche 0..3, cligne bool, bras 0 (haut) / 1 (un peu plus bas), oreille 0/1.
    Renvoie une image RGBA PW x PH (tête en haut, pieds coupés en bas)."""
    S = 2
    im = Image.new("RGBA", (PW * S, PH * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    s = lambda v: int(v * S)
    ow = 4 * S
    oy = 30  # décalage vertical global
    # oreilles (derrière la tête)
    do = 5 if oreille else 0
    for cx, ang in ((140, 12 + do), (220, -12 - do)):
        o, pos = _oreille(S, cx, 90 + oy - 10, ang)
        im.alpha_composite(o, pos)
    # corps : veste bleu nuit bordée de bleu clair, chemise rose clair
    d.ellipse([s(60), s(270 + oy), s(300), s(600 + oy)], fill=BLEU_NUIT, outline=BLEU_CLAIR, width=s(6))
    d.polygon([(s(140), s(282 + oy)), (s(220), s(282 + oy)), (s(180), s(400 + oy))], fill=ROSE_CLAIR,
              outline=NOIR)
    d.line([(s(140), s(282 + oy)), (s(180), s(400 + oy))], fill=BLEU_CLAIR, width=s(5))
    d.line([(s(220), s(282 + oy)), (s(180), s(400 + oy))], fill=BLEU_CLAIR, width=s(5))
    # nœud papillon jaune
    d.polygon([(s(180), s(298 + oy)), (s(140), s(278 + oy)), (s(140), s(320 + oy))], fill=JAUNE, outline=NOIR)
    d.polygon([(s(180), s(298 + oy)), (s(220), s(278 + oy)), (s(220), s(320 + oy))], fill=JAUNE, outline=NOIR)
    _ell(d, s(180), s(298 + oy), s(11), s(11), (240, 175, 0), ow)
    # bras gauche au repos (manche bleu nuit, patte rose)
    d.line([s(92), s(320 + oy), s(84), s(420 + oy)], fill=BLEU_CLAIR, width=s(44))
    d.line([s(92), s(320 + oy), s(84), s(420 + oy)], fill=BLEU_NUIT, width=s(34))
    _ell(d, s(84), s(424 + oy), s(22), s(20), ROSE, ow)
    # bras droit levé vers l'illustration
    ang = -60 if bras == 0 else -46
    ex, ey = 278, 322 + oy
    L = 115
    hx = ex + L * math.cos(math.radians(ang)); hy = ey + L * math.sin(math.radians(ang))
    d.line([s(ex), s(ey), s(hx), s(hy)], fill=BLEU_CLAIR, width=s(44))
    d.line([s(ex), s(ey), s(hx), s(hy)], fill=BLEU_NUIT, width=s(34))
    _ell(d, s(hx), s(hy), s(24), s(24), ROSE, ow)
    # tête
    _ell(d, s(180), s(185 + oy), s(110), s(100), ROSE, ow)
    # joues
    joue = Image.new("RGBA", im.size, (0, 0, 0, 0))
    jd = ImageDraw.Draw(joue)
    for cx in (110, 250):
        _ell(jd, s(cx), s(215 + oy), s(24), s(16), ROSE_JOUE + (150,))
    im.alpha_composite(joue)
    # yeux
    for cx in (140, 220):
        if cligne:
            d.arc([s(cx - 15), s(160 + oy), s(cx + 15), s(186 + oy)], 200, 340, fill=NOIR, width=s(5))
        else:
            _ell(d, s(cx), s(172 + oy), s(15), s(18), NOIR)
            _ell(d, s(cx + 5), s(165 + oy), s(5), s(5), BLANC)
    # nez
    d.polygon([(s(170), s(200 + oy)), (s(190), s(200 + oy)), (s(180), s(212 + oy))], fill=(225, 70, 120),
              outline=NOIR)
    # bouche
    if bouche == 0:
        d.arc([s(164), s(204 + oy), s(180), s(226 + oy)], 20, 160, fill=NOIR, width=s(3))
        d.arc([s(180), s(204 + oy), s(196), s(226 + oy)], 20, 160, fill=NOIR, width=s(3))
    else:
        h = {1: 10, 2: 18, 3: 27}[bouche]
        wv = {1: 12, 2: 15, 3: 18}[bouche]
        d.ellipse([s(180 - wv), s(218 + oy), s(180 + wv), s(218 + oy + h)], fill=(120, 30, 50), outline=NOIR,
                  width=s(3))
        if bouche >= 2:
            d.ellipse([s(180 - wv * 0.6), s(218 + oy + h * 0.5), s(180 + wv * 0.6), s(218 + oy + h - 2)],
                      fill=(255, 120, 140))
    return im.resize((PW, PH), Image.LANCZOS)


ECHELLE_BANDE = 0.78


@lru_cache(maxsize=64)
def pose_bande(bouche=0, cligne=False, bras=0, oreille=0):
    """Pose réduite pour la bande du bas (oreilles visibles, nœud au-dessus du bureau)."""
    p = pose(bouche, cligne, bras, oreille)
    return p.resize((int(PW * ECHELLE_BANDE), int(PH * ECHELLE_BANDE)), Image.LANCZOS)


def kororo(t, niveau_bouche):
    """Pose et décalages pour l'instant t (s) : clignement toutes les 3 s,
    oreilles, balancement, bras qui bouge doucement."""
    cligne = (t % 3.0) < 0.12
    oreille = int((t * 1.3) % 2 < 0.25)
    bras = 0 if math.sin(t * 1.7) > -0.3 else 1
    im = pose_bande(int(niveau_bouche), cligne, bras, oreille)
    dx = int(round(5 * math.sin(t * 2 * math.pi / 2.6)))
    dy = int(round(2 * math.sin(t * 2 * math.pi / 1.9)))
    return im, dx, dy


@lru_cache(maxsize=4)
def bande(edition_label, date_label):
    """Bande du bas 1080 x 420 : fond bleu nuit + halo, textes à droite, et
    calque du bureau (à poser par-dessus le lapin). Renvoie (fond, bureau)."""
    W, H = 1080, 420
    fond = Image.new("RGBA", (W, H), BLEU_NUIT + (255,))
    halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(halo).ellipse([30, 30, 450, 470], fill=BLEU_HALO + (210,))
    fond.alpha_composite(halo.filter(ImageFilter.GaussianBlur(45)))
    d = ImageDraw.Draw(fond)
    d.line([0, 0, W, 0], fill=JAUNE, width=5)
    f1 = font(52, True)
    tw = d.textlength("ACTU POLITIQUE", font=f1)
    d.text((1040 - tw, 120), "ACTU POLITIQUE", font=f1, fill=BLANC)
    f2 = font(42)
    lab = f"{date_label} · {edition_label}"
    tw = d.textlength(lab, font=f2)
    d.text((1040 - tw, 195), lab, font=f2, fill=JAUNE)
    bureau = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bureau)
    bd.rounded_rectangle([20, H - 90, 520, H + 20], radius=14, fill=BLANC, outline=JAUNE, width=7)
    bd.rounded_rectangle([110, H - 74, 430, H - 14], radius=10, fill=BLEU_NUIT, outline=NOIR, width=3)
    f3 = font(44, True)
    tw = bd.textlength("KORORO", font=f3)
    bd.text((270 - tw / 2, H - 78), "KORORO", font=f3, fill=JAUNE)
    return fond, bureau


def composer_bande(edition_label, date_label, t, niveau_bouche):
    fond, bureau = bande(edition_label, date_label)
    im = fond.copy()
    k, dx, dy = kororo(t, niveau_bouche)
    im.alpha_composite(k, (125 + dx, 6 + dy))
    im.alpha_composite(bureau)
    return im


def fond_apercu():
    """Fond de l'image d'aperçu 1080x1920 : bleu nuit, halo en bas, liseré jaune."""
    W, H = 1080, 1920
    im = Image.new("RGBA", (W, H), BLEU_NUIT + (255,))
    halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(halo).ellipse([140, 1250, 940, 2200], fill=BLEU_HALO + (220,))
    im.alpha_composite(halo.filter(ImageFilter.GaussianBlur(80)))
    ImageDraw.Draw(im).rectangle([0, 0, W, 14], fill=JAUNE)
    return im


def kororo_grand(largeur=560):
    """Kororo bras levé, bouche ouverte, à la largeur voulue (pour l'aperçu)."""
    k = pose(3, False, 0, 0)
    h = int(k.height * largeur / k.width)
    return k.resize((largeur, h), Image.LANCZOS)
