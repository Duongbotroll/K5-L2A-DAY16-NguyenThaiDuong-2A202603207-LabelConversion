"""Đọc/ghi dữ liệu nguồn, ca biên và CSV."""
import csv
import json

from . import paths as P
from . import guideline as GL


def read_csv(path):
    # utf-8-sig: đọc được cả file có BOM (Excel "CSV UTF-8")
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows, columns):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in columns})


def sample_id_of(image_id):
    return f"coco-{int(image_id):012d}"


def load_subset():
    with open(P.SOURCE_JSON, encoding="utf-8") as f:
        return json.load(f)


def load_real_annotations(subset=None):
    subset = subset or load_subset()
    cats = {c["id"]: c["name"] for c in subset["categories"]}
    imgs = {im["id"]: im for im in subset["images"]}
    out = []
    for a in sorted(subset["annotations"], key=lambda a: (a["image_id"], a["id"])):
        cls = cats[a["category_id"]]
        if cls not in GL.SOURCE_CLASSES:
            continue
        im = imgs[a["image_id"]]
        out.append({
            "annotation_id": f"ann-{a['id']}", "sample_id": sample_id_of(a["image_id"]),
            "source_class": cls, "iscrowd": int(a.get("iscrowd", 0)), "bbox": [float(v) for v in a["bbox"]],
            "width": int(im["width"]), "height": int(im["height"]),
        })
    return out


def load_synthetic():
    """Trả về (anns, expected_rows) từ edge_cases/synthetic_cases.csv."""
    if not P.SYNTHETIC_CASES.exists():
        return [], []
    anns, exp = [], []
    for r in read_csv(P.SYNTHETIC_CASES):
        a = {
            "annotation_id": r["annotation_id"], "sample_id": r["sample_id"], "source_class": r["source_class"],
            "iscrowd": int(r["iscrowd"]), "bbox": [float(r[k]) for k in ("x", "y", "w", "h")],
            "width": int(r["width"]), "height": int(r["height"]),
        }
        anns.append(a)
        exp.append(_expected_row(a, r))
    return anns, exp


def _expected_row(a, r):
    st = r["exp_status"].strip()
    ign = r["exp_ignore"].strip().lower()
    return {
        "annotation_id": a["annotation_id"], "sample_id": a["sample_id"], "method": "expected",
        "source_class": a["source_class"], "status": st, "target_class": r["exp_target_class"].strip(),
        "ignore": ign, "width": a["width"], "height": a["height"],
        "x1": r["exp_x1"].strip(), "y1": r["exp_y1"].strip(), "x2": r["exp_x2"].strip(), "y2": r["exp_y2"].strip(),
        "reason": (r.get("exp_note") or "").strip() or "Kết quả kỳ vọng chốt trước khi chạy so sánh",
        "case_tag": r["case_tag"].strip(),
    }


EXPECTED_REAL_COLUMNS = [
    "annotation_id", "sample_id", "case_tag", "source_class", "iscrowd", "width", "height",
    "src_x1", "src_y1", "src_x2", "src_y2", "review_image",
    "exp_status", "exp_target_class", "exp_ignore", "exp_x1", "exp_y1", "exp_x2", "exp_y2", "exp_note",
]


def load_expected_real(anns_by_id):
    """Đọc edge_cases/expected_real.csv (người điền). Bỏ qua dòng chưa điền exp_status."""
    if not P.EXPECTED_REAL.exists():
        return [], []
    rows, missing = [], []
    for r in read_csv(P.EXPECTED_REAL):
        if not r["exp_status"].strip():
            missing.append(r["annotation_id"])
            continue
        rows.append(_expected_row(anns_by_id[r["annotation_id"]], r))
    return rows, missing
