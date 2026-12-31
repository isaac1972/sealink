#!/usr/bin/env python3
"""Parametric generator for the boat-monitoring enclosures (STL).

    case/.venv/bin/python case/generate_cases.py            # STL + previews
    case/.venv/bin/python case/generate_cases.py --no-preview --only nodo
    case/.venv/bin/python case/generate_cases.py --sections  # + plan sections

Everything is in millimetres and every box is built from the real outlines of
what goes inside:

  HTCC-AB01 V2   40.64 x 22.86, pads 11 + 11 at 2.54 pitch, USB-C on a short
                 edge, IPEX on top at the far end, SH1.25 battery socket on the
                 underside at the USB end (Heltec HTCC-AB01 V2 Rev 1.1, par. 2.1
                 and 4.1)
  T-Beam V1.x    100.13 x 32.89 PCB, 1.5 thick, holes dia 2 at 2.59 from the
                 long edges and 2.36 (GPS end) / 2.67 (ESP32 end) from the
                 ends, USB-C on a long edge 52.4 mm from the GPS end, 18650
                 holder 77.1 x 21 x 15 on the back (LilyGO T-Beam-V1X-PCB.stp)
  Adafruit       INA219 25.40 x 20.32, SHT31-D 25.40 x 17.78, LIS3DH 17.78 x
                 25.40; dia 2.5 mounting holes 2.54 from the board edges
                 (Adafruit Eagle board files)

The node board is not screwed to the case: it is carried by a 17 x 13 hole
strip of perfboard (2.54 grid) through two 11-pin headers, and the perfboard
is screwed down. See case/README.md.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys

import numpy as np
import shapely
import trimesh
from shapely.geometry import Polygon, box

ENGINE = "manifold"
HERE = os.path.dirname(os.path.abspath(__file__))

# ----------------------------------------------------------------- geometry


def rrect(x0, y0, x1, y1, r):
    """Rectangle with rounded corners (r clipped to the shorter side)."""
    r = max(0.0, min(r, (x1 - x0) / 2, (y1 - y0) / 2))
    if r <= 1e-6:
        return box(x0, y0, x1, y1)
    return box(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, quad_segs=16)


def capsule(cx, cy, width, length, along="y"):
    """Stadium shape (slot for a screw), centred on (cx, cy)."""
    r = width / 2
    half = max(0.0, (length - width) / 2)
    pts = [(cx, cy - half), (cx, cy + half)] if along == "y" else [(cx - half, cy), (cx + half, cy)]
    return shapely.LineString(pts).buffer(r, quad_segs=16)


def slot_y(cx, cz, width, length, y0, y1):
    """Vertical slot (width along x, length along z) through a plate, along y."""
    m = prism(capsule(0.0, 0.0, width, length, along="y"), 0.0, y1 - y0)
    m.apply_transform(np.array([[1, 0, 0, cx], [0, 0, 1, y0], [0, 1, 0, cz], [0, 0, 0, 1]], float))
    return m


def prism(poly, z0, z1):
    if z1 <= z0:
        raise ValueError(f"empty prism {z0}..{z1}")
    m = trimesh.creation.extrude_polygon(poly, height=z1 - z0)
    m.apply_translation([0, 0, z0])
    return m


def bx(x0, y0, z0, x1, y1, z1):
    return trimesh.creation.box(bounds=[[x0, y0, z0], [x1, y1, z1]])


def cyl_z(d, z0, z1, cx=0.0, cy=0.0, sections=64):
    """Cylinder along z between z0 and z1, axis through (cx, cy)."""
    m = trimesh.creation.cylinder(radius=d / 2, height=z1 - z0, sections=sections)
    m.apply_translation([cx, cy, (z0 + z1) / 2])
    return m


def cyl_axis(d, p0, p1, sections=64):
    """Cylinder of diameter d from point p0 to point p1 (any orientation)."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    v = p1 - p0
    length = float(np.linalg.norm(v))
    m = trimesh.creation.cylinder(radius=d / 2, height=length, sections=sections)
    m.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], v / length))
    m.apply_translation((p0 + p1) / 2)
    return m


def union(meshes):
    meshes = [m for m in meshes if m is not None]
    return meshes[0] if len(meshes) == 1 else trimesh.boolean.union(meshes, engine=ENGINE)


def diff(a, meshes):
    meshes = [m for m in meshes if m is not None]
    return a if not meshes else trimesh.boolean.difference([a] + meshes, engine=ENGINE)


def rot_z(mesh, deg, cx=0.0, cy=0.0):
    """Rotate about the vertical axis through (cx, cy)."""
    mesh.apply_transform(trimesh.transformations.rotation_matrix(math.radians(deg), [0, 0, 1], [cx, cy, 0]))
    return mesh


def frame(right, up, origin):
    right, up = np.asarray(right, float), np.asarray(up, float)
    M = np.eye(4)
    M[:3, 0], M[:3, 1] = right, up
    M[:3, 2] = np.cross(right, up)
    M[:3, 3] = origin
    return M


# --------------------------------------------------------------------- text

_FONT = None


def text_mesh(text, size, thickness):
    """Bold block text in the XY plane (x right, y up), centred on the origin,
    extruded 0..thickness along +z.  Returns (mesh, width, height)."""
    global _FONT
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath

    if _FONT is None:
        _FONT = FontProperties(family="DejaVu Sans", weight="bold")
    tp = TextPath((0, 0), text, size=size, prop=_FONT)  # to_polygons() flattens the curves
    geom = None
    for ring in tp.to_polygons():
        r = Polygon(ring)
        if r.is_empty or r.area < 1e-6:
            continue
        geom = r if geom is None else geom.symmetric_difference(r)
    if geom is None or geom.is_empty:
        raise ValueError(f"no outlines for text {text!r}")
    geoms = list(geom.geoms) if geom.geom_type == "MultiPolygon" else [geom]
    parts = [prism(g, 0, thickness) for g in geoms if g.geom_type == "Polygon" and g.area > 1e-6]
    m = union(parts)
    lo, hi = m.bounds
    w, h = hi[0] - lo[0], hi[1] - lo[1]
    m.apply_translation([-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, 0])
    return m, w, h


# Outer wall frames: (right, up) as seen from OUTSIDE; right x up is the
# outward normal.  `at` maps (u along the wall, z) to a point on the outer face.
WALLS = {
    "L": dict(right=(0, -1, 0), up=(0, 0, 1), at=lambda L, W, u, z: (0.0, u, z)),
    "R": dict(right=(0, 1, 0), up=(0, 0, 1), at=lambda L, W, u, z: (L, u, z)),
    "B": dict(right=(1, 0, 0), up=(0, 0, 1), at=lambda L, W, u, z: (u, 0.0, z)),
    "F": dict(right=(-1, 0, 0), up=(0, 0, 1), at=lambda L, W, u, z: (u, W, z)),
}


def text_on(wall, text, size, thickness, L, W, origin, inside=False):
    """Raised text on a vertical face at `origin` (a point on the face),
    reading correctly from outside (or from inside when inside=True)."""
    m, w, h = text_mesh(text, size, thickness)
    wf = WALLS[wall]
    right, up = np.asarray(wf["right"], float), np.asarray(wf["up"], float)
    if inside:
        right = -right
    M = frame(right, up, np.asarray(origin, float))
    C = np.eye(4)
    C[:3, 3] = [-w / 2, -h / 2, 0]
    m.apply_transform(M @ C)
    return m


