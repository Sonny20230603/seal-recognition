# 전서체(소전) 인식 1차 파일럿

崇羲篆體(Chong Xi Small Seal, 중앙연구원, CC BY-ND 3.0 TW) 폰트 전체를 렌더링해 기준 이미지로 두고,
입력 이미지를 학습 없이 OpenCV로 비교해 Top-K 후보 한자를 돌려줍니다.

## 폰트 점검 결과 (문서 1단계)
- 글리프 11,608개, cmap 11,608개, 그중 한자 11,604자
- 사용자 정의 영역(PUA) 0자 → 전부 표준 유니코드에 매핑됨 (문서에서 걱정한 PUA 문제 없음)
- 폰트 파일은 원본 그대로 사용(BY-ND: 글자 모양 수정본 배포 금지, 렌더링 이미지로 개인 실험은 문제없음)

## 실행
```
pip install fonttools brotli opencv-python-headless pillow numpy
python seal_match.py build --font chongxi_seal.otf --out index.npz   # 약 25초
python seal_match.py query --index index.npz 내사진.png --k 10
python evaluate.py index.npz chongxi_seal.otf YiShanBeiZhuanTi.ttf
```

## 결과 (상용자 93자 기준)
| 시험 | Top-1 | Top-5 | Top-10 |
|---|---|---|---|
| A0 같은 폰트, 깨끗 | 100% | 100% | 100% |
| A1 같은 폰트 + 인장식 훼손(굵기·회전·노이즈·블러·반전·테두리) | 100% | 100% | 100% |
| B 다른 전서 폰트(嶧山碑篆體) 74자 | 36.5% | 55.4% | 62.2% |
| B' 같은 조건, 후보를 2,487자(상용권)로 좁힘, HOG만 | 47% | 69% | 72% |

해석: 문서가 경고한 "소전끼리만 잘 맞는 착시"가 그대로 확인됐습니다. 같은 자형이면 훼손이 심해도 거의 완벽하지만,
출처가 다른 소전(예: 日 이 세로로 긴지 가로로 긴지, 大 의 획 모양)만 와도 절반 수준으로 떨어집니다.

## 2차: 《小學堂》 실제 소전 10자 (2026-12-20)
- 《小學堂》 字形演變 페이지의 「說文」 칸 소전 이미지를 받았습니다. 이 이미지는 사이트가 「北師大說文小篆」 폰트로 그려 주는 그림(`/ImageText2/ShowImage.ashx`)이에요. 글자: 日月山水木人馬魚鳥門 → `xiaoxue_10/`
- 비교 그림: `xiaoxue_vs_chongxi.png` (위 小學堂, 아래 崇羲篆體). 구조는 거의 같지만 崇羲篆體 쪽이 세로로 길고 획이 가늘어요.
- 이 차이를 보고 정규화에 **가로세로 비율을 정사각으로 늘리는 처리(STRETCH)**를 추가했습니다.

| 10자 | Top-1 | Top-5 | Top-10 |
|---|---|---|---|
| 비율 유지(이전) | 4/10 | 6/10 | 6/10 |
| 정사각 늘림(현재 기본) | 5/10 | 8/10 | 8/10 |

같은 개선으로 嶧山碑篆 시험(B)도 Top-1 36.5% → 51.4%, Top-10 62% → 77%로 올랐어요. 깨끗한 같은 폰트 시험은 여전히 100%예요.
아직 못 맞히는 글자: 月(위가 갈고리처럼 생긴 모양을 匋·勹 계열로 봄), 水(획이 떨어진 정도가 달라서 沝·㲻로 봄).

```
python eval_folder.py index.npz xiaoxue_10/
```

## 다음 단계 후보
1. 획 굵기 통일(골격화)로 月·水 같은 실패 줄이기
2. 상용자 범위로 후보 좁히기 옵션
3. 그래도 부족하면 임베딩(DINO 등) → 증강 대조학습

## 3차: 《小學堂》 상용권 2,487자 전체 (2026-12-20)
- 오빠 컴퓨터 브라우저에서 1초에 1~2장씩 천천히 받음 → `xiaoxue_bulk/` (96px 흑백)
- 《說文》에 없는 글자는 사이트가 일반 서체로 그려 주므로, 일반 서체와 확실히 더 닮은 404자는 제외 (`run_bulk.py`)
- 시험 2,083자, 후보 崇羲篆體 11,604자 전체: **Top-1 55.2%, Top-5 74.6%, Top-10 80.0%**
- 글자별 결과: `bulk_result.json`, 화면: `web/`
- 주의: 제외 판정은 자동이라 몇 글자는 잘못 빠지거나 남았을 수 있어요.

