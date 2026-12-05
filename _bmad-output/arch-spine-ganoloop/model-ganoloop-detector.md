---
title: "GanoLoop detector: model, maths and training"
status: draft
created: "2026-12-04"
companion_of: arch-spine-ganoloop.md
sources:
  - https://docs.ultralytics.com/models/yolo26/
  - https://arxiv.org/abs/2606.03748
  - https://raw.githubusercontent.com/ultralytics/ultralytics/main/ultralytics/cfg/default.yaml
  - https://raw.githubusercontent.com/ultralytics/ultralytics/main/ultralytics/utils/tal.py
  - https://docs.ultralytics.com/reference/utils/loss
  - https://data.mendeley.com/datasets/s23jvbpnr3
---

# GanoLoop detector: model, maths and training

How the detector works, the maths it optimises, how we train it, how we score it, and how a field check turns into retraining. It's for M1 to build from and for whoever answers the judges' technical questions.

Every claim carries one of three tags: **[verified]** (read from the source on 4 Dec 2026), **[paper summary]** (from the YOLO26 paper, but taken from an extracted summary rather than the verbatim text) or **[from memory]** (not checked; confirm against the installed code).

## 1. What we use and why

| Choice | Value | Why |
|---|---|---|
| Task | Object detection: one box and one class per palm crown | We need *where* each palm is (for the 3D block and work orders), not just "this tile has disease" |
| Model | **YOLO26n** (`yolo26n.pt`), pretrained on COCO, fine-tuned on our data | Smallest current Ultralytics model. 38.9 ms per 640 image on CPU (ONNX), 2.4 M parameters, 40.9 mAP50-95 on COCO [verified, YOLO26 docs]. Fast enough for live detection on the demo laptop |
| Fallback model | **YOLO11n** (`yolo11n.pt`) | Same API and training command. Use it if the installed ultralytics has no YOLO26 weights |
| Library | `ultralytics` 8.4.x | The latest release we found was 8.4.216 (Nov 2026), from a download-stats site, not PyPI itself. Pin whatever installs |
| Classes | `0 = survey_negative_normal_palm`, `1 = ganoderma_affected_palm` | The dataset's own two classes [verified, Mendeley page]. `ml/convert_coco.py` remaps them to our indices, **0 = ganoderma, 1 = healthy** (`ml/ganoloop.yaml`); every label we write uses ours |
| Training approach | **Transfer learning**, not training from scratch | 1,128 training tiles is far too few to learn visual features from zero. COCO pretraining already gives edges, textures and shapes |

**In one line for the judges:** a COCO-pretrained YOLO26-nano detector, fine-tuned on 9,400 crowns labelled from field surveys, scored on plantation blocks it never saw. Every field check then becomes a new verified label for the next fine-tune.

## 2. The data, and what it means for the model

From the Mendeley page [verified]:
- **Dataset:** "UAV RGB Image Dataset for Object Detection of Ganoderma-Affected Oil Palm Trees", v2, DOI 10.17632/s23jvbpnr3.2. Bina Nusantara University (Indonesia). **License CC BY 4.0**, so the slides must cite it.
- **Images:** 1,352 RGB tiles, 640 × 640 px, cut from one August 2023 drone orthomosaic at about **0.0408 m/px**. Each tile covers 640 × 0.0408 ≈ **26 m × 26 m**.
- **Labels:** 9,400 crowns in COCO format: **722 ganoderma (7.7%)** and 8,678 survey-negative-normal.
- **Official splits:** 1,128 train, 106 val, 118 test, **split by geographically separate plantation blocks**. That makes the test score an honest "unseen estate block" score.
- "Survey-negative-normal" doesn't mean lab-confirmed healthy. Exact UTM coordinates, block IDs and palm IDs were removed from the public release.

What that means for the model:
1. **Crowns are large objects, not small ones.** A mature crown spanning about 8–12 m [from memory] covers roughly 200–300 px. YOLO26's small-object feature (STAL, section 4.3) hardly matters here. What does matter is that **crowns get cut off at tile edges**, so expect lower scores on partly visible crowns.
2. **The classes are badly imbalanced (7.7% positive).** A model that calls every palm healthy is still 92% "accurate". That's why we report recall and precision on the ganoderma class (section 6), not accuracy.
3. **Labels come from field surveys and are noisy.** Some "normal" palms are probably early infections. This is exactly the weakness the field-check loop corrects (section 7).
4. **The demo block must not leak into training.** Section 5.1 explains how.

