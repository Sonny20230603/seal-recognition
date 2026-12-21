"""학습한 CNN으로 글자 인식 (models/model.onnx 우선, 없으면 model.pt + torch). 처음 쓸 때 한 번만 불러옴."""
import json, threading
from pathlib import Path
import cv2
import numpy as np
from .preprocess import prep_gray

ROOT = Path(r"E:\Hanjaproject")
MODELS = ROOT / "models"
KO = {"OBC": "갑골문", "BI": "금문", "SAC": "춘추", "WSC": "전국", "SS": "소전", "CS": "예서",
      "RUNNING": "행서", "CURSIVE": "초서", "FONT": "현대 해서"}
_LOCK = threading.Lock()
_M = {}


def available() -> bool:
    return (MODELS / "labels.json").exists() and ((MODELS / "model.onnx").exists() or (MODELS / "model.pt").exists())


def _load():
    if _M:
        return _M
    with _LOCK:
        if _M:
            return _M
        lab = json.loads((MODELS / "labels.json").read_text(encoding="utf-8"))
        run = None
        if (MODELS / "model.onnx").exists():
            try:
                import onnxruntime as ort
                sess = ort.InferenceSession(str(MODELS / "model.onnx"), providers=["CPUExecutionProvider"])
                run = lambda x: sess.run(None, {"x": x})
            except Exception:
                run = None
        if run is None:
            import torch
            src = (ROOT / "kaggle_kernel" / "train_hanja.py").read_text(encoding="utf-8")
            ns = {"torch": torch, "nn": torch.nn, "F": torch.nn.functional}
            exec(src[src.index("def block"):src.index("def augment")], ns)
            net = ns["Net"](len(lab["chars"]), len(lab["stages"]))
            net.load_state_dict(torch.load(MODELS / "model.pt", map_location="cpu"))
            net.eval()

            def run(x):
                with torch.no_grad():
                    a, b = net(torch.from_numpy(x))
                return [a.numpy(), b.numpy()]
        _M.update(lab=lab, run=run)
        return _M


def _softmax(z):
    z = z - z.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


def predict64(imgs: list[np.ndarray], top_k: int = 12):
    """imgs: 64x64 uint8 (글자 흰색) 여러 장 -> 평균 확률로 top-k"""
    m = _load()
    x = np.stack([(i.astype(np.float32) / 255.0 - 0.2) / 0.3 for i in imgs])[:, None]
    lo, st = m["run"](x)
    p = _softmax(lo).mean(0)
    ps = _softmax(st).mean(0)
    top = np.argsort(p)[::-1][:top_k]
    chars = m["lab"]["chars"]
    stages = m["lab"]["stages"]
    si = int(ps.argmax())
    script = {"code": stages[si], "name": KO.get(stages[si], stages[si]), "score": round(float(ps[si]) * 100, 1)}
    return [{"char": chars[i], "score": round(float(p[i]) * 100, 1), "source": "AI"} for i in top], script


def _tta(g64: np.ndarray) -> list[np.ndarray]:
    k = np.ones((2, 2), np.uint8)
    return [g64, cv2.dilate(g64, k)]


def from_strokes(strokes, size: int = 210, top_k: int = 12):
    pts = [p for st in strokes for p in st if len(p) >= 2]
    if not pts:
        return [], None
    w = int(max(size, max(p[0] for p in pts) + 10)); h = int(max(size, max(p[1] for p in pts) + 10))
    canvas = np.zeros((h, w), np.uint8)
    for st in strokes:
        arr = np.array([[int(round(p[0])), int(round(p[1]))] for p in st if len(p) >= 2], np.int32)
        if len(arr) == 1:
            cv2.circle(canvas, tuple(arr[0]), 5, 255, -1)
        elif len(arr) > 1:
            cv2.polylines(canvas, [arr], False, 255, 10, cv2.LINE_AA)
    g = prep_gray(canvas)
    if g is None:
        return [], None
    return predict64(_tta(g), top_k)


def from_image(rgb: np.ndarray, top_k: int = 12):
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    if max(gray.shape) > 800:
        f = 800 / max(gray.shape)
        gray = cv2.resize(gray, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
    g = prep_gray(gray)
    if g is None:
        return [], None
    return predict64(_tta(g), top_k)
