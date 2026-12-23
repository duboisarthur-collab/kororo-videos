"""Bibliothèque de symboles Pillow (style plat, contours noirs, couleurs vives).
symbole(nom, taille, **options) -> image RGBA carrée, mise en cache.
Liste : NOMS. Les dessins se font sur une grille 100x100 agrandie à 2x puis réduite."""
import math
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
N = (25, 25, 30)
W_ = (255, 255, 255)
C = dict(rouge=(235, 72, 72), orange=(255, 138, 31), jaune=(255, 205, 60), vert=(90, 185, 95),
         bleu=(70, 140, 235), ciel=(140, 200, 245), violet=(150, 100, 220), rose=(255, 140, 180),
         gris=(170, 175, 185), brun=(170, 115, 70), beige=(240, 220, 180), creme=(252, 244, 225),
         turquoise=(60, 200, 190), fluo=(120, 255, 140))


class _D:
    def __init__(self, taille):
        self.k = taille * 2 / 100
        self.im = Image.new("RGBA", (taille * 2, taille * 2), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)
        self.lw = max(2, int(3.2 * self.k))

    def p(self, *xy):
        return [v * self.k for v in xy]

    def ell(self, x0, y0, x1, y1, f, o=True, w=None):
        self.d.ellipse(self.p(x0, y0, x1, y1), fill=f, outline=N if o else None, width=w or self.lw)

    def rect(self, x0, y0, x1, y1, f, r=4, o=True):
        self.d.rounded_rectangle(self.p(x0, y0, x1, y1), radius=r * self.k, fill=f, outline=N if o else None,
                                 width=self.lw)

    def poly(self, pts, f, o=True):
        q = [(x * self.k, y * self.k) for x, y in pts]
        self.d.polygon(q, fill=f)
        if o:
            self.d.line(q + [q[0]], fill=N, width=self.lw, joint="curve")

    def line(self, pts, col=N, w=3.2):
        self.d.line([(x * self.k, y * self.k) for x, y in pts], fill=col, width=max(1, int(w * self.k)), joint="curve")

    def arc(self, box, a0, a1, col=N, w=3.2):
        self.d.arc(self.p(*box), a0, a1, fill=col, width=max(1, int(w * self.k)))

    def text(self, x, y, t, size, col=N):
        f = ImageFont.truetype(FONT, int(size * self.k))
        tw = self.d.textlength(t, font=f)
        self.d.text((x * self.k - tw / 2, y * self.k - size * self.k * 0.62), t, font=f, fill=col)

    def fin(self, taille):
        return self.im.resize((taille, taille), Image.LANCZOS)


def _parchemin(D, o):
    D.rect(18, 15, 82, 85, C["beige"], 3)
    D.ell(10, 8, 26, 24, C["beige"]); D.ell(74, 76, 90, 92, C["beige"])
    for y in (32, 44, 56, 68):
        D.line([(28, y), (72, y)], (150, 120, 80), 2.5)


def _livre(D, o):
    D.rect(12, 20, 50, 82, C["bleu"], 3); D.rect(50, 20, 88, 82, C["bleu"], 3)
    D.rect(17, 25, 49, 77, C["creme"], 2, False); D.rect(51, 25, 83, 77, C["creme"], 2, False)
    for y in (36, 46, 56, 66):
        D.line([(22, y), (44, y)], C["gris"], 2); D.line([(56, y), (78, y)], C["gris"], 2)


def _plume(D, o):
    D.poly([(78, 10), (90, 18), (35, 78), (25, 80), (28, 70)], C["creme"])
    D.line([(85, 15), (20, 88)], N, 3)


def _calendrier(D, o):
    D.rect(10, 16, 90, 90, W_, 6)
    D.rect(10, 16, 90, 38, C["rouge"], 6)
    D.line([(30, 8), (30, 24)], N, 5); D.line([(70, 8), (70, 24)], N, 5)
    jour, mois = o.get("jour"), o.get("mois")
    if jour:
        D.text(50, 29, mois or "", 13, W_)
        D.text(50, 66, str(jour), 36, N)
    else:
        for i in range(3):
            for j in range(4):
                D.rect(18 + j * 17, 45 + i * 14, 28 + j * 17, 54 + i * 14, C["gris"], 1, False)


def _horloge(D, o):
    """Options : h, m (heure affichée par les aiguilles ; 4h par défaut)."""
    D.ell(8, 8, 92, 92, W_)
    m = o.get("m", 0); h = o.get("h", 4)
    a, b = math.radians(h % 12 * 30 + m / 2), math.radians(m * 6)
    D.line([(50, 50), (50 + 28 * math.sin(b), 50 - 28 * math.cos(b))], N, 5)
    D.line([(50, 50), (50 + 20 * math.sin(a), 50 - 20 * math.cos(a))], N, 5)
    D.ell(45, 45, 55, 55, N)


def _sablier(D, o):
    D.rect(20, 8, 80, 18, C["brun"], 3); D.rect(20, 82, 80, 92, C["brun"], 3)
    D.poly([(26, 18), (74, 18), (54, 50), (74, 82), (26, 82), (46, 50)], C["ciel"])
    D.poly([(36, 74), (64, 74), (68, 80), (32, 80)], C["jaune"], False)


def _frise(D, o):
    D.line([(8, 50), (92, 50)], N, 6)
    for x, c in ((20, "bleu"), (50, "orange"), (80, "vert")):
        D.ell(x - 9, 41, x + 9, 59, C[c])


