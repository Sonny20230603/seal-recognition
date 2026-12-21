# Learning Character Evolution: A CNN Recognizer for Oracle-Bone to Cursive Chinese Scripts

December 21, 2026

## Abstract

A single convolutional classifier trained on about 300,000 historical character images now recognizes 8,079 Chinese characters with 89.8% top-1 and 97.2% top-5 accuracy on 24,000 held-out images. It replaces a font-template matcher that recognized almost no ancient forms (0 to 3% per script stage). The model was trained in about 50 minutes on a free Kaggle GPU and runs on CPU inside a local study viewer. After recognition, the viewer shows the character’s full evolution from oracle-bone script to cursive script.

## 1. Introduction

The goal of this project is a study tool that compares one Chinese character across its historical scripts: oracle-bone script, bronze script, Spring and Autumn and Warring States scripts, small seal, clerical, running and cursive script. Seeing the forms side by side makes it easier to understand how a character was built and how it changed.

The local viewer (`evobc_web.py`, served at 127.0.0.1:8765) already displayed these stages from downloaded datasets. Its weak point was recognition. A user could draw a character or upload a photo, but matching relied on RapidOCR plus a 32×32 shape comparison against Windows font renderings. Modern fonts look nothing like oracle-bone or cursive forms, so ancient inputs were almost never recognized.

The diagnosis was simple: the collected images were used only for display, not for recognition. A sibling project on small seal recognition had already shown the fix, moving from 55% with font matching to about 90% with a trained CNN. This report applies the same idea to all script stages at once.

## 2. Data

The training set covers 8,079 characters and about 300,000 images, drawn from three sources already on the local machine.

