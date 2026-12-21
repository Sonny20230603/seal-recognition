"""전서체(소전) 인식 로컬 서버.

이미지를 올리면 전처리 단계별 이미지와 CNN(2차 모델) 후보 10개를 돌려준다.
표준 라이브러리 http.server만 쓰므로 웹 프레임워크 설치가 필요 없다.

사용법 (저장소 루트에서):
    pip install -r requirements.txt
    python server/app.py            # http://127.0.0.1:8000
    python server/app.py --port 8080
"""
import argparse, base64, io, json, os, random, sys, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np, cv2, torch
import torch.nn as nn, torch.nn.functional as F

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import seal_match as sm  # noqa: E402  (전처리는 학습 때와 같은 코드를 쓴다)

MODEL = os.path.join(ROOT, "cnn", "round2", "model.pt")
CODES = os.path.join(ROOT, "cnn", "round2", "codes.json")
HELDOUT = os.path.join(ROOT, "cnn", "round2", "heldout.json")
REF_DIRS = [os.path.join(ROOT, d) for d in ("xiaoxue_bulk", "xiaoxue_bulk2", "xiaoxue_10")]
INDEX_HTML = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")

# ---- 모델 불러오기: train.py에서 Net 정의만 가져온다(predict.py와 같은 방식) ----
_src = open(os.path.join(ROOT, "cnn", "train.py"), encoding="utf-8").read()
exec(_src[_src.index("def block"):_src.index("net = Net(NC)")])
codes = json.load(open(CODES))
net = Net(len(codes))  # noqa: F821
net.load_state_dict(torch.load(MODEL, map_location="cpu"))
net.eval()
torch.set_num_threads(max(1, min(4, os.cpu_count() or 1)))
heldout = json.load(open(HELDOUT, encoding="utf-8")) if os.path.exists(HELDOUT) else []


def ref_path(ch):
    for d in REF_DIRS:
        p = os.path.join(d, ch + ".png")
        if os.path.exists(p):
            return p
    return None


def png_b64(img):
    ok, enc = cv2.imencode(".png", img)
    return "data:image/png;base64," + base64.b64encode(enc.tobytes()).decode()


def decode_image(raw):
    """업로드 바이트 → 흰 바탕 흑백(seal_match.load와 같은 처리)."""
    im = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_UNCHANGED)
    if im is None:
        raise ValueError("이미지를 읽을 수 없어요.")
    if im.ndim == 3 and im.shape[2] == 4:
        a = im[:, :, 3:4] / 255.0
        im = (im[:, :, :3] * a + 255 * (1 - a)).astype(np.uint8)
    if im.ndim == 3:
        im = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    m = max(im.shape)
    if m > 1024:  # 큰 사진은 줄여서 처리
        s = 1024 / m
        im = cv2.resize(im, (int(im.shape[1] * s), int(im.shape[0] * s)), interpolation=cv2.INTER_AREA)
    return cv2.copyMakeBorder(im, 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=255)


def binarize_view(gray):
    """화면 표시용: normalize 안의 이진화·반전 판정·잡티 제거 단계를 그대로 재현."""
    g = cv2.medianBlur(gray, 5)
    _, b = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    e = np.concatenate([b[:4].ravel(), b[-4:].ravel(), b[:, :4].ravel(), b[:, -4:].ravel()])
    inverted = (e > 0).mean() >= 0.5
    if inverted:
        b = 255 - b
    raw = 255 - b
    cleaned = sm.clean(b)
    return raw, 255 - cleaned, bool(not inverted)


def recognize(raw_bytes, k=10):
    gray = decode_image(raw_bytes)
    bin_raw, bin_clean, dark_bg = binarize_view(gray)
    n = sm.normalize(gray)  # 64×64, 글자=255
    x = torch.from_numpy(n).float().div(255).view(1, 1, sm.S, sm.S)
    with torch.no_grad():
        s = net(x)[0]
    sc, ix = s.topk(k)
    top = []
    for v, j in zip(sc.tolist(), ix.tolist()):
        ch = chr(codes[j])
        top.append({"ch": ch, "score": round(v, 3), "ref": ("/ref/" + urllib.parse.quote(ch)) if ref_path(ch) else None})
    return {
        "steps": [
            {"name": "원본", "img": png_b64(gray)},
            {"name": "이진화" + (" (흑백 반전됨)" if dark_bg else ""), "img": png_b64(bin_raw)},
            {"name": "잡티·테두리 제거", "img": png_b64(bin_clean)},
            {"name": "64×64 정규화 (모델 입력)", "img": png_b64(cv2.resize(255 - n, (128, 128), interpolation=cv2.INTER_NEAREST))},
        ],
        "top": top,
    }


class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def log_message(self, fmt, *a):
        sys.stderr.write("[%s] %s\n" % (self.log_date_time_string(), fmt % a))

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        path = urllib.parse.unquote(u.path)
        if path in ("/", "/index.html"):
            return self._send(200, open(INDEX_HTML, "rb").read(), "text/html; charset=utf-8")
        if path.startswith("/ref/"):
            p = ref_path(path[5:])
            if p:
                return self._send(200, open(p, "rb").read(), "image/png")
            return self._send(404, b"not found", "text/plain")
        if path == "/api/sample":
            # 학습에 쓰지 않은 시험용 500자 중 하나를 골라 그대로 인식해 본다
            pool = [c for c in heldout if ref_path(c)]
            if not pool:
                return self._json({"error": "시험용 이미지 폴더(xiaoxue_bulk)가 없어요."}, 404)
            ch = random.choice(pool)
            r = recognize(open(ref_path(ch), "rb").read())
            r["answer"] = ch
            return self._json(r)
        if path == "/api/info":
            return self._json({"classes": len(codes), "heldout": len(heldout), "refs": any(os.path.isdir(d) for d in REF_DIRS)})
        self._send(404, b"not found", "text/plain")

    def do_POST(self):
        if self.path != "/api/recognize":
            return self._send(404, b"not found", "text/plain")
        n = int(self.headers.get("Content-Length", 0))
        if n <= 0 or n > 20 * 1024 * 1024:
            return self._json({"error": "이미지가 없거나 너무 커요(최대 20 MB)."}, 400)
        try:
            self._json(recognize(self.rfile.read(n)))
        except Exception as e:  # 잘못된 파일 등
            self._json({"error": str(e)}, 400)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    a = ap.parse_args()
    print(f"전서체 인식 서버: http://{a.host}:{a.port}  (후보 {len(codes):,}자)", flush=True)
    ThreadingHTTPServer((a.host, a.port), H).serve_forever()


if __name__ == "__main__":
    main()
