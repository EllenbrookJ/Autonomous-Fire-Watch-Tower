# Smoke detector

This notebook trains a model to spot smoke in photos from real fire tower cameras.

## Run it

1. Open `firetower_smoke_detector.ipynb` in Google Colab.
2. Turn on a GPU if you can. It also runs without one.
3. Run every cell from top to bottom.

The notebook downloads the photos itself. The saved run took a bit over an hour on a free Colab computer with no GPU.

## How it did

![Precision and recall curves for each model](../docs/images/precision_recall.png)

M0 is FireTower's original color rule. M1 and M2 are simpler machine learning models. M3 and M4 use a neural network, and they did best.

| Model | PR-AUC (higher is better) |
|---|---|
| M0 color rule | 0.518 |
| M1 logistic regression | 0.539 |
| M2 gradient-boosted trees | 0.546 |
| M2 random forest | 0.570 |
| **M3 neural network** | **0.723** |
| M4 neural network, two photos | 0.699 |

A random guess would score about 0.51.

## What it cannot do yet

The project set five goals, and this run did not fully meet any of them:

| Goal | Result so far |
|---|---|
| Every trained model clearly beats the color rule | 2 of 5 did |
| Best overall score (F1) of at least 0.74 | 0.673 |
| Confidence scores off by 0.05 or less on average | 0.063 |
| At the 0.80 alert level, most fires found within 5 minutes | 15% of fires |
| Under 100 milliseconds per photo on a GPU | Not tested on a GPU yet |

The model rarely catches smoke in the first two minutes, and it missed about 40% of the test fires. Only 100 of the 529 available fires were used, so there is room to improve.

## What comes next

Building out these models is the first half of the [roadmap](../README.md#roadmap). They become the detection step in the AI build, which is described in the [`AI`](../AI) folder.

## Photo credit

Photos courtesy of [HPWREN](https://www.hpwren.ucsd.edu/FIgLib/), University of California San Diego (CC BY-NC 4.0, non-commercial use only). HPWREN data is not meant to be used as a decision-making tool. The notebook shrinks the photos and draws detection boxes on some of them.

If you use this dataset, please also cite:

> Dewangan, A., et al. (2022). FIgLib & SmokeyNet: Dataset and deep learning model for real-time wildland fire smoke detection. *Remote Sensing, 14*(4), 1007.
