# hanjaproject — Chinese Character Evolution Viewer (한자 자형 변천 뷰어)

손글씨나 사진으로 한자를 인식하고, 그 글자의 모양이 **갑골문 → 금문 → 춘추 → 전국 → 소전 → 예서 → 행서 → 초서**로 어떻게 바뀌었는지 한 줄로 보여주는 로컬 웹앱입니다.
인식은 모아둔 옛 자형 데이터로 Kaggle GPU에서 학습한 CNN(작은 ResNet, 64x64 입력, 8,079자)으로 합니다.
화면은 한국어 / English / 日本語 / 中文(繁體) / 中文(简体) 중에서 고를 수 있습니다.

전체 보고서(영어, 서론~결론): [docs/REPORT.md](docs/REPORT.md)

## 결과

학습에 쓰지 않은 검증 이미지 24,579장 기준: **top-1 89.8%, top-5 97.2%** (8,079자 중 하나를 고르는 문제)

| 시대 | 검증 장수 | top-1 | top-5 | 예전 방식 top-1 (폰트 형상 비교) |
|---|---:|---:|---:|---:|
| 갑골문 (OBC) | 3,061 | 90.7% | 97.6% | 0.0% |
| 금문 (BI) | 3,115 | 85.1% | 97.1% | 0.7% |
| 춘추 (SAC) | 1,237 | 87.5% | 95.7% | 0.0% |
| 전국 (WSC) | 5,616 | 89.0% | 96.0% | 1.0% |
| 소전 (SS) | 1,464 | 96.6% | 99.7% | 0.0% |
| 예서 (CS) | 804 | 49.8% | 100.0% | 2.7% |
| 행서 (RUNNING) | 258 | 44.6% | 70.9% | 1.9% |
| 초서 (CURSIVE) | 9,024 | 95.6% | 98.2% | 0.3% |

- 예전 방식 열은 시대마다 검증 이미지 300장으로 잰 값입니다 (`train/compare.py`, 결과는 `models/compare.json`).
- 예서 top-1이 낮은 건 대부분 为/為, 书/書처럼 간체·번체 짝에 같은 그림이 들어 있는 데이터 중복 때문입니다. 행서는 학습 이미지가 1,954장뿐이라 실제로 약합니다.
- 바퀴별 기록은 `models/history.json`, 최종 값은 `models/metrics.json`에 있습니다.

## 데이터셋 (모두 비상업 라이선스 — 상업적 사용 불가)

| 데이터 | 링크 | 라이선스 |
|---|---|---|
| EVOBC (갑골문~예서) | https://huggingface.co/datasets/HaisuGuan/EVOBC | CC BY-NC-SA 4.0 |
| HCSU (초서 포함 5대 서체) | https://huggingface.co/datasets/Tongji209/HCSU | CC BY-NC 4.0 (데이터) |
| UniCalli | https://huggingface.co/datasets/TSXu/UniCalli_dataset | CC BY-NC-ND 4.0 |
| CursiveChineseCalligraphyDataset | https://github.com/nccuviplab/CursiveChineseCalligraphyDataset | MIT |

데이터 이미지와 학습된 가중치(`model.onnx` 61MB, `model.pt`)는 저장소에 넣지 않았습니다.

## 실행

