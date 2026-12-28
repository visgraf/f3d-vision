"""Figures for the technical report "Active Foveal 3-D Vision", second edition (presentation only).

    .venv/bin/python docs/technical-report/make_figures.py [--shared /home/lvelho/rd/f3d-vision]
    python3 docs/technical-report/make_figures.py --draft SIGNATURE        # no run products: see below
    python3 docs/technical-report/make_figures.py selftest                 # the text check can fail

The default mode runs on the workstation.  It reads the official Engineering-2 run
(``previews/greedy-foveal-official-baseline-2/``) and the accepted demo of the same baseline
(``visuals/playground-sparse-lattice-demo/`` and its eye cache) and writes the report figures to ``figures/``, together
with ``figures/report-facts.tex``: the run-derived numbers that the text quotes through macros.  It renders no scene,
runs no experiment and never opens the Breadth-1 reference EXR: the reference panoramas and the 3-D map view are the
demo's own images.  The run's freeze is pinned by sha256 and verified before any run product is read.

``--draft SIGNATURE`` writes what can be computed WITHOUT the run, from the signature committed in
visgraf/foveal-playground (``tests/known-answer/playground-2-signature.json``: every gaze, and the SEEN / DEPTH
histories, of the bitwise-equal Playground-2 run): the trajectory, the growth curve and the lattice figure.  Every other
image is stamped PENDING and every other number becomes a visible ``pending`` macro.  A draft is never a final report.

Both modes check the numbers written literally in the .tex against the values computed here, and exit nonzero on a
mismatch.  ``figures/figure-sources.json`` records the mode and the sha256 of every input and output.  Diagrams and the
growth curve are drawn by LaTeX.  File names keep the first edition's figure numbers.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
for _p in (REPO / "tools" / "greedy_foveal", REPO / "tools" / "visual_language", REPO / "tools"):
    sys.path.insert(0, str(_p))

import demo as DM  # noqa: E402  (accepted demo helpers, read-only)
import explorer as X  # noqa: E402
import fsg_geometry as FG  # noqa: E402
import style as S  # noqa: E402  (Visual Language 1)
import visuals as VS  # noqa: E402

OUT = HERE / "figures"
TEX = HERE / "active-foveal-3d-vision.tex"
RUN_REL = "previews/greedy-foveal-official-baseline-2"           # Engineering-2 official reproduction
RUN_FREEZE_SHA256 = "e090d629408ee1106ad35cb129d32720533f068a3d48bbbaf3c82dc20b800559"   # Engineering-2 report, section 4
DEMO_REL = "visuals/playground-sparse-lattice-demo"
CACHE_REL = "previews/playground-sparse-lattice-demo-cache"
FIX = 169                                    # the demo poster's fixation (the view nearest the first edition's #179)
STAGES = (50, 200, 300, 356)
DEMO_FINAL_SHA256 = "3d282f5cac17a27667fdc84b63af56a9e66e4f677fc8158c36091210a15767a8"   # official-baseline-demo-report
PHASES = ((1, 167), (168, 300), (301, 356))  # up to the first global jump; to #300; to the stop
PENDING_MACROS = ("FxPoints", "FxMatched", "FxNew", "FxMapAfter", "PtsMedian", "PtsMin", "PtsMax", "MapMB",
                  "FusFirst", "FusLast", "FusMax")               # known only from the run products
MAP3D_BOX = (1241, 253, 1879, 1011)          # the "FINAL 3-D RECONSTRUCTION" panel inside demo-final.png
C_NEW = S.OI_GREEN                           # VL1: new spatial support
C_MATCH = S.OI_ORANGE


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


class Sources:
    def __init__(self) -> None:
        self.inputs: dict[str, str] = {}
        self.outputs: dict[str, str] = {}
        self.pending: list[str] = []

    def read(self, path: Path) -> Path:
        self.inputs[str(path)] = sha256(path)
        return path

    def save(self, img: Image.Image, name: str, **kw) -> None:
        p = OUT / name
        img.save(p, **kw)
        self.outputs[name] = sha256(p)
        print(f"[report-figures] {name} {img.size}", flush=True)

    def text(self, name: str, text: str) -> None:
        p = OUT / name
        p.write_text(text)
        self.outputs[name] = sha256(p)
        print(f"[report-figures] {name}", flush=True)


def verify_freeze(run: Path) -> dict:
    if sha256(run / "freeze.json") != RUN_FREEZE_SHA256:
        raise SystemExit(f"STOP {run / 'freeze.json'} is not the official Engineering-2 freeze")
    fz = json.loads((run / "freeze.json").read_text())
    for f, h in fz["files"].items():
        if f in ("trajectory.json", "coverage.npz") and sha256(run / f) != h:
            raise SystemExit(f"STOP {run / f} differs from the run's freeze")
    return fz


def upscale(a: np.ndarray, k: int) -> Image.Image:
    return Image.fromarray(np.asarray(a, np.uint8)).resize((a.shape[1] * k, a.shape[0] * k), Image.NEAREST)


# ------------------------------------------------------------------ Figure 2: one fixation
def coverage_after(before: np.ndarray, after: np.ndarray, gaze) -> tuple[Image.Image, np.ndarray]:
    """The coverage state after a fixation, the cells it changed in green, its 12-degree footprint outlined."""
    cw, chh = 1440, 720
    cov = DM.state_image(after, cw, chh)
    new = after != before
    rr, cc = (np.arange(chh) * X.H) // chh, (np.arange(cw) * X.W) // cw
    cov[new[rr][:, cc]] = C_NEW
    ci = Image.fromarray(cov)
    dc = ImageDraw.Draw(ci)
    fy, fp = X.yaw_pitch(footprint_outline(*gaze))
    fx, fyy = VS.to_xy(fy, fp, (0, 0, cw, chh))
    outline = [(float(a_), float(b_)) for a_, b_ in zip(fx, fyy)]
    dc.line(outline + outline[:1], fill=(255, 255, 255), width=7)
    dc.line(outline + outline[:1], fill=S.INK, width=3)
    return ci, new


def footprint_outline(yaw: float, pitch: float, n: int = 25) -> np.ndarray:
    """Directions along the border of the gaze's nominal 12-degree square core."""
    fr = X.frame(yaw, pitch)
    t6 = math.tan(math.radians(X.CORE_FOV_DEG / 2))
    edge = np.linspace(-1.0, 1.0, n)
    loop = np.concatenate([np.stack([edge, -np.ones_like(edge)], 1), np.stack([np.ones_like(edge), edge], 1),
                           np.stack([edge[::-1], np.ones_like(edge)], 1), np.stack([-np.ones_like(edge), edge[::-1]], 1)])
    return fr[:, 2][None] + t6 * (loop[:, :1] * fr[:, 0][None] + loop[:, 1:] * fr[:, 1][None])


