import base64
import io
import json
import math
import mimetypes
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
from rapidocr_onnxruntime import RapidOCR

from download_evobc import DEFAULT_DIR, download_direct_url, download_from_hf, extract_links, fetch_readme
from evobc_viewer import STAGES, build_index
from train import monitor as train_monitor
from train import recognizer

HOST = "127.0.0.1"
PORT = 8765
CURSIVE_DIR = Path(r"E:\Hanjaproject\CURSIVE")

CURSIVE_PRESETS = [
    {
        "name": "HCSU (Tongji209/HCSU) — 5대 서체·초서 대규모 데이터셋",
        "target": "https://huggingface.co/datasets/Tongji209/HCSU",
    },
    {
        "name": "UniCalli (TSXu/UniCalli_dataset) — 글자별 라벨·초서 포함",
        "target": "https://huggingface.co/datasets/TSXu/UniCalli_dataset",
    },
    {
        "name": "CursiveChineseCalligraphyDataset — 초서 특화 GitHub",
        "target": "https://github.com/nccuviplab/CursiveChineseCalligraphyDataset/archive/refs/heads/master.zip",
    },
]

STATE_LOCK = threading.Lock()
STATE = {
    "running": False,
    "message": "대기 중",
    "progress": "",
    "logs": [],
    "data_dir": str(DEFAULT_DIR),
    "cursive_dir": str(CURSIVE_DIR),
}
INDEX_CACHE: dict[str, dict[str, list[Path]]] = {}
STATS_CACHE: dict[str, object] = {}
DATASETS_CACHE: list[dict[str, object]] = []
TEMPLATE_CHARS: list[str] = []
TEMPLATE_MATRIX: np.ndarray | None = None
OCR_ENGINE: RapidOCR | None = None


def get_ocr_engine() -> RapidOCR:
    global OCR_ENGINE
    if OCR_ENGINE is None:
        OCR_ENGINE = RapidOCR()
    return OCR_ENGINE


def extract_5ch_feature_from_gray(gray_32: np.ndarray) -> np.ndarray | None:
    """32x32 이진/그레이 글자 이미지에서 5채널(전체+가로+세로+대각2) 16x16 특징 벡터 추출"""
    if gray_32.max() < 10:
        return None
    f = gray_32.astype(np.float32) / 255.0
    gx = cv2.Sobel(f, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(f, cv2.CV_32F, 0, 1, ksize=3)
    # 가로획 -> |gy|, 세로획 -> |gx|, '/' 획 -> |gx+gy|, '\' 획 -> |gx-gy|
    ch_h = np.abs(gy)
    ch_v = np.abs(gx)
    ch_d1 = np.abs(gx + gy) * 0.707
    ch_d2 = np.abs(gx - gy) * 0.707

    channels = []
    for idx, ch in enumerate((f, ch_h, ch_v, ch_d1, ch_d2)):
        blur = cv2.GaussianBlur(ch, (5, 5), 1.0 if idx == 0 else 1.2)
        small = cv2.resize(blur, (16, 16), interpolation=cv2.INTER_AREA).reshape(-1)
        weight = 1.2 if idx == 0 else 1.0
        channels.append(small * weight)
    vec = np.concatenate(channels)
    norm = float(np.linalg.norm(vec))
    if norm < 1e-6:
        return None
    return vec / norm


def normalize_to_32(gray: np.ndarray) -> np.ndarray | None:
    h, w = gray.shape
    if h == 0 or w == 0:
        return None
    border = np.concatenate([gray[0, :], gray[-1, :], gray[:, 0], gray[:, -1]])
    if float(border.mean()) > 127.0:
        gray = 255 - gray
    _, thresh = cv2.threshold(gray, 70, 255, cv2.THRESH_BINARY)
    ys, xs = np.where(thresh > 0)
    if len(xs) == 0:
        return None
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    crop = gray[y0:y1, x0:x1]
    ch, cw = crop.shape
    side = max(ch, cw)
    sq = np.zeros((side, side), dtype=np.uint8)
    y_off = (side - ch) // 2
    x_off = (side - cw) // 2
    sq[y_off:y_off + ch, x_off:x_off + cw] = crop
    return cv2.resize(sq, (32, 32), interpolation=cv2.INTER_AREA)


def build_template_cache(chars: list[str]) -> tuple[list[str], np.ndarray | None]:
    font_path = None
    for candidate in (
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\malgunbd.ttf",
        r"C:\Windows\Fonts\simsun.ttc",
    ):
        if Path(candidate).exists():
            font_path = candidate
            break
    if not font_path:
        return [], None
    font = ImageFont.truetype(font_path, 38)
    valid_chars: list[str] = []
    vecs: list[np.ndarray] = []
    for ch in chars:
        img = Image.new("L", (52, 52), 0)
        draw = ImageDraw.Draw(img)
        draw.text((6, 4), ch, fill=255, font=font)
        sq = normalize_to_32(np.array(img))
        if sq is None:
            continue
        vec = extract_5ch_feature_from_gray(sq)
        if vec is not None:
            valid_chars.append(ch)
            vecs.append(vec)
    if not vecs:
        return [], None
    return valid_chars, np.vstack(vecs)


def match_strokes_to_chars(strokes: list[list[list[float]]], top_k: int = 12) -> list[dict[str, object]]:
    """손글씨용: 학습한 CNN이 있으면 그것으로, 없으면 예전 방향 채널 형상 매칭"""
    if recognizer.available():
        matches, _ = recognizer.from_strokes(strokes, top_k=top_k)
        return matches
    pts = [p for st in strokes for p in st if len(p) >= 2]
    if not pts or TEMPLATE_MATRIX is None or not TEMPLATE_CHARS:
        return []
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    side = max(max_x - min_x, max_y - min_y, 20.0)
    cx = (min_x + max_x) / 2.0
    cy = (min_y + max_y) / 2.0

    def to_32(p: list[float]) -> tuple[int, int]:
        nx = int(round((p[0] - cx) / side * 26.0 + 15.5))
        ny = int(round((p[1] - cy) / side * 26.0 + 15.5))
        return max(0, min(31, nx)), max(0, min(31, ny))

    ch_full = np.zeros((32, 32), dtype=np.float32)
    ch_h = np.zeros((32, 32), dtype=np.float32)
    ch_v = np.zeros((32, 32), dtype=np.float32)
    ch_d1 = np.zeros((32, 32), dtype=np.float32)  # /
    ch_d2 = np.zeros((32, 32), dtype=np.float32)  # \

    for st in strokes:
        if len(st) == 1:
            p0 = to_32(st[0])
            cv2.circle(ch_full, p0, 1, 1.0, -1)
            continue
        for i in range(len(st) - 1):
            p1 = to_32(st[i])
            p2 = to_32(st[i + 1])
            dx = st[i + 1][0] - st[i][0]
            dy = st[i + 1][1] - st[i][1]
            length = math.hypot(dx, dy)
            cv2.line(ch_full, p1, p2, 1.0, 2)
            if length < 1e-3:
                continue
            ang = abs(math.degrees(math.atan2(dy, dx)))
            # 방향 채널에 가중치 분배
            if ang <= 22.5 or ang >= 157.5:
                cv2.line(ch_h, p1, p2, 1.0, 2)
            elif 67.5 <= ang <= 112.5:
                cv2.line(ch_v, p1, p2, 1.0, 2)
            else:
                # 화면 좌표계(y 아래로 증가): dx*dy < 0 이면 '/', dx*dy > 0 이면 '\'
                if dx * dy < 0:
                    cv2.line(ch_d1, p1, p2, 1.0, 2)
                else:
                    cv2.line(ch_d2, p1, p2, 1.0, 2)

    channels = []
    for idx, ch in enumerate((ch_full, ch_h, ch_v, ch_d1, ch_d2)):
        blur = cv2.GaussianBlur(ch, (5, 5), 1.0 if idx == 0 else 1.2)
        small = cv2.resize(blur, (16, 16), interpolation=cv2.INTER_AREA).reshape(-1)
        weight = 1.2 if idx == 0 else 1.0
        channels.append(small * weight)
    q_vec = np.concatenate(channels)
    norm = float(np.linalg.norm(q_vec))
    if norm < 1e-6:
        return []
    q_vec = q_vec / norm

    sims = TEMPLATE_MATRIX @ q_vec
    top_idx = np.argsort(sims)[::-1][:top_k]
    return [
        {"char": TEMPLATE_CHARS[i], "score": round(float(sims[i]) * 100, 1), "source": "획인식"}
        for i in top_idx
    ]


def match_photo_to_chars(img: Image.Image, top_k: int = 12) -> list[dict[str, object]]:
    """사진 업로드용: 학습한 CNN + RapidOCR(인쇄체 여러 글자용). 모델이 없으면 예전 형상 매칭"""
    if recognizer.available():
        return match_photo_ai(img, top_k)[0]
    rgb = np.array(img.convert("RGB"))
    results: list[dict[str, object]] = []
    seen: set[str] = set()

    try:
        ocr = get_ocr_engine()
        for candidate_img in (rgb, 255 - rgb):
            ocr_out, _ = ocr(candidate_img)
            if not ocr_out:
                continue
            for item in ocr_out:
                text = str(item[1]) if len(item) > 1 else ""
                conf = float(item[2]) if len(item) > 2 else 0.9
                for ch in text:
                    if "\u4e00" <= ch <= "\u9fff" and ch not in seen:
                        seen.add(ch)
                        results.append({
                            "char": ch,
                            "score": round(conf * 100, 1),
                            "source": "OCR",
                        })
            if results:
                break
    except Exception:
        pass

    # 형상 기반 후보로 보충 (특히 단일 고대 자형/탁본 사진일 때 유용)
    if TEMPLATE_MATRIX is not None and TEMPLATE_CHARS:
        sq = normalize_to_32(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY))
        if sq is not None:
            q_vec = extract_5ch_feature_from_gray(sq)
            if q_vec is not None:
                sims = TEMPLATE_MATRIX @ q_vec
                top_idx = np.argsort(sims)[::-1][:top_k]
                for i in top_idx:
                    ch = TEMPLATE_CHARS[i]
                    if ch not in seen:
                        seen.add(ch)
                        results.append({
                            "char": ch,
                            "score": round(float(sims[i]) * 100, 1),
                            "source": "형상",
                        })
    return results[:top_k]


