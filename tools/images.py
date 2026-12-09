"""그림 글자 한글화. build.py 가 apply(mods) 호출.
mods: {afs번호: 압축 전 바이트} — 이미 텍스트로 수정된 파일이면 그 위에 적용"""
import os, sys, glob, hashlib
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
import imgedit as ie, tim
from names import NAMETPL
R = ie.R

GUNG = ['백양궁', '금우궁', '쌍아궁', '거해궁', '사자궁', '처녀궁', '천칭궁', '천갈궁', '인마궁', '마갈궁',
        '보병궁', '쌍어궁', '교황의 방', '명계']


def raw(i):
    return open(glob.glob(f'{R}/work/raw/{i:04d}_*')[0], 'rb').read()


def find(name):
    fs = glob.glob(f'{R}/work/raw/*_{name}')
    assert len(fs) == 1, name
    return int(os.path.basename(fs[0])[:4])


def lum(a):
    return a[..., :3].astype(float) @ [0.3, 0.59, 0.11]


def style_mask(img, m):
    """불투명 그림: 글자 마스크 m 으로 스타일 추출"""
    a = np.array(img.convert('RGBA')).astype(float)
    ys, xs = np.nonzero(m)
    bb = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    L = lum(a)
    hi = np.percentile(L[m], 50)
    fillm = m & (L >= hi)
    grad = []
    for y in range(bb[1], bb[3]):
        row = a[y][fillm[y]]
        grad.append(row[:, :3].mean(0) if len(row) else None)
    idx = [i for i, g in enumerate(grad) if g is not None]
    for i in range(len(grad)):
        if grad[i] is None:
            grad[i] = grad[min(idx, key=lambda k: abs(k - i))]
    ring = cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & ~m
    outline = a[ring][:, :3].mean(0) * 0.5
    return dict(bb=bb, grad=np.array(grad), outline=outline)


def label(tb, text, font='gothic', box=None, ow=None, pad=4, vertical=False, shear=0.0, keep_box=False, size_px=None):
    """투명 배경 라벨: 기존 글자를 지우고 새로 그림"""
    im = ie.decode(tb)
    st = ie.style(im, box)
    x0, y0, x1, y1 = st['bb']
    if keep_box and box:
        x0, x1 = box[0], box[2]
    else:
        x0, x1 = min(x0, pad), max(x1, im.width - pad)
    m = ie.text_mask(text, font, size_px or (y1 - y0), vertical=vertical, shear=shear)
    new = ie.compose(im.size, m, (x0, y0, x1, y1), st, ow=ow)
    if box:  # 상자 밖 원본 유지
        base = np.array(im.convert('RGBA')); bx0, by0, bx1, by1 = box
        base[by0:by1, bx0:bx1] = 0
        out = Image.fromarray(base, 'RGBA'); out.alpha_composite(new)
        new = out
    return ie.encode(tb, new), new


def plate(tb, text, box, thr=95, font='serif', ow=1):
    """불투명 명판: box 안의 밝은 글자를 지우고 다시 그림"""
    im = ie.decode(tb).convert('RGBA')
    a = np.array(im)
    x0, y0, x1, y1 = box
    m = np.zeros(a.shape[:2], bool)
    m[y0:y1, x0:x1] = lum(a)[y0:y1, x0:x1] > thr
    st = style_mask(im, m)
    k = cv2.dilate(m.astype(np.uint8) * 255, np.ones((5, 5), np.uint8))
    a[..., :3] = cv2.inpaint(np.ascontiguousarray(a[..., :3]), k, 4, cv2.INPAINT_TELEA)
    bg = Image.fromarray(a, 'RGBA')
    bb = st['bb']
    tm = ie.text_mask(text, font, bb[3] - bb[1])
    fg = ie.compose(im.size, tm, (x0, bb[1] - ow, x1, bb[3] + ow), st, ow=ow)
    out = ie.over(bg, fg)
    return ie.encode(tb, out), out


PREVIEW = []