## 3. How the network works

### 3.1 Data flow

```mermaid
flowchart LR
  IMG["RGB tile<br/>640×640×3"] --> BB["Backbone<br/>conv + BN + SiLU blocks"]
  BB --> P3["P3 features<br/>stride 8 → 80×80"]
  BB --> P4["P4 features<br/>stride 16 → 40×40"]
  BB --> P5["P5 features<br/>stride 32 → 20×20"]
  P3 & P4 & P5 --> NECK["Neck<br/>top-down + bottom-up feature fusion"]
  NECK --> O2M["One-to-many head<br/>(training signal; NMS at inference)"]
  NECK --> O2O["One-to-one head<br/>(NMS-free, ≤300 boxes)"]
```

- **Building block:** every convolution is followed by batch norm and the SiLU activation:
  $$y = \mathrm{SiLU}(\mathrm{BN}(W * x)),\qquad \mathrm{SiLU}(z) = z\,\sigma(z) = \frac{z}{1+e^{-z}}$$
  [from memory: the standard Ultralytics Conv block]
- **Three scales.** Predictions come from three feature maps with strides 8, 16 and 32. At 640 px that gives $80^2 + 40^2 + 20^2 = 6400 + 1600 + 400 = \mathbf{8400}$ candidate points per image. This matches the one-to-many head's output shape, $(N,\ n_c+4,\ 8400)$ [verified, YOLO26 docs].
- **Anchor-free boxes.** Each candidate point at grid centre $(c_x, c_y)$, on a level with stride $s$, predicts four distances $(l, t, r, b)$ to the box edges:
  $$x_1 = c_x - l\cdot s,\quad y_1 = c_y - t\cdot s,\quad x_2 = c_x + r\cdot s,\quad y_2 = c_y + b\cdot s$$
  [from memory: the Ultralytics `dist2bbox` decode]
- **Class scores.** Each point also gives one logit per class, turned into a probability with a sigmoid: $p_k = \sigma(z_k)$. That's two independent probabilities for our two classes, not a softmax.

### 3.2 What YOLO26 changed from YOLO11

| Change | YOLO11 | YOLO26 | Source |
|---|---|---|---|
| Box regression | **DFL**: each of the 4 distances is predicted as a distribution over $K=16$ bins, giving $4K$ outputs per point | **Direct regression** (`reg_max=1`): 4 numbers per point, trained with **L1 loss** | [verified, paper S3: "DFL is removed and direct regression with an L1 loss is used instead; the dfl field … now scales the L1 regression loss gain"] |
| Duplicate removal | Always NMS | **Two heads**: one-to-many (uses NMS) and one-to-one (NMS-free, up to 300 boxes). Both are trained | [verified, docs and paper] |
| Loss balancing | Fixed gains | **ProgLoss**: the loss weight moves from the one-to-many head to the one-to-one head over training | [paper summary] |
| Label assignment | TAL | TAL plus **STAL** for very small objects | [paper summary + tal.py] |
| Optimiser | SGD or AdamW (`auto`) | **MuSGD**: a mix of the Muon and SGD optimisers | [verified that it exists, no formula given] |

Removing DFL is why YOLO26n is smaller and faster on CPU. The paper says removing DFL alone takes YOLO11n from 2.6 M to 2.3 M parameters and from 6.5 to 5.2 GFLOPs [verified, paper intro].

## 4. The maths of training

Training minimises one loss over the training set by gradient descent. Each step is: run the network, **assign** predictions to ground-truth crowns (4.1), **score** the assigned predictions (4.2), then **update** the weights (4.4).

### 4.1 Which prediction is responsible for which crown (Task-Aligned Assignment)

For each ground-truth crown $g$ of class $k$, every candidate point $i$ inside the box gets an **alignment score**:
$$t_{i,g} = s_{i,k}^{\ \alpha}\cdot u_{i,g}^{\ \beta}$$
- $s_{i,k}$ is the predicted probability for class $k$.
- $u_{i,g}$ is the overlap between the predicted box and the crown, measured as CIoU clamped at 0 [verified, tal.py: `align_values = bbox_scores.pow(alpha) * overlap_values.pow(beta)`, overlap = CIoU].
- With $\beta = 6$, the score depends mostly on box overlap: a point has to locate the crown well before its class score counts.
- The top-$k$ points by $t$ become positives for that crown. A point claimed by two crowns goes to the one it overlaps most.

