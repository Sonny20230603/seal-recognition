"""간체<->번체 한 글자 대응표(train/variants.json)를 OpenCC 표로 만든다. 서버는 이 파일만 읽음(OpenCC 불필요)."""
import json, sys
from pathlib import Path
sys.path.insert(0, r"E:\Hanjaproject\paper_check\lib")  # 없으면 pip install opencc-python-reimplemented
from opencc import OpenCC

ROOT = Path(r"E:\Hanjaproject")
chars = set(json.load(open(ROOT / "kaggle_upload" / "labels.json", encoding="utf-8"))["chars"])
idx = json.load(open(ROOT / "models" / "index_cache.json", encoding="utf-8"))
chars |= set(idx.get("index", idx).keys())
convs = [OpenCC(c) for c in ("s2t", "t2s", "s2tw", "tw2s", "s2hk", "hk2s")]
groups = {}
for c in chars:
    if len(c) != 1:
        continue
    sib = {cv.convert(c) for cv in convs} - {c}
    sib = {s for s in sib if len(s) == 1}
    if sib:
        groups[c] = sorted(sib)
# 대칭으로 만들기
for c, sibs in list(groups.items()):
    for s in sibs:
        groups.setdefault(s, [])
        if c not in groups[s]:
            groups[s].append(c)
json.dump(groups, open(ROOT / "train" / "variants.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("chars with variants", len(groups), {k: groups[k] for k in "马馬书為鸟门龙国" if k in groups})