# ------------------------------------------------------------ box parameters

DEFAULTS = dict(
    wall=2.4,          # side wall thickness
    floor=2.4,         # floor thickness
    ledge_w=2.2,       # inward lip at the rim; the rim's top face is wall+ledge_w wide
    ledge_t=2.0,       # lip height (its underside is chamfered 45 deg for printing)
    flange_w=6.5,      # external flange at the rim (carries the lid screws and the labels)
    flange_t=3.2,      # flange thickness = lid-screw engagement depth
    gusset_h=3.0,      # 45-degree support under the inner part of the flange
    corner_r=5.0,      # outer corner radius
    boss_d=6.8,        # lid-screw boss diameter (a 45-degree cone hangs under the flange)
    screw_hole_d=2.5,  # 2.5 for M3 self-tapping screws (4.0 for short M3 x 4 heat-set inserts)
    screw_hole_depth=4.0,
    long_extra=2,      # extra lid screws on each long wall
    short_extra=0,     # extra lid screws on each short wall
    lid_t=3.6,
    cord_d=2.0,        # gasket cord diameter (groove is cut in the lid)
    cord_squeeze=0.78,  # groove depth / cord diameter
    lip_w=1.2,         # lid locating lip
    lip_h=1.4,
    lip_clear=0.3,
    wing_len=11.0,     # vertical mounting ear on each short wall, at the back edge
    wing_t=6.0,
    wing_hole=4.5,     # slot width (4 mm screws)
    emboss=0.6,        # text relief
    label_size=2.0,    # text on the flange edge (3.2 mm tall face)
)


def taper_ring(fp, z0, z1, s0, s1, steps):
    """Ring that grows outwards from the footprint going up: a stepped 45-deg
    gusset, each step a small printable overhang.  Every step overlaps the wall
    by 0.3 so the union is one solid."""
    parts = []
    for i in range(steps):
        za = z0 + (z1 - z0) * i / steps
        zb = z0 + (z1 - z0) * (i + 1) / steps
        s = s0 + (s1 - s0) * (i + 1) / steps
        parts.append(prism(fp.buffer(s, quad_segs=24).difference(fp.buffer(-0.3, quad_segs=24)),
                           za, zb + (0.01 if i < steps - 1 else 0)))
    return union(parts)


