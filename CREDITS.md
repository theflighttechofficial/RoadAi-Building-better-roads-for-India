# Credits

Every dataset, model, library, asset and source used by BumpAhead, with its licence.
Add an entry in the same commit that adds the item.

## Python libraries

| Library | Use | Licence |
|---|---|---|
| [FastAPI](https://fastapi.tiangolo.com/) | API server | MIT |
| [Uvicorn](https://www.uvicorn.org/) | ASGI server | BSD-3-Clause |
| [SQLModel](https://sqlmodel.tiangolo.com/) | Database models | MIT |
| [SQLAlchemy](https://www.sqlalchemy.org/) | Database engine (through SQLModel) | MIT |
| [NumPy](https://numpy.org/) | Numerics | BSD-3-Clause |
| [scikit-learn](https://scikit-learn.org/) | DBSCAN clustering | BSD-3-Clause |
| [Astral](https://github.com/sffjunkie/astral) | Offline sunrise/sunset for night flag | Apache-2.0 |
| [Typer](https://typer.tiangolo.com/) | Command line | MIT |
| [python-multipart](https://github.com/Kludex/python-multipart) | File uploads | Apache-2.0 |
| [pytest](https://pytest.org/) | Tests (dev) | MIT |
| [HTTPX](https://www.python-httpx.org/) | Test client (dev) | BSD-3-Clause |
| [Ruff](https://docs.astral.sh/ruff/) | Linting (dev) | MIT |
| [Matplotlib](https://matplotlib.org/) | Eval charts in `eval/results/` (`.[eval]` extra) | Matplotlib licence (PSF-based, BSD-compatible) |
| [Shapely](https://shapely.readthedocs.io/) | Optional ward grouping from a boundary file (`bumpahead/areas.py`, `.[wards]` extra) | BSD-3-Clause |
| [Pillow](https://python-pillow.org/) | Draws the PWA icons (`scripts/make_icons.py`, dev only) | MIT-CMU (HPND) |
| [Playwright for Python](https://playwright.dev/python/) | Optional page screenshots (`scripts/screenshots.py`, not installed by default) | Apache-2.0 |

## Voice clips

| Item | Use | Licence / terms |
|---|---|---|
| [gTTS](https://github.com/pndurette/gTTS) | Generates the warning clips in `web/audio/` (`scripts/make_voice.py`) | MIT |
| Google Translate text-to-speech (through gTTS) | Voice of the generated Tamil and English clips | Google service; owner may replace clips with own recordings before release |

## Datasets

| Dataset | Use | Licence |
|---|---|---|
| RDD2022, India subset. Arya, D., Maeda, H., Sekimoto, Y., Omata, H., Ghosh, S. K., Toshniwal, D., et al. (2022). *RDD2022 – The multi-national Road Damage Dataset released through CRDDC'2022.* figshare. [doi:10.6084/m9.figshare.21431547](https://doi.org/10.6084/m9.figshare.21431547). Paper: [arXiv:2209.08538](https://arxiv.org/abs/2209.08538) | Training and validation of the camera model (`ml/prepare_rdd2022.py`); not shipped in the repo | **TODO(licence): not confirmed.** The figshare API record lists no licence and the page could not be read from this machine. Owner: read the licence on the figshare page and fill this cell before publishing weights trained on it |
| Chennai frames labelled by the owner | Test sets only (E2), split by day / night / rain | Owner's own recordings |

## Models

| Model / library | Use | Licence |
|---|---|---|
| [Ultralytics](https://github.com/ultralytics/ultralytics) YOLO11n (`yolo11n.pt`, COCO-pretrained) | Base model for the camera layer (`ml/train.py`, `bumpahead/verify.py`); installed with `.[ml]` | AGPL-3.0 |
| [PyTorch](https://pytorch.org/) (CUDA 12.8 build) | Training backend, GPU machine only | BSD-3-Clause |
| [OpenCV](https://opencv.org/) (`opencv-python-headless`) | Reading video frames | Apache-2.0 |
| [ONNX](https://onnx.ai/) and [ONNX Runtime](https://onnxruntime.ai/) | Optional model export (`ml/export.py`) | Apache-2.0 / MIT |

## Map data and web assets

| Item | Use | Licence |
|---|---|---|
| [Leaflet 1.9.4](https://leafletjs.com/) | Web map (vendored in `web/vendor/leaflet/`, licence file included) | BSD-2-Clause |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) tiles | Map background on the homepage, map and replay pages | Tiles © OSM contributors; data ODbL 1.0; attribution shown on every map |
| [Atkinson Hyperlegible](https://www.brailleinstitute.org/freefont/) by the Braille Institute, WOFF2 from [Fontsource](https://fontsource.org/fonts/atkinson-hyperlegible) 5.3.1 | Interface font, latin 400 and 700 (`web/vendor/fonts/`, licence file included) | SIL OFL-1.1 |
| [Noto Sans Tamil](https://github.com/notofonts/tamil) by the Noto Project Authors, WOFF2 from [Fontsource](https://fontsource.org/fonts/noto-sans-tamil) 5.3.1 | Tamil interface text, 400 and 700 (`web/vendor/fonts/`, licence file included) | SIL OFL-1.1 |
| Icons in `web/icons.svg`, logo and app icons in `web/img/` | Drawn for this project | AGPL-3.0 with the repo |
| OpenStreetMap data via [Overpass API](https://overpass-api.de/) | Shape of Sardar Patel Road for the SYNTHETIC demo rides (`bumpahead/demo_route.json`) | ODbL 1.0, © OpenStreetMap contributors |

## Sources and prior work

TODO (M6): MoRTH *Road Accidents in India 2023*; Pothole Patrol (Eriksson et al., MobiSys 2008);
Street Bump (City of Boston).

## Tools for data collection and testing

| Tool | Use | Licence / terms |
|---|---|---|
| [Sensor Logger](https://www.tszheichoi.com/sensorlogger) by Kelvin Choi | Fallback phone data collector (import only, not bundled) | Free app, proprietary |
| [cloudflared](https://github.com/cloudflare/cloudflared) | HTTPS tunnel for phone testing (not bundled) | Apache-2.0 |

## Media from the earlier Road-AI project

| Item | Use | Origin |
|---|---|---|
| `data/raw/roadai_videos/*.mp4` (4 videos) | Not used in the app; kept local, never in the ZIP | **ASK owner:** who recorded each video, where and when; licence or permission. Do not use in the demo video until answered |
| `ml/weights/baselines/roadai_may2026_best.pt` | E2 baseline comparison only | Trained by the owner in May 2026 (Road-AI). Its training data `india_dataset` must be named and credited: **ASK owner** |

## Licence text

- [GNU AGPL-3.0](https://www.gnu.org/licenses/agpl-3.0.txt), Free Software Foundation.

## Development tools

- Claude Code (Anthropic) was used as a development assistant.
