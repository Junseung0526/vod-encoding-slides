#!/usr/bin/env python3
"""원본 발표자료(vod-encoding-pipeline/docs/slides)를 공개 배포용으로 복사한다.
- 본편 캡처는 슬라이드에 보이는 부분만 잘라서 올림
- 부록 콘솔 화면은 계정 ID·버킷 이름·ARN·API ID를 회색 상자로 가림 (원본 픽셀 좌표)
사용: python3 sync.py [원본 slides 폴더]"""
import re, shutil, subprocess, sys
from pathlib import Path

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / '../vod-encoding-pipeline/docs/slides').resolve()
OUT = Path(__file__).parent.resolve()
IMG = OUT / 'img'
shutil.rmtree(IMG, ignore_errors=True); IMG.mkdir()
shutil.copytree(SRC / 'tour', OUT / 'tour', dirs_exist_ok=True)

html = (SRC / 'slides.html').read_text(encoding='utf-8')
(OUT / 'notes.local.js').write_bytes((SRC / 'notes.local.js').read_bytes())  # 발표자 화면 대본

HEADER = {18, 19, 20, 21, 22, 23, 25, 26, 28, 29, 30, 31}  # 콘솔 오른쪽 위 계정 ID·사용자
MASK = {  # 번호: [(x, y, w, h)] 원본 픽셀
    17: [(60, 300, 770, 75)],                       # SNS 구독 ARN
    18: [(345, 350, 255, 405)],                     # 출력값 (버킷·URL·큐 주소)
    19: [(380, 340, 230, 265)],                     # 물리적 ID의 ARN
    22: [(225, 60, 150, 30), (50, 316, 180, 32)],   # API ID
    25: [(180, 58, 190, 30)],                       # 경로의 버킷 이름
    26: [(185, 58, 180, 30), (298, 104, 290, 36)],  # 경로·제목의 버킷 이름
}
def masked(src, dst):
    n = int(src.name[:2]); w = size(src)[0]
    boxes = MASK.get(n, []) + ([(w - 215, 0, 215, 46)] if n in HEADER else [])
    vf = ','.join(f'drawbox=x={x}:y={y}:w={bw}:h={bh}:color=0xe5e8eb:t=fill' for x, y, bw, bh in boxes) or 'null'
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', str(src), '-vf', vf, str(dst)], check=True)

def size(p):
    out = subprocess.run(['sips', '-g', 'pixelWidth', '-g', 'pixelHeight', str(p)], capture_output=True, text=True).stdout
    return [int(x) for x in re.findall(r'pixel\w+: (\d+)', out)]

n = 0
def crop(m):
    global n
    w, h, name, ws, left, top = m.group(1), m.group(2), m.group(3), *map(int, m.group(4, 5, 6))
    src = SRC.parent / 'screenshots' / name
    k = size(src)[0] / ws
    n += 1; dst = IMG / f'crop{n}.png'
    cw, ch, cx, cy = round(int(w) * k), round(int(h) * k), round(-left * k), round(-top * k)
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', str(src), '-vf', f'crop={cw}:{ch}:{cx}:{cy}', str(dst)], check=True)
    return f'{m.group(0).split("<img")[0]}<img src="img/{dst.name}" style="width:100%;left:0;top:0">'
html = re.sub(r'<div class="crop[^"]*" style="width:(\d+)px;height:(\d+)px"><img src="\.\./screenshots/([^"]+)" style="width:(\d+)px;left:(-?\d+)px;top:(-?\d+)px">', crop, html)

def whole(m):
    src = (SRC / m.group(1)).resolve()
    masked(src, IMG / src.name) if src.parent.name == 'screenshots' else shutil.copy(src, IMG / src.name)
    return f'src="img/{src.name}"'
html = re.sub(r'src="(\.\./(?:screenshots|diagram)/[^"]+)"', whole, html)
assert '../' not in re.sub(r'<!--.*?-->', '', html, flags=re.S), '원본 경로가 남음'
(OUT / 'index.html').write_text(html, encoding='utf-8')
print(f'index.html · 잘라낸 캡처 {n}개 · img/ {len(list(IMG.iterdir()))}개')
