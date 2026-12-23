"""Builds Plans_Support_ecrans_v2.pdf from the STEP assembly: every outline is a hidden-line
projection of the real solid, and every dimension value is measured between model coordinates.
Needs: pip install build123d matplotlib pillow
Usage: python make_drawings.py   (reads ../STEP, ../DXF and ../Images, writes ../Plans_Support_ecrans_v2.pdf)
The STEP must be exported with every joint at 0 (arms straight)."""
import re, sys, math, warnings
from pathlib import Path
warnings.filterwarnings('ignore')
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle, Polygon
from build123d import import_step, Box, Pos, Compound, Plane, GeomType

V2 = Path(__file__).resolve().parent.parent
STEP = V2 / 'STEP' / 'Support_ecrans_v2_assemblage.step'
OUT = V2 / 'Plans_Support_ecrans_v2.pdf'
DATE = '23/12/2026'
MM = 1 / 25.4
plt.rcParams.update({'font.family': 'DejaVu Sans', 'pdf.fonttype': 42, 'hatch.linewidth': .35})

# ---------------------------------------------------------------- model
def load(p):
    txt = p.read_text('latin1')
    E = dict(re.findall(r'^#(\d+)\s*=\s*([\s\S]*?);\s*$', txt, re.M)); names = {}
    for i, t in E.items():
        if not t.startswith('MANIFOLD_SOLID_BREP'): continue
        seen, todo, V = {i}, [i], []
        while todo:
            t_ = E.get(todo.pop(), ''); rf = re.findall(r'#(\d+)', t_)
            if t_.startswith('VERTEX_POINT'):
                V.append(tuple(map(float, re.search(r'\(([^()]*)\)\s*\)$', E[rf[0]]).group(1).split(',')))); continue
            for r in rf:
                if r not in seen: seen.add(r); todo.append(r)
        names[re.search(r"'([^']*)'", t).group(1)] = V
    out = {}
    for s in import_step(str(p)).solids():
        vs = [tuple(v) for v in s.vertices()]
        h = [n for n, V in names.items() if len(V) == len(vs) and
             all(any(max(abs(a - b) for a, b in zip(x, y)) < .02 for y in vs) for x in V)]
        assert len(h) == 1, f'solid not identified: {h}'
        out[h[0]] = s
    assert len(out) == len(names)
    return out

# view name -> (direction the eye is in, up). 2D axes are world axes, sign included.
VIEWS = {'top': ((0, 0, 1), (0, 1, 0)), 'bottom': ((0, 0, -1), (0, 1, 0)),
         'front': ((0, -1, 0), (0, 0, 1)), 'back': ((0, 1, 0), (0, 0, 1)),
         'right': ((1, 0, 0), (0, 0, 1)), 'left': ((-1, 0, 0), (0, 0, 1)),
         'topx': ((0, 0, 1), (1, 0, 0))}
def axes(view):
    d, u = map(np.array, VIEWS[view]); return np.cross(u, d), u, d
def p2(view, p):
    r, u, _ = axes(view); return np.array([np.dot(r, p), np.dot(u, p)], float)

def poly(e):
    n = 2 if e.geom_type == GeomType.LINE else max(8, int(min(e.length, 200) / 1.2) + 8)
    return np.array([tuple(e.position_at(t))[:2] for t in np.linspace(0, 1, n)])
def project(shape, view):
    _, u, d = axes(view)
    v, h = shape.project_to_viewport(tuple(int(x) * 5000 for x in d), tuple(int(x) for x in u), (0, 0, 0))
    return [poly(e) for e in v], [poly(e) for e in h]

# ---------------------------------------------------------------- sheet
class Sheet:
    def __init__(s, pdf, n, title, rep, qty, mat, scale, fin='Peinture poudre blanc RAL 9016'):
        s.pdf = pdf
        s.fig = plt.figure(figsize=(420 * MM, 297 * MM))
        a = s.ax = s.fig.add_axes([0, 0, 1, 1]); a.set_xlim(0, 420); a.set_ylim(0, 297); a.axis('off')
        a.add_patch(Rectangle((10, 10), 400, 277, fill=False, lw=.9))
        x, y, w = 250, 10, 160
        for r in ((x, y, w, 42), (x, y + 28, w, 14), (x, y + 14, 80, 14), (x + 80, y + 14, 80, 14), (x, y, 80, 14), (x + 80, y, 40, 14), (x + 120, y, 40, 14)):
            a.add_patch(Rectangle(r[:2], r[2], r[3], fill=False, lw=.7))
        s.text(x + 3, y + 35, f'SUPPORT 3 ÉCRANS 32" v2 — {title}', 8.6, bold=True, va='center')
        s.text(x + 3, y + 21, f'Repère : {rep}    Qté : {qty}', 7, va='center')
        s.text(x + 83, y + 21, f'Matière : {mat}', 7, va='center')
        s.text(x + 3, y + 7, f'Finition : {fin}', 6.4, va='center')
        s.text(x + 83, y + 7, f'Échelle {scale}', 7, va='center')
        s.text(x + 123, y + 7, f'Pl. {n} — {DATE}', 7, va='center')
        s.text(14, 13.5, 'Cotes en mm. Tolérances générales ISO 2768-mK. Casser les angles vifs 0,5×45°. A3, imprimer à 100 %. Remplace les plans v1.', 5.6)
    def text(s, x, y, t, size=6.6, bold=False, **k):
        k.setdefault('va', 'baseline')
        return s.ax.text(x, y, t, fontsize=size, fontweight='bold' if bold else 'normal', **k)
    def notes(s, x, y, title, lines, size=6.8, step=3.7):
        s.text(x, y, title, 7.6, bold=True)
        for i, l in enumerate(lines): s.text(x, y - 5.2 - i * step, l, size)
    def table(s, x, y, widths, rows, size=6.4, h=5.4):
        for i, r in enumerate(rows):
            cx = x
            for w, c in zip(widths, r):
                s.ax.add_patch(Rectangle((cx, y - (i + 1) * h), w, h, fc='#e4e4e4' if i == 0 else 'none', ec='k', lw=.5))
                s.text(cx + 1.4, y - (i + .5) * h, c, size, bold=i == 0, va='center'); cx += w
    def close(s): s.pdf.savefig(s.fig); plt.close(s.fig)

