"""검증 이미지로 예전 방식(폰트 형상 매칭) vs 학습 모델 정확도 비교 (시대별)."""
import json, sys
from pathlib import Path
import numpy as np, cv2
sys.path.insert(0, r"E:\Hanjaproject")
import evobc_web as W
from train import recognizer as R

d = np.load(r"E:\Hanjaproject\kaggle_upload\data.npz")
lab = json.loads(Path(r"E:\Hanjaproject\kaggle_upload\labels.json").read_text(encoding="utf-8"))
X, Y, S, SP = d["x"], d["y"], d["stage"], d["split"]
rng = np.random.RandomState(0)
chars = lab["chars"]
tc, tm = W.build_template_cache(chars)
res = {}
for si, st in enumerate(lab["stages"]):
    idx = np.where((S == si) & (SP == 1))[0]
    if not len(idx):
        continue
    idx = rng.choice(idx, min(300, len(idx)), replace=False)
    old1 = old5 = new1 = new5 = 0
    for k in idx:
        true = chars[Y[k]]
        sq = W.normalize_to_32(X[k])
        v = W.extract_5ch_feature_from_gray(sq) if sq is not None else None
        if v is not None:
            top = [tc[i] for i in np.argsort(tm @ v)[::-1][:5]]
            old1 += top[0] == true; old5 += true in top
        m, _ = R.predict64([X[k]], top_k=5)
        top = [x["char"] for x in m]
        new1 += top[0] == true; new5 += true in top
    n = len(idx)
    res[st] = {"n": n, "old_top1": round(old1 / n * 100, 1), "old_top5": round(old5 / n * 100, 1),
               "new_top1": round(new1 / n * 100, 1), "new_top5": round(new5 / n * 100, 1)}
    print(st, res[st], flush=True)
Path(r"E:\Hanjaproject\models\compare.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
