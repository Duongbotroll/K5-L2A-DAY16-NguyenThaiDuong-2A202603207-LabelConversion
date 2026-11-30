"""Hai cách chuyển nhãn: baseline (chỉ đổi tên lớp) và proposed (guideline v1).

Đầu vào: danh sách nhãn nguồn dạng dict
    {annotation_id, sample_id, source_class, iscrowd, bbox=[x,y,w,h], width, height}
Đầu ra: danh sách dòng theo cột của evidence/annotations.csv.
"""
from collections import defaultdict

from . import geometry as G
from . import guideline as GL

COLUMNS = ["annotation_id", "sample_id", "method", "source_class", "status", "target_class",
           "ignore", "width", "height", "x1", "y1", "x2", "y2", "reason", "case_tag"]

ALL_RULES = ("clip", "crowd", "tiny", "rider", "truck_bus")


def _row(a, method, status, target, ignore, box, reason):
    x1 = y1 = x2 = y2 = ""
    if box is not None:
        x1, y1, x2, y2 = (int(v) for v in box)
    return {
        "annotation_id": a["annotation_id"], "sample_id": a["sample_id"], "method": method,
        "source_class": a["source_class"], "status": status, "target_class": target,
        "ignore": "true" if ignore else "false", "width": a["width"], "height": a["height"],
        "x1": x1, "y1": y1, "x2": x2, "y2": y2, "reason": reason, "case_tag": "",
    }


# ---------------------------------------------------------------- baseline
def convert_baseline(anns):
    rows = []
    for a in anns:
        box = G.coco_to_xyxy_naive(a["bbox"])
        target = GL.BASELINE_RENAME[a["source_class"]]
        rows.append(_row(a, "baseline", "converted", target, False, box,
                         f"Đổi tên {a['source_class']} -> {target}"))
    return rows


# ---------------------------------------------------------------- proposed
def find_riders(anns_of_image, min_ioa=GL.RIDER_MIN_IOA, amb_ioa=GL.AMBIGUOUS_MIN_IOA):
    """Trả về (rider_of: person_id -> vehicle_id, riders: vehicle_id -> [person_id], ambiguous: set person_id)."""
    persons = [a for a in anns_of_image if a["source_class"] == "person" and not a["iscrowd"]]
    vehicles = [a for a in anns_of_image if a["source_class"] in GL.TWO_WHEELERS and not a["iscrowd"]]
    rider_of, ambiguous = {}, set()
    riders = defaultdict(list)
    for p in persons:
        pb = G.coco_to_xyxy_float(p["bbox"])
        cx = (pb[0] + pb[2]) / 2
        best, best_ioa, max_any = None, 0.0, 0.0
        for v in vehicles:
            vb = G.coco_to_xyxy_float(v["bbox"])
            r = G.ioa(pb, vb)
            max_any = max(max_any, r)
            if r >= min_ioa and vb[0] <= cx <= vb[2] and pb[1] < vb[1] and r > best_ioa:
                best, best_ioa = v, r
        if best is not None:
            rider_of[p["annotation_id"]] = best["annotation_id"]
            riders[best["annotation_id"]].append(p["annotation_id"])
        elif max_any >= amb_ioa:
            ambiguous.add(p["annotation_id"])
    return rider_of, dict(riders), ambiguous


def _pixel_box(a, use_clip):
    if use_clip:
        return G.coco_to_xyxy_pixel(a["bbox"], a["width"], a["height"])
    box = G.coco_to_xyxy_naive(a["bbox"])
    return box if box[2] > box[0] and box[3] > box[1] else None


def convert_proposed(anns, rules=ALL_RULES):
    """rules: tập quy tắc bật; tắt từng quy tắc để làm ablation (thử thách bổ sung)."""
    rules = set(rules)
    by_image = defaultdict(list)
    for a in anns:
        by_image[a["sample_id"]].append(a)
    by_id = {a["annotation_id"]: a for a in anns}

    rider_of, riders, ambiguous = {}, {}, set()
    if "rider" in rules:
        for img_anns in by_image.values():
            ro, rs, amb = find_riders(img_anns)
            rider_of.update(ro); riders.update(rs); ambiguous |= amb

    rows = []
    for a in anns:
        cls, crowd = a["source_class"], bool(a["iscrowd"])
        box = _pixel_box(a, "clip" in rules)

        def tiny(b):
            return "tiny" in rules and b is not None and (b[3] - b[1]) < GL.MIN_HEIGHT_PX

        if box is None:
            rows.append(_row(a, "proposed", "blocked", "", False, None,
                             "Box rỗng hoặc ngoài ảnh sau khi cắt về biên (G7)"))
            continue

        if "truck_bus" in rules and cls == "bus":
            rows.append(_row(a, "proposed", "blocked", "", False, None, "Xe buýt ngoài lớp đích v1 (G8)"))
            continue
        if "truck_bus" in rules and cls == "truck":
            rows.append(_row(a, "proposed", "review", "", False, box,
                             "COCO truck có thể là pickup hoặc xe tải nặng; cần người xem (G6)"))
            continue
        if cls in ("truck", "bus"):   # ablation: tắt truck_bus -> quay về đổi tên
            rows.append(_row(a, "proposed", "converted", "car", crowd and "crowd" in rules, box,
                             "Ablation: đổi tên thành car"))
            continue

        if crowd and "crowd" in rules:
            if cls in GL.TWO_WHEELERS:
                rows.append(_row(a, "proposed", "review", "", True, box,
                                 "Đám đông xe hai bánh: không xác định được người lái (G8)"))
            else:
                rows.append(_row(a, "proposed", "converted", cls, True, box,
                                 "Vùng đám đông giữ làm ignore (G2)"))
            continue

        if cls in GL.TWO_WHEELERS:
            if "rider" not in rules:
                rows.append(_row(a, "proposed", "converted", "cyclist", tiny(box), box,
                                 "Ablation: đổi tên thành cyclist"))
                continue
            rid = riders.get(a["annotation_id"], [])
            if rid:
                ubox = G.union_box([box] + [b for b in (_pixel_box(by_id[p], "clip" in rules) for p in rid) if b])
                rows.append(_row(a, "proposed", "converted", "cyclist", tiny(ubox), ubox,
                                 f"Hợp box xe và người lái {', '.join(rid)} (G4)"))
            else:
                rows.append(_row(a, "proposed", "blocked", "", False, None,
                                 "Xe hai bánh không có người: ngoài lớp đích v1 (G8)"))
            continue

        if cls == "person":
            if a["annotation_id"] in rider_of:
                rows.append(_row(a, "proposed", "blocked", "", False, None,
                                 f"Người lái; đã gộp vào cyclist {rider_of[a['annotation_id']]} (G4)"))
                continue
            if a["annotation_id"] in ambiguous:
                rows.append(_row(a, "proposed", "review", "", False, box,
                                 "Chồng lấn xe hai bánh nhưng không đủ điều kiện người lái (G5)"))
                continue

        # person thường hoặc car
        t = tiny(box)
        rows.append(_row(a, "proposed", "converted", cls, t, box,
                         "Box cao dưới 10px -> ignore (G3)" if t else "Chuyển theo guideline v1 (G1)"))
    return rows
