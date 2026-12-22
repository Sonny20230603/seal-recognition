"""재학습 v2용 데이터 만들기 (겹침 없는 분할).
- 출처: 뷰어 색인(models/index_cache.json, 중복 제거·새 폴더 포함) + 현대 폰트 이미지.
  EVOBC(시대별 폴더), nccu 초서, HCSU(extracted/bei/tie), UniCalli 작품에서 자른 글자(unicalli_crops).
- 라벨은 이전과 같은 8,079자(기준 70.4%와 비교하려고).
- 같은 전처리 결과, 같은 글자 가족(간체=번체) 안의 거의 같은 그림(코사인 0.95+), 같은 작품 쪽에서 자른 글자는 한 묶음.
  묶음은 학습/시험에 나뉘지 않는다.
- 이전 깨끗한 분할(paper_retrain)의 시험 그림은 그대로 시험에, 학습 그림은 학습에 둔다.
  그래서 새 모델을 이전 시험 세트에서도 그대로 비교할 수 있다.
결과: retrain_v2/upload/data.npz, labels.json, retrain_v2/test_meta.npz, retrain_v2/build_stats.json"""
import hashlib, json, random, sys, time
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path
import cv2, numpy as np
ROOT = Path(r"E:\Hanjaproject")
OUT = ROOT / "retrain_v2"
sys.path[:0] = [str(ROOT / "train"), str(ROOT / "paper_check" / "lib")]
from preprocess import load_and_prep
CAP, NEAR, FRAC = 25, .95, .10


def work(p):
    try:
        return load_and_prep(p)
    except Exception:
        return None


def md5(a):
    return hashlib.md5(a.tobytes()).hexdigest()


def source_of(p):
    q = Path(p).parts
    if "EVOBC" in q:
        return "EVOBC", None
    if any(x.startswith("CursiveChineseCalligraphyDataset") for x in q):
        if Path(p).name.startswith("gen"):
            return "nccu-gen", None
        return "nccu-" + next((x for x in ("Training", "Validation", "Test") if x in q), "?"), None
    if "unicalli_crops" in q:
        return "UniCalli-crop", "page:" + Path(p).stem.rsplit("_", 1)[0]
    return "HCSU", None


