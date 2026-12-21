"""학습된 CNN으로 《小學堂》 시험 세트를 예측해 글자별 결과 JSON 저장.
사용법: python predict.py train_data.npz model.pt 결과.json
"""
import sys, os, json, re, numpy as np, torch
import torch.nn as nn, torch.nn.functional as F
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "train.py"), encoding="utf-8").read()
exec(src[src.index("def block"):src.index("net = Net(NC)")])   # Net 정의만 가져온다
d = np.load(sys.argv[1]); codes = d["codes"]
net = Net(len(codes)); net.load_state_dict(torch.load(sys.argv[2])); net.eval()
TX = torch.from_numpy(d["TX"]).float().div(255).unsqueeze(1)
rows = []
with torch.no_grad():
    s = torch.cat([net(TX[i:i + 512]) for i in range(0, len(TX), 512)])
    sc, ix = s.topk(10, 1)
for k, c in enumerate(d["TC"]):
    top = [chr(codes[j]) for j in ix[k].tolist()]
    rows.append(dict(ch=str(c), rank=(top.index(c) + 1) if c in top else None, top=[[t, round(v, 3)] for t, v in zip(top, sc[k].tolist())]))
json.dump(rows, open(sys.argv[3], "w"), ensure_ascii=False)
n = len(rows)
print("n", n, *[f"Top-{k} {sum(1 for r in rows if r['rank'] and r['rank'] <= k) / n:.1%}" for k in (1, 5, 10)])