class Box:
    """A gasketed printed box: deep base (open top) + flat screwed lid."""

    def __init__(self, name, inner, params=None, title=None):
        self.name = name
        self.title_heading = title or name
        self.IX, self.IY, self.IZ = inner
        self.p = dict(DEFAULTS, **(params or {}))
        p = self.p
        self.L, self.W, self.H = self.IX + 2 * p["wall"], self.IY + 2 * p["wall"], self.IZ + p["floor"]
        self.fp = rrect(0, 0, self.L, self.W, p["corner_r"])
        self.screws = self._screw_positions()
        self.wings = ["L", "R"]
        self.adds, self.cuts = [], []
        self.flange_texts, self.title = [], ""
        self.log = []          # every feature, for the dimension tables

    def _screw_positions(self):
        p, L, W = self.p, self.L, self.W
        r = p["boss_d"] / 2
        dc = p["corner_r"] + p["flange_w"] - r - 0.5
        pts = []
        # diagonal direction from each rounded corner's centre towards its outside corner
        for cx, cy, sx, sy in ((p["corner_r"], p["corner_r"], -1, -1), (L - p["corner_r"], p["corner_r"], 1, -1),
                               (p["corner_r"], W - p["corner_r"], -1, 1), (L - p["corner_r"], W - p["corner_r"], 1, 1)):
            pts.append((cx + sx * dc / math.sqrt(2), cy + sy * dc / math.sqrt(2)))
        off = p["flange_w"] / 2
        for i in range(1, p["long_extra"] + 1):
            x = L * i / (p["long_extra"] + 1)
            pts += [(x, -off), (x, W + off)]
        for i in range(1, p["short_extra"] + 1):
            y = W * i / (p["short_extra"] + 1)
            pts += [(-off, y), (L + off, y)]
        return pts

    def _wall_point(self, wall, u, z, outward=0.0):
        """Point on (or outward of) the outer face of a wall; u is measured in
        interior coordinates (0 = inner corner), z from the interior floor."""
        wf = WALLS[wall]
        pt = np.asarray(wf["at"](self.L, self.W, self.p["wall"] + u, self.p["floor"] + z), float)
        normal = np.cross(wf["right"], wf["up"])
        return pt + normal * outward, normal

    # ------------------------------------------------------------ features
    def no_wings(self):
        self.wings = []
        return self

    def _wing_boxes(self, side):
        p = self.p
        xin = 0.6 if side == "L" else self.L - 0.6
        xout = -p["wing_len"] if side == "L" else self.L + p["wing_len"]
        top = self.H - p["flange_t"] - p["gusset_h"] - 0.2
        box_ = bx(min(xin, xout), 0.0, -0.5, max(xin, xout), p["wing_t"], top)
        slot = slot_y((xin + xout) / 2, top / 2, p["wing_hole"], min(8.0, top - 3.0), -1.0, p["wing_t"] + 1.0)
        return box_, slot

    def gland(self, wall, u, z, d, label=None):
        """Cable-gland hole of diameter d through a wall, centred `z` above the
        interior floor.  A ring pad thickens the wall on the inside so the
        gland's nut sits on a full-thickness, well-pressed surface."""
        pad = 1.6
        out, n = self._wall_point(wall, u, z)
        inner = out - n * self.p["wall"]
        self.adds.append(cyl_axis(d + 5, inner, inner - n * pad / 2, sections=48))
        self.adds.append(cyl_axis(d + 4, inner - n * pad / 2, inner - n * pad, sections=48))
        self.cuts.append(cyl_axis(d, out + n * 1.5, inner - n * (pad + 1)))
        if label:
            self.label(wall, label, u)
        self.log.append(dict(kind="pressacavo", wall=wall, u=u, z=z, d=d, label=label or ""))
        return self

    def sma(self, wall, u, z, d=6.5, label=None):
        """Hole for an SMA bulkhead jack (threaded bushing dia ~6.3)."""
        out, n = self._wall_point(wall, u, z)
        inner = out - n * self.p["wall"]
        self.cuts.append(cyl_axis(d, out + n * 1.5, inner - n * 1.5))
        if label:
            self.label(wall, label, u)
        self.log.append(dict(kind="SMA", wall=wall, u=u, z=z, d=d, label=label or ""))
        return self

    def label(self, wall, text, u):
        """Raised text on the outer edge of the flange (visible with the lid on)."""
        self.flange_texts.append((wall, text, u))
        return self

    def pedestal(self, x, y, w, h, height, r=1.0, recess=None, pilots=(), name=""):
        """Raised pad on the floor for a breakout board.  recess=(w, h, r,
        depth, margin) sinks the PCB into the pad; pilots=[(dx, dy, d, depth)]
        are self-tapping screw holes measured from the pad's lower-left corner
        plus margin/2, drilled from the surface the PCB lies on."""
        X, Y, Z = self.p["wall"] + x, self.p["wall"] + y, self.p["floor"]
        self.adds.append(prism(rrect(X, Y, X + w, Y + h, r), Z - 0.5, Z + height))
        z_top = height
        margin = 0.0
        if recess:
            rw, rh, rr, depth, margin = recess
            if (rw + margin > w + 1e-6) or (rh + margin > h + 1e-6):
                raise ValueError(f"{self.name}/{name}: recess {rw}x{rh}+{margin} larger than pad {w}x{h}")
            rpoly = rrect(X + margin / 2, Y + margin / 2, X + w - margin / 2, Y + h - margin / 2, max(rr, 0.3))
            self.cuts.append(prism(rpoly, Z + height - depth, Z + height + 1))
            z_top = height - depth
        for dx, dy, d, depth_h in pilots:
            if depth_h > z_top + self.p["floor"] - 1.2:
                raise ValueError(f"{self.name}/{name}: pilot hole {depth_h} too deep for a {height} pad")
            self.cuts.append(cyl_z(d, Z + z_top - depth_h, Z + z_top + 0.5, X + margin / 2 + dx, Y + margin / 2 + dy, sections=32))
        self.log.append(dict(kind="piedistallo", x=x, y=y, w=w, h=h, height=height, recess=recess, pilots=pilots, name=name))
        return self

    def boss(self, x, y, d, z0, z1, hole_d, hole_depth, name=""):
        """Cylinder on the floor with a blind hole from the top (for a self-tapping
        screw).  Leaves at least 1.2 mm of floor under the hole."""
        if hole_depth > z1 + self.p["floor"] - 1.2:
            raise ValueError(f"{self.name}/{name}: hole {hole_depth} would break through the floor")
        X, Y, Z = self.p["wall"] + x, self.p["wall"] + y, self.p["floor"]
        self.adds.append(cyl_z(d, Z + z0 - 0.5, Z + z1, X, Y, sections=48))
        self.cuts.append(cyl_z(hole_d, Z + z1 - hole_depth, Z + z1 + 0.5, X, Y, sections=32))
        self.log.append(dict(kind="colonna", x=x, y=y, d=d, z1=z1, hole_d=hole_d, hole_depth=hole_depth, name=name))
        return self

    def platform(self, x, y, w, h, height, r=1.5):
        X, Y, Z = self.p["wall"] + x, self.p["wall"] + y, self.p["floor"]
        self.adds.append(prism(rrect(X, Y, X + w, Y + h, r), Z - 0.5, Z + height))
        self.log.append(dict(kind="piano", x=x, y=y, w=w, h=h, height=height))
        return self

    def tub(self, x, y, w, h, height, t=2.4, r=1.5, name="18650"):
        """Open-top tub on the floor; (x, y, w, h) describe its INNER cavity.
        The T-Beam's 18650 holder hangs into the first one; the gateway's buck
        converter sits in the second (on its platform)."""
        X, Y, Z = self.p["wall"] + x, self.p["wall"] + y, self.p["floor"]
        outer = rrect(X - t, Y - t, X + w + t, Y + h + t, r)
        inner = rrect(X, Y, X + w, Y + h, max(r - t, 0.3))
        self.adds.append(prism(outer.difference(inner), Z - 0.5, Z + height))
        self.log.append(dict(kind="vasca", x=x, y=y, w=w, h=h, height=height, t=t, name=name))
        return self

    def rib(self, x0, y0, x1, y1, height=1.5, name=""):
        """Low guide rib on the floor."""
        w, Z = self.p["wall"], self.p["floor"]
        self.adds.append(bx(w + x0, w + y0, Z - 0.5, w + x1, w + y1, Z + height))
        self.log.append(dict(kind="costola", x0=x0, y0=y0, x1=x1, y1=y1, height=height, name=name))
        return self

    def tie(self, x, y, angle=0.0, length=8.0, width=6.0, height=3.0, tunnel_w=2.4, tunnel_h=1.8, z0=0.0):
        """Cable-tie mount: a pad with a tunnel under a bridge.  The tie goes in
        one end of the tunnel and out of the other, closing around the part.
        The tunnel runs along the pad's length, rotated by `angle`."""
        pad = bx(-length / 2, -width / 2, 0, length / 2, width / 2, height)
        tun = bx(-length / 2 - 1, -tunnel_w / 2, -0.5, length / 2 + 1, tunnel_w / 2, tunnel_h)
        m = diff(pad, [tun])
        X, Y = self.p["wall"] + x, self.p["wall"] + y
        m.apply_translation([X, Y, self.p["floor"] + z0 - 0.5])
        self.adds.append(rot_z(m, angle, X, Y))
        self.log.append(dict(kind="fascetta", x=x, y=y, angle=angle, length=length, z0=z0))
        return self

    def louvre(self, wall, u, z, length=4.5, opening=1.2, tilt=35.0):
        """Angled vent slot through a wall: outer end lower than inner end."""
        wf = WALLS[wall]
        out, _ = self._wall_point(wall, u, z)
        M = frame(wf["right"], wf["up"], out)      # local x along wall, y up, z outward
        R = trimesh.transformations.rotation_matrix(math.radians(tilt), [1, 0, 0])
        slot = bx(-length / 2, -opening / 2, -self.p["wall"] - 1.5, length / 2, opening / 2, 1.0)
        slot.apply_transform(M @ R)
        self.cuts.append(slot)
        return self

    def lid_text(self, text, size=7.0):
        self.title, self.title_size = text, size
        return self

    # -------------------------------------------------------------- build
    def build_base(self):
        p, L, W, H = self.p, self.L, self.W, self.H
        # Cavity: straight walls up to the lip, then the lip grows inwards in
        # four 45-degree steps (its underside prints without support).
        wall = p["wall"]
        zl = H - p["ledge_t"]
        cavity = [prism(self.fp.buffer(-wall, quad_segs=12), p["floor"], zl - p["ledge_w"])]
        for i in range(4):
            inset = wall + p["ledge_w"] * (i + 1) / 4
            za = zl - p["ledge_w"] + p["ledge_w"] * i / 4
            cavity.append(prism(self.fp.buffer(-inset, quad_segs=12), za, za + p["ledge_w"] / 4 + 0.01))
        cavity.append(prism(self.fp.buffer(-wall - p["ledge_w"], quad_segs=12), zl, H + 1))
        base = diff(prism(self.fp, 0, H), cavity)

        zf = H - p["flange_t"]
        adds = [prism(self.fp.buffer(p["flange_w"], quad_segs=24).difference(self.fp), zf, H),
                taper_ring(self.fp, zf - p["gusset_h"], zf, 0.5, p["gusset_h"] + 0.5, 6)]
        cuts = []
        r = p["boss_d"] / 2
        for sx, sy in self.screws:
            cone = trimesh.creation.cone(radius=r, height=r * 2, sections=48)
            cone.apply_transform(trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0]))  # apex down
            cone.apply_translation([sx, sy, zf])          # base on the flange underside, apex 2r below
            adds.append(cone)
            adds.append(cyl_z(p["boss_d"], zf - 0.05, zf + 0.6, sx, sy, sections=48))
            cuts.append(cyl_z(p["screw_hole_d"], H - p["screw_hole_depth"], H + 1, sx, sy))
        for side in self.wings:
            box_, slot = self._wing_boxes(side)
            adds.append(box_)
            cuts.append(slot)
            xin = 0.6 if side == "L" else self.L - 0.6
            xout = -p["wing_len"] if side == "L" else self.L + p["wing_len"]
            top = self.H - p["flange_t"] - p["gusset_h"] - 0.2
            self.log.append(dict(kind="orecchia", side=side, x=(xin + xout) / 2, z=top / 2,
                                 slot=(p["wing_hole"], min(8.0, top - 3.0)), y0=0.0, y1=p["wing_t"], top=top))

        base = union([base] + adds + self.adds)
        base = diff(base, cuts + self.cuts)
        texts = []
        for wall, text, u in self.flange_texts:
            # centred on the vertical edge face of the flange, embedded 0.2 into it
            origin, n = self._wall_point(wall, u, self.IZ - p["flange_t"] / 2, outward=p["flange_w"] - 0.2)
            texts.append(text_on(wall, text, p["label_size"], p["emboss"] + 0.2, L, W, origin))
        if texts:
            base = union([base] + texts)
        # features are modelled 0.5 mm into the floor so the unions overlap: cut flush
        base = trimesh.boolean.intersection([base, bx(-1000, -1000, 0.0, 1000, 1000, 1000)], engine=ENGINE)
        return base

    def gasket_path(self):
        """Centreline of the gasket groove = middle of the rim's top face."""
        return self.fp.buffer(-(self.p["wall"] + self.p["ledge_w"]) / 2, quad_segs=12)

    def build_lid(self):
        p, L, W = self.p, self.L, self.W
        T = p["lid_t"]
        parts = [prism(self.fp.buffer(p["flange_w"], quad_segs=24), 0, T)]
        centre = self.gasket_path()
        gw = p["cord_d"] * 1.3
        cuts = [prism(centre.buffer(gw / 2, quad_segs=12).difference(centre.buffer(-gw / 2, quad_segs=12)), -1,
                      p["cord_d"] * p["cord_squeeze"])]
        for sx, sy in self.screws:
            cuts.append(cyl_z(3.4, -p["lip_h"] - 1, T + 1, sx, sy))
        opening = self.fp.buffer(-p["wall"] - p["ledge_w"] - p["lip_clear"], quad_segs=12)
        parts.append(prism(opening.difference(opening.buffer(-p["lip_w"], quad_segs=12)), -p["lip_h"], 0.05))
        if self.title:
            m, w, h = text_mesh(self.title, self.title_size, p["emboss"])
            m.apply_translation([L / 2, W / 2, T - 0.05])
            parts.append(m)
        out = diff(union(parts), cuts)
        out.apply_translation([0, 0, p["lip_h"]])   # printed with the top face on the bed
        return out

    def summary(self):
        p = self.p
        return dict(
            esterno_chiuso_mm=[round(self.L + 2 * p["flange_w"], 1), round(self.W + 2 * p["flange_w"], 1),
                               round(self.H + p["lid_t"], 1)],
            interno_mm=[self.IX, self.IY, self.IZ],
            viti_coperchio=len(self.screws),
            lunghezza_guarnizione_mm=round(self.gasket_path().length * 0.97),
            orecchie=len(self.wings),
        )


