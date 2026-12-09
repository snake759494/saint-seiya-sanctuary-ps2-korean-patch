"""그림 글자 교체 도구: TIM 인코드, 원본 글자 스타일 추출, 한글 라벨 렌더"""
import os, sys, struct
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
import tim, fjf
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = {'gothic': 'NanumSquareNeo-eHv.ttf', 'gothicb': 'NanumSquareNeo-dEb.ttf',
         'serif': 'SeoulHangangEB.ttf', 'serifb': 'SeoulHangangB.ttf'}


# ---------- 컨테이너 경로 접근 ----------
def get(b, path):
    for k in path:
        b = fjf.fjf_parse(b)['items'][k]
    return b


def put(b, path, new):
    if not path:
        return new
    p = fjf.fjf_parse(b)
    items = list(p['items'])
    items[path[0]] = put(items[path[0]], path[1:], new)
    return fjf.fjf_build(p, items)


# ---------- TIM 인코드 (8bpp/4bpp, CLUT 32bit) ----------
def encode(tb, img, pi=0):
    h = tim.pics(tb)[pi]
    assert img.size == (h['w'], h['h'])
    ncol = h['cc']
    arr = np.array(img.convert('RGBA'))
    # 알파 0 픽셀 색 통일(양자화 낭비 방지)
    arr[arr[..., 3] == 0] = 0
    q = Image.fromarray(arr, 'RGBA').quantize(ncol, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    pal = q.getpalette('RGBA')[:ncol * 4]
    pal += [0] * (ncol * 4 - len(pal))
    idx = np.array(q, dtype=np.uint8)
    cols = [tuple(pal[i * 4:i * 4 + 4]) for i in range(ncol)]
    cols = [(r, g, b_, (a + 1) // 2) for r, g, b_, a in cols]
    if h['it'] == 5 and not (h['ct'] & 0x80):
        cols = tim.swz(cols)
    out = bytearray(tb)
    io = h['o'] + h['hs']
    if h['it'] == 5:
        out[io:io + h['w'] * h['h']] = idx.tobytes()
    else:
        flat = idx.flatten()
        pk = bytes((flat[i] & 15) | ((flat[i + 1] & 15) << 4) for i in range(0, len(flat), 2))
        out[io:io + len(pk)] = pk
    co = io + h['isz']
    out[co:co + 4 * ncol] = b''.join(bytes(c) for c in cols)
    return bytes(out)


def decode(tb):
    return tim.decode(tb)


# ---------- 스타일 추출 ----------
def style(img, box=None):
    a = np.array(img.convert('RGBA')).astype(float)
    m = a[..., 3] > 100
    if box:
        x0, y0, x1, y1 = box
        mm = np.zeros_like(m); mm[y0:y1, x0:x1] = m[y0:y1, x0:x1]; m = mm
    ys, xs = np.nonzero(m)
    if len(ys) == 0:
        return None
    bb = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    lum = a[..., :3] @ [0.3, 0.59, 0.11]
    L = lum[m]
    lo, hi = np.percentile(L, 20), np.percentile(L, 65)
    outline = a[m & (lum <= lo)][:, :3].mean(0)
    fillm = m & (lum >= hi)
    H = bb[3] - bb[1]
    grad = []
    for y in range(bb[1], bb[3]):
        row = a[y][fillm[y]]
        grad.append(row[:, :3].mean(0) if len(row) else None)
    # 빈 행 보간
    idx = [i for i, g in enumerate(grad) if g is not None]
    if not idx:
        grad = [a[m][:, :3].mean(0)] * H
    else:
        for i in range(H):
            if grad[i] is None:
                j = min(idx, key=lambda k: abs(k - i)); grad[i] = grad[j]
    return dict(bb=bb, outline=outline, grad=np.array(grad))


# ---------- 렌더 ----------
def text_mask(text, font, px, vertical=False, spacing=0.0, shear=0.0):
    """글자 마스크(L, 4배 해상도) — px: 목표 글자 높이(최종 해상도)"""
    S = 4
    f = ImageFont.truetype(os.path.join(R, FONTS.get(font, font)), int(px * S * 1.18))
    if not vertical:
        lines = text.split('\n')
        ims = []
        for ln in lines:
            bb = f.getbbox(ln)
            im = Image.new('L', (bb[2] - bb[0] + 8, int(px * S * 1.25)), 0)
            ImageDraw.Draw(im).text((4 - bb[0], 0), ln, font=f, fill=255)
            ims.append(im)
        w = max(i.width for i in ims); hh = sum(i.height for i in ims)
        out = Image.new('L', (w, hh)); y = 0
        for i in ims:
            out.paste(i, ((w - i.width) // 2, y)); y += i.height
    else:
        cols = text.split('\n')
        cs = int(px * S * 1.05)
        f = ImageFont.truetype(os.path.join(R, FONTS.get(font, font)), int(cs * 0.92))
        gap = int(cs * 0.18)
        colims = []
        for c in cols:
            im = Image.new('L', (cs + 8, cs * max(1, len(c)) + 8), 0); d = ImageDraw.Draw(im)
            y = 4
            toks = []; j = 0
            while j < len(c):
                if c[j] in '!?' and j + 1 < len(c) and c[j + 1] in '!?':
                    toks.append(c[j:j + 2]); j += 2
                else:
                    toks.append(c[j]); j += 1
            im = Image.new('L', (cs + 8 + gap, cs * max(1, len(toks)) + 8), 0); d = ImageDraw.Draw(im)
            for ch in toks:
                if ch == '—':
                    d.rectangle(((cs + 8) // 2 - cs // 12, y + 2, (cs + 8) // 2 + cs // 12, y + cs - 2), fill=255)
                    y += cs; continue
                bb = f.getbbox(ch)
                d.text(((cs + 8 - (bb[2] - bb[0])) // 2 - bb[0], y - bb[1] + (cs - (bb[3] - bb[1])) // 2), ch, font=f, fill=255)
                y += cs
            colims.append(im)
        w = sum(i.width for i in colims); hh = max(i.height for i in colims)
        out = Image.new('L', (w, hh)); x = w
        for i in colims:  # 오른쪽부터
            x -= i.width; out.paste(i, (x, 0))
    if shear:
        w, h = out.size; ex = int(abs(shear) * h)
        out = out.transform((w + ex, h), Image.AFFINE, (1, shear, -ex if shear > 0 else 0, 0, 1, 0), Image.BICUBIC)
    bb = out.getbbox()
    return out.crop(bb) if bb else out


def compose(size, mask, box, st, ow=None, squeeze=True, align='c', shadow=None, glow=None):
    """mask(4배)를 box 안에 맞춰 그라디언트+외곽선으로 합성한 RGBA"""
    S = 4
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    ow = ow if ow is not None else max(1, round(bh / 14))
    th = bh - 2 * ow
    tw = mask.width * th / mask.height
    maxw = bw - 2 * ow
    sx = 1.0
    if tw > maxw:
        if squeeze:
            sx = maxw / tw
        else:
            th = th * maxw / tw; tw = maxw
    tw2 = max(1, int(round(tw * sx))); th = max(1, int(round(th)))
    m = mask.resize((tw2 * S, th * S), Image.LANCZOS).resize((tw2, th), Image.LANCZOS)
    W, H = size
    M = np.zeros((H, W), float)
    if align == 'c':
        ox = x0 + (bw - tw2) // 2
    elif align == 'l':
        ox = x0 + ow
    else:
        ox = x1 - ow - tw2
    oy = y0 + (bh - th) // 2
    sub = np.array(m, float) / 255
    ys, xs = slice(max(0, oy), min(H, oy + th)), slice(max(0, ox), min(W, ox + tw2))
    M[ys, xs] = sub[ys.start - oy:ys.stop - oy, xs.start - ox:xs.stop - ox]
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * ow + 1, 2 * ow + 1))
    O = cv2.dilate(M, k)
    out = np.zeros((H, W, 4), float)
    g = st['grad']; n = len(g)
    for y in range(H):
        t = (y - oy) / max(1, th - 1)
        gi = int(np.clip(t, 0, 1) * (n - 1))
        out[y, :, :3] = g[gi]
    oc = np.array(st['outline'])
    rgb = out[..., :3] * M[..., None] + oc * (1 - M[..., None])
    alpha = np.clip(O, 0, 1) * 255
    res = np.dstack([rgb, alpha])
    if shadow is not None:
        dx, dy, sc = shadow
        sh = np.zeros_like(O); sh[dy:, dx:] = O[:H - dy, :W - dx]
        sa = np.clip(sh - O, 0, 1) * 255 * 0.8
        base = np.dstack([np.tile(np.array(sc, float), (H, W, 1)), sa])
        a1 = res[..., 3:4] / 255; a2 = base[..., 3:4] / 255
        ao = a1 + a2 * (1 - a1)
        res = np.dstack([(res[..., :3] * a1 + base[..., :3] * a2 * (1 - a1)) / np.maximum(ao, 1e-6), ao * 255])
    return Image.fromarray(np.clip(res, 0, 255).astype(np.uint8), 'RGBA')


def over(bg, fg):
    bg = bg.convert('RGBA').copy(); bg.alpha_composite(fg); return bg


def erase(img, box, thr=None, pad=2):
    """불투명 배경 위 글자를 지움(inpaint). box 안 글자 마스크를 색 차이로 추정"""
    a = np.array(img.convert('RGBA'))
    x0, y0, x1, y1 = box
    mask = np.zeros(a.shape[:2], np.uint8); mask[y0:y1, x0:x1] = 255
    rgb = cv2.inpaint(np.ascontiguousarray(a[..., :3]), mask, 5, cv2.INPAINT_TELEA)
    a[..., :3] = rgb
    return Image.fromarray(a, 'RGBA')


# ---------- 색 지도 방식(장 제목 카드 등) ----------
def color_field(img, m):
    """글자 채움 픽셀(m 안의 밝은 쪽) 색을 전체로 퍼뜨린 색 지도"""
    a = np.array(img.convert('RGBA')).astype(np.float32)
    L = a[..., :3] @ np.array([0.3, 0.59, 0.11], np.float32)
    mx = a[..., :3].max(2); mn = a[..., :3].min(2)
    sat = (mx - mn) / np.maximum(mx, 1)
    thr = np.percentile(L[m], 35)
    st_ = np.percentile(sat[m & (L >= thr)], 40)
    fill = m & (L >= thr) & (sat >= st_)
    if fill.sum() < 20:
        fill = m & (L >= thr)
    src = (~fill).astype(np.uint8)
    d, lab = cv2.distanceTransformWithLabels(src, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(fill)
    # 라벨 → 좌표
    zero = np.zeros(lab.max() + 1, np.int64); zy = zero.copy(); zx = zero.copy()
    zl = lab[fill]; zy[zl] = ys; zx[zl] = xs
    F = a[zy[lab], zx[lab], :3]
    F = cv2.GaussianBlur(F, (0, 0), 5)
    Lf = (F @ np.array([0.3, 0.59, 0.11], np.float32))[..., None]
    F = np.clip(Lf + (F - Lf) * 1.35, 0, 255)
    return F


def lines_of(m, gap=3):
    """마스크를 가로줄 단위로 나눔 → [(x0,y0,x1,y1)]"""
    rows = m.any(1); out = []; y = 0; H = len(rows)
    while y < H:
        if rows[y]:
            s = y
            while y < H and rows[y:y + gap].any():
                y += 1
            e = y
            while e > s and not rows[e - 1]:
                e -= 1
            cols = np.nonzero(m[s:e].any(0))[0]
            if e - s > 6:
                out.append((cols.min(), s, cols.max() + 1, e))
        y += 1
    return out


def draw_field(size, items, F, oc=(10, 10, 20), ow=3, inner=None, iw=1):
    """items: [(mask4x, box)] — 색 지도 F 로 칠하고 외곽선"""
    W, H = size
    M = np.zeros((H, W), np.float32)
    for mask, box in items:
        x0, y0, x1, y1 = box[:4]
        bw, bh = x1 - x0, y1 - y0
        th = bh; tw = mask.width * th / mask.height
        if tw > bw:
            tw = bw
        tw, th = max(1, int(tw)), max(1, int(th))
        sub = np.array(mask.resize((tw, th), Image.LANCZOS), np.float32) / 255
        if box[4:] and box[4] == 'r':
            ox = x1 - tw
        elif box[4:] and box[4] == 'c':
            ox = x0 + (bw - tw) // 2
        else:
            ox = x0
        oy = y0
        ys0, xs0 = max(0, oy), max(0, ox)
        ys1, xs1 = min(H, oy + th), min(W, ox + tw)
        M[ys0:ys1, xs0:xs1] = np.maximum(M[ys0:ys1, xs0:xs1], sub[ys0 - oy:ys1 - oy, xs0 - ox:xs1 - ox])
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * ow + 1, 2 * ow + 1))
    O = cv2.dilate(M, k)
    rgb = F * M[..., None] + np.array(oc, np.float32) * (1 - M[..., None])
    if inner is not None:
        k2 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * iw + 1, 2 * iw + 1))
        I = np.clip(cv2.dilate(M, k2) - M, 0, 1)
        rgb = rgb * (1 - I[..., None]) + np.array(inner, np.float32) * I[..., None]
    res = np.dstack([rgb, np.clip(O, 0, 1) * 255])
    return Image.fromarray(np.clip(res, 0, 255).astype(np.uint8), 'RGBA')