def apply(mods, preview=False):
    def edit(i, path, fn):
        b = mods.get(i) or raw(i)
        tb = ie.get(b, path)
        nt, im = fn(tb)
        mods[i] = ie.put(b, path, nt)
        if preview:
            PREVIEW.append((f'{i}_{path}', ie.decode(tb), im))

    # 1) 이름표(nametpl) → 같은 그림이 쓰인 모든 _jp 파일
    nb = raw(find('nametpl_jp.tpl'))
    newname = {}
    for k, t in enumerate(NAMETPL):
        tb = ie.get(nb, [k])
        if t == '？？？':
            continue
        newname[hashlib.md5(ie.decode(tb).tobytes()).hexdigest()] = t
    from sheet import walk
    for fn in sorted(glob.glob(f'{R}/work/raw/*_jp.tpl')):
        i = int(os.path.basename(fn)[:4])
        b = mods.get(i) or open(fn, 'rb').read()
        hits = []
        walk(b, [], lambda p, t: hits.append(p) if hashlib.md5(ie.decode(t).tobytes()).hexdigest() in newname else None)
        for p in hits:
            t = newname[hashlib.md5(ie.decode(ie.get(b, p)).tobytes()).hexdigest()]
            edit(i, p, lambda tb, t=t: relabel(tb, [(None, t, False)]))

    # 2) 12궁 명판(캐릭터·스테이지 선택)
    cs = find('charselparts_jp.tpl')
    for k, t in enumerate(GUNG):
        n = 55 + k
        box = (46, 18, 130, 50) if k < 12 else (18, 18, 158, 50)
        edit(cs, [n], lambda tb, t=t, box=box, k=k: plate2(tb, t, (18, 16, 158, 52), drop_ends=k < 12))
    edit(cs, [69], lambda tb: plate2(tb, '그라드 콜로세움', (18, 16, 158, 52), drop_ends=False))
    edit(cs, [70], lambda tb: plate2(tb, '랜덤', (18, 16, 158, 52), drop_ends=False))

    # 3) 교황 모드 궁 이름(큰 금색 명조)
    pt = find('popetex_jp.tpl')
    for k, t in enumerate(GUNG):
        edit(pt, [k], lambda tb, t=t: relabel(tb, [(None, t, False)], font='serif'))

    # 4) 메인 메뉴 모드 이름
    m2 = find('menu2d_jp.tpl')
    for k, t in enumerate(['황금 12궁', '천일전쟁', '환롱마황권', '세이야의 휴일', '옵션']):
        edit(m2, [k], lambda tb, t=t: relabel(tb, [(None, t, False)], font='serif'))

    # 5) 결과 화면 등급
    rs = find('result_jp.tpl')
    boxes = [((2, 2, 70, 45), '신들'), ((74, 4, 200, 44), '골드 세인트'), ((3, 52, 127, 92), '실버 세인트'),
             ((131, 51, 255, 93), '브론즈 세인트'), ((3, 101, 70, 141), '잡병'), ((74, 101, 140, 141), '타츠미')]

    def rank(tb):
        return relabel(tb, [(bx, t, False) for bx, t in boxes])
    edit(rs, [1], rank)

    # 6) 컬렉션 메뉴
    hd = find('holiday_jp.tpl')

    def hmenu(tb):
        return relabel(tb, [((0, 32 * k, 128, 32 * k + 32), t, False) for k, t in enumerate(['컬렉션', '스토리', '사운드'])])
    edit(hd, [0], hmenu)
    edit(hd, [1], lambda tb: plate(tb, '달성률', (12, 6, 68, 26), thr=80, font='gothicb'))

    # 7) 스토리 장 제목 카드(투명 배경)
    for k, t in enumerate(TITLES):
        edit(find(f'title{k + 1:02d}.bin'), [0], lambda tb, t=t: card(tb, t))
    # 8) 연출 중 장 제목(배경 포함)
    subs = sorted(glob.glob(f'{R}/work/raw/*_subtitle_*.bin'))
    ims = [np.array(ie.decode(open(f, 'rb').read()).convert('RGBA')).astype(np.int16) for f in subs]
    med = np.median(np.stack(ims), 0).astype(np.int16)
    stexts = ['결전!|황금 12궁'] + TITLES[:13] + TITLES[13:]
    for f, a, t in zip(subs, ims, stexts):
        i = int(os.path.basename(f)[:4])
        diff = np.abs(a[..., :3] - med[..., :3]).sum(2)
        mx = a[..., :3].max(2); mn = a[..., :3].min(2)
        sat = (mx - mn) / np.maximum(mx, 1)
        core = (sat > 0.28) & (diff > 40) & (mx > 60)
        core = cv2.morphologyEx(core.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
        m = cv2.dilate(core, np.ones((5, 5), np.uint8)).astype(bool) & (diff > 25)
        big = cv2.dilate(core, np.ones((15, 15), np.uint8)).astype(bool) | (cv2.dilate(core, np.ones((41, 41), np.uint8)).astype(bool) & (diff > 18))
        big = cv2.dilate(big.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
        bg = a.copy(); bg[big] = med[big]
        bgim = Image.fromarray(bg.astype(np.uint8), 'RGBA')
        edit(i, [], lambda tb, t=t, m=m, bgim=bgim: card(tb, t, m=m, bg=bgim))
    # 9) 만화풍 세로 대사
    for n, t in FKWORD.items():
        font = 'serif' if n in (30, 31, 32, 33) else 'gothic'
        edit(find(f'fkword{n:02d}.tm2'), [], lambda tb, t=t, font=font: vcard2(tb, t, font))
    # 10) 만화풍 효과음(kkmj)
    import tim as _t
    for n, t in KKMJ.items():
        for f in kkfiles(n):
            i = int(os.path.basename(f)[:4])
            for pi in range(len(_t.pics(mods.get(i) or raw(i)))):
                edit(i, [], lambda tb, t=t, pi=pi: kkcard2(tb, t, pi))
    # 12) 타이틀 로고
    for nm in ('title_a_jp.tpl', 'title_b_jp.tpl', 'title_c_jp.tpl'):
        i = find(nm)
        edit(i, [1], lambda tb: logo(tb, [(None, '세인트|세이야', 'gothic')]))
        edit(i, [2], lambda tb: logo(tb, [((34, 110, 270, 164), '성역 12궁편', 'serif')]))
    edit(find('resident_jp.tpl'), [0], lambda tb: logo(tb, [((20, 4, 190, 76), '세인트|세이야', 'gothic'),
                                                            ((22, 80, 186, 120), '성역 12궁편', 'serif')]))
    # 13) 타이틀 저작권 표기(작은 글자 → 갈무리체)
    for nm in ('title_a_jp.tpl', 'title_b_jp.tpl', 'title_c_jp.tpl'):
        edit(find(nm), [3], copyline)
    # 11) 오프닝 첫 문구
    edit(find('kkmj62.tm2'), [], lambda tb: label(tb, '아득한 신화의 시대', font='serif'))
    # 14) 추가 미번역: 등급 스프라이트·대전 VS·뇌광 이펙트·스토리 선택 로고·엔딩 그림
    edit(find('spriteblur.bin'), [0], blurranks)
    vs = find('vsdemo.bin')
    edit(vs, [19], lambda tb: relabel(tb, [(None, '노멀', False)], font='work/Galmuri11-Bold.ttf'))
    edit(vs, [20], lambda tb: relabel(tb, [(None, '커스텀', False)], font='work/Galmuri11-Bold.ttf'))
    edit(find('33_3_1.bin'), [21, 0], lambda tb: vcard2(tb, '뇌광!!', 'gothic', rot=True))
    extra(edit)
    return mods


KKMJ = {0: '쾅', 1: '콰앙', 2: '콰앙', 3: '와장창', 4: '사삭', 5: '사삭', 6: '샤샤샥', 7: '슈슉', 8: '퍽', 9: '파앗',
        10: '팟', 11: '턱', 12: '번쩍', 13: '우웅', 14: '슉', 15: '비틀', 16: '끄으', 17: '삐이잉', 18: '삐이이잉',
        19: '고고고…', 20: '콰직', 21: '철컥', 23: '번쩍', 24: '슉', 25: '샥', 27: '와장창', 28: '콰앙', 30: '슈우웅',
        31: '와르르', 32: '팟', 33: '퍽', 34: '싱긋…', 35: '챠캉', 36: '쿠우웅', 37: '우오오오', 38: '털썩', 39: '빠각',
        40: '촤라랑', 41: '끄아악', 42: '두두두', 43: '챙그랑', 44: '푸욱', 45: '콰아앙!', 46: '빡', 47: '부오오옹',
        49: '와장창', 50: '오싹', 51: '쩍', 52: '촤악', 53: '고오오옹', 54: '헉!', 55: '두두두', 57: '와장창',
        58: '퍽!!', 59: '콰아앙', 60: '쾅', 61: '확!!', 63: '쿵', 64: '와장창', 65: '샤샥'}


def logo(tb, regs):
    im = ie.decode(tb).convert('RGBA')
    W, H = im.size
    a = np.array(im)
    out = a.copy()
    items_all = []
    for box, text, font in regs:
        m = a[..., 3] > 110
        if box:
            bm = np.zeros_like(m); x0, y0, x1, y1 = box; bm[y0:y1, x0:x1] = True; m &= bm
            out[y0:y1, x0:x1] = 0
        else:
            out[:] = 0
        F = ie.color_field(im, m)
        ys = np.nonzero(m.any(1))[0]; xs = np.nonzero(m.any(0))[0]
        x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
        ls = text.split('|'); lh = (y1 - y0) // len(ls)
        items = []
        for k, ln in enumerate(ls):
            mk = ie.text_mask(ln, font, lh, shear=0.12 if font == 'gothic' else 0.0)
            want = (x1 - x0) / (lh - 2)
            f = min(1.5, max(1.0, want / (mk.width / mk.height)))
            mk = mk.resize((int(mk.width * f), mk.height))
            items.append((mk, (x0, y0 + k * lh, x1, y0 + (k + 1) * lh - 2, 'c')))
        fg = ie.draw_field((W, H), items, F, oc=(30, 16, 2), ow=3 if font == 'gothic' else 2, inner=(255, 250, 220), iw=1)
        o = Image.fromarray(out, 'RGBA'); o.alpha_composite(fg); out = np.array(o)
    new = Image.fromarray(out, 'RGBA')
    return ie.encode(tb, new), new


def copyline(tb):
    from PIL import ImageDraw, ImageFont
    im = ie.decode(tb).convert('RGBA')
    W, H = im.size
    a = np.array(im)
    b2 = a.copy(); b2[a[..., 3] > 0] = (1, 1, 1, 152)
    out = Image.fromarray(b2, 'RGBA')
    xs = np.nonzero((a[..., 3] > 0).any(0))[0]; bx0, bx1 = xs.min(), xs.max() + 1
    t = '©쿠루마다 마사미/슈에이샤·토에이 애니메이션  ©BANDAI 2005'
    d = ImageDraw.Draw(out)
    for fn, sz in (('Galmuri11-Bold.ttf', 12), ('Galmuri11.ttf', 12), ('Galmuri9.ttf', 10)):
        f = ImageFont.truetype(f'{R}/work/{fn}', sz)
        w = d.textlength(t, font=f)
        if w <= bx1 - bx0 - 6:
            break
    d.text((bx0 + (bx1 - bx0 - w) / 2, (H - sz - 1) / 2), t, font=f, fill=(255, 255, 255, 255))
    return ie.encode(tb, out), out


def kkfiles(n):
    import re
    return [f for f in sorted(glob.glob(f'{R}/work/raw/*_kkmj{n:02d}*.tm2'))
            if re.search(rf'_kkmj{n:02d}(_\d)?\.tm2$', f)]


def kkcard(tb, text, pi=0):
    import tim as _t
    h = _t.pics(tb)[pi]
    im = _t.decode(tb, h).convert('RGBA')
    W, H = im.size
    a = np.array(im)
    m = a[..., 3] > 110
    F = ie.color_field(im, m)
    ys = np.nonzero(m.any(1))[0]; xs = np.nonzero(m.any(0))[0]
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    ring = cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & ~m
    vert = (y1 - y0) > 1.3 * (x1 - x0) and len(text) > 1
    mk = ie.text_mask(text, 'gothic', 40, vertical=vert, shear=-0.22)
    # 원래 영역을 최대한 채우되 비율 유지
    bw, bh = x1 - x0, y1 - y0
    s = min(bw / mk.width, bh / mk.height)
    tw, th = int(mk.width * s), int(mk.height * s)
    bx0 = max(2, x0 + (bw - tw) // 2); by0 = max(2, y0 + (bh - th) // 2)
    white = a[..., 3][ring].size and lum(a)[m].size and (np.percentile(lum(a)[m & ~cv2.erode(m.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)], 70) > 200)
    fg = ie.draw_field((W, H), [(mk, (bx0, by0, min(W - 2, bx0 + tw), min(H - 2, by0 + th), 'c'))], F,
                       oc=(12, 8, 24), ow=2, inner=(245, 245, 245) if white else None, iw=1)
    return ie.encode(tb, fg, pi), fg


FKWORD = {0: '무!!', 1: '자미르의/무!!', 2: '그레이트/혼!!', 3: '검을/뽑게/해주마', 4: '뽑게/해주지/이 유성권/으로!',
          6: '페가수스/유성권!!', 9: '키그너스/효가!!', 11: '천마/항복!!', 12: '스칼렛/니들!!', 13: '효가!!',
          14: '골드/클로스가/얼어붙었어!!', 15: '육도/윤회!!', 16: '세이야!!', 17: '선더/클로!!', 18: '선더/웨이브!!',
          19: '오로라/익스/큐션!!', 20: '다이아몬드/더스트/——!!', 21: '여산/항룡패/——!!', 22: '여산/승룡패/——!!',
          23: '로열/데몬로즈/——!!', 24: '페가수스/롤링/크래시/——!!', 25: '엑스/칼리버/——!!', 26: '여산/백룡패/——!!',
          27: '크리스털/월/——!!', 28: '적시기/명계파!!', 29: '와라/효가!!', 30: '천', 31: '무', 32: '보', 33: '륜',
          34: '사지타리우스의/골드 클로스다!!'}


def vcard(tb, text, font):
    im = ie.decode(tb).convert('RGBA')
    W, H = im.size
    m = np.array(im)[..., 3] > 110
    F = ie.color_field(im, m)
    ys = np.nonzero(m.any(1))[0]; xs = np.nonzero(m.any(0))[0]
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    vert = len(text) > 1
    mk = ie.text_mask(text.replace(' ', '').replace('/', chr(10)), font, 40, vertical=vert)
    fg = ie.draw_field((W, H), [(mk, (max(2, x0 - 4), y0, min(W - 2, x1 + 4), y1, 'c'))], F,
                       oc=(10, 8, 20), ow=3, inner=(240, 240, 240), iw=1)
    return ie.encode(tb, fg), fg


TITLES = ['황금 들소!|알데바란!', '제미니!|환영의 미궁!!', '사제|대결!', '삶과 죽음의|경계에서', '눈을 떠라|아이오리아!',
          '불사조는|되살아난다!', '천칭의 검', '스칼렛 니들!|최후의 안타레스', '아이올로스의|유지', '금단의|여산항룡패!',
          '절대영도의|싸움', '폭발!|네뷸라 스트림!', '나야말로 신!|사가의 두 얼굴!!', '비정한 자객!|무 대 데스마스크',
          '사자궁에서 기다리는|불사조', '아이올로스의|시련', '라이브라를|걸친 자', '출현!|새로운 궁!']


def card(tb, text, m=None, bg=None, font='gothic', shear=0.2):
    im = ie.decode(tb).convert('RGBA')
    W, H = im.size
    if m is None:
        m = np.array(im)[..., 3] > 100
    F = ie.color_field(im, m)
    boxes = ie.lines_of(m)
    ls = text.split('|')
    if len(boxes) != len(ls):  # 줄 수가 다르면 전체 범위를 나눔
        ys = np.nonzero(m.any(1))[0]; xs = np.nonzero(m.any(0))[0]
        y0, y1 = ys.min(), ys.max() + 1; h = (y1 - y0) // len(ls)
        boxes = [(xs.min(), y0 + i * h, xs.max() + 1, y0 + (i + 1) * h) for i in range(len(ls))]
    items = []
    for ln, (x0, y0, x1, y1) in zip(ls, boxes):
        al = 'l' if x0 < W - x1 - 8 else ('r' if W - x1 < x0 - 8 else 'c')
        if len(ls) == 1:
            al = 'c'
        mk = ie.text_mask(ln, font, y1 - y0, shear=shear)
        nat = mk.width * (y1 - y0) / mk.height
        bw = int(min(nat, max((x1 - x0) * 1.2, (x1 - x0) + 24), W - 8))
        if al == 'l':
            bx0 = max(4, x0)
        elif al == 'r':
            bx0 = min(W - 4, x1) - bw
        else:
            bx0 = (x0 + x1) // 2 - bw // 2
        bx0 = int(np.clip(bx0, 4, W - 4 - bw))
        items.append((mk, (bx0, y0, bx0 + bw, y1, 'l')))
    fg = ie.draw_field((W, H), items, F, oc=(12, 8, 24), ow=3, inner=(235, 235, 240), iw=1)
    if bg is not None:
        out = ie.over(bg, fg)
    else:
        out = fg
    return ie.encode(tb, out), out


# ================= 정밀 맞춤(2차) =================
import fit as FT


def _dark(a, m):
    L = lum(a)
    return tuple(np.median(a[m & (L <= np.percentile(L[m], 15))][:, :3], 0))


def relabel(tb, regs, font='gothic', pi=0, shear=0.0, inner=None, rx=(0.8, 1.2)):
    """투명 배경 라벨. regs=[(box|None, text, drop_ends)] — 원본 잉크 영역을 측정해 그 영역에 한글을 맞춤"""
    h = tim.pics(tb)[pi]
    im = tim.decode(tb, h).convert('RGBA'); W, H = im.size
    a = np.array(im); out = a.copy()
    for box, text, de in regs:
        box = box or (0, 0, W, H)
        m = np.zeros((H, W), bool); x0, y0, x1, y1 = box
        m[y0:y1, x0:x1] = a[y0:y1, x0:x1, 3] > 100
        bb = FT.ink_box(m, box, drop_ends=de)
        mt = m.copy()
        if de:  # 기호 제외 영역만
            mt[:, :bb[0]] = False; mt[:, bb[2]:] = False
        Lm = lum(a)
        F = ie.color_field(im, mt & (Lm >= np.percentile(Lm[mt], 55)))
        oc = _dark(a, mt)
        hh = bb[3] - bb[1]; ow = max(1, round(hh / 12))
        g = FT.glow_of(a, mt)
        inb = (bb[0] + ow, bb[1] + ow, bb[2] - ow, bb[3] - ow)
        mk = ie.text_mask(text, font, hh, shear=shear)
        lim = (max(x0, 2) + ow, min(x1, W - 2) - ow) if not de else (inb[0] - 2, inb[2] + 2)
        piece = FT.place(mk, inb, rx[0], 1.6, lim=lim)
        res, _ = FT.paint((W, H), [piece], F, oc, ow, inner=inner, glow=g)
        # 지울 영역: 측정한 글자 + 후광 여유
        cx0, cx1 = (bb[0] - 3, bb[2] + 3) if de else (x0, x1)
        out[max(0, y0):y1, max(0, cx0):cx1] = 0
        o = Image.fromarray(out, 'RGBA'); o.alpha_composite(FT.to_img(res)); out = np.array(o)
    new = Image.fromarray(out, 'RGBA')
    return ie.encode(tb, new, pi), new


def plate2(tb, text, box, thr=95, drop_ends=True, font='serif'):
    """불투명 명판: 기호 사이 한자 잉크 영역 정밀 측정 → 지우고 같은 크기·금색 그라데이션으로"""
    im = ie.decode(tb).convert('RGBA'); W, H = im.size
    a = np.array(im)
    x0, y0, x1, y1 = box
    m = np.zeros((H, W), bool)
    m[y0:y1, x0:x1] = lum(a)[y0:y1, x0:x1] > thr
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)).astype(bool)
    bb = FT.ink_box(m, box, drop_ends=drop_ends, gap=3)
    mt = m.copy(); mt[:, :bb[0]] = False; mt[:, bb[2]:] = False
    F = ie.color_field(im, mt)
    er = cv2.dilate(mt.astype(np.uint8) * 255, np.ones((5, 5), np.uint8))
    a[..., :3] = cv2.inpaint(np.ascontiguousarray(a[..., :3]), er, 4, cv2.INPAINT_TELEA)
    oc = (20, 12, 6)
    mk = ie.text_mask(text, font, bb[3] - bb[1])
    piece = FT.place(mk, (bb[0], bb[1], bb[2], bb[3]), 0.8, 1.15)
    res, _ = FT.paint((W, H), [piece], F, oc, 1)
    out = Image.fromarray(a, 'RGBA'); out.alpha_composite(FT.to_img(res))
    return ie.encode(tb, out), out


def kkcard2(tb, text, pi=0):
    h = tim.pics(tb)[pi]
    im = tim.decode(tb, h).convert('RGBA'); W, H = im.size
    a = np.array(im); m = a[..., 3] > 110
    ys = np.nonzero(m.any(1))[0]; xs = np.nonzero(m.any(0))[0]
    bb = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    L = lum(a); mx = a[..., :3].max(2); mn = a[..., :3].min(2)
    sat = (mx - mn) / np.maximum(mx, 1)
    core = m & (sat > np.percentile(sat[m], 40))
    F = ie.color_field(im, core if core.sum() > 30 else m)
    edge = m & ~cv2.erode(m.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    white = np.percentile(L[edge], 70) > 200
    vert = (bb[3] - bb[1]) > 1.3 * (bb[2] - bb[0]) and len(text) > 1
    hh = bb[3] - bb[1]
    mk = ie.text_mask(text, 'gothic', 40, vertical=vert, shear=-0.22)
    ow = 2
    inb = (bb[0] + ow + 1, bb[1] + ow + 1, bb[2] - ow - 1, bb[3] - ow - 1)
    piece = FT.place(mk, inb, 0.82, 1.6)
    # 세로로 짧게 남으면 높이 맞춤 대신 폭 기준으로
    res, _ = FT.paint((W, H), [piece], F, (12, 8, 24), ow, inner=(245, 245, 245) if white else None)
    new = FT.to_img(res)
    return ie.encode(tb, new, pi), new


def vcard2(tb, text, font, rot=False, pi=0):
    h = tim.pics(tb)[pi]
    im = tim.decode(tb, h).convert('RGBA'); W, H = im.size
    a = np.array(im); m = a[..., 3] > 110
    ys = np.nonzero(m.any(1))[0]; xs = np.nonzero(m.any(0))[0]
    bb = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    Lm = lum(a)
    F = ie.color_field(im, m & (Lm >= np.percentile(Lm[m], 50)))
    oc = _dark(a, m); g = FT.glow_of(a, m)
    vert = len(text.replace('/', '')) > 1
    mk = ie.text_mask(text.replace(' ', '').replace('/', chr(10)), font, 40, vertical=vert)
    if rot:
        mk = mk.rotate(180)
    ow = 3
    piece = FT.place(mk, (bb[0] + ow, bb[1] + ow, bb[2] - ow, bb[3] - ow), 0.7, 1.3)
    res, _ = FT.paint((W, H), [piece], F, oc, ow, inner=(240, 240, 240), glow=g)
    new = FT.to_img(res)
    return ie.encode(tb, new, pi), new


def blurranks(tb):
    im = ie.decode(tb).convert('RGBA'); a = np.array(im)
    m = a[..., 3] > 100
    rows = FT.segs(m.any(1), 4)
    regs = []
    texts = iter(['신들', '골드 세인트', '실버 세인트', '브론즈 세인트', '잡병', '타츠미'])
    for (y0, y1) in rows[:3]:
        for (x0, x1) in FT.segs(m[y0:y1].any(0), 8):
            regs.append(((max(0, x0 - 2), max(0, y0 - 2), x1 + 2, y1 + 2), next(texts), False))
    return relabel(tb, regs, font='gothic')


PHOTO = {('endroll.bin', (18, 2)): [((200, 8, 248, 118), '무!!', 205), ((4, 124, 60, 220), '자미르의\n무!!', 205)],
         ('endroll.bin', (22, 2)): [((20, 94, 88, 202), '여산\n승룡패', 60, True)],
         ('endroll.bin', (24, 0)): [((172, 92, 244, 222), '천마\n항복!!', 150)],
         ('endroll.bin', (27, 0)): [((2, 0, 60, 136), '사지타리우스의\n골드클로스다!!', 55, True)]}


def photo_text(tb, regs):
    """불투명 그림 위 세로 글자: 밝은 획 측정 → 지우고 같은 영역에 한글"""
    im = ie.decode(tb).convert('RGBA'); W, H = im.size
    a = np.array(im); L = lum(a)
    pieces = []; Fs = []
    for r in regs:
        box, text, thr = r[:3]; usebox = len(r) > 3
        x0, y0, x1, y1 = box
        m = np.zeros((H, W), bool); m[y0:y1, x0:x1] = L[y0:y1, x0:x1] > thr
        m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)).astype(bool)
        ys = np.nonzero(m.any(1))[0]; xs = np.nonzero(m.any(0))[0]
        bb = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
        F = ie.color_field(im, m & (L >= np.percentile(L[m], 60)))
        oc = tuple(np.median(a[cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & ~m][:, :3], 0) * 0.6)
        er = cv2.dilate(m.astype(np.uint8) * 255, np.ones((7, 7), np.uint8))
        a[..., :3] = cv2.inpaint(np.ascontiguousarray(a[..., :3]), er, 5, cv2.INPAINT_TELEA)
        mk = ie.text_mask(text, 'gothic', 40, vertical=True)
        pc = FT.place(mk, (x0 + 2, y0 + 2, x1 - 2, y1 - 2) if usebox else bb, 0.6, 1.4)
        res, _ = FT.paint((W, H), [pc], F, oc, 2)
        pieces.append(FT.to_img(res))
    out = Image.fromarray(a, 'RGBA')
    for p in pieces:
        out.alpha_composite(p)
    return ie.encode(tb, out), out


