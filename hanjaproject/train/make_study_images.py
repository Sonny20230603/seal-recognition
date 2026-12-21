"""학습 과정 페이지용: 데이터 통계(stats.json), 시대별 예시, 증강 예시 이미지 만들기."""
import json, sys
from pathlib import Path
import numpy as np, torch, cv2
ROOT = Path(r"E:\Hanjaproject")
d = np.load(ROOT / "kaggle_upload" / "data.npz")
lab = json.loads((ROOT / "kaggle_upload" / "labels.json").read_text(encoding="utf-8"))
X, S, SP = d["x"], d["stage"], d["split"]
st = {"classes": len(lab["chars"]), "total": int(len(X)), "per_stage": {}}
for i, s in enumerate(lab["stages"]):
    st["per_stage"][s] = {"train": int(((S == i) & (SP == 0)).sum()), "val": int(((S == i) & (SP == 1)).sum())}
(ROOT / "kaggle_upload" / "stats.json").write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
rng = np.random.RandomState(3)
rows = []
for i in range(8):
    idx = rng.choice(np.where(S == i)[0], 10, replace=False)
    rows.append(np.hstack([X[k] for k in idx]))
cv2.imwrite(str(ROOT / "train" / "stage_samples.png"), np.vstack(rows))
# 학습 스크립트의 augment 함수를 그대로 가져와 씀
src = (ROOT / "kaggle_kernel" / "train_hanja.py").read_text(encoding="utf-8")
start = src.index("def augment"); end = src.index("def to_in")
ns = {"torch": torch, "F": torch.nn.functional, "math": __import__("math"), "dev": "cpu"}
exec(src[start:end], ns)
rows = []
for i in [0, 1, 3, 7, 8]:
    k = rng.choice(np.where(S == i)[0])
    x = torch.from_numpy(np.repeat(X[k][None, None], 9, 0)).float() / 255
    a = ns["augment"](x).numpy()[:, 0]
    rows.append(np.hstack([X[k]] + [(t * 255).astype(np.uint8) for t in a]))
cv2.imwrite(str(ROOT / "train" / "aug_examples.png"), np.vstack(rows))
print(json.dumps(st, ensure_ascii=False))
