"""Generate the website's SVG illustrations (deterministic, standard library only).

Diagrams use the CSS classes defined in static/css/components.css (s-* for
palette, a-* for animation) and are inlined by app.inline_svg, so the page CSS
styles and animates them and honours prefers-reduced-motion.

Architecture diagrams encode the verified V4 specifications (layer widths,
heads, relation counts, parameter counts) taken from model/<key>/run_summary.json,
model/<key>/final_config.json and archive/source_code/common/nn_layers.py.
Relation illustrations are CONCEPTUAL: they show how each relation type connects
nodes, not real geographic edges.

Usage:  python scripts/build_svgs.py
"""
from __future__ import annotations

import math
import random
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "static" / "images"


def esc(s: str) -> str:
    return escape(s, quote=True)


def svg(view_w: int, view_h: int, body: str, title: str, uid: str) -> str:
    defs = (
        f'<defs>'
        f'<marker id="{uid}-arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M0,0 L10,5 L0,10 z" fill="#5E8A6B"/></marker>'
        f'<marker id="{uid}-arr-hi" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M0,0 L10,5 L0,10 z" fill="#27AE60"/></marker>'
        f'<radialGradient id="{uid}-glow"><stop offset="0" stop-color="#27AE60" stop-opacity="0.55"/>'
        f'<stop offset="1" stop-color="#27AE60" stop-opacity="0"/></radialGradient>'
        f'</defs>'
    )
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {view_w} {view_h}" '
            f'preserveAspectRatio="xMidYMid meet"><title>{esc(title)}</title>{defs}{body}</svg>\n')


def write(rel: str, content: str) -> None:
    p = IMG / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    print(f"wrote static/images/{rel} ({len(content) // 1024 + 1} KB)")


# ----------------------------------------------------------------- primitives
def line(x1, y1, x2, y2, cls="s-edge", d=None, draw=False, extra=""):
    length = math.hypot(x2 - x1, y2 - y1)
    style = []
    if draw:
        cls += " a-draw"
        style.append(f"--len:{length:.0f}")
    if d is not None:
        style.append(f"--d:{d:.2f}s")
    st = f' style="{";".join(style)}"' if style else ""
    return f'<line class="{cls}" x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}"{st}{extra}/>'


def circle(x, y, r, cls="s-node", d=None, anim="", extra=""):
    c = f"{cls} {anim}".strip()
    st = f' style="--d:{d:.2f}s"' if d is not None else ""
    return f'<circle class="{c}" cx="{x:.1f}" cy="{y:.1f}" r="{r}"{st}{extra}/>'


def text(x, y, s, cls="s-text-2", anchor="start", extra=""):
    return f'<text class="{cls}" x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}"{extra}>{esc(s)}</text>'


def box(x, y, w, h, title=None, sub=None, cls="s-box", tcls="s-text", scls="s-text-3", rx=10, d=None, sub2=None):
    st = f' style="--d:{d:.2f}s"' if d is not None else ""
    fade = " a-fade" if d is not None else ""
    out = [f'<g class="{fade.strip()}"{st}>' if fade else "<g>"]
    out.append(f'<rect class="{cls}" x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}"/>')
    cy = y + h / 2
    lines = [t for t in (title, sub, sub2) if t]
    offset = {1: [4], 2: [-3, 13], 3: [-10, 6, 20]}[len(lines)] if lines else []
    for i, t in enumerate(lines):
        c = tcls if i == 0 else scls
        out.append(text(x + w / 2, cy + offset[i], t, c, "middle"))
    out.append("</g>")
    return "".join(out)


def arrow(x1, y1, x2, y2, uid, hi=False, flow=False, d=None):
    cls = "s-arrow-hi" if hi else "s-arrow"
    if flow:
        cls += " a-flow"
    st = f' style="--d:{d:.2f}s"' if d is not None else ""
    m = f"{uid}-arr-hi" if hi else f"{uid}-arr"
    return (f'<path class="{cls}" d="M{x1:.1f},{y1:.1f} L{x2:.1f},{y2:.1f}" '
            f'marker-end="url(#{m})"{st}/>')


def curve(points, uid, hi=False, flow=False):
    (x1, y1), (cx, cy), (x2, y2) = points
    cls = ("s-arrow-hi" if hi else "s-arrow") + (" a-flow" if flow else "")
    m = f"{uid}-arr-hi" if hi else f"{uid}-arr"
    return f'<path class="{cls}" d="M{x1},{y1} Q{cx},{cy} {x2},{y2}" marker-end="url(#{m})"/>'


def signal(x1, y1, x2, y2, dur=3.0, begin=0.0, r=2.6):
    path = f"M{x1:.1f},{y1:.1f} L{x2:.1f},{y2:.1f}"
    begin, dur = round(begin, 2), round(dur, 2)
    return (f'<circle class="a-signal" r="{r}" fill="#9CF0BF" opacity="0">'
            f'<animateMotion dur="{dur}s" begin="{begin}s" repeatCount="indefinite" path="{path}"/>'
            f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.15;0.8;1" dur="{dur}s" '
            f'begin="{begin}s" repeatCount="indefinite"/></circle>')


def diamond(x, y, s, cls="s-node-hub", d=None):
    st = f' style="--d:{d:.2f}s"' if d is not None else ""
    pts = f"{x},{y - s} {x + s},{y} {x},{y + s} {x - s},{y}"
    a = " a-pop" if d is not None else ""
    return f'<polygon class="{cls}{a}" points="{pts}"{st}/>'


def hexagon(x, y, s, cls="s-node-hub", d=None):
    pts = " ".join(f"{x + s * math.cos(math.radians(60 * i + 30)):.1f},{y + s * math.sin(math.radians(60 * i + 30)):.1f}"
                   for i in range(6))
    st = f' style="--d:{d:.2f}s"' if d is not None else ""
    a = " a-pop" if d is not None else ""
    return f'<polygon class="{cls}{a}" points="{pts}"{st}/>'