def _globe(D, o):
    D.ell(10, 10, 90, 90, C["bleu"])
    D.poly([(30, 25), (48, 22), (52, 40), (38, 52), (26, 42)], C["vert"])
    D.poly([(58, 50), (76, 46), (80, 66), (62, 78), (55, 64)], C["vert"])
    D.arc((10, 30, 90, 70), 0, 360, (255, 255, 255, 120), 1.5)


def _carte_monde(D, o):
    D.rect(5, 18, 95, 82, C["ciel"], 4)
    for pts in ([(15, 30), (35, 26), (38, 45), (25, 55), (14, 42)], [(28, 58), (38, 58), (36, 76), (30, 76)],
                [(46, 28), (62, 26), (60, 42), (48, 44)], [(48, 46), (60, 46), (58, 68), (50, 66)],
                [(64, 28), (88, 30), (86, 48), (66, 46)], [(76, 60), (88, 60), (86, 72), (76, 70)]):
        D.poly(pts, C["vert"])


def _carte_france(D, o):
    D.poly([(42, 8), (58, 14), (78, 22), (84, 34), (76, 50), (80, 70), (70, 84), (52, 90), (40, 84), (22, 80),
            (26, 60), (18, 44), (10, 36), (24, 28), (36, 24)], C["bleu"])


def _bateau(D, o):
    D.poly([(10, 62), (90, 62), (78, 84), (22, 84)], C["brun"])
    D.line([(50, 62), (50, 12)], N, 4)
    D.poly([(52, 14), (82, 54), (52, 54)], W_); D.poly([(48, 20), (22, 54), (48, 54)], W_)


def _train(D, o):
    D.rect(12, 30, 80, 78, C["rouge"], 6); D.rect(20, 38, 44, 56, C["ciel"], 3)
    D.rect(52, 38, 72, 56, C["ciel"], 3); D.rect(70, 18, 82, 32, N, 2)
    D.ell(18, 72, 36, 90, N); D.ell(56, 72, 74, 90, N)


def _avion(D, o):
    D.poly([(10, 50), (80, 42), (92, 50), (80, 58)], W_)
    D.poly([(44, 46), (30, 18), (40, 18), (60, 46)], C["bleu"])
    D.poly([(44, 54), (30, 82), (40, 82), (60, 54)], C["bleu"])
    D.poly([(14, 50), (10, 34), (20, 36), (26, 48)], C["bleu"])


def _fusee(D, o):
    D.poly([(50, 6), (66, 30), (66, 70), (34, 70), (34, 30)], W_)
    D.ell(42, 30, 58, 46, C["ciel"])
    D.poly([(34, 52), (20, 76), (34, 70)], C["rouge"]); D.poly([(66, 52), (80, 76), (66, 70)], C["rouge"])
    D.poly([(40, 72), (60, 72), (50, 94)], C["orange"])


def _planete(D, o):
    D.ell(24, 24, 76, 76, C["orange"])
    D.arc((6, 40, 94, 62), 160, 380, N, 4)


def _etoile(D, o):
    pts = []
    for i in range(10):
        r = 44 if i % 2 == 0 else 19
        a = -math.pi / 2 + i * math.pi / 5
        pts.append((50 + r * math.cos(a), 52 + r * math.sin(a)))
    D.poly(pts, o.get("couleur", C["jaune"]))


def _loupe(D, o):
    D.line([(60, 60), (88, 88)], N, 12); D.line([(62, 62), (86, 86)], C["brun"], 7)
    D.ell(10, 10, 68, 68, C["ciel"]); D.ell(20, 20, 40, 34, (255, 255, 255, 180), False)


def _ampoule(D, o):
    D.ell(20, 8, 80, 66, C["jaune"]); D.rect(36, 62, 64, 84, C["gris"], 3)
    D.line([(40, 70), (60, 70)], N, 2); D.line([(40, 77), (60, 77)], N, 2)
    D.line([(44, 50), (50, 36), (56, 50)], C["orange"], 3)


def _engrenage(D, o):
    pts = []
    for i in range(16):
        r = 44 if i % 2 == 0 else 34
        a = i * math.pi / 8
        pts.append((50 + r * math.cos(a), 50 + r * math.sin(a)))
    D.poly(pts, C["gris"]); D.ell(38, 38, 62, 62, W_)


def _microscope(D, o):
    D.rect(18, 82, 82, 92, C["gris"], 3)
    D.rect(30, 66, 70, 74, C["gris"], 2)
    D.line([(64, 84), (64, 40), (50, 26)], N, 8)
    D.poly([(30, 10), (44, 4), (62, 46), (48, 52)], W_)
    D.rect(42, 52, 54, 62, C["bleu"], 2)


def _fiole(D, o):
    D.poly([(40, 8), (60, 8), (60, 36), (84, 86), (16, 86), (40, 36)], W_)
    D.poly([(28, 60), (72, 60), (84, 86), (16, 86)], o.get("couleur", C["fluo"]), False)
    D.line([(40, 8), (40, 36), (16, 86), (84, 86), (60, 36), (60, 8)], N, 3.2)
    D.rect(36, 4, 64, 12, C["brun"], 2)
    D.ell(38, 68, 46, 76, W_, False); D.ell(54, 72, 60, 78, W_, False)


def _adn(D, o):
    for i in range(9):
        y = 8 + i * 10.5
        x1 = 50 + 26 * math.sin(i * 0.8); x2 = 50 - 26 * math.sin(i * 0.8)
        D.line([(x1, y), (x2, y)], C["gris"], 3)
        D.ell(x1 - 6, y - 6, x1 + 6, y + 6, C["bleu"]); D.ell(x2 - 6, y - 6, x2 + 6, y + 6, C["rouge"])


