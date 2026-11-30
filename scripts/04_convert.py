"""Bước 4: chạy baseline và proposed trên cùng lô nhãn, ghi evidence/annotations.csv và mapping.csv.

Kèm theo: xuất nhãn đích dạng COCO JSON (để thử nhập vào CVAT) và kiểm tra chuyển đổi hai chiều.
"""
import argparse
import json

import _bootstrap  # noqa: F401
from day16 import convert as C
from day16 import data as D
from day16 import geometry as G
from day16 import guideline as GL
from day16 import paths as P
from day16.pipeline import check_lock, load_all


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--allow-unlocked", action="store_true", help="chạy thử khi chưa chốt kỳ vọng (không dùng để nộp)")
    args = ap.parse_args()
    problem = check_lock()
    if problem and not args.allow_unlocked:
        raise SystemExit(f"Dừng: {problem}. Chốt kỳ vọng bằng 03_lock_expected.py trước.")

    anns, expected, missing = load_all()
    if missing:
        print(f"Cảnh báo: {len(missing)} ca biên thật chưa điền kỳ vọng, bị bỏ qua: {missing[:5]}...")
    base = C.convert_baseline(anns)
    prop = C.convert_proposed(anns)
    tag = {e["annotation_id"]: e["case_tag"] for e in expected}
    for r in base + prop:
        r["case_tag"] = tag.get(r["annotation_id"], "")

    order = {a["annotation_id"]: i for i, a in enumerate(anns)}
    mrank = {"baseline": 0, "proposed": 1, "expected": 2}
    rows = sorted(base + prop + expected, key=lambda r: (order[r["annotation_id"]], mrank[r["method"]]))
    D.write_csv(P.ANNOTATIONS_CSV, rows, C.COLUMNS)
    D.write_csv(P.MAPPING_CSV,
                [dict(zip(("source_class", "target_class", "action", "rule"), m), version=GL.VERSION) for m in GL.MAPPING_ROWS],
                ["source_class", "target_class", "action", "rule", "version"])
    print(f"Ghi {len(rows)} dòng ({len(anns)} nhãn x 2 cách + {len(expected)} kỳ vọng) -> {P.ANNOTATIONS_CSV}")

    # Xuất COCO JSON của nhãn đích (chỉ ảnh thật, converted & ignore=false) để thử nhập CVAT
    P.OUTPUTS.mkdir(exist_ok=True)
    if P.SOURCE_JSON.exists():
        subset = D.load_subset()
        cat_id = {c: i + 1 for i, c in enumerate(GL.TARGET_CLASSES)}
        coco = {"info": {"description": f"DAY16-TARGET {GL.VERSION} (proposed)"},
                "categories": [{"id": i, "name": c} for c, i in cat_id.items()],
                "images": [{"id": im["id"], "file_name": im["file_name"], "width": im["width"], "height": im["height"]}
                           for im in subset["images"]],
                "annotations": []}
        for r in prop:
            if r["status"] == "converted" and r["ignore"] == "false" and r["sample_id"].startswith("coco-"):
                box = tuple(int(r[k]) for k in ("x1", "y1", "x2", "y2"))
                coco["annotations"].append({"id": len(coco["annotations"]) + 1, "image_id": int(r["sample_id"][5:]),
                                            "category_id": cat_id[r["target_class"]], "bbox": G.xyxy_to_coco(box),
                                            "area": G.area(box), "iscrowd": 0, "segmentation": []})
        (P.OUTPUTS / "proposed_coco.json").write_text(json.dumps(coco, ensure_ascii=False), encoding="utf-8")
        print(f"Xuất {len(coco['annotations'])} box -> outputs/proposed_coco.json (thử nhập CVAT dạng COCO 1.0)")

    # Kiểm tra hai chiều: xyxy -> COCO -> xyxy và xyxy -> YOLO -> xyxy
    rt = {"checked": 0, "coco_fail": [], "yolo_fail_gt1px": []}
    for r in prop:
        if r["x1"] == "":
            continue
        box = tuple(int(r[k]) for k in ("x1", "y1", "x2", "y2"))
        W, H = int(r["width"]), int(r["height"])
        x, y, w, h = G.xyxy_to_coco(box)
        if (x, y, x + w, y + h) != box:
            rt["coco_fail"].append(r["annotation_id"])
        back = G.yolo_to_xyxy(G.xyxy_to_yolo(box, W, H), W, H)
        if max(abs(a - b) for a, b in zip(back, box)) > 1:
            rt["yolo_fail_gt1px"].append(r["annotation_id"])
        rt["checked"] += 1
    (P.OUTPUTS / "roundtrip.json").write_text(json.dumps(rt, indent=1), encoding="utf-8")
    print(f"Round-trip: {rt['checked']} box, lỗi COCO {len(rt['coco_fail'])}, lỗi YOLO >1px {len(rt['yolo_fail_gt1px'])}")
    if problem:
        print(f"LƯU Ý: chạy ở chế độ chưa chốt ({problem}). Không dùng kết quả này để nộp.")


if __name__ == "__main__":
    main()