# ------------------------------------------------------------ module patterns
# Adafruit breakouts: size and mounting-hole coordinates (2.54 from the edges)
ADA_INA219 = dict(w=25.40, h=20.32, hx=(2.54, 22.86), hy=(2.54, 17.78))
ADA_SHT31 = dict(w=25.40, h=17.78, hx=(2.54, 22.86), hy=(2.54, 15.24))
ADA_LIS3DH = dict(w=17.78, h=25.40, hx=(2.54, 15.24), hy=(2.54, 22.86))


def ada_pilots(*mods, swap=False):
    """Dia 1.6 pilot holes (M2 self-tapping) for one or more Adafruit boards
    sharing a pad, measured from the board's lower-left corner.  swap=True
    turns the board 90 degrees (x and y exchanged)."""
    pts = []
    for mod in mods:
        for dx in mod["hx"]:
            for dy in mod["hy"]:
                pts.append((dy, dx) if swap else (dx, dy))
    return [(x, y, 1.6, 4.0) for x, y in sorted(set(pts))]


# Panel holes for PG5 / PG7 / PG9 glands: the thread is 10.2 / 12.5 / 15.2, the
# recommended punch 10.2-10.5 / 12.5-13 / 15.2-15.5 (Legrand F03595EN, Scame
# 805.3340.2); printed holes come out 0.1-0.2 mm small, so the top of the range.
# Gland facts used for the clearances: thread length 10 mm (PG7/PG9), hex head
# across flats 15 / 19 (PG7 / PG9), PG5 head ~12-14, locknut 5 mm high.
GLAND_HOLE = {"PG5": 10.5, "PG7": 13.0, "PG9": 15.5}
GLAND_Z = 8.0     # gland axis above the interior floor: head top 8.7 mm up stays under the gusset
PAD_STACK = 4.0   # wall 2.4 + inner pad 1.6: what the gland's thread has to go through


# ------------------------------------------------------------------- designs

PERF = dict(x0=49.0, y0=30.0)   # perfboard origin (hole 1,1 is 1.27 mm in)


def perf_hole(col, row):
    """Centre of perfboard hole (col, row), 1-based, interior coordinates."""
    return PERF["x0"] + 1.27 + (col - 1) * 2.54, PERF["y0"] + 1.27 + (row - 1) * 2.54


# Battery tray (Li-Po 803040 lying 30 x 40): two low ribs, the pedestals are the back stop
BATT_RIBS = ((9.4, 23.0, 11.4, 66.0), (41.9, 23.0, 43.9, 66.0))


def node_box(variant="piena"):
    """Sealed node box.  variant: "piena" (bilge floats + tank probe + SHT31
    head), "minima" (SHT31 head only) or "batterie" (2 x INA219 + SHT31 head).

    Right column: 17 x 13 hole perfboard carrying the HTCC-AB01 V2 through two
    11-pin headers on rows 2 and 10, pads on columns 2..12.  Seen from above
    with the USB-C pointing at the right wall (HTCC-AB01 V2 pin map, datasheet
    Rev 1.1 par. 2.1), header J3 (GND VIN MO MI SCK TX RX 3 2 1 ADC) is the back
    row 2 and header J2 (GND VS 3V3 VEXT GND SCL SDA 0 5 4 RST) the front row
    10, right next to the free rows 11-13 where the sensor wires are soldered.
    The IPEX antenna socket is on top of the board at the far end (front-left),
    the SH1.25 battery socket on the underside at the USB end; the female/male
    header stack lifts the board ~11 mm so the battery plug fits underneath.
    Left column: a ribbed tray for the Li-Po 803040 (30 x 40 footprint), over a
    pad that takes an INA219 or the SHT31.

    Clearances built into the layout: every gland is far enough from the back
    corner for its hex head (radius 8.7) to clear the mounting ear, its head
    stays under the flange gusset, and the locknut (5 mm past the 4 mm
    wall + pad, radius 8.7 PG5 / 11 PG7) has no printed part in its way: the
    first pedestal starts at x 10.5, the battery tray rib at x 9.4, the
    perfboard ends 11 mm before the right wall.  The SMA sits above the
    perfboard (z 11.4) so its inner nut clears the board's edge.
    Labels: 1-2 bilge floats (low / high), 3 tank probe, 4 SHT31 head,
    BAT battery sensing cable, ANT LoRa."""
    titles = {"piena": "nodo – base piena (sentina: 2 × PG7 + 2 × PG5 + SMA)",
              "minima": "nodo – base minima (cabina: 1 × PG5 + SMA)",
              "batterie": "nodo – base batterie (2 × INA219: PG7 + PG5 + SMA)"}
    b = Box("nodo_" + variant, inner=(103, 66, 24), title=titles[variant])
    # perfboard 43.18 x 33.02 (x 49..92.18, y 30..63.02): four bosses on free holes
    for col, row in ((1, 12), (9, 12), (16, 12), (16, 1)):
        hx, hy = perf_hole(col, row)
        b.boss(hx, hy, 7.0, 0.0, 4.0, 2.6, 4.0, name="perfboard")
    # Li-Po 803040 in a tray: 30.5 mm between the ribs, 3 mm high
    for x0, y0, x1, y1 in BATT_RIBS:
        b.rib(x0, y0, x1, y1, height=3.0, name="vaschetta batteria")
    # module pads: INA219 pattern + SHT31 pattern (both drilled)
    pilots = ada_pilots(ADA_INA219, ADA_SHT31)
    for x in (10.5, 53.0):
        b.pedestal(x, 0.5, 27.2, 21.5, 5.0, recess=(ADA_INA219["w"], ADA_INA219["h"], 2.0, 1.0, 0.6),
                   pilots=pilots, name=f"pad@{x}")
    # optional tie-downs for the sensor cables along the back strip
    b.tie(44.0, 6.0, 0.0)
    b.tie(90.0, 6.0, 0.0)
    if variant == "piena":
        b.gland("L", 13.5, GLAND_Z, GLAND_HOLE["PG7"], label="1")
        b.gland("L", 32.0, GLAND_Z, GLAND_HOLE["PG7"], label="2")
    if variant == "batterie":
        b.gland("L", 13.5, GLAND_Z, GLAND_HOLE["PG7"], label="BAT")
    b.gland("R", 12.5, GLAND_Z, GLAND_HOLE["PG5"], label="4")
    if variant == "piena":
        b.gland("R", 26.5, GLAND_Z, GLAND_HOLE["PG5"], label="3")
    b.sma("R", 40.0, 11.4, label="ANT")
    b.lid_text("NODO", 7.0)
    return b


