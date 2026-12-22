import csv
import json
import tkinter as tk
from pathlib import Path
from tkinter import filedialog
from PIL import Image, ImageOps, ImageTk

DEFAULT_DATA_DIR = Path(r"E:\Hanjaproject\EVOBC")
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tif", ".tiff"}

STAGES = [
    ("OBC", "갑골문 (OBC)", ["obc", "oracle", "갑골", "甲骨", "jiagu"]),
    ("BI", "금문 (BI)", ["bi", "bronze", "금문", "金文", "jinwen"]),
    ("SAC", "춘추 (SAC)", ["sac", "spring", "춘추", "春秋", "chunqiu"]),
    ("WSC", "전국 (WSC)", ["wsc", "warring", "전국", "战国", "戰國", "zhanguo"]),
    ("SS", "소전 (SS)", ["ss", "seal", "소전", "小篆", "篆书", "篆書", "篆文", "-篆", "xiaozhuan"]),
    ("CS", "예서 (CS)", ["cs", "clerical", "예서", "隶书", "隸書", "-隶", "lishu"]),
    ("RUNNING", "행서 (行書)", ["running", "xingshu", "행서", "行书", "行書", "-行"]),
    ("CURSIVE", "초서 (草書)", ["cursive", "caoshu", "chaoshu", "초서", "草书", "草書", "-草"]),
]

BG_DARK = "#121212"
CARD_DARK = "#1E1E1E"
BORDER_DARK = "#2E2E2E"
TEXT_MAIN = "#E8E8E8"
TEXT_SUB = "#A0A0A0"
ACCENT = "#4FC3F7"


def is_cjk(ch: str) -> bool:
    """한 글자가 한자인지(기본 블록 + 확장 A + 확장 B 이후)."""
    if len(ch) != 1:
        return False
    o = ord(ch)
    return 0x4E00 <= o <= 0x9FFF or 0x3400 <= o <= 0x4DBF or 0x20000 <= o <= 0x3FFFF or 0xF900 <= o <= 0xFAFF


def detect_stage(text: str) -> str | None:
    lower = text.lower()
    tokens = set(
        lower.replace("\\", "/").replace("_", "/").replace("-", "/").split("/")
    )
    for code, _, aliases in STAGES:
        for alias in aliases:
            if alias in tokens or f"/{alias}/" in f"/{lower}/":
                return code
    for code, _, aliases in STAGES:
        for alias in aliases:
            if (len(alias) >= 4 or not alias.isascii()) and alias in lower:
                return code
    return None


def build_index(root_dir: Path) -> dict[str, dict[str, list[Path]]]:
    """
    데이터셋 루트에서 {글자: {단계코드: [이미지경로, ...]}} 인덱스를 생성합니다.
    1) JSON/CSV 메타데이터 파일 탐색
    2) 디렉터리/파일명 구조 탐색
    """
    index: dict[str, dict[str, list[Path]]] = {}
    if not root_dir.exists():
        return index

    def add_item(char: str, stage: str, img_path: Path) -> None:
        if not char or not stage or not img_path.exists():
            return
        char = char.strip()
        if len(char) != 1:
            return
        stage_map = index.setdefault(char, {})
        paths = stage_map.setdefault(stage, [])
        if img_path not in paths:
            paths.append(img_path)

    for meta_path in root_dir.rglob("*"):
        if not meta_path.is_file():
            continue
        suf = meta_path.suffix.lower()
        if suf == ".json":
            try:
                data = json.loads(meta_path.read_text(encoding="utf-8", errors="ignore"))
                rows = data if isinstance(data, list) else data.get("data", []) if isinstance(data, dict) else []
                if isinstance(data, dict) and not rows:
                    for k, v in data.items():
                        if len(str(k)) == 1 and isinstance(v, dict):
                            for sk, sv in v.items():
                                st = detect_stage(str(sk))
                                if st and isinstance(sv, list):
                                    for rel in sv:
                                        add_item(str(k), st, (meta_path.parent / str(rel)).resolve())
                for row in rows:
                    if not isinstance(row, dict):
                        continue
                    ch = row.get("char") or row.get("character") or row.get("label") or row.get("hanzi") or ""
                    st_raw = row.get("stage") or row.get("era") or row.get("period") or row.get("script") or ""
                    img_rel = row.get("path") or row.get("image") or row.get("img_path") or row.get("file") or ""
                    st = detect_stage(str(st_raw)) or detect_stage(str(img_rel))
                    if ch and st and img_rel:
                        p = Path(img_rel)
                        if not p.is_absolute():
                            p = (meta_path.parent / p).resolve()
                        add_item(str(ch), st, p)
            except Exception:
                pass
        elif suf == ".csv":
            try:
                with open(meta_path, "r", encoding="utf-8-sig", errors="ignore") as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        ch = row.get("char") or row.get("character") or row.get("label") or row.get("hanzi") or ""
                        st_raw = row.get("stage") or row.get("era") or row.get("period") or row.get("script") or ""
                        img_rel = row.get("path") or row.get("image") or row.get("img_path") or row.get("file") or ""
                        st = detect_stage(str(st_raw)) or detect_stage(str(img_rel))
                        if ch and st and img_rel:
                            p = Path(img_rel)
                            if not p.is_absolute():
                                p = (meta_path.parent / p).resolve()
                            add_item(str(ch), st, p)
            except Exception:
                pass

    for img_path in root_dir.rglob("*"):
        if not img_path.is_file() or img_path.suffix.lower() not in IMAGE_EXTS:
            continue
        rel_parts = img_path.relative_to(root_dir).parts
        rel_str = "/".join(rel_parts)
        st = detect_stage(rel_str)
        if not st:
            continue

        char_found = None
        for part in reversed(rel_parts[:-1]):
            if is_cjk(part):
                char_found = part
                break
        if not char_found:
            stem = img_path.stem
            if is_cjk(stem):
                char_found = stem
            else:
                for ch in stem:
                    if is_cjk(ch):
                        char_found = ch
                        break
        if char_found:
            add_item(char_found, st, img_path)

    return index


