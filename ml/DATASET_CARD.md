# Dataset card: BumpAhead camera model

The camera model is trained and tested on public data only (decisions D16 and D17). This card says
what each dataset is, how it is used, and what it cannot tell us. Counts come from the
`ml/data/*_summary.json` files written by the prepare scripts.

## Classes

| Id | Class | RDD2022 labels mapped to it |
|---|---|---|
| 0 | pothole | D40 |
| 1 | crack | D00 (longitudinal), D10 (transverse), D20 (alligator) |

Every other label is dropped (RDD2022 India: D44, D01, D11, D43, D50 and others; China_MotorBike:
"Repair"). Images left with no box stay in as background images, so the model also sees roads
that should give no detection, including patched tar ("Repair").

## 1. RDD2022 India: training and validation

- **Source:** Arya et al. (2022), RDD2022, figshare
  [doi:10.6084/m9.figshare.21431547](https://doi.org/10.6084/m9.figshare.21431547); paper
  [arXiv:2209.08538](https://arxiv.org/abs/2209.08538).
- **Licence:** CC BY-SA 4.0 (sekilab/RoadDamageDetector licence section, checked by the owner
  14 Dec 2026). ShareAlike: a relabelled copy we publish must also be CC BY-SA 4.0.
- **File check:** the release zip matched figshare's MD5 `b62bd51d2ffcfaa76c60f234f0cc2bb3`.
- **Capture:** phone on a car windshield, Indian roads, 720 × 720.
- **Use:** 7,706 labelled images (India/train). Split 85/15 in contiguous blocks of 50 sorted file
  names (seed 42), because neighbouring frames come from one drive and look alike.

| Split | Images | Pothole boxes | Crack boxes | Images with no box |
|---|---|---|---|---|
| train | 6,506 | 2,689 | 3,127 | 3,768 |
| val | 1,200 | 498 | 517 | 715 |

## 2. RDD2022 China_MotorBike: training and held-out test

- **Source and licence:** the same RDD2022 release and licence as above.
- **Capture:** camera on a motorbike, 512 × 512. The closest public match to a handlebar view.
- **Use:** 1,977 labelled images, split 70/30 in blocks of 50. The 70 % joins training. The 30 %
  is **never used for training, early stopping or thresholds**: it is a test set
  (`rdd_cmb_val` in the results).

| Split | Images | Pothole boxes | Crack boxes | Images with no box |
|---|---|---|---|---|
| train | 1,377 | 147 | 3,040 | 30 |
| test (`rdd_cmb_val`) | 600 | 88 | 1,375 | 13 |

Only 88 pothole boxes are in this test set, so its pothole numbers have wide error margins.

## 3. MWPD v2: night and rain test only

- **Source:** Parvin, S., Munsy, F., Nur, K. (2025). *Multi-Weather Pothole Detection (MWPD)*,
  version 2. Mendeley Data. [doi:10.17632/s5hx9n2jc3.2](https://doi.org/10.17632/s5hx9n2jc3.2).
  American International University-Bangladesh.
- **Licence:** CC BY 4.0 (from the Mendeley Data API record). The licence notes that content
  belonging to third parties may need separate permission.
- **What it really is:** web photos of potholes from many countries. Some carry stock-photo
  watermarks (Getty Images, Alamy). Many are rotated or noised copies made by Roboflow. They are
  not dashcam or handlebar frames.
- **Use:** test only. MWPD's own `valid` (260) and `test` (97) folders: 357 images, 865 pothole
  boxes. Its `train` folder (about 3 augmented copies per photo) is not used.
- **Never committed:** no MWPD image goes into the repo, the failure gallery, the deck or the video.

### Night and rain tags

MWPD has no per-image weather or light tag. Two kinds of tag exist in
`ml/data/mwpd_conditions.csv`:

1. `auto_light`: mean grey level under 70 (of 255) is "dark". An automatic guess. Subset
   `mwpd_dark_auto`: 39 images.
2. `light` and `rain`: tagged by Claude from thumbnails on 16 Dec 2026 (`tag_source` column).
   After training, the night, rain, auto-dark and untagged images were rechecked at full size and
   5 tags were corrected. Night: 22 images. Rain or a rain-wet road: 37 images. Day: 329.
   Twilight: 2 (too few, no subset). 4 left untagged (3 indoor frames and 1 noise-augmented
   close-up, with no clear light level). The owner
   can check every tag with `ml/data/mwpd_review.html`.

Subsets with fewer than 10 images are skipped. The night subset is small (22 images, 33 boxes), so
its numbers are indicative only. Report them with N.

## What none of these datasets show

- No Chennai images and no handlebar-mounted phone. Performance on BumpAhead's own camera view is
  **not tested**.
- No speed breakers: no public dataset labels them, so the camera model has no speed_breaker
  class. Motion and the pillion's taps tell speed breakers apart.
- No rural-road subset is tagged. Rural performance is **not tested**.
