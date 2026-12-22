# hanjaproject — Chinese Character Evolution Viewer (한자 자형 변천 뷰어)

손글씨나 사진으로 한자를 인식하고, 그 글자의 모양이 **갑골문 → 금문 → 춘추 → 전국 → 소전 → 예서 → 행서 → 초서**로 어떻게 바뀌었는지 한 줄로 보여주는 로컬 웹앱입니다.
인식은 모아둔 옛 자형 데이터로 Kaggle GPU에서 학습한 CNN(작은 ResNet, 64x64 입력, 8,079자)으로 합니다.
화면은 한국어 / English / 日本語 / 中文(繁體) / 中文(简体) 중에서 고를 수 있습니다.

전체 보고서(영어, 서론~결론): [docs/REPORT.md](docs/REPORT.md)

## 결과

학습과 시험에 같은(또는 거의 같은) 그림이 들어가지 않게 나눈 시험 이미지 31,546장 기준: **top-1 69.8%, top-5 86.7%** (8,079자 중 하나를 고르는 문제). 간체·번체를 같은 글자로 치면 top-1 75.2%입니다.

> 정정: 처음 올린 89.8% / 97.2%는 검증 이미지의 약 75%가 학습 이미지(또는 그 사본)와 겹쳐서 부풀려진 값이었습니다. 아래는 겹침을 없앤 분할에서 다시 잰 값입니다.

| 시대 | 시험 장수 | top-1 | top-5 | top-1 (간체=번체) | 이전 모델 top-1 | 예전 방식 top-1 (폰트 형상 비교) |
|---|---:|---:|---:|---:|---:|---:|
| 갑골문 (OBC) | 7,404 | 85.5% | 95.5% | 86.9% | 85.3% | 0.0% |
| 금문 (BI) | 4,855 | 72.8% | 89.5% | 78.4% | 72.0% | 0.7% |
| 춘추 (SAC) | 900 | 55.3% | 74.0% | 56.1% | 54.3% | 0.0% |
| 전국 (WSC) | 8,340 | 67.2% | 83.1% | 70.2% | 67.2% | 1.0% |
| 소전 (SS) | 2,188 | 57.9% | 86.2% | 70.4% | 49.2% | 0.0% |
| 예서 (CS) | 1,338 | 58.4% | 92.2% | 83.9% | 49.5% | 2.7% |
| 행서 (RUNNING) | 3,297 | 57.2% | 75.1% | 64.1% | 38.5% | 1.9% |
| 초서 (CURSIVE) | 3,224 | 65.4% | 84.9% | 73.7% | 61.3% | 0.3% |

- 위 표는 모두 시험 31,546장 기준입니다. 이 세트에는 이전 모델이 학습한 적 없는 UniCalli 자른 글자가 들어 있어서, "이전 모델" 열은 이전 모델에 불리한 비교입니다.
- 공정한 비교(두 모델 공통 시험 26,466장): 전체 top-1 70.8% → 71.8%, top-5 87.2% → 88.4% (McNemar p < 0.001). 단계별로 뚜렷하게 오른 건 소전 45.9% → 54.4%, 행서 47.0% → 58.4%뿐이고, 나머지 여섯 단계는 우연일 수 있는 차이(p > 0.1)입니다.
- 이전 모델의 처음 발표값 70.4%에는 확장 한자 폴더를 못 읽어 이름표가 잘못 붙은 시험 이미지 175장이 섞여 있었고, 이를 빼면 70.8%입니다.
- 늘린 데이터: UniCalli 작품 사진을 글자 박스대로 자른 14,691장(행·초·예·전), HCSU 예서·전서 폴더, 网站 篆文2 폴더. 첫 버전의 행서·초서 낱자는 HCSU에서 왔습니다.
- 예전 방식 열은 시대마다 300장으로 잰 값입니다 (`train/compare.py`, `models/compare.json`).
- 시험 결과 전체는 `models/clean_eval.json`, `retrain_v2/result_v2.json`, 분할 통계는 `retrain_v2/build_stats.json`에 있습니다.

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

## 다시 학습하기 (Kaggle GPU, 겹침 없는 분할)

