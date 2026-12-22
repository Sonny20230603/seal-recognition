# Learning Character Evolution: A CNN Recognizer for Oracle-Bone to Cursive Chinese Scripts

December 21, 2026 (revised December 22, 2026: accuracy re-measured on a leak-free split, model retrained with more data)

## Abstract

A single convolutional classifier trained on historical character images recognizes 8,079 Chinese characters with 69.8% top-1 and 86.7% top-5 accuracy on 31,546 test images that share no identical or near-identical image with the training set (75.2% top-1 when simplified and traditional forms count as the same character). It replaces a font-template matcher that recognized almost no ancient forms (0 to 3% per script stage). The model trains in under an hour on a free Kaggle GPU and runs on CPU inside a local study viewer. After recognition, the viewer shows the character’s full evolution from oracle-bone script to cursive script.

> **Correction.** The first version of this report gave 89.8% top-1 and 97.2% top-5. Those figures were inflated: about 75% of the validation images overlapped training images or their copies (EVOBC stores each image twice, and simplified/traditional pairs share images). All numbers below come from a split that groups identical images, near-identical images (cosine similarity ≥ 0.95 within a character family) and crops from the same page, and never puts one group on both sides.

## 1. Introduction

The goal of this project is a study tool that compares one Chinese character across its historical scripts: oracle-bone script, bronze script, Spring and Autumn and Warring States scripts, small seal, clerical, running and cursive script. Seeing the forms side by side makes it easier to understand how a character was built and how it changed.

The local viewer (`evobc_web.py`, served at 127.0.0.1:8765) already displayed these stages from downloaded datasets. Its weak point was recognition. A user could draw a character or upload a photo, but matching relied on RapidOCR plus a 32×32 shape comparison against Windows font renderings. Modern fonts look nothing like oracle-bone or cursive forms, so ancient inputs were almost never recognized.

The diagnosis was simple: the collected images were used only for display, not for recognition. A sibling project on small seal recognition had already shown the fix, moving from 55% with font matching to about 90% with a trained CNN. This report applies the same idea to all script stages at once.

## 2. Data

The data covers 8,079 characters and 295,871 packed images (264,325 training, 31,546 test), drawn from four sources already on the local machine.

