"""Bước 5: tính chỉ số từ evidence/annotations.csv, chạy ablation, ghi báo cáo kết quả và chèn vào README."""
import json

import _bootstrap  # noqa: F401
from day16 import convert as C
from day16 import data as D
from day16 import evaluate as E
from day16 import guideline as GL
from day16 import paths as P
from day16.pipeline import check_lock, load_all

START, END = "<!-- AUTO-RESULTS:START -->", "<!-- AUTO-RESULTS:END -->"


def pct(a, b):
    return f"{a}/{b} ({100 * a / b:.1f}%)" if b else f"{a}/{b}"


def render(m, abl, rt, locked_problem, n_real, n_syn, n_images):
    b, p = m["methods"]["baseline"], m["methods"]["proposed"]
    L = []
    if locked_problem:
        L.append(f"> ⚠️ Kết quả chạy khi **chưa chốt** kỳ vọng ({locked_problem}). Không dùng để nộp.\n")
    L.append(f"Lô đầu vào: **{b['n_annotations']} nhãn nguồn** ({n_images} ảnh COCO + ca tự tạo). "
             f"Ca biên có kết quả kỳ vọng: **{n_real} ca thật + {n_syn} ca tự tạo**. Đơn vị đếm: nhãn (annotation). "
             f"Dung sai tọa độ ±{m['tolerance_px']} px.\n")
    L.append("**Trạng thái chuyển nhãn**\n")
    L.append("| Cách | converted | trong đó ignore | blocked | review | Tổng |")
    L.append("| --- | --- | --- | --- | --- | --- |")
    for name, x in (("Baseline (chỉ đổi tên lớp)", b), ("Proposed (guideline v1)", p)):
        s = x["status"]
        L.append(f"| {name} | {s.get('converted', 0)} | {x['converted_ignore']} | {s.get('blocked', 0)} | {s.get('review', 0)} | {x['n_annotations']} |")
    L.append("\n**Lớp đích sau khi chuyển (converted)**\n")
    L.append("| Cách | " + " | ".join(GL.TARGET_CLASSES) + " | khác |")
    L.append("| --- |" + " --- |" * (len(GL.TARGET_CLASSES) + 1))
    for name, x in (("Baseline", b), ("Proposed", p)):
        pc = x["converted_per_class"]
        other = sum(v for k, v in pc.items() if k not in GL.TARGET_CLASSES)
        L.append(f"| {name} | " + " | ".join(str(pc.get(c, 0)) for c in GL.TARGET_CLASSES) + f" | {other} |")
    L.append("\n**Lỗi box (kiểm tra hình học trên mọi dòng)**\n")
    codes = sorted(set(b["box_errors"]) | set(p["box_errors"]))
    L.append("| Cách | Số dòng lỗi | " + " | ".join(codes or ["(không có)"]) + " |")
    L.append("| --- | --- |" + " --- |" * max(1, len(codes)))
    for name, x in (("Baseline", b), ("Proposed", p)):
        L.append(f"| {name} | {pct(x['n_rows_with_box_error'], x['n_annotations'])} | "
                 + " | ".join(str(x["box_errors"].get(c, 0)) for c in codes or ["-"]) + " |")
    L.append("\n**Tỷ lệ ca biên khớp kết quả kỳ vọng**\n")
    L.append(f"| Loại ca | Baseline | Proposed |")
    L.append("| --- | --- | --- |")
    for t in sorted(set(b["edge_match_by_tag"]) | set(p["edge_match_by_tag"])):
        bb, pp = b["edge_match_by_tag"].get(t, [0, 0]), p["edge_match_by_tag"].get(t, [0, 0])
        L.append(f"| {t} | {pct(*bb)} | {pct(*pp)} |")
    L.append(f"| **Tổng** | **{pct(*b['edge_match'])}** | **{pct(*p['edge_match'])}** |")
    L.append(f"| Lệch do chuyển sang review (để người xem) | {b['edge_deferred_to_review']} | {p['edge_deferred_to_review']} |")
    L.append(f"| Lệch do ra nhãn sai | {b['edge_match'][1] - b['edge_match'][0] - b['edge_deferred_to_review']} | "
             f"{p['edge_match'][1] - p['edge_match'][0] - p['edge_deferred_to_review']} |")
    bo, bn = b["edge_match"]; po, pn = p["edge_match"]
    if bn and pn:
        L.append(f"\nChênh lệch: {100 * po / pn - 100 * bo / bn:+.1f} điểm phần trăm (proposed − baseline).")
    L.append("\n**Ablation – bỏ từng quy tắc của proposed (thử thách bổ sung)**\n")
    L.append("| Cấu hình | Ca biên khớp |")
    L.append("| --- | --- |")
    for k, v in abl.items():
        if k != "n_cases":
            L.append(f"| {k} | {pct(v, abl['n_cases'])} |")
    L.append(f"\n**Kiểm tra hai chiều** (xyxy → COCO → xyxy; xyxy → YOLO → xyxy): {rt.get('checked', 0)} box, "
             f"lỗi COCO {len(rt.get('coco_fail', []))}, lỗi YOLO >1px {len(rt.get('yolo_fail_gt1px', []))}.")
    L.append("\n**Các ca proposed lệch kỳ vọng** (dùng cho phần phân tích lỗi)\n")
    if not p["mismatches"]:
        L.append("- (không có)")
    for mm in p["mismatches"]:
        kind = "chuyển review" if mm["deferred_to_review"] else "SAI"
        L.append(f"- [{kind}] `{mm['annotation_id']}` ({mm['case_tag']}, {mm['sample_id']}): " + "; ".join(mm["diffs"]))
    L.append("\n**Ví dụ baseline lệch kỳ vọng** (tối đa 8)\n")
    for mm in b["mismatches"][:8]:
        L.append(f"- `{mm['annotation_id']}` ({mm['case_tag']}): " + "; ".join(mm["diffs"]))
    L.append("\nẢnh chồng box: `evidence/overlays/` (chỉ ảnh có `share_allowed=yes`). Số liệu đầy đủ: `outputs/metrics.json`.")
    return "\n".join(L)