def match_photo_ai(img: Image.Image, top_k: int = 12) -> tuple[list[dict[str, object]], dict | None]:
    rgb = np.array(img.convert("RGB"))
    ai, script = recognizer.from_image(rgb, top_k=top_k)
    ocr_items: list[dict[str, object]] = []
    try:
        ocr_out, _ = get_ocr_engine()(rgb)
        for item in ocr_out or []:
            text = str(item[1]) if len(item) > 1 else ""
            conf = float(item[2]) if len(item) > 2 else 0.9
            for ch in text:
                if "\u4e00" <= ch <= "\u9fff" and all(o["char"] != ch for o in ocr_items):
                    ocr_items.append({"char": ch, "score": round(conf * 100, 1), "source": "OCR"})
    except Exception:
        pass
    # 인쇄체 글자가 여러 개 또렷하게 읽히면 OCR을 앞에, 아니면 AI(옛 자형·손글씨) 결과를 앞에
    multi = len(ocr_items) >= 2 or (len(ocr_items) == 1 and float(ocr_items[0]["score"]) >= 90 and (not ai or float(ai[0]["score"]) < 60))
    first, second = (ocr_items, ai) if multi else (ai, ocr_items)
    out: list[dict[str, object]] = []
    for m in first + second:
        if all(o["char"] != m["char"] for o in out):
            out.append(m)
    if multi:
        script = None
    return out[:top_k], script


def dir_size_gb(path: Path) -> float:
    if not path.exists():
        return 0.0
    total = 0
    for p in path.rglob("*"):
        if p.is_file():
            try:
                total += p.stat().st_size
            except OSError:
                pass
    return round(total / (1024 ** 3), 2)


def get_dataset_link_status() -> list[dict[str, object]]:
    datasets: list[dict[str, object]] = []

    # 1. EVOBC
    evobc_cn = (DEFAULT_DIR / "Data-CN").exists()
    evobc_en = (DEFAULT_DIR / "Data-EN").exists()
    evobc_zips = [p.name for p in DEFAULT_DIR.glob("*.zip")] if DEFAULT_DIR.exists() else []
    if evobc_cn or evobc_en:
        evobc_status = "확보 완료" if (evobc_cn and evobc_en) else "일부 확보 (압축 해제)"
        note = f"폴더: {', '.join(x for x, ok in [('Data-CN', evobc_cn), ('Data-EN', evobc_en)] if ok)}"
        if evobc_zips:
            note += f" / 압축파일: {', '.join(evobc_zips)}"
    elif evobc_zips:
        evobc_status = "압축파일만 확보"
        note = f"압축파일: {', '.join(evobc_zips)}"
    else:
        evobc_status = "미확보"
        note = "다운로드 전"
    datasets.append({
        "name": "EVOBC (갑골문~예서)",
        "url": "https://huggingface.co/datasets/HaisuGuan/EVOBC",
        "dir": str(DEFAULT_DIR),
        "status": evobc_status,
        "size_gb": dir_size_gb(DEFAULT_DIR),
        "note": note,
    })

    # 2. HCSU
    hcsu_extracted = (CURSIVE_DIR / "extracted").exists()
    hcsu_zips = (CURSIVE_DIR / "bei.zip").exists() or (CURSIVE_DIR / "tie.zip").exists()
    if hcsu_extracted:
        hcsu_status = "확보 완료"
        hcsu_note = "bei.zip / tie.zip 압축 해제됨 (wild.zip은 별도 암호 필요)"
    elif hcsu_zips:
        hcsu_status = "압축파일 확보"
        hcsu_note = "압축 해제 대기 중"
    else:
        hcsu_status = "미확보"
        hcsu_note = "다운로드 전"
    datasets.append({
        "name": "HCSU (초서 포함 5대 서체)",
        "url": "https://huggingface.co/datasets/Tongji209/HCSU",
        "dir": str(CURSIVE_DIR),
        "status": hcsu_status,
        "size_gb": dir_size_gb(CURSIVE_DIR),
        "note": hcsu_note,
    })

    # 3. UniCalli
    unicalli_ok = (CURSIVE_DIR / "calligraphy_styles.json").exists() or any(CURSIVE_DIR.glob("*UniCalli*")) if CURSIVE_DIR.exists() else False
    datasets.append({
        "name": "UniCalli (초서 포함)",
        "url": "https://huggingface.co/datasets/TSXu/UniCalli_dataset",
        "dir": str(CURSIVE_DIR),
        "status": "확보 완료" if unicalli_ok else "미확보",
        "size_gb": 0.0,
        "note": "제한 저장소 (접근 승인 및 HF 토큰 필요)" if not unicalli_ok else "다운로드 완료",
    })

    # 4. CursiveChineseCalligraphyDataset
    cccd_ok = (CURSIVE_DIR / "CursiveChineseCalligraphyDataset-master").exists() or (CURSIVE_DIR / "master.zip").exists() if CURSIVE_DIR.exists() else False
    datasets.append({
        "name": "CursiveChineseCalligraphyDataset",
        "url": "https://github.com/nccuviplab/CursiveChineseCalligraphyDataset/archive/refs/heads/master.zip",
        "dir": str(CURSIVE_DIR),
        "status": "확보 완료" if cccd_ok else "미확보",
        "size_gb": 0.0,
        "note": "다운로드 완료" if cccd_ok else "다운로드 전 (로그인 불필요)",
    })

    return datasets


