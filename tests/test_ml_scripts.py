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
    # whole blocks of 50 consecutive names land on one side
    for start in range(0, 1000, 50):
        assert len({a[n] for n in names[start : start + 50]}) == 1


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
    assert cfg["model"] == "yolo11n.pt" and cfg["epochs"] == 100 and cfg["batch"] == 16
    assert cfg["seed"] == 42 and cfg["patience"] == 25 and cfg["imgsz"] == 640
    assert cfg["deterministic"] is True
    assert cfg["flipud"] == 0.0 and cfg["close_mosaic"] == 10


def test_weights_path_follows_model():
    wp = load("train").weights_path
    assert wp("yolo26n.pt").name == "bumpahead_yolo26n.pt"
    assert wp("yolo11n.pt").name == "bumpahead_yolo11n.pt"


def test_evaluate_yaml_reader(tmp_path):
    y = tmp_path / "d.yaml"
    y.write_text("# c\npath: /x\ntrain: images/train\nval: images/val\n"
                 "names:\n  0: pothole\n  1: crack\n")
    cfg = load("evaluate").read_yaml(y)
    assert cfg["val"] == "images/val" and cfg["names"] == {0: "pothole", 1: "crack"}
    assert Path(cfg["path"]).as_posix() == "/x"


def test_mwpd_helpers(tmp_path):
    mod = load("prepare_mwpd")
    assert mod.auto_light(30.0) == "dark" and mod.auto_light(120.0) == "lit"
    assert mod.keep_pothole(["0 .5 .5 .1 .1", "", "3 .1 .1 .1 .1"]) == ["0 .5 .5 .1 .1"]
    mod.MIN_SUBSET = 1
    rows = [{"file": "a.jpg", "auto_light": "dark", "light": "night", "rain": "y"},
            {"file": "b.jpg", "auto_light": "lit", "light": "", "rain": "n"},
            {"file": "c.jpg", "auto_light": "lit", "light": "Day", "rain": ""}]
    s = mod.subsets(rows)
    assert s["mwpd_all"] == ["a.jpg", "b.jpg", "c.jpg"]
    assert s["mwpd_dark_auto"] == ["a.jpg"] and s["mwpd_night"] == ["a.jpg"]
    assert s["mwpd_day"] == ["c.jpg"] and s["mwpd_rain"] == ["a.jpg"]
    assert "mwpd_twilight" not in s
    y = mod.dataset_yaml("mwpd_all", tmp_path / "mwpd_all.txt", "note")
    assert "val: mwpd_all.txt" in y and "pothole_only: true" in y and "0: pothole" in y


def test_split_reads_cmb_fraction():
    mod = load("prepare_rdd2022")
    slug, frac = mod.COUNTRIES["China_MotorBike"]
    a = mod.split([f"China_MotorBike_{i:06d}" for i in range(2000)], val_fraction=frac)
    assert slug == "cmb" and sum(v == "val" for v in a.values()) == 600


def test_operating_point_matching():
    mod = load("operating_point")
    assert mod.map_name("Pothole") == "pothole" and mod.map_name("alligator crack") == "crack"
    assert mod.map_name("other corruption") is None
    assert mod.iou((0, 0, 10, 10), (0, 0, 10, 10)) == 1.0
    assert mod.iou((0, 0, 10, 10), (20, 20, 30, 30)) == 0.0
    gts = [("pothole", (0, 0, 10, 10)), ("crack", (50, 50, 60, 60))]
    preds = [("pothole", 0.9, (0, 0, 10, 9)),      # hit
             ("pothole", 0.8, (0, 0, 10, 10)),     # duplicate of a matched label: FP
             ("crack", 0.7, (0, 0, 10, 10))]       # wrong class at that place: FP
    scored, missed = mod.match_image(preds, gts)
    assert scored == [("pothole", 0.9, True), ("pothole", 0.8, False), ("crack", 0.7, False)]
    assert missed == [1]


def test_choose_threshold_meets_precision():
    mod = load("operating_point")
    # conf, hit: precision falls below 0.8 once the 0.5 and 0.4 false positives come in
    scored = [(0.9, True), (0.8, True), (0.7, True), (0.6, True), (0.5, False), (0.4, False),
              (0.3, True)]
    t = mod.choose_threshold(scored, n_gt=6)
    assert t["conf"] == 0.5 and t["met_target"] and t["precision"] == 0.8
    assert t["recall"] == round(4 / 6, 4)
    assert mod.pr_at(scored, 6, 0.5) == (4, 1, 2)
    never = mod.choose_threshold([(0.9, False), (0.5, True)], n_gt=1)
    assert not never["met_target"] and never["conf"] == 0.5


def test_select_model_uses_india_val_only():
    choose = load("select_model").choose
    rows = [
        {"model": "bumpahead_yolo11n", "split": "rdd_india_val", "class": "pothole",
         "map50": "0.6"},
        {"model": "bumpahead_yolo26n", "split": "rdd_india_val", "class": "pothole",
         "map50": "0.5"},
        {"model": "bumpahead_yolo11n", "split": "rdd_cmb_val", "class": "pothole", "map50": "0.3"},
        {"model": "bumpahead_yolo26n", "split": "rdd_cmb_val", "class": "pothole", "map50": "0.4"},
        {"model": "previous_baseline_roadai_may2026", "split": "rdd_cmb_val", "class": "pothole",
         "map50": "0.9"},
    ]
    avail = {"bumpahead_yolo11n", "bumpahead_yolo26n"}
    assert choose(rows, avail) == ("bumpahead_yolo11n", "rdd_india_val", 0.6)
    assert choose(rows[2:], avail) is None  # test-set rows alone never pick a model
    assert choose([], avail) is None


def test_pipeline_stages_and_mix(tmp_path):
    mod = load("pipeline")
    assert mod.stages_to_run(None, None, False) == mod.STAGES
    assert "train" not in mod.stages_to_run(None, None, True)
    assert mod.stages_to_run(None, "evaluate", False)[0] == "evaluate"
    assert mod.stages_to_run("report,preflight", None, False) == ["preflight", "report"]
    y = mod.mix_yaml([tmp_path / "a", tmp_path / "b"], tmp_path / "a")
    assert y.count("images/train") == 2 and "a/images/val" in y and "1: crack" in y


def test_evaluate_label_paths(tmp_path):
    mod = load("evaluate")
    img = tmp_path / "x" / "images" / "val" / "p.jpg"
    assert mod.label_for(img) == tmp_path / "x" / "labels" / "val" / "p.txt"
    lst = tmp_path / "l.txt"
    lst.write_text(f"{img.as_posix()}\n\n")
    assert mod.val_images({"path": str(tmp_path), "val": "l.txt"}) == [img]


def test_wilson_interval():
    wilson = load("operating_point").wilson
    lo, hi = wilson(8, 10)
    assert 0.49 < lo < 0.5 and 0.94 < hi < 0.95  # textbook 95 % Wilson for 8/10: 0.490-0.943
    assert wilson(0, 0) is None
    assert wilson(0, 5)[0] == 0.0 and wilson(5, 5)[1] == 1.0


def test_run_dir_follows_trainer(tmp_path):
    from types import SimpleNamespace

    run_dir_of = load("train").run_dir_of
    m = SimpleNamespace(trainer=SimpleNamespace(save_dir=tmp_path / "bumpahead_yolo11n2"))
    assert run_dir_of(m, tmp_path / "bumpahead_yolo11n") == tmp_path / "bumpahead_yolo11n2"
    assert run_dir_of(SimpleNamespace(), tmp_path / "x") == tmp_path / "x"
