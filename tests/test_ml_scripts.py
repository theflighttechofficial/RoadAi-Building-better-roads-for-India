"""Pure parts of the ml/ scripts (no Ultralytics, OpenCV or dataset needed)."""

from __future__ import annotations

import importlib.util
import zipfile
from pathlib import Path

from bumpahead import config

ML = config.ROOT_DIR / "ml"


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, ML / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def box(name: str, x1: int, y1: int, x2: int, y2: int) -> str:
    return (f"<object><name>{name}</name><bndbox><xmin>{x1}</xmin><ymin>{y1}</ymin>"
            f"<xmax>{x2}</xmax><ymax>{y2}</ymax></bndbox></object>")


VOC = ("<annotation><size><width>600</width><height>600</height></size>"
       + box("D40", 100, 200, 200, 260)
       + box("D00", 0, 0, 60, 600)
       + box("D44", 1, 1, 50, 50)          # not a BumpAhead class: dropped
       + box("D20", 700, 10, 650, 20)      # entirely outside the image: dropped
       + "</annotation>").encode()


def test_classes_match_app_config():
    assert load("prepare_rdd2022").CLASSES == config.CAMERA_CLASSES


def test_voc_to_yolo_maps_and_drops():
    lines, seen = load("prepare_rdd2022").voc_to_yolo(VOC)
    assert lines == ["0 0.250000 0.383333 0.166667 0.100000",   # D40 -> pothole
                     "1 0.050000 0.500000 0.100000 1.000000"]   # D00 -> crack
    assert seen == {"D40": 1, "D00": 1, "D44": 1, "D20": 1}


def test_split_is_fixed_and_85_15():
    split = load("prepare_rdd2022").split
    names = [f"India_{i:06d}" for i in range(1000)]
    a, b = split(names), split(list(reversed(names)))
    assert a == b
    assert sum(v == "val" for v in a.values()) == 150


def test_prepare_reads_india_from_zip(tmp_path, monkeypatch):
    mod = load("prepare_rdd2022")
    z = tmp_path / "rdd.zip"
    with zipfile.ZipFile(z, "w") as f:
        for i in range(20):
            f.writestr(f"RDD2022/India/train/images/India_{i:06d}.jpg", b"jpg")
            f.writestr(f"RDD2022/India/train/annotations/xmls/India_{i:06d}.xml", VOC)
        f.writestr("RDD2022/Japan/train/images/Japan_000001.jpg", b"jpg")
    monkeypatch.setattr(mod, "ML", tmp_path)
    monkeypatch.setattr("sys.argv", ["x", "--src", str(z), "--out", str(tmp_path / "out")])
    mod.main()
    assert len(list((tmp_path / "out" / "images" / "train").glob("*.jpg"))) == 17
    assert len(list((tmp_path / "out" / "labels" / "val").glob("*.txt"))) == 3
    yaml = (tmp_path / "data" / "rdd_india.yaml").read_text(encoding="utf-8")
    assert "0: pothole" in yaml and "1: crack" in yaml


def test_chennai_remap():
    remap = load("prepare_chennai").remap
    out = remap(["0 .5 .5 .1 .1", "1 .2 .2 .1 .1", "2 .3 .3 .1 .1"], ["Pothole", "car", "Cracks"],
                ["pothole", "crack"])
    assert out == ["0 .5 .5 .1 .1", "1 .3 .3 .1 .1"]


def test_frame_times():
    mod = load("extract_frames")
    assert mod.times_every(5.0, 2.0) == [0.0, 2.0, 4.0]
    sess = {"session": {"video_started_at": 100.0}, "events": [{"t": 110.0}, {"t": 100.2}]}
    assert mod.times_around_events(sess) == [0.4, 9.2, 9.7, 10.2]


def test_train_config_reader():
    cfg = load("train").load_config(ML / "configs" / "bumpahead.yaml")
    assert cfg["model"] == "yolo11n.pt" and cfg["epochs"] == 60 and cfg["batch"] == 16
    assert cfg["seed"] == 42 and cfg["patience"] == 15 and cfg["imgsz"] == 640
    assert cfg["deterministic"] is True


def test_evaluate_yaml_reader(tmp_path):
    y = tmp_path / "d.yaml"
    y.write_text("# c\npath: /x\ntrain: images/train\nval: images/val\n"
                 "names:\n  0: pothole\n  1: crack\n")
    cfg = load("evaluate").read_yaml(y)
    assert cfg["val"] == "images/val" and cfg["names"] == {0: "pothole", 1: "crack"}
    assert Path(cfg["path"]).as_posix() == "/x"