def _coupe(D, o):
    D.poly([(22, 10), (78, 10), (70, 44), (50, 56), (30, 44)], C["jaune"])
    D.rect(44, 56, 56, 74, C["jaune"], 2); D.rect(28, 74, 72, 88, C["brun"], 3)
    D.arc((6, 14, 30, 40), 90, 270, N, 4); D.arc((70, 14, 94, 40), 270, 450, N, 4)


def _medaille(D, o):
    D.poly([(30, 4), (46, 4), (54, 40), (40, 40)], C["bleu"]); D.poly([(70, 4), (54, 4), (46, 40), (60, 40)], C["rouge"])
    D.ell(22, 36, 78, 92, C["jaune"]); D.text(50, 66, "1", 30)


def _chrono(D, o):
    D.rect(42, 4, 58, 14, C["gris"], 2); D.ell(12, 14, 88, 90, W_)
    D.line([(50, 52), (50, 26)], C["rouge"], 5); D.ell(46, 48, 54, 56, N)


def _appareil(D, o):
    D.rect(8, 26, 92, 84, C["gris"], 8); D.rect(30, 16, 54, 28, C["gris"], 3)
    D.ell(32, 36, 72, 76, N); D.ell(40, 44, 64, 68, C["bleu"])


def _note(D, o):
    D.ell(14, 66, 40, 88, N); D.ell(58, 58, 84, 80, N)
    D.line([(38, 76), (38, 18), (82, 10), (82, 68)], N, 6)


def _colonnes(D, o):
    D.poly([(8, 30), (50, 8), (92, 30)], W_); D.rect(10, 30, 90, 38, W_, 1)
    for x in (18, 38, 58, 76):
        D.rect(x, 40, x + 8, 80, W_, 1)
    D.rect(6, 80, 94, 90, W_, 1)


def _immeubles(D, o):
    D.rect(8, 30, 40, 92, C["bleu"], 2); D.rect(42, 10, 70, 92, C["gris"], 2); D.rect(72, 44, 94, 92, C["violet"], 2)
    for y in range(20, 88, 12):
        D.rect(48, y, 54, y + 6, C["jaune"], 1, False); D.rect(58, y, 64, y + 6, C["jaune"], 1, False)


def _maison(D, o):
    D.poly([(8, 46), (50, 10), (92, 46)], C["rouge"]); D.rect(18, 44, 82, 90, C["creme"], 2)
    D.rect(42, 62, 58, 90, C["brun"], 2); D.rect(24, 54, 36, 66, C["ciel"], 2)


def _usine(D, o):
    D.poly([(8, 90), (8, 50), (32, 36), (32, 50), (56, 36), (56, 50), (92, 30), (92, 90)], C["gris"])
    D.rect(70, 8, 82, 40, C["rouge"], 2)


def _arbre(D, o):
    D.rect(42, 56, 58, 92, C["brun"], 3); D.ell(14, 8, 86, 70, C["vert"])


def _goutte(D, o):
    D.poly([(50, 6), (76, 52), (70, 80), (50, 92), (30, 80), (24, 52)], C["bleu"])


def _thermo(D, o):
    D.rect(40, 8, 60, 70, W_, 10); D.ell(30, 62, 70, 94, C["rouge"]); D.rect(46, 30, 54, 70, C["rouge"], 3, False)


def _journal(D, o):
    D.rect(10, 12, 90, 88, W_, 3)
    D.rect(16, 18, 84, 32, N, 2, False)
    D.text(50, 26, o.get("titre", "")[:10], 10, W_)
    D.rect(16, 38, 46, 64, C["gris"], 2, False)
    for y in (40, 48, 56, 64, 72, 80):
        D.line([(52, y), (84, y)], C["gris"], 2.5)
    for y in (72, 80):
        D.line([(16, y), (46, y)], C["gris"], 2.5)


def _fleche(D, o):
    D.poly([(6, 40), (60, 40), (60, 24), (94, 50), (60, 76), (60, 60), (6, 60)], o.get("couleur", C["orange"]))


def _bulle(D, o):
    D.ell(6, 10, 94, 76, W_); D.poly([(26, 66), (18, 94), (46, 72)], W_)
    D.ell(10, 14, 90, 72, W_, False)


def _carte_texte(D, o):
    D.rect(6, 20, 94, 80, W_, 8)


def _silhouette(D, o):
    col = o.get("couleur", C["gris"])
    D.ell(34, 6, 66, 38, col); D.poly([(20, 94), (24, 52), (36, 42), (64, 42), (76, 52), (80, 94)], col)


def _coche(D, o):
    D.ell(6, 6, 94, 94, C["vert"]); D.line([(28, 52), (44, 68), (74, 34)], W_, 10)


def _cerveau(D, o):
    D.ell(10, 16, 58, 80, C["rose"]); D.ell(42, 16, 90, 80, C["rose"])
    D.ell(20, 10, 80, 50, C["rose"]); D.ell(14, 40, 86, 86, C["rose"])
    D.ell(16, 18, 84, 82, C["rose"], False)
    D.line([(50, 16), (50, 82)], (200, 90, 130), 3)
    for pts in ([(24, 34), (34, 30), (40, 40)], [(60, 30), (70, 36), (74, 28)], [(22, 60), (32, 54), (40, 64)],
                [(60, 58), (68, 66), (78, 58)], [(30, 46), (42, 48)], [(58, 46), (72, 46)]):
        D.line(pts, (200, 90, 130), 3)