**Soft targets.** A positive point's class target isn't 1. It's the alignment score, normalised so the best point for each crown gets that crown's best IoU [verified, tal.py `_forward`]:
$$\hat t_{i,g} = \frac{t_{i,g}}{\max_j t_{j,g}}\cdot \max_j u_{j,g}$$
So the class target already reflects how good the box is.

**Parameter values.** The installed code is the truth, so log the values the trainer actually uses.
- The code's constructor defaults are `topk=13, alpha=1.0, beta=6.0` [verified, tal.py], but the loss may pass other values in.
- The paper uses `topk=10` for the one-to-many head, and `topk=7` followed by `topk2=1` for the one-to-one head, giving exactly one prediction per crown [paper summary].

**STAL** (small-target assignment) only matters for boxes smaller than one stride. In the code, any ground-truth side shorter than `stride_val` (16 px by default) is enlarged to 16 px when picking candidates [verified, tal.py]. Our crowns are about 200 px, so **STAL does nothing on our data**.

### 4.2 The loss

For each head $h \in \{\text{o2m}, \text{o2o}\}$:
$$\mathcal{L}_h = \lambda_{box}\,\mathcal{L}_{IoU} + \lambda_{cls}\,\mathcal{L}_{cls} + \lambda_{l1}\,\mathcal{L}_{L1}$$