def gateway_box():
    """LilyGO T-Beam V1.2 component side up over a tub that takes the 18650
    holder; the GPS end faces the left wall (SMA bulkheads LoRa + GPS), the
    USB-C edge faces the front strip (LIS3DH pad on the left, buck converter in
    a walled tray on the right, where the 12 V gland is).  A tunnel under the
    tray takes a cable tie around the buck.  SMAs at z 17 and the gland at
    z 10.5 keep their outer nuts under the flange gusset."""
    b = Box("gateway", inner=(131, 64, 30), title="gateway – base (PG9 + 2 × SMA)")
    xg, yc = 10.0, 19.65           # GPS end of the PCB, board centreline
    b.tub(xg + 11.5, yc - 11.25, 78.1, 22.5, 15.4)            # holder 77.1 x 21 x 15, 12.0 from the GPS end
    for xh in (xg + 2.362, xg + 97.46):                       # dia 2 holes, 2.59 from the long edges
        for yh in (yc - 13.855, yc + 13.855):
            b.boss(xh, yh, 6.0, 0.0, 15.4, 1.6, 5.0, name="tbeam")
    b.pedestal(12.0, 39.0, 26.0, 18.4, 5.0, recess=(ADA_LIS3DH["h"], ADA_LIS3DH["w"], 2.0, 1.0, 0.6),
               pilots=ada_pilots(ADA_LIS3DH, swap=True), name="lis3dh")
    # buck converter (Mini-360 style, 43 x 21) in a walled tray on a 4 mm platform;
    # the platform carries a 2 mm tunnel (0.2 above the floor) across the board's
    # width for a cable tie, open at both platform edges outside the tray walls
    b.platform(69.0, 35.5, 50.0, 28.0, 4.0, r=1.5)
    b.tub(72.0, 39.0, 44.6, 22.0, 9.4, t=1.6, name="buck")    # walls from the platform top (4.0) to 9.4
    w, f = b.p["wall"], b.p["floor"]
    b.cuts.append(bx(w + 68.5, w + 49.1, f + 0.2, w + 119.4, w + 51.9, f + 2.2))
    b.log.append(dict(kind="galleria", x=68.5, y=49.1, w=50.9, h=2.8, z0=0.2, height=2.0))
    b.tie(66.0, 44.0, 0.0)                                     # USB-C pigtail loop
    b.gland("R", 49.0, 10.5, GLAND_HOLE["PG9"], label="12V")
    b.sma("L", 12.0, 17.0, label="LORA")
    b.sma("L", 28.0, 17.0, label="GPS")
    b.lid_text("GATEWAY", 7.0)
    return b


def sht31_head():
    """Vented external head for the SHT31-D breakout: angled louvres in the
    long walls (none in the lid), PG5 gland in the end wall, ears at the back.
    9 mm of clear floor between the left wall and the pedestal for the gland's
    locknut; 22 mm high so the gland head fits between the floor and the gusset."""
    b = Box("sht31", inner=(38.5, 23.2, 22.0), params=dict(long_extra=0, short_extra=0),
            title="testina SHT31 – base (PG5)")
    b.pedestal(9.0, 1.7, 28.0, 20.0, 5.0, recess=(ADA_SHT31["w"], ADA_SHT31["h"], 2.0, 1.0, 0.6),
               pilots=ada_pilots(ADA_SHT31), name="sht31")
    for u in (11.0, 18.0, 25.0, 32.0):
        for z in (9.5, 12.5):
            b.louvre("B", u, z)
            b.louvre("F", u, z)
    b.gland("L", 12.5, 7.0, GLAND_HOLE["PG5"])
    b.lid_text("SHT31", 5.0)
    return b


def hole_coupon():
    """10-minute test print: every hole size the design uses, a gasket-groove
    sample and a lid-screw pilot, so clearances can be checked before the long
    prints."""
    plate = prism(rrect(0, 0, 78, 26, 3), 0, 3.2)
    cuts = []
    holes = [(9, 13, GLAND_HOLE["PG5"]), (24, 13, GLAND_HOLE["PG7"]), (41, 13, GLAND_HOLE["PG9"]), (56, 13, 6.5),
             (66, 13, 3.4)]
    for cx, cy, d in holes:
        cuts.append(cyl_z(d, -1, 5, cx, cy))
    # gasket groove sample (same section as the lids) on the top face
    centre = box(8, 22.5, 70, 22.5)
    gw = DEFAULTS["cord_d"] * 1.3
    groove = capsule(39, 22.5, gw, 62, along="x")
    cuts.append(prism(groove, 3.2 - DEFAULTS["cord_d"] * DEFAULTS["cord_squeeze"], 5))
    m = diff(plate, cuts)
    # lid-screw pilot bosses, same size and hole as under the flange
    pilots = []
    for cx in (9, 24, 41, 56):
        pilots.append(diff(cyl_z(6.8, 3.1, 7.2, cx, 5.0, sections=48), [cyl_z(2.5, 3.2, 7.7, cx, 5.0)]))
    return union([m] + pilots)


def plug(d):
    """Push-in plug for an unused gland hole (d = panel hole diameter).
    Barbs sit behind the wall + pad stack (4.0) and snap into place."""
    body = cyl_z(d - 0.25, 0.0, 8.0, sections=64)
    barbs = [cyl_z(d + 0.2, z, z + 0.9, sections=64) for z in (PAD_STACK + 0.3, 6.2)]
    return union([body] + barbs + [cyl_z(d + 6.0, 8.0, 10.4, sections=64)])


# ------------------------------------------------------------------ previews