class EVOBCViewer(tk.Tk):
    def __init__(self, initial_dir: Path) -> None:
        super().__init__()
        self.title("EVOBC 한자 자형 변천 뷰어 (다크모드)")
        self.geometry("1280x560")
        self.configure(bg=BG_DARK)

        self.data_dir = initial_dir
        self.index: dict[str, dict[str, list[Path]]] = {}
        self.current_char = ""
        self.stage_indices = {code: 0 for code, _, _ in STAGES}
        self.photo_refs: dict[str, ImageTk.PhotoImage] = {}
        self.invert_var = tk.BooleanVar(value=True)

        self._build_ui()
        self._load_directory(self.data_dir)

    def _build_ui(self) -> None:
        top = tk.Frame(self, bg=BG_DARK, padx=16, pady=12)
        top.pack(fill="x")

        tk.Label(top, text="한자 입력:", bg=BG_DARK, fg=TEXT_MAIN, font=("Malgun Gothic", 12, "bold")).pack(side="left")
        self.entry = tk.Entry(
            top,
            width=6,
            bg=CARD_DARK,
            fg=ACCENT,
            insertbackground=ACCENT,
            relief="flat",
            font=("Malgun Gothic", 18, "bold"),
            justify="center",
        )
        self.entry.pack(side="left", padx=(8, 8))
        self.entry.bind("<Return>", lambda _e: self.search_char())

        tk.Button(
            top,
            text="조회",
            command=self.search_char,
            bg=ACCENT,
            fg="#000000",
            relief="flat",
            padx=14,
            pady=4,
            font=("Malgun Gothic", 10, "bold"),
        ).pack(side="left", padx=(0, 14))

        tk.Checkbutton(
            top,
            text="흑백 반전 (다크모드용)",
            variable=self.invert_var,
            command=self.refresh_cards,
            bg=BG_DARK,
            fg=TEXT_MAIN,
            selectcolor=CARD_DARK,
            activebackground=BG_DARK,
            activeforeground=TEXT_MAIN,
            font=("Malgun Gothic", 10),
        ).pack(side="left", padx=(0, 14))

        tk.Button(
            top,
            text="폴더 변경",
            command=self.choose_directory,
            bg=CARD_DARK,
            fg=TEXT_MAIN,
            relief="flat",
            padx=10,
            pady=4,
            font=("Malgun Gothic", 10),
        ).pack(side="right")

        self.status_label = tk.Label(
            self,
            text="데이터셋을 불러오는 중...",
            bg=BG_DARK,
            fg=TEXT_SUB,
            anchor="w",
            padx=16,
            font=("Malgun Gothic", 9),
        )
        self.status_label.pack(fill="x")

        grid_frame = tk.Frame(self, bg=BG_DARK, padx=12, pady=12)
        grid_frame.pack(fill="both", expand=True)

        self.cards: dict[str, dict[str, object]] = {}
        for col, (code, title, _) in enumerate(STAGES):
            grid_frame.columnconfigure(col, weight=1, uniform="stage")
            grid_frame.rowconfigure(0, weight=1)

            card = tk.Frame(grid_frame, bg=CARD_DARK, highlightbackground=BORDER_DARK, highlightthickness=1, padx=8, pady=10)
            card.grid(row=0, column=col, sticky="nsew", padx=5)

            tk.Label(card, text=title, bg=CARD_DARK, fg=ACCENT, font=("Malgun Gothic", 11, "bold")).pack(pady=(0, 8))

            img_label = tk.Label(card, text="없음", bg=CARD_DARK, fg=TEXT_SUB, font=("Malgun Gothic", 10))
            img_label.pack(expand=True, fill="both")

            nav = tk.Frame(card, bg=CARD_DARK)
            nav.pack(fill="x", pady=(8, 0))

            prev_btn = tk.Button(
                nav, text="◀", width=3, bg="#2A2A2A", fg=TEXT_MAIN, relief="flat",
                command=lambda c=code: self.step_image(c, -1)
            )
            prev_btn.pack(side="left")

            count_label = tk.Label(nav, text="0 / 0", bg=CARD_DARK, fg=TEXT_SUB, font=("Malgun Gothic", 9))
            count_label.pack(side="left", expand=True)

            next_btn = tk.Button(
                nav, text="▶", width=3, bg="#2A2A2A", fg=TEXT_MAIN, relief="flat",
                command=lambda c=code: self.step_image(c, 1)
            )
            next_btn.pack(side="right")

            self.cards[code] = {
                "img_label": img_label,
                "count_label": count_label,
            }

    def choose_directory(self) -> None:
        selected = filedialog.askdirectory(initialdir=str(self.data_dir if self.data_dir.exists() else Path.cwd()))
        if selected:
            self._load_directory(Path(selected))

    def _load_directory(self, path: Path) -> None:
        self.data_dir = path
        if not path.exists():
            self.index = {}
            self.status_label.config(text=f"폴더를 찾을 수 없습니다: {path} ('폴더 변경'으로 지정하세요)")
            return
        self.status_label.config(text=f"인덱싱 중: {path} ...")
        self.update_idletasks()
        self.index = build_index(path)
        self.status_label.config(text=f"로드 완료: {path} | 색인된 글자 수: {len(self.index)}자")
        if self.current_char:
            self.refresh_cards()

    def search_char(self) -> None:
        text = self.entry.get().strip()
        if not text:
            return
        if len(text) > 1:
            text = text[0]
            self.entry.delete(0, tk.END)
            self.entry.insert(0, text)
        self.current_char = text
        self.stage_indices = {code: 0 for code, _, _ in STAGES}
        self.refresh_cards()

    def step_image(self, code: str, delta: int) -> None:
        if not self.current_char:
            return
        paths = self.index.get(self.current_char, {}).get(code, [])
        if not paths:
            return
        self.stage_indices[code] = (self.stage_indices[code] + delta) % len(paths)
        self.refresh_cards()

    def refresh_cards(self) -> None:
        char_data = self.index.get(self.current_char, {})
        for code, _, _ in STAGES:
            img_label: tk.Label = self.cards[code]["img_label"]  # type: ignore
            count_label: tk.Label = self.cards[code]["count_label"]  # type: ignore
            paths = char_data.get(code, [])
            if not paths:
                self.photo_refs.pop(code, None)
                img_label.config(image="", text="자료 없음")
                count_label.config(text="0 / 0")
                continue

            idx = self.stage_indices[code] % len(paths)
            img_path = paths[idx]
            try:
                img = Image.open(img_path).convert("RGB")
                if self.invert_var.get():
                    img = ImageOps.invert(img)
                img.thumbnail((170, 260), Image.Resampling.LANCZOS)
                photo = ImageTk.PhotoImage(img)
                self.photo_refs[code] = photo
                img_label.config(image=photo, text="")
                count_label.config(text=f"{idx + 1} / {len(paths)}")
            except Exception as exc:
                img_label.config(image="", text=f"로드 실패\n{exc}")
                count_label.config(text=f"{idx + 1} / {len(paths)}")


if __name__ == "__main__":
    app = EVOBCViewer(DEFAULT_DATA_DIR)
    app.mainloop()