def feature_stripes(x, y, w, h, n=11, d=None):
    """Input feature vector drawn as 11 group bands (heights ∝ group sizes)."""
    sizes = [13, 61, 80, 116, 137, 19, 11, 10, 147, 41, 12]  # V4 feature_manifest group counts
    total = sum(sizes)
    out = [f'<rect class="s-box" x="{x}" y="{y}" width="{w}" height="{h}" rx="8"/>']
    cy = y + 6
    inner = h - 12
    shades = ["#1C5E36", "#168344", "#1F9C55", "#27AE60", "#1A7A43", "#2C8F57", "#3AA86B",
              "#245B35", "#1E7040", "#2FA062", "#4E7D5C"]
    for i, s in enumerate(sizes):
        hh = inner * s / total
        st = f' style="--d:{(d or 0) + i * 0.05:.2f}s"' if d is not None else ""
        cls = ' class="a-fade"' if d is not None else ""
        out.append(f'<rect{cls}{st} x="{x + 6}" y="{cy:.1f}" width="{w - 12}" height="{max(hh - 1.2, 1):.1f}" rx="2" fill="{shades[i]}"/>')
        cy += hh
    return "".join(out)


# ------------------------------------------------------------------- branding
def build_logo() -> None:
    nodes = [(16, 6), (27, 12), (27, 24), (16, 30), (5, 24), (5, 12)]
    edges = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0)]
    body = ['<rect x="0.5" y="0.5" width="35" height="35" rx="9" fill="#111511" stroke="#2A352C"/>']
    for a, b in edges:
        body.append(f'<line x1="{nodes[a][0]}" y1="{nodes[a][1]}" x2="{nodes[b][0]}" y2="{nodes[b][1]}" stroke="#2F6A43" stroke-width="1.6"/>')
    for n in nodes:
        body.append(f'<line x1="18" y1="18" x2="{n[0]}" y2="{n[1]}" stroke="#168344" stroke-width="1.3"/>')
    for x, y in nodes:
        body.append(f'<circle cx="{x}" cy="{y}" r="2.6" fill="#1D251F" stroke="#27AE60" stroke-width="1.4"/>')
    body.append('<circle cx="18" cy="18" r="4.2" fill="#27AE60"/>')
    logo = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 36 36"><title>PGI Hybrid GNN</title>'
            + "".join(body).replace('x1="18" y1="18"', 'x1="16" y1="18"').replace('cx="18" cy="18"', 'cx="16" cy="18"')
            + "</svg>\n")
    write("branding/logo.svg", logo)
    write("branding/favicon.svg", logo)


# ---------------------------------------------------------------- hero network
def _network(seed: int, w: int, h: int, clusters: int, per: int, spread: float):
    rnd = random.Random(seed)
    centers = []
    for i in range(clusters):
        ang = 2 * math.pi * i / clusters + rnd.uniform(-0.3, 0.3)
        rad = min(w, h) * rnd.uniform(0.22, 0.34)
        centers.append((w / 2 + rad * math.cos(ang) * 1.15, h / 2 + rad * math.sin(ang)))
    nodes, groups = [], []
    for ci, (cx, cy) in enumerate(centers):
        for _ in range(per):
            for _try in range(30):
                x = cx + rnd.gauss(0, spread)
                y = cy + rnd.gauss(0, spread * 0.8)
                if 24 < x < w - 24 and 24 < y < h - 24 and all(math.hypot(x - a, y - b) > 22 for a, b in nodes):
                    break
            nodes.append((x, y))
            groups.append(ci)
    edges = set()
    for i, (x, y) in enumerate(nodes):
        dists = sorted((math.hypot(x - a, y - b), j) for j, (a, b) in enumerate(nodes) if j != i)
        for _, j in dists[:2]:
            edges.add(tuple(sorted((i, j))))
    return centers, nodes, groups, sorted(edges), rnd


def build_hero() -> None:
    w, h = 620, 480
    centers, nodes, groups, edges, rnd = _network(7, w, h, clusters=5, per=9, spread=42)
    uid = "hero"
    body = []
    # soft regions
    for i, (cx, cy) in enumerate(centers):
        body.append(f'<circle class="a-fade" style="--d:{0.1 * i:.2f}s" cx="{cx:.0f}" cy="{cy:.0f}" r="78" fill="url(#{uid}-glow)" opacity="0.35"/>')
    # hub connections (district hubs at cluster centres)
    for i, (x, y) in enumerate(nodes):
        cx, cy = centers[groups[i]]
        body.append(line(cx, cy, x, y, "s-edge-dash", d=0.6 + 0.01 * i, draw=True, extra=' opacity="0.35"'))
    for k, (a, b) in enumerate(edges):
        cls = "s-edge-hi" if groups[a] != groups[b] else "s-edge"
        body.append(line(*nodes[a], *nodes[b], cls, d=0.3 + 0.012 * k, draw=True,
                         extra=' opacity="0.55"' if cls == "s-edge-hi" else ""))
    for i, (cx, cy) in enumerate(centers):
        body.append(diamond(cx, cy, 8, d=0.2 + 0.1 * i))
    glow_nodes = set(rnd.sample(range(len(nodes)), 9))
    for i, (x, y) in enumerate(nodes):
        cls = "s-node"
        anim = "a-pop"
        body.append(circle(x, y, 5.2 if i not in glow_nodes else 6, cls, d=0.05 * (i % 15), anim=anim))
        if i in glow_nodes:
            body.append(f'<circle class="s-node a-glow" cx="{x:.1f}" cy="{y:.1f}" r="6" style="--d:{1.5 + (i % 7) * 0.45:.2f}s" fill-opacity="0.9"/>')
            body.append(f'<circle class="a-pulse" cx="{x:.1f}" cy="{y:.1f}" r="11" fill="none" stroke="#27AE60" stroke-width="1" style="--d:{(i % 5) * 0.6:.2f}s"/>')
    for k, (a, b) in enumerate(rnd.sample(edges, 14)):
        (x1, y1), (x2, y2) = nodes[a], nodes[b]
        if k % 2:
            x1, y1, x2, y2 = x2, y2, x1, y1
        body.append(signal(x1, y1, x2, y2, dur=2.6 + (k % 4) * 0.5, begin=1.2 + k * 0.35))
    write("architecture/hero_network.svg", svg(w, h, "".join(body), "Animated graph of connected regions with district hubs", uid))