1. Python 가상환경을 만들고 `pip install -r requirements.txt`
2. 데이터를 `E:\Hanjaproject\EVOBC`, `E:\Hanjaproject\CURSIVE`에 둡니다 (화면의 다운로드 버튼으로도 받을 수 있음).
3. 학습된 모델 `model.onnx`(또는 `model.pt`)와 `labels.json`을 `models\`에 둡니다. 모델이 없으면 예전 폰트 형상 비교로 자동으로 돌아갑니다.
4. `start_server.bat` 실행 → http://127.0.0.1:8765/

## 페이지

세 페이지 모두 위쪽 메뉴(뷰어 / 다운로드 / 학습 과정)로 옮겨 다니고, 고른 화면 언어는 페이지를 옮겨도 유지됩니다.

| 주소 | 내용 |
|---|---|
| `/` 뷰어 | 글자 조회, 손글씨·사진 인식, 갑골문→초서 8단계 변천 |
| `/download` 다운로드 | EVOBC·초서 데이터셋 다운로드, Hugging Face 토큰, 수집 현황·데이터셋 표, 진행 로그, 폴더 다시 스캔 |
| `/train` 학습 과정 | Kaggle 학습 상태·실시간 로그·학습 곡선·시대별 정확도·시험 이미지 예측 |

> 주의: 코드에 `E:\Hanjaproject\...` 경로가 직접 적혀 있습니다 (`evobc_web.py`, `download_evobc.py`, `start_server.bat`, `train/*.py`). 다른 위치에서 쓰려면 이 경로들을 고쳐야 합니다.

## 다시 학습하기 (Kaggle GPU)

1. `python train/build_manifest.py` — 데이터 폴더를 훑어 `{글자: {시대: [이미지]}}` 목록 만들기
2. `python train/export_dataset.py` — 64x64 흑백으로 맞춘 `kaggle_upload/data.npz` + `labels.json` 만들기 (글자·시대당 최대 25장, 10% 검증, 현대 폰트 렌더링 추가)
3. `kaggle datasets create -p kaggle_upload` (비공개) 후 `kaggle kernels push -p kaggle_kernel`
   - `kaggle_kernel/kernel-metadata.json`의 `id`, `dataset_sources`를 본인 Kaggle 계정에 맞게 바꾸세요.
4. 끝나면 `kaggle kernels output <id> -p models` — `/train` 페이지가 실행 중이면 상태·로그를 보여주고 끝난 뒤 자동으로 받아옵니다.
5. `python train/compare.py` — 예전 방식과 시대별 정확도 비교

## 파일

- `evobc_web.py` — 웹 서버 (뷰어, 손글씨·사진 인식 API, `/train` 페이지)
- `evobc_viewer.py` — 데이터 폴더 색인 (`build_index`), 옛 Tk 뷰어
- `download_evobc.py` — 데이터셋 다운로드 도우미
- `train/preprocess.py` — 학습·추론 공통 전처리 (글자=흰색, 잘라서 64x64)
- `train/recognizer.py` — CNN 추론 (onnxruntime 우선, 없으면 torch)
- `train/monitor.py` — `/train` 학습 과정 페이지와 Kaggle 상태 확인
- `train/i18n.js` — 5개 언어 번역
- `kaggle_kernel/train_hanja.py` — Kaggle 학습 스크립트 (단계별 한국어 설명 로그)

---

# English

# hanjaproject: Chinese Character Evolution Viewer

Full project report (introduction to conclusion): [docs/REPORT.md](docs/REPORT.md)

A local web app that recognizes a Chinese character from handwriting or a photo, then shows in one row how its form changed: **oracle-bone → bronze → Spring and Autumn → Warring States → small seal → clerical → running → cursive**.
Recognition uses a CNN (a small ResNet, 64x64 input, 8,079 characters) trained on a Kaggle GPU with the collected historical form data.
The interface can be shown in Korean, English, Japanese, Traditional Chinese or Simplified Chinese.

## Results

On 24,579 validation images not used in training: **top-1 89.8%, top-5 97.2%** (choosing one of 8,079 characters).

| Stage | Validation images | top-1 | top-5 | Old method top-1 (font shape matching) |
|---|---:|---:|---:|---:|
| Oracle-bone (OBC) | 3,061 | 90.7% | 97.6% | 0.0% |
| Bronze (BI) | 3,115 | 85.1% | 97.1% | 0.7% |
| Spring and Autumn (SAC) | 1,237 | 87.5% | 95.7% | 0.0% |
| Warring States (WSC) | 5,616 | 89.0% | 96.0% | 1.0% |
| Small seal (SS) | 1,464 | 96.6% | 99.7% | 0.0% |
| Clerical (CS) | 804 | 49.8% | 100.0% | 2.7% |
| Running (RUNNING) | 258 | 44.6% | 70.9% | 1.9% |
| Cursive (CURSIVE) | 9,024 | 95.6% | 98.2% | 0.3% |

- The old-method column was measured on 300 validation images per stage (`train/compare.py`, results in `models/compare.json`).
- Low clerical top-1 is mostly a data duplication issue: simplified/traditional pairs such as 为/為 and 书/書 contain the same image. Running script is genuinely weak, with only 1,954 training images.
- Per-epoch history is in `models/history.json`, final values in `models/metrics.json`.

## Datasets (mostly non-commercial licenses; no commercial use)

| Data | Link | License |
|---|---|---|
| EVOBC (oracle-bone to clerical) | https://huggingface.co/datasets/HaisuGuan/EVOBC | CC BY-NC-SA 4.0 |
| HCSU (five major styles, incl. cursive) | https://huggingface.co/datasets/Tongji209/HCSU | CC BY-NC 4.0 (data) |
| UniCalli | https://huggingface.co/datasets/TSXu/UniCalli_dataset | CC BY-NC-ND 4.0 |
| CursiveChineseCalligraphyDataset | https://github.com/nccuviplab/CursiveChineseCalligraphyDataset | MIT |

Dataset images and trained weights (`model.onnx` 61 MB, `model.pt`) are not included in the repository.

## Running

1. Create a Python virtual environment and run `pip install -r requirements.txt`
2. Put the data in `E:\Hanjaproject\EVOBC` and `E:\Hanjaproject\CURSIVE` (it can also be downloaded from the Downloads page).
3. Put the trained model `model.onnx` (or `model.pt`) and `labels.json` in `models\`. Without a model, the app falls back to the old font shape matching.
4. Run `start_server.bat` → http://127.0.0.1:8765/

## Pages

All three pages share a top menu (Viewer / Downloads / Training), and the chosen interface language carries across pages.

| Path | Contents |
|---|---|
| `/` Viewer | Character lookup, handwriting and photo recognition, 8-stage evolution from oracle-bone to cursive |
| `/download` Downloads | EVOBC and cursive dataset downloads, Hugging Face token, collection status and dataset table, progress log, folder rescan |
| `/train` Training | Kaggle training status, live log, learning curves, per-stage accuracy, predictions on test images |

> Note: paths such as `E:\Hanjaproject\...` are hard-coded (`evobc_web.py`, `download_evobc.py`, `start_server.bat`, `train/*.py`). Change them to run from another location.

## Retraining (Kaggle GPU)

1. `python train/build_manifest.py`: scan the data folders and build a `{character: {stage: [images]}}` list
2. `python train/export_dataset.py`: build `kaggle_upload/data.npz` (64x64 grayscale) + `labels.json` (at most 25 images per character and stage, 10% validation, plus modern font renderings)
3. `kaggle datasets create -p kaggle_upload` (private), then `kaggle kernels push -p kaggle_kernel`
   - Change `id` and `dataset_sources` in `kaggle_kernel/kernel-metadata.json` to your own Kaggle account.
4. When it finishes, `kaggle kernels output <id> -p models`. If the `/train` page is running, it shows the status and log and downloads the output automatically when done.
5. `python train/compare.py`: compare per-stage accuracy with the old method

## Files

- `evobc_web.py`: web server (viewer, handwriting and photo recognition API, `/train` page)
- `evobc_viewer.py`: data folder indexing (`build_index`), the old Tk viewer
- `download_evobc.py`: dataset download helper
- `train/preprocess.py`: preprocessing shared by training and inference (white glyph, cropped to 64x64)
- `train/recognizer.py`: CNN inference (onnxruntime first, torch as fallback)
- `train/monitor.py`: `/train` training page and Kaggle status checks
- `train/i18n.js`: translations for five languages
- `kaggle_kernel/train_hanja.py`: Kaggle training script (logs each step with a Korean explanation)
