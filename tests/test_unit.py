import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from day16 import convert as C            # noqa: E402
from day16 import data as D               # noqa: E402
from day16 import evaluate as E           # noqa: E402
from day16 import geometry as G           # noqa: E402


def test_pixel_box_rounds_outward_and_clips():
    assert G.coco_to_xyxy_pixel([10.4, 20.6, 20.2, 30.1], 640, 480) == (10, 20, 31, 51)
    assert G.coco_to_xyxy_pixel([600, 200, 60, 40], 640, 480) == (600, 200, 640, 240)
    assert G.coco_to_xyxy_pixel([650, 10, 20, 20], 640, 480) is None
    assert G.coco_to_xyxy_pixel([100, 100, 0, 50], 640, 480) is None


def test_roundtrip():
    for box in [(0, 0, 640, 480), (10, 20, 31, 51), (599, 1, 640, 2)]:
        x, y, w, h = G.xyxy_to_coco(box)
        assert (x, y, x + w, y + h) == box
        back = G.yolo_to_xyxy(G.xyxy_to_yolo(box, 640, 480), 640, 480)
        assert max(abs(a - b) for a, b in zip(back, box)) <= 1


def test_synthetic_cases_against_expected():
    anns, exp = D.load_synthetic()
    rows = C.convert_proposed(anns)
    exp_by = {e["annotation_id"]: e for e in exp}
    wrong = {r["annotation_id"]: E.match(r, exp_by[r["annotation_id"]]) for r in rows}
    wrong = {k: v for k, v in wrong.items() if v}
    # Giới hạn đã biết của quy tắc hình học: người đứng cạnh xe bị đẩy sang review
    assert set(wrong) == {"syn-ann-10"}, wrong


def test_baseline_has_box_errors_on_synthetic():
    anns, _ = D.load_synthetic()
    errs = [E.box_errors(r) for r in C.convert_baseline(anns)]
    assert any("ngoai_bien_anh" in e for e in errs)
    assert any("box_rong" in e for e in errs)
    assert not any(E.box_errors(r) for r in C.convert_proposed(anns))