def build_vision() -> None:
    w, h = 620, 420
    centers, nodes, groups, edges, rnd = _network(21, w, h, clusters=6, per=7, spread=36)
    uid = "vis"
    body = []
    state = (w / 2, h / 2)
    for i, (cx, cy) in enumerate(centers):
        body.append(line(*state, cx, cy, "s-edge-hi", d=0.8 + 0.1 * i, draw=True, extra=' opacity="0.5"'))
    for i, (x, y) in enumerate(nodes):
        cx, cy = centers[groups[i]]
        body.append(line(cx, cy, x, y, "s-edge-dash", d=0.5, draw=True, extra=' opacity="0.3"'))
    for k, (a, b) in enumerate(edges):
        body.append(line(*nodes[a], *nodes[b], "s-edge", d=0.2 + 0.01 * k, draw=True))
    body.append(hexagon(*state, 13, d=1.0))
    for i, (cx, cy) in enumerate(centers):
        body.append(diamond(cx, cy, 8, d=0.6 + 0.08 * i))
        body.append(signal(cx, cy, *state, dur=3.4, begin=1.6 + i * 0.5))
    for i, (x, y) in enumerate(nodes):
        body.append(circle(x, y, 5, "s-node", d=0.04 * i, anim="a-pop"))
        if i % 5 == 0:
            body.append(f'<circle class="s-node a-glow" cx="{x:.1f}" cy="{y:.1f}" r="5" style="--d:{(i % 9) * 0.4:.2f}s"/>')
    write("general/vision_network.svg", svg(w, h, "".join(body), "Connected regional network with district and state hubs", uid))


# ------------------------------------------------------------ message passing
def build_message_passing() -> None:
    w, h = 640, 360
    uid = "mp"
    v = (300, 170)
    nbrs = [(150, 70, "s-edge-hi", "contiguity"), (130, 190, "s-edge-hi", "spatial kNN"),
            (180, 300, "s-edge-dash", "similarity"), (330, 40, "s-edge-dash", "similarity"),
            (420, 300, "s-edge", "temporal"), (230, 120, "s-edge-hi", "contiguity")]
    hub = (430, 90)
    body = [f'<circle cx="{v[0]}" cy="{v[1]}" r="120" fill="url(#{uid}-glow)" opacity="0.35"/>']
    for i, (x, y, cls, lab) in enumerate(nbrs):
        body.append(line(x, y, *v, cls, d=0.2 + 0.12 * i, draw=True))
    body.append(line(*hub, *v, "s-edge-dash", d=0.9, draw=True))
    # second-hop neighbours (dim)
    for (x, y, *_), (dx, dy) in zip(nbrs[:4], [(-60, -20), (-60, 30), (-50, 30), (40, -25)]):
        body.append(line(x, y, x + dx, y + dy, "s-edge", extra=' opacity="0.45"'))
        body.append(circle(x + dx, y + dy, 5, "s-node-dim"))
    for i, (x, y, cls, lab) in enumerate(nbrs):
        body.append(circle(x, y, 9, "s-node", d=0.1 * i, anim="a-pop"))
        body.append(text(x, y + (24 if y > v[1] else -16), lab, "s-text-3", "middle"))
        body.append(signal(x, y, *v, dur=2.8, begin=1.0 + 0.3 * i, r=3.2))
    body.append(diamond(*hub, 11, d=0.7))
    body.append(text(hub[0] + 18, hub[1] + 4, "district hub", "s-text-3"))
    body.append(signal(*hub, *v, dur=2.8, begin=2.6, r=3.2))
    body.append(f'<circle class="a-pulse" cx="{v[0]}" cy="{v[1]}" r="26" fill="none" stroke="#27AE60" stroke-width="1.2"/>')
    body.append(circle(*v, 15, "s-node a-glow", d=1.4))
    body.append(text(v[0], v[1] + 4, "v", "s-text", "middle"))
    # embedding vector
    ex, ey = 500, 150
    body.append(arrow(v[0] + 22, v[1], ex - 10, ey + 22, uid, hi=True, flow=True))
    for i in range(6):
        hh = [30, 18, 40, 24, 34, 14][i]
        body.append(f'<rect class="a-pop" style="--d:{1.8 + 0.08 * i:.2f}s" x="{ex + i * 18}" y="{ey + 44 - hh}" width="12" height="{hh}" rx="2" fill="#27AE60" opacity="{0.45 + 0.09 * i:.2f}"/>')
    body.append(text(ex + 50, ey + 64, "updated embedding hᵥ", "s-text-2", "middle"))
    # steps
    steps = ["1  Neighbours send messages", "2  Aggregate (mean or attention)", "3  Update with own features"]
    for i, s in enumerate(steps):
        body.append(text(470, 250 + i * 22, s, "s-text-hi" if i == 1 else "s-text-3"))
    write("architecture/message_passing.svg",
          svg(w, h, "".join(body), "Message passing: a region aggregates information from connected regions", uid))


# ------------------------------------------------------- relation illustrations
REL_NODES = [  # x, y, state, district, infra, terrain, scheduled
    (40, 50, "A", "A1", "a", "h", True), (82, 34, "A", "A1", "b", "h", True),
    (70, 82, "A", "A1", "a", "l", False), (114, 62, "A", "A1", "c", "l", False),
    (40, 128, "A", "A2", "b", "l", False), (84, 114, "A", "A2", "c", "l", False),
    (122, 142, "A", "A2", "a", "l", False),
    (178, 46, "B", "B1", "c", "h", True), (220, 32, "B", "B1", "a", "h", True),
    (252, 74, "B", "B1", "b", "h", False), (200, 86, "B", "B1", "c", "l", False),
    (178, 130, "B", "B2", "a", "l", False), (224, 120, "B", "B2", "b", "l", False),
    (254, 144, "B", "B2", "a", "l", False),
]
R1_EDGES = [(0, 1), (0, 2), (1, 3), (2, 3), (2, 4), (2, 5), (3, 5), (4, 5), (5, 6), (3, 7), (6, 11),
            (7, 8), (7, 10), (8, 9), (9, 10), (10, 11), (10, 12), (11, 12), (12, 13), (9, 12)]