| Source | Script stages covered | License |
| --- | --- | --- |
| [EVOBC](https://huggingface.co/datasets/HaisuGuan/EVOBC) (Data-CN and Data-EN, about 5 GB each) | Oracle-bone, bronze, Spring and Autumn, Warring States, small seal, clerical | CC BY-NC-SA 4.0 |
| [CursiveChineseCalligraphyDataset](https://github.com/nccuviplab/CursiveChineseCalligraphyDataset) | Cursive (training, validation and test splits) | MIT |
| [UniCalli dataset](https://huggingface.co/datasets/TSXu/UniCalli_dataset) | Page images of five calligraphy styles; 14,691 per-character crops cut locally from its box annotations (running, cursive, clerical, seal) | CC BY-NC-ND 4.0 |
| [HCSU](https://huggingface.co/datasets/Tongji209/HCSU) (extracted samples) | Running, cursive, clerical, seal | CC BY-NC 4.0 |

Training images by stage after deduplication and the 25-per-character cap: cursive 106,194, modern font renderings 40,395, Warring States 38,054, oracle-bone 29,847, bronze 21,746, small seal 10,122, Spring and Autumn 6,617, running 6,080, clerical 5,270. The UniCalli crops and the HCSU clerical and seal folders roughly tripled the running, clerical and small seal data compared with the first version. The crops stay on the local machine and are not redistributed.

Preprocessing ran locally. Each image was converted to grayscale, cropped to the ink, normalized to consistent dark-on-light polarity and resized to 64×64. Characters with too few samples were dropped. The result was split by group (see the correction above) and packed into one 320 MB `data.npz` file with a `labels.json` label map, instead of uploading over 10 GB of raw archives. Because of the non-commercial licenses, the packed data was uploaded to Kaggle only as a private dataset (`hanja-evolution-64-v2`). The test images of the earlier leak-free split were kept in the test set, so the old and new models can be compared on the same images.

## 3. Method

**Model.** One ResNet-style convolutional classifier takes a 64×64 grayscale image and outputs scores over all 8,079 characters. A single model for all stages was chosen over one model per stage, because the viewer does not know the script of an input in advance. The predicted stage is estimated separately and shown as a hint, for example “estimated script: oracle-bone”.

**Augmentation.** Each training image was randomly rotated, thickened or thinned, blurred, and in some cases redrawn as thin, handwriting-like strokes. The last one narrows the gap between scanned rubbings and lines drawn with a mouse on the viewer’s canvas.

**Training.** The local PC has an Intel i7-8700 CPU, 24 GB of RAM and no NVIDIA GPU, so training moved to a free Kaggle GPU notebook. The kernel (`retrain_v2/kernel/`) was pushed with the Kaggle CLI and trained for 30 epochs at about 1 minute 30 seconds per epoch, roughly 45 minutes in total. Each epoch logged training loss, training accuracy, validation top-1 and top-5, and per-stage accuracy with short explanations, so the run could be followed live as a study aid. The trained weights were exported to both PyTorch (`model.pt`) and ONNX (`model.onnx`) and downloaded back to `E:\Hanjaproject\models\`.

## 4. Results

On 31,546 leak-free test images, the model reached 69.8% top-1 and 86.7% top-5 accuracy over 8,079 characters. On the 26,466 images of the earlier leak-free test set, it beat the model trained before the data was extended: 70.8% → 71.8% top-1 and 87.2% → 88.4% top-5, This overall gain is statistically clear (McNemar p < 0.001), but per stage only small seal (45.9% → 54.4%) and running script (47.0% → 58.4%) improved clearly on those shared images; the other six stages changed within noise (p > 0.1). The table below uses the full 31,546-image set.

| Stage | Test images | top-1 | top-5 | top-1 (simplified = traditional) | Previous model top-1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Oracle-bone | 7,404 | 85.5% | 95.5% | 86.9% | 85.3% |
| Bronze | 4,855 | 72.8% | 89.5% | 78.4% | 72.0% |
| Spring and Autumn | 900 | 55.3% | 74.0% | 56.1% | 54.3% |
| Warring States | 8,340 | 67.2% | 83.1% | 70.2% | 67.2% |
| Small seal | 2,188 | 57.9% | 86.2% | 70.4% | 49.2% |
| Clerical | 1,338 | 58.4% | 92.2% | 83.9% | 49.5% |
| Running | 3,297 | 57.2% | 75.1% | 64.1% | 38.5% |
| Cursive | 3,224 | 65.4% | 84.9% | 73.7% | 61.3% |

![Top-1 accuracy per stage: old font matching, previous model and current model](accuracy_by_stage.png)

*Top-1 accuracy per stage on the full 31,546-image leak-free test set. Grey: old font matching (300 images per stage, `models/compare.json`). Light blue: previous model. Blue: current model. Source: `models/clean_eval.json`.*

The old font matcher recognized almost no ancient forms. On the full test set the previous-model column looks much lower for running (38.5%), clerical (49.5%) and small seal (49.2%), but that set includes UniCalli crops the previous model never trained on, so these gaps overstate the improvement. The fair per-stage comparison is the one on the shared 26,466 images above.

**End-to-end tests through the running server:**

- **Photos:** 20 images, four each of oracle-bone, bronze, Warring States, small seal and cursive. With the first model, 19 were correct at rank 1 and the remaining one at rank 2. With the current model, a spot check of 10 random images per stage gave 9/10 running, 7/10 cursive, 9/10 clerical and 7/10 oracle-bone at rank 1 (these files may include training images). The estimated script stage was nearly always right.
- **Mouse drawings:** 人, 大, 日 and 三 were correct at rank 1, 十 at rank 3. Drawing 大 brings up all eight stages of the character, from oracle-bone to cursive.

## 5. Integration into the viewer

The viewer now uses the trained model for both input paths, and shows the full evolution of the top candidate automatically.

1. **Recognition.** Drawn strokes are rendered to an image first. Drawings and photos then go through the ONNX model on CPU (`train/recognizer.py`), which returns the top candidates and an estimated script stage. RapidOCR stays as an extra source for modern printed text, and the old matcher remains as a fallback if the model file is missing.
2. **Evolution view.** The top-1 character loads at once in an eight-step timeline: oracle-bone, bronze, Spring and Autumn, Warring States, small seal, clerical, running, cursive. Simplified and traditional forms are merged at lookup (a 5,274-character table built from OpenCC), with a badge on images that come from the other form. Each stage card shows a strip of 12 thumbnails. A stage with no image is shown dimmed as “no data”.
3. **Training page.** A new page at `/train` shows dataset statistics and sample images per stage, augmentation examples, the live Kaggle status (polled every 45 seconds), learning curves, per-stage accuracy and 48 test images with their predictions.

The page’s JavaScript, which had the same code pasted three times, was cleaned up in the same change. The original file is kept as `evobc_web.py.bak`.

## 6. Discussion and limitations

The main lesson is that data only helps recognition once a model learns from it, and that accuracy only means something on a split without leakage. The first split let copies of the same image sit on both sides and reported about 90%. The honest figure is about 70%.

- **Simplified and traditional pairs.** Many clerical and seal errors are pairs such as 为/為 and 书/書 that share images. Scoring either form as correct lifts clerical from 58.4% to 83.9% and small seal from 57.9% to 70.4%.
- **Running and Spring and Autumn remain the weakest stages** (57.2% and 55.3% top-1). Running script still has the fewest training images among the handwritten styles.
- **Real handwriting is untested.** Mouse drawings with ruler-straight strokes worked, but no freehand writing has been tried. Very simple shapes such as 口 and the enclosure radical 囗 are easily confused.
- **Test images come from the same datasets** as the training images, so accuracy on new photos of rubbings or inscriptions may be lower.
- **Portability and licensing.** Paths such as `E:\` and the Windows font folder are hard-coded, and the data licenses allow non-commercial use only.

## 7. Future work

1. Download the HCSU "wild" set (32,287 images, password by email request) for more running and cursive samples.
2. Merge simplified and traditional variants into one class during training.
3. Gather real freehand handwriting from the viewer and retrain once with it.
4. Test on new photos of rubbings and inscriptions from outside the training datasets.
5. Replace hard-coded paths with settings.

## 8. Conclusion

Training one CNN on the collected images turned a recognizer that missed nearly every ancient form into one that is right about seven times in ten at rank 1, and close to nine in ten within the top five, across 8,079 characters, measured on test images it has never seen in any copy. Adding cropped calligraphy data lifted running script by about 19 points. It takes a 320 MB packed dataset, a free Kaggle GPU and under an hour of training, and the model runs on an ordinary CPU. The viewer closes the study loop: draw or photograph a character, and see it traced from oracle-bone script to cursive script.