def get_collection_stats() -> dict[str, object]:
    stage_stats = []
    total_images = 0
    for code, title, _ in STAGES:
        char_count = 0
        img_count = 0
        for stage_map in INDEX_CACHE.values():
            paths = stage_map.get(code, [])
            if paths:
                char_count += 1
                img_count += len(paths)
        total_images += img_count
        stage_stats.append({
            "code": code,
            "title": title,
            "chars": char_count,
            "images": img_count,
        })

    # 전체 단계가 가장 고르게 있는 대표 한자 샘플 추출 (최대 12자)
    ranked = sorted(
        INDEX_CACHE.items(),
        key=lambda kv: (len(kv[1]), sum(len(v) for v in kv[1].values())),
        reverse=True,
    )
    samples = [ch for ch, _ in ranked[:12]]
    return {
        "total_chars": len(INDEX_CACHE),
        "total_images": total_images,
        "stages": stage_stats,
        "samples": samples,
    }


def append_log(line: str) -> None:
    with STATE_LOCK:
        STATE["logs"].append(line)
        if len(STATE["logs"]) > 200:
            STATE["logs"] = STATE["logs"][-200:]
        STATE["message"] = line


def merge_indexes(base: dict[str, dict[str, list[Path]]], extra: dict[str, dict[str, list[Path]]]) -> dict[str, dict[str, list[Path]]]:
    for ch, stage_map in extra.items():
        dst = base.setdefault(ch, {})
        for st, paths in stage_map.items():
            lst = dst.setdefault(st, [])
            for p in paths:
                if p not in lst:
                    lst.append(p)
    return base


INDEX_CACHE_FILE = Path(__file__).resolve().parent / "models" / "index_cache.json"
INDEX_VERSION = 3  # 색인 규칙이 바뀌면 올림 -> 캐시 다시 만듦
VARIANTS_FILE = Path(__file__).resolve().parent / "train" / "variants.json"
try:
    VARIANTS = json.loads(VARIANTS_FILE.read_text(encoding="utf-8"))
except Exception:
    VARIANTS = {}


def dedupe_index(index: dict) -> int:
    """Data-CN\\EVOBC\\<글자> 폴더는 시대별 폴더와 같은 파일의 사본. 같은 파일명이 다른 곳에 있으면 사본을 뺌."""
    removed = 0
    for stage_map in index.values():
        for st, paths in stage_map.items():
            uni = [p for p in paths if "\\Data-CN\\EVOBC\\" in str(p)]
            if not uni:
                continue
            others = [p for p in paths if "\\Data-CN\\EVOBC\\" not in str(p)]
            norm = lambda q: Path(q).name.replace(" ", "_")  # 시대 폴더는 띄어쓰기, 통합 폴더는 밑줄
            names = {norm(p) for p in others}
            keep = [p for p in uni if norm(p) not in names]
            removed += len(uni) - len(keep)
            stage_map[st] = others + keep
    return removed
INDEXING = {"busy": True}


def _index_signature() -> dict[str, float]:
    """데이터 폴더와 바로 아래 항목들의 수정 시각. 바뀌면 색인을 다시 만듦."""
    sig: dict[str, float] = {"_version": INDEX_VERSION}
    for root in (DEFAULT_DIR, CURSIVE_DIR):
        if not root.exists():
            continue
        sig[str(root)] = root.stat().st_mtime
        for child in root.iterdir():
            try:
                sig[str(child)] = child.stat().st_mtime
            except OSError:
                pass
    return sig


def _load_index_cache(sig: dict[str, float]) -> dict[str, dict[str, list[Path]]] | None:
    try:
        data = json.loads(INDEX_CACHE_FILE.read_text(encoding="utf-8"))
        if data.get("signature") != sig:
            return None
        return {ch: {st: [Path(x) for x in ps] for st, ps in sm.items()} for ch, sm in data["index"].items()}
    except Exception:
        return None


def _save_index_cache(sig: dict[str, float], index: dict[str, dict[str, list[Path]]]) -> None:
    try:
        INDEX_CACHE_FILE.parent.mkdir(exist_ok=True)
        payload = {"signature": sig, "index": {ch: {st: [str(x) for x in ps] for st, ps in sm.items()} for ch, sm in index.items()}}
        tmp = INDEX_CACHE_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        tmp.replace(INDEX_CACHE_FILE)
    except Exception as exc:
        append_log(f"index cache save failed: {exc}")


def refresh_index(force: bool = True) -> int:
    """데이터 색인. force=False면 폴더가 안 바뀌었을 때 디스크 캐시(models/index_cache.json)를 바로 씀."""
    global INDEX_CACHE, STATS_CACHE, DATASETS_CACHE, TEMPLATE_CHARS, TEMPLATE_MATRIX
    INDEXING["busy"] = True
    sig = _index_signature()
    merged = None if force else _load_index_cache(sig)
    if merged is None:
        merged = build_index(DEFAULT_DIR)
        cursive_idx = build_index(CURSIVE_DIR)
        merge_indexes(merged, cursive_idx)
        dedupe_index(merged)
        _save_index_cache(sig, merged)
    # 조회에 필요한 색인부터 바로 쓸 수 있게 하고, 느린 통계(폴더 용량 등)는 그 뒤에 계산
    INDEX_CACHE = merged
    INDEXING["busy"] = False
    STATS_CACHE = get_collection_stats()
    DATASETS_CACHE = get_dataset_link_status()
    TEMPLATE_CHARS, TEMPLATE_MATRIX = build_template_cache(list(INDEX_CACHE.keys()))
    return len(INDEX_CACHE)


def monitor_download_progress(dest_dir: Path, label: str, stop_event: threading.Event) -> None:
    start = time.time()
    while not stop_event.is_set():
        elapsed = int(time.time() - start)
        total_bytes = 0
        file_count = 0
        if dest_dir.exists():
            for p in dest_dir.rglob("*"):
                if p.is_file():
                    file_count += 1
                    try:
                        total_bytes += p.stat().st_size
                    except OSError:
                        pass
        gb = total_bytes / (1024 ** 3)
        with STATE_LOCK:
            STATE["progress"] = f"[{label}] 진행 중... 경과 {elapsed}초 | 폴더 크기: {gb:.2f} GB | 파일: {file_count:,}개"
        stop_event.wait(2.0)


def run_download_job(target: str, dest_dir: Path, label: str, token: str = "") -> None:
    stop_event = threading.Event()
    mon = threading.Thread(target=monitor_download_progress, args=(dest_dir, label, stop_event), daemon=True)
    mon.start()
    try:
        dest_dir.mkdir(parents=True, exist_ok=True)
        append_log(f"[{label}] 다운로드 준비 중: {target} -> {dest_dir}")
        if target.startswith(("http://", "https://")):
            if "huggingface.co/datasets/" in target:
                repo_part = target.split("huggingface.co/datasets/", 1)[1].strip("/")
                parts = repo_part.split("/")
                if len(parts) >= 2:
                    repo_id = f"{parts[0]}/{parts[1]}"
                    append_log(f"[{label}] Hugging Face 다운로드 시작: {repo_id}")
                    download_from_hf(repo_id, dest_dir, token=token or None)
                else:
                    download_direct_url(target, dest_dir)
            else:
                append_log(f"[{label}] URL 직접 다운로드 시작: {target}")
                download_direct_url(target, dest_dir)
        else:
            append_log(f"[{label}] Hugging Face 다운로드 시작: {target}")
            download_from_hf(target, dest_dir, token=token or None)
        count = refresh_index()
        append_log(f"[{label}] 완료! 전체 색인된 한자 수: {count}자")
    except Exception as exc:
        append_log(f"[{label}] 오류 발생: {exc}")
    finally:
        stop_event.set()
        with STATE_LOCK:
            STATE["running"] = False
            STATE["progress"] = ""


