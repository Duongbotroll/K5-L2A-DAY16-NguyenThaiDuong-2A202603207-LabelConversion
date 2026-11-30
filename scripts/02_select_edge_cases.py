"""Bước 2: chọn ca biên THẬT từ nhãn nguồn và vẽ ảnh để người xem điền kết quả kỳ vọng.

Chỉ dùng nhãn nguồn và quy tắc chọn cố định (không dùng kết quả của bộ chuyển đổi),
để kết quả kỳ vọng được chốt độc lập trước khi chạy so sánh.
"""
import argparse
import random

import _bootstrap  # noqa: F401
from day16 import data as D
from day16 import geometry as G
from day16 import guideline as GL
from day16 import overlay as O
from day16 import paths as P

TAG_ORDER = ["crowd", "nguoi-xe2banh", "xe-2-banh", "sat-mep", "nho", "xe-tai", "xe-buyt"]


def candidates(anns):
    by_img = {}
    for a in anns:
        by_img.setdefault(a["sample_id"], []).append(a)
    tags = {t: [] for t in TAG_ORDER}
    for a in anns:
        b = G.coco_to_xyxy_float(a["bbox"])
        cls, crowd = a["source_class"], a["iscrowd"]
        if crowd:
            tags["crowd"].append(a); continue
        if cls == "truck":
            tags["xe-tai"].append(a)
        if cls == "bus":
            tags["xe-buyt"].append(a)
        if cls in GL.TWO_WHEELERS:
            tags["xe-2-banh"].append(a)
        if cls == "person":
            if any(G.intersection(b, G.coco_to_xyxy_float(v["bbox"])) > 0
                   for v in by_img[a["sample_id"]] if v["source_class"] in GL.TWO_WHEELERS and not v["iscrowd"]):
                tags["nguoi-xe2banh"].append(a)
        if a["bbox"][3] < GL.MIN_HEIGHT_PX:
            tags["nho"].append(a)
        if G.touches_border(b, a["width"], a["height"]):
            tags["sat-mep"].append(a)
    return tags, by_img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-tag", type=int, default=4)
    ap.add_argument("--seed", type=int, default=16)
    ap.add_argument("--force", action="store_true", help="ghi đè expected_real.csv đã có")
    args = ap.parse_args()

    if P.EXPECTED_REAL.exists() and not args.force:
        filled = [r for r in D.read_csv(P.EXPECTED_REAL) if r["exp_status"].strip()]
        if filled:
            raise SystemExit(f"{P.EXPECTED_REAL} đã có {len(filled)} dòng được điền. Dùng --force nếu thật sự muốn chọn lại.")

    anns = D.load_real_annotations()
    subset = D.load_subset()
    files = {D.sample_id_of(im["id"]): P.IMAGES / im["file_name"] for im in subset["images"]}
    tags, by_img = candidates(anns)
    rng = random.Random(args.seed)
    picked, used = [], set()
    print("Số ứng viên theo loại ca biên:")
    for t in TAG_ORDER:
        pool = [a for a in tags[t] if a["annotation_id"] not in used]
        print(f"  {t:14s} {len(tags[t]):4d} ứng viên -> chọn {min(args.per_tag, len(pool))}")
        for a in rng.sample(pool, min(args.per_tag, len(pool))):
            picked.append((t, a)); used.add(a["annotation_id"])

    P.REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    for t, a in picked:
        b = G.coco_to_xyxy_float(a["bbox"])
        items = []
        for o in by_img[a["sample_id"]]:
            ob = G.coco_to_xyxy_float(o["bbox"])
            focus = o["annotation_id"] == a["annotation_id"]
            items.append({"box": ob, "color": O.COLORS["focus"] if focus else O.COLORS["src"], "thick": focus,
                          "dashed": bool(o["iscrowd"]) and not focus,
                          "label": f"{o['annotation_id']} {o['source_class']}{' crowd' if o['iscrowd'] else ''}"})
        items.sort(key=lambda it: it["thick"])          # vẽ box đang xét sau cùng
        img = O.open_or_blank(files.get(a["sample_id"]), a["width"], a["height"])
        out = P.REVIEW_DIR / f"{a['annotation_id']}.jpg"
        O.draw_boxes(img, items, title=f"{t}: {a['annotation_id']} ({a['source_class']}) - ảnh nguồn, chưa chuyển").save(out, quality=90)
        rows.append({
            "annotation_id": a["annotation_id"], "sample_id": a["sample_id"], "case_tag": t,
            "source_class": a["source_class"], "iscrowd": a["iscrowd"], "width": a["width"], "height": a["height"],
            "src_x1": round(b[0], 1), "src_y1": round(b[1], 1), "src_x2": round(b[2], 1), "src_y2": round(b[3], 1),
            "review_image": out.relative_to(P.ROOT).as_posix(),
        })
    D.write_csv(P.EXPECTED_REAL, rows, D.EXPECTED_REAL_COLUMNS)
    print(f"Ghi {len(rows)} ca biên -> {P.EXPECTED_REAL}; ảnh để xem: {P.REVIEW_DIR}")
    print("Tiếp theo: mở từng ảnh, điền các cột exp_* theo guideline/target_guideline_v1.md, rồi chạy 03_lock_expected.py")


if __name__ == "__main__":
    main()
