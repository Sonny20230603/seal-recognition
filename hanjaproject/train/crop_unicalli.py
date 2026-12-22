"""UniCalli 작품 사진(CURSIVE/images)을 data.csv의 글자 박스대로 잘라 글자별 이미지로 저장.
좌표는 0~1000으로 정규화돼 있음(가로=폭 기준, 세로=높이 기준). 해서(楷)는 8단계에 없으므로 뺌.
결과: CURSIVE/unicalli_crops/<running|cursive|clerical|seal>/<글자>/<쪽 이름>_<번호>.png"""
import ast, csv, sys
from pathlib import Path
import cv2, numpy as np

ROOT = Path(r"E:\Hanjaproject\CURSIVE")
OUT = ROOT / "unicalli_crops"
STYLE = {"行": "running", "草": "cursive", "隶": "clerical", "篆": "seal"}


def main():
    rows = list(csv.DictReader(open(ROOT / "data.csv", encoding="utf-8-sig")))
    n = skipped = 0
    for r in rows:
        st = STYLE.get(r["chirography"])
        src = ROOT / "images" / r["img_path"]
        if not st or not src.exists():
            continue
        im = cv2.imdecode(np.fromfile(str(src), np.uint8), cv2.IMREAD_GRAYSCALE)
        if im is None:
            continue
        H, W = im.shape
        page = r["img_path"].replace("/", "_").rsplit(".", 1)[0]
        for k, b in enumerate(ast.literal_eval(r["location"])):
            ch = b.get("c", "")
            if len(ch) != 1 or not ("\u3400" <= ch <= "\u9fff"):
                skipped += 1
                continue
            x0, y0, x1, y1 = b["p"]
            mx, my = (x1 - x0) * 0.03, (y1 - y0) * 0.03
            X0, X1 = int(max(0, (x0 - mx) * W / 1000)), int(min(W, (x1 + mx) * W / 1000))
            Y0, Y1 = int(max(0, (y0 - my) * H / 1000)), int(min(H, (y1 + my) * H / 1000))
            crop = im[Y0:Y1, X0:X1]
            if crop.shape[0] < 8 or crop.shape[1] < 8:
                skipped += 1
                continue
            d = OUT / st / ch
            d.mkdir(parents=True, exist_ok=True)
            ok, buf = cv2.imencode(".png", crop)
            if ok:
                buf.tofile(str(d / f"{page}_{k}.png"))
                n += 1
    print("crops", n, "skipped", skipped)


if __name__ == "__main__":
    main()