HTML_PAGE = """<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Chinese Character Evolution Viewer</title>
  <script src="/i18n.js"></script>
  <style>
    :root {
      --bg: #0f1115;
      --card: #181b22;
      --border: #2a2f3a;
      --text: #e8ecf2;
      --muted: #9aa4b2;
      --accent: #4fc3f7;
      --accent-hover: #29b6f6;
      --cursive: #ffb74d;
      --cursive-hover: #ffa726;
      --ok: #66bb6a;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: "Malgun Gothic", "Apple SD Gothic Neo", sans-serif;
      background: var(--bg);
      color: var(--text);
      padding: 24px;
    }
    .container { max-width: 1440px; margin: 0 auto; }
    h1 { margin: 0 0 8px; font-size: 24px; color: var(--accent); }
    body[data-page="viewer"] .only-download, body[data-page="download"] .only-viewer { display: none !important; }
    .sub { color: var(--muted); font-size: 13px; margin-bottom: 18px; }
    .panel {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 18px;
      margin-bottom: 16px;
    }
    .section-title {
      font-size: 14px;
      font-weight: 700;
      margin-bottom: 10px;
      color: var(--text);
    }
    .row { display: flex; gap: 10px; flex-wrap: wrap; align-items: center; }
    input[type="text"], input[type="password"], select {
      background: #101318;
      border: 1px solid var(--border);
      color: var(--text);
      border-radius: 8px;
      padding: 10px 12px;
      font-size: 14px;
      outline: none;
    }
    input[type="text"]:focus, input[type="password"]:focus, select:focus { border-color: var(--accent); }
    .grow { flex: 1; min-width: 260px; }
    button {
      background: var(--accent);
      color: #081018;
      border: none;
      border-radius: 8px;
      padding: 10px 18px;
      font-size: 14px;
      font-weight: 700;
      cursor: pointer;
      transition: background 0.15s ease;
    }
    button:hover { background: var(--accent-hover); }
    button:disabled { opacity: 0.5; cursor: not-allowed; }
    .btn-cursive { background: var(--cursive); color: #181004; }
    .btn-cursive:hover { background: var(--cursive-hover); }
    .btn-secondary {
      background: #252a34;
      color: var(--text);
      font-weight: 600;
    }
    .btn-secondary:hover { background: #313846; }
    .pills { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 10px; }
    .pill {
      background: #101318;
      border: 1px solid var(--border);
      color: var(--accent);
      border-radius: 999px;
      padding: 6px 12px;
      font-size: 12px;
      cursor: pointer;
    }
    .pill.cursive { color: var(--cursive); }
    .pill:hover { border-color: var(--accent); }
    .pill.cursive:hover { border-color: var(--cursive); }
    .divider { border-top: 1px solid var(--border); margin: 16px 0; }
    .log-box {
      margin-top: 12px;
      background: #0b0d11;
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 10px 12px;
      font-family: Consolas, monospace;
      font-size: 12px;
      color: #cfd8e3;
      max-height: 140px;
      overflow-y: auto;
      white-space: pre-wrap;
    }
    .grid {
      display: grid;
      grid-template-columns: repeat(8, 1fr);
      gap: 10px;
      margin-top: 16px;
    }
    @media (max-width: 1150px) { .grid { grid-template-columns: repeat(4, 1fr); } }
    @media (max-width: 650px) { .grid { grid-template-columns: repeat(2, 1fr); } }
    .stage-card {
      background: #12151c;
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 12px;
      display: flex;
      flex-direction: column;
      align-items: center;
      min-height: 290px;
    }
    .stage-title { font-size: 13px; font-weight: 700; color: var(--accent); margin-bottom: 10px; }
    .stage-title.cursive { color: var(--cursive); }
    .img-wrap {
      flex: 1;
      width: 100%;
      display: flex;
      align-items: center;
      justify-content: center;
      color: var(--muted);
      font-size: 13px;
    }
    .img-wrap img {
      max-width: 100%;
      max-height: 190px;
      object-fit: contain;
    }
    .invert { filter: invert(1); }
    .nav {
      width: 100%;
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-top: 10px;
      font-size: 12px;
      color: var(--muted);
    }
    .nav button { padding: 4px 10px; font-size: 12px; }
    .thumbs { display: grid; grid-template-columns: repeat(4, 1fr); gap: 3px; width: 100%; margin-top: 8px; }
    .thumbs img { width: 100%; aspect-ratio: 1; object-fit: contain; background: #0b0d12; border: 1px solid var(--border); border-radius: 3px; cursor: pointer; }
    .thumbs img.on { border-color: var(--accent); box-shadow: 0 0 0 1px var(--accent); }
    .thumb-pages { width: 100%; display: flex; justify-content: space-between; align-items: center; margin-top: 4px; font-size: 11px; color: var(--muted); }
    .thumb-pages button { padding: 2px 8px; font-size: 11px; }
    .form-badge { position: absolute; top: 2px; right: 2px; font-size: 11px; background: rgba(79,195,247,.18); color: var(--accent); border: 1px solid var(--accent); border-radius: 8px; padding: 1px 6px; }
    .merged-note { margin-left: 10px; font-size: 12px; color: var(--accent); }
    .status-badge { font-size: 12px; color: var(--ok); margin-left: auto; }
    .stats-grid {
      display: grid;
      grid-template-columns: repeat(8, 1fr);
      gap: 8px;
      margin-top: 10px;
    }
    @media (max-width: 1150px) { .stats-grid { grid-template-columns: repeat(4, 1fr); } }
    @media (max-width: 650px) { .stats-grid { grid-template-columns: repeat(2, 1fr); } }
    .stat-box {
      background: #12151c;
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 10px;
      text-align: center;
    }
    .stat-box .label { font-size: 12px; color: var(--muted); margin-bottom: 4px; }
    .stat-box .val { font-size: 15px; font-weight: 700; color: var(--text); }
    .stat-box .subval { font-size: 11px; color: var(--accent); margin-top: 2px; }
    .ds-table {
      width: 100%;
      border-collapse: collapse;
      margin-top: 12px;
      font-size: 13px;
    }
    .ds-table th, .ds-table td {
      border-bottom: 1px solid var(--border);
      padding: 8px 10px;
      text-align: left;
    }
    .ds-table th { color: var(--muted); font-weight: 600; }
    .ds-table a { color: var(--accent); text-decoration: none; }
    .ds-table a:hover { text-decoration: underline; }
    .badge-ok { color: var(--ok); font-weight: 700; }
    .badge-warn { color: var(--cursive); font-weight: 700; }
    .badge-none { color: var(--muted); }
    .draw-box {
      margin-top: 14px;
      padding-top: 14px;
      border-top: 1px solid var(--border);
      display: flex;
      gap: 18px;
      flex-wrap: wrap;
      align-items: flex-start;
    }
    canvas#drawCanvas {
      background: #0b0d11;
      border: 1px solid var(--border);
      border-radius: 10px;
      cursor: crosshair;
      touch-action: none;
    }
    .upload-preview {
      width: 110px;
      height: 110px;
      object-fit: contain;
      background: #0b0d11;
      border: 1px solid var(--border);
      border-radius: 8px;
      display: none;
    }
  </style>
</head>
<body>
  <div class="container">
    <div id="navbar"></div>
    <h1 class="only-viewer" data-i18n="h1_viewer">한자 자형 변천 뷰어</h1>
    <h1 class="only-download" data-i18n="h1_download">데이터 다운로드 · 수집 현황</h1>
    <div class="sub only-viewer"><span data-stage-chain></span></div>
    <div class="sub only-download">
      EVOBC: <code id="dataDir">E:\\Hanjaproject\\EVOBC</code> · <span data-i18n="sub_cursive">초서/행서:</span> <code id="cursiveDir">E:\\Hanjaproject\\CURSIVE</code>
    </div>

    <div class="panel only-download">
      <div class="section-title" data-i18n="sec1">1) EVOBC (갑골문 ~ 예서) 다운로드</div>
      <div class="row">
        <input id="targetInput" class="grow" type="text" data-i18n-ph="ph_target" placeholder="EVOBC Hugging Face ID 또는 URL" />
        <button id="downloadBtn" onclick="startDownload('evobc')" data-i18n="btn_dl_evobc">EVOBC 다운로드</button>
        <button class="btn-secondary" onclick="loadReadmeLinks()" data-i18n="btn_refresh_links">GitHub 링크 새로고침</button>
      </div>
      <div id="linkPills" class="pills"></div>

      <div class="divider"></div>

      <div class="section-title" style="color:var(--cursive);" data-i18n="sec2">2) 초서체 (草書) 다운로드 — 링크 선택 후 버튼 클릭</div>
      <div class="row">
        <select id="cursiveSelect" onchange="onSelectCursive()" style="min-width:340px;">
          <option value="" data-i18n="opt_cursive_pick">-- 초서체 데이터셋 링크 선택 --</option>
        </select>
        <input id="cursiveInput" class="grow" type="text" data-i18n-ph="ph_cursive" placeholder="선택한 링크가 자동 입력됩니다 (직접 URL/ID 입력도 가능)" />
        <button id="cursiveDownloadBtn" class="btn-cursive" onclick="startDownload('cursive')" data-i18n="btn_dl_cursive">초서체 다운로드</button>
      </div>
      <div id="cursivePills" class="pills"></div>

      <div class="row" style="margin-top:12px;">
        <input id="hfTokenInput" class="grow" type="password" data-i18n-ph="ph_hf" placeholder="Hugging Face 토큰 (hf_... — 제한 저장소용, 선택 입력)" />
      </div>

      <div id="logBox" class="log-box" data-i18n="log_ready">준비 완료. 원하는 링크를 선택한 뒤 다운로드 버튼을 클릭하세요.</div>
    </div>

    <div class="panel only-download">
      <div class="row">
        <div class="section-title" style="margin:0;" data-i18n="stats_title">수집 데이터 현황</div>
        <span id="statsSummary" style="font-size:13px; color:var(--ok); margin-left:8px;" data-i18n="stats_loading">집계 중...</span>
        <button class="btn-secondary" style="margin-left:auto;" onclick="reindexData()" data-i18n="btn_reindex_stats">현황 새로고침 (폴더 스캔)</button>
      </div>
      <div id="statsGrid" class="stats-grid"></div>
      <div id="samplePills" class="pills"></div>
      <table class="ds-table">
        <thead>
          <tr>
            <th data-i18n="th_dataset">데이터셋</th>
            <th data-i18n="th_link">원본 링크</th>
            <th data-i18n="th_status">상태</th>
            <th data-i18n="th_size">용량</th>
            <th data-i18n="th_note">비고</th>
          </tr>
        </thead>
        <tbody id="datasetTableBody"></tbody>
      </table>
    </div>

    <div class="panel only-viewer">
      <div class="row">
        <input id="charInput" type="text" maxlength="2" style="width:90px; text-align:center; font-size:20px; font-weight:700;" placeholder="日" onkeydown="if(event.key==='Enter') searchChar()" />
        <button onclick="searchChar()" data-i18n="btn_search">자형 조회</button>
        <label style="font-size:13px; color:var(--muted); display:flex; align-items:center; gap:6px; cursor:pointer;">
          <input id="invertCheck" type="checkbox" checked onchange="renderGrid()" /> <span data-i18n="invert">흑백 반전 (다크모드용)</span>
        </label>
                <button class="btn-secondary" onclick="toggleDrawPanel()" data-i18n="btn_draw">손글씨 · 사진으로 찾기</button>
        <span id="indexBadge" class="status-badge">색인된 글자: 0자</span>
      </div>
      <div id="drawPanel" class="draw-box">
        <div>
          <div style="font-size:13px; color:var(--muted); margin-bottom:6px;" data-i18n="draw_hint">마우스 · 터치모니터로 한자 쓰기</div>
          <canvas id="drawCanvas" width="210" height="210"></canvas>
          <div class="row" style="margin-top:8px;">
            <button onclick="recognizeCanvas()" data-i18n="btn_recog">인식해서 조회</button>
            <button class="btn-secondary" onclick="undoCanvas()" data-i18n="btn_undo">되돌리기</button>
            <button class="btn-secondary" onclick="clearCanvas()" data-i18n="btn_clear">지우기</button>
          </div>
        </div>
        <div style="flex:1; min-width:260px;">
          <div style="font-size:13px; color:var(--muted); margin-bottom:6px;" data-i18n="photo_hint">또는 한자/탁본 사진 업로드</div>
          <div class="row">
            <input id="photoInput" type="file" accept="image/*" onchange="recognizePhoto(event)" style="position:absolute; width:1px; height:1px; opacity:0; overflow:hidden;" />
            <label for="photoInput" class="btn-secondary" data-i18n="file_choose" style="cursor:pointer; padding:8px 12px; border-radius:8px; font-size:13px; display:inline-block;">파일 선택</label>
            <span id="photoName" data-i18n="file_none" style="font-size:13px; color:var(--muted);">선택된 파일 없음</span>
          </div>
          <img id="photoPreview" class="upload-preview" style="margin-top:10px;" />
          <div id="matchResultBox" class="pills" style="margin-top:12px;">
            <span style="font-size:12px; color:var(--muted);" data-i18n="match_hint">글자를 쓰거나 사진을 올리면 학습한 모델이 후보를 고르고, 1순위 글자의 갑골문→초서 변천을 바로 보여줘요.</span>
          </div>
        </div>
      </div>
      <div id="timelineHead" style="margin-top:16px; font-size:14px; color:var(--muted);"></div>
      <div id="stageGrid" class="grid"></div>
    </div>
  </div>

  <script>
    const STAGES = [
      ["OBC"], ["BI"], ["SAC"], ["WSC"], ["SS"], ["CS"], ["RUNNING"], ["CURSIVE"],
    ];
    let currentData = {};
    let stageIndices = { OBC: 0, BI: 0, SAC: 0, WSC: 0, SS: 0, CS: 0, RUNNING: 0, CURSIVE: 0 };

    async function loadReadmeLinks() {
      const pills = document.getElementById("linkPills");
      pills.innerHTML = "<span style='color:var(--muted);font-size:12px;'>" + t("links_loading") + "</span>";
      try {
        const res = await fetch("/api/links");
        const data = await res.json();
        pills.innerHTML = "";
        const all = [
          ...(data.links.huggingface || []).map(u => ({ label: "HF: " + u.replace("https://huggingface.co/", ""), url: u })),
          ...(data.links.archive || []).map(u => ({ label: "ZIP/TAR: " + u.split("/").pop(), url: u })),
          ...(data.links.gdrive || []).map(u => ({ label: t("gdrive_link"), url: u })),
        ];
        if (all.length === 0) {
          pills.innerHTML = "<span style='color:var(--muted);font-size:12px;'>" + t("links_none") + "</span>";
        } else {
          all.forEach((item, idx) => {
            const el = document.createElement("span");
            el.className = "pill";
            el.textContent = item.label;
            el.onclick = () => { document.getElementById("targetInput").value = item.url; };
            pills.appendChild(el);
            if (idx === 0 && !document.getElementById("targetInput").value) {
              document.getElementById("targetInput").value = item.url;
            }
          });
        }

        const sel = document.getElementById("cursiveSelect");
        const cpills = document.getElementById("cursivePills");
        sel.innerHTML = "<option value='' data-i18n='opt_cursive_pick'>" + t("opt_cursive_pick") + "</option>";
        cpills.innerHTML = "";
        (data.cursive_presets || []).forEach((item, idx) => {
          const opt = document.createElement("option");
          opt.value = item.target;
          opt.textContent = trServer(item.name);
          sel.appendChild(opt);

          const p = document.createElement("span");
          p.className = "pill cursive";
          p.textContent = trServer(item.name);
          p.onclick = () => {
            sel.value = item.target;
            document.getElementById("cursiveInput").value = item.target;
          };
          cpills.appendChild(p);
          if (idx === 0 && !document.getElementById("cursiveInput").value) {
            sel.value = item.target;
            document.getElementById("cursiveInput").value = item.target;
          }
        });
      } catch (e) {
        pills.innerHTML = "<span style='color:#ef5350;font-size:12px;'>" + t("links_fail") + "</span>";
      }
    }

    function onSelectCursive() {
      const val = document.getElementById("cursiveSelect").value;
      if (val) document.getElementById("cursiveInput").value = val;
    }

    async function startDownload(kind) {
      const target = kind === "cursive"
        ? document.getElementById("cursiveInput").value.trim()
        : document.getElementById("targetInput").value.trim();
      const token = document.getElementById("hfTokenInput").value.trim();
      if (!target) {
        alert(t("alert_target"));
        return;
      }
      document.getElementById("downloadBtn").disabled = true;
      document.getElementById("cursiveDownloadBtn").disabled = true;
      await fetch("/api/download", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ target, kind, token }),
      });
      pollStatus();
    }

    async function pollStatus() {
      try {
        const res = await fetch("/api/status");
        const st = await res.json();
        document.getElementById("dataDir").textContent = st.data_dir;
        document.getElementById("cursiveDir").textContent = st.cursive_dir;
        document.getElementById("indexBadge").textContent = st.indexing ? t("indexing_short") : t("index_badge", { n: fmtNum(st.indexed_chars) });
        if (st.indexing) setTimeout(pollStatus, 3000);
        document.getElementById("downloadBtn").disabled = st.running;
        document.getElementById("cursiveDownloadBtn").disabled = st.running;
        if (st.stats) {
          document.getElementById("statsSummary").textContent =
            t("stats_summary", { c: fmtNum(st.stats.total_chars), i: fmtNum(st.stats.total_images) });
          const sg = document.getElementById("statsGrid");
          sg.innerHTML = "";
          (st.stats.stages || []).forEach(s => {
            const box = document.createElement("div");
            box.className = "stat-box";
            box.innerHTML = `
              <div class="label">${stageName(s.code)} (${s.code})</div>
              <div class="val">${t("n_chars", { n: fmtNum(s.chars) })}</div>
              <div class="subval">${t("n_imgs", { n: fmtNum(s.images) })}</div>
            `;
            sg.appendChild(box);
          });
          const sp = document.getElementById("samplePills");
          sp.innerHTML = "<span style='font-size:12px; color:var(--muted); align-self:center;'>" + t("samples_label") + "</span>";
          (st.stats.samples || []).forEach(ch => {
            const el = document.createElement("span");
            el.className = "pill";
            el.textContent = ch;
            el.onclick = () => {
              document.getElementById("charInput").value = ch;
              searchChar();
            };
            sp.appendChild(el);
          });
        }
        if (st.datasets) {
          const tbody = document.getElementById("datasetTableBody");
          tbody.innerHTML = "";
          st.datasets.forEach(ds => {
            const cls = ds.status.includes("완료") ? "badge-ok" : (ds.status === "미확보" ? "badge-none" : "badge-warn");
            const tr = document.createElement("tr");
            tr.innerHTML = `
              <td><strong>${trServer(ds.name)}</strong></td>
              <td><a href="${ds.url}" target="_blank" rel="noopener noreferrer">${ds.url}</a></td>
              <td class="${cls}">${trServer(ds.status)}</td>
              <td>${ds.size_gb ? ds.size_gb + " GB" : "-"}</td>
              <td style="color:var(--muted);">${trServer(ds.note)}</td>
            `;
            tbody.appendChild(tr);
          });
        }
        if ((st.logs && st.logs.length) || st.progress) {
          const box = document.getElementById("logBox");
          const lines = [...(st.logs || [])];
          if (st.running && st.progress) lines.push(st.progress);
          box.textContent = trServer(lines.join("\\n"));
          box.scrollTop = box.scrollHeight;
        }
        if (st.running) {
          setTimeout(pollStatus, 1000);
        }
      } catch (e) {
        setTimeout(pollStatus, 2000);
      }
    }

    async function reindexData() {
      await fetch("/api/reindex", { method: "POST" });
      pollStatus();
    }

    async function searchChar() {
      const raw = document.getElementById("charInput").value.trim();
      if (!raw) return;
      const ch = raw[0];
      document.getElementById("charInput").value = ch;
      const res = await fetch("/api/char?c=" + encodeURIComponent(ch));
      currentData = await res.json();
      stageIndices = { OBC: 0, BI: 0, SAC: 0, WSC: 0, SS: 0, CS: 0, RUNNING: 0, CURSIVE: 0 };
      renderGrid();
      // 서버가 아직 데이터 색인 중이면 잠시 뒤 같은 글자를 다시 조회
      clearTimeout(window.__retryChar);
      if (currentData.indexing) window.__retryChar = setTimeout(() => {
        if (document.getElementById("charInput").value === ch) searchChar();
      }, 3000);
      document.getElementById("timelineHead").scrollIntoView({ behavior: "smooth", block: "start" });
    }

    function stepStage(code, delta) {
      const list = (currentData.stages && currentData.stages[code]) || [];
      if (!list.length) return;
      stageIndices[code] = (stageIndices[code] + delta + list.length) % list.length;
      renderGrid();
    }

    const THUMBS = 12;
    function pageStage(code, delta) {
      const list = (currentData.stages && currentData.stages[code]) || [];
      if (!list.length) return;
      const pages = Math.ceil(list.length / THUMBS);
      const cur = Math.floor(stageIndices[code] / THUMBS);
      stageIndices[code] = (((cur + delta) % pages + pages) % pages) * THUMBS;
      renderGrid();
    }

    function renderGrid() {
      const grid = document.getElementById("stageGrid");
      const head = document.getElementById("timelineHead");
      const invert = document.getElementById("invertCheck").checked;
      grid.innerHTML = "";
      if (currentData.char && currentData.indexing) {
        head.innerHTML = `<b style="font-size:26px; color:var(--text);">${currentData.char}</b>
          <span style="margin-left:10px; color:var(--warn, #ffb74d);">${t("indexing_wait")}</span>`;
      } else if (currentData.char) {
        const have = STAGES.filter(([c]) => ((currentData.stages || {})[c] || []).length).length;
        head.innerHTML = `<b style="font-size:26px; color:var(--text);">${currentData.char}</b>
          <span>${t("timeline_of")} · ${stageChain()}</span>
          <span style="margin-left:10px; color:var(--ok);">${t("stages_have", { n: have })}</span>
          ${(currentData.variants || []).length > 1 ? `<span class="merged-note">${t("merged_with", { list: currentData.variants.join(" + ") })}</span>` : ""}`;
      } else {
        head.textContent = "";
      }
      STAGES.forEach(([code], si) => {
        const title = `${stageName(code)} (${code})`;
        const list = (currentData.stages && currentData.stages[code]) || [];
        const idx = list.length ? (stageIndices[code] % list.length) : 0;
        const card = document.createElement("div");
        card.className = "stage-card";
        if (!list.length) card.style.opacity = "0.45";
        if (currentData.indexing) card.style.opacity = "0.6";

        const header = document.createElement("div");
        header.className = code === "CURSIVE" ? "stage-title cursive" : "stage-title";
        header.textContent = `${si + 1}. ${title}`;
        card.appendChild(header);

        const wrap = document.createElement("div");
        wrap.className = "img-wrap";
        const forms = (currentData.forms && currentData.forms[code]) || [];
        if (list.length) {
          const img = document.createElement("img");
          img.src = "/api/image?path=" + encodeURIComponent(list[idx]);
          if (invert) img.className = "invert";
          wrap.style.position = "relative";
          wrap.appendChild(img);
          if (forms[idx] && forms[idx] !== currentData.char) {
            const b = document.createElement("span");
            b.className = "form-badge";
            b.textContent = t("variant_badge", { c: forms[idx] });
            wrap.appendChild(b);
          }
        } else if (currentData.indexing) {
          wrap.innerHTML = "<div style='text-align:center; line-height:1.6;'>" + t("indexing_short") + "</div>";
        } else {
          wrap.innerHTML = "<div style='text-align:center; line-height:1.6;'>" + t("no_data") + "<br><span style='font-size:11px;'>" + t("no_data_sub") + "</span></div>";
        }
        card.appendChild(wrap);

        const nav = document.createElement("div");
        nav.className = "nav";
        nav.innerHTML = `
          <button class="btn-secondary" onclick="stepStage('${code}', -1)">◀</button>
          <span>${list.length ? (idx + 1) + " / " + list.length : "0 / 0"}</span>
          <button class="btn-secondary" onclick="stepStage('${code}', 1)">▶</button>
        `;
        card.appendChild(nav);
        if (list.length > 1) {
          // 썸네일 갤러리: 지금 보는 그림이 들어 있는 12장 묶음을 한 번에 보여줌
          const strip = document.createElement("div");
          strip.className = "thumbs";
          const start = Math.floor(idx / THUMBS) * THUMBS;
          for (let k = start; k < Math.min(list.length, start + THUMBS); k++) {
            const ti = document.createElement("img");
            ti.loading = "lazy";
            ti.src = "/api/image?path=" + encodeURIComponent(list[k]);
            ti.className = (k === idx ? "on " : "") + (invert ? "invert" : "");
            ti.title = (k + 1) + (forms[k] && forms[k] !== currentData.char ? " · " + forms[k] : "");
            ti.onclick = () => { stageIndices[code] = k; renderGrid(); };
            strip.appendChild(ti);
          }
          card.appendChild(strip);
          if (list.length > THUMBS) {
            const pg = document.createElement("div");
            pg.className = "thumb-pages";
            const pages = Math.ceil(list.length / THUMBS), cur = Math.floor(idx / THUMBS);
            pg.innerHTML = `<button class="btn-secondary" onclick="pageStage('${code}', -1)">«</button>
              <span>${t("thumb_page", { a: cur + 1, b: pages })}</span>
              <button class="btn-secondary" onclick="pageStage('${code}', 1)">»</button>`;
            card.appendChild(pg);
          }
        }
        grid.appendChild(card);
      });
    }

    function toggleDrawPanel() {
      const p = document.getElementById("drawPanel");
      p.style.display = p.style.display === "none" ? "flex" : "none";
    }

    const canvas = document.getElementById("drawCanvas");
    const ctx = canvas.getContext("2d");
    let drawing = false;
    let strokes = [];
    let currentStroke = [];

    function redrawCanvas() {
      ctx.fillStyle = "#0b0d11";
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.strokeStyle = "#ffffff";
      ctx.lineWidth = 10;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      strokes.forEach(st => {
        if (!st.length) return;
        ctx.beginPath();
        ctx.moveTo(st[0][0], st[0][1]);
        for (let i = 1; i < st.length; i++) ctx.lineTo(st[i][0], st[i][1]);
        if (st.length === 1) ctx.lineTo(st[0][0] + 0.1, st[0][1]);
        ctx.stroke();
      });
    }
    redrawCanvas();

    function getPos(e) {
      const rect = canvas.getBoundingClientRect();
      return [
        (e.clientX - rect.left) * (canvas.width / rect.width),
        (e.clientY - rect.top) * (canvas.height / rect.height),
      ];
    }

    canvas.addEventListener("pointerdown", e => {
      canvas.setPointerCapture(e.pointerId);
      drawing = true;
      currentStroke = [getPos(e)];
      strokes.push(currentStroke);
      redrawCanvas();
    });
    canvas.addEventListener("pointermove", e => {
      if (!drawing) return;
      currentStroke.push(getPos(e));
      redrawCanvas();
    });
    canvas.addEventListener("pointerup", () => { drawing = false; });
    canvas.addEventListener("pointercancel", () => { drawing = false; });

    function undoCanvas() { strokes.pop(); redrawCanvas(); }
    function clearCanvas() { strokes = []; redrawCanvas(); }

    function renderMatches(data) {
      lastMatchData = data;
      renderMatchBox(data);
      const matches = data.matches || [];
      if (!matches.length) return;
      // 1순위 후보의 갑골문 → 초서 변천을 바로 보여줌
      document.getElementById("charInput").value = matches[0].char;
      searchChar();
    }

    function renderMatchBox(data) {
      const matches = data.matches || [];
      const box = document.getElementById("matchResultBox");
      box.innerHTML = "";
      if (!matches.length) {
        box.innerHTML = "<span style='font-size:12px; color:var(--muted);'>" + t("no_match") + "</span>";
        return;
      }
      if (data.script) {
        const sc = document.createElement("div");
        sc.style.cssText = "width:100%; font-size:12px; color:var(--ok); margin-bottom:4px;";
        sc.textContent = t("script_est", { name: stageName(data.script.code), s: data.script.score });
        box.appendChild(sc);
      }
      const lab = document.createElement("span");
      lab.style.cssText = "font-size:12px; color:var(--muted); align-self:center;";
      lab.textContent = t("cand_click");
      box.appendChild(lab);
      matches.forEach((m, idx) => {
        const pill = document.createElement("span");
        pill.className = "pill";
        const tag = m.source ? `[${m.source}] ` : "";
        pill.textContent = `${idx + 1}. ${tag}${m.char} (${m.score}%)`;
        if (idx === 0) pill.style.borderColor = "var(--accent)";
        pill.onclick = () => {
          document.getElementById("charInput").value = m.char;
          searchChar();
        };
        box.appendChild(pill);
      });
    }

    async function recognizeCanvas() {
      const box = document.getElementById("matchResultBox");
      box.innerHTML = "<span style='font-size:12px; color:var(--muted);'>" + t("recog_hand") + "</span>";
      const res = await fetch("/api/match_strokes", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ strokes, width: canvas.width, height: canvas.height, image: canvas.toDataURL("image/png") }),
      });
      renderMatches(await res.json());
    }

    function recognizePhoto(event) {
      const file = event.target.files && event.target.files[0];
      const nameEl = document.getElementById("photoName");
      if (!file) { nameEl.dataset.i18n = "file_none"; nameEl.textContent = t("file_none"); return; }
      delete nameEl.dataset.i18n;
      nameEl.textContent = file.name;
      const reader = new FileReader();
      reader.onload = async () => {
        const prev = document.getElementById("photoPreview");
        prev.src = reader.result;
        prev.style.display = "block";
        const box = document.getElementById("matchResultBox");
        box.innerHTML = "<span style='font-size:12px; color:var(--muted);'>" + t("recog_photo") + "</span>";
        const res = await fetch("/api/match_photo", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ image: reader.result }),
        });
        renderMatches(await res.json());
      };
      reader.readAsDataURL(file);
    }

    let lastMatchData = null;
    const PAGE = document.body.dataset.page || "viewer";
    buildNav(PAGE, () => { renderGrid(); if (PAGE === "download") loadReadmeLinks(); pollStatus(); if (lastMatchData) renderMatchBox(lastMatchData); });
    applyI18n();
    renderGrid();
    if (PAGE === "download") loadReadmeLinks();
    pollStatus();
  </script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        return

    def _send_json(self, data: object, status: int = 200) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path in ("/", "/download"):
            page = "download" if parsed.path == "/download" else "viewer"
            body = HTML_PAGE.replace("<body>", f'<body data-page="{page}">', 1).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if parsed.path == "/train":
            body = train_monitor.PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if parsed.path == "/api/train_status":
            self._send_json(train_monitor.status_json())
            return

        if parsed.path == "/i18n.js":
            data = (Path(__file__).resolve().parent / "train" / "i18n.js").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.wfile.write(data)
            return

        if parsed.path == "/train/file":
            name = (urllib.parse.parse_qs(parsed.query).get("name") or [""])[0]
            fp = train_monitor.FILES.get(name)
            if not fp or not fp.exists():
                self.send_error(404)
                return
            data = fp.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return

        if parsed.path == "/api/links":
            readme_url, md = fetch_readme()
            links = extract_links(md) if md else {"huggingface": [], "gdrive": [], "baidu": [], "archive": []}
            self._send_json({"readme_url": readme_url, "links": links, "cursive_presets": CURSIVE_PRESETS})
            return

        if parsed.path == "/api/status":
            with STATE_LOCK:
                payload = {
                    "running": STATE["running"],
                    "message": STATE["message"],
                    "progress": STATE["progress"],
                    "logs": list(STATE["logs"]),
                    "data_dir": STATE["data_dir"],
                    "cursive_dir": STATE["cursive_dir"],
                    "indexed_chars": len(INDEX_CACHE),
                    "indexing": INDEXING["busy"],
                    "stats": STATS_CACHE,
                    "datasets": DATASETS_CACHE,
                }
            self._send_json(payload)
            return

        if parsed.path == "/api/char":
            qs = urllib.parse.parse_qs(parsed.query)
            ch = (qs.get("c") or [""])[0][:1]
            group = [ch] + [v for v in VARIANTS.get(ch, []) if v != ch]
            stages_out, forms_out = {}, {}
            for code, _, _ in STAGES:
                lst, frm = [], []
                for g in group:  # 찾은 글자 먼저, 그다음 간체/번체 짝
                    for p in INDEX_CACHE.get(g, {}).get(code, []):
                        lst.append(str(p)); frm.append(g)
                stages_out[code], forms_out[code] = lst, frm
            used = [g for g in group if any(g in f for f in forms_out.values())]
            self._send_json({"char": ch, "stages": stages_out, "forms": forms_out,
                             "variants": used, "indexing": INDEXING["busy"]})
            return

        if parsed.path == "/api/image":
            qs = urllib.parse.parse_qs(parsed.query)
            raw_path = (qs.get("path") or [""])[0]
            try:
                p = Path(raw_path).resolve()
                allowed = [DEFAULT_DIR.resolve(), CURSIVE_DIR.resolve()]
                if not p.is_file() or not any(root in p.parents for root in allowed):
                    self.send_error(403)
                    return
                ctype, _ = mimetypes.guess_type(str(p))
                data = p.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", ctype or "application/octet-stream")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            except Exception:
                self.send_error(404)
            return

        self.send_error(404)

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            body = json.loads(raw.decode("utf-8"))
        except Exception:
            body = {}

        if parsed.path == "/api/download":
            target = str(body.get("target") or "").strip()
            kind = str(body.get("kind") or "evobc").strip().lower()
            token = str(body.get("token") or "").strip()
            if not target:
                self._send_json({"ok": False, "error": "대상 URL 또는 Hugging Face ID가 비어 있습니다."}, 400)
                return
            dest_dir = CURSIVE_DIR if kind == "cursive" else DEFAULT_DIR
            label = "초서체" if kind == "cursive" else "EVOBC"
            with STATE_LOCK:
                if STATE["running"]:
                    self._send_json({"ok": False, "error": "이미 다운로드가 진행 중입니다."}, 409)
                    return
                STATE["running"] = True
                STATE["logs"] = []
            threading.Thread(target=run_download_job, args=(target, dest_dir, label, token), daemon=True).start()
            self._send_json({"ok": True})
            return

        if parsed.path == "/api/reindex":
            count = refresh_index()
            append_log(f"폴더 재스캔 완료: {count}자")
            self._send_json({"ok": True, "indexed_chars": count})
            return

        if parsed.path == "/api/match_strokes":
            strokes = body.get("strokes") or []
            try:
                script = None
                if recognizer.available():
                    matches, script = recognizer.from_strokes(strokes, top_k=12)
                else:
                    matches = match_strokes_to_chars(strokes, top_k=12)
                self._send_json({"ok": True, "matches": matches, "script": script})
            except Exception as exc:
                self._send_json({"ok": False, "error": str(exc), "matches": []}, 400)
            return

        if parsed.path == "/api/match_photo":
            raw_b64 = str(body.get("image") or "")
            if "," in raw_b64:
                raw_b64 = raw_b64.split(",", 1)[1]
            try:
                img_bytes = base64.b64decode(raw_b64)
                img = Image.open(io.BytesIO(img_bytes))
                script = None
                if recognizer.available():
                    matches, script = match_photo_ai(img, top_k=12)
                else:
                    matches = match_photo_to_chars(img, top_k=12)
                self._send_json({"ok": True, "matches": matches, "script": script})
            except Exception as exc:
                self._send_json({"ok": False, "error": str(exc), "matches": []}, 400)
            return

        self.send_error(404)


if __name__ == "__main__":
    CURSIVE_DIR.mkdir(parents=True, exist_ok=True)
    STATS_CACHE = {"total_chars": 0, "total_images": 0, "stages": [{"code": c, "title": t, "chars": 0, "images": 0} for c, t, _ in STAGES], "samples": []}
    DATASETS_CACHE = []

    def init_bg() -> None:
        append_log("초기 데이터 색인 및 손글씨 템플릿 생성 중...")
        count = refresh_index(force=False)
        append_log(f"준비 완료! 색인된 한자: {count}자")

    threading.Thread(target=init_bg, daemon=True).start()
    train_monitor.start()
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"EVOBC & 초서체 웹 프론트엔드 실행 중: http://{HOST}:{PORT}", flush=True)
    server.serve_forever()