def _calmar(D, o):
    col = o.get("couleur", (255, 150, 130))
    fonce = tuple(max(0, c - 60) for c in col)
    # tentacules ondulés
    for i, x in enumerate((30, 38, 46, 54, 62, 70)):
        pts = [(x + 5 * math.sin(i + y / 6), y) for y in range(58, 97, 3)]
        D.line(pts, N, 8)
        D.line(pts, col, 4.5)
    # manteau pointu avec nageoires en haut
    D.poly([(50, 2), (66, 20), (34, 20)], fonce)
    D.poly([(34, 14), (14, 30), (36, 30)], col); D.poly([(66, 14), (86, 30), (64, 30)], col)
    D.poly([(50, 4), (70, 28), (68, 54), (60, 64), (40, 64), (32, 54), (30, 28)], col)
    D.ell(34, 38, 48, 52, W_); D.ell(52, 38, 66, 52, W_)
    D.ell(38, 42, 46, 50, N, False); D.ell(56, 42, 64, 50, N, False)
    D.ell(42, 18, 47, 23, (255, 210, 200), False); D.ell(53, 24, 57, 28, (255, 210, 200), False)


def _cellule(D, o):
    col = o.get("couleur", C["fluo"])
    D.ell(10, 10, 90, 90, col); D.ell(34, 34, 62, 62, (40, 140, 70))
    D.ell(20, 20, 34, 32, (255, 255, 255, 160), False)


def _oeil(D, o):
    D.poly([(4, 50), (28, 26), (50, 20), (72, 26), (96, 50), (72, 74), (50, 80), (28, 74)], W_)
    D.ell(32, 32, 68, 68, C["bleu"]); D.ell(42, 42, 58, 58, N); D.ell(44, 40, 50, 46, W_, False)


def _fontaine(D, o):
    col = o.get("couleur", C["fluo"])
    D.rect(18, 70, 82, 90, C["gris"], 4)
    D.line([(50, 72), (50, 28)], col, 8)
    D.arc((18, 18, 50, 90), 200, 330, col, 7); D.arc((50, 18, 82, 90), 210, 340, col, 7)
    for x, y in ((24, 40), (76, 44), (50, 18), (34, 26), (66, 26)):
        D.ell(x - 5, y - 5, x + 5, y + 5, col)


def _oeuf(D, o):
    D.ell(22, 8, 78, 92, C["creme"])
    D.line([(24, 52), (34, 44), (42, 54), (52, 44), (62, 54), (70, 44), (77, 50)], N, 3)


def _bambou(D, o):
    D.rect(40, 4, 60, 96, C["vert"], 8)
    for y in (30, 62):
        D.line([(38, y), (62, y)], (50, 110, 50), 4)
    D.poly([(60, 22), (92, 6), (66, 32)], C["vert"])


def _croix_soin(D, o):
    D.poly([(36, 8), (64, 8), (64, 36), (92, 36), (92, 64), (64, 64), (64, 92), (36, 92), (36, 64), (8, 64),
            (8, 36), (36, 36)], o.get("couleur", C["rouge"]))


def _chercheur(D, o):
    D.ell(34, 6, 66, 38, C["gris"]); D.poly([(20, 94), (24, 52), (36, 42), (64, 42), (76, 52), (80, 94)], W_)
    D.line([(50, 44), (50, 94)], C["gris"], 2); D.ell(36, 16, 48, 26, W_); D.ell(52, 16, 64, 26, W_)
    D.line([(48, 21), (52, 21)], N, 2)


def _point_interro(D, o):
    D.ell(8, 8, 92, 92, o.get("couleur", C["violet"])); D.text(50, 56, "?", 62, W_)


def _recette(D, o):
    D.rect(14, 8, 86, 92, C["creme"], 4)
    D.text(50, 26, "RECETTE", 12)
    for y in (42, 54, 66, 78):
        D.ell(22, y - 4, 30, y + 4, C["orange"], False); D.line([(36, y), (78, y)], C["gris"], 3)


# ---------- symboles politiques (Kororo) ----------
def _hemicycle(D, o):
    """Hémicycle de points. Options : rouges=n (points colorés en rouge doux)."""
    import math as m
    k = 0
    n_col = o.get("colores", 0); col = o.get("couleur", C["orange"])
    for r, nb in ((44, 15), (34, 11), (24, 7)):
        for i in range(nb):
            a = m.pi * (i / (nb - 1))
            x = 50 - r * m.cos(a); y = 78 - r * m.sin(a)
            f = col if k < n_col else C["bleu"]
            D.ell(x - 3.6, y - 3.6, x + 3.6, y + 3.6, f, True, 1)
            k += 1
    D.rect(40, 78, 60, 88, C["brun"], 2)


def _urne(D, o):
    D.rect(16, 38, 84, 92, C["ciel"], 4); D.rect(30, 32, 70, 40, N, 2, False)
    D.poly([(38, 8), (62, 8), (64, 36), (36, 36)], W_)
    D.line([(43, 18), (57, 18)], C["gris"], 2); D.line([(43, 26), (57, 26)], C["gris"], 2)


def _bulletin(D, o):
    D.rect(18, 8, 82, 92, W_, 3)
    for y in (24, 36, 48, 60):
        D.line([(28, y), (72, y)], C["gris"], 3)
    D.ell(30, 68, 46, 84, W_); D.line([(32, 76), (38, 82), (48, 66)], C["vert"], 4)


