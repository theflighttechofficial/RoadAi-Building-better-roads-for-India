# Baseline weights (local only, not committed)

Weights from the earlier Road-AI project, kept for the E2 baseline comparison (PLAN 6.8).
`*.pt` files are git-ignored. See `docs/decisions.md` D11 for how each file was identified.

| File | What it is |
|---|---|
| `roadai_may2026_best.pt` | Road-AI "previous baseline": YOLOv8n, 25 epochs on an India road-damage set (Colab), 5 classes: longitudinal crack, transverse crack, alligator crack, other corruption, Pothole |

Three other files were archived to `../roadai_archive/weights/`: two were COCO models (not road
damage), and one third-party RDD model has no traceable source.

The owner must keep a copy of `roadai_may2026_best.pt` for the HP training session (copy it with the repo).