class View:
    """A projection placed on the sheet: model point `at` (3D) lands on sheet point `pos`."""
    def __init__(s, sh, view, scale, at, pos, title=None, title_at=None):
        s.sh, s.view, s.k = sh, view, scale; s.o = p2(view, at); s.pos = np.array(pos, float)
        if title: sh.text(*(title_at or pos), title, 7.8, bold=True)
    def m(s, p):
        p = np.asarray(p, float); q = p2(s.view, p) if p.shape[-1] == 3 else p
        return (q - s.o) * s.k + s.pos
    def lines(s, L, **k):
        for l in L: q = (l - s.o) * s.k + s.pos; s.sh.ax.plot(q[:, 0], q[:, 1], solid_capstyle='round', **k)
    def draw(s, shape, hidden=True, lw=.75, color='k'):
        v, h = project(shape, s.view)
        if hidden: s.lines(h, lw=.35, color=color, ls=(0, (4, 2.2)))
        s.lines(v, lw=lw, color=color)
    def section(s, shape, plane, keep):
        """Cut by an axis plane, e.g. plane=('x', 0); keep=-1 keeps the side below it."""
        ax, c = plane; i = 'xyz'.index(ax); B = 4000
        ctr = [0, 0, 0]; ctr[i] = c + keep * B / 2
        half = shape & (Pos(*ctr) * Box(B, B, B))
        half = Compound(children=list(half.solids()))
        s.draw(half, hidden=False)
        for f in half.faces():
            n = f.normal_at(f.center()); b = f.center()
            if f.geom_type == GeomType.PLANE and abs(tuple(b)[i] - c) < 1e-3 and abs(tuple(n)[i]) > .999:
                def ring(w):
                    pts = []
                    for e in w.order_edges():
                        q = [p2(s.view, tuple(e.position_at(t))) for t in np.linspace(0, 1, 2 if e.geom_type == GeomType.LINE else 40)]
                        if pts and np.linalg.norm(q[0] - pts[-1]) > np.linalg.norm(q[-1] - pts[-1]): q = q[::-1]
                        elif not pts: first = q
                        pts += q
                    return (np.array(pts) - s.o) * s.k + s.pos
                from matplotlib.path import Path as MP
                from matplotlib.patches import PathPatch
                V, C = [], []
                for w in [f.outer_wire(), *f.inner_wires()]:
                    r = ring(w); V += [*r, r[0]]; C += [MP.MOVETO] + [MP.LINETO] * (len(r) - 1) + [MP.CLOSEPOLY]
                s.sh.ax.add_patch(PathPatch(MP(V, C), fc='none', ec='k', lw=.75, hatch='////'))
    def axis(s, a, b, ext=3):
        a, b = s.m(a), s.m(b); d = (b - a) / max(np.linalg.norm(b - a), 1e-9)
        q = np.array([a - d * ext, b + d * ext]); s.sh.ax.plot(q[:, 0], q[:, 1], lw=.35, color='k', ls=(0, (9, 2, 2, 2)))
    def cross(s, p, r):
        c = s.m(p); e = r * s.k + 2
        for d in ((e, 0), (0, e)): s.sh.ax.plot([c[0] - d[0], c[0] + d[0]], [c[1] - d[1], c[1] + d[1]], lw=.35, color='k', ls=(0, (9, 2, 2, 2)))
    def dim(s, a, b, off, horiz=None, text=None, fmt=None, shift=0, base=None):
        """Dimension between model points a and b; the value is measured, `fmt` only wraps it.
        off = distance in sheet mm from a (or from sheet coordinate `base`)."""
        A, B = s.m(a), s.m(b)
        if horiz is None: horiz = abs(A[0] - B[0]) >= abs(A[1] - B[1])
        i = 0 if horiz else 1; j = 1 - i
        val = abs(A[i] - B[i]) / s.k
        t = f'{val:.2f}'.rstrip('0').rstrip('.').replace('.', ',')
        if fmt: t = fmt.format(t)
        if text: t = text
        ref = (max if off > 0 else min)(A[j], B[j]) if base is None else base
        L = ref + off; ax = s.sh.ax
        for P in (A, B):
            g = 1 if L > P[j] else -1; q = np.empty((2, 2)); q[:, i] = P[i]; q[0, j] = P[j] + g * .8; q[1, j] = L + g * 1.4
            ax.plot(q[:, 0], q[:, 1], lw=.3, color='k')
        P, Q = np.empty(2), np.empty(2); P[i], Q[i] = A[i], B[i]; P[j] = Q[j] = L
        small = abs(A[i] - B[i]) < 9
        if small:
            lo, hi = min(P[i], Q[i]), max(P[i], Q[i])
            for e, g in ((lo, -1), (hi, 1)):
                f, h_ = np.empty(2), np.empty(2); f[j] = h_[j] = L; f[i] = e; h_[i] = e + g * 5
                ax.annotate('', f, h_, arrowprops=dict(arrowstyle='-|>,head_length=.28,head_width=.09', lw=.4, color='k', shrinkA=0, shrinkB=0))
            c = np.empty(2); c[j] = L; w = .62 * len(t) + 6.4; c[i] = (hi + w if shift >= 0 else lo - w)
        else:
            ax.annotate('', P, Q, arrowprops=dict(arrowstyle='<|-|>,head_length=.28,head_width=.09', lw=.4, color='k', shrinkA=0, shrinkB=0))
            c = (P + Q) / 2
        c[i] += shift if not small else 0
        if horiz: ax.text(c[0], c[1] + .7, t, fontsize=6.6, ha='center', va='bottom')
        else: ax.text(c[0] - .7, c[1], t, fontsize=6.6, ha='right', va='center', rotation=90)
        return val
    def leader(s, p, to, t, ha=None):
        P = s.m(p); to = np.array(to, float); ha = ha or ('left' if to[0] >= P[0] else 'right')
        s.sh.ax.annotate('', P, to, arrowprops=dict(arrowstyle='-|>,head_length=.28,head_width=.09', lw=.4, color='k', shrinkA=0, shrinkB=0))
        e = 3 if ha == 'left' else -3; s.sh.ax.plot([to[0], to[0] + e], [to[1], to[1]], lw=.4, color='k')
        s.sh.text(to[0] + e + (1 if ha == 'left' else -1), to[1], t, 6.6, ha=ha, va='center', linespacing=1.25)

def dxf(path):
    """Minimal reader for the package's own laser files: lines, arcs, circles, polylines."""
    L = path.read_text(errors='replace').splitlines(); P = [(int(L[i]), L[i + 1].strip()) for i in range(0, len(L) - 1, 2)]
    i = next(k for k, p in enumerate(P) if p == (2, 'ENTITIES')) + 1; E = []
    for c, v in P[i:]:
        if c == 0:
            if v == 'ENDSEC': break
            E.append((v, []))
        elif E: E[-1][1].append((c, v))
    out = []
    for t, g in E:
        f = lambda c: float(next(v for k, v in g if k == c)); lay = next((v for k, v in g if k == 8), '')
        if t == 'LINE': q = np.array([[f(10), f(20)], [f(11), f(21)]])
        elif t in ('CIRCLE', 'ARC'):
            a, b = (0, 360) if t == 'CIRCLE' else (f(50), f(51)); b += 360 if b <= a else 0
            w = np.radians(np.linspace(a, b, 60)); q = np.c_[f(10) + f(40) * np.cos(w), f(20) + f(40) * np.sin(w)]
        elif t == 'LWPOLYLINE':
            q = np.array(list(zip([float(v) for k, v in g if k == 10], [float(v) for k, v in g if k == 20])))
            if int(f(70)) & 1: q = np.vstack([q, q[0]])
        else: continue
        out.append((lay, q))
    return out
class Flat(View):
    """A laser profile drawn from its DXF, in its own 2D coordinates."""
    def __init__(s, sh, file, scale, at, pos, **k):
        s.sh, s.k, s.o, s.pos = sh, scale, np.array(at, float), np.array(pos, float); s.view = 'top'
        for lay, q in dxf(next((V2 / 'DXF').glob(file))):
            s.lines([q], lw=.4 if 'BEND' in lay else .75, color='k', ls=(0, (9, 2, 2, 2)) if 'BEND' in lay else '-')
    def m(s, p): return (np.asarray(p, float)[:2] - s.o) * s.k + s.pos

# ================================================================ sheets
def comp(*b): return Compound(children=[x for x in b])
def cut_z(s, z0, z1): return Compound(children=list((s & (Pos(0, 0, (z0 + z1) / 2) * Box(4000, 4000, z1 - z0))).solids()))
def of(S, side, group):
    """bodies of one side: 'arm2', 'head' (head, tilt block, plate and screen) or 'arm1'."""
    r = {}
    for n, b in S.items():
        if not re.search(rf'({side}|{side}_(H|B|1|2|int1|int2|D|T))$', n): continue
        g = ('arm1' if re.search(r'Bras1|Coude', n) else
             'arm2' if re.search(r'Bras2|Axe_Tete|Rondelle_Tete|Cache_Tete', n) else
             'head' if re.search(r'Tete_|Tete[DGC]|Incl|VESA|Ecran|Rot|QR', n) else None)
        if g == group: r[n] = b
    return r
def rotz(b, c, a):
    from build123d import Rot
    return Pos(*c) * Rot(0, 0, a) * Pos(*[-x for x in c]) * b

