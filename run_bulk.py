"""《小學堂》 소전 이미지를 한꺼번에 매칭하고 결과를 JSON으로 저장.
- 《說文》에 없는 글자는 사이트가 일반 서체로 그려 주므로, 일반 서체(문천역정흑)와 확실히(0.15 이상) 더 닮았으면 '일반 서체'로 보고 뺀다.
사용법: python run_bulk.py index.npz 폴더/ 결과.json [일반서체.ttc]
"""
import sys, os, glob, json, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seal_match import Index, normalize, features, render_char, load
from PIL import ImageFont

idx_path, folder, out = sys.argv[1:4]
reg_path = sys.argv[4] if len(sys.argv) > 4 else "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"
idx = Index(idx_path)
pos = {chr(c): i for i, c in enumerate(idx.codes)}
reg = ImageFont.truetype(reg_path, 160)
rows = []
for p in sorted(glob.glob(os.path.join(folder, "*.png"))):
    c = os.path.basename(p)[0]
    im = load(p)
    h, _, _ = features(normalize(im))
    hr, _, _ = features(normalize(render_char(reg, c), ink_is_white=True))
    sim_reg = float(h @ hr)
    sim_seal = float(h @ idx.hog[pos[c]]) if c in pos else 0.0
    fallback = sim_reg - sim_seal > 0.15  # 일반 서체 쪽이 확실히 더 닮으면 제외
    res = idx.search(im, 10)
    r = [x for x, _ in res]
    rows.append(dict(ch=c, fallback=fallback, sim_reg=round(sim_reg, 3), sim_seal=round(sim_seal, 3),
                     rank=(r.index(c) + 1) if c in r else None, top=[[x, round(s, 3)] for x, s in res]))
json.dump(rows, open(out, "w"), ensure_ascii=False)
ok = [x for x in rows if not x["fallback"]]
n = len(ok)
print(f"전체 {len(rows)}자, 일반 서체로 나와 제외 {len(rows) - n}자, 시험 {n}자")
for k in (1, 5, 10):
    print(f"  Top-{k}: {sum(1 for x in ok if x['rank'] and x['rank'] <= k) / max(n, 1):.1%}")
