"""Bước 7: tự kiểm bài nộp theo README đề E (tên cột, giá trị, quy tắc điền, quyền chia sẻ, báo cáo).

Thoát với mã 1 nếu có LỖI. CẢNH BÁO thì nên xem lại nhưng không chặn.
"""
import json
import re
from collections import defaultdict

import _bootstrap  # noqa: F401
from day16 import data as D
from day16 import evaluate as E
from day16 import paths as P

HEADERS = {
    "data_manifest.csv": "sample_id,source_name,source_url,source_version,source_item_id,access_date,license_ref,rights_status,approved_use,rights_checked_on,rights_checked_by,share_allowed,transformations,checksum,role,group_id",
    "evidence/mapping.csv": "source_class,target_class,action,rule,version",
    "evidence/annotations.csv": "annotation_id,sample_id,method,source_class,status,target_class,ignore,width,height,x1,y1,x2,y2,reason,case_tag",
}
REPORT_HEADINGS = ["### Vấn đề và nghiên cứu", "### Dữ liệu và quyền sử dụng", "### Cài đặt và chạy lại",
                   "### Đối chứng và kết quả", "### Phân tích lỗi và bước tiếp theo", "### Demo và đóng góp"]
STATUS = {"converted", "blocked", "review"}

errors, warnings = [], []
err = errors.append
warn = warnings.append


