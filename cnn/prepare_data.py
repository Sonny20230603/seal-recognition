"""학습 데이터 준비: 여러 소전 출처를 같은 방식으로 정규화해 64×64 이진 이미지로 저장.
 - 崇羲篆體 (CC BY-ND 3.0 TW)      : 라벨 공간(11,604자) 겸 기준 자형
 - 嶧山碑篆體 (작가 무료 배포)       : 다른 서풍의 소전
 - 開元小篆 (OFL 1.1, 說文 목판 영인본에서 切字한 SVG, 수정 중인 미발행 상태)
시험용 《小學堂》(北師大說文小篆) 이미지는 학습에 절대 넣지 않는다.
사용법: python prepare_data.py chongxi.otf YiShan.ttf kaiyuan_repo_dir xiaoxue_bulk_dir bulk_result.json out.npz
"""
import sys, os, io, glob, json, re, numpy as np, cv2
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from seal_match import normalize, render_char, load, is_cjk
from PIL import ImageFont
from fontTools.ttLib import TTFont
import cairosvg

chx, ysh, kyd, xdir, bres, out = sys.argv[1:7]
codes = sorted(c for c in TTFont(chx).getBestCmap() if is_cjk(c))
cls = {chr(c): i for i, c in enumerate(codes)}
X, Y, S = [], [], []   # 이미지, 클래스, 출처(0=崇羲,1=嶧山,2=開元)

f = ImageFont.truetype(chx, 160)
for c in codes:
    X.append(normalize(render_char(f, chr(c)), ink_is_white=True)); Y.append(cls[chr(c)]); S.append(0)
print("崇羲", len(X))

f2 = ImageFont.truetype(ysh, 160); n0 = len(X)
for c in TTFont(ysh).getBestCmap():
    if chr(c) in cls:
        X.append(normalize(render_char(f2, chr(c)), ink_is_white=True)); Y.append(cls[chr(c)]); S.append(1)
print("嶧山", len(X) - n0)

mcjk = {}
for line in open(os.path.join(kyd, "third_party/unicode/ucd/SealSources.txt"), encoding="utf-8"):
    m = re.match(r"U\+([0-9A-F]+)\tkSEAL_MCJK\t(.+)", line.strip())
    if m:
        mcjk[int(m.group(1), 16)] = [chr(int(h, 16)) for h in m.group(2).split()]
n0 = len(X)
for p in sorted(glob.glob(os.path.join(kyd, "glyphs/u*.svg"))):
    cp = int(os.path.basename(p)[1:-4], 16)
    targets = [t for t in mcjk.get(cp, []) if t in cls]
    if not targets:
        continue
    png = cairosvg.svg2png(url=p, output_width=160, output_height=160, background_color="white")
    im = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_GRAYSCALE)
    im = cv2.copyMakeBorder(im, 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=255)
    n = normalize(im)
    for t in targets[:1]:          # 대표 현대자 하나에만 붙인다
        X.append(n); Y.append(cls[t]); S.append(2)
print("開元", len(X) - n0)

# 시험 세트: 《小學堂》 중 일반 서체로 나온 글자를 뺀 것
res = json.load(open(bres))
TX, TY, TC = [], [], []
for r in res:
    if r["fallback"] or r["ch"] not in cls:
        continue
    TX.append(normalize(load(os.path.join(xdir, r["ch"] + ".png")))); TY.append(cls[r["ch"]]); TC.append(r["ch"])
print("시험(小學堂)", len(TX))
np.savez_compressed(out, X=np.array(X, np.uint8), Y=np.array(Y), S=np.array(S), codes=np.array(codes),
                    TX=np.array(TX, np.uint8), TY=np.array(TY), TC=np.array(TC))
