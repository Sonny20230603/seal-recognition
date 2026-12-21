"""전서체(소전) 인식 1차 베이스라인: 崇羲篆體 렌더링 ↔ 입력 이미지 Top-K 매칭.

학습 없이 OpenCV만 사용합니다.
  1) 폰트의 모든 한자를 같은 방식(이진화 → 타이트 크롭 → 비율 유지 정사각 중앙 정렬)으로 렌더링
  2) 입력 이미지도 똑같이 정규화
  3) 두 가지 특징으로 비교 후 Top-K 반환
     - 거리변환(Chamfer 유사) 점수: 획이 조금 두껍거나 어긋나도 관대함
     - HOG 특징 코사인 유사도: 획 방향 분포 비교

사용법:
  python seal_match.py build  --font chongxi_seal.otf --out index.npz
  python seal_match.py query  --index index.npz  이미지.png [이미지2.png ...] --k 10
"""
import argparse, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont

S = 64  # 정규화 해상도
STRETCH = True  # 글자 외곽을 정사각으로 늘려 비율 차이를 없앤다

def is_cjk(c):
    return 0x3400 <= c <= 0x9FFF or 0xF900 <= c <= 0xFAFF or 0x20000 <= c <= 0x3FFFF

def render_char(font, ch, size=160):
    img = Image.new("L", (size * 2, size * 2), 0)
    ImageDraw.Draw(img).text((size // 2, size // 2), ch, font=font, fill=255)
    return np.array(img)

def clean(b):
    """작은 잡티와 인장 테두리(가장자리를 두르는 속 빈 큰 성분)를 지운다."""
    H, W = b.shape
    n, lab, st, _ = cv2.connectedComponentsWithStats(b, 8)
    keep = np.zeros(n, bool)
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if a < 0.002 * H * W:
            continue
        if w > 0.75 * W and h > 0.75 * H and a < 0.35 * w * h:  # 테두리
            continue
        keep[i] = True
    return np.where(keep[lab], 255, 0).astype(np.uint8)

def normalize(gray, ink_is_white=None):
    """임의 이미지 → S×S uint8 (글자=255, 배경=0)."""
    if gray.ndim == 3:
        gray = cv2.cvtColor(gray, cv2.COLOR_BGR2GRAY)
    if ink_is_white is None:  # 사진 등 외부 이미지: 잡티 제거 후 이진화
        gray = cv2.medianBlur(gray, 5)
    _, b = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    if ink_is_white is None:
        # 음각/양각 자동 판정: 테두리(가장자리 띠)에 많은 색을 배경으로 본다
        e = np.concatenate([b[:4].ravel(), b[-4:].ravel(), b[:, :4].ravel(), b[:, -4:].ravel()])
        ink_is_white = (e > 0).mean() < 0.5
    if not ink_is_white:
        b = 255 - b
    if True:
        b = clean(b)
    ys, xs = np.nonzero(b)
    if len(xs) == 0:
        return np.zeros((S, S), np.uint8)
    b = b[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = b.shape
    if STRETCH and min(h, w) > 0.25 * max(h, w):
        # 가로세로 비율을 정사각으로 강제로 맞춤(출처마다 다른 글자 비율 흡수).
        # 一·二처럼 극단적으로 납작한 글자는 비율을 그대로 둔다.
        m = max(h, w)
        b = cv2.resize(b, (m, m), interpolation=cv2.INTER_NEAREST)
        h = w = m
    m = max(h, w)
    canvas = np.zeros((m, m), np.uint8)
    canvas[(m - h) // 2:(m - h) // 2 + h, (m - w) // 2:(m - w) // 2 + w] = b
    pad = m // 12
    canvas = cv2.copyMakeBorder(canvas, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0)
    return cv2.resize(canvas, (S, S), interpolation=cv2.INTER_AREA)

def hog(n, cell=8, bins=9):
    """간단한 HOG(획 방향 히스토그램). OpenCV 버전에 상관없이 동작하도록 numpy로 직접 구현."""
    f = cv2.GaussianBlur(n, (3, 3), 0).astype(np.float32)
    gx = cv2.Sobel(f, cv2.CV_32F, 1, 0); gy = cv2.Sobel(f, cv2.CV_32F, 0, 1)
    mag = np.hypot(gx, gy); ang = (np.arctan2(gy, gx) % np.pi) / np.pi * bins
    b0 = np.floor(ang).astype(int) % bins; w1 = ang - np.floor(ang)
    c = S // cell
    out = np.zeros((c, c, bins), np.float32)
    cy, cx = np.indices((S, S)) // cell
    np.add.at(out, (cy, cx, b0), mag * (1 - w1))
    np.add.at(out, (cy, cx, (b0 + 1) % bins), mag * w1)
    return np.sqrt(out.ravel())

def features(n):
    """n: S×S uint8 → (hog 벡터, 거리변환 맵, 이진 마스크)"""
    m = (n > 127).astype(np.uint8)
    dt = cv2.distanceTransform(1 - m, cv2.DIST_L2, 3).astype(np.float32)
    h = hog(n)
    h /= np.linalg.norm(h) + 1e-6
    return h, np.minimum(dt, 8) / 8.0, m

def build(font_path, out, chars=None):
    font = ImageFont.truetype(font_path, 160)
    cm = TTFont(font_path).getBestCmap()
    codes = sorted(c for c in cm if is_cjk(c))
    if chars:
        codes = [ord(c) for c in chars if ord(c) in cm]
    H, D, M = [], [], []
    for c in codes:
        h, d, m = features(normalize(render_char(font, chr(c)), ink_is_white=True))
        H.append(h); D.append(d.astype(np.float16)); M.append(m)
    np.savez_compressed(out, codes=np.array(codes), hog=np.array(H, np.float32),
                        dt=np.array(D), mask=np.packbits(np.array(M), axis=None), n=len(codes))
    print(f"{len(codes)}자 인덱스 저장 → {out}")

class Index:
    def __init__(self, path):
        z = np.load(path)
        self.codes, self.hog = z["codes"], z["hog"]
        self.dt = z["dt"].astype(np.float32).reshape(len(self.codes), -1)
        self.mask = np.unpackbits(z["mask"])[: len(self.codes) * S * S].reshape(len(self.codes), -1).astype(np.float32)
        self.msum = self.mask.sum(1) + 1

    def search(self, img, k=10, w_hog=0.7):
        n = normalize(img)
        h, d, m = features(n)
        mq = m.ravel().astype(np.float32)
        # 대칭 chamfer: 질의 획→후보 거리 + 후보 획→질의 거리 (작을수록 비슷)
        a = (self.dt @ mq) / (mq.sum() + 1)
        b = (self.mask @ d.ravel()) / self.msum
        cham = 1 - (a + b) / 2          # 클수록 비슷
        cos = self.hog @ h
        score = w_hog * cos + (1 - w_hog) * cham
        top = np.argsort(-score)[:k]
        return [(chr(self.codes[i]), float(score[i])) for i in top]

def load(p):
    """파일 → 흰 바탕 흑백 이미지(투명 배경 처리, 여백 20px 추가)."""
    im = cv2.imdecode(np.fromfile(p, np.uint8), cv2.IMREAD_UNCHANGED)
    if im.ndim == 3 and im.shape[2] == 4:  # 투명 배경 → 흰 배경
        a = im[:, :, 3:4] / 255.0
        im = (im[:, :, :3] * a + 255 * (1 - a)).astype(np.uint8)
    if im.ndim == 3:
        im = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    return cv2.copyMakeBorder(im, 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=255)


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    b = sp.add_parser("build"); b.add_argument("--font", required=True); b.add_argument("--out", default="index.npz")
    q = sp.add_parser("query"); q.add_argument("--index", default="index.npz"); q.add_argument("images", nargs="+"); q.add_argument("--k", type=int, default=10)
    a = ap.parse_args()
    if a.cmd == "build":
        build(a.font, a.out)
    else:
        idx = Index(a.index)
        for p in a.images:
            img = cv2.imdecode(np.fromfile(p, np.uint8), cv2.IMREAD_GRAYSCALE)
            res = idx.search(img, a.k)
            print(p, " ".join(f"{c}({s:.2f})" for c, s in res))

if __name__ == "__main__":
    main()
