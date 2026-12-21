"""베이스라인 성능 측정.
 A) 같은 폰트 + 인위적 훼손(인장·탁본 흉내): 굵기 변화, 회전, 노이즈, 블러, 흑백 반전, 테두리
 B) 다른 전서 폰트(嶧山碑篆體)로 렌더링한 글자 → 崇羲篆體 인덱스에서 찾기 (다른 출처 자형 흉내)
사용법: python evaluate.py index.npz chongxi_seal.otf YiShan.ttf
"""
import sys, random, numpy as np, cv2
from PIL import ImageFont
from fontTools.ttLib import TTFont
sys.path.insert(0, __import__("os").path.dirname(__file__))
from seal_match import Index, render_char

def degrade(img, rng):
    k = rng.choice([0, 1, 2]); ker = np.ones((5, 5), np.uint8)
    if k == 1: img = cv2.dilate(img, ker)
    if k == 2: img = cv2.erode(img, np.ones((3, 3), np.uint8))
    h, w = img.shape
    M = cv2.getRotationMatrix2D((w / 2, h / 2), rng.uniform(-6, 6), rng.uniform(0.9, 1.1))
    img = cv2.warpAffine(img, M, (w, h))
    if rng.random() < 0.5:  # 인장 테두리
        cv2.rectangle(img, (40, 40), (w - 40, h - 40), 255, 6)
    img = cv2.GaussianBlur(img, (0, 0), rng.uniform(0.5, 2.5))
    img = np.clip(img.astype(np.int16) + np.random.default_rng(rng.randint(0, 9999)).normal(0, 40, img.shape), 0, 255).astype(np.uint8)
    if rng.random() < 0.5: img = 255 - img   # 양각/음각 반전
    return img

def run(idx, imgs, labels, name):
    hits = {1: 0, 5: 0, 10: 0}; fails = []
    for im, lab in zip(imgs, labels):
        res = [c for c, _ in idx.search(im, 10)]
        for k in hits: hits[k] += lab in res[:k]
        if lab not in res[:1] and len(fails) < 12: fails.append((lab, "".join(res[:5])))
    n = len(labels)
    print(f"[{name}] n={n}  Top-1 {hits[1]/n:.1%}  Top-5 {hits[5]/n:.1%}  Top-10 {hits[10]/n:.1%}")
    print("   틀린 예(정답 → 상위5):", "  ".join(f"{a}→{b}" for a, b in fails))

idx_path, main_font, other_font = sys.argv[1:4]
idx = Index(idx_path); rng = random.Random(0)
common = "一二三人大天日月山水火木金土王子女母父口目耳手足心馬牛羊魚鳥犬虫米竹門車舟刀弓矢玉石田雨雲風電言食衣行走見生死上下中東西南北左右來去出入古今文字書學問道德仁義禮智信孝忠家國民君臣兵戰福壽"
fm = ImageFont.truetype(main_font, 160)
labels = list(common); imgs = [degrade(render_char(fm, c), rng) for c in labels]
cv2.imwrite("sample_degraded.png", np.hstack([cv2.resize(i, (160, 160)) for i in imgs[:8]]))
run(idx, [render_char(fm, c) for c in labels], labels, "A0 같은 폰트, 깨끗")
run(idx, imgs, labels, "A1 같은 폰트, 인장/탁본식 훼손")

cm2 = TTFont(other_font).getBestCmap(); fo = ImageFont.truetype(other_font, 160)
labels2 = [c for c in common if ord(c) in cm2 and ord(c) in set(idx.codes.tolist())]
run(idx, [render_char(fo, c) for c in labels2], labels2, "B  다른 전서 폰트(嶧山碑篆)")
cv2.imwrite("sample_crossfont.png", np.vstack([np.hstack([cv2.resize(render_char(f, c), (160, 160)) for c in labels2[:8]]) for f in (fm, fo)]))
