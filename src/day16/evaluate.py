"""Kiểm tra cấu trúc, hình học và so khớp ca biên."""
from collections import Counter, defaultdict

from . import guideline as GL

COORDS = ("x1", "y1", "x2", "y2")


def coords_of(row):
    vals = [str(row.get(k, "")).strip() for k in COORDS]
    if all(v == "" for v in vals):
        return None
    try:
        return tuple(int(v) for v in vals)
    except ValueError:
        return "invalid"


def box_errors(row):
    """Lỗi box của một dòng. Trả về danh sách mã lỗi (rỗng nếu không lỗi)."""
    errs = []
    c = coords_of(row)
    st, ign = row["status"], row["ignore"]
    if c == "invalid":
        return ["toa_do_khong_phai_so_nguyen_hoac_thieu"]
    if c is None:
        if st == "converted" and ign == "false":
            errs.append("thieu_toa_do")
        return errs
    W, H = int(row["width"]), int(row["height"])
    x1, y1, x2, y2 = c
    if x1 < 0 or y1 < 0 or x2 > W or y2 > H:
        errs.append("ngoai_bien_anh")
    if x2 <= x1 or y2 <= y1:
        errs.append("box_rong")
    if st == "converted" and row["target_class"] not in GL.TARGET_CLASSES:
        errs.append("lop_dich_khong_hop_le")
    return errs


def match(row, exp, tol=GL.TOLERANCE_PX):
    """So một dòng (baseline/proposed) với dòng expected. Trả về danh sách điểm lệch."""
    diffs = []
    for k in ("status", "target_class", "ignore"):
        if str(row[k]).strip() != str(exp[k]).strip():
            diffs.append(f"{k}: {row[k] or '∅'} ≠ {exp[k] or '∅'}")
    cr, ce = coords_of(row), coords_of(exp)
    if ce is None and cr is not None:
        diffs.append("có box nhưng kỳ vọng không có box")
    elif ce is not None and cr is None:
        diffs.append("thiếu box")
    elif ce is not None and cr is not None:
        if cr == "invalid" or ce == "invalid":
            diffs.append("tọa độ không hợp lệ")
        else:
            d = max(abs(a - b) for a, b in zip(cr, ce))
            if d > tol:
                diffs.append(f"box lệch {d}px > {tol}px: {cr} ≠ {ce}")
    return diffs


def summarize(rows, expected_rows, tol=GL.TOLERANCE_PX):
    exp_by_id = {e["annotation_id"]: e for e in expected_rows}
    out = {"tolerance_px": tol, "methods": {}}
    for m in ("baseline", "proposed"):
        mrows = [r for r in rows if r["method"] == m]
        status = Counter(r["status"] for r in mrows)
        ignore_conv = sum(1 for r in mrows if r["status"] == "converted" and r["ignore"] == "true")
        per_class = Counter(r["target_class"] for r in mrows if r["status"] == "converted")
        err_counter, err_rows = Counter(), []
        for r in mrows:
            e = box_errors(r)
            for code in e:
                err_counter[code] += 1
            if e:
                err_rows.append((r["annotation_id"], e))
        cases = defaultdict(lambda: [0, 0])
        mism = []
        for r in mrows:
            ex = exp_by_id.get(r["annotation_id"])
            if not ex:
                continue
            d = match(r, ex, tol)
            cases[ex["case_tag"]][1] += 1
            if not d:
                cases[ex["case_tag"]][0] += 1
            else:
                deferred = r["status"] == "review" and ex["status"] != "review"
                mism.append({"annotation_id": r["annotation_id"], "sample_id": r["sample_id"],
                             "case_tag": ex["case_tag"], "diffs": d, "deferred_to_review": deferred})
        n_ok = sum(v[0] for v in cases.values())
        n_all = sum(v[1] for v in cases.values())
        out["methods"][m] = {
            "n_annotations": len(mrows),
            "status": dict(status), "converted_ignore": ignore_conv,
            "converted_per_class": dict(per_class),
            "box_errors": dict(err_counter), "n_rows_with_box_error": len(err_rows),
            "box_error_examples": err_rows[:10],
            "edge_match": [n_ok, n_all],
            "edge_deferred_to_review": sum(1 for x in mism if x["deferred_to_review"]),
            "edge_match_by_tag": {k: v for k, v in sorted(cases.items())},
            "mismatches": mism,
        }
    return out


def ablation(anns, expected_rows, convert_fn, all_rules, tol=GL.TOLERANCE_PX):
    exp_by_id = {e["annotation_id"]: e for e in expected_rows}

    def score(rules):
        rows = convert_fn(anns, rules=rules)
        ok = sum(1 for r in rows if r["annotation_id"] in exp_by_id and not match(r, exp_by_id[r["annotation_id"]], tol))
        return ok

    res = {"full": score(all_rules)}
    for rule in all_rules:
        res[f"without_{rule}"] = score(tuple(x for x in all_rules if x != rule))
    res["n_cases"] = len(exp_by_id)
    return res
