"""Bước 2b: điền kết quả kỳ vọng cho từng ca biên ngay trong terminal.

Thay cho việc sửa edge_cases/expected_real.csv bằng tay. Lưu lại sau mỗi ca nên có thể
thoát (q) rồi chạy lại để làm tiếp. Dùng --redo để sửa lại các ca đã điền.
"""
import argparse
import os
import shutil
import subprocess

import _bootstrap  # noqa: F401
from day16 import data as D
from day16 import geometry as G
from day16 import paths as P

HINTS = {
    "crowd": "Đám đông người/ô tô -> c + ignore=y (G2). Đám đông xe đạp/xe máy -> r + ignore=y (G8).",
    "nguoi-xe2banh": "Người NGỒI trên xe -> b (đã gộp vào cyclist, G4). Đi bộ/dắt xe/đứng cạnh -> c person (G5). Ảnh không đủ rõ -> r.",
    "xe-2-banh": "Có người ngồi trên -> c cyclist, box = hợp xe + người (gõ: u <mã người>). Không có người -> b (G8).",
    "sat-mep": "Chạm mép ảnh vẫn hợp lệ, giữ box tới mép (G1). Xét lớp như bình thường.",
    "nho": "Box cao dưới 10 px -> ignore=y (G3). Lớp theo đối tượng.",
    "xe-tai": "Pickup cỡ ô tô con -> c car. Xe tải nặng -> b. Không nhìn rõ -> r (G6).",
    "xe-buyt": "Xe buýt -> b (G8).",
}
CLASSES = {"1": "person", "2": "cyclist", "3": "car"}


def plain_box(a):
    """Box nguồn làm tròn gần nhất, cắt trong ảnh (chỉ là số học, không dùng quy tắc của bộ chuyển đổi)."""
    x1, y1, x2, y2 = G.coco_to_xyxy_float(a["bbox"])
    W, H = a["width"], a["height"]
    return (min(max(round(x1), 0), W), min(max(round(y1), 0), H), min(max(round(x2), 0), W), min(max(round(y2), 0), H))


def ask(prompt, valid=None, default=None):
    while True:
        v = input(prompt).strip()
        if not v and default is not None:
            return default
        if valid is None or v.lower() in valid:
            return v.lower() if valid else v
        print(f"  -> chỉ nhận: {', '.join(sorted(valid))}")