def main():
    rows = D.read_csv(P.ANNOTATIONS_CSV)
    expected = [r for r in rows if r["method"] == "expected"]
    m = E.summarize(rows, expected)
    anns, exp2, _ = load_all()
    exp_ids = {e["annotation_id"] for e in expected}
    abl = E.ablation(anns, [e for e in exp2 if e["annotation_id"] in exp_ids], C.convert_proposed, C.ALL_RULES)
    rt = json.loads((P.OUTPUTS / "roundtrip.json").read_text()) if (P.OUTPUTS / "roundtrip.json").exists() else {}
    problem = check_lock()
    n_syn = sum(1 for e in expected if e["annotation_id"].startswith("syn-"))
    n_images = len({a["sample_id"] for a in anns if a["sample_id"].startswith("coco-")})
    md = render(m, abl, rt, problem, len(expected) - n_syn, n_syn, n_images)

    P.OUTPUTS.mkdir(exist_ok=True)
    (P.OUTPUTS / "metrics.json").write_text(json.dumps({"summary": m, "ablation": abl, "roundtrip": rt,
                                                        "locked": problem is None}, ensure_ascii=False, indent=1), encoding="utf-8")
    (P.OUTPUTS / "results.md").write_text(md + "\n", encoding="utf-8")
    if P.README.exists():
        s = P.README.read_text(encoding="utf-8")
        if START in s and END in s:
            s = s[: s.index(START) + len(START)] + "\n" + md + "\n" + s[s.index(END):]
            P.README.write_text(s, encoding="utf-8")
            print("Đã chèn kết quả vào README.md")
    print(md)


if __name__ == "__main__":
    main()
