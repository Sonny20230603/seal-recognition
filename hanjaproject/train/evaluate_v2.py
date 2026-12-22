"""v2 모델 시험 결과: 새 시험 세트 전체 + 이전 깨끗한 분할의 시험 그림만(old_split_test). 사용: evaluate_v2.py E:\\Hanjaproject retrain_v2"""
import hashlib, json, math, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"E:\Hanjaproject"); OUT = ROOT / (sys.argv[2] if len(sys.argv) > 2 else "retrain_v2")
sys.path[:0] = [str(ROOT / "paper_check" / "lib")]
from opencc import OpenCC
import onnxruntime as ort
lab = json.loads((OUT / "upload/labels.json").read_text(encoding="utf-8")); chars, stages = lab["chars"], lab["stages"]
cc = OpenCC("t2s"); simp = np.array([cc.convert(c) for c in chars])
d = np.load(OUT / "upload/data.npz"); m = d["split"] == 1; X, Y, S = d["x"][m], d["y"][m], d["stage"][m]
meta = np.load(OUT / "test_meta.npz"); src = meta["source"]; near = np.zeros(len(src)); old = meta["old_test"] if "old_test" in meta.files else np.zeros(len(src), bool); assert (meta["y"] == Y).all()
MODEL = Path(sys.argv[3]) if len(sys.argv) > 3 else OUT / "output/model.onnx"; TAG = sys.argv[4] if len(sys.argv) > 4 else "v2"
sess = ort.InferenceSession(str(MODEL), providers=["CPUExecutionProvider"]); T, SPR = [], []
for i in range(0, len(X), 128):
    lo, st = sess.run(None, {"x": ((X[i:i+128].astype(np.float32) / 255 - .2) / .3)[:, None]}); T.append(np.argsort(-lo, 1)[:, :5]); SPR.append(st.argmax(1))
T, SPR = np.concatenate(T), np.concatenate(SPR); H = [hashlib.md5(a.tobytes()).hexdigest() for a in X]
names = defaultdict(set)
for h, y in zip(H, Y): names[h].add(int(y))
strict = T == Y[:, None]
eq = np.array([[t in names[h] or simp[t] == simp[y] for t in r] for r, h, y in zip(T, H, Y)])   # 간체·번체와 같은 그림의 다른 이름을 같은 글자로
keep, seen = np.zeros(len(X), bool), set()
for i, (h, s) in enumerate(zip(H, S)):                # 같은 그림은 단계마다 한 번만 센다
    if (h, s) not in seen: seen.add((h, s)); keep[i] = True
def ci(v):
    n, k, z = len(v), int(v.sum()), 1.96
    if not n: return None
    p = k / n; q = 1 + z*z/n; c = (p + z*z/2/n) / q; w = z * math.sqrt(p*(1-p)/n + z*z/4/n/n) / q
    return [round(100*p, 2), round(100*(c-w), 1), round(100*(c+w), 1)]
def row(k):
    u = k & keep
    return {"rows": int(k.sum()), "strict_top1": ci(strict[k, 0]), "strict_top5": ci(strict[k].any(1)), "images": int(u.sum()), "eq_top1": ci(eq[u, 0]), "eq_top5": ci(eq[u].any(1)), "stage_acc": ci((SPR == S)[u])}
al = np.ones(len(X), bool)
r = {"ALL": row(al), **{n: row(S == k) for k, n in enumerate(stages) if (S == k).any()}, "old_split_test": row(old), **{"old|" + n: row(old & (S == k)) for k, n in enumerate(stages) if (old & (S == k)).any()}, **{"src:" + q: row(src == q) for q in sorted(set(src))}}
r["src_by_stage"] = {f"{stages[k]}|{q}": row((S == k) & (src == q)) for k in range(len(stages)) for q in sorted(set(src)) if ((S == k) & (src == q)).any()}
(OUT / f"result_{TAG}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8"); np.savez_compressed(OUT / f"test_predictions_{TAG}.npz", top5=T, stage_pred=SPR, y=Y, stage=S)
print(json.dumps(r, ensure_ascii=False))