def render(mesh, path, size=(1100, 850), elev=25.0, azim=-58.0):
    """Small software renderer: orthographic, flat shading, z-buffer.
    `elev` is the camera's angle above the XY plane (negative = from below)."""
    from PIL import Image

    V, F = np.asarray(mesh.vertices, float), np.asarray(mesh.faces)
    e, a = math.radians(90.0 - elev), math.radians(azim)
    Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, math.cos(e), -math.sin(e)], [0, math.sin(e), math.cos(e)]])
    R = Rx @ Rz
    P, N = V @ R.T, np.asarray(mesh.face_normals) @ R.T
    Wd, Hd = size
    span = np.ptp(P[:, :2], axis=0)
    scale = 0.9 * min(Wd / span[0], Hd / span[1])
    cx, cy = (P[:, 0].min() + P[:, 0].max()) / 2, (P[:, 1].min() + P[:, 1].max()) / 2
    sx, sy, depth = (P[:, 0] - cx) * scale + Wd / 2, Hd / 2 - (P[:, 1] - cy) * scale, P[:, 2]
    img = np.ones((Hd, Wd, 3))
    zbuf = np.full((Hd, Wd), -np.inf)
    light = np.array([0.3, 0.55, 0.78])
    light /= np.linalg.norm(light)
    shade = np.clip(N @ light, 0, 1) * 0.72 + 0.28
    tx, ty, tz = sx[F], sy[F], depth[F]
    for i in range(len(F)):
        x, y, z = tx[i], ty[i], tz[i]
        x0, x1 = int(max(0, math.floor(x.min()))), int(min(Wd - 1, math.ceil(x.max())))
        y0, y1 = int(max(0, math.floor(y.min()))), int(min(Hd - 1, math.ceil(y.max())))
        if x1 < x0 or y1 < y0:
            continue
        den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if abs(den) < 1e-12:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        l0 = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / den
        l1 = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / den
        inside = (l0 >= -1e-6) & (l1 >= -1e-6) & (1 - l0 - l1 >= -1e-6)
        if not inside.any():
            continue
        zz = l0 * z[0] + l1 * z[1] + (1 - l0 - l1) * z[2]
        sub_z = zbuf[y0:y1 + 1, x0:x1 + 1]
        hit = inside & (zz > sub_z)
        if not hit.any():
            continue
        sub_z[hit] = zz[hit]
        img[y0:y1 + 1, x0:x1 + 1][hit] = shade[i] * np.array([0.72, 0.80, 0.92])
    Image.fromarray((img * 255).astype(np.uint8)).save(path)