INFRA_FILL = {"a": "#27AE60", "b": "#1A7A43", "c": "#3E5E47"}


def _rel_base(uid: str, show_districts=True) -> list[str]:
    b = []
    if show_districts:
        for name, (x, y, ww, hh) in {"A1": (18, 14, 120, 86), "A2": (18, 98, 122, 62),
                                     "B1": (160, 14, 112, 92), "B2": (160, 104, 112, 58)}.items():
            b.append(f'<rect class="s-region" x="{x}" y="{y}" width="{ww}" height="{hh}" rx="14"/>')
            b.append(text(x + 6, y + 11, name, "s-text-3"))
    b.append('<line x1="150" y1="8" x2="150" y2="164" stroke="#78827A" stroke-dasharray="3 4" stroke-width="1"/>')
    b.append(text(146, 164, "state A", "s-text-3", "end"))
    b.append(text(154, 164, "state B", "s-text-3", "start"))
    return b


def _rel_nodes(highlight=(), dim=(), fills=None, rings=(), tri=()) -> list[str]:
    out = []
    for i, (x, y, *_r) in enumerate(REL_NODES):
        cls = "s-node-hi" if i in highlight else ("s-node-dim" if i in dim else "s-node")
        style = f"--d:{0.03 * i:.2f}s" + (f";fill:{fills[i]}" if fills else "")
        out.append(f'<circle class="{cls} a-pop" cx="{x}" cy="{y}" r="6.5" style="{style}"/>')
        if i in rings:
            out.append(f'<circle cx="{x}" cy="{y}" r="10" fill="none" stroke="#D2A84E" stroke-width="1.3"/>')
        if i in tri:
            out.append(f'<path d="M{x - 5},{y - 9} l5,-7 l5,7 z" fill="#8FB89C" opacity="0.85"/>')
    return out


def build_relations() -> None:
    P = {i: (n[0], n[1]) for i, n in enumerate(REL_NODES)}
    W, H = 280, 170

    def edges_svg(pairs, cls="s-edge-hi", base_d=0.3):
        return [line(*P[a], *P[b], cls, d=base_d + 0.05 * k, draw=True) for k, (a, b) in enumerate(pairs)]

    # R1 contiguity
    b = _rel_base("r1") + edges_svg(R1_EDGES) + _rel_nodes()
    write("architecture/relations/r1_contiguity.svg", svg(W, H, "".join(b), "R1 contiguity: regions that share a border", "r1"))

    # R2 spatial kNN — focal node and its nearest neighbours
    focal = 5
    near = sorted((math.dist(P[focal], P[j]), j) for j in P if j != focal)[:5]
    b = _rel_base("r2", show_districts=False)
    b.append(f'<circle cx="{P[focal][0]}" cy="{P[focal][1]}" r="{near[-1][0] + 6:.0f}" fill="none" stroke="#27AE60" stroke-dasharray="2 4" opacity="0.6"/>')
    b += [line(*P[focal], *P[j], "s-edge-hi", d=0.3 + 0.1 * k, draw=True) for k, (_, j) in enumerate(near)]
    b += _rel_nodes(highlight=(focal,))
    b.append(text(P[focal][0] + 8, P[focal][1] + 22, "k nearest", "s-text-hi"))
    write("architecture/relations/r2_spatial_knn.svg", svg(W, H, "".join(b), "R2 spatial kNN: nearest regions by distance", "r2"))

    # R3 administrative hierarchy
    hubs = {"A1": (78, 62), "A2": (80, 128), "B1": (214, 62), "B2": (216, 132)}
    states = {"A": (78, 96), "B": (214, 98)}
    b = _rel_base("r3")
    for i, n in enumerate(REL_NODES):
        b.append(line(*P[i], *hubs[n[3]], "s-edge-dash", d=0.2 + 0.03 * i, draw=True))
    for k, (dn, (hx, hy)) in enumerate(hubs.items()):
        sx, sy = states[dn[0]]
        b.append(line(hx, hy, sx, sy, "s-edge-hi", d=0.8 + 0.1 * k, draw=True))
    b += _rel_nodes(dim=tuple(range(14)))
    for k, (hx, hy) in enumerate(hubs.values()):
        b.append(diamond(hx, hy, 8, d=0.5 + 0.08 * k))
    for k, (sx, sy) in enumerate(states.values()):
        b.append(hexagon(sx, sy, 10, d=0.9 + 0.1 * k))
    write("architecture/relations/r3_admin_hierarchy.svg", svg(W, H, "".join(b), "R3 administrative hierarchy: units to district hubs to state hubs", "r3"))

    # R4 cross-state
    cross = [(3, 7), (6, 11), (3, 10), (5, 11)]
    b = _rel_base("r4") + [line(*P[a], *P[c], "s-edge", extra=' opacity="0.35"') for a, c in R1_EDGES if (REL_NODES[a][2] == REL_NODES[c][2])]
    b += edges_svg(cross)
    b += _rel_nodes(highlight=(3, 7, 6, 11, 10, 5))
    write("architecture/relations/r4_cross_state.svg", svg(W, H, "".join(b), "R4 cross-state: neighbours on the other side of a state border", "r4"))

    # R5 infrastructure similarity (same profile, different district)
    fills = [INFRA_FILL[n[4]] for n in REL_NODES]
    sim = [(0, 8), (2, 11), (6, 13), (1, 12), (4, 9), (3, 10), (5, 7)]
    b = _rel_base("r5") + edges_svg(sim, "s-edge-hi") + _rel_nodes(fills=fills)
    for k, (key, lab) in enumerate((("a", "profile 1"), ("b", "profile 2"), ("c", "profile 3"))):
        b.append(f'<circle cx="{20 + k * 78}" cy="8" r="4" fill="{INFRA_FILL[key]}"/>')
        b.append(text(28 + k * 78, 11, lab, "s-text-3"))
    write("architecture/relations/r5_infra_similarity.svg", svg(W, H + 6, "".join(b), "R5 infrastructure similarity: similar service profiles in different districts", "r5"))

    # R6 terrain & climate similarity
    hilly = [i for i, n in enumerate(REL_NODES) if n[5] == "h"]
    sim6 = [(0, 7), (1, 8), (1, 9), (0, 1), (2, 11), (4, 13), (5, 12)]
    b = _rel_base("r6") + edges_svg(sim6) + _rel_nodes(highlight=tuple(hilly), tri=tuple(hilly))
    write("architecture/relations/r6_terrain_climate.svg", svg(W, H, "".join(b), "R6 terrain and climate similarity", "r6"))

    # R7 governance regime (scheduled / PESA, same or touching district)
    sched = [i for i, n in enumerate(REL_NODES) if n[6]]
    gov = [(0, 1), (7, 8), (1, 7), (0, 7)]
    b = _rel_base("r7") + edges_svg(gov) + _rel_nodes(highlight=tuple(sched), rings=tuple(sched))
    b.append('<circle cx="22" cy="8" r="4" fill="none" stroke="#D2A84E" stroke-width="1.3"/>')
    b.append(text(30, 11, "Scheduled Area / PESA status", "s-text-3"))
    write("architecture/relations/r7_governance.svg", svg(W, H + 6, "".join(b), "R7 governance regime: shared Scheduled Area or PESA status nearby", "r7"))

    # R8 temporal
    b = []
    years = [(50, "2021"), (140, "2022"), (230, "2023")]
    ys = [45, 90, 135]
    for xi, (x, yr) in enumerate(years):
        b.append(f'<rect class="s-region" x="{x - 34}" y="18" width="68" height="140" rx="12"/>')
        b.append(text(x, 14, yr, "s-text-hi", "middle"))
        for yi, y in enumerate(ys):
            b.append(f'<circle class="{"s-node-hi" if yi == 1 else "s-node"} a-pop" cx="{x}" cy="{y}" r="7" style="--d:{0.1 * xi + 0.05 * yi:.2f}s"/>')
            if xi == 0:
                b.append(text(x - 14, y + 4, "ABC"[yi], "s-text-3", "end"))
    for xi in range(2):
        for yi, y in enumerate(ys):
            b.append(line(years[xi][0] + 9, y, years[xi + 1][0] - 9, y, "s-edge-hi" if yi == 1 else "s-edge",
                          d=0.4 + 0.15 * xi + 0.05 * yi, draw=True))
    b.append(text(140, 168, "same unit linked across consecutive years", "s-text-3", "middle"))
    write("architecture/relations/r8_temporal.svg", svg(W, H + 4, "".join(b), "R8 temporal: the same unit linked across consecutive years", "r8"))