def _balance(D, o):
    D.rect(46, 14, 54, 84, C["jaune"], 2); D.rect(28, 84, 72, 92, C["jaune"], 2)
    D.line([(14, 24), (86, 24)], N, 5)
    for x in (22, 78):
        D.line([(x, 24), (x - 12, 56)], N, 2); D.line([(x, 24), (x + 12, 56)], N, 2)
        D.poly([(x - 16, 56), (x + 16, 56), (x + 10, 66), (x - 10, 66)], C["jaune"])
    D.ell(44, 8, 56, 20, C["jaune"])


def _pieces(D, o):
    for i, y in enumerate((74, 62, 50, 38)):
        D.ell(14, y - 10, 58, y + 10, C["jaune"])
    D.text(36, 38, "€", 18)
    D.rect(54, 30, 92, 70, C["vert"], 4); D.ell(66, 42, 80, 58, (60, 150, 70)); D.text(73, 51, "€", 13, W_)


def _billet(D, o):
    D.rect(6, 26, 94, 74, C["vert"], 5); D.rect(12, 32, 88, 68, (110, 200, 115), 3, False)
    D.ell(36, 34, 64, 66, (60, 150, 70)); D.text(50, 51, "€", 22, W_)


def _cadenas(D, o):
    D.arc((26, 8, 74, 60), 180, 360, N, 9); D.arc((26, 8, 74, 60), 180, 360, C["gris"], 5)
    D.rect(16, 40, 84, 92, C["jaune"], 6); D.ell(44, 56, 56, 68, N); D.rect(47, 64, 53, 80, N, 1)


def _document_tampon(D, o):
    D.rect(14, 6, 76, 90, W_, 3)
    for y in (20, 30, 40, 50):
        D.line([(22, y), (68, y)], C["gris"], 3)
    D.ell(46, 54, 92, 96, None, False)
    D.d.ellipse(D.p(50, 58, 90, 94), outline=C["rouge"], width=int(4 * D.k))
    D.text(70, 76, o.get("texte", "OK")[:6], 11, C["rouge"])


def _megaphone(D, o):
    D.poly([(14, 40), (40, 40), (84, 14), (84, 86), (40, 60), (14, 60)], C["orange"])
    D.rect(24, 58, 38, 80, C["gris"], 3)
    D.arc((80, 30, 98, 70), 300, 60, N, 3)


def _pancarte(D, o):
    D.rect(46, 50, 54, 96, C["brun"], 2); D.rect(8, 10, 92, 58, W_, 4)
    D.text(50, 34, o.get("texte", "")[:8], 15)


def _constitution(D, o):
    D.rect(16, 8, 84, 92, (40, 70, 150), 4); D.rect(22, 14, 78, 86, (55, 90, 175), 3, False)
    D.text(50, 40, "CONSTI", 12, W_); D.text(50, 54, "TUTION", 12, W_)
    D.line([(30, 70), (70, 70)], C["jaune"], 3)


def _micro(D, o):
    D.rect(36, 6, 64, 56, C["gris"], 14); D.arc((26, 30, 74, 70), 0, 180, N, 4)
    D.line([(50, 70), (50, 86)], N, 5); D.line([(34, 88), (66, 88)], N, 6)
    for y in (18, 28, 38):
        D.line([(40, y), (60, y)], (120, 125, 135), 2)


def _gerbe(D, o):
    """Gerbe de fleurs (hommage)."""
    for x0, x1 in ((50, 30), (50, 50), (50, 70)):
        D.line([(50, 90), (x1, 36)], (60, 140, 70), 4)
    for x, y, c in ((30, 30, C["rouge"]), (50, 22, W_), (70, 30, C["bleu"]), (40, 44, C["jaune"]), (60, 44, C["rose"])):
        D.ell(x - 11, y - 11, x + 11, y + 11, c)
        D.ell(x - 4, y - 4, x + 4, y + 4, C["jaune"] if c != C["jaune"] else C["orange"], False)
    D.poly([(38, 66), (62, 66), (56, 80), (44, 80)], C["violet"])


def _bougie(D, o):
    D.rect(36, 40, 64, 92, C["creme"], 3)
    D.poly([(50, 10), (60, 28), (50, 38), (40, 28)], C["orange"]); D.ell(46, 22, 54, 34, C["jaune"], False)
    D.line([(50, 34), (50, 40)], N, 2)


def _drapeau(D, o):
    """Drapeau français (neutre, symbole de l'État)."""
    D.rect(16, 6, 20, 96, C["gris"], 1)
    D.rect(20, 10, 44, 50, (40, 70, 160), 1); D.rect(44, 10, 68, 50, W_, 1); D.rect(68, 10, 92, 50, (225, 60, 60), 1)


def _porte(D, o):
    D.rect(22, 8, 78, 92, C["brun"], 4); D.rect(30, 16, 70, 50, (150, 100, 60), 3, False)
    D.rect(30, 56, 70, 86, (150, 100, 60), 3, False); D.ell(64, 50, 72, 58, C["jaune"])


def _retraite(D, o):
    """Silhouette neutre avec canne (retraité)."""
    col = o.get("couleur", C["gris"])
    D.ell(30, 6, 62, 38, col); D.poly([(16, 94), (20, 52), (32, 42), (60, 42), (72, 52), (74, 94)], col)
    D.line([(80, 54), (84, 94)], C["brun"], 5); D.arc((72, 44, 88, 62), 180, 360, C["brun"], 5)


