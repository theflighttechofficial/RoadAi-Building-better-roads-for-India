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

## Voice clips

| Item | Use | Licence / terms |
|---|---|---|
| [gTTS](https://github.com/pndurette/gTTS) | Generates the warning clips in `web/audio/` (`scripts/make_voice.py`) | MIT |
| Google Translate text-to-speech (through gTTS) | Voice of the generated Tamil and English clips | Google service; owner may replace clips with own recordings before release |

## Datasets

TODO (M4): RDD2022 India subset — citation and licence.

## Models

TODO (M4): Ultralytics YOLO11n — AGPL-3.0.

## Map data and web assets

| Item | Use | Licence |
|---|---|---|
| [Leaflet 1.9.4](https://leafletjs.com/) | Web map (vendored in `web/vendor/leaflet/`, licence file included) | BSD-2-Clause |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) tiles | Map background on the homepage, map and replay pages | Tiles © OSM contributors; data ODbL 1.0; attribution shown on every map |
| OpenStreetMap data via [Overpass API](https://overpass-api.de/) | Shape of Sardar Patel Road for the SYNTHETIC demo rides (`bumpahead/demo_route.json`) | ODbL 1.0, © OpenStreetMap contributors |

## Sources and prior work

TODO (M6): MoRTH *Road Accidents in India 2023*; Pothole Patrol (Eriksson et al., MobiSys 2008);
Street Bump (City of Boston).

## Tools for data collection and testing

| Tool | Use | Licence / terms |
|---|---|---|
| [Sensor Logger](https://www.tszheichoi.com/sensorlogger) by Kelvin Choi | Fallback phone data collector (import only, not bundled) | Free app, proprietary |
| [cloudflared](https://github.com/cloudflare/cloudflared) | HTTPS tunnel for phone testing (not bundled) | Apache-2.0 |

## Licence text

- [GNU AGPL-3.0](https://www.gnu.org/licenses/agpl-3.0.txt), Free Software Foundation.

## Development tools

- Claude Code (Anthropic) was used as a development assistant.