# -------------------------------------------------------------- hierarchy
def build_hierarchy() -> None:
    w, h = 640, 318
    uid = "hier"
    body = []
    state = (320, 40)
    dists = [(110, 140), (250, 140), (390, 140), (530, 140)]
    units = []
    for di, (dx, dy) in enumerate(dists):
        for k in range(4):
            units.append((dx - 48 + k * 32, 240, di))
    for i, (x, y, di) in enumerate(units):
        body.append(line(x, y, *dists[di], "s-edge-dash", d=0.3 + 0.03 * i, draw=True))
    for k, (dx, dy) in enumerate(dists):
        body.append(line(dx, dy, *state, "s-edge-hi", d=0.9 + 0.1 * k, draw=True))
    for i in range(len(units) - 1):
        x1, y1, d1 = units[i]
        x2, y2, d2 = units[i + 1]
        cls = "s-edge-hi" if d1 != d2 else "s-edge"
        body.append(line(x1, y1, x2, y2, cls, extra=' opacity="0.6"'))
    for i, (x, y, di) in enumerate(units):
        body.append(circle(x, y, 8, "s-node", d=0.04 * i, anim="a-pop"))
        body.append(signal(x, y, *dists[di], dur=3.0, begin=1.5 + 0.2 * (i % 4) + 0.1 * di, r=2.4))
    for k, (dx, dy) in enumerate(dists):
        body.append(diamond(dx, dy, 13, d=0.6 + 0.1 * k))
        body.append(signal(dx, dy, *state, dur=3.0, begin=2.6 + 0.3 * k, r=2.6))
    body.append(hexagon(*state, 18, d=1.1))
    body.append(text(state[0] + 30, state[1] + 4, "state hub", "s-text-hi"))
    body.append(text(dists[-1][0] + 22, dists[-1][1] + 4, "district hubs", "s-text-hi"))
    body.append(text(320, 274, "unit-year nodes (sub-district / block)", "s-text-3", "middle"))
    body.append(text(320, 300, "highlighted links: neighbouring units in different districts stay connected through R1/R2", "s-text-hi", "middle"))
    write("architecture/hierarchy.svg", svg(w, h, "".join(body), "Administrative hierarchy: unit nodes, district hubs and a state hub", uid))