def _graphique_baisse(D, o):
    D.line([(10, 8), (10, 90), (92, 90)], N, 4)
    for i, h in enumerate((60, 48, 38, 24)):
        D.rect(18 + i * 18, 88 - h, 30 + i * 18, 88, C["bleu"], 2)
    D.line([(20, 22), (80, 62)], C["rouge"], 5); D.poly([(84, 66), (70, 64), (80, 54)], C["rouge"])


def _carte_presse(D, o):
    D.rect(10, 20, 90, 82, W_, 6); D.rect(10, 20, 90, 36, C["bleu"], 6)
    D.text(50, 29, "PRESSE", 11, W_); D.ell(18, 44, 40, 70, C["gris"], False)
    for y in (48, 58, 68):
        D.line([(48, y), (82, y)], C["gris"], 3)


def _bouclier(D, o):
    """Bouclier avec un enfant (protection)."""
    D.poly([(50, 4), (88, 18), (84, 60), (50, 96), (16, 60), (12, 18)], C["bleu"])
    D.ell(38, 22, 62, 46, W_); D.poly([(30, 76), (34, 54), (42, 48), (58, 48), (66, 54), (70, 76)], W_)


def _croix(D, o):
    """Croix rouge (refus, désaccord, pas de vote)."""
    for a, b in (((18, 18), (82, 82)), ((82, 18), (18, 82))):
        D.line([a, b], N, 24)
    for a, b in (((20, 20), (80, 80)), ((80, 20), (20, 80))):
        D.line([a, b], C["rouge"], 16)


def _graphique_hausse(D, o):
    D.line([(10, 8), (10, 90), (92, 90)], N, 4)
    for i, h in enumerate((24, 36, 48, 60)):
        D.rect(18 + i * 18, 88 - h, 30 + i * 18, 88, C["orange"], 2)
    D.line([(20, 52), (76, 14)], C["rouge"], 5); D.poly([(84, 8), (70, 11), (78, 22)], C["rouge"])


def _clap(D, o):
    """Clap de cinéma."""
    D.rect(10, 40, 90, 90, (45, 45, 60), 4)
    D.poly([(10, 24), (86, 8), (89, 22), (13, 38)], W_)
    for x in (22, 42, 62):
        D.poly([(x, 22 - (x - 10) * 0.21), (x + 9, 20 - (x - 10) * 0.21), (x + 14, 34 - (x - 10) * 0.21), (x + 5, 36 - (x - 10) * 0.21)], N, False)
    D.line([(18, 58), (82, 58)], W_, 2); D.line([(18, 74), (82, 74)], W_, 2); D.line([(46, 58), (46, 90)], W_, 2)


def _ticket(D, o):
    """Place de cinéma."""
    D.rect(6, 28, 94, 72, C["orange"], 5)
    D.line([(68, 32), (68, 68)], W_, 2); D.text(38, 51, o.get("texte", "CINÉ")[:8], 16, W_)
    D.ell(0, 42, 14, 58, W_); D.ell(86, 42, 100, 58, W_)


def _marteau(D, o):
    D.poly([(46, 34), (56, 34), (58, 94), (44, 94)], C["brun"])
    D.rect(22, 12, 72, 36, C["gris"], 3); D.poly([(72, 14), (90, 22), (72, 32)], C["gris"])


def _carotte(D, o):
    D.poly([(46, 30), (30, 6), (46, 14), (50, 2), (56, 14), (72, 6), (56, 30)], C["vert"])
    D.poly([(30, 34), (42, 27), (60, 27), (70, 34), (52, 97)], C["orange"])
    D.line([(36, 46), (50, 46)], (190, 90, 10), 3); D.line([(50, 62), (60, 62)], (190, 90, 10), 3)


def _tasse(D, o):
    """Tasse de café fumante."""
    D.line([(38, 8), (34, 18), (40, 28)], C["gris"], 4); D.line([(56, 8), (52, 18), (58, 28)], C["gris"], 4)
    D.arc((66, 44, 92, 70), 270, 90, N, 7)
    D.arc((66, 44, 92, 70), 270, 90, o.get("couleur", C["rouge"]), 4)
    D.poly([(16, 36), (78, 36), (72, 86), (22, 86)], o.get("couleur", C["rouge"]))
    D.rect(8, 86, 86, 94, W_, 4)


def _telephone(D, o):
    """Smartphone avec écran (appli de réseau social générique)."""
    D.rect(26, 4, 74, 96, (45, 45, 60), 9)
    D.rect(31, 12, 69, 84, o.get("couleur", C["ciel"]), 3, False)
    for y in (20, 40, 60):
        D.rect(35, y, 65, y + 15, W_, 2, False); D.ell(37, y + 3, 46, y + 12, C["rose"], False)
    D.ell(45, 87, 55, 93, C["gris"], False)


def _voiture(D, o):
    """Voiture vue de côté."""
    col = o.get("couleur", C["bleu"])
    D.poly([(8, 66), (12, 50), (30, 46), (40, 30), (70, 30), (82, 46), (92, 50), (94, 66)], col)
    D.poly([(44, 35), (66, 35), (74, 46), (38, 46)], C["ciel"])
    D.line([(56, 35), (56, 46)], N, 3)
    D.ell(18, 58, 38, 78, (45, 45, 60)); D.ell(64, 58, 84, 78, (45, 45, 60))
    D.ell(24, 64, 32, 72, C["gris"], False); D.ell(70, 64, 78, 72, C["gris"], False)


