"""Deterministic synthetic "phone photo of a printed page" degradation.

degrade(page_png, out_jpg, seed) applies, in order:
  ink/paper toning  -> paper tint (warm/grey), ink not pure black
  placement         -> page placed on a darker desk background
  geometry          -> small rotation + perspective (corner jitter)
  lighting          -> smooth illumination gradient + soft shadow band
  optics            -> Gaussian blur (defocus)
  resolution        -> downscale (lower effective dpi)
  sensor            -> Gaussian noise
  compression       -> JPEG at moderate quality
Everything random is drawn from numpy.random.default_rng(seed), so reruns are identical.
"""
from __future__ import annotations

import json
import sys

import cv2
import numpy as np


def degrade(src: str, dst: str, seed: int, strength: float = 1.0) -> dict:
    rng = np.random.default_rng(seed)
    img = cv2.imread(src, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise RuntimeError(f"cannot read {src}")
    h, w = img.shape
    ink = img.astype(np.float32) / 255.0  # 1 = paper, 0 = ink

    p = {}
    # 1. paper tint and ink colour (BGR)
    paper = np.array([0.80, 0.88, 0.93]) + rng.uniform(-0.04, 0.04, 3)
    ink_col = np.array([0.12, 0.12, 0.14]) + rng.uniform(0, 0.06)
    page = ink[..., None] * paper + (1 - ink[..., None]) * ink_col
    p["paper_bgr"] = paper.round(3).tolist()

    # 2. place on a desk background with a margin
    m = int(0.06 * max(h, w))
    desk = np.array([0.30, 0.36, 0.42]) + rng.uniform(-0.05, 0.05, 3)
    canvas = np.ones((h + 2 * m, w + 2 * m, 3), np.float32) * desk
    canvas[m:m + h, m:m + w] = page
    H, W = canvas.shape[:2]

    # 3. rotation + perspective: page corners jittered, then mapped to output
    ang = rng.uniform(-2.5, 2.5) * strength
    jit = 0.025 * strength * min(h, w)
    corners = np.float32([[m, m], [m + w, m], [m + w, m + h], [m, m + h]])
    c = np.float32([W / 2, H / 2])
    rot = np.deg2rad(ang)
    R = np.array([[np.cos(rot), -np.sin(rot)], [np.sin(rot), np.cos(rot)]], np.float32)
    dst_c = (corners - c) @ R.T + c + rng.uniform(-jit, jit, (4, 2)).astype(np.float32)
    M = cv2.getPerspectiveTransform(corners, dst_c.astype(np.float32))
    canvas = cv2.warpPerspective(canvas, M, (W, H), flags=cv2.INTER_LINEAR,
                                 borderMode=cv2.BORDER_CONSTANT, borderValue=tuple(desk.tolist()))
    p["rotation_deg"] = round(float(ang), 3)

    # 4. uneven lighting: linear gradient + soft diagonal shadow band
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    gdir = rng.uniform(0, 2 * np.pi)
    g = (np.cos(gdir) * (xx / W - 0.5) + np.sin(gdir) * (yy / H - 0.5))
    light = 1.0 - 0.25 * strength * (g + 0.5)
    sdir = rng.uniform(0, 2 * np.pi)
    d = np.cos(sdir) * (xx - W * rng.uniform(0.2, 0.8)) + np.sin(sdir) * (yy - H * rng.uniform(0.2, 0.8))
    shadow = 1.0 - 0.30 * strength / (1.0 + np.exp(d / (0.04 * max(H, W))))
    canvas = canvas * (light * shadow)[..., None]
    p["shadow_depth"] = round(0.30 * strength, 3)

    # 5. defocus blur
    sigma = rng.uniform(1.0, 1.6) * strength
    canvas = cv2.GaussianBlur(canvas, (0, 0), sigma)
    p["blur_sigma_px300"] = round(float(sigma), 3)

    # 6. lower resolution (phone photo of a full page ~ 150-200 dpi effective)
    scale = rng.uniform(0.55, 0.68) / max(strength, 1e-6) ** 0.25
    canvas = cv2.resize(canvas, (int(W * scale), int(H * scale)), interpolation=cv2.INTER_AREA)
    p["scale"] = round(float(scale), 3)

    # 7. sensor noise
    canvas = canvas + rng.normal(0, 0.015 * strength, canvas.shape).astype(np.float32)

    # 8. JPEG
    q = int(rng.integers(55, 72))
    out = np.clip(canvas * 255, 0, 255).astype(np.uint8)
    if not cv2.imwrite(dst, out, [cv2.IMWRITE_JPEG_QUALITY, q]):
        raise RuntimeError(f"cannot write {dst}")
    p["jpeg_quality"] = q
    p["seed"] = seed
    p["out_size"] = [int(out.shape[1]), int(out.shape[0])]
    return p


if __name__ == "__main__":
    print(json.dumps(degrade(sys.argv[1], sys.argv[2], int(sys.argv[3]))))