def main():
    # 1. Tên cột giữ nguyên
    for rel, h in HEADERS.items():
        p = P.ROOT / rel
        if not p.exists():
            err(f"Thiếu file {rel}"); continue
        first = p.read_text(encoding="utf-8").splitlines()[0].lstrip("﻿")
        if first != h:
            err(f"{rel}: tiêu đề cột khác mẫu")

    # 2. submission.json
    s = json.loads(P.SUBMISSION_JSON.read_text(encoding="utf-8"))
    if s.get("schema") != "day16-codex-v1": err("submission.json: schema phải giữ nguyên day16-codex-v1")
    if s.get("track") != "E": err("submission.json: track phải là E")
    if s.get("status") not in ("completed", "partial"):
        warn(f"submission.json: status đang là '{s.get('status')}' – đổi thành completed/partial khi nộp")
    if not s.get("group_id"): err("submission.json: thiếu group_id")
    pr = s.get("protocol", {})
    for k in ("pool", "split_rule", "verification_rule", "target_guideline"):
        if not str(pr.get(k, "")).strip(): err(f"submission.json: protocol.{k} còn trống")
    for k in ("baseline", "proposed"):
        if not pr.get(k, {}).get("name"): err(f"submission.json: protocol.{k}.name còn trống")
    if pr.get("evaluation_unit") != "annotation": err("protocol.evaluation_unit phải là annotation")
    if pr.get("box_coordinates") != "xyxy_pixel": err("protocol.box_coordinates phải là xyxy_pixel")
    if not isinstance(pr.get("tolerance_px"), (int, float)): err("protocol.tolerance_px phải là số")

    # 3. manifest
    man = D.read_csv(P.MANIFEST_CSV)
    mid = {r["sample_id"]: r for r in man}
    if len(mid) != len(man): err("data_manifest.csv: sample_id bị trùng")
    for r in man:
        if r["rights_status"] not in ("allowed", "review", "blocked"): err(f"manifest {r['sample_id']}: rights_status sai")
        if r["share_allowed"] not in ("yes", "no", "review"): err(f"manifest {r['sample_id']}: share_allowed sai")
        if r["role"] not in ("train", "dev", "pool", "test", "excluded"): err(f"manifest {r['sample_id']}: role sai")
        if r["rights_status"] != "allowed" and r["role"] != "excluded":
            err(f"manifest {r['sample_id']}: quyền chưa rõ phải đưa vào excluded")
        for k in ("source_name", "source_url", "license_ref", "approved_use", "rights_checked_on", "rights_checked_by", "group_id"):
            if not r[k].strip(): err(f"manifest {r['sample_id']}: thiếu {k}")
    n_real = sum(1 for r in man if r["source_name"].startswith("COCO"))
    if not 60 <= n_real <= 200: warn(f"Slide 40 gợi ý 60–200 ảnh; hiện có {n_real} ảnh thật")

    # 4. mapping
    mp = D.read_csv(P.MAPPING_CSV)
    if not mp: err("evidence/mapping.csv trống")
    for r in mp:
        if r["action"] not in STATUS: err(f"mapping: action sai '{r['action']}'")
        if not r["version"].strip(): err("mapping: thiếu version")
        if not r["rule"].strip(): err("mapping: thiếu rule")
    targets = {r["target_class"] for r in mp if r["action"] == "converted" and r["target_class"]}
    if len(targets) < 2: err(f"Cần ít nhất 2 lớp đích, hiện có {sorted(targets)}")

    # 5. annotations
    an = D.read_csv(P.ANNOTATIONS_CSV)
    if not an: err("evidence/annotations.csv trống")
    groups = defaultdict(list)
    for r in an:
        groups[r["annotation_id"]].append(r)
        tag = f"annotations {r['annotation_id']}/{r['method']}"
        if r["method"] not in ("baseline", "proposed", "expected"): err(f"{tag}: method sai")
        if r["status"] not in STATUS: err(f"{tag}: status sai")
        if r["ignore"] not in ("true", "false"): err(f"{tag}: ignore phải là true/false")
        if r["sample_id"] not in mid: err(f"{tag}: sample_id không có trong manifest")
        elif mid[r["sample_id"]]["role"] == "excluded": err(f"{tag}: mẫu đã excluded vẫn nằm trong lô")
        c = E.coords_of(r)
        if c == "invalid": err(f"{tag}: tọa độ phải đủ 4 số nguyên hoặc để trống cả 4")
        if r["status"] == "converted" and r["ignore"] == "false" and c is None:
            err(f"{tag}: converted + ignore=false phải có đủ 4 tọa độ")
        if c is None and not r["reason"].strip(): err(f"{tag}: không có box thì phải ghi lý do")
        if r["method"] == "expected" and not r["case_tag"].strip(): err(f"{tag}: dòng expected cần case_tag")
    n_cases = 0
    for aid, rs in groups.items():
        ms = [r["method"] for r in rs]
        if ms.count("baseline") != 1 or ms.count("proposed") != 1:
            err(f"{aid}: cần đúng 1 dòng baseline và 1 dòng proposed")
        if ms.count("expected") > 1: err(f"{aid}: nhiều hơn 1 dòng expected")
        n_cases += ms.count("expected")
        for k in ("sample_id", "source_class", "width", "height"):
            if len({r[k] for r in rs}) != 1: err(f"{aid}: {k} khác nhau giữa các dòng")
    if n_cases == 0: err("Chưa có dòng expected nào cho ca biên")

    # 6. ảnh chia sẻ
    for f in P.OVERLAYS.glob("*.jpg"):
        m = re.search(r"(coco-\d{12}|syn-\d+)", f.name)
        if m and mid.get(m.group(1), {}).get("share_allowed") != "yes":
            err(f"evidence/overlays/{f.name}: mẫu không có quyền chia sẻ")
    if not any(P.OVERLAYS.glob("*.jpg")): warn("Chưa có ảnh chồng box trong evidence/overlays/")

    # 7. chốt kỳ vọng
    from day16.pipeline import check_lock
    pb = check_lock()
    if pb: err(f"Kỳ vọng chưa được chốt hợp lệ: {pb}")

    # 8. README
    rd = P.README.read_text(encoding="utf-8")
    for h in REPORT_HEADINGS:
        if h not in rd: err(f"README thiếu mục '{h}'")
    for ph in ("[Nêu", "[Ghi", "[Mô tả"):
        if ph in rd: err(f"README còn chỗ trống mẫu '{ph}…'")
    todo = rd.count("TODO")
    if todo: warn(f"README còn {todo} chỗ TODO cần tự viết")

    print(f"Đã kiểm: {len(man)} mẫu, {len(mp)} dòng mapping, {len(an)} dòng annotations, {n_cases} ca biên.")
    for w in warnings: print("CẢNH BÁO:", w)
    for e in errors[:60]: print("LỖI:", e)
    if len(errors) > 60: print(f"... và {len(errors) - 60} lỗi khác")
    print("KẾT QUẢ:", "ĐẠT" if not errors else f"CHƯA ĐẠT ({len(errors)} lỗi)")
    raise SystemExit(1 if errors else 0)


if __name__ == "__main__":
    main()