def main():
    from opencc import OpenCC
    t0 = time.time(); log = lambda *a: print(f"[{time.time()-t0:.0f}s]", *a, flush=True)
    rng = random.Random(0); (OUT / "upload").mkdir(parents=True, exist_ok=True)
    lab = json.loads((ROOT / "kaggle_upload/labels.json").read_text(encoding="utf-8"))
    chars, stages = lab["chars"], lab["stages"]; cix = {c: i for i, c in enumerate(chars)}
    cc = OpenCC("t2s"); simp = {c: cc.convert(c) for c in chars}
    idx = json.loads((ROOT / "models/index_cache.json").read_text(encoding="utf-8"))["index"]
    base, gens = [], defaultdict(list)   # (경로, 글자, 단계, 학습 고정, 출처, 쪽 키)
    for ch, sm in idx.items():
        if ch not in cix:
            continue
        for st, ps in sm.items():
            if st not in stages:
                continue
            for p in ps:
                so, page = source_of(p)
                if so == "nccu-gen":
                    gens[cix[ch]].append(p); continue
                base.append((p, cix[ch], stages.index(st), so == "nccu-Training", so, page))
    log("base", len(base), Counter(b[4] for b in base), "gen", sum(map(len, gens.values())))
    with Pool() as pool:
        A = pool.map(work, [b[0] for b in base], chunksize=64)
    seen, R, X = set(), [], []
    for a, b in zip(A, base):
        if a is None: continue
        h = md5(a); k = (h, b[1], b[2])
        if k in seen: continue
        seen.add(k); R.append((b, h)); X.append(a)
    del A
    X = np.stack(X); log("unique rows", len(X))
    # 이전 분할의 시험/학습 그림
    old_test, old_train = set(), set()
    if (ROOT / "paper_retrain/upload/data.npz").exists():  # 없으면 새로 나눔
        old = np.load(ROOT / "paper_retrain/upload/data.npz")
        osp = old["split"]; ox = old["x"]
        old_test = {md5(ox[i]) for i in np.where(osp == 1)[0]}
        old_train = {md5(ox[i]) for i in np.where(osp == 0)[0]}
        del ox, old
    log("old test/train hashes", len(old_test), len(old_train))
    par = list(range(len(X)))
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    first = {}
    for i, ((b, h)) in enumerate(R):
        for key in (h, b[5]):
            if key is None: continue
            if key in first: par[find(i)] = find(first[key])
            else: first[key] = i
    F = np.stack([cv2.resize(x, (32, 32), interpolation=cv2.INTER_AREA).ravel() for x in X]).astype(np.float32)
    F -= F.mean(1, keepdims=True); F /= np.linalg.norm(F, axis=1, keepdims=True) + 1e-6
    fam = defaultdict(list)
    for i, (b, _) in enumerate(R): fam[simp[chars[b[1]]]].append(i)
    for ix in fam.values():
        for s0 in range(0, len(ix), 4000):  # 큰 가족은 나눠서 (메모리)
            blk = ix[s0:s0 + 4000]
            s = F[blk] @ F[ix].T
            for a, c in zip(*np.where(s >= NEAR)):
                if blk[a] != ix[c]: par[find(blk[a])] = find(ix[c])
    del F
    G = [find(i) for i in range(len(X))]; log("groups", len(set(G)))
    ftest = {G[i] for i, (_, h) in enumerate(R) if h in old_test}
    ftrain = {G[i] for i, (b, h) in enumerate(R) if b[3] or h in old_train} - ftest
    bych = defaultdict(set)
    for i, (b, _) in enumerate(R): bych[b[1]].add(G[i])
    gch = defaultdict(set)
    for c, gs in bych.items():
        for g in gs: gch[g].add(c)
    left = {c: len(gs) for c, gs in bych.items()}; ntest = Counter(); test = set(ftest)
    for g in ftest:
        for k in gch[g]: left[k] -= 1; ntest[k] += 1
    order = sorted(bych); rng.shuffle(order)
    for c in order:
        want = max(1, round(FRAC * len(bych[c]))); cand = sorted(bych[c] - ftrain - test); rng.shuffle(cand)
        for g in cand:
            if ntest[c] >= want: break
            if all(left[k] > 1 for k in gch[g]):
                test.add(g)
                for k in gch[g]: left[k] -= 1; ntest[k] += 1
    rows = {0: defaultdict(list), 1: defaultdict(list)}
    for i, (b, _) in enumerate(R): rows[int(G[i] in test)][(b[1], b[2])].append(i)
    x, y, s, sp, g, src, oldt = [], [], [], [], [], [], []
    def add(a, c, st, k, gr, so, ot=False):
        x.append(a); y.append(c); s.append(st); sp.append(k); g.append(gr); src.append(so); oldt.append(ot)
    cu = stages.index("CURSIVE"); fo = stages.index("FONT"); jobs = []
    for k in (0, 1):
        for (c, st), ix in sorted(rows[k].items()):
            rng.shuffle(ix)
            if k == 1:  # 이전 시험 그림을 먼저 넣어 이전 시험 세트를 그대로 유지
                ix.sort(key=lambda i: R[i][1] not in old_test)
            for i in ix[:CAP]: add(X[i], c, st, k, G[i], R[i][0][4], R[i][1] in old_test)
    have = Counter((c, st) for c, st, k in zip(y, s, sp) if k == 0)
    for c in sorted(gens):
        ps = sorted(gens[c]); rng.shuffle(ps); jobs += [(p, c) for p in ps[:max(0, CAP - have[(c, cu)])]]
    with Pool() as pool:
        B = pool.map(work, [p for p, _ in jobs], chunksize=64)
    th = {md5(a) for a, k in zip(x, sp) if k == 1}; drop = 0
    for a, (p, c) in zip(B, jobs):
        if a is None: continue
        if md5(a) in th: drop += 1; continue
        add(a, c, cu, 0, -1, "nccu-gen")
    d = np.load(ROOT / "kaggle_upload/data.npz"); m = d["stage"] == fo
    for a, c in zip(d["x"][m], d["y"][m]):
        if md5(a) not in th: add(a, int(c), fo, 0, -1, "FONT")
    x = np.stack(x); y, s, sp, g = np.array(y, np.int32), np.array(s, np.int8), np.array(sp, np.int8), np.array(g, np.int64)
    oldt = np.array(oldt, bool)
    H = [hashlib.md5(a.tobytes()).digest() for a in x]; tr = {h for h, k in zip(H, sp) if k == 0}
    exact = sum(h in tr for h, k in zip(H, sp) if k == 1); gl = set(g[(sp == 0) & (g >= 0)]) & set(g[sp == 1])
    st = {"rows": len(x), "train": int((sp == 0).sum()), "test": int((sp == 1).sum()), "test_from_old_split": int(oldt.sum()),
          "old_test_hashes": len(old_test),
          "exact_overlap": int(exact), "group_overlap": len(gl), "gen_dropped": drop, "classes_in_test": len(set(y[sp == 1])),
          "per_stage": {n: {"train": int(((s == k) & (sp == 0)).sum()), "test": int(((s == k) & (sp == 1)).sum())} for k, n in enumerate(stages)},
          "test_by_source": Counter(q for q, k in zip(src, sp) if k == 1), "train_by_source": Counter(q for q, k in zip(src, sp) if k == 0)}
    np.savez_compressed(OUT / "upload/data.npz", x=x, y=y, stage=s, split=sp)
    te = sp == 1
    np.savez_compressed(OUT / "test_meta.npz", source=np.array([q for q, k in zip(src, sp) if k == 1]), y=y[te], stage=s[te], old_test=oldt[te])
    (OUT / "upload/labels.json").write_text(json.dumps(lab, ensure_ascii=False), encoding="utf-8")
    (OUT / "build_stats.json").write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
    log(json.dumps(st, ensure_ascii=False)); assert exact == 0 and not gl


if __name__ == "__main__":
    main()