| Source | Script stages covered | License |
| --- | --- | --- |
| [EVOBC](https://huggingface.co/datasets/HaisuGuan/EVOBC) (Data-CN and Data-EN, about 5 GB each) | Oracle-bone, bronze, Spring and Autumn, Warring States, small seal, clerical | CC BY-NC-SA 4.0 |
| [CursiveChineseCalligraphyDataset](https://github.com/nccuviplab/CursiveChineseCalligraphyDataset) | Cursive (training, validation and test splits) | MIT |
| [UniCalli dataset](https://huggingface.co/datasets/TSXu/UniCalli_dataset) | Five calligraphy styles, including running and cursive | CC BY-NC-ND 4.0 |

Approximate image counts by stage: cursive 106,000, Warring States 60,000, modern font renderings 40,000, oracle-bone 33,000, bronze 33,000, and running script only 1,954. EVOBC’s `List_of_EVOBC.json` supplied the character and era label for each ancient image.

Preprocessing ran locally. Each image was converted to grayscale, cropped to the ink, normalized to consistent dark-on-light polarity and resized to 64×64. Characters with too few samples were dropped. The result was split into training and validation sets and packed into one 320 MB `data.npz` file with a `labels.json` label map, instead of uploading over 10 GB of raw archives. Because of the non-commercial licenses, the packed data was uploaded to Kaggle only as a private dataset (`hanja-evolution-64`).

## 3. Method

**Model.** One ResNet-style convolutional classifier takes a 64×64 grayscale image and outputs scores over all 8,079 characters. A single model for all stages was chosen over one model per stage, because the viewer does not know the script of an input in advance. The predicted stage is estimated separately and shown as a hint, for example “estimated script: oracle-bone”.

**Augmentation.** Each training image was randomly rotated, thickened or thinned, blurred, and in some cases redrawn as thin, handwriting-like strokes. The last one narrows the gap between scanned rubbings and lines drawn with a mouse on the viewer’s canvas.

**Training.** The local PC has an Intel i7-8700 CPU, 24 GB of RAM and no NVIDIA GPU, so training moved to a free Kaggle GPU notebook. The kernel (`kaggle_kernel/train_hanja.py`) was pushed with the Kaggle CLI and trained for 30 epochs at about 1 minute 45 seconds per epoch, roughly 50 minutes in total. Each epoch logged training loss, training accuracy, validation top-1 and top-5, and per-stage accuracy with short explanations, so the run could be followed live as a study aid. The trained weights were exported to both PyTorch (`model.pt`) and ONNX (`model.onnx`) and downloaded back to `E:\Hanjaproject\models\`.

## 4. Results

On 24,000 held-out images, the trained model reached 89.8% top-1 and 97.2% top-5 accuracy over 8,079 characters. Accuracy climbed fast after warm-up: 1.0% top-1 after epoch 1 and 11.2% after epoch 2, before reaching its final level by epoch 30.

![Training lifted top-1 accuracy from under 3% to 44-96% on every script stage](accuracy_by_stage.png)

*Top-1 accuracy per stage, 300 held-out images per stage. Grey: old font matching. Blue: trained CNN. Source: `models/compare.json`.*

The old font matcher recognized almost no ancient forms, so the gain is close to the full CNN score on every stage. Clerical (48%, top-5 100%) and running script (44%, top-5 71%) are the two outliers, discussed in section 6.

**End-to-end tests through the running server:**

- **Photos:** 20 images, four each of oracle-bone, bronze, Warring States, small seal and cursive. 19 were correct at rank 1, and the remaining one was correct at rank 2. The estimated script stage was nearly always right.
- **Mouse drawings:** 人, 大, 日 and 三 were correct at rank 1, 十 at rank 3. Drawing 大 brings up all eight stages of the character, from oracle-bone to cursive.

## 5. Integration into the viewer

The viewer now uses the trained model for both input paths, and shows the full evolution of the top candidate automatically.

1. **Recognition.** Drawn strokes are rendered to an image first. Drawings and photos then go through the ONNX model on CPU (`train/recognizer.py`), which returns the top candidates and an estimated script stage. RapidOCR stays as an extra source for modern printed text, and the old matcher remains as a fallback if the model file is missing.
2. **Evolution view.** The top-1 character loads at once in an eight-step timeline: oracle-bone, bronze, Spring and Autumn, Warring States, small seal, clerical, running, cursive. A stage with no image is shown dimmed as “no data”.
3. **Training page.** A new page at `/train` shows dataset statistics and sample images per stage, augmentation examples, the live Kaggle status (polled every 45 seconds), learning curves, per-stage accuracy and 48 test images with their predictions.

The page’s JavaScript, which had the same code pasted three times, was cleaned up in the same change. The original file is kept as `evobc_web.py.bak`.

## 6. Discussion and limitations

The main lesson is that data only helps recognition once a model learns from it. The same images that were only displayed before now carry the recognizer to 85 to 96% on most stages.

- **Clerical script is under-scored, not under-learned.** Most clerical errors were simplified and traditional pairs such as 为/為 and 书/書. The dataset files the same clerical image under both characters, so either answer counts as half wrong. Its top-5 accuracy of 100% supports this reading.
- **Running script is genuinely weak.** It had only 1,954 training images, far fewer than any other stage, and reached 44% top-1 and 71% top-5.
- **Real handwriting is untested.** Mouse drawings with ruler-straight strokes worked (人, 大, 日 and 三 at rank 1, 十 at rank 3), but no freehand writing has been tried yet. Very simple shapes such as 口 and the enclosure radical 囗 are easily confused.
- **Validation is in-distribution.** Held-out images come from the same datasets as the training images, so accuracy on new photos of rubbings or inscriptions may be lower.
- **Portability and licensing.** Paths such as `E:\` and the Windows font folder are hard-coded, the project is not under version control, and the data licenses allow non-commercial use only.

## 7. Future work

1. Collect more running-script samples, the weakest stage, for example from the HCSU dataset that is not yet downloaded.
2. Merge simplified and traditional variants into one class, or score either form as correct, so clerical accuracy is measured fairly.
3. Gather real freehand handwriting from the viewer and retrain once with it.
4. Test on new photos of rubbings and inscriptions that come from outside the training datasets.
5. Put the project under git and replace hard-coded paths with settings. Retraining only needs the `kaggle_kernel` folder pushed again.

## 8. Conclusion

Training one CNN on the collected images turned a recognizer that missed nearly every ancient form into one that is right about nine times in ten across 8,079 characters. It took a 320 MB packed dataset, a free Kaggle GPU and under an hour of training, and the model runs on an ordinary CPU. The viewer now closes the study loop: draw or photograph a character, and see it traced from oracle-bone script to cursive script. The next gains will come from more running-script data, fair handling of simplified and traditional variants, and real handwriting.
