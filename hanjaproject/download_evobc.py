import argparse
import re
import subprocess
import tarfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

DEFAULT_DIR = Path(r"E:\Hanjaproject\EVOBC")
README_URLS = [
    "https://raw.githubusercontent.com/RomanticGodVAN/character-Evolution-Dataset/main/README.md",
    "https://raw.githubusercontent.com/RomanticGodVAN/character-Evolution-Dataset/master/README.md",
]


def fetch_readme() -> tuple[str, str]:
    for url in README_URLS:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "EVOBC-Downloader/1.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                return url, resp.read().decode("utf-8", errors="replace")
        except urllib.error.URLError:
            continue
    return "", ""


def extract_links(markdown_text: str) -> dict[str, list[str]]:
    urls = re.findall(r"https?://[^\s\)\]>\"']+", markdown_text)
    categorized: dict[str, list[str]] = {
        "huggingface": [],
        "gdrive": [],
        "baidu": [],
        "archive": [],
        "other": [],
    }
    seen: set[str] = set()
    for u in urls:
        u = u.rstrip(".,;:")
        if u in seen:
            continue
        seen.add(u)
        lower = u.lower()
        if "huggingface.co" in lower:
            categorized["huggingface"].append(u)
        elif "drive.google.com" in lower:
            categorized["gdrive"].append(u)
        elif "pan.baidu.com" in lower:
            categorized["baidu"].append(u)
        elif any(lower.endswith(ext) for ext in (".zip", ".tar", ".tar.gz", ".tgz", ".7z", ".rar")):
            categorized["archive"].append(u)
        else:
            categorized["other"].append(u)
    return categorized


def extract_archive(file_path: Path, dest_dir: Path) -> None:
    name = file_path.name.lower()
    print(f"[압축 해제] {file_path} -> {dest_dir}")
    if name.endswith(".zip"):
        try:
            with zipfile.ZipFile(file_path, "r") as zf:
                zf.extractall(dest_dir)
        except (RuntimeError, NotImplementedError) as exc:
            seven_zip = Path(r"C:\Program Files\7-Zip\7z.exe")
            if seven_zip.exists() and name in ("bei.zip", "tie.zip"):
                subprocess.run(
                    [str(seven_zip), "x", "-y", "-peWZNA9hzJoyMHtQwVh7QnBtN7", f"-o{dest_dir / 'extracted'}", str(file_path)],
                    check=False,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            else:
                print(f"[건너뜀] 암호화 또는 미지원 압축 형식({exc}): {file_path}")
    elif name.endswith((".tar", ".tar.gz", ".tgz", ".tar.bz2", ".tar.xz")):
        with tarfile.open(file_path, "r:*") as tf:
            tf.extractall(dest_dir)
    else:
        print(f"[안내] 자동 해제를 지원하지 않는 형식입니다(.7z/.rar 등은 반디집 등으로 직접 해제): {file_path}")


def download_from_hf(repo_id: str, dest_dir: Path, token: str | None = None) -> None:
    try:
        from huggingface_hub import snapshot_download
    except ImportError:
        print("[오류] huggingface_hub 패키지가 필요합니다: pip install huggingface_hub")
        return

    print(f"[Hugging Face 다운로드 시작] {repo_id} -> {dest_dir}")
    snapshot_download(
        repo_id=repo_id,
        repo_type="dataset",
        local_dir=str(dest_dir),
        token=token or None,
    )
    print("[완료] Hugging Face 다운로드가 끝났습니다.")
    for p in dest_dir.rglob("*"):
        if p.is_file() and p.name.lower().endswith((".zip", ".tar", ".tar.gz", ".tgz")):
            extract_archive(p, p.parent)


def download_direct_url(url: str, dest_dir: Path) -> None:
    filename = url.split("?")[0].rstrip("/").split("/")[-1] or "evobc_download.bin"
    out_path = dest_dir / filename
    print(f"[직접 다운로드 시작] {url} -> {out_path}")
    req = urllib.request.Request(url, headers={"User-Agent": "EVOBC-Downloader/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp, open(out_path, "wb") as f:
        total = resp.headers.get("Content-Length")
        downloaded = 0
        while True:
            chunk = resp.read(1024 * 256)
            if not chunk:
                break
            f.write(chunk)
            downloaded += len(chunk)
            if total and total.isdigit():
                pct = downloaded * 100 / int(total)
                print(f"\r진행률: {pct:.1f}% ({downloaded // 1024} KB)", end="", flush=True)
    print("\n[완료] 다운로드 완료")
    if out_path.name.lower().endswith((".zip", ".tar", ".tar.gz", ".tgz")):
        extract_archive(out_path, dest_dir)


def main() -> None:
    parser = argparse.ArgumentParser(description="EVOBC 폴더 생성 및 다운로드 도우미")
    parser.add_argument("--dir", type=Path, default=DEFAULT_DIR, help="저장 폴더 경로")
    parser.add_argument("--hf", type=str, default="", help="Hugging Face dataset repo_id (예: owner/EVOBC)")
    parser.add_argument("--url", type=str, default="", help="직접 다운로드할 압축 파일 URL")
    args = parser.parse_args()

    target_dir: Path = args.dir
    target_dir.mkdir(parents=True, exist_ok=True)
    print(f"[폴더 준비 완료] {target_dir}")

    readme_url, md = fetch_readme()
    if md:
        print(f"\n[GitHub README 확인 성공] {readme_url}")
        links = extract_links(md)
        for key, label in [
            ("huggingface", "Hugging Face 링크"),
            ("gdrive", "Google Drive 링크"),
            ("baidu", "Baidu Pan 링크"),
            ("archive", "직접 압축파일 링크"),
        ]:
            if links[key]:
                print(f"\n--- {label} ---")
                for item in links[key]:
                    print("  *", item)
    else:
        print("[경고] GitHub README.md를 불러오지 못했습니다. 네트워크 상태를 확인하세요.")

    if args.hf:
        download_from_hf(args.hf.strip(), target_dir)
        return
    if args.url:
        download_direct_url(args.url.strip(), target_dir)
        return

    print("\n다운로드할 대상을 입력하세요 (건너뛰려면 Enter):")
    print("  1) Hugging Face dataset ID (예: KLOBIP/OBIMD 또는 owner/repo)")
    print("  2) 직접 다운로드 URL (http://... 또는 https://...)")
    choice = input("> ").strip()
    if not choice:
        print("종료합니다. 나중에 --hf 또는 --url 옵션으로 다시 실행할 수 있습니다.")
        return

    if choice.startswith(("http://", "https://")):
        if "huggingface.co/datasets/" in choice:
            repo_part = choice.split("huggingface.co/datasets/", 1)[1].strip("/")
            parts = repo_part.split("/")
            if len(parts) >= 2:
                download_from_hf(f"{parts[0]}/{parts[1]}", target_dir)
                return
        download_direct_url(choice, target_dir)
    else:
        download_from_hf(choice, target_dir)


if __name__ == "__main__":
    main()