def _peage(D, o):
    """Barrière de péage : cabine et barre rayée."""
    D.rect(6, 30, 34, 92, C["creme"], 3); D.rect(10, 38, 30, 56, C["ciel"], 2)
    D.rect(2, 22, 38, 32, C["orange"], 2)
    D.rect(34, 52, 96, 62, W_, 2)
    for x in (42, 58, 74, 88):
        D.rect(x, 53, x + 7, 61, C["rouge"], 0, False)
    D.rect(30, 48, 40, 92, C["gris"], 2)


def _panneau_autoroute(D, o):
    """Panneau bleu générique avec une route en perspective."""
    D.rect(8, 8, 92, 78, C["bleu"], 8)
    D.poly([(30, 70), (44, 22), (56, 22), (70, 70)], W_)
    D.line([(50, 28), (50, 36)], C["bleu"], 3); D.line([(50, 44), (50, 54)], C["bleu"], 3); D.line([(50, 60), (50, 68)], C["bleu"], 3)
    D.rect(46, 78, 54, 96, C["gris"], 1)


def _radiateur(D, o):
    """Radiateur avec flocon : logement mal isolé."""
    D.rect(10, 40, 90, 90, C["creme"], 6)
    for x in (22, 38, 54, 70):
        D.rect(x, 46, x + 10, 84, W_, 3)
    c = C["ciel"]
    for a in (0, 60, 120):
        r = math.radians(a)
        D.line([(50 - 22 * math.cos(r), 20 - 16 * math.sin(r)), (50 + 22 * math.cos(r), 20 + 16 * math.sin(r))], c, 5)


def _panneau_solaire(D, o):
    """Panneau solaire incliné sur pied, cellules bleues."""
    D.poly([(14, 30), (86, 30), (94, 70), (6, 70)], (40, 70, 140))
    for i in range(1, 4):
        x0 = 14 + i * 18; x1 = 6 + i * 22
        D.line([(x0, 30), (x1, 70)], C["ciel"], 2.2)
    D.line([(10, 50), (90, 50)], C["ciel"], 2.2)
    D.rect(46, 70, 54, 90, C["gris"], 1); D.rect(32, 88, 68, 95, C["gris"], 2)


def _soleil(D, o):
    """Soleil simple à rayons."""
    for a in range(0, 360, 45):
        r = math.radians(a)
        D.line([(50 + 30 * math.cos(r), 50 + 30 * math.sin(r)), (50 + 45 * math.cos(r), 50 + 45 * math.sin(r))], C["orange"], 6)
    D.ell(24, 24, 76, 76, C["jaune"])


def _gelule(D, o):
    """Gélule de médicament (deux couleurs), en biais."""
    import math as m
    a = m.radians(-35)
    def pt(x, y):
        return (50 + x * m.cos(a) - y * m.sin(a), 50 + x * m.sin(a) + y * m.cos(a))
    for x0, x1, col in ((-25, 0, o.get("couleur", C["rouge"])), (0, 25, W_)):
        pts = [pt(x0, -15), pt(x1, -15), pt(x1, 15), pt(x0, 15)]
        D.poly(pts, col, False)
    for cx, col in ((-25, o.get("couleur", C["rouge"])), (25, W_)):
        c = pt(cx, 0)
        D.ell(c[0] - 15, c[1] - 15, c[0] + 15, c[1] + 15, col, False)
    q = [pt(-25, -15), pt(25, -15)]; D.line(q, N, 3.2)
    q = [pt(-25, 15), pt(25, 15)]; D.line(q, N, 3.2)
    for cx, a0 in ((-25, 90), (25, -90)):
        c = pt(cx, 0)
        D.arc((c[0] - 15, c[1] - 15, c[0] + 15, c[1] + 15), a0 - 35, a0 + 180 - 35, N, 3.2)
    D.line([pt(0, -15), pt(0, 15)], N, 3)


def _dent(D, o):
    """Dent molaire blanche."""
    D.poly([(20, 22), (34, 12), (50, 18), (66, 12), (80, 22), (82, 44), (74, 62), (70, 90), (60, 92), (54, 70),
            (46, 70), (40, 92), (30, 90), (26, 62), (18, 44)], W_)
    D.arc((34, 24, 66, 40), 200, 340, C["gris"], 3)


def _ambulance(D, o):
    """Camionnette blanche avec croix."""
    D.rect(6, 34, 66, 78, W_, 4); D.poly([(66, 44), (84, 44), (94, 60), (94, 78), (66, 78)], W_)
    D.rect(70, 48, 84, 60, C["ciel"], 2)
    D.rect(30, 46, 38, 70, C["rouge"], 1, False); D.rect(22, 54, 46, 62, C["rouge"], 1, False)
    D.rect(30, 26, 42, 34, C["bleu"], 2)
    for x in (24, 76):
        D.ell(x - 9, 70, x + 9, 88, N, False); D.ell(x - 4, 75, x + 4, 83, C["gris"], False)


def _magasin(D, o):
    """Petit commerce : vitrine, store rayé, porte."""
    D.rect(10, 36, 90, 92, C["creme"], 3)
    for i in range(5):
        D.poly([(10 + i * 16, 22), (26 + i * 16, 22), (26 + i * 16, 40), (10 + i * 16, 40)],
               C["rouge"] if i % 2 == 0 else W_)
    D.rect(16, 50, 54, 80, C["ciel"], 2); D.rect(62, 50, 82, 92, C["brun"], 2)
    D.line([(10, 22), (90, 22)], N, 4)