def storylogo(tb):
    """스토리 선택 배경 로고: 원본 resident 로고 위치를 찾아 한글 로고로 덮음"""
    im = ie.decode(tb).convert('RGBA'); W, H = im.size
    a = np.array(im).astype(np.float32)
    rb = raw(find('resident_jp.tpl'))
    lo = np.array(ie.decode(ie.get(rb, [0])).convert('RGBA')).astype(np.float32)
    _, kim = logo(ie.get(rb, [0]), [((20, 4, 190, 76), '세인트|세이야', 'gothic'), ((22, 80, 186, 120), '성역 12궁편', 'serif')])
    ko = np.array(kim).astype(np.float32)
    gray = cv2.cvtColor(a[..., :3].astype(np.uint8), cv2.COLOR_RGB2GRAY)
    best = None
    for s in np.arange(1.0, 2.6, 0.05):
        w, h = int(lo.shape[1] * s), int(lo.shape[0] * s)
        if w > W or h > H:
            break
        t = cv2.resize(lo, (w, h), interpolation=cv2.INTER_AREA)
        tg = cv2.cvtColor(t[..., :3].astype(np.uint8), cv2.COLOR_RGB2GRAY)
        msk = (t[..., 3] > 100).astype(np.uint8)
        r = cv2.matchTemplate(gray, tg, cv2.TM_CCORR_NORMED, mask=msk)
        _, v, _, p = cv2.minMaxLoc(r)
        if best is None or v > best[0]:
            best = (v, s, p)
    v, s, (px, py) = best
    w, h = int(lo.shape[1] * s), int(lo.shape[0] * s)
    t = cv2.resize(lo, (w, h), interpolation=cv2.INTER_AREA)
    k = cv2.resize(ko, (w, h), interpolation=cv2.INTER_AREA)
    # 한자 부분(상단 두 줄)만 지움: 원본 로고에서 한글로 바뀐 픽셀
    diff = (np.abs(t - cv2.resize(ko, (w, h), interpolation=cv2.INTER_AREA)).sum(2) > 30) & ((t[..., 3] > 60) | (k[..., 3] > 60))
    er = np.zeros((H, W), np.uint8)
    sub = er[py:py + h, px:px + w]; sub[diff] = 255
    er = cv2.dilate(er, np.ones((5, 5), np.uint8))
    rgb = cv2.inpaint(np.ascontiguousarray(a[..., :3].astype(np.uint8)), er, 6, cv2.INPAINT_TELEA)
    out = Image.fromarray(np.dstack([rgb, a[..., 3].astype(np.uint8)]), 'RGBA')
    kk = Image.fromarray(np.clip(k, 0, 255).astype(np.uint8), 'RGBA')
    ka = np.array(kk); ka[..., 3] = (ka[..., 3] * (diff | (k[..., 3] > 0) & (t[..., 3] < 60) | diff).astype(np.uint8)).astype(np.uint8)
    out.alpha_composite(Image.fromarray(ka, 'RGBA'), (px, py))
    print('storylogo', round(float(v), 3), round(float(s), 2), px, py)
    return ie.encode(tb, out), out


def extra(edit):
    for (nm, path), regs in PHOTO.items():
        edit(find(nm), list(path), lambda tb, regs=regs: photo_text(tb, regs))
    sm = find('storymode.bin')
    for p in ([1, 0], [1, 3]):
        edit(sm, p, storylogo)


if __name__ == '__main__':
    mods = apply({}, preview=True)
    W = 0; rows = []
    for name, a, b in PREVIEW:
        rows.append((a, b))
    H = sum(max(a.height, 16) + 4 for a, b in rows)
    W = max(a.width * 2 + 12 for a, b in rows)
    c = Image.new('RGBA', (W, H), (40, 40, 90, 255)); y = 0
    for a, b in rows:
        c.alpha_composite(a.convert('RGBA'), (0, y)); c.alpha_composite(b.convert('RGBA'), (a.width + 12, y)); y += a.height + 4
    c.convert('RGB').save(f'{R}/work/t_img.png')
    print(len(PREVIEW), 'files', sorted(mods))