def figure2(src: Sources, run: Path, cache: Path, T: list[dict]) -> dict:
    fd = run / f"fixations/fix-{FIX:04d}"
    cal = json.loads(src.read(fd / "calibration.json").read_text())
    with np.load(src.read(fd / "points.npz")) as z:
        xyz, rgb = z["xyz_h"].astype(np.float64), np.array(z["rgb"])
    with np.load(src.read(cache / f"eyes/fix-{FIX:04d}.npz")) as z:
        left, right = np.array(z["left"]), np.array(z["right"])
    k, gap = 2, 56
    n = X.CORE_SIZE
    # (a) the binocular foveal pair with a sparse set of corresponding pixels (reprojected triangulated points)
    uv_l, _ = FG.project_h(cal["eyes"][0], xyz)
    uv_r, _ = FG.project_h(cal["eyes"][1], xyz)
    cl = np.rint(uv_l).astype(np.int64) - X.CORE_ORIGIN
    cr = uv_r - X.CORE_ORIGIN
    pair = Image.new("RGB", (2 * n * k + gap, n * k), (255, 255, 255))
    pair.paste(upscale(left, k), (0, 0))
    pair.paste(upscale(right, k), (n * k + gap, 0))
    d = ImageDraw.Draw(pair)
    index = {(int(r), int(c)): i for i, (c, r) in enumerate(cl)}
    picks = []                                     # one match per row (rows are shared by corresponding points)
    for j, r in enumerate(range(16, n, 32)):
        for c in [16 + 64 * ((j + m) % 4) + 32 * (j % 2) for m in range(4)]:
            i = index.get((r, min(c, n - 8)))
            if i is not None and 0 <= cr[i, 0] < n and 0 <= cr[i, 1] < n:
                picks.append(i)
                break
    for i in picks:
        x0, y0 = (cl[i, 0] + 0.5) * k, (cl[i, 1] + 0.5) * k
        x1, y1 = (cr[i, 0] + 0.5) * k + n * k + gap, (cr[i, 1] + 0.5) * k
        d.line([x0, y0, x1, y1], fill=(255, 255, 255), width=4)
        d.line([x0, y0, x1, y1], fill=C_MATCH, width=2)
    for i in picks:
        for x, y in (((cl[i, 0] + 0.5) * k, (cl[i, 1] + 0.5) * k),
                     ((cr[i, 0] + 0.5) * k + n * k + gap, (cr[i, 1] + 0.5) * k)):
            d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=C_MATCH, outline=(255, 255, 255), width=2)
    src.save(pair, "fig2-pair.png", optimize=True)
    # (b) metric depth on the left foveal grid (range from the left eye)
    src.save(upscale(DM.depth_patch(cal, xyz), k), "fig2-depth.png", optimize=True)
    # (c) the local metric patch in 3-D, seen obliquely, with the head and the gaze ray
    w, h = 900, 700
    gaze = X.direction(*cal["gaze_yaw_pitch_deg"])
    centre = np.median(xyz, axis=0)
    away = -gaze[[0, 2]] / np.linalg.norm(gaze[[0, 2]])
    azim = math.degrees(math.atan2(away[0], away[1])) + 48.0
    head_w = np.zeros((max(1, len(xyz) // 40), 3))                 # weight the head into the fitted view
    cam = DM.Camera.fitted(np.vstack([xyz, head_w]), w, h, azim, 28.0, 7.5, margin=0.07, target=centre * 0.55)
    img = DM.render_points(xyz, VS.display_rgb(rgb), cam, w, h, bg=(255, 255, 255))
    im = Image.fromarray(img)
    dr = ImageDraw.Draw(im)
    hx, hy, _ = cam.project(np.zeros(3))
    reach = float(np.quantile(np.linalg.norm(xyz, axis=1), 0.9))
    fr = X.frame(*cal["gaze_yaw_pitch_deg"])
    t6 = math.tan(math.radians(X.CORE_FOV_DEG / 2))
    for a_, b_ in ((1, 1), (1, -1), (-1, 1), (-1, -1)):             # the nominal 12-degree core as a frustum
        cdir = fr[:, 2] + t6 * (a_ * fr[:, 0] + b_ * fr[:, 1])
        cx_, cy_, _ = cam.project(cdir / np.linalg.norm(cdir) * reach)
        dr.line([float(hx), float(hy), float(cx_), float(cy_)], fill=S.FAINT, width=2)
    tip = gaze * reach
    tx, ty, _ = cam.project(tip)
    VS.dashed_polyline(dr, [(float(hx), float(hy)), (float(tx), float(ty))], S.INK2, width=3, dash=12.0, gap=8.0)
    S.crosshair(dr, float(hx), float(hy), r=16)
    ink = np.asarray(im).min(axis=2) < 250                          # crop the white margin (keep a small pad)
    ys_, xs_ = np.nonzero(ink)
    pad = 18
    im = im.crop((max(0, xs_.min() - pad), max(0, ys_.min() - pad), min(w, xs_.max() + pad), min(h, ys_.max() + pad)))
    src.save(im, "fig2-patch3d.png", optimize=True)
    # (d) the cyclopean coverage after this fixation; the cells this fixation added in green
    with np.load(src.read(run / f"policy/state-{FIX:04d}.npz")) as z:
        after = np.array(z["state"])
    with np.load(src.read(run / f"policy/state-{FIX - 1:04d}.npz")) as z:
        before = np.array(z["state"])
    ci, new = coverage_after(before, after, cal["gaze_yaw_pitch_deg"])
    src.save(ci, "fig2-coverage.png", optimize=True)
    e = T[FIX - 1]
    return {"fixation": FIX, "gaze_deg": cal["gaze_yaw_pitch_deg"], "points": int(len(xyz)),
            "match_lines": len(picks), "fusion_matched": e["fusion"]["matched"], "fusion_new": e["fusion"]["new"],
            "map_after": e["fusion"]["map_after"], "new_cells": int(new.sum()), "kind": e["kind"]}


# ------------------------------------------------------------------ Figure 3: coverage at four stages
def figure3(src: Sources, run: Path, sh: np.ndarray, dh: np.ndarray, n_fix: int) -> dict:
    out = {}
    for k in STAGES:
        if k == n_fix:
            with np.load(src.read(run / "coverage.npz")) as z:
                st = np.array(z["state"])
        else:
            with np.load(src.read(run / f"policy/state-{k:04d}.npz")) as z:
                st = np.array(z["state"])
        src.save(Image.fromarray(DM.state_image(st, 1080, 540)), f"fig3-coverage-{k:04d}.png", optimize=True)
        out[k] = {"seen_pct": round(100 * float(sh[k - 1]), 2), "depth_pct": round(100 * float(dh[k - 1]), 2)}
    return out


# ------------------------------------------------------------------ Figure 4: the whole gaze trajectory
def figure4(src: Sources, backdrop: Path, T: list[dict], note: str = "") -> dict:
    """(a) the local walks with the landing point of every global jump; (b) the global jumps alone."""
    w, h = 2000, 1000
    base = Image.open(src.read(backdrop)).convert("RGB").resize((w, h), Image.BILINEAR)
    base = Image.blend(base, Image.new("RGB", (w, h), (255, 255, 255)), 0.62)
    box = (0, 0, w, h)
    dirs = X.direction(np.array([e["yaw_deg"] for e in T]), np.array([e["pitch_deg"] for e in T]))
    xs, ys = VS.to_xy([e["yaw_deg"] for e in T], [e["pitch_deg"] for e in T], box)
    for panel in ("local", "global"):
        img = base.copy()
        d = ImageDraw.Draw(img)
        for yaw in range(-180, 181, 45):
            x, _ = VS.to_xy(yaw, 0, box)
            d.line([x, 0, x, h], fill=S.FAINT, width=1)
        for pitch in range(-90, 91, 30):
            _, y = VS.to_xy(0, pitch, box)
            d.line([0, y, w, y], fill=S.FAINT, width=1)
        for k in range(1, len(T)):
            if T[k]["kind"] == panel:
                VS.draw_path(d, box, VS.arc(dirs[k - 1], dirs[k]), S.OI_BLUE if panel == "local" else S.OI_VERM,
                             panel == "global", width=4 if panel == "local" else 3)
        for k, e in enumerate(T):
            if panel == "local":
                col, r = (S.OI_VERM, 7) if e["kind"] == "global" else (S.OI_BLUE, 5)
            else:
                col, r = (S.OI_VERM, 6) if e["kind"] == "global" else (S.MUTED, 3)
            d.ellipse([xs[k] - r - 2, ys[k] - r - 2, xs[k] + r + 2, ys[k] + r + 2], fill=(255, 255, 255))
            d.ellipse([xs[k] - r, ys[k] - r, xs[k] + r, ys[k] + r], fill=col)
        S.crosshair(d, float(xs[0]), float(ys[0]), r=20)
        S.square(d, float(xs[-1]), float(ys[-1]), r=10, color=S.INK)
        if note:
            stamp_corner(img, note)
        src.save(img, f"fig4-{panel}.jpg", quality=88, optimize=True)
    return {"start_deg": [T[0]["yaw_deg"], T[0]["pitch_deg"]], "end_deg": [T[-1]["yaw_deg"], T[-1]["pitch_deg"]]}


# ------------------------------------------------------------------ Figure 5 data: SEEN / DEPTH growth
def figure5(src: Sources, sh: np.ndarray, dh: np.ndarray, T: list[dict]) -> None:
    rows = ["fixation,seen,depth"] + [f"{i + 1},{100 * s:.4f},{100 * dd:.4f}" for i, (s, dd) in enumerate(zip(sh, dh))]
    src.text("fig5-growth-356.csv", "\n".join(rows) + "\n")
    glob = ["fixation"] + [str(e["n"]) for e in T if e["kind"] == "global"]
    src.text("fig5-global-356.csv", "\n".join(glob) + "\n")


# ------------------------------------------------------------------ Figure 6: final reconstruction and reference
def figure6(src: Sources, run: Path, demo: Path) -> None:
    for kind in ("final", "reference"):
        for what in ("rgb", "depth", "instance"):
            im = Image.open(src.read(demo / f"{kind}-{what}-panorama.png")).convert("RGB")
            if im.size != (1440, 720):
                im = im.resize((1440, 720), Image.NEAREST if what != "rgb" else Image.BICUBIC)
            if what == "rgb":
                src.save(im, f"fig6-{kind}-{what}.jpg", quality=90, optimize=True)
            else:
                src.save(im, f"fig6-{kind}-{what}.png", optimize=True)
    final = demo / "demo-final.png"
    if sha256(final) != DEMO_FINAL_SHA256:
        raise SystemExit("STOP demo-final.png is not the frozen demo still")
    src.read(final)
    src.save(Image.open(final).convert("RGB").crop(MAP3D_BOX), "fig6-map3d.jpg", quality=92, optimize=True)
    with np.load(src.read(run / "evaluation.npz")) as z:
        rc, covered = z["cells_rc"], z["covered"]
    st = np.zeros((360, 720), np.int8)
    st[rc[:, 0], rc[:, 1]] = np.where(covered, 2, 1)
    rgb = np.empty((360, 720, 3), np.uint8)
    rgb[st == 0], rgb[st == 1], rgb[st == 2] = (255, 255, 255), S.INK, (178, 214, 196)   # no hit / missed / covered
    src.save(upscale(rgb, 2), "fig6-evaluation.png", optimize=True)


# ------------------------------------------------------------------ the gaze lattices (no run needed)
def lattice_view(L: dict, ring: np.ndarray, rings: list[np.ndarray], size: int = 1000) -> Image.Image:
    """A gaze lattice on the hemisphere of directions centred at yaw 52 / pitch 20 degrees, as seen from the head
    (orthographic; yaw increases to the right, as in the panoramas): every gaze, the ring circles, and the 12-degree
    footprints of one ring."""
    k = 2                                                           # supersampling
    n = size * k
    z = X.direction(52.0, 20.0)
    right = np.cross(z, [0.0, 1.0, 0.0])
    right /= np.linalg.norm(right)
    up = np.cross(right, z)
    rad = 0.485 * n

    def to2(d: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        d = np.asarray(d, np.float64)
        d = d / np.linalg.norm(d, axis=-1, keepdims=True)
        return n / 2 + rad * (d @ right), n / 2 - rad * (d @ up), d @ z

    img = Image.new("RGB", (n, n), (255, 255, 255))
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([n / 2 - rad, n / 2 - rad, n / 2 + rad, n / 2 + rad], fill=(250, 250, 248), outline=S.FAINT, width=2 * k)
    for i in ring:                                                  # the footprints of one ring
        x, y, dep = to2(footprint_outline(float(L["yaw_deg"][i]), float(L["pitch_deg"][i])))
        if dep.min() > 0.02:
            d.polygon(list(zip(x.tolist(), y.tolist())), fill=S.OI_ORANGE + (44,))
            d.line(list(zip(x.tolist(), y.tolist())), fill=S.OI_ORANGE + (255,), width=3 * k, joint="curve")
    for c in rings:                                                 # the rings themselves
        x, y, dep = to2(c)
        for j in range(len(x) - 1):
            if dep[j] > 0 and dep[j + 1] > 0:
                d.line([x[j], y[j], x[j + 1], y[j + 1]], fill=(150, 170, 190, 255), width=k)
    x, y, dep = to2(L["dir"])
    for xx, yy, dd in zip(x, y, dep):
        if dd > 0:
            r = (4.0 + 3.0 * float(dd)) * k
            d.ellipse([xx - r, yy - r, xx + r, yy + r], fill=S.OI_BLUE + (255,))
    ax, ay, _ = to2(np.array([1.0, 0.0, 0.0]))                      # the eye baseline axis (+X) and the start gaze
    S.square(d, float(ax), float(ay), r=11 * k, color=S.OI_VERM)
    sx, sy, _ = to2(X.direction(0.0, 0.0))
    S.crosshair(d, float(sx), float(sy), r=13 * k, width=3 * k)
    return img.resize((size, size), Image.LANCZOS)


def figure_lattices(src: Sources) -> dict:
    t = np.radians(np.linspace(0.0, 360.0, 361))
    P, B = X.build_lattice(), X.build_baseline_lattice()
    pitches = sorted(set(np.round(P["pitch_deg"], 6)))
    rings_p = [X.direction(np.degrees(t), np.full_like(t, p)) for p in pitches if abs(p) < 90]
    thetas = [X.LATTICE_CAP_DEG + i * X.LATTICE_AXIS_STEP_DEG for i in range(17)]
    rings_b = [np.stack([np.full_like(t, math.cos(math.radians(a))), math.sin(math.radians(a)) * np.sin(t),
                         -math.sin(math.radians(a)) * np.cos(t)], 1) for a in thetas]
    theta_b = np.degrees(np.arccos(np.clip(B["dir"][:, 0], -1, 1)))
    src.save(lattice_view(P, np.flatnonzero(np.abs(P["pitch_deg"] - 10.0) < 1e-6), rings_p), "lattice-pitch.png",
             optimize=True)
    src.save(lattice_view(B, np.flatnonzero(np.abs(theta_b - thetas[4]) < 1e-6), rings_b), "lattice-baseline.png",
             optimize=True)
    w = X.CELL_W.reshape(-1)
    return {"pitch": {"gazes": len(P["dir"]), "footprint_area_over_4pi": round(float(sum(w[f].sum() for f in P["footprints"]) / X.SPHERE_SR), 4)},
            "baseline": {"gazes": len(B["dir"]), "footprint_area_over_4pi": round(float(sum(w[f].sum() for f in B["footprints"]) / X.SPHERE_SR), 4),
                         "highlighted_ring_theta_deg": thetas[4]}}


# ------------------------------------------------------------------ numbers quoted in the text (DERIVED from the run)
def tex_int(n: int) -> str:
    return f"{int(n):,d}".replace(",", "{,}")


def control_values(T: list[dict], sh: np.ndarray, dh: np.ndarray, summary: dict) -> dict[str, str]:
    """Every control-path number that the .tex states literally, formatted as the .tex writes it (from the run, or
    from its signature: gazes, kinds, SEEN / DEPTH histories and the run summary)."""
    kinds = [e["kind"] for e in T]
    g = kinds.index("global") + 1
    v = {"fixations": f"{len(T)} fixations", "local / global": f"{kinds.count('local')} / {kinds.count('global')}",
         "surfels": tex_int(summary["final_surfels"]), "stop": summary["stop_reason"],
         "first global jump": f"first global jump is \\#{g}", "99 % SEEN at": f"\\#{int(np.argmax(sh >= 0.99)) + 1}",
         "decisions": f"{len(T) - 1} decisions"}
    for k in STAGES:
        v[f"SEEN / DEPTH after {k}"] = f"\\textsc{{seen}} \\pct{{{100 * sh[k - 1]:.2f}}}, \\textsc{{depth}} \\pct{{{100 * dh[k - 1]:.2f}}}"
    for a, b in PHASES:
        nl, ng = kinds[a - 1:b].count("local"), kinds[a - 1:b].count("global")
        v[f"phase {a}-{b}"] = f"{nl} & {ng} & \\pct{{{100 * sh[b - 1]:.2f}}} & \\pct{{{100 * dh[b - 1]:.2f}}}"
    d = X.direction(np.array([e["yaw_deg"] for e in T]), np.array([e["pitch_deg"] for e in T]))
    step = np.degrees(np.arccos(np.clip((d[1:] * d[:-1]).sum(1), -1.0, 1.0)))
    for kind in ("local", "global"):
        m = np.median(step[[i for i in range(len(step)) if kinds[i + 1] == kind]])
        v[f"median {kind} saccade"] = f"{m:.0f}\\degr"
    jumps = sum(step[i] for i in range(len(step)) if kinds[i + 1] == "global")
    v["gaze path in jumps"] = f"{tex_int(round(jumps))}\\degr{{}} of {tex_int(round(step.sum()))}\\degr{{}}"
    gain = 100 * np.diff(np.concatenate([[0.0], sh]))
    v["mean SEEN gain, first phase"] = f"\\pct{{{gain[:PHASES[0][1]].mean():.2f}}}"
    v["mean SEEN gain, last phase"] = f"\\pct{{{gain[PHASES[2][0] - 1:].mean():.2f}}}"
    e = T[FIX - 1]
    v["Figure 2 gaze"] = f"yaw ${e['yaw_deg']:.1f}\\degr$, pitch ${e['pitch_deg']:.1f}\\degr$"
    return v


def run_values(run: Path, traj: dict, ev: dict, st: np.ndarray) -> dict[str, str]:
    """The remaining literal numbers: they need the run itself."""
    p, a = ev["primary_all_geometry"], ev["secondary_authored_index_gt_0"]
    s, nn = traj["seconds_sum"], ev["covered_cells_nn_distance_mm"]
    return {"cells": f"{tex_int(p['covered_cells'])} / {tex_int(p['reference_cells'])}",
            "cell coverage": f"\\pct{{{100 * p['cell_coverage']:.2f}}}",
            "solid-angle coverage": f"\\pct{{{100 * p['solid_angle_coverage']:.2f}}}",
            "authored solid angle": f"\\pct{{{100 * a['solid_angle_coverage']:.2f}}}",
            "nearest surfel": f"median {nn['median']:.2f}\\,mm, 90th percentile {nn['p90']:.2f}\\,mm",
            "wall": f"{traj['wall_seconds']:.0f}\\,s",
            "breakdown": " / ".join(f"{s[k]:.1f}" for k in ("render", "fusion", "correspondence", "geometry", "policy")),
            "UNSEEN cells": f"{int((st == X.UNSEEN).sum())} \\textsc{{unseen}} cells",
            "SEEN-without-depth cells": f"{int((st == X.SEEN).sum())} cells",
            "render seconds per pair": f"{s['render'] / traj['fixations']:.2f}\\,s"}


def check_text(tex: str, values: dict[str, str]) -> list[str]:
    """Names of the values that the .tex does not contain literally (whitespace-insensitive)."""
    flat = " ".join(tex.split())
    return [f"{k}: {v!r}" for k, v in values.items() if " ".join(v.split()) not in flat]


def macros(run: Path, T: list[dict], fig2: dict) -> dict[str, str]:
    pts = np.array([e["correspondence"]["valid"] for e in T])
    fu = np.array([e["seconds"]["fusion"] for e in T])
    return {"FxPoints": tex_int(fig2["points"]), "FxMatched": tex_int(fig2["fusion_matched"]),
            "FxNew": tex_int(fig2["fusion_new"]), "FxMapAfter": tex_int(fig2["map_after"]),
            "PtsMedian": tex_int(round(float(np.median(pts)))), "PtsMin": tex_int(pts.min()), "PtsMax": tex_int(pts.max()),
            "MapMB": tex_int(round((run / "final-map.npz").stat().st_size / 1e6)),
            "FusFirst": f"{fu[:100].mean():.2f}", "FusLast": f"{fu[-100:].mean():.2f}", "FusMax": f"{fu.max():.2f}"}


def write_macros(src: Sources, values: dict[str, str] | None) -> None:
    lines = ["% Written by make_figures.py; do not edit.  Run-derived numbers quoted in the text."]
    if values is None:
        lines += ["% DRAFT: these need the run products.", r"\newcommand{\reportdraft}{1}"]
        lines += [f"\\newcommand{{\\{k}}}{{\\pendingvalue}}" for k in PENDING_MACROS]
    else:
        if set(values) != set(PENDING_MACROS):
            raise SystemExit("STOP the macro list changed")
        lines += [f"\\newcommand{{\\{k}}}{{{values[k]}}}" for k in PENDING_MACROS]
    src.text("report-facts.tex", "\n".join(lines) + "\n")


# ------------------------------------------------------------------ draft mode: what the committed signature allows
def stamp_corner(img: Image.Image, text: str) -> None:
    d = ImageDraw.Draw(img, "RGBA")
    f = S.font(max(14, img.width // 62), bold=True)
    x0, y0, x1, y1 = d.textbbox((0, 0), text, font=f)
    w, h, m = x1 - x0, y1 - y0, img.width // 100
    d.rectangle([m, img.height - 3 * m - h, 3 * m + w, img.height - m], fill=S.WINE + (235,))
    d.text((2 * m - x0, img.height - 2 * m - h - y0), text, font=f, fill=(255, 255, 255))


def stamp_pending(img: Image.Image, text: str) -> Image.Image:
    img = Image.blend(img.convert("RGB"), Image.new("RGB", img.size, (255, 255, 255)), 0.45)
    d = ImageDraw.Draw(img, "RGBA")
    size = max(12, min(img.width // 16, img.height // 9))
    lines = ["PENDING", text]
    fs = [S.font(size, bold=True), S.font(max(10, int(size * 0.55)), bold=True)]
    while max(d.textlength(t, font=f) for t, f in zip(lines, fs)) > 0.94 * img.width:
        fs = [S.font(f.size - 1, bold=True) for f in fs]
    hh = int(1.35 * (fs[0].size + fs[1].size))
    y = (img.height - hh) // 2
    d.rectangle([0, y - fs[1].size // 2, img.width, y + hh + fs[1].size // 2], fill=S.WINE + (225,))
    d.text((img.width / 2, y), lines[0], font=fs[0], fill=(255, 255, 255), anchor="ma")
    d.text((img.width / 2, y + 1.3 * fs[0].size), lines[1], font=fs[1], fill=(255, 255, 255), anchor="ma")
    return img


def draft(signature: Path) -> None:
    src = Sources()
    sig = json.loads(src.read(signature).read_text())
    T = [{k: f[k] for k in ("n", "kind", "yaw_deg", "pitch_deg")} for f in sig["fixations"]]
    sh, dh = (np.array([float.fromhex(h) for h in sig["coverage"][k]["hex"]]) for k in ("seen_history", "depth_history"))
    # the SEEN state after every fixation follows from the gazes alone; it must reproduce the signature's SEEN history
    st, states, worst = np.zeros((X.H, X.W), np.int8), {}, 0.0
    for e, s_ in zip(T, sh):
        X.update_coverage(st, e["yaw_deg"], e["pitch_deg"], np.zeros((0, 3)))
        worst = max(worst, abs(X.fractions(st)[0] - s_))
        states[e["n"]] = st.copy()
    if worst > 1e-12:
        raise SystemExit(f"STOP the gazes do not reproduce the signature's SEEN history (off by {worst:.2e})")
    first = HERE / "figures"
    for k in STAGES:                                               # coverage: SEEN is exact, its DEPTH part is not known
        im = Image.fromarray(DM.state_image(states[k], 1080, 540))
        stamp_corner(im, "DRAFT: SEEN exact; the DEPTH split is pending")
        src.save(im, f"fig3-coverage-{k:04d}.png", optimize=True)
    gaze = (T[FIX - 1]["yaw_deg"], T[FIX - 1]["pitch_deg"])
    ci, new = coverage_after(states[FIX - 1], states[FIX], gaze)
    stamp_corner(ci, "DRAFT: SEEN exact; the DEPTH split is pending")
    src.save(ci, "fig2-coverage.png", optimize=True)
    figure4(src, first / "fig6-reference-rgb.jpg", T, "DRAFT backdrop: Blender reference")
    figure5(src, sh, dh, T)
    lat = figure_lattices(src)
    rev = "active-foveal-3d-vision-tech-report"                    # first-edition images, stamped, as layout placeholders
    for name in ("fig2-pair.png", "fig2-depth.png", "fig2-patch3d.png", "fig6-final-rgb.jpg", "fig6-final-depth.png",
                 "fig6-final-instance.png", "fig6-map3d.jpg", "fig6-evaluation.png"):
        blob = subprocess.run(["git", "show", f"{rev}:docs/technical-report/figures/{name}"], cwd=REPO, check=True,
                              capture_output=True).stdout
        im = stamp_pending(Image.open(io.BytesIO(blob)), "first-edition image (542-fixation run)")
        src.save(im, name, **({"quality": 85} if name.endswith("jpg") else {"optimize": True}))
        src.pending.append(name)
    src.pending += [f"fig3-coverage-{k:04d}.png (DEPTH)" for k in STAGES] + ["fig2-coverage.png (DEPTH)", "fig4-*.jpg (backdrop)"]
    write_macros(src, None)
    values = control_values(T, sh, dh, sig["summary"])
    finish(src, "draft", {"signature": str(signature.name), "signature_source_run": sig["source_run"],
                          "seen_history_max_abs_difference": worst, "fig2": {"fixation": FIX, "gaze_deg": gaze, "new_cells": int(new.sum())},
                          "lattices": lat, "text_values": values}, values)


def finish(src: Sources, mode: str, facts: dict, values: dict[str, str]) -> None:
    (OUT / "figure-sources.json").write_text(json.dumps({"schema": "active-foveal-report-figures-2", "mode": mode,
                                                         "pending": src.pending, "facts": facts, "inputs": src.inputs,
                                                         "outputs": src.outputs}, indent=1, sort_keys=True) + "\n")
    bad = check_text(TEX.read_text(), values)
    for b in bad:
        print(f"[report-figures] FAIL not in the text: {b}", flush=True)
    print(f"[report-figures] mode {mode}: wrote {len(src.outputs)} files, {len(src.pending)} pending; text check "
          f"{len(values) - len(bad)} / {len(values)}", flush=True)
    if bad:
        raise SystemExit(1)


def selftest() -> None:
    """check_text must accept the text it is given and reject a changed digit, a missing value and a swapped pair."""
    tex = r"stopped after 356 fixations (315 / 40) with \pct{99.26}"
    ok = {"a": "356 fixations", "b": "315 / 40", "c": r"\pct{99.26}"}
    cases = [(ok, 0), ({**ok, "a": "357 fixations"}, 1), ({**ok, "b": "40 / 315"}, 1), ({**ok, "d": "16{,}943{,}073"}, 1)]
    good = [len(check_text(tex, v)) == n for v, n in cases]
    print(f"[report-figures] SELFTEST {'PASS' if all(good) else 'FAIL'} ({sum(good)}/{len(good)})")
    raise SystemExit(0 if all(good) else 1)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", nargs="?", choices=("selftest",))
    ap.add_argument("--shared", default="/home/lvelho/rd/f3d-vision")
    ap.add_argument("--draft", metavar="SIGNATURE", type=Path)
    a = ap.parse_args()
    if a.command == "selftest":
        selftest()
    OUT.mkdir(exist_ok=True)
    if a.draft:
        draft(a.draft)
        return
    shared = Path(a.shared)
    run, demo, cache = shared / RUN_REL, shared / DEMO_REL, shared / CACHE_REL
    src = Sources()
    fz = verify_freeze(run)
    traj = json.loads(src.read(run / "trajectory.json").read_text())
    T = traj["trajectory"]
    with np.load(src.read(run / "coverage.npz")) as z:
        sh, dh, st = np.array(z["seen_history"]), np.array(z["depth_history"]), np.array(z["state"])
    ev = json.loads(src.read(run / "evaluation.json").read_text())
    facts = {"run": str(run), "run_freeze_sha256": sha256(run / "freeze.json"), "run_code": fz["code"],
             "fig2": figure2(src, run, cache, T), "fig3": figure3(src, run, sh, dh, len(T)),
             "fig4": figure4(src, demo / "final-rgb-panorama.png", T), "lattices": figure_lattices(src)}
    figure5(src, sh, dh, T)
    figure6(src, run, demo)
    m = macros(run, T, facts["fig2"])
    write_macros(src, m)
    values = {**control_values(T, sh, dh, traj), **run_values(run, traj, ev, st)}
    finish(src, "final", {**facts, "macros": m, "text_values": values}, values)


if __name__ == "__main__":
    main()
