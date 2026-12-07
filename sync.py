#!/usr/bin/env python3
"""원본 발표자료(vod-encoding-pipeline/docs/slides)를 공개 배포용으로 복사한다.
- 부록(콘솔 원본 화면 모음)은 빼고 본편만
- 화면 캡처는 슬라이드에 보이는 부분만 잘라서 올림 (계정 ID·주소가 파일에 남지 않게)
사용: python3 sync.py [원본 slides 폴더]"""
import re, shutil, subprocess, sys
from pathlib import Path

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / '../vod-encoding-pipeline/docs/slides').resolve()
OUT = Path(__file__).parent.resolve()
IMG = OUT / 'img'
shutil.rmtree(IMG, ignore_errors=True); IMG.mkdir()
shutil.copytree(SRC / 'tour', OUT / 'tour', dirs_exist_ok=True)

html = (SRC / 'slides.html').read_text(encoding='utf-8')
a, b = html.index('<!-- A -->'), html.index('<script>')
html = html[:a] + html[b:]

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
    src = (SRC / m.group(1)).resolve(); shutil.copy(src, IMG / src.name)
    return f'src="img/{src.name}"'
html = re.sub(r'src="(\.\./(?:screenshots|diagram)/[^"]+)"', whole, html)
assert '../' not in re.sub(r'<!--.*?-->', '', html, flags=re.S), '원본 경로가 남음'
(OUT / 'index.html').write_text(html, encoding='utf-8')
print(f'index.html · 잘라낸 캡처 {n}개 · img/ {len(list(IMG.iterdir()))}개')