1. `python train/crop_unicalli.py`: UniCalli 작품 사진을 `data.csv` 글자 박스대로 잘라 `CURSIVE/unicalli_crops/<서체>/<글자>/`에 저장 (해서 제외)
2. 뷰어 서버를 한 번 켜서 색인 캐시 `models/index_cache.json`을 만들기 (중복 사본 제거, 새 폴더 포함)
3. `python train/build_v2.py`: 같은 그림·거의 같은 그림·같은 작품 쪽에서 자른 글자를 한 묶음으로 두고, 묶음 단위로 학습/시험을 나눠 `retrain_v2/upload/data.npz` + `labels.json` 만들기
4. `kaggle datasets create -p retrain_v2/upload` (비공개) 후 `kaggle kernels push -p retrain_v2/kernel`
   - `kernel-metadata.json`과 `dataset-metadata.json`의 `id`, `dataset_sources`를 본인 Kaggle 계정에 맞게 바꾸세요.
5. 끝나면 `kaggle kernels output <id> -p retrain_v2/output` (`/train` 페이지가 실행 중이면 자동으로 받아옴)
6. `python train/evaluate_v2.py E:\Hanjaproject retrain_v2`: 시대별·출처별 top-1/top-5 (간체=번체 기준 포함)
7. 결과가 기존보다 좋으면 `retrain_v2/output/model.onnx`를 `models/`로 복사

`train/export_dataset.py`(처음 방식)는 같은 그림의 사본이 학습과 검증에 함께 들어가 정확도가 부풀려집니다. 비교용으로만 남겨 두었습니다.

## 파일

- `evobc_web.py` — 웹 서버 (뷰어, 손글씨·사진 인식 API, `/train` 페이지)
- `evobc_viewer.py` — 데이터 폴더 색인 (`build_index`), 옛 Tk 뷰어
- `download_evobc.py` — 데이터셋 다운로드 도우미
- `train/preprocess.py` — 학습·추론 공통 전처리 (글자=흰색, 잘라서 64x64)
- `train/recognizer.py` — CNN 추론 (onnxruntime 우선, 없으면 torch)
- `train/monitor.py` — `/train` 학습 과정 페이지와 Kaggle 상태 확인
- `train/i18n.js` — 5개 언어 번역
- `kaggle_kernel/train_hanja.py` — Kaggle 학습 스크립트 (단계별 한국어 설명 로그)
- `train/crop_unicalli.py` — UniCalli 작품 사진을 글자별로 자르기
- `train/build_variants.py`, `train/variants.json` — 간체·번체 대응표 (OpenCC 표로 생성, 조회할 때 두 자형을 함께 보여줌)
- `train/build_v2.py`, `train/evaluate_v2.py` — 겹침 없는 학습/시험 분할과 평가
- `retrain_v2/kernel/` — 재학습 v2 Kaggle 커널, `retrain_v2/*.json` — 분할 통계와 시험 결과

---

# English

# hanjaproject: Chinese Character Evolution Viewer

Full project report (introduction to conclusion): [docs/REPORT.md](docs/REPORT.md)

A local web app that recognizes a Chinese character from handwriting or a photo, then shows in one row how its form changed: **oracle-bone → bronze → Spring and Autumn → Warring States → small seal → clerical → running → cursive**.
Recognition uses a CNN (a small ResNet, 64x64 input, 8,079 characters) trained on a Kaggle GPU with the collected historical form data.
The interface can be shown in Korean, English, Japanese, Traditional Chinese or Simplified Chinese.

## Results

On 31,546 test images, split so that no identical or near-identical image appears in both training and test: **top-1 69.8%, top-5 86.7%** (choosing one of 8,079 characters). Counting simplified and traditional forms as the same character, top-1 is 75.2%.

> Correction: the 89.8% / 97.2% first reported was inflated, because about 75% of the validation images overlapped training images or their copies. The numbers below were measured on a split with that overlap removed.

