"""폴더 안의 '정답글자.png' 이미지들로 Top-K 정답률을 잰다.
사용법: python eval_folder.py index.npz xiaoxue_10/
"""
import sys, glob, os, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seal_match import Index, load

idx = Index(sys.argv[1])
files = sorted(glob.glob(os.path.join(sys.argv[2], "*.png")))
hits = {1: 0, 5: 0, 10: 0}
for p in files:
    c = os.path.basename(p)[0]
    r = [x for x, _ in idx.search(load(p), 10)]
    for k in hits: hits[k] += c in r[:k]
    print(f"  {c} → {''.join(r)}   순위 {r.index(c) + 1 if c in r else '10위 밖'}")
n = len(files)
print(f"n={n}  Top-1 {hits[1]}/{n}  Top-5 {hits[5]}/{n}  Top-10 {hits[10]}/{n}")