# --------------------------------------------------------- table -> graph
def build_table_to_graph() -> None:
    w, h = 700, 300
    uid = "t2g"
    body = []
    tx, ty, cw, rh = 20, 40, 44, 38
    headers = ["unit", "infra", "terrain", "econ", "…"]
    rows = ["A", "B", "C", "D", "E"]
    shades = ["#1C5E36", "#27AE60", "#245B35", "#1A7A43", "#3E5E47"]
    rnd = random.Random(4)
    for ci, hd in enumerate(headers):
        body.append(text(tx + 30 + ci * cw + (16 if ci else 0), ty - 10, hd, "s-text-3", "middle"))
    for ri, r in enumerate(rows):
        y = ty + ri * rh
        body.append(f'<g class="a-fade" style="--d:{0.1 * ri:.2f}s">')
        body.append(f'<rect class="s-box" x="{tx}" y="{y}" width="250" height="{rh - 6}" rx="7"/>')
        body.append(text(tx + 26, y + 21, r, "s-text", "middle"))
        for ci in range(1, 4):
            body.append(f'<rect x="{tx + 30 + ci * cw}" y="{y + 9}" width="32" height="14" rx="3" fill="{rnd.choice(shades)}" opacity="0.9"/>')
        body.append(text(tx + 30 + 4 * cw + 16, y + 21, "647", "s-text-3", "middle"))
        body.append("</g>")
    body.append(text(tx + 125, ty + 5 * rh + 12, "a table: each row is one region-year", "s-text-3", "middle"))
    body.append(arrow(292, 135, 372, 135, uid, hi=True, flow=True))
    body.append(text(332, 122, "rows → nodes", "s-text-hi", "middle"))
    body.append(text(332, 156, "relations → edges", "s-text-hi", "middle"))
    pos = {"A": (450, 70), "B": (540, 60), "C": (500, 150), "D": (620, 140), "E": (560, 240)}
    E = [("A", "B", "s-edge-hi"), ("A", "C", "s-edge-hi"), ("B", "C", "s-edge-dash"), ("B", "D", "s-edge-hi"),
         ("C", "D", "s-edge-hi"), ("C", "E", "s-edge-dash"), ("D", "E", "s-edge-hi"), ("A", "E", "s-edge-dash")]
    for k, (a, b2, cls) in enumerate(E):
        body.append(line(*pos[a], *pos[b2], cls, d=0.9 + 0.1 * k, draw=True))
    for k, (n, (x, y)) in enumerate(pos.items()):
        body.append(circle(x, y, 15, "s-node", d=0.7 + 0.08 * k, anim="a-pop"))
        body.append(text(x, y + 4, n, "s-text", "middle"))
    body.append(f'<line x1="430" y1="282" x2="456" y2="282" class="s-edge-hi"/>')
    body.append(text(462, 286, "geographic / admin", "s-text-3"))
    body.append(f'<line x1="580" y1="282" x2="606" y2="282" class="s-edge-dash"/>')
    body.append(text(612, 286, "similarity", "s-text-3"))
    write("architecture/table_to_graph.svg", svg(w, h, "".join(body), "From a table of regions to a graph of connected regions", uid))


# ----------------------------------------------------------- architectures
def chip(x, y, s, cls="s-box-hi", tcls="s-text-hi", w=None):
    w = w or (len(s) * 6.4 + 16)
    return (f'<rect class="{cls}" x="{x}" y="{y}" width="{w:.0f}" height="20" rx="10"/>'
            + text(x + w / 2, y + 14, s, tcls, "middle"))


def build_hybrid_framework() -> None:
    w, h = 900, 400
    uid = "hyb"
    b = []
    b.append(text(20, 26, "GENERAL PROPOSED FRAMEWORK", "s-text-3"))
    # inputs
    b.append(feature_stripes(30, 60, 70, 230, d=0.1))
    b.append(text(65, 310, "region features x", "s-text-2", "middle"))
    b.append(text(65, 326, "(own characteristics)", "s-text-3", "middle"))
    # graph context mini
    gx, gy = 190, 310
    pts = [(gx, gy), (gx + 40, gy - 22), (gx + 46, gy + 26), (gx - 34, gy + 30), (gx - 40, gy - 20)]
    for p in pts[1:]:
        b.append(line(*pts[0], *p, "s-edge-hi", d=0.4, draw=True))
    for k, p in enumerate(pts):
        b.append(circle(*p, 7 if k else 9, "s-node-hi" if k == 0 else "s-node", d=0.3 + 0.05 * k, anim="a-pop"))
    b.append(text(gx + 6, gy + 56, "connected regions N(v)", "s-text-3", "middle"))
    # branches
    b.append(box(260, 50, 220, 90, "Feature branch", "MLP on the region's own data", cls="s-box", d=0.4,
                 sub2="what the region is"))
    b.append(box(260, 210, 220, 110, "Graph branch", "message passing over 8 relations", cls="s-box-hi", d=0.6,
                 sub2="where and with whom it sits"))
    b.append(arrow(100, 120, 254, 95, uid, flow=True))
    b.append(arrow(100, 200, 254, 245, uid, flow=True))
    b.append(arrow(220, 300, 254, 290, uid, hi=True, flow=True))
    # fusion
    b.append(box(540, 140, 130, 90, "Fusion", "gate or concat", cls="s-box-hi", d=0.8))
    b.append(arrow(480, 95, 534, 165, uid, flow=True))
    b.append(arrow(480, 265, 534, 205, uid, hi=True, flow=True))
    # heads
    b.append(box(720, 90, 160, 60, "Main head", "overall PGI (z)", d=1.0))
    b.append(box(720, 170, 160, 60, "Auxiliary heads", "6 PGI categories", d=1.1))
    b.append(arrow(670, 175, 714, 125, uid, flow=True))
    b.append(arrow(670, 190, 714, 200, uid, flow=True))
    b.append(box(700, 280, 180, 70, "Human review", "estimate + uncertainty", cls="s-box-amber", tcls="s-text", d=1.3,
                 sub2="field verification first"))
    b.append(arrow(800, 150, 800, 160, uid))
    b.append(arrow(800, 232, 800, 274, uid, flow=True))
    b.append(text(540, 260, "GAT_MLP_Fusion: sigmoid gate", "s-text-3"))
    b.append(text(540, 276, "GraphSage_MLP: concatenation", "s-text-3"))
    write("architecture/hybrid_framework.svg",
          svg(w, h, "".join(b), "General hybrid framework: feature branch and graph branch fused into prediction heads", uid))


def neuron_column(x, y_top, n_show, spacing, label, d):
    out = []
    ys = [y_top + i * spacing for i in range(n_show)]
    for i, y in enumerate(ys):
        if i == n_show // 2:
            out.append(text(x, y + 4, "⋮", "s-text-3", "middle"))
            continue
        out.append(f'<circle class="s-neuron a-pop" cx="{x}" cy="{y}" r="7" style="--d:{d + 0.03 * i:.2f}s"/>')
    out.append(text(x, ys[-1] + 26, label, "s-text-hi", "middle"))
    return out, ys


