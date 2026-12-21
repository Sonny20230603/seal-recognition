"""manifest.json -> kaggle_upload/ (64x64 uint8 배열 샤드 + labels.json)."""
import json, random, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from preprocess import load_and_prep, prep_gray

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent / "kaggle_upload"
STAGES = ["OBC", "BI", "SAC", "WSC", "SS", "CS", "RUNNING", "CURSIVE", "FONT"]
CAP = 25          # (글자, 단계)당 최대 이미지 수
MIN_REAL = 3      # 실제 이미지가 이만큼은 있어야 클래스에 포함
FONTS = [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simsun.ttc", r"C:\Windows\Fonts\msyhl.ttc",
         r"C:\Windows\Fonts\batang.ttc", r"C:\Windows\Fonts\HMKMRHD.TTF"]


def work(item):
    path, ci, si, split = item
    try:
        a = load_and_prep(path)
    except Exception:
        a = None
    return (a, ci, si, split)


def render_fonts(chars):
    fonts = [ImageFont.truetype(f, 80) for f in FONTS if Path(f).exists()]
    out = []
    for ci, ch in enumerate(chars):
        for f in fonts:
            if f.getmask(ch).getbbox() is None:
                continue
            img = Image.new("L", (110, 110), 0)
            ImageDraw.Draw(img).text((10, 5), ch, fill=255, font=f)
            a = prep_gray(255 - np.array(img))
            if a is not None and a.max() > 50:
                out.append((a, ci))
    return out


def main():
    random.seed(0)
    man = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    chars = sorted(ch for ch, sm in man.items() if sum(len(v) for v in sm.values()) >= MIN_REAL)
    cidx = {c: i for i, c in enumerate(chars)}
    items = []
    for ch in chars:
        pool = []
        for st, paths in man[ch].items():
            ps = list(paths)
            random.shuffle(ps)
            pool += [(p, STAGES.index(st)) for p in ps[:CAP]]
        random.shuffle(pool)
        n_val = max(1, len(pool) // 10)
        for k, (p, si) in enumerate(pool):
            items.append((p, cidx[ch], si, 1 if k < n_val else 0))
    print("classes", len(chars), "items", len(items), flush=True)
    t = time.time()
    X, Y, S, SP = [], [], [], []
    with Pool(11) as pool:
        for k, (a, ci, si, sp) in enumerate(pool.imap_unordered(work, items, chunksize=64)):
            if a is not None:
                X.append(a); Y.append(ci); S.append(si); SP.append(sp)
            if k % 20000 == 0:
                print(k, round(time.time() - t), flush=True)
    for a, ci in render_fonts(chars):
        X.append(a); Y.append(ci); S.append(STAGES.index("FONT")); SP.append(0)
    OUT.mkdir(exist_ok=True)
    np.savez_compressed(OUT / "data.npz", x=np.stack(X), y=np.array(Y, np.int32),
                        stage=np.array(S, np.int8), split=np.array(SP, np.int8))
    (OUT / "labels.json").write_text(json.dumps({"chars": chars, "stages": STAGES, "size": 64}, ensure_ascii=False), encoding="utf-8")
    S, SP = np.array(S), np.array(SP)
    for i, st in enumerate(STAGES):
        print(st, "train", int(((S == i) & (SP == 0)).sum()), "val", int(((S == i) & (SP == 1)).sum()))
    print("done", len(X), round(time.time() - t))


if __name__ == "__main__":
    main()
