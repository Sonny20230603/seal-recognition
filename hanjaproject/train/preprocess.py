"""학습과 추론에서 똑같이 쓰는 전처리: 흑백, 글자=흰색/배경=검정, 글자 영역 잘라 정사각형 64x64."""
import cv2
import numpy as np

SIZE = 64


def prep_gray(gray: np.ndarray, size: int = SIZE, _retry: bool = True) -> np.ndarray | None:
    out = _prep(gray, size)
    # 탁본처럼 테두리만 밝아서 반전이 잘못된 경우(대부분이 흰색) 한 번 더 뒤집어서 처리
    if out is not None and _retry and float((out > 128).mean()) > 0.5:
        g = gray if gray.ndim == 2 else cv2.cvtColor(gray, cv2.COLOR_BGR2GRAY)
        alt = _prep(255 - g, size, force_no_invert=True)
        if alt is not None and float((alt > 128).mean()) < float((out > 128).mean()):
            return alt
    return out


def _prep(gray: np.ndarray, size: int, force_no_invert: bool = False) -> np.ndarray | None:
    if gray is None or gray.size == 0:
        return None
    if gray.ndim == 3:
        gray = cv2.cvtColor(gray, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape
    if h < 4 or w < 4:
        return None
    border = np.concatenate([gray[0, :], gray[-1, :], gray[:, 0], gray[:, -1]])
    if not force_no_invert and float(np.median(border)) > 127.0:
        gray = 255 - gray
    blur = cv2.GaussianBlur(gray, (3, 3), 0)
    _, th = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    ys, xs = np.where(th > 0)
    if len(xs) < 5:
        return None
    x0, x1 = np.percentile(xs, [0.5, 99.5]).astype(int)
    y0, y1 = np.percentile(ys, [0.5, 99.5]).astype(int)
    crop = gray[y0:y1 + 1, x0:x1 + 1]
    # 배경 잡음 줄이기: Otsu 아래 값은 0으로 당김
    t = max(1.0, float(cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[0]))
    crop = np.clip((crop.astype(np.float32) - t * 0.6) / max(1.0, 255 - t * 0.6) * 255, 0, 255).astype(np.uint8)
    ch, cw = crop.shape
    side = int(max(ch, cw) * 1.12) + 2
    sq = np.zeros((side, side), np.uint8)
    yo, xo = (side - ch) // 2, (side - cw) // 2
    sq[yo:yo + ch, xo:xo + cw] = crop
    return cv2.resize(sq, (size, size), interpolation=cv2.INTER_AREA)


def load_and_prep(path: str, size: int = SIZE) -> np.ndarray | None:
    data = np.fromfile(path, dtype=np.uint8)
    img = cv2.imdecode(data, cv2.IMREAD_UNCHANGED)
    if img is None:
        return None
    if img.ndim == 3 and img.shape[2] == 4:  # 투명 배경은 흰 배경으로
        a = img[:, :, 3:4].astype(np.float32) / 255
        img = (img[:, :, :3] * a + 255 * (1 - a)).astype(np.uint8)
    return prep_gray(img, size)