def _colombe(D, o):
    """Oiseau blanc stylisé avec un rameau (dialogue, paix)."""
    D.ell(22, 40, 78, 72, W_); D.ell(60, 30, 86, 54, W_)
    D.poly([(30, 48), (52, 12), (60, 46)], W_)
    D.poly([(84, 40), (96, 44), (84, 47)], C["orange"])
    D.ell(72, 37, 77, 42, N)
    D.poly([(22, 56), (4, 48), (8, 66)], W_)
    D.line([(80, 52), (70, 80)], C["vert"], 4); D.ell(64, 62, 76, 70, C["vert"]); D.ell(70, 72, 82, 80, C["vert"])


def _eglise(D, o):
    D.rect(30, 44, 70, 92, C["creme"], 2); D.poly([(26, 46), (50, 20), (74, 46)], C["bleu"])
    D.rect(47, 4, 53, 22, C["jaune"], 1, False); D.rect(42, 9, 58, 14, C["jaune"], 1, False)
    D.rect(43, 66, 57, 92, C["brun"], 6); D.ell(44, 50, 56, 62, C["ciel"])
    D.rect(10, 60, 30, 92, C["creme"], 2); D.rect(70, 60, 90, 92, C["creme"], 2)


def _sapin(D, o):
    D.rect(44, 78, 56, 94, C["brun"], 2)
    for y0, w in ((60, 40), (40, 32), (20, 24)):
        D.poly([(50 - w, y0 + 22), (50, y0 - 12), (50 + w, y0 + 22)], C["vert"])
    D.poly([(50, 2), (54, 10), (62, 10), (56, 15), (58, 23), (50, 18), (42, 23), (44, 15), (38, 10), (46, 10)], C["jaune"])
    for x, y, c in ((40, 70, "rouge"), (60, 56, "bleu"), (46, 44, "jaune"), (58, 76, "violet")):
        D.ell(x - 4, y - 4, x + 4, y + 4, C[c])


def _feu_artifice(D, o):
    import math
    for cx, cy, r, c in ((36, 36, 26, "jaune"), (70, 58, 22, "rouge")):
        for k in range(12):
            a = k * math.pi / 6
            D.line([(cx + math.cos(a) * r * 0.35, cy + math.sin(a) * r * 0.35), (cx + math.cos(a) * r, cy + math.sin(a) * r)], C[c], 4)
        D.ell(cx - 4, cy - 4, cx + 4, cy + 4, C[c])
    D.line([(50, 96), (66, 80)], C["gris"], 3)


def _soldat(D, o):
    D.ell(36, 12, 64, 40, C["beige"]); D.poly([(32, 22), (50, 6), (68, 22)], C["vert"])
    D.rect(26, 42, 74, 94, C["vert"], 10); D.rect(30, 56, 70, 64, C["brun"], 1, False)


DESSINS = dict(eglise=_eglise, sapin=_sapin, feu_artifice=_feu_artifice, soldat=_soldat, gelule=_gelule, dent=_dent, ambulance=_ambulance, panneau_solaire=_panneau_solaire, soleil=_soleil, telephone=_telephone, voiture=_voiture, peage=_peage,
               panneau_autoroute=_panneau_autoroute, radiateur=_radiateur, tasse=_tasse, clap=_clap, ticket=_ticket, marteau=_marteau, carotte=_carotte,
               parchemin=_parchemin, livre=_livre, plume=_plume, calendrier=_calendrier, horloge=_horloge,
               sablier=_sablier, frise=_frise, globe=_globe, carte_monde=_carte_monde, carte_france=_carte_france,
               bateau=_bateau, train=_train, avion=_avion, fusee=_fusee, planete=_planete, etoile=_etoile,
               loupe=_loupe, ampoule=_ampoule, engrenage=_engrenage, microscope=_microscope, fiole=_fiole,
               adn=_adn, coupe=_coupe, medaille=_medaille, chronometre=_chrono, appareil_photo=_appareil,
               note=_note, colonnes=_colonnes, immeubles=_immeubles, maison=_maison, usine=_usine, arbre=_arbre,
               goutte=_goutte, thermometre=_thermo, journal=_journal, fleche=_fleche, bulle=_bulle,
               carte_texte=_carte_texte, silhouette=_silhouette, coche=_coche, cerveau=_cerveau, calmar=_calmar,
               cellule=_cellule, oeil=_oeil, fontaine=_fontaine, oeuf=_oeuf, bambou=_bambou,
               croix_soin=_croix_soin, chercheur=_chercheur, point_interro=_point_interro, recette=_recette,
               hemicycle=_hemicycle, urne=_urne, bulletin=_bulletin, balance=_balance, pieces=_pieces,
               billet=_billet, cadenas=_cadenas, document_tampon=_document_tampon, megaphone=_megaphone,
               pancarte=_pancarte, constitution=_constitution, micro=_micro, gerbe=_gerbe, bougie=_bougie,
               drapeau=_drapeau, porte=_porte, retraite=_retraite, graphique_baisse=_graphique_baisse,
               carte_presse=_carte_presse,
               magasin=_magasin, colombe=_colombe, bouclier=_bouclier, croix=_croix, graphique_hausse=_graphique_hausse)
NOMS = sorted(DESSINS)


@lru_cache(maxsize=256)
def _symbole(nom, taille, opts):
    D = _D(taille)
    DESSINS[nom](D, dict(opts))
    return D.fin(taille)


def symbole(nom, taille, **o):
    """Image RGBA carrée taille x taille. Options : jour, mois (calendrier),
    titre (journal), couleur (etoile, fiole, fleche, silhouette, calmar, cellule...)."""
    return _symbole(nom, int(taille), tuple(sorted(o.items())))