def build_ridge() -> None:
    w, h = 820, 300
    uid = "ridge"
    b = [text(20, 24, "RIDGE · REGULARISED LINEAR MODEL", "s-text-3")]
    b.append(feature_stripes(30, 50, 66, 200, d=0.1))
    b.append(text(63, 272, "x ∈ ℝ⁶⁴⁷", "s-text-2", "middle"))
    b.append(text(63, 288, "647 features", "s-text-3", "middle"))
    b.append(box(140, 95, 170, 90, "Pre-processing", "median impute", sub2="standardise (train fold)", d=0.3))
    b.append(arrow(98, 140, 134, 140, uid, flow=True))
    # weights fan
    b.append(box(360, 70, 210, 140, None, cls="s-box-hi", d=0.5))
    b.append(text(465, 104, "ŷ = w · x + b", "s-text", "middle"))
    for i in range(9):
        y = 125 + i * 7
        wlen = [60, 22, 40, 12, 50, 30, 18, 44, 26][i]
        b.append(f'<rect class="a-fade" style="--d:{0.6 + 0.05 * i:.2f}s" x="{465 - wlen / 2:.0f}" y="{y}" width="{wlen}" height="4" rx="2" fill="#27AE60" opacity="0.75"/>')
    b.append(text(465, 200, "647 weights + 1 intercept", "s-text-3", "middle"))
    b.append(arrow(310, 140, 354, 140, uid, flow=True))
    b.append(box(360, 228, 210, 46, "L2 penalty α‖w‖²", "α chosen by cross-validation", cls="s-box", d=0.7))
    b.append(box(620, 105, 170, 70, "Prediction", "overall PGI (z-score)", cls="s-box", d=0.8))
    b.append(arrow(570, 140, 614, 140, uid, hi=True, flow=True))
    b.append(chip(640, 200, "648 parameters"))
    b.append(chip(640, 228, "no graph input", cls="s-box", tcls="s-text-3", w=130))
    write("models/ridge.svg", svg(w, h, "".join(b), "Ridge regression architecture: 647 features through one regularised linear layer", uid))


def build_mlp() -> None:
    w, h = 860, 360
    uid = "mlp"
    b = [text(20, 24, "MLP · FEATURE-ONLY NEURAL BASELINE", "s-text-3")]
    b.append(feature_stripes(30, 60, 66, 230, d=0.1))
    b.append(text(63, 312, "x ∈ ℝ⁶⁴⁷", "s-text-2", "middle"))
    xs = [190, 320, 450]
    cols = []
    for k, x in enumerate(xs):
        b.append(f'<rect class="s-box a-fade" style="--d:{0.25 + 0.15 * k:.2f}s" x="{x - 50}" y="50" width="100" height="250" rx="12"/>')
        nodes, ys = neuron_column(x, 75, 9, 24, f"hidden {k + 1} · 192", 0.3 + 0.15 * k)
        b += nodes
        cols.append(ys)
    for k in range(2):
        for i, y1 in enumerate(cols[k]):
            if i == 4:
                continue
            for j, y2 in enumerate(cols[k + 1]):
                if j == 4 or (i + j) % 3:
                    continue
                b.append(f'<line class="s-wire" x1="{xs[k] + 7}" y1="{y1}" x2="{xs[k + 1] - 7}" y2="{y2}"/>')
    b.append(arrow(98, 175, 134, 175, uid, flow=True))
    b.append(text(320, 336, "each layer: Linear → LayerNorm → ReLU → Dropout", "s-text-3", "middle"))
    b.append(box(560, 70, 270, 66, "Main head  192 → 1", "overall PGI score (z)", cls="s-box-hi", d=0.9))
    b.append(box(560, 160, 270, 66, "Auxiliary head  192 → 6", "outcome · ECT · IFSE · SSCP · DL · GP", d=1.0))
    b.append(arrow(502, 150, 554, 105, uid, hi=True, flow=True))
    b.append(arrow(502, 190, 554, 193, uid, flow=True))
    b.append(box(560, 250, 270, 52, "loss = MSE(main) + 0.3 × MSE(aux)", "aux masked to 2021–22 eligible rows", cls="s-box-amber", tcls="s-text-2", d=1.1))
    b.append(chip(700, 20, "201,031 parameters"))
    write("models/mlp.svg", svg(w, h, "".join(b), "MLP architecture: three hidden layers of width 192 with main and auxiliary heads", uid))


def _mini_graph(cx, cy, widths, d):
    out = []
    pts = [(cx - 40, cy - 22), (cx - 44, cy + 18), (cx + 2, cy - 36), (cx + 40, cy - 14), (cx + 34, cy + 26)]
    for (x, y), wd in zip(pts, widths):
        out.append(f'<line x1="{x}" y1="{y}" x2="{cx}" y2="{cy}" stroke="#27AE60" stroke-width="{wd}" opacity="0.8" class="a-fade" style="--d:{d:.2f}s"/>')
        out.append(circle(x, y, 5, "s-node", d=d, anim="a-pop"))
    out.append(circle(cx, cy, 7, "s-node-hi", d=d + 0.1, anim="a-pop"))
    return out


def _relation_lanes(x, y, d, weights=None):
    out = []
    for i in range(8):
        yy = y + i * 13
        out.append(text(x, yy + 4, f"R{i + 1}", "s-text-3"))
        ln = 70 if weights is None else 70
        out.append(f'<rect class="a-fade" style="--d:{d + 0.04 * i:.2f}s" x="{x + 22}" y="{yy - 3}" width="{ln}" height="6" rx="3" fill="#1A7A43"/>')
    return out


