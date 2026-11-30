"""Bước 3: kiểm tra và CHỐT kết quả kỳ vọng trước khi chạy bộ chuyển đổi.

Ghi mã băm của các file kỳ vọng vào edge_cases/LOCK.txt. Bước 04 sẽ từ chối chấm
nếu file kỳ vọng bị sửa sau khi chốt. Nhớ git commit ngay sau bước này làm bằng chứng thời điểm.
"""
import datetime as dt
import hashlib

import _bootstrap  # noqa: F401
from day16 import data as D
from day16 import guideline as GL
from day16 import paths as P


def check_rows(rows, src):
    errs = []
    for r in rows:
        aid = r["annotation_id"]
        st, tc, ig = r["exp_status"].strip(), r["exp_target_class"].strip(), r["exp_ignore"].strip().lower()
        xs = [r[k].strip() for k in ("exp_x1", "exp_y1", "exp_x2", "exp_y2")]
        if not st:
            errs.append(f"{src}:{aid} chưa điền exp_status"); continue
        if st not in ("converted", "blocked", "review"):
            errs.append(f"{src}:{aid} exp_status không hợp lệ: {st}")
        if ig not in ("true", "false"):
            errs.append(f"{src}:{aid} exp_ignore phải là true/false")
        if st == "converted" and tc not in GL.TARGET_CLASSES:
            errs.append(f"{src}:{aid} converted cần exp_target_class thuộc {GL.TARGET_CLASSES}")
        if any(xs) and not all(xs):
            errs.append(f"{src}:{aid} điền đủ 4 tọa độ hoặc để trống cả 4")
        if all(xs):
            try:
                x1, y1, x2, y2 = (int(v) for v in xs)
                if not (0 <= x1 < x2 <= int(r["width"]) and 0 <= y1 < y2 <= int(r["height"])):
                    errs.append(f"{src}:{aid} box kỳ vọng nằm ngoài ảnh hoặc rỗng")
            except ValueError:
                errs.append(f"{src}:{aid} tọa độ phải là số nguyên")
        if st == "converted" and ig == "false" and not all(xs):
            errs.append(f"{src}:{aid} converted + ignore=false cần đủ 4 tọa độ")
    return errs


def main():
    errs = check_rows(D.read_csv(P.SYNTHETIC_CASES), "synthetic")
    if P.EXPECTED_REAL.exists():
        errs += check_rows(D.read_csv(P.EXPECTED_REAL), "real")
    else:
        print("Cảnh báo: chưa có expected_real.csv (chưa chạy bước 02) - chỉ chốt ca tự tạo.")
    if errs:
        print("Chưa chốt được, sửa các lỗi sau:")
        print("\n".join("  - " + e for e in errs))
        raise SystemExit(1)
    lines = [f"locked_at: {dt.datetime.now().isoformat(timespec='seconds')}"]
    for p in (P.SYNTHETIC_CASES, P.EXPECTED_REAL):
        if p.exists():
            lines.append(f"{p.name}: sha256:{hashlib.sha256(p.read_bytes()).hexdigest()}")
    P.LOCK_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print('Đã chốt. Commit ngay: git add -A ; git commit -m "Chot ket qua ky vong ca bien" ; git push')


if __name__ == "__main__":
    main()