## 4차: 딥러닝(CNN) 학습 (2026-12-20)
- 학습 데이터: 崇羲篆體 11,604 + 嶧山碑篆體 2,487 + 開元小篆 8,936자(SIL OFL 1.1, github.com/frankslin/kaiyuan-small-seal-font, 미발행 작업본 SVG)
- 증강: 이동·회전·기울임·확대, 탄성 왜곡, 획 굵게/가늘게, 부분 지워짐, 번짐, 노이즈
- 모델: 작은 CNN(4단 합성곱) + 코사인 분류기(CosFace), CPU로 30에폭 약 65분 → `cnn/model.pt`
- 시험: 《小學堂》 2,083자 (학습에 전혀 안 씀)

| 방식 | Top-1 | Top-5 | Top-10 |
|---|---|---|---|
| 모양 비교(OpenCV) | 55.2% | 74.6% | 80.0% |
| CNN | **90.1%** | 93.2% | 93.6% |

- 開元小篆에 있는 글자(1,544자) 97.1%, 없는 글자(539자) 69.9% → 출처가 하나 더 있느냐가 결정적.
- 없는 쪽에는 《說文》에 없는 현대자(啡·嘛 등)인데 제외 필터를 빠져나간 글자가 섞여 있어 실제보다 낮게 나왔을 수 있음.
- 재현: `python cnn/prepare_data.py ...` → `MAX_SEC=400 python cnn/train.py train_data.npz model.pt 30`(끊겨도 이어서 학습) → `python cnn/predict.py ...`

## 5차: 《小學堂》 전체 소전으로 2차 학습 (2026-12-21)
- 《說文》 수록 글자 중 나머지 9,645자를 받아(38 MB) 총 12,132장. 일반 서체로 나온 1,518장은 자동 제외.
- 학습: 崇羲·嶧山·開元 폰트 + 《小學堂》 10,114장. 상용권 중 500자는 학습에서 빼고 시험용으로만 사용.
- 후보 13,824자(說文 이체자 포함): Top-1 86.0%, Top-5 95.2%, Top-10 96.2%
- 1차와 같은 후보(崇羲 11,604자)로 맞추면: 2차 Top-1 89.8% / Top-5 95.6% / Top-10 96.4%, 1차 88.4% / 92.4% / 93.2%
- 1위를 놓친 경우 대부분 소전 자형이 같은 이체자에 1위를 준 것(俱→倶, 卉→芔, 友→㕛, 暴→㬥, 霍→靃).
- 모델: cnn/round2/model.pt, 글자별 결과: cnn/round2/cnn2_result.json, 학습 로그: cnn/round2/train.log

## 로컬 인식 서버
이미지를 올리거나 직접 써서 2차 CNN 모델로 인식하고, 처리 과정과 후보 10자를 보여주는 웹 화면.
```
pip install -r requirements.txt
python server/app.py          # 브라우저에서 http://127.0.0.1:8000
```
- 이미지 끌어다 놓기, 파일 선택, Ctrl+V 붙여넣기, 손글씨 패드를 지원해요.
- "시험용 글자 무작위"는 학습에 쓰지 않은 500자 중 하나를 골라 정답과 함께 보여줘요(xiaoxue_bulk 폴더 필요).
- 후보 그림은 로컬의 xiaoxue_bulk·xiaoxue_bulk2 폴더(저장소에는 없음)에서 가져와요.

---

# English

# Small seal script recognition: pilot

The whole 崇羲篆體 font (Chong Xi Small Seal, Academia Sinica, CC BY-ND 3.0 TW) is rendered as reference images. An input image is compared against them with OpenCV, without training, and the top-K candidate characters are returned.

> This repository also contains [`hanjaproject/`](hanjaproject/), a viewer that recognizes a character and shows its evolution from oracle-bone script to cursive script. See its README.

## Font check (step 1)
- 11,608 glyphs and 11,608 cmap entries, of which 11,604 are Chinese characters
- 0 characters in the Private Use Area: every glyph maps to standard Unicode, so the PUA problem raised in the planning document does not occur
- The font file is used unmodified (BY-ND forbids distributing modified glyph shapes; rendering images for private experiments is fine)

## Usage
```
pip install fonttools brotli opencv-python-headless pillow numpy
python seal_match.py build --font chongxi_seal.otf --out index.npz   # about 25 seconds
python seal_match.py query --index index.npz my_photo.png --k 10
python evaluate.py index.npz chongxi_seal.otf YiShanBeiZhuanTi.ttf
```

## Results (93 common characters)
| Test | Top-1 | Top-5 | Top-10 |
|---|---|---|---|
| A0 same font, clean | 100% | 100% | 100% |
| A1 same font + seal-style damage (stroke width, rotation, noise, blur, inversion, border) | 100% | 100% | 100% |
| B a different seal font (嶧山碑篆體), 74 characters | 36.5% | 55.4% | 62.2% |
| B' same, candidates narrowed to 2,487 common characters, HOG only | 47% | 69% | 72% |

Interpretation: the "only matches its own seal font" illusion warned about in the planning document is confirmed. With the same glyph shapes, matching is nearly perfect even under heavy damage. With seal forms from another source (for example whether 日 is tall or wide, or the stroke shape of 大), accuracy drops to about half.