def build_gat() -> None:
    w, h = 940, 420
    uid = "gat"
    b = [text(20, 24, "GAT_MLP_FUSION · RELATIONAL GATv2 + MLP WITH SIGMOID GATE", "s-text-3")]
    b.append(feature_stripes(30, 110, 60, 200, d=0.1))
    b.append(text(60, 332, "x ∈ ℝ⁶⁴⁷", "s-text-2", "middle"))
    # graph branch (top)
    b.append(box(130, 50, 140, 70, "Input projection", "Linear 647→64", sub2="LayerNorm · ReLU", d=0.3))
    b.append(box(310, 40, 190, 150, None, cls="s-box-hi", d=0.45))
    b.append(text(405, 60, "Relational GATv2 × 2", "s-text", "middle"))
    b.append(text(405, 76, "per relation: 4 heads × 16", "s-text-3", "middle"))
    b += _relation_lanes(330, 96, 0.6)
    b += _mini_graph(455, 130, [3.2, 1.0, 2.2, 0.8, 1.6], 0.7)
    b.append(text(455, 182, "attention α per edge", "s-text-3", "middle"))
    b.append(box(540, 60, 150, 76, "Relation attention", "β = softmax over", sub2="8 relations (per node)", d=0.8))
    b.append(text(615, 152, "+ residual, edge attrs (2-d)", "s-text-3", "middle"))
    b.append(text(615, 166, "edge dropout 0.1", "s-text-3", "middle"))
    b.append(arrow(92, 160, 124, 95, uid, hi=True, flow=True))
    b.append(arrow(270, 85, 304, 95, uid, hi=True, flow=True))
    b.append(arrow(500, 100, 534, 100, uid, hi=True, flow=True))
    # mlp branch (bottom)
    b.append(box(130, 270, 370, 70, "MLP branch  2 × [Linear · LayerNorm · ReLU · Dropout]", "647 → 64 → 64", d=0.5))
    b.append(arrow(92, 260, 124, 300, uid, flow=True))
    # gate
    b.append(box(720, 150, 190, 104, None, cls="s-box-hi", d=1.0))
    b.append(text(815, 174, "Sigmoid gate", "s-text", "middle"))
    b.append(text(815, 194, "g = σ(W[h_graph ‖ h_mlp])", "s-text-hi", "middle"))
    b.append(text(815, 214, "h = g⊙h_graph + (1−g)⊙h_mlp", "s-text-hi", "middle"))
    b.append('<path d="M760,240 C780,240 790,226 815,226 C840,226 850,212 870,212" stroke="#27AE60" fill="none" stroke-width="1.5" opacity="0.7"/>')
    b.append(arrow(690, 100, 760, 146, uid, hi=True, flow=True))
    b.append(text(700, 128, "h_graph (64)", "s-text-3", "end"))
    b.append(arrow(500, 305, 760, 258, uid, flow=True))
    b.append(text(640, 300, "h_mlp (64)", "s-text-3"))
    # heads
    b.append(box(700, 300, 104, 54, "Main 64→1", "PGI (z)", cls="s-box-hi", d=1.2))
    b.append(box(812, 300, 104, 54, "Aux 64→6", "categories", d=1.25))
    b.append(arrow(790, 256, 760, 294, uid, flow=True))
    b.append(arrow(840, 256, 860, 294, uid, flow=True))
    b.append(chip(770, 20, "114,633 parameters"))
    b.append(chip(770, 380, "hidden width 64 · 8 relations", cls="s-box", tcls="s-text-3", w=146))
    write("models/gat_mlp_fusion.svg", svg(w, h, "".join(b), "GAT_MLP_Fusion: relational GATv2 graph branch and MLP branch combined by a learned sigmoid gate", uid))


def build_sage() -> None:
    w, h = 940, 420
    uid = "sage"
    b = [text(20, 24, "GRAPHSAGE_MLP · RELATIONAL GRAPHSAGE + MLP, CONCATENATED", "s-text-3")]
    b.append(feature_stripes(30, 110, 60, 200, d=0.1))
    b.append(text(60, 332, "x ∈ ℝ⁶⁴⁷", "s-text-2", "middle"))
    b.append(box(130, 50, 140, 70, "Input projection", "Linear 647→80", sub2="LayerNorm · ReLU", d=0.3))
    b.append(box(310, 40, 190, 150, None, cls="s-box-hi", d=0.45))
    b.append(text(405, 60, "Relational GraphSAGE × 2", "s-text", "middle"))
    b.append(text(405, 76, "per relation: mean(W_r x_u + E_r e_uv)", "s-text-3", "middle"))
    b += _relation_lanes(330, 96, 0.6)
    b += _mini_graph(455, 130, [1.6, 1.6, 1.6, 1.6, 1.6], 0.7)
    b.append(text(455, 182, "neighbourhood mean", "s-text-3", "middle"))
    b.append(box(540, 60, 150, 76, "Relation weights", "softmax(θ): 8 learned", sub2="global weights", d=0.8))
    b.append(text(615, 152, "+ self Linear, LayerNorm,", "s-text-3", "middle"))
    b.append(text(615, 166, "ReLU, residual", "s-text-3", "middle"))
    b.append(arrow(92, 160, 124, 95, uid, hi=True, flow=True))
    b.append(arrow(270, 85, 304, 95, uid, hi=True, flow=True))
    b.append(arrow(500, 100, 534, 100, uid, hi=True, flow=True))
    b.append(box(130, 270, 370, 70, "MLP branch  2 × [Linear · LayerNorm · ReLU · Dropout]", "647 → 80 → 80", d=0.5))
    b.append(arrow(92, 260, 124, 300, uid, flow=True))
    b.append(box(720, 150, 190, 70, "Concatenate", "[h_graph ‖ h_mlp] → 160", cls="s-box-hi", d=1.0))
    b.append(arrow(690, 100, 760, 146, uid, hi=True, flow=True))
    b.append(text(700, 128, "h_graph (80)", "s-text-3", "end"))
    b.append(arrow(500, 305, 760, 224, uid, flow=True))
    b.append(text(630, 288, "h_mlp (80)", "s-text-3"))
    b.append(box(720, 236, 190, 50, "Shared head", "Linear 160→80 · LN · ReLU · Dropout", d=1.1))
    b.append(arrow(815, 220, 815, 232, uid))
    b.append(box(700, 320, 104, 50, "Main 80→1", "PGI (z)", cls="s-box-hi", d=1.2))
    b.append(box(812, 320, 104, 50, "Aux 80→6", "categories", d=1.25))
    b.append(arrow(780, 288, 760, 314, uid, flow=True))
    b.append(arrow(850, 288, 862, 314, uid, flow=True))
    b.append(chip(770, 20, "243,783 parameters"))
    b.append(chip(130, 380, "hidden width 80 · 8 relations · relation-specific weights", cls="s-box", tcls="s-text-3", w=300))
    write("models/graphsage_mlp.svg", svg(w, h, "".join(b), "GraphSage_MLP: relational GraphSAGE branch with learned relation weights, concatenated with an MLP branch", uid))


def main() -> None:
    build_logo()
    build_hero()
    build_vision()
    build_message_passing()
    build_relations()
    build_hierarchy()
    build_table_to_graph()
    build_hybrid_framework()
    build_ridge()
    build_mlp()
    build_gat()
    build_sage()


if __name__ == "__main__":
    main()