def section_drawings(mesh, path, levels, title=""):
    """Plan sections at the given heights, one panel per level."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    n = len(levels)
    lo0, hi0, lo1, hi1 = mesh.bounds[0][0], mesh.bounds[1][0], mesh.bounds[0][1], mesh.bounds[1][1]
    fig, axes = plt.subplots(1, n, figsize=(7.5 * n, 6.2), dpi=100)
    axes = np.atleast_1d(axes)
    for ax, z in zip(axes, levels):
        sec = mesh.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if sec is None:
            ax.set_title(f"z = {z:.1f}: nothing")
            continue
        V = np.asarray(sec.vertices)          # section keeps world XY; only z is the cut height
        for entity in sec.entities:
            pts = V[entity.points]
            ax.plot(np.append(pts[:, 0], pts[0, 0]), np.append(pts[:, 1], pts[0, 1]), color="#1f4e79", lw=0.9)
        ax.set_xticks(np.arange(math.floor(lo0 / 10) * 10, hi0 + 1, 10))
        ax.set_yticks(np.arange(math.floor(lo1 / 10) * 10, hi1 + 1, 10))
        ax.tick_params(labelsize=7)
        ax.set_aspect("equal")
        ax.grid(True, lw=0.3, alpha=0.5)
        ax.set_title(f"z = {z:.1f} mm")
        ax.set_xlabel("x [mm]")
        ax.set_ylabel("y [mm]")
    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


# ------------------------------------------------------------- dimension tables

WALL_IT = {"L": "sinistra", "R": "destra", "B": "posteriore (orecchie)", "F": "anteriore"}


def write_quote(boxes, path, stl_info):
    """Markdown dimension tables for every box (STL coordinates: origin at the
    bottom-left outer corner of the body, back wall with the ears towards the
    bottom of the top view, z from the bottom face)."""
    p = DEFAULTS
    w, f = p["wall"], p["floor"]
    out = ["# Quote dei contenitori stampati", "",
           "Generate da `generate_cases.py` (riferimento: `stl/misure.json`). Tutte le misure in mm.",
           "Origine: angolo inferiore sinistro del corpo visto dall'alto (flangia ed orecchie escluse),",
           "con la parete posteriore — quella delle orecchie di fissaggio — in basso; z dal fondo della scatola.", "",
           "Le sezioni in piano sono in `anteprime/*_sezioni.png` (stesse coordinate).", ""]
    for b in boxes:
        s = b.summary()
        out += [f"## {b.title_heading}", "",
                f"* esterno chiuso (con flangia, coperchio montato): **{s['esterno_chiuso_mm'][0]} × {s['esterno_chiuso_mm'][1]} × {s['esterno_chiuso_mm'][2]}**",
                f"* orecchie: sporgono {p['wing_len']} per lato oltre le pareti {WALL_IT['L']}/{WALL_IT['R']}",
                f"* interno: **{s['interno_mm'][0]} × {s['interno_mm'][1]} × {s['interno_mm'][2]}** (pareti {w}, fondo {f})",
                f"* viti coperchio: {s['viti_coperchio']} × M3, foro pilota Ø{p['screw_hole_d']} × {p['screw_hole_depth']} (autofilettanti) oppure Ø4.0 × 4 per inserti M3×4",
                f"* guarnizione: cordoncino Ø{p['cord_d']} in solco {p['cord_d']*1.3:.1f} × {p['cord_d']*p['cord_squeeze']:.2f} nel coperchio, lunghezza tagliata ~{s['lunghezza_guarnizione_mm']} mm",
                f"* coperchio: spesso {p['lid_t']} + rilievo {p['emboss']}, labbro di centraggio {p['lip_w']} × {p['lip_h']}", "",
                "### Viti coperchio (centri, dall'alto)", "", "| # | x | y |", "|---|---|---|"]
        out += [f"| {i+1} | {x:.1f} | {y:.1f} |" for i, (x, y) in enumerate(b.screws)]
        holes = [e for e in b.log if e["kind"] in ("pressacavo", "SMA")]
        if holes:
            kind_it = {"pressacavo": "pressacavo", "SMA": "SMA"}
            out += ["", "### Fori sulle pareti", "",
                    "| tipo | parete | etichetta | Ø foro | posizione lungo la parete (dall'angolo posteriore/sinistro) | altezza dal fondo |",
                    "|---|---|---|---|---|---|"]
            for e in holes:
                diam = {10.5: "10.5 (PG5)", 13.0: "13.0 (PG7)", 15.5: "15.5 (PG9)"}.get(round(e["d"], 1), f"{e['d']:.1f}")
                out.append(f"| {kind_it[e['kind']]} | {WALL_IT[e['wall']]} | {e['label'] or '—'} | {diam} | {e['u'] + w:.1f} | {e['z'] + f:.1f} |")
        out += ["", "### Orecchie di fissaggio", "", "| lato | centro slot x | centro slot z | slot (largh × lungh) | spessore | altezza |", "|---|---|---|---|---|---|"]
        for e in b.log:
            if e["kind"] == "orecchia":
                out.append(f"| {WALL_IT[e['side']]} | {e['x']:.1f} | {e['z']:.1f} | {e['slot'][0]} × {e['slot'][1]:.1f} | {e['y1']:.0f} | {e['top']:.1f} |")
        outs = []
        for e in b.log:
            if e["kind"] == "piedistallo":
                x, y = w + e["x"], w + e["y"]
                if e["recess"]:
                    rw, rh, rr, depth, margin = e["recess"]
                    outs.append(f"piedistallo «{e['name']}» x {x:.1f}..{x+e['w']:.1f}, y {y:.1f}..{y+e['h']:.1f}, alto {e['height']}, incasso {rw}×{rh} prof. {depth}, {len(e['pilots'])} fori pilota Ø1.6 (a 2.54 + margine/2 dai bordi dell'incasso)")
                else:
                    outs.append(f"piedistallo «{e['name']}» x {x:.1f}..{x+e['w']:.1f}, y {y:.1f}..{y+e['h']:.1f}, alto {e['height']}, {len(e['pilots'])} fori pilota")
        for e in b.log:
            if e["kind"] == "colonna":
                outs.append(f"colonna «{e['name']}» Ø{e['d']} in ({w+e['x']:.1f}, {w+e['y']:.1f}), alta {e['z1']}, foro Ø{e['hole_d']} × {e['hole_depth']}")
        for e in b.log:
            if e["kind"] == "vasca":
                x, y = w + e["x"], w + e["y"]
                outs.append(f"vasca {e['name']}: cavità interna x {x:.1f}..{x+e['w']:.1f}, y {y:.1f}..{y+e['h']:.1f}, pareti fino a {e['height']} sopra il fondo, spessore {e['t']}")
        for e in b.log:
            if e["kind"] == "costola":
                outs.append(f"costola «{e['name']}» x {w+e['x0']:.1f}..{w+e['x1']:.1f}, y {w+e['y0']:.1f}..{w+e['y1']:.1f}, alta {e['height']}")
        for e in b.log:
            if e["kind"] == "piano":
                x, y = w + e["x"], w + e["y"]
                outs.append(f"piano d'appoggio x {x:.1f}..{x+e['w']:.1f}, y {y:.1f}..{y+e['h']:.1f}, alto {e['height']}")
        for e in b.log:
            if e["kind"] == "fascetta":
                dirs = {0: "galleria lungo x", 90: "galleria lungo y"}
                outs.append(f"sede fascetta in ({w+e['x']:.1f}, {w+e['y']:.1f}), {dirs.get(int(e['angle']), 'angolo %s' % e['angle'])}, sul {'piano' if e['z0'] else 'fondo'}")
        for e in b.log:
            if e["kind"] == "galleria":
                outs.append(f"galleria fascetta (buck) x {w+e['x']:.1f}..{w+e['x']+e['w']:.1f}, y {w+e['y']:.1f}..{w+e['y']+e['h']:.1f}, alta {e['height']} a partire da {e['z0']} sopra il fondo: passa sotto la basetta del buck ed è aperta ai due bordi del piano")
        if outs:
            out += ["", "### Interno", ""] + [f"* {o}" for o in outs]
        out.append("")
    out += ["## Pezzi stampati", "", "| file | ingombro x × y × z | volume solido | facce |", "|---|---|---|---|"]
    for k, v in stl_info.items():
        lo, hi = v["bounds_mm"]
        out.append(f"| {k}.stl | {hi[0]-lo[0]:.1f} × {hi[1]-lo[1]:.1f} × {hi[2]-lo[2]:.1f} | {v['volume_cm3']:.0f} cm³ | {v['faces']} |")
    out += ["", "Il volume «solido» è quello del modello; la stampa con riempimento al 25 % pesa circa un terzo (PETG 1,27 g/cm³).", ""]
    with open(path, "w") as fh:
        fh.write("\n".join(out))


# -------------------------------------------------------------------- checks

def inside(mesh, pt):
    """Majority vote over the six axis-aligned rays.  trimesh.contains() uses
    random directions and a point in a thin gap next to a through-hole can see
    the hole, which gives odd hit counts by chance."""
    origins = np.tile(pt, (6, 1))
    dirs = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)
    loc, idx, _ = mesh.ray.intersects_location(origins, dirs, multiple_hits=True)
    votes = [(idx == i).sum() % 2 for i in range(6)]
    return sum(votes) >= 4


def check(mesh, name, points=()):
    problems = []
    if not mesh.is_watertight:
        problems.append("not watertight")
    if not mesh.is_winding_consistent:
        problems.append("inconsistent winding")
    bodies = mesh.split(only_watertight=False)
    if len(bodies) != 1:
        problems.append(f"{len(bodies)} disconnected bodies")
    if mesh.volume <= 0:
        problems.append(f"volume {mesh.volume:.0f}")
    for pt, should, what in points:
        if inside(mesh, np.asarray(pt, float)) != should:
            problems.append(f"{what}: inside={not should}, expected {should}")
    lo, hi = mesh.bounds
    print(f"  {name:26s} faces={len(mesh.faces):6d}  x {lo[0]:7.2f}..{hi[0]:7.2f}  y {lo[1]:7.2f}..{hi[1]:7.2f}  "
          f"z {lo[2]:6.2f}..{hi[2]:6.2f}  vol={mesh.volume / 1000:6.1f} cm3  "
          f"{'OK' if not problems else 'PROBLEMS: ' + '; '.join(problems)}")
    return problems


# ---------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=os.path.join(HERE, "stl"))
    ap.add_argument("--preview", default=os.path.join(HERE, "anteprime"))
    ap.add_argument("--no-preview", action="store_true")
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--sections", action="store_true", help="also draw plan sections of the bases")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    os.makedirs(args.preview, exist_ok=True)

    node, gw, head = node_box("piena"), gateway_box(), sht31_head()
    g = node_box("minima")
    gb = node_box("batterie")
    w, f = DEFAULTS["wall"], DEFAULTS["floor"]
    gx, gyc = 10.0, 19.65       # gateway board origin (GPS end) and centreline
    # (point, must be inside the solid?, description)
    checks = {
        "nodo_base_piena": [
            ((w + 50, w + 45, f + 9), False, "cavity"),                       # above the battery tray
            ((w / 2, w + 47, f + 9), True, "left wall"),                       # wall solid between gland 2 and the front corner
            ((w / 2, w + 13.5, f + 8), False, "gland 1 hole"),
            ((w / 2, w + 32.0, f + 8), False, "gland 2 hole"),
            ((w + 103 / 2, w / 2, f + 9), True, "back wall"),
            ((w + 103 + w / 2, w + 26.5, f + 8), False, "gland 3 hole"),
            ((w + 103 + w / 2, w + 40.0, f + 11.4), False, "SMA hole"),
            ((w + 103 + w / 2, w + 37.0, f + 8), True, "right wall solid between gland 3 and the SMA"),
            # off the gland axis: polygon vertices of the 48-segment cylinders sit on the axis plane
            ((w + 0.8, w + 13.5 + 7.5, f + 9.0), True, "gland 1 pad ring (left wall, ring on the inner face)"),
            ((w + 0.8, w + 13.5 + 3.0, f + 9.0), False, "gland 1 bore through the pad"),
            ((w + 0.8, w + 13.5 + 9.25, f + 9.0), False, "between the two left gland pads"),
            ((w + 26, w + 43, f / 2), True, "floor under the battery"),
            ((w + 26, w + 43, f + 6), False, "battery space"),
            ((w + 10.4, w + 45, f + 1.5), True, "battery tray rib (left)"),
            ((w + 10.4, w + 45, f + 4.0), False, "above the left tray rib"),
            ((w + 42.9, w + 45, f + 1.5), True, "battery tray rib (right)"),
            ((w + 42.9, w + 45, f + 4.0), False, "above the right tray rib"),
            ((w + 22, w + 11, f + 4.5), False, "pad recess"),
            ((w + 10.65, w + 11, f + 4.5), True, "pad rim beside the recess"),
            ((perf_hole(1, 12)[0] + w, perf_hole(1, 12)[1] + w, f + 2.0), False, "perfboard boss hole"),
            ((perf_hole(1, 12)[0] + w + 3.0, perf_hole(1, 12)[1] + w, f + 2.0), True, "perfboard boss"),
            ((-5.0, 3.0, 5.0), True, "left mounting ear"),
            ((-5.0, 3.0, node.H / 2 - 0.5), False, "ear slot"),
            ((node.H - 3.2 - 0.3, -3.0, node.H - 3.2 - 0.3), True, "gusset under the flange (back wall)"),
            ((35.93, -3.25, node.H - 3.2 - 1.0), True, "boss cone under the flange (back-wall screw)"),
            ((35.93, -3.25, node.H - 3.2 - 7.5), False, "below the boss cone apex"),
            ((-3.25, node.W / 2, node.H - 2.0), True, "flange overhang"),
        ],
        "nodo_base_minima": [
            ((w / 2, w + 13.5, f + 8), True, "no left gland"),
            ((w + 103 + w / 2, w + 26.5, f + 8), True, "only one right gland"),
        ],
        "nodo_base_batterie": [
            ((w / 2, w + 13.5, f + 8), False, "BAT gland hole"),
            ((w / 2, w + 32.0, f + 8), True, "no second left gland"),
            ((w + 103 + w / 2, w + 12.5, f + 8), False, "head gland hole"),
            ((w + 103 + w / 2, w + 26.5, f + 8), True, "no probe gland"),
        ],
        "gateway_base": [
            ((w + 60, w + 19.65, f + 8), False, "tub cavity"),
            ((w + 60, w + 19.65, f + 16.5), False, "above the tub (PCB zone)"),
            ((w + gx + 2.362, w + gyc + 13.855, f + 14), False, "T-Beam column hole"),
            ((w + gx + 2.362 + 2.3, w + gyc + 13.855, f + 10), True, "T-Beam column"),
            ((w / 2, w + 12, f + 17), False, "SMA LoRa hole"),
            ((w / 2, w + 28, f + 17), False, "SMA GPS hole"),
            ((w + 131 + w / 2, w + 49, f + 10.5), False, "12 V gland hole"),
            ((w + 90, w + 45, f + 1.2), True, "buck platform beside the tunnel"),
            ((w + 95, w + 50.5, f + 1.2), False, "tie tunnel under the buck"),
            ((w + 95, w + 50.5, f + 3.0), True, "tunnel roof"),
            ((w + 95, w + 50.5, f - 1.0), True, "floor under the tunnel"),
            ((w + 68.8, w + 50.5, f + 1.2), False, "tunnel open at the left edge of the platform"),
            ((w + 119.2, w + 50.5, f + 1.2), False, "tunnel open at the right edge of the platform"),
            ((w + 95, w + 58, f + 1.2), True, "platform solid beside the tunnel"),
            ((w + 95, w + 50.5, f + 5.0), False, "buck tray cavity above the platform"),
            ((w + 71.2, w + 50.5, f + 6.0), True, "buck tray wall"),
            ((w + 66, w + 44, f + 1.5), True, "pigtail tie mount (bridge over the tunnel)"),
            ((w + 66, w + 44, f + 0.6), False, "pigtail tie mount tunnel"),
            ((w + 131 - 0.4, w + 49 + 8.8, f + 11.3), True, "12 V gland pad ring"),
            ((w + 131 - 0.4, w + 49, f + 10.5), False, "12 V gland bore"),
            ((w + 131 - 0.4, w + 49 + 12.0, f + 11.3), False, "clear of the 12 V gland pad"),
            ((w + gx + 11.5 - 1.2, w + 19.65, f + 8), True, "tub wall"),
            ((w + gx + 11.5 - 2.5, w + 19.65, f + 8), False, "outside the tub"),
        ],
        "sht31_testina_base": [
            ((w / 2, w + 12.5, f + 7), False, "gland hole"),
            ((w + 20, w + 12.5, f + 7), False, "above pad"),
            ((w + 9.15, w + 12.5, f + 4.5), True, "pad rim beside the recess"),
            ((w + 7.0, w + 12.5, f + 3.0), False, "clear floor for the gland locknut"),
            ((w + 11.0, w / 2, f + 10.2), False, "louvre slot (centre of wall)"),
            ((w + 14.5, w / 2, f + 10.2), True, "wall between louvres"),
        ],
    }
    designs = {
        "nodo_base_piena": node.build_base,
        "nodo_base_minima": g.build_base,
        "nodo_base_batterie": gb.build_base,
        "nodo_coperchio": node.build_lid,
        "gateway_base": gw.build_base,
        "gateway_coperchio": gw.build_lid,
        "sht31_testina_base": head.build_base,
        "sht31_testina_coperchio": head.build_lid,
        "tappo_PG5": lambda: plug(GLAND_HOLE["PG5"]),
        "tappo_PG7": lambda: plug(GLAND_HOLE["PG7"]),
        "collaudo_fori": hole_coupon,
    }
    summary, failed = {}, False
    for name, make in designs.items():
        if args.only and name not in args.only:
            continue
        print(f">>> {name}")
        mesh = make()
        if check(mesh, name, checks.get(name, [])):
            failed = True
        mesh.export(os.path.join(args.out, name + ".stl"))
        if not args.no_preview:
            under = "coperchio" in name            # lids: the interesting face is the underside
            render(mesh, os.path.join(args.preview, name + ".png"), elev=-35.0 if under else 25.0, azim=-58.0)
            render(mesh, os.path.join(args.preview, name + "_retro.png"), elev=-35.0 if under else 25.0, azim=122.0)
        if args.sections and "base" in name:
            hi = mesh.bounds[1][2]
            section_drawings(mesh, os.path.join(args.preview, name + "_sezioni.png"),
                             [f + 1.5, f + 5.5, f + 10.5, hi - 1.0], title=name)
        summary[name] = dict(faces=int(len(mesh.faces)), bounds_mm=np.round(mesh.bounds, 2).tolist(),
                             volume_cm3=round(mesh.volume / 1000, 1))
    if not args.no_preview:
        print("previews written to", args.preview)
    for b in (node, g, gb, gw, head):
        summary[b.name] = b.summary()
    with open(os.path.join(args.out, "misure.json"), "w") as fh:
        json.dump(summary, fh, indent=2, ensure_ascii=False)
    stl_info = {k: v for k, v in summary.items() if "bounds_mm" in v}
    write_quote([node, g, gb, gw, head], os.path.join(HERE, "QUOTATURA.md"), stl_info)
    print("dimension tables written to QUOTATURA.md")
    print(json.dumps({k: v for k, v in summary.items() if "esterno_chiuso_mm" in v}, indent=1, ensure_ascii=False))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