## Round 2: 10 real small seal characters from 《小學堂》 (2026-12-20)
- Downloaded the small seal images in the 「說文」 column of the 《小學堂》 character evolution page. The site draws these with its 「北師大說文小篆」 font (`/ImageText2/ShowImage.ashx`). Characters: 日月山水木人馬魚鳥門 → `xiaoxue_10/`
- Comparison image: `xiaoxue_vs_chongxi.png` (top: 小學堂, bottom: 崇羲篆體). The structure is almost the same, but 崇羲篆體 is taller with thinner strokes.
- Based on this, normalization now **stretches each glyph to a square aspect ratio (STRETCH)**.

| 10 characters | Top-1 | Top-5 | Top-10 |
|---|---|---|---|
| Keep aspect ratio (before) | 4/10 | 6/10 | 6/10 |
| Stretch to square (current default) | 5/10 | 8/10 | 8/10 |

The same change raised the 嶧山碑篆 test (B) from 36.5% to 51.4% top-1 and from 62% to 77% top-10. The clean same-font test is still 100%.
Still missed: 月 (its hooked top is read as the 匋/勹 family) and 水 (different stroke gaps, read as 沝 or 㲻).

```
python eval_folder.py index.npz xiaoxue_10/
```

## Next step candidates
1. Normalize stroke width (skeletonization) to reduce failures like 月 and 水
2. An option to narrow candidates to common characters
3. If still not enough, embeddings (DINO etc.) followed by augmented contrastive learning

## Round 3: all 2,487 common characters from 《小學堂》 (2026-12-20)
- Downloaded slowly, 1 to 2 images per second, through a browser on the local PC → `xiaoxue_bulk/` (96 px, black and white)
- For characters not in 《說文》 the site falls back to a regular typeface, so 404 characters that clearly look more like the regular typeface were excluded (`run_bulk.py`)
- 2,083 test characters against all 11,604 崇羲篆體 candidates: **Top-1 55.2%, Top-5 74.6%, Top-10 80.0%**
- Per-character results: `bulk_result.json`; web view: `web/`
- Note: the exclusion is automatic, so a few characters may have been wrongly dropped or kept.

## Round 4: deep learning (CNN) (2026-12-20)
- Training data: 崇羲篆體 11,604 + 嶧山碑篆體 2,487 + 開元小篆 8,936 characters (SIL OFL 1.1, github.com/frankslin/kaiyuan-small-seal-font, unpublished working SVGs)
- Augmentation: shift, rotation, shear, scale, elastic distortion, thicker/thinner strokes, partial erasure, blur, noise
- Model: a small CNN (4 convolution stages) with a cosine classifier (CosFace), 30 epochs on CPU in about 65 minutes → `cnn/model.pt`
- Test: 2,083 《小學堂》 characters (never used in training)

| Method | Top-1 | Top-5 | Top-10 |
|---|---|---|---|
| Shape comparison (OpenCV) | 55.2% | 74.6% | 80.0% |
| CNN | **90.1%** | 93.2% | 93.6% |

- Characters present in 開元小篆 (1,544): 97.1%; characters absent from it (539): 69.9%. Having one more source for a character is decisive.
- The absent group includes modern characters not in 《說文》 (啡, 嘛 etc.) that slipped through the exclusion filter, so its score may be understated.
- Reproduce: `python cnn/prepare_data.py ...` → `MAX_SEC=400 python cnn/train.py train_data.npz model.pt 30` (resumes if interrupted) → `python cnn/predict.py ...`

## Round 5: second training run with all 《小學堂》 small seal forms (2026-12-21)
- Downloaded the remaining 9,645 characters listed in 《說文》 (38 MB), 12,132 images in total. 1,518 images drawn in a regular typeface were excluded automatically.
- Training: the 崇羲, 嶧山 and 開元 fonts + 10,114 《小學堂》 images. 500 common characters were held out for testing only.
- 13,824 candidates (including 說文 variant forms): Top-1 86.0%, Top-5 95.2%, Top-10 96.2%
- With the same candidates as round 4 (崇羲, 11,604 characters): round 5 Top-1 89.8% / Top-5 95.6% / Top-10 96.4%, round 4 88.4% / 92.4% / 93.2%
- Most top-1 misses gave first place to a variant with the same small seal form (俱→倶, 卉→芔, 友→㕛, 暴→㬥, 霍→靃).
- Model: cnn/round2/model.pt; per-character results: cnn/round2/cnn2_result.json; training log: cnn/round2/train.log

## Local recognition server
A web page that recognizes an uploaded or handwritten character with the round 5 CNN model, showing the processing steps and the top 10 candidates.
```
pip install -r requirements.txt
python server/app.py          # open http://127.0.0.1:8000 in a browser
```
- Supports drag and drop, file selection, Ctrl+V paste and a handwriting pad.
- "Random test character" picks one of the 500 held-out characters and shows it with its answer (needs the xiaoxue_bulk folder).
- Candidate images come from the local xiaoxue_bulk and xiaoxue_bulk2 folders, which are not in the repository.