def pose(S, swing, elbow, head):
    """right and left arms at the CAD joint angles (degrees, right side)"""
    out = dict(S)
    for side, m in (('D', 1), ('G', -1)):
        P0, P1, P2 = (55 * m, -40, 0), (395 * m, -40, 0), (765 * m, -40, 0)
        for n, b in of(S, side, 'arm1').items(): out[n] = rotz(b, P0, m * swing)
        for n, b in of(S, side, 'arm2').items(): out[n] = rotz(rotz(b, P1, m * elbow), P0, m * swing)
        for n, b in of(S, side, 'head').items(): out[n] = rotz(rotz(rotz(b, P2, m * head), P1, m * elbow), P0, m * swing)
    return out

def main():
    S = load(STEP); g = lambda n: S[n]
    with PdfPages(OUT) as pdf:
        pdf.infodict().update(Title='Plans v2 - Support 3 ecrans 32 pouces', Subject='Remplace les plans v1')
        # ---- 0
        s = Sheet(pdf, 0, "VUE D'ENSEMBLE", 'ENS', '1', 'voir nomenclature', '—')
        def img(f, x, y, w):
            im = plt.imread(V2 / 'Images' / f); h = w * im.shape[0] / im.shape[1]
            s.ax.imshow(im, extent=(x, x + w, y, y + h), aspect='auto', zorder=0); s.ax.add_patch(Rectangle((x, y), w, h, fill=False, lw=.4))
        img('Vue_ensemble_3_ecrans.png', 15, 132, 236); img('Detail_collier_bras.png', 256, 182, 149)
        img('Detail_etau.png', 256, 130, 72); img('Detail_tete_VESA.png', 333, 130, 72)
        s.ax.set_xlim(0, 420); s.ax.set_ylim(0, 297)
        s.text(18, 124, 'Support de bureau pour 3 écrans 32" (ou 2 écrans) — étau ou passe-câble', 9.5, bold=True)
        A = pose(S, 0, -20, 20); bb = comp(*A.values()).bounding_box(); sz = [bb.max.X - bb.min.X, bb.max.Y - bb.min.Y, bb.max.Z - bb.min.Z]
        s.table(18, 121, (62, 150), [('Caractéristique', 'Valeur'), ('Charge', '≤ 9 kg par écran, VESA 100 uniquement'), ('Hauteur axe des bras', '455 mm au-dessus de la platine'),
            ('Bras 1 / Bras 2 (entraxes)', '340 mm / 370 mm'), ('Entraxe écrans (3 écrans)', '742,7 mm (écart 27,7 mm)'), ('Encombrement 3 écrans', ' × '.join(f'{v:.0f}' for v in sz) + ' mm (écrans compris)'),
            ('Bureau (étau)', 'épaisseur 10 à 85 mm'), ('Bureau (passe-câble)', 'trou Ø12, épaisseur ≤ 50 mm'), ('Mât', "tube Ø40×3, L 610, soudé sur l'étau"),
            ('Butées', 'mât −100/+115°, coude ±115°, tête −25/+90°, inclinaison ±20°, rotation ±90°')])
        s.text(18, 60, 'Sommaire', 7.6, bold=True)
        for i, l in enumerate(("1 Schéma d'ensemble coté    2 Étau haut + mât soudé    3 Étau bas, vis, contre-plaque, passe-câble    4 Colliers", '5 Bras 1 / Bras 2 / Bras centre + douille P01    6 Tête + bloc d’inclinaison    7 Fixation VESA rapide', '8 Pièces imprimées 3D    9 Notice de montage')): s.text(18, 55 - 4 * i, l, 6.8)
        s.text(18, 38, 'NE PAS UTILISER LES PLANS v1 : la mâchoire A02, les chapes, la tête et le support QR ont changé.', 7.6, bold=True)
        s.text(18, 33.5, 'Ne jamais suspendre un écran sans la vis M4 de blocage (pl. 6). Éviter de tendre les deux bras vers l’avant : coefficient de sécurité ≈ 1,5.', 6.8)
        s.close()
        # ---- 1
        s = Sheet(pdf, 1, "SCHÉMA D'ENSEMBLE COTÉ", 'ENS', '1', '—', '1:10')
        allb = comp(*A.values())
        v = View(s, 'top', .1, (0, 0, 0), (140, 230), 'VUE DE DESSUS (position 3 écrans)', (25, 262)); v.draw(allb, hidden=False, lw=.45)
        y = v.m((0, -5, 0))[1]; s.ax.plot([25, 255], [y, y], lw=.5, color='k', ls=(0, (4, 2))); s.text(25, y + 1.2, 'bord arrière du bureau', 6)
        c = {n: A[n].bounding_box() for n in ('Ecran_D', 'Ecran_G', 'Ecran_C')}; xD = (c['Ecran_D'].min.X + c['Ecran_D'].max.X) / 2
        v.dim((55, -40, 0), (395, -40, 0), 16, fmt='{} (bras 1)'); v.dim((0, -289, 0), (xD, -289, 0), -9, fmt='{} entraxe écrans')
        v.dim((c['Ecran_G'].min.X, -289, 0), (c['Ecran_D'].max.X, -289, 0), -18)
        v.dim((0, -5, 0), (c['Ecran_G'].min.X, bb.min.Y, 0), -14, horiz=False, base=v.m((c['Ecran_G'].min.X, 0, 0))[0])
        v = View(s, 'front', .1, (0, 0, 0), (140, 95), 'VUE DE FACE (écrans en traits interrompus)', (25, 172))
        v.draw(comp(*[b for n, b in A.items() if not n.startswith('Ecran')]), hidden=False, lw=.45)
        for q in c.values():
            P = np.array([v.m((x, 0, z)) for x, z in ((q.min.X, q.min.Z), (q.max.X, q.min.Z), (q.max.X, q.max.Z), (q.min.X, q.max.Z), (q.min.X, q.min.Z))]); s.ax.plot(P[:, 0], P[:, 1], lw=.6, color='k', ls=(0, (4, 2)))
        s.ax.plot([25, 255], [94.8, 94.8], lw=.5, color='k', ls=(0, (4, 2)))
        v.dim((-357.5, 0, 667.5), (357.5, 0, 667.5), 5, fmt='{} (écran 32")'); xl = v.m((c['Ecran_G'].min.X, 0, 0))[0]; xr = v.m((c['Ecran_D'].max.X, 0, 0))[0]
        v.dim((0, 0, 242.5), (0, 0, 667.5), -6, horiz=False, base=xl); v.dim((0, 0, 0), (0, 0, 455), -14, horiz=False, base=xl, fmt='{} axe bras')
        v.dim((0, 0, 0), (0, 0, 615), 8, horiz=False, base=xr, fmt='{} haut du mât')
        s.text(268, 280, 'Positions de réglage', 7.6, bold=True)
        s.table(268, 277, (38, 28, 34, 38), [('Articulation', '3 écrans', '2 écrans', 'Butées'), ('Pivot mât D / G', '0°', '+26,7° / −26,7°', '−100/+115° (G inversé)'), ('Coude D / G', '−20° / +20°', '−113,4° / +113,4°', '±115°'),
            ('Pivot tête D / G', '+20° / −20°', '+86,7° / −86,7°', '−25/+90° (G inversé)'), ('Pivot mât centre', '0°', 'bras retiré', '±110°'), ('Pivot tête centre', '0°', '—', '±50°'), ('Inclinaison', '0°', '0°', '±20°'), ('Rotation écran', '0°', '0°', '±90° (portrait)')])
        T = pose(S, 26.7134, -113.4154, 86.702); back = max(b.bounding_box().max.Y for n, b in T.items() if n in of(S, 'D', 'arm1') or n in of(S, 'D', 'arm2'))
        fwd = c['Ecran_D'].min.Y - T['Ecran_D'].bounding_box().min.Y; print('2 ecrans: recul coude', round(back + 5, 1), 'avance ecrans', round(fwd, 1), 'x ecran D', [round(getattr(T['Ecran_D'].bounding_box(), k).X, 1) for k in ('min', 'max')])
        s.notes(268, 226, 'Mode 2 écrans', [f'• Les écrans avancent de {fwd:.0f} mm vers l’utilisateur (centres à ±380 mm).', f'• Les coudes passent {back + 5:.0f} mm derrière le bord du bureau :', '  prévoir ce dégagement au mur.'])
        s.notes(268, 200, 'Précautions', ['• Tête : contact avec le bras vers −30°, ne pas forcer la butée de −25°.', '• Coude : au-delà d’environ −105° le bras 2 peut toucher l’écran', '  central ; écarter d’abord le bras au pivot de mât.', '• Rotation portrait : écarter l’écran de ses voisins avant de tourner.', '• Ne pas tendre les deux bras latéraux vers l’avant (coef. ≈ 1,5).'])
        s.close()
        # ---- 2
        s = Sheet(pdf, 2, 'ÉTAU HAUT + MÂT SOUDÉ', 'A01, A03, A04', '1 + 1 + 4', 'Acier S235', '1:1 (dessus 1:2)')
        f = Flat(s, 'T01*', 1, (0, -115), (85, 45)); s.text(35, 268, 'A01 DÉVELOPPÉ — tôle 5 mm (DXF T01)', 7.8, bold=True)
        f.dim((-40, 86.31), (40, 86.31), 14); f.dim((-20, 76.31), (20, 76.31), 18); f.dim((-40, -115), (-40, 86.31), -12, horiz=False)
        f.dim((40, -115), (40, .65), 14, horiz=False); f.dim((40, 86.31), (20, 76.31), 7, horiz=False); f.dim((20, 21.31), (20, 76.31), 26, horiz=False, fmt='{} entraxe')
        f.dim((40, .65), (20, 21.31), 7, horiz=False); f.dim((0, -115), (0, -95), 30, horiz=False); f.cross((0, -95), 5.25)
        for x in (-20, 20): f.axis((x, 21.31), (x, 76.31), 7)
        f.leader((-20 + 4.25, 45), (76, 196), '2 oblongs\nlarg. 8,5', 'left'); f.leader((-1.5, -89.9), (74, 82), 'Ø10,5 (passe-câble)', 'left'); f.leader((20, .65), (100, 150), 'pli 90° vers\nle bas, R5')
        W = comp(g('Etau_haut'), cut_z(g('Mat'), 0, 95), g('Soudure'))
        v = View(s, 'right', 1, (0, -115, -85), (165, 62), 'ENSEMBLE SOUDÉ A01 + A03 + A04 (vue de côté)', (155, 268)); v.draw(W)
        v.axis((0, -40, 5), (0, -40, 95), 6)
        v.dim((0, -115, 5), (0, 5, 5), -12, base=v.m((0, 0, -85))[1]); v.dim((0, -115, 5), (0, -40, 95), 8, horiz=True, base=v.m((0, 0, 95))[1], fmt='{} (axe mât)')
        v.dim((0, -60, 95), (0, -20, 95), 16, base=v.m((0, 0, 95))[1], text='Ø40×3 — L 610 (interrompu)'); v.dim((0, 5, -85), (0, 5, 5), 10, horiz=False)
        v.dim((0, -75, 5), (0, -75, 45), -8, horiz=False); v.dim((0, -75, 5), (0, -60, 5), -16, base=v.m((0, 0, 5))[1]); v.dim((0, -115, 0), (0, -115, 5), -8, horiz=False)
        v = View(s, 'top', .5, (0, -115, 0), (345, 66), 'DESSUS (1:2)', (322, 136)); v.draw(comp(g('Etau_haut'), g('Mat'), g('Soudure')), hidden=False, lw=.55)
        v.dim((-40, -115, 5), (40, -115, 5), -7); v.dim((40, -115, 5), (40, -40, 5), 9, horiz=False); v.dim((0, -115, 5), (0, -95, 5), -8, horiz=False, base=v.m((-40, 0, 0))[0])
        s.notes(300, 280, 'Fabrication', ['• A01 : laser S235 ép. 5, pli 90° R5 vers le bas (k = 0,44).', '• Oblongs v2 : axes de 20 à 75 mm sous la platine.', '• A03 : tube Ø40×3, L 610 ; fermer le haut par un disque', '  Ø34 ép. 5 soudé, meulé.', '• Mât : cordon d’angle a = 4 tout autour. Axe à 75 mm du', '  bord côté utilisateur, centré en largeur.', '• A04 : 4 goussets 15×40 ép. 5 (DXF T03) à 0/90/180/270°,', '  cordons a = 3. Gruger l’angle intérieur à 6 mm pour laisser', '  passer le cordon du mât.', '• Souder AVANT peinture ; perpendicularité du mât', '  ≤ 0,5 mm sur 600.', '• Le trou Ø10,5 ne sert qu’en montage passe-câble.', '• Soudures à faire par une personne qualifiée : elles', '  portent toute la charge (non calculées ici).'])
        s.close()
        # ---- 3
        s = Sheet(pdf, 3, 'ÉTAU BAS, VIS, CONTRE-PLAQUE, PASSE-CÂBLE', 'A02, A14, A15, A16', '1 de chaque', 'Acier S235', '1:1 / 1:2')
        f = Flat(s, 'T02*', 1, (0, -60), (82, 164)); s.text(35, 277, 'A02 DÉVELOPPÉ — tôle 5 mm (DXF T02), face côté bureau', 7.8, bold=True)
        f.dim((-40, 36.31), (40, 36.31), 6); f.dim((-40, -60), (-40, 36.31), -10, horiz=False); f.dim((-20, 21.31), (20, 21.31), -12); f.dim((40, -60), (40, -4.35), 16, horiz=False)
        f.dim((40, 36.31), (20, 21.31), 7, horiz=False); f.dim((0, -60), (0, -30), 48, horiz=False)
        for q, r in (((-20, 21.31), 4.25), ((20, 21.31), 4.25), ((0, -30), 5.5)): f.cross(q, r)
        w = np.linspace(0, 2 * np.pi, 60)
        for x in (-20, 20): q = f.m((x, 21.31)); s.ax.plot(q[0] + 8.5 * np.cos(w), q[1] + 8.5 * np.sin(w), lw=.4, color='k')
        f.leader((-17, 21.31 - 7.9), (72, 212), '2×Ø8,5 + fraisure\nØ17×90°', 'left'); f.leader((-3.9, -33.9), (62, 178), 'Ø11', 'right'); f.leader((-25, -4.35), (52, 208), 'pli 90°\nvers le haut', 'left')
        v = View(s, 'left', 1, (0, 0, -65), (165, 200), 'A02 PLIÉ — coupe par une fraisure', (152, 262)); v.section(g('Etau_bas'), ('x', 20), 1)
        v.dim((0, 0, -65), (0, -60, -65), -9); v.dim((0, 0, -65), (0, 0, -20), -9, horiz=False); v.dim((0, -5, -20), (0, 0, -20), 5); v.dim((0, -60, -65), (0, -60, -60), 7, horiz=False)
        v.dim((0, 0, -35), (0, 0, -20), -2.5, horiz=False, shift=1); v.leader((0, -5, -29), (190, 240), 'fraisure côté bureau :\ntête M8 affleurante')
        v = View(s, 'front', 1, (-40, 0, -65), (265, 200), 'A02 — vue côté bureau', (265, 262)); v.draw(g('Etau_bas'))
        v.dim((-40, 0, -20), (40, 0, -20), 6); v.dim((-20, 0, -35), (20, 0, -35), -9); v.dim((40, 0, -65), (40, 0, -35), 8, horiz=False)
        v = View(s, 'front', 1, (0, 0, -135), (82, 42), 'A16 VIS DE SERRAGE (ou achat : vis M10 à patin)', (35, 146)); v.draw(g('Vis'), hidden=False)
        v.dim((-20, 0, -47), (20, 0, -47), 5, fmt='Ø{} patin pivotant'); v.axis((0, 0, -135), (0, 0, -47))
        v.dim((5, 0, -117), (5, 0, -52), 14, horiz=False, fmt='{} (M10)'); v.dim((-40, 0, -131), (40, 0, -131), -9, fmt='{} poignée Ø10'); v.dim((10, 0, -135), (10, 0, -117), 40, horiz=False)
        for i, (fl, t, wd, ht, y0) in enumerate((('T13*', 'A14 CONTRE-PLAQUE ép. 3 (T13), 1:2', 90, 80, 108), ('T14*', 'A15 PASSE-CÂBLE ép. 5 (T14), 1:2', 80, 60, 42))):
            f = Flat(s, fl, .5, (0, 0), (170, y0)); s.text(160, y0 + ht / 2 + 8, t, 7.8, bold=True); f.dim((0, 0), (wd, 0), -5); f.dim((wd, 0), (wd, ht), 7, horiz=False)
            if i: f.cross((40, 15), 5.25); f.dim((0, 0), (0, 15), -6, horiz=False); f.leader((43.5, 19), (192, 62), 'Ø10,5')
        s.notes(248, 170, 'Montage de l’étau', ['• La mâchoire A02 se place À L’INTÉRIEUR du retour de A01 (côté bureau).', '• 2 vis M8×25 tête fraisée ISO 10642, têtes côté bureau ; rondelle large', '  + écrou autofreiné côté extérieur, dans les oblongs. 20 N·m.', '• Fraiser après découpe, sur la face qui sera à l’INTÉRIEUR du pli.', '  Les fraisures laissent 0,7 mm de cylindre : ne pas fraiser plus profond.', '• Écrou M10 ISO 4032 soudé SOUS la mâchoire, centré sur le trou Ø11', '  (protéger le filetage avec une vis pendant la soudure).', '• P12 (76×106×2 TPU) collé sous A01, P13 (90×80×2) collé sur A14.', '• A14 + P13 entre la vis et le bureau. Bureau de 10 à 85 mm.'])
        s.notes(248, 126, 'Montage passe-câble (à la place de l’étau)', ['• Percer Ø12 dans le bureau (épaisseur ≤ 50 mm).', '• Tige filetée M10×70 dans le trou Ø10,5 de A01, plaque A15 dessous,', '  2 écrous M10 + rondelles larges, 25 N·m.'])
        s.close()
        # ---- 4
        s = Sheet(pdf, 4, 'COLLIERS DE MÂT', 'A05, A06', '1 + 1', 'Acier S235', '1:1')
        H, B_ = g('Collier_Haut'), g('Collier_Bas')
        v = View(s, 'top', 1, (0, 0, 0), (108, 252), 'A05 COLLIER HAUT soudé — dessus (chapes : DXF T04 ×2, ép. 3)', (30, 278)); v.draw(H, hidden=False)
        for x, y in ((55, -40), (-55, -40), (0, -95)): v.cross((x, y, 0), 4.25)
        v.cross((0, -40, 0), 26); v.dim((-55, -40, 0), (55, -40, 0), 2, base=265); v.dim((55, -40, 0), (0, -95, 0), 24, horiz=False); v.dim((-18, -113, 0), (18, -113, 0), -6)
        v.leader((58, -37, 0), (184, 238), '3×Ø8,5'); v.leader((-68, -27.5, 0), (31, 240), 'R18', 'left'); v.leader((-14.2, -54.2, 0), (50, 178), 'Ø40,3 (+0,1/0)\nbague Ø52', 'right')
        v.dim((-9, 2, 0), (9, 2, 0), 4); v.leader((1, -8, 0), (138, 252), 'fente 2')
        v = View(s, 'front', 1, (0, 0, 436), (108, 74), 'A05 — face', (30, 124)); v.draw(H)
        v.dim((-73, 0, 436), (-73, 0, 474), -7, horiz=False); v.dim((73, 0, 439), (73, 0, 471), 8, horiz=False, fmt='{} (+0,3/0)'); v.dim((-73, 0, 436), (73, 0, 436), -8)
        v = View(s, 'left', 1, (0, 2, 436), (222, 74), 'A05 — côté (oreilles à gauche)', (222, 124)); v.draw(H)
        for z in (446, 464): v.cross((0, -6, z), 3.25)
        v.dim((0, 2, 436), (0, 2, 446), -7, horiz=False); v.dim((0, -6, 446), (0, -6, 464), 24, horiz=False); v.dim((0, 2, 474), (0, -6, 474), 5, shift=-1); v.leader((0, -8.3, 466.3), (252, 104), '2×Ø6,5', 'left')
        v.dim((0, -6, 474), (0, -40, 474), 5, base=v.m((0, 0, 474))[1])
        v = View(s, 'top', 1, (0, 0, 0), (245, 205), 'A06 COLLIER BAS (butée) — dessus', (212, 222)); v.draw(B_, hidden=False); v.cross((0, -40, 0), 26); v.dim((-9, 2, 0), (9, 2, 0), 4)
        v.leader((18.4, -58.4, 0), (276, 146), 'Ø52 / Ø40,3')
        v = View(s, 'left', 1, (0, 2, 411), (312, 150), 'A06 — côté', (312, 185)); v.draw(B_); v.cross((0, -6, 423.5), 3.25); v.dim((0, 2, 411), (0, 2, 436), -7, horiz=False); v.dim((0, -66, 411), (0, -66, 423.5), 7, horiz=False); v.leader((0, -8.3, 425.8), (330, 180), 'Ø6,5', 'left')
        s.notes(292, 278, 'Fabrication', ['• A05 : bague Ø52×6 H 32 entre 2 chapes T04 → H totale 38.', '• Écart intérieur des chapes 32 (+0,3/0) : souder avec une', '  cale de 32 mm entre les chapes.', '• Oreilles 18×20 soudées à l’arrière, H = hauteur du collier.', '• Percer Ø6,5, puis scier la fente de 2 mm APRÈS soudure.', '• Reprendre l’alésage à Ø40,3 après soudure : le collier doit', '  coulisser sur le mât peint.', '• A06 : bague Ø52×6 H 25 + oreilles, 1 trou à mi-hauteur.', '  Monté juste sous A05, il porte le poids.', '• Vis M6×30 + écrous autofreinés, 8 N·m.', '• Masquer les faces intérieures des chapes à la peinture.'])
        s.close()
        # ---- 5
        s = Sheet(pdf, 5, 'BRAS 1, BRAS 2, BRAS CENTRE, DOUILLE', 'A07, A08, A09, P01', '2 + 2 + 1 + 8', 'S235 : tube 30×30×2, tôle 3', '1:2 / 1:1 / 2:1')
        for n, bag, x0, L, xp, xq, yc, t in (('Bras1_D', 'Bague_Bras1D', 40, 327, 55, 395, 262, 'A07 BRAS 1 ×2 (identiques D/G) — dessus et face, 1:2'), ('Bras2_D', 'Bague_Bras2D', 380, 350, 395, 765, 188, 'A08 BRAS 2 ×2 (identiques D/G) — dessus et face, 1:2')):
            M = comp(g(n), g(bag)); v = View(s, 'top', .5, (x0, -40, 0), (30, yc), t, (30, yc + 19)); v.draw(M)
            v.cross((xp, -40, 0), 6); v.cross((xq, -40, 0), 4.25); v.dim((xp, -40, 0), (xq, -40, 0), 6, base=yc + 7.5, fmt='entraxe {}'); v.dim((x0, -25, 0), (xp, -25, 0), 6, base=yc + 7.5)
            v = View(s, 'front', .5, (x0, 0, 455), (30, yc - 32)); v.draw(M); lo = yc - 32 - 9.5
            v.dim((x0, 0, 440), (x0 + L, 0, 440), -6, base=lo, fmt='{} (tube 30×30×2)'); v.dim((x0 + L, 0, 440), (xq, 0, 440), -6, base=lo)
            e = xq + 15; v.dim((e, 0, 439), (e, 0, 471), 7, horiz=False); v.leader((xq, 0, 474), (v.m((xq, 0, 0))[0] - 16, yc - 17), '2×Ø8,5', 'right')
        M = comp(g('Bras_C'), g('Bague_BrasC')); v = View(s, 'topx', 1, (0, -80, 0), (35, 100), 'A09 BRAS CENTRE ×1 — dessus et coupe, 1:1', (30, 129)); v.draw(M)
        v.cross((0, -95, 0), 6); v.cross((0, -167, 0), 4.25); v.dim((0, -95, 0), (0, -167, 0), 5, base=115); v.dim((0, -80, 0), (0, -95, 0), 5, base=115, shift=-1)
        v = View(s, 'left', 1, (0, -80, 455), (35, 55)); v.section(M, ('x', 0), -1)
        v.dim((0, -80, 440), (0, -132, 440), -6, base=36, fmt='{} (tube)'); v.dim((0, -132, 440), (0, -167, 440), -6, base=36); v.dim((0, -182, 439), (0, -182, 471), 7, horiz=False, fmt='{} (+0,3/0)'); v.dim((0, -182, 436), (0, -182, 474), 15, horiz=False)
        v.leader((0, -100.2, 455), (98, 58), 'P01 soudée,\narasée', 'left')
        P = g('Bague_BrasC'); v = View(s, 'left', 2, (0, -89, 440), (185, 40), 'P01 DOUILLE ×8, 2:1', (172, 116)); v.section(P, ('x', 0), -1)
        v.axis((0, -95, 440), (0, -95, 470)); v.dim((0, -89, 440), (0, -89, 470), -7, horiz=False); v.dim((0, -89, 470), (0, -101, 470), 6, fmt='Ø{}'); v.dim((0, -90.9, 440), (0, -99.1, 440), -5, fmt='Ø{}')
        s.notes(262, 280, 'Fabrication', ['• Tubes carrés 30×30×2 coupés d’équerre. Extrémité libre fermée par', '  l’embout P08 (côté pivot).', '• Chape = 2 ailes ép. 3 (T05 pour A07 : axe à 28 ; T06 pour A08 et A09 :', '  axe à 35) soudées sur le fond T07 (30×32 ép. 3), au bout du tube.', '• Écart intérieur des ailes 32 (+0,3/0) : souder sur une cale de 32 mm.', '  Le bras fait 30, les 2 patins P04 de 1 mm remplissent le jeu.', '• Percer Ø12 à 15 mm du bout libre, à travers les 2 parois. PAS de', '  lamage : les patins P04 restent en saillie.', '• Axes des 2 trous d’un bras parallèles à 0,2 mm sur 30.', '• Clips de câbles P11 : bras 1 à 165 mm, bras 2 à 175 mm du pivot.'])
        s.notes(262, 230, 'P01 — douille de pivot (acier)', ['• Tube acier Ø12×2, L 30 : 5 pièces soudées dans les bras,', '  3 emmanchées dans les têtes A10 (pl. 6).', '• Remplace la bague en nylon de la v1, trop faible.', '• Souder a = 2 en haut et en bas, araser au ras du tube,', '  puis aléser à Ø8,2 APRÈS soudure.', '• Masquer les faces du pivot avant peinture poudre.'])
        s.close()
        # ---- 6
        s = Sheet(pdf, 6, "TÊTE PIVOTANTE + BLOC D'INCLINAISON", 'A10, A11', '3 + 3', 'A10 : S235 / A11 : alu 6082', '1,5:1')
        T, I, k = g('Tete_C'), g('Incl_C'), 1.5
        v = View(s, 'topx', k, (0, -152, 0), (32, 232), 'A10 TÊTE ×3 — dessus', (28, 277)); v.draw(T); v.cross((0, -167, 0), 6)
        v.axis((21, -207, 0), (-21, -207, 0)); v.dim((21, -167, 0), (21, -207, 0), 5, base=v.m((21, 0, 0))[1]); v.dim((-21, -188, 0), (-21, -223, 0), -6); v.dim((21, -223, 0), (-21, -223, 0), 14, horiz=False); v.dim((18, -223, 0), (-18, -223, 0), 6, horiz=False)
        v.leader((-4.2, -171.2, 0), (88, 221), 'Ø12 H7 traversant\n(douille P01 emmanchée)', 'left'); v.leader((-13, -159.5, 0), (34, 203), 'Ø30', 'left')
        v = View(s, 'left', k, (0, -152, 455), (32, 156), 'A10 — côté', (28, 186)); v.draw(T); v.cross((0, -207, 455), 4.25)
        v.dim((0, -223, 440), (0, -223, 470), 7, horiz=False); v.dim((0, -207, 440), (0, -223, 440), -6, base=v.m((0, 0, 440))[1]); v.dim((0, -185, 440), (0, -188, 440), -6, base=v.m((0, 0, 440))[1], shift=-1); v.leader((0, -210, 458), (128, 185), '2×Ø8,5')
        v = View(s, 'topx', k, (0, -195, 0), (185, 232), "A11 BLOC D'INCLINAISON ×3 — dessus", (172, 277)); v.draw(I); v.dim((17, -195, 0), (-17, -195, 0), -6, horiz=False); v.dim((20, -227, 0), (20, -232, 0), 5); v.dim((10, -219, 0), (-10, -219, 0), 24, horiz=False)
        v.dim((17, -195, 0), (17, -219, 0), 5, base=v.m((20, 0, 0))[1]); v.cross((0, -221, 0), 1.65); v.leader((1.2, -222.2, 0), (228, 270), 'M4', 'left')
        v = View(s, 'left', k, (0, -195, 455), (185, 156), 'A11 — coupe médiane', (172, 192)); v.section(I, ('x', 0), -1)
        lo = v.m((0, 0, 435))[1]; v.dim((0, -195, 443), (0, -207, 443), -6, base=lo); v.dim((0, -216, 449), (0, -232, 449), -6, base=lo); v.dim((0, -221, 465), (0, -232, 465), 6, base=v.m((0, 0, 475))[1]); v.dim((0, -232, 435), (0, -232, 475), 14, horiz=False, fmt='Ø{}'); v.dim((0, -232, 449), (0, -232, 461), 6, horiz=False, fmt='Ø{}')
        v.leader((0, -202.8, 459.3), (179, 180), 'Ø12\ntraversant\n(bague P02)', 'right')
        J = comp(I, g('Bague_RotC'), g('Axe_RotC'), g('Support_QR_C'), g('Bague_InclC'))
        v = View(s, 'left', k, (0, -195, 455), (60, 74), 'ROTATION ÉCRAN — montage en coupe', (28, 117))
        for b in (I, g('Bague_RotC'), g('Support_QR_C')): v.section(cut_z(b, 430, 480), ('x', 0), -1)
        v.draw(g('Axe_RotC'), hidden=False, lw=.9); v.leader((0, -221, 463), (84, 107), 'vis sans tête M4×6 OBLIGATOIRE\ndans la gorge de l’axe', 'right'); v.leader((0, -228, 460), (136, 90), 'bague P03'); v.leader((0, -234, 440), (136, 58), 'A13 (côté écran)'); v.leader((0, -226, 455), (136, 74), 'axe Ø8 de A13, traversant,\nsoudé et arasé côté écran')
        s.notes(290, 280, 'A10 — fabrication', ['• Noix Ø30 H30 + col 30×18×30 usinés d’une pièce ou soudés.', '• Âme T08 (42×30 ép. 3) + 2 joues T09 (35×30 ép. 3), en U.', '• Écart intérieur des joues 36 : bloc 34 + 2 rondelles P06.', '• PAS de lamage sur la noix : patins P04 en saillie.', '• Douille P01 emmanchée, alésée à Ø8,2 après montage.'])
        s.notes(290, 250, 'A11 — fabrication', ['• Aluminium 6082-T6 : bloc 34×24×24, col 20×8×20,', '  moyeu Ø40×5, usinés dans la masse (rond Ø40 L 37).', '• Trou de rotation Ø12, profondeur 16 (borgne).', '• Taraudage M4 radial (avant-trou Ø3,3) sur le dessus du', '  col, à 11 mm de la face du moyeu.'])
        s.notes(290, 220, 'Montage', ['• Inclinaison : vis M8×55, bague P02, 2 rondelles P06 Ø24', '  entre joues et bloc, rondelles acier, bouton P09.', '  Serrer à la clé 6 pans, environ 4 N·m : le bouton seul ne', '  suffit pas pour 9 kg.', '• Rotation : bague P03 au fond côté écran, axe de A13 dedans.', '• Vis M4×6 : visser jusqu’au contact du fond de gorge, puis', '  desserrer d’1/4 de tour. Frein filet moyen.', '  Tirer fort sur le support : il ne doit pas sortir.', '• C’est la seule pièce qui retient l’écran : à contrôler avant', '  chaque accrochage.'])
        s.close()
        # ---- 7
        s = Sheet(pdf, 7, 'FIXATION VESA À DÉGAGEMENT RAPIDE', 'A12, A13', '3 + 3', 'Acier S235', '1:1 / 2:1')
        f = Flat(s, 'T10*', 1, (-60, 395), (32, 145)); s.text(28, 279, 'A12 PLAQUE VESA ×3 — tôle 3 mm (DXF T10)', 7.8, bold=True)
        for x in (-50, 50):
            for z in (405, 505): f.cross((x, z), 2.75)
        for x in (-32, 32): f.cross((x, 423), 3.25)
        f.dim((-50, 405), (50, 405), -19, fmt='{} (VESA 100)'); f.dim((-32, 423), (32, 423), 5, fmt='{}'); f.dim((-60, 395), (60, 395), -16); f.dim((60, 395), (60, 515), 14, horiz=False); f.dim((50, 405), (50, 505), 17, horiz=False); f.dim((-60, 395), (-32, 423), -7, horiz=False); f.dim((-60, 515), (-50, 505), 5)
        f.leader((48, 503), (118, 245), '4×Ø5,5', 'right'); f.leader((29.7, 425.3), (104, 186), '2×Ø6,5', 'right')
        V, Q, X = g('VESA_C'), g('Support_QR_C'), g('Axe_RotC'); hk = V.bounding_box()
        v = View(s, 'left', 1, (0, -217, 395), (195, 145), 'COUPE A12 + A13', (182, 279)); v.section(V, ('x', 0), -1); v.section(Q, ('x', 0), -1); v.draw(X, hidden=False)
        v.leader((0, -237.5, 440), (228, 172), 'A12 (écran)'); v.leader((0, -233, 420), (188, 158), 'A13', 'right'); v.leader((0, -230.5, 490), (190, 250), 'crochet T11', 'right')
        f = Flat(s, 'T12*', 1, (-40, 415), (262, 182)); s.text(262, 279, 'A13 SUPPORT QR ×3 — tôle 4 mm (DXF T12)', 7.8, bold=True)
        for x in (-32, 32): f.cross((x, 423), 2.5)
        f.cross((0, 455), 4)
        f.dim((-40, 495), (40, 495), 6); f.dim((40, 415), (40, 495), 14, horiz=False); f.dim((-32, 423), (32, 423), -15); f.dim((40, 415), (32, 423), 6, horiz=False); f.dim((-40, 415), (0, 455), -7, horiz=False); f.dim((-40, 415), (0, 455), 24, base=182, horiz=True)
        f.leader((-30, 424.5), (283, 198), '2×M6 (avant-trou Ø5)', 'left'); f.leader((2.8, 457.8), (308, 238), 'Ø8 H9, chanfrein\n1,5×45° côté écran', 'left')
        v = View(s, 'left', 3, (0, -217, 455), (50, 82), 'AXE DE A13 — tourné, 3:1', (28, 112)); v.draw(X, hidden=False); v.axis((0, -217, 455), (0, -236, 455))
        lo = v.m((0, 0, 451))[1]; v.dim((0, -217, 451), (0, -236, 451), -13, base=lo); v.dim((0, -223.2, 451), (0, -236, 451), -6, base=lo); v.dim((0, -218.8, 452), (0, -223.2, 452), -6, base=lo); v.dim((0, -217, 451), (0, -217, 459), -7, horiz=False, fmt='Ø{}')
        v.leader((0, -221, 458), (66, 102), 'gorge Ø6', 'left'); v.leader((0, -236, 456), (112, 97), 'bout soudé,\narasé')
        hook = cut_z(V, 470, 500); v = View(s, 'left', 2, (0, -228.5, 484), (168, 66), 'CROCHET T11 — 2 plats soudés, 2:1', (146, 112)); v.section(hook, ('x', 0), -1); s.hook = hook
        ys = sorted({(round(p.Y, 2), round(p.Z, 2)) for p in [q_ for q_ in hook.vertices()] if p.Y > -235.9 or p.Z > 494}); print('crochet', ys)
        zt = max(z for _, z in ys); zb = min(z for _, z in ys)
        v.dim((0, -228.5, 485), (0, -228.5, 495), -7, horiz=False); v.dim((0, -228.5, zt), (0, -236, zt), 6); v.dim((0, -231.5, 485), (0, -236, 485), -6, base=v.m((0, 0, 485))[1], shift=-1); v.dim((0, -228.5, 495), (0, -228.5, 498), -7, horiz=False)
        s.notes(222, 126, 'Fabrication et montage', ['• A12 : crochet T11 = lèvre 80×10 + entretoise 80×7,5 (ép. 3), soudées entre elles et au dos', '  de A12, cordons a = 2 à l’EXTÉRIEUR. Caler avec un plat de 4,5 mm : A13 doit glisser dedans.', '• A13 : tarauder les 2 trous Ø5 en M6 (la v1 était percée Ø6,5 : non taraudable).', '• Axe Ø8 L19 tourné avec gorge, traversant A13, perpendiculaire à 0,1 mm. Souder côté', '  ÉCRAN dans le chanfrein et araser. Aucun cordon côté bras : le moyeu A11 s’y appuie.', '• VESA 100 UNIQUEMENT : en VESA 75, les têtes de vis passeraient sous A13.', '• A12 vissée sur l’écran (4 M4, longueur selon écran), accrochée sur le bord supérieur', '  de A13, puis bloquée par une vis M6×8 tête bombée + rondelle dans un des 2 trous.', '• Ne pas mettre de vis M6 plus longue : elle toucherait le dos de l’écran.'], 6.5, 3.6)
        s.close()
        # ---- 8
        s = Sheet(pdf, 8, 'PIÈCES IMPRIMÉES 3D', 'P02–P04, P06–P13', 'voir tableau', 'PETG / PA12 / TPU 95A', '2:1', 'Noir')
        s.table(18, 280, (14, 58, 12, 74, 30, 60), [('Rep', 'Pièce', 'Qté', 'Dimensions', 'Matière', 'Remplissage / orientation'), ('P02', "Bague d'inclinaison", '3', 'Ø12 / Ø8 × 34', 'PA12 / PETG', '100 %, debout'), ('P03', 'Bague de rotation', '3', 'Ø12 / Ø8 × 8', 'PA12 / PETG', '100 %, debout'), ('P04', 'Patin de friction', '16', 'Ø24 / Ø12 × 1', 'PETG / PA', '100 %, à plat'),
            ('P06', "Rondelle de friction d'inclinaison", '6', 'Ø24 / Ø8,5 × 1', 'PETG / PA', '100 %, à plat'), ('P07', 'Cache de vis', '6', 'Ø18 × 7, cavité Ø14,2 × 5,5', 'PETG', '30 %, dôme en haut'), ('P08', 'Embout de tube', '5', '30×30, bouchon 25×25×8', 'PETG / TPU', '30 %, col à plat'), ('P09', 'Bouton de serrage', '5', 'Ø28 × 14, 6 lobes, hexagone 13,2', 'PETG', '40 %, cavité en bas'),
            ('P10', 'Clip câbles mât', '1', 'Ø48 / Ø40 × 20, 2 boucles Ø9', 'PETG', '30 %, debout'), ('P11', 'Clip câbles bras', '4', 'U 33 × 49,5 × 20, boucle Ø11', 'PETG', '30 %, sur le côté'), ('P12', "Patin d'étau", '1', '76 × 106 × 2, trou Ø12', 'TPU 95A', '100 %, à plat'), ('P13', 'Patin contre-plaque', '1', '90 × 80 × 2', 'TPU 95A', '100 %, à plat')])
        s.text(18, 209, 'P01 et P05 ne sont plus imprimées en v2 : douille acier (pl. 5) et rondelles acier M8 ISO 7089.', 7, bold=True)
        P7, P9 = g('Cache_TeteC'), g('Bouton_InclC'); y0 = 130
        v = View(s, 'front', 2, (0, -167, 476), (45, y0), 'P07 CACHE — coupe', (24, 172)); v.section(P7, ('y', -167), 1); v.dim((-9, 0, 476), (9, 0, 476), -13, fmt='Ø{}'); v.dim((-7.1, 0, 476), (7.1, 0, 476), -6, fmt='Ø{}'); v.dim((9, 0, 476), (9, 0, 483), 8, horiz=False)
        v = View(s, 'top', 2, (30, -207, 0), (105, y0 + 8), 'P09 BOUTON — coupe', (84, 180)); v.section(P9, ('z', 455), -1); q = P9.bounding_box()
        v.dim((23, q.min.Y, 0), (37, q.min.Y, 0), -6); v.dim((23, q.min.Y, 0), (30, q.min.Y, 0), 6, base=v.m((0, q.max.Y, 0))[1]); v.leader((26, -207, 0), (126, y0 - 16), 'logement\nécrou M8', 'left')
        v = View(s, 'left', 2, (0, -207, 455), (175, y0 + 8), 'P09 — face côté écrou', (150, 172)); v.draw(P9, hidden=False); v.dim((0, -207, 455 - 6.6), (0, -207, 455 + 6.6), 33, horiz=False, text='13,2 s/plats'); v.dim((0, -207, 441), (0, -207, 469), 43, horiz=False, fmt='Ø{}')
        v = View(s, 'top', 2, (0, -224, 0), (235, y0), 'P03 — coupe', (222, 172)); v.section(g('Bague_RotC'), ('z', 455), -1); v.dim((-6, -224, 0), (6, -224, 0), 5, fmt='Ø{}'); v.dim((-4, -232, 0), (4, -232, 0), -5, fmt='Ø{}'); v.dim((6, -232, 0), (6, -224, 0), 6, horiz=False)
        R = g('Rondelle_InclC_int2'); v = View(s, 'right', 1, (0, -207, 455), (290, y0 + 8), 'P06 (1:1, ép. 1)', (272, 172)); v.draw(R); v.dim((0, -219, 455), (0, -195, 455), -16, fmt='Ø{}'); v.leader((0, -204, 458), (308, y0 + 24), 'Ø8,5')
        s.notes(18, 92, "Réglages d'impression conseillés", ['• Buse 0,4, couches 0,2 (0,12 pour P04 et P06). 4 périmètres minimum sur les bagues et boutons.', '• P02, P03 : aléser à Ø8 au foret à la main ; vérifier Ø12,0 extérieur.', '• P09 : l’écrou M8 ISO 4032 (13 s/plats, h 6,5) se loge dans l’hexagone, collé à l’époxy. Trou Ø9 au fond pour le bout de vis.', '• P12, P13 : à coller (colle contact) sous l’étau et sur la contre-plaque.', '• P04 et P06 sont des consommables : en imprimer quelques-uns d’avance. Meilleur choix : PA ou POM usiné.', '• STL dans le dossier STL ; le suffixe _x8 indique la quantité. Les pièces inchangées sont celles de la v1.'])
        s.close()
        # ---- 9
        s = Sheet(pdf, 9, 'NOTICE DE MONTAGE', '—', '—', '—', '—', '—')
        T_ = [('1. PRÉPARATION', ['Commander d’abord UNE articulation de chaque type et l’essayer avec un écran réel avant de lancer la série.', 'Fabriquer A01–A16 et P01 (planches 2 à 7), ébavurer, masquer les pivots, peindre. Imprimer P02–P13.', 'Contrôler : mât perpendiculaire, chapes 32 mm (+0,3/0), joues de tête 36 mm, douilles P01 à Ø8,2.']),
            ('2. FIXATION AU BUREAU', ['Étau : coller P12 sous A01. Placer A02 À L’INTÉRIEUR du retour de A01, 2 vis M8×25 fraisées (têtes côté bureau), écrous dehors.', 'Poser A01 sur le bureau, régler A02 dans les oblongs selon l’épaisseur, serrer à 20 N·m. Poser A14 + P13, visser A16 fermement.', 'Passe-câble : percer Ø12, tige M10×70 par le trou Ø10,5 de A01, plaque A15 dessous, écrous M10 à 25 N·m.']),
            ('3. COLLIERS', ['Glisser A06 puis A05 sur le mât. Régler la hauteur (axe des bras à 455 mm), serrer A06 puis les 2 vis de A05 à 8 N·m.']),
            ('4. BRAS', ['Embout P08 au bout libre, un patin P04 sur chaque face du bras, puis engager le bras dans sa chape.', 'Vis M8×50, rondelle acier sous tête et sous écrou. Pivots de mât et de tête : écrou autofreiné ; coudes : bouton P09.', 'Serrer jusqu’à ce que le bras tienne sa position, environ 6–8 N·m, puis poser les caches P07.']),
            ('5. INCLINAISON', ['Bloc A11 entre les joues de A10, bague P02 dans le bloc, une rondelle P06 (Ø24) de chaque côté.', 'Vis M8×55, rondelles acier, bouton P09. Serrer à la clé 6 pans, environ 4 N·m.']),
            ('6. ROTATION — POINT DE SÉCURITÉ', ['Bague P03 dans le moyeu de A11, axe de A13 dedans jusqu’au contact.', 'Vis sans tête M4×6 dans la gorge : contact au fond, desserrer d’1/4 de tour, frein filet. Tirer fort pour vérifier.']),
            ('7. ÉCRANS (à deux personnes)', ['Visser A12 sur l’écran (4 vis M4, VESA 100). Accrocher A12 sur le bord supérieur de A13.', 'Bloquer avec la vis M6×8 + rondelle avant de lâcher l’écran. Régler inclinaison, rotation, puis pivots.']),
            ('8. FINITIONS', ['Clips P10 (mât) et P11 (bras) pour les câbles. Laisser du mou aux coudes et aux têtes.'])]
        y = 279
        for t, L in T_:
            s.text(18, y, t, 7.6, bold=True); y -= 4.4
            for l in L: s.text(22, y, l, 6.9); y -= 4
            y -= 3
        s.text(18, y - 1, 'SÉCURITÉ', 8, bold=True)
        for i, l in enumerate(('Charge maximale 9 kg par écran. Plateau en bois massif ou aggloméré d’au moins 18 mm (jamais de verre).', 'Ne pas tendre les deux bras latéraux vers l’avant : le coefficient de sécurité tombe à environ 1,5.', 'Revérifier tous les serrages après 1 semaine puis tous les 6 mois. Ne pas déplacer le support chargé.', 'Efforts calculés à la main, sans essai ni éléments finis ; soudures, plateau et fluage des patins plastiques non vérifiés.')): s.text(22, y - 5.5 - 4 * i, l, 6.9)
        s.text(290, 279, 'Couples de serrage', 7.6, bold=True)
        s.table(290, 276, (62, 48), [('Vis', 'Couple'), ('M6 colliers', '8 N·m'), ('M8 boulons étau', '20 N·m'), ('M8 pivots', '6–8 N·m (réglage)'), ('M8 inclinaison', '≈ 4 N·m, à la clé'), ('M10 passe-câble', '25 N·m'), ('M6 blocage QR', '3 N·m'), ('M4 rotation (A11)', 'contact puis −1/4 tour'), ('Vis VESA M4', '1,5 N·m')])
        s.close()
    print('OK', OUT)

if __name__ == '__main__': main()