| Stage | Test images | top-1 | top-5 | top-1 (simplified = traditional) | Previous model top-1 | Old method top-1 (font shape matching) |
|---|---:|---:|---:|---:|---:|---:|
| Oracle-bone (OBC) | 7,404 | 85.5% | 95.5% | 86.9% | 85.3% | 0.0% |
| Bronze (BI) | 4,855 | 72.8% | 89.5% | 78.4% | 72.0% | 0.7% |
| Spring and Autumn (SAC) | 900 | 55.3% | 74.0% | 56.1% | 54.3% | 0.0% |
| Warring States (WSC) | 8,340 | 67.2% | 83.1% | 70.2% | 67.2% | 1.0% |
| Small seal (SS) | 2,188 | 57.9% | 86.2% | 70.4% | 49.2% | 0.0% |
| Clerical (CS) | 1,338 | 58.4% | 92.2% | 83.9% | 49.5% | 2.7% |
| Running (RUNNING) | 3,297 | 57.2% | 75.1% | 64.1% | 38.5% | 1.9% |
| Cursive (CURSIVE) | 3,224 | 65.4% | 84.9% | 73.7% | 61.3% | 0.3% |

- All numbers in the table use the 31,546-image test set. It contains UniCalli crops the previous model never trained on, so the "previous model" column is an unfavorable comparison for it.
- Fair comparison (26,466 test images shared by both models): overall top-1 70.8% → 71.8%, top-5 87.2% → 88.4% (McNemar p < 0.001). By stage, only small seal (45.9% → 54.4%) and running script (47.0% → 58.4%) improved clearly; the other six stages changed within noise (p > 0.1).
- The previous model's first reported 70.4% included 175 mislabeled test images from an unread extension-character folder; without them it scores 70.8%.
- Added data: 14,691 per-character crops cut from UniCalli page images (running, cursive, clerical, seal), the HCSU clerical and seal folders, and the 网站 篆文2 folder. The first version's running and cursive single characters came from HCSU.
- The old-method column was measured on 300 images per stage (`train/compare.py`, `models/compare.json`).
- Full test results: `models/clean_eval.json`, `retrain_v2/result_v2.json`; split statistics: `retrain_v2/build_stats.json`.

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

## Retraining (Kaggle GPU, leak-free split)

1. `python train/crop_unicalli.py`: crop UniCalli page images into per-character images using the boxes in `data.csv`, saved to `CURSIVE/unicalli_crops/<style>/<char>/` (regular script left out)
2. Start the viewer server once to build the index cache `models/index_cache.json` (duplicate copies removed, new folders included)
3. `python train/build_v2.py`: group identical images, near-identical images and crops from the same page, then split train/test by group into `retrain_v2/upload/data.npz` + `labels.json`
4. `kaggle datasets create -p retrain_v2/upload` (private), then `kaggle kernels push -p retrain_v2/kernel`
   - Change `id` and `dataset_sources` in `kernel-metadata.json` and `dataset-metadata.json` to your own Kaggle account.
5. When it finishes, `kaggle kernels output <id> -p retrain_v2/output` (the `/train` page downloads it automatically if running)
6. `python train/evaluate_v2.py E:\Hanjaproject retrain_v2`: top-1/top-5 by stage and source, including simplified = traditional scoring
7. If it beats the current model, copy `retrain_v2/output/model.onnx` into `models/`

`train/export_dataset.py` (the first approach) puts copies of the same image in both training and validation, which inflates accuracy. It is kept only for comparison.

## Files

- `evobc_web.py`: web server (viewer, handwriting and photo recognition API, `/train` page)
- `evobc_viewer.py`: data folder indexing (`build_index`), the old Tk viewer
- `download_evobc.py`: dataset download helper
- `train/preprocess.py`: preprocessing shared by training and inference (white glyph, cropped to 64x64)
- `train/recognizer.py`: CNN inference (onnxruntime first, torch as fallback)
- `train/monitor.py`: `/train` training page and Kaggle status checks
- `train/i18n.js`: translations for five languages
- `kaggle_kernel/train_hanja.py`: Kaggle training script (logs each step with a Korean explanation)
- `train/crop_unicalli.py`: crop UniCalli page images into per-character images
- `train/build_variants.py`, `train/variants.json`: simplified/traditional table (generated from OpenCC tables; lookups show both forms together)
- `train/build_v2.py`, `train/evaluate_v2.py`: leak-free train/test split and evaluation
- `retrain_v2/kernel/`: the v2 Kaggle kernel; `retrain_v2/*.json`: split statistics and test results
