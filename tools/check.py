"""번역 검증: python tools/check.py trans/ko/파일.tsv ...
- 제어 토큰 일치, 일본어 잔존, 줄 폭(픽셀) 검사"""
import sys, os, re, struct
sys.path.insert(0, os.path.dirname(__file__))
import textio
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
elf = open(f'{R}/work/SLPS_254.76', 'rb').read()
fb = open(f'{R}/work/raw/4128_font.bin', 'rb').read()
offs = struct.unpack_from('<1648I', fb, 8)
W = {}
for i in range(1487):
    c, k = struct.unpack_from('<HH', elf, 0x306244 + 4 * i)
    W[chr(c)] = struct.unpack_from('<H', fb, offs[k] + 0x24)[0]


def width(line):
    line = re.sub(r'\[([^|\]]*)\|[^\]]*\]', r'\1', line)
    line = re.sub(r'<[^>]*>', '', line)
    return sum(20 if '가' <= c <= '힣' else W.get(c, 20) for c in line)


def lines(t):
    return re.split(r'\\n|<P>|<W>', t)


ja = {}
import itertools,os
for l in itertools.chain(*(open(f'{R}/trans/{x}', encoding='utf-8') for x in ('ja.tsv','ja2.tsv') if os.path.exists(f'{R}/trans/{x}'))):
    k, bn, p, i, t = l.rstrip('\n').split('\t')
    ja[int(k)] = (bn, t)
JP = re.compile(r'[ぁ-ヿ一-鿿]')


def check(fn):
    bad = 0; n = 0
    for ln, l in enumerate(open(fn, encoding='utf-8'), 1):
        if not l.strip() or l.startswith('#'):
            continue
        try:
            k, t = l.rstrip('\n').split('\t', 1); k = int(k)
        except Exception:
            print(f'{ln}행: 형식 오류'); bad += 1; continue
        bn, j = ja[k]; n += 1
        msg = []
        if textio.ctrl(j) != textio.ctrl(t):
            msg.append(f'제어토큰 불일치 원문{textio.ctrl(j)} 번역{textio.ctrl(t)}')
        if JP.search(re.sub(r'<[^>]*>', '', t)):
            msg.append('일본어 남음')
        lim = max(width(x) for x in lines(j))
        for x in lines(t):
            if width(x) > lim + 10:
                msg.append(f'줄 김 {width(x)}px>{lim}px: {x}')
        if msg:
            bad += 1; print(k, bn, '|', '; '.join(msg))
    print(f'{fn}: {n}개 중 문제 {bad}')


if __name__ == '__main__':
    for fn in sys.argv[1:]:
        check(fn)