**Classification: binary cross-entropy with soft targets**, averaged over all 8400 points and both classes. Points that aren't positives have target 0.
$$\mathcal{L}_{cls} = -\frac{1}{\sum \hat t}\sum_{i,k}\Big[\hat t_{i,k}\log\sigma(z_{i,k}) + (1-\hat t_{i,k})\log\big(1-\sigma(z_{i,k})\big)\Big]$$
[from memory: BCE-with-logits in Ultralytics `v8DetectionLoss`. The YOLO26 paper doesn't restate the class loss, so check `loss.py` in the installed version.]

**Box overlap: CIoU loss** on positive points, weighted by $\hat t$:
$$\mathcal{L}_{IoU} = 1 - \mathrm{CIoU},\qquad \mathrm{CIoU} = \mathrm{IoU} - \frac{\rho^2(\mathbf{b},\mathbf{b}^{gt})}{c^2} - \alpha_v v$$
$$v = \frac{4}{\pi^2}\Big(\arctan\frac{w^{gt}}{h^{gt}} - \arctan\frac{w}{h}\Big)^2,\qquad \alpha_v = \frac{v}{(1-\mathrm{IoU}) + v}$$
- $\rho$ is the distance between the two box centres, and $c$ is the diagonal of the smallest box enclosing both.
- So CIoU penalises poor overlap, centres that are far apart, and mismatched shapes. [CIoU as the box term: verified from the Ultralytics loss reference ("CIoU plus DFL, with L1 used instead of DFL when reg_max ≤ 1"). The formula is the standard CIoU definition, from memory.]

**Box distances: L1** on the four predicted distances. This replaces DFL in YOLO26 [verified, paper S3]:
$$\mathcal{L}_{L1} = \sum_{d\in\{l,t,r,b\}} |\hat d - d^{gt}|$$

**Default gains:** `box = 7.5`, `cls = 0.5`, `dfl = 1.5`. In YOLO26 the `dfl` gain scales the L1 term [verified, default.yaml]. Leave them at the defaults.

**ProgLoss** blends the two heads with a weight that changes each epoch [paper summary, not verbatim]:
$$\mathcal{L}_{total} = a(t)\,\mathcal{L}_{o2m} + \big(1-a(t)\big)\,\mathcal{L}_{o2o},\qquad a(t) = \max\!\Big(1-\tfrac{t}{\max(E-1,1)},\,0\Big)(a_0 - a_1) + a_1$$
- The weights go from (0.8, 0.2) at the start to (0.1, 0.9) at the end, where $t$ is the current epoch and $E$ the total number of epochs.
- In plain words: learn from the generous one-to-many signal early, then hand over to the NMS-free head.

### 4.3 Why this suits our problem

- **Soft targets and the CIoU-heavy alignment** reward boxes that fit the crown. Crown position drives everything we build on (3D placement, neighbour radius, palm matching across surveys).
- **Two independent class probabilities** mean a box can score low on both classes. Those are the low-confidence palms worth a field check.

### 4.4 The optimiser

Leave `optimizer=auto` and **record what it picked from the training log**.
- The ultralytics option list includes `MuSGD` [verified, default.yaml].
- The paper describes MuSGD as a weighted mix of the Muon update (whose step is orthogonalised with Newton–Schulz iterations) and the plain SGD update, with SGD alone for 1-D parameters. The mixing weights saved in the released checkpoints are about 0.45–0.50 for Muon and 0.50–0.60 for SGD [paper summary]. No closed-form formula was in the text we read, so don't present one.
- Plain SGD with momentum, which is the fallback either way:
  $$m_{t} = \mu\, m_{t-1} + \nabla_\theta \mathcal{L},\qquad \theta_{t} = \theta_{t-1} - \eta_t\,(m_t + \lambda\theta_{t-1})$$
- Default values: `lr0 = 0.01`, `lrf = 0.01` (final LR = lr0 × lrf), `momentum = 0.937`, `weight_decay = 0.0005`, `warmup_epochs = 3` [verified, default.yaml].

## 5. Training recipe (M1)

### 5.1 Splits: freeze them before the first training run (spine AD-8)

| Split | Tiles | Used for |
|---|---|---|
| train | official train (1,128) | weights |
| val | official val (106) | early stopping, choosing the confidence threshold |
| **demo** | about 9–12 tiles **from the official test split**, picked to contain ganoderma | the live demo block, and the source of simulated field checks |
| **eval** | official test minus the demo tiles (about 106) | **the only score we show** |

Demo tiles are kept out of eval because v1 trains on their field labels (section 7). If they stayed in eval, v1's score would be inflated. Write the tile IDs to `ml/splits.json` and commit it.

### 5.2 Command

```python
from ultralytics import YOLO
model = YOLO("yolo26n.pt")            # falls back to "yolo11n.pt"
model.train(
    data="ml/ganoloop.yaml",          # 2 classes, paths from splits.json
    imgsz=640,                        # tiles are already 640: no resizing, so the 0.0408 m/px scale is kept
    epochs=80, patience=20,           # stop early if val stops improving
    batch=32,                         # use 16 if GPU memory runs out
    flipud=0.5, fliplr=0.5,           # top-down drone view, so vertical flips are valid
    seed=0, deterministic=True,
    project="models", name="v0",
)
```
- Leave every other setting at its default.
- `degrees` stays 0: rotating an image also makes its axis-aligned boxes too large.
- Mosaic stays on (`mosaic=1.0`, switched off for the last 10 epochs).

**Class imbalance.** If ganoderma recall on val stays under about 0.6 after the first run, **oversample** the tiles that contain ganoderma by listing them two or three times in the train image list. That needs no code change. [ASSUMPTION: the ultralytics detection loss has no per-class weight setting. Check before choosing a different fix.]

**Compute.**
- On a free Colab or Kaggle T4, 1,128 tiles × 80 epochs at 640 should take well under an hour [from memory, not timed].
- On the demo laptop's CPU, detection is about 40 ms per tile with ONNX at 640 [verified, YOLO26 docs, Xeon CPU]. Expect a few hundred ms per tile with plain PyTorch.

### 5.3 Detecting on the demo block

- If the demo block is several tiles stitched together into one image, run `predict` with `imgsz` equal to the stitched size (for example 1920 for 3 × 3 tiles). Don't resize it down to 640. The network has no fixed input size, so keeping the pixel scale keeps crowns at the size it was trained on.
- Or run tile by tile, offset each tile's boxes by its position, and merge.
- Use the default one-to-many head with NMS (`iou = 0.5` at prediction time [verified, default.yaml comment]). The NMS-free head (`nms=False`) also works and gives at most 300 boxes [verified, docs]. Pick one and use it everywhere.
- **One class per crown:** NMS runs across classes (`config.NMS_AGNOSTIC`), in `detect()` and in every scoring run. Class-aware NMS let the model keep a healthy box and a weak ganoderma box on the same crown, which the store imported as two palms. This picks the higher-scoring class per crown; §9 plans a cost-aware rule to replace it.
- The output is written as `detections.json`, with class names mapped to the app's labels: `ganoderma_affected_palm` → `ganoderma`, `survey_negative_normal_palm` → `healthy`.

## 6. How we score it, and what we show

All scores are on **eval tiles only**, using `model.val(split=...)`, and saved to `models/<v>/metrics.json`.

**Score the input the app sees.** `score()` in `backend/retrain.py` runs `val()` at 640 px with `rect=False`, `iou=NMS_IOU`, NMS across classes (`agnostic_nms`, §5.3), and `conf=MIN_CONF` for recall and precision. Ultralytics' default rect batching letterboxes each 640 tile to 672 px, an input `detect()` never gets. Under that padding v0 scored ganoderma recall 1.00. At 640 px it scores 0.82, and 0.76 with one class per crown: many of v0's ganoderma hits were weak second boxes on crowns it called healthy. When the scorer changes, `python ml/rescore.py <v> "<why>"` re-scores a version from its existing weights and records why in `rescore_note`.

- **A detection counts as correct** (true positive) if its box overlaps an unmatched ground-truth crown of the same class with IoU ≥ 0.5.
- **Precision and recall for the ganoderma class:**
  $$P = \frac{TP}{TP+FP},\qquad R = \frac{TP}{TP+FN}$$
- **AP50:** the area under the precision–recall curve for the class, as the confidence threshold sweeps from 1 to 0. Ultralytics interpolates it at 101 recall points [from memory]. **mAP50** averages AP50 over both classes. **mAP50-95** averages it over IoU thresholds 0.50, 0.55, …, 0.95.

**What goes on the slide:** ganoderma recall, ganoderma precision, ganoderma AP50, and mAP50 alongside.
- The 69–74% in the literature is **classification accuracy** on other datasets [research doc]. It is a different metric, so show our number next to it and say so out loud.

**Picking the confidence threshold (`MIN_CONF`).**
- Missing an infected palm costs far more than one wasted field visit.
- So choose the threshold on **val** as the highest one that still gives **ganoderma recall ≥ 0.80**, and accept the lower precision. [ASSUMPTION: 0.80 is our target, not an industry figure.]
- This is the core argument for the loop: **the field check removes false positives, so we can afford to run the detector for high recall.** Without the loop, the same threshold would just send gangs to too many healthy palms.
- §9 plans to make this explicit: a per-crown ganoderma threshold chosen on val from the cost of a missed palm.

## 7. Retraining from field checks (one demonstrated cycle)

```mermaid
flowchart LR
  V0["v0 detects demo block"] --> FLAG["suspected palms → work order"]
  FLAG --> FC["field check:<br/>infected / not_infected + severity"]
  FC --> EXP["label export<br/>(YOLO .txt per demo tile)"]
  EXP --> FT["fine-tune v0 → v1<br/>train + exported labels"]
  FT --> SCORE["score v1 on the same eval tiles"]
  SCORE --> SWAP["activate v1 (spine AD-7)<br/>re-survey the block (AD-12)"]
```

**1. Turning field checks into labels.**
- For every demo tile with at least one field check, write one YOLO label file. Each line is the class followed by the normalised box centre $(x_c, y_c)$ and size $(w, h)$, each divided by 640.
- Class rule (class indices from `ml/ganoloop.yaml`: 0 = ganoderma, 1 = healthy):
  - field result `infected` → `0`
  - field result `not_infected` → `1`
  - **palm not checked → its current AI class**, kept only if its confidence is at least `MIN_CONF`. Under §9's rule this changes (§9.5).
- **Every crown in a tile must have a label.** YOLO treats any crown without a label as background, which would teach the model to ignore real palms.

**2. Simulated field checks in the demo.** The "gang's" answers come from the dataset's own labels for the demo tiles. The pitch has to say so.

**3. The fine-tune.**
- Start from v0's weights. Train on **the original train set plus the exported tiles**, so the model doesn't forget what it learned. The new tiles can be listed 3× to give them weight.
- A short run: `epochs = 10–15` and `lr0 = 0.001` (a tenth of the default), so it adjusts the model instead of resetting it. Measured: 12 epochs plus scoring took **229 s** on the demo laptop's RTX 4050, inside the 5-min live bound. Still too long on a CPU, which is why the pre-run v1 exists (spine AD-7).
- `optimizer="AdamW"` must be explicit, because `"auto"` ignores `lr0`. Explicit also drops auto's zero bias warmup and 0.9 momentum, so `config.RETRAIN_RECIPE` sets `warmup_bias_lr=0.0` and `momentum=0.9` back. Without them the biases start at lr 0.1.

**4. What to claim, honestly.**

**Measured** (pre-run v1, eval tiles, at `MIN_CONF`, both versions scored the same way, §6):

| ganoderma on eval (51 infected palms) | v0 | v1 |
|---|---|---|
| Recall | 0.76 (39 of 51) | **0.96 (49 of 51)** |
| Precision | 0.95 (2 false alarms) | 0.94 (3 false alarms) |
| AP50 | 0.754 | 0.966 |
| mAP50 (both classes) | 0.824 | 0.931 |

- **Do show:**
  - Labels from the field went into training, the model version changed, and the palm's status and map updated.
  - v0 next to v1 on the **eval** tiles, read from `metrics.json`.
- **The claim that holds:** *"One cycle of 9 field-checked tiles took ganoderma recall on held-out tiles from 0.76 to 0.96: 10 more of 51 infected palms found, for 1 more false alarm."*
  - Say it with its limits:
    - It is one cycle, measured on 51 palms, so one palm moves recall by 0.02.
    - The field answers were simulated from the dataset's own labels (§7.2).
  - The 9 tiles and the eval tiles come from the same area of the dataset. That is the point of the loop: **local, verified labels make the model better on that estate.** It does not show the gain carries over to a different estate.
- **Don't claim:**
  - That the model improves in general or on another estate.
  - Results *on the demo tiles*, because v1 was trained on them.
  - Anything from v0's earlier "recall 1.00". That number came from ultralytics padding tiles to 672 px, an input the app never gets (§6).
- **Roadmap, not a result:** improvement over many cycles and across estates.

## 8. Rules elsewhere in the app that depend on this model

**Neighbour risk (spine AD-10).** Distance between palms in metres:
$$d_{ij} = g\sqrt{(c_{x,i}-c_{x,j})^2 + (c_{y,i}-c_{y,j})^2}$$
- $g = 0.0408$ m/px.
- A palm is at risk if $d_{ij} \le R$ to any suspected or confirmed palm $j$. $R$ is about 9 m, one palm spacing [ASSUMPTION: check against crown spacing measured on the tiles].

**Re-survey matching (spine AD-12).** Each new detection matches the nearest existing palm when $d \le R/2$ (about 4.5 m, roughly 110 px). Match greedily by distance, so each palm is used at most once. A full optimal matching (Hungarian algorithm) isn't needed at about 7 palms per tile.

**Severity is never predicted.** The model outputs only the two classes. Severity comes only from the field check (spine INV-1).

## 9. Planned: a cost-aware ganoderma decision per crown

**Status:** built in G-27 behind `config.DECISION_RULE`. The live rule stays §5.3's (`"argmax"`): one class per crown, the higher score wins. See §9.3 "Measured" for why.

### 9.1 Why

- The live rule compares a crown's two scores with each other and keeps the higher one. That quietly treats a missed infected palm and a wasted field visit as equally bad.
- They aren't. A missed palm keeps spreading the fungus and loses its yield; a wasted visit costs a gang a few minutes. The loop's whole argument (§6) is to run the detector for recall and let the field check remove false alarms.
- So the decision for each crown should come from **that crown's own ganoderma score**, measured against a bar set by the cost ratio. No class is hard-coded to win. The same weights and the same image always give the same answer.

### 9.2 The rule

For each crown, take both class scores, $s_g$ (ganoderma) and $s_h$ (healthy), and:

1. **Is there a crown?** Yes if $\max(s_g, s_h) \ge$ `MIN_CONF`. `MIN_CONF` now gates crown presence only, not the class.
2. **Which class?** Ganoderma if $s_g \ge T$, otherwise healthy. $T$ belongs to the model version (§9.3).
3. **`conf`** on the detection is the chosen class's score: $s_g$ for ganoderma, $s_h$ for healthy.

On the eval crown from §6 (healthy 0.745, ganoderma 0.259): with $T = 0.2$ it becomes suspected, so the field check decides; with $T = 0.3$ it stays healthy.

**Scores are not probabilities.** $s_g$ and $s_h$ come from two independent sigmoids (§3.1). They don't sum to 1 and aren't calibrated. So $T$ isn't derived from a formula; it is picked by measuring cost on val (§9.3).
- For calibrated probabilities the textbook threshold would be $T = \frac{c_{FP}}{c_{FP}+c_{FN}} = \frac{1}{1+r}$. Use it only as a sanity check on the picked value.

### 9.3 Choosing T: per version, on val, by cost

Write $r = c_{FN}/c_{FP}$: how many wasted field visits one missed infected palm is worth.

1. Run the shared post-processing (§9.4) over the **val** tiles and match crowns to ground truth the way §6 does: IoU ≥ 0.5, one ground-truth crown per prediction.
2. For each $T$ on a grid from 0.05 to 0.60 in steps of 0.01, count $FN(T)$ (missed ganoderma) and $FP(T)$ (healthy crowns called ganoderma), and compute $\mathrm{cost}(T) = r \cdot FN(T) + FP(T)$.
3. **Pick $T$:** take every grid value whose cost is within 5% of the minimum, and use the **median** of that set. This guards against the cliff the old MIN_CONF rule fell off (it picked 0.819 and eval recall dropped to 0.43). [ASSUMPTION: 5% and the median are enough with about 62 val palms; check the cost curve before trusting it.]
4. Report val recall at $T$ alongside, against the 0.80 target, the same way `min_conf_note` works today.
5. Write `t_ganoderma`, `cost_ratio`, `decision_rule` and a summary of the val cost curve into the version's `metrics.json`.

**$T$ is refit for every version.** v0 hedges, with weak second ganoderma boxes, while v1 commits, so their scores sit in different places. `detect()` reads the active version's `t_ganoderma` from its `metrics.json`, never from `config.py`. $r$ is a tunable in `config.py`; $T$ is a fitted value that lives with the weights (spine AD-7). `ml/rescore.py` fits $T$ for v0 and v1 without retraining.

**Measured (G-27, eval, 51 infected palms, $r = 10$):**

| | T | Recall: argmax → cost | False alarms: argmax → cost |
|---|---|---|---|
| v0 | 0.07 | 0.76 → 0.92 (39 → 47) | 2 → 5 |
| v1 | 0.05 | 0.96 → 0.98 (49 → 50) | 3 → 13 |

- **v0:** the rule does its job: 8 more infected palms for 3 more field visits.
- **v1:** T from val doesn't transfer. v1 was fine-tuned on demo tiles from the eval area, so on eval every infected palm scores $s_g \ge 0.33$. Val is other blocks, where 4 of 62 infected palms still score $s_g$ 0.02–0.06, and $r = 10$ pulls T down to catch them. On eval that only flags healthy palms with $s_g$ 0.05–0.28. Resampling val tiles still picks 0.05 in 201 of 300 runs: it is the distribution shift, not sampling luck.
- **Rule:** a T fitted on val is valid only for a version that hasn't trained on the estate it is used on. After a field-check fine-tune, T must come from held-out field checks of that estate (roadmap). Until then that version runs `"argmax"`.

**The value of $r$ is unsourced.** The research doc has industry losses (about RM1.5bn a year, and 20–60% FFB loss at 14% infection) but no cost per missed palm or per field visit. [ASSUMPTION: $r = 10$ as a placeholder.] Report $T$, eval recall, eval precision and false alarms per 51 palms for $r \in \{2, 5, 10, 20\}$, so the slide can show the trade-off whatever $r$ M4 sources.

### 9.4 One post-processing path for `detect()` and `score()`

`detect()` and the scorer drifted apart twice on 5 Dec: the 672 px padding and class-aware NMS (§6). This rule must not become the third time.

- **One function**, `crowns(result, t_ganoderma) -> list[Crown]` (`Crown` holds box, $s_g$, $s_h$, class and conf). Both `detect()` and `score()` call it. Neither re-implements any part of the decision.
- **Getting both scores per crown:** run `predict()` with class-aware NMS (`agnostic_nms=False`) and a low score floor (`conf=0.01`), so each crown keeps its box from each class. Then group boxes across classes with IoU ≥ `NMS_IOU` into one crown:
  - $s_g$ = the best ganoderma score in the group (0 if there is none), and $s_h$ likewise.
  - The crown's box is the box of its highest-scoring member.
  - [ASSUMPTION: YOLO26's one-to-one head returns both class boxes for one crown. Observed: v0 gave healthy 0.745 and ganoderma 0.259 on one crown of eval tile `P6G_T000073`. Confirm on a few tiles first.]
- **The scorer stops using `val()` for recall and precision.** It runs `crowns()` over the eval tiles at 640 px and matches to ground truth itself. AP50 and mAP50 can stay on `val()`: they sweep every threshold, so $T$ doesn't affect them. Label them as such.
- **`MIN_CONF` is applied once, inside `crowns()`.** `store.import_survey` currently re-checks `conf >= MIN_CONF` before marking a palm suspected ([store.py](../../backend/store.py)). That check must go: it would quietly turn ganoderma crowns with $s_g < $ `MIN_CONF` back into healthy palms. The store trusts `cls`.

### 9.5 Effects on the loop

| Loop step | What changes | What to watch |
|---|---|---|
| Census and work orders (G-08, G-12) | More palms are suspected as $r$ rises, so there are more field visits. Rank suspected palms by $s_g$ for visit order | Show the visit load next to recall: for example, "3 more infected palms found for 8 more visits" |
| Neighbour risk (AD-10) | More suspected palms seed more at-risk neighbours | The at-risk count grows faster than the suspected count. Check that the action plan stays readable |
| Field check (G-11) | Unchanged: the gang's verdict overrides the AI | None |
| Label export (§7.1, G-18) | Unchecked low-score "ganoderma" crowns would go into training as ganoderma: label noise | **Export a tile only when every ganoderma crown in it has been field-checked.** Healthy crowns nobody checked keep "healthy". Skip other tiles this cycle |
| Retrain and swap (G-19, G-20) | The new version gets its own $T$, fitted on val at scoring time | None: `metrics.json` carries it |
| Re-survey and trend (AD-12, G-17) | A palm can flip status because $T$ changed between versions, not because the disease changed | The trend view names each survey's model version and $T$ |

### 9.6 Fallback and rollout

- **`config.DECISION_RULE = "argmax" | "cost"`.** `argmax` is today's rule, NMS across classes. `cost` is this design. Both run through `crowns()`, so switching back is one value and nothing else changes.
- Keep `argmax` live until the cost rule's eval numbers for v0 and v1 are in `metrics.json` and the demo loop has run once on them. [ASSUMPTION: this lands after the Friday 21:00 merge, so demo day must be able to fall back.]
- **Tests:**
  - `crowns()` on synthetic boxes: two classes on one crown, one class only, two separate crowns, and a box under the floor.
  - Picking $T$ on a synthetic cost curve with a plateau.
  - The store keeps a ganoderma crown whose $s_g$ is below `MIN_CONF` as suspected.
  - `detect()` and `score()` produce the same classes on one tile.

### 9.7 Open questions

- **The value of $r$.** Who: M4, from sourced estates or extension figures. Until then the placeholder, with the sensitivity table.
- **Showing both scores to the gang** (for example "ganoderma 0.26 / healthy 0.75" on the work order). Leaning: defer. It would add a field to `contracts.Detection` and `types.ts` (AD-3), and `conf` already carries the score that decided the class.
- **Calibration** (temperature scaling on val) would make the scores probabilities and $T \approx 1/(1+r)$ meaningful. Leaning: not this weekend. The cost sweep doesn't need it.

## 10. Open items for M1

- [ ] Confirm `yolo26n.pt` loads in the installed ultralytics. If not, switch to `yolo11n.pt`. In that case the box loss is CIoU plus DFL instead of CIoU plus L1, and section 4.2's L1 term becomes DFL.
- [ ] Read `loss.py` in the installed version to confirm the classification loss (BCE) and the TAL `topk`, `alpha` and `beta`. Note the values in `metrics.json`.
- [ ] Check the dataset card and data dictionary for tile positions, which decide whether the demo block can be stitched (spine open question).
- [ ] Measure crown size in pixels and crown spacing on 5 tiles, then set `R` and update section 8.
- [ ] After v0 is trained: fill `metrics.json`, pick `MIN_CONF` on val, and send the numbers to M4 for the slide.

## Sources

- [Ultralytics YOLO26 docs](https://docs.ultralytics.com/models/yolo26/): architecture summary, model sizes, CPU speeds, the two heads.
- [Jocher et al., "Ultralytics YOLO26: Unified Real-Time End-to-End Vision Models", arXiv:2606.03748](https://arxiv.org/abs/2606.03748): DFL replaced by L1, dual-head TAL, ProgLoss, STAL, MuSGD.
- [ultralytics `default.yaml`](https://raw.githubusercontent.com/ultralytics/ultralytics/main/ultralytics/cfg/default.yaml): default hyperparameters and loss gains.
- [ultralytics `tal.py`](https://raw.githubusercontent.com/ultralytics/ultralytics/main/ultralytics/utils/tal.py): the alignment metric, target normalisation, STAL stride clamp.
- [Ultralytics loss reference](https://docs.ultralytics.com/reference/utils/loss): CIoU plus DFL, or L1 when `reg_max ≤ 1`.
- [Mendeley dataset s23jvbpnr3 v2](https://data.mendeley.com/datasets/s23jvbpnr3): licence, classes, counts, splits, GSD.
- [Research doc](../research-ganoderma-closed-loop/research-ganoderma-closed-loop.md): the 69–74% accuracy figures from the literature.
