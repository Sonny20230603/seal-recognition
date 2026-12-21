"""데이터 목록 만들기: evobc_viewer.build_index 로 {글자: {단계: [경로]}} 를 만들어 JSON으로 저장."""
import json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from evobc_viewer import build_index, STAGES
from download_evobc import DEFAULT_DIR

CURSIVE_DIR = Path(r"E:\Hanjaproject\CURSIVE")
t = time.time()
idx = build_index(DEFAULT_DIR)
cur = build_index(CURSIVE_DIR)
for ch, sm in cur.items():
    d = idx.setdefault(ch, {})
    for st, ps in sm.items():
        d.setdefault(st, []).extend(ps)
out = {ch: {st: sorted(set(str(p) for p in ps)) for st, ps in sm.items()} for ch, sm in idx.items()}
Path(__file__).with_name("manifest.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
print("chars", len(out), "secs", round(time.time() - t))
for code, title, _ in STAGES:
    n_ch = sum(1 for sm in out.values() if sm.get(code))
    n_img = sum(len(sm.get(code, [])) for sm in out.values())
    print(code, n_ch, n_img)
