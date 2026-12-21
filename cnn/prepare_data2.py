"""2차 학습 데이터: 1차(崇羲·嶧山·開元)에 《小學堂》 소전 이미지를 더한다.
- 라벨 공간: 崇羲篆體 한자 ∪ 《說文》 수록자(SealSources kSEAL_MCJK)
- 《小學堂》 이미지 중 일반 서체로 그려진 것(《說文》 밖 글자)은 자동으로 뺀다
- 1차 시험 세트(2,083자) 중 500자는 학습에서 빼고 시험용으로만 쓴다 (seed 0)
사용법: python prepare_data2.py train_data.npz SealSources.txt kaiyuan_dir 일반서체.ttc 출력.npz 小學堂폴더1 [폴더2 ...]
"""
import sys, os, re, glob, numpy as np, cv2
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from seal_match import normalize, features, render_char, load
from PIL import ImageFont
import cairosvg

old, ssrc, kyd, regf, out = sys.argv[1:6]; folders = sys.argv[6:]
d = np.load(old)
mcjk = {}
for line in open(ssrc, encoding="utf-8"):
    m = re.match(r"U\+([0-9A-F]+)\tkSEAL_MCJK\t(.+)", line.strip())
    if m: mcjk[int(m.group(1), 16)] = [chr(int(h, 16)) for h in m.group(2).split()]
shuowen = {c for v in mcjk.values() for c in v}
codes = sorted(set(d["codes"].tolist()) | {ord(c) for c in shuowen})
cls = {chr(c): i for i, c in enumerate(codes)}
remap = np.array([cls[chr(c)] for c in d["codes"]])
X, Y, S = list(d["X"]), list(remap[d["Y"]]), list(d["S"])

# 開元小篆: 1차에서 라벨이 없어 빠졌던 글자(崇羲 밖 說文 글자)도 추가
seen = set(); n0 = len(X)
for p in sorted(glob.glob(os.path.join(kyd, "glyphs/u*.svg"))):
    t = [c for c in mcjk.get(int(os.path.basename(p)[1:-4], 16), []) if c in cls]
    if not t or ord(t[0]) in set(d["codes"].tolist()): continue
    png = cairosvg.svg2png(url=p, output_width=160, output_height=160, background_color="white")
    im = cv2.copyMakeBorder(cv2.imdecode(np.frombuffer(png, np.uint8), 0), 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=255)
    X.append(normalize(im)); Y.append(cls[t[0]]); S.append(2)
print("開元 추가", len(X) - n0)

# 일반 서체 판정용 기준: 같은 글자의 소전 이미지(崇羲·開元) 중 가장 닮은 값과 비교
seal_h = {}
for x, y in zip(X, Y):
    seal_h.setdefault(int(y), []).append(features(x)[0])
reg = ImageFont.truetype(regf, 160)

rng = np.random.default_rng(0)
old_test = list(d["TC"]); hold = set(rng.choice(old_test, 500, replace=False).tolist())
TX, TY, TC = [], [], []; n0 = len(X); dropped = 0
for f in folders:
    for p in sorted(glob.glob(os.path.join(f, "*.png"))):
        c = os.path.basename(p)[:-4]
        if c not in cls: continue
        n = normalize(load(p)); h = features(n)[0]
        sr = float(h @ features(normalize(render_char(reg, c), ink_is_white=True))[0])
        ss = max((float(h @ r) for r in seal_h.get(cls[c], [])), default=None)
        if (ss is None and sr > .8) or (ss is not None and sr - ss > .15):
            dropped += 1; continue
        if c in hold:
            TX.append(n); TY.append(cls[c]); TC.append(c)
        else:
            X.append(n); Y.append(cls[c]); S.append(3)
print("小學堂 학습", len(X) - n0, "시험", len(TX), "일반 서체로 제외", dropped, "클래스", len(codes))
np.savez_compressed(out, X=np.array(X, np.uint8), Y=np.array(Y), S=np.array(S), codes=np.array(codes),
                    TX=np.array(TX, np.uint8), TY=np.array(TY), TC=np.array(TC))