def ask_box(a, same_img):
    b = plain_box(a)
    print(f"  Box nguồn làm tròn: {b[0]} {b[1]} {b[2]} {b[3]}")
    while True:
        v = input("  Box? [Enter = box nguồn | u <mã1> <mã2>... = hợp với box các nhãn đó | 4 số x1 y1 x2 y2]: ").strip()
        if not v:
            return b
        parts = v.replace(",", " ").split()
        if parts[0].lower() == "u":
            ids = parts[1:]
            bad = [i for i in ids if i not in same_img]
            if not ids or bad:
                print(f"  -> mã không có trong ảnh này: {bad or '(trống)'}"); continue
            u = G.union_box([b] + [plain_box(same_img[i]) for i in ids])
            print(f"  -> box hợp: {u[0]} {u[1]} {u[2]} {u[3]}")
            return u
        try:
            x1, y1, x2, y2 = (int(p) for p in parts)
        except ValueError:
            print("  -> cần đúng 4 số nguyên"); continue
        if 0 <= x1 < x2 <= a["width"] and 0 <= y1 < y2 <= a["height"]:
            return (x1, y1, x2, y2)
        print(f"  -> box phải nằm trong ảnh {a['width']}x{a['height']} và x1<x2, y1<y2")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--redo", action="store_true", help="hỏi lại cả các ca đã điền")
    ap.add_argument("--no-open", action="store_true", help="không tự mở ảnh bằng lệnh `code`")
    args = ap.parse_args()
    if not P.EXPECTED_REAL.exists():
        raise SystemExit("Chưa có edge_cases/expected_real.csv – chạy 02_select_edge_cases.py trước.")
    if P.LOCK_FILE.exists():
        print("CẢNH BÁO: đã có LOCK.txt. Sửa kỳ vọng sau khi chốt sẽ làm bước 04 từ chối chạy cho tới khi chốt lại.")
    rows = D.read_csv(P.EXPECTED_REAL)
    anns = {a["annotation_id"]: a for a in D.load_real_annotations()}
    by_img = {}
    for a in anns.values():
        by_img.setdefault(a["sample_id"], {})[a["annotation_id"]] = a
    code_cli = shutil.which("code")

    def open_image(path):
        if args.no_open:
            return
        try:
            if os.name == "nt":
                os.startfile(path)                      # Windows: mở bằng trình xem ảnh mặc định
            elif code_cli:
                subprocess.run([code_cli, str(path)], check=False)
        except OSError as e:
            print(f"  (không tự mở được ảnh: {e} – hãy mở thủ công)")

    todo = [i for i, r in enumerate(rows) if args.redo or not r["exp_status"].strip()]
    print(f"{len(todo)} ca cần điền / tổng {len(rows)}. Gõ q bất cứ lúc nào ở câu hỏi trạng thái để lưu và thoát.\n")
    for n, i in enumerate(todo, 1):
        r = rows[i]
        a = anns[r["annotation_id"]]
        same = by_img[a["sample_id"]]
        print("=" * 78)
        print(f"[{n}/{len(todo)}] {r['annotation_id']} | loại ca: {r['case_tag']} | lớp nguồn: {a['source_class']}"
              f"{' (crowd)' if a['iscrowd'] else ''} | ảnh {a['sample_id']} {a['width']}x{a['height']}")
        print(f"  Ảnh xem: {r['review_image']}  (box đang xét màu hồng đậm)")
        open_image(P.ROOT / r["review_image"])
        others = [o for k, o in same.items() if k != a["annotation_id"]]
        if others:
            print("  Nhãn khác trong ảnh: " + "; ".join(
                f"{o['annotation_id']} {o['source_class']}{'(crowd)' if o['iscrowd'] else ''} {plain_box(o)}" for o in others[:12]))
        print(f"  Gợi ý guideline: {HINTS.get(r['case_tag'], '')}")
        st = ask("  Trạng thái? [c]onverted / [b]locked / [r]eview / [s]bỏ qua / [q]lưu và thoát: ", {"c", "b", "r", "s", "q"})
        if st == "q":
            break
        if st == "s":
            continue
        tc, ig, box = "", "false", None
        if st == "c":
            tc = CLASSES[ask("  Lớp đích? [1] person  [2] cyclist  [3] car: ", set(CLASSES))]
        if st in ("c", "r"):
            ig = "true" if ask("  ignore? [y/N]: ", {"y", "n"}, default="n") == "y" else "false"
            box = ask_box(a, same)
        note = input("  Ghi chú ngắn (vì sao chọn vậy, Enter để bỏ qua): ").strip()
        r.update(exp_status={"c": "converted", "b": "blocked", "r": "review"}[st], exp_target_class=tc, exp_ignore=ig,
                 exp_x1=box[0] if box else "", exp_y1=box[1] if box else "",
                 exp_x2=box[2] if box else "", exp_y2=box[3] if box else "", exp_note=note)
        D.write_csv(P.EXPECTED_REAL, rows, D.EXPECTED_REAL_COLUMNS)
        print(f"  ✓ đã lưu: {r['exp_status']} {tc} ignore={ig} box={box}")
    left = sum(1 for r in rows if not r["exp_status"].strip())
    print(f"\nCòn {left} ca chưa điền." + (" Chạy lại lệnh này để làm tiếp." if left else
                                          " Xong! Tiếp theo: python scripts/03_lock_expected.py"))


if __name__ == "__main__":
    main()
