"""원본 글자 잉크 영역을 정밀 측정해 한글을 그 영역에 딱 맞게 그림"""
import os, sys
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
import imgedit as ie


def segs(prof, gap=2):
    out = []; i = 0; n = len(prof)
    while i < n:
        if prof[i]:
            s = i
            while i < n and prof[i:i + gap].any():
                i += 1
            e = i
            while e > s and not prof[e - 1]:
                e -= 1
            out.append((s, e))
        i += 1
    return out


def ink_box(m, box=None, drop_ends=False, gap=2):
    if box:
        x0, y0, x1, y1 = box
        mm = np.zeros_like(m); mm[y0:y1, x0:x1] = m[y0:y1, x0:x1]; m = mm
    cs = segs(m.any(0), gap)
    if drop_ends and len(cs) >= 3:
        cs = cs[1:-1]
    xs0, xs1 = cs[0][0], cs[-1][1]
    sub = m[:, xs0:xs1]
    ys = np.nonzero(sub.any(1))[0]
    return (xs0, ys.min(), xs1, ys.max() + 1)


def place(mask, bb, minx=0.80, maxx=1.20, ow=0, lim=None):
    """mask(L)를 bb(잉크 영역) 높이에 맞추고 폭은 비율 제한 안에서 bb 폭에 맞춤 → (float 배열, ox, oy)"""
    x0, y0, x1, y1 = bb
    bw, bh = x1 - x0, y1 - y0
    nat = mask.width * bh / mask.height
    r = bw / nat
    r = min(max(r, minx), maxx)
    tw = int(round(nat * r)); th = bh
    lw = (lim[1] - lim[0]) if lim else bw
    oy = y0
    if tw > lw:  # 넘치면 폭 압축(최대 0.62배), 그 이상은 높이를 줄임
        if lw / nat < minx:
            th = max(1, int(bh * (lw / nat) / minx)); oy = y0 + (bh - th) // 2
        tw = lw
    sub = mask.resize((max(1, tw * 4), th * 4), Image.LANCZOS).resize((max(1, tw), th), Image.LANCZOS)
    ox = x0 + (bw - tw) // 2
    if lim:
        ox = int(min(max(ox, lim[0]), lim[1] - tw))
    return np.array(sub, np.float32) / 255, ox, oy


def paint(size, pieces, F, oc, ow, inner=None, iw=1, glow=None):
    W, H = size
    M = np.zeros((H, W), np.float32)
    for sub, ox, oy in pieces:
        h, w = sub.shape
        ys0, xs0 = max(0, oy), max(0, ox); ys1, xs1 = min(H, oy + h), min(W, ox + w)
        M[ys0:ys1, xs0:xs1] = np.maximum(M[ys0:ys1, xs0:xs1], sub[ys0 - oy:ys1 - oy, xs0 - ox:xs1 - ox])
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * ow + 1, 2 * ow + 1))
    O = cv2.dilate(M, k) if ow else M.copy()
    rgb = F * M[..., None] + np.array(oc, np.float32) * (1 - M[..., None])
    if inner is not None:
        k2 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * iw + 1, 2 * iw + 1))
        I = np.clip(cv2.dilate(M, k2) - M, 0, 1)
        rgb = rgb * (1 - I[..., None]) + np.array(inner, np.float32) * I[..., None]
    A = np.clip(O, 0, 1)
    if glow is not None:
        gc, gr, ga = glow
        G = np.clip(cv2.GaussianBlur(O, (0, 0), gr) * 1.6, 0, 1) * ga
        a2 = A + G * (1 - A)
        rgb = (rgb * A[..., None] + np.array(gc, np.float32) * (G * (1 - A))[..., None]) / np.maximum(a2, 1e-6)[..., None]
        A = a2
    return np.dstack([rgb, A * 255]), M


def ring_color(a, m, r=2):
    ring = cv2.dilate(m.astype(np.uint8), np.ones((2 * r + 1, 2 * r + 1), np.uint8)).astype(bool) & ~m
    ring &= a[..., 3] > 100
    if ring.sum() < 5:
        return (12, 8, 20)
    return tuple(np.median(a[ring][:, :3], 0))


def glow_of(a, m):
    """글자 주변 반투명 후광 색·세기 추정"""
    far = cv2.dilate(m.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool) & ~cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    al = a[..., 3][far]
    if far.sum() < 10 or np.median(al) < 25:
        return None
    sel = far & (a[..., 3] > 25)
    return (tuple(np.median(a[sel][:, :3], 0)), 3, float(np.clip(np.median(al) / 255 * 1.4, 0.2, 0.9)))


def to_img(res):
    return Image.fromarray(np.clip(res, 0, 255).astype(np.uint8), 'RGBA')
