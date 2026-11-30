"""Bước 1: tạo data_manifest.csv (một dòng cho mỗi mẫu dùng trong evidence)."""
import argparse
import datetime as dt
import hashlib

import _bootstrap  # noqa: F401
from day16 import data as D
from day16 import paths as P

COLUMNS = ["sample_id", "source_name", "source_url", "source_version", "source_item_id", "access_date",
           "license_ref", "rights_status", "approved_use", "rights_checked_on", "rights_checked_by",
           "share_allowed", "transformations", "checksum", "role", "group_id"]
APPROVED_USE = "lab Day16 phi thương mại: học tập và nghiên cứu"


def rights_for(lic_url):
    """Trả về (rights_status, share_allowed, lý do) cho giấy phép ảnh COCO/Flickr."""
    u = (lic_url or "").lower()
    if "creativecommons.org/licenses/" in u:
        code = u.split("/licenses/")[1].split("/")[0]          # vd: by-nc-sa
        parts = code.split("-")
        if "nd" in parts:
            return "allowed", "no", "ND: không chia sẻ bản phái sinh (ảnh chồng box)"
        return "allowed", "yes", f"CC {code.upper()}: chia sẻ kèm ghi công" + ("; cùng giấy phép" if "sa" in parts else "")
    if "usa.gov" in u:
        return "allowed", "yes", "Tác phẩm của Chính phủ Hoa Kỳ"
    if "flickr.com/commons" in u:
        return "allowed", "review", "Flickr Commons: chưa rõ điều kiện chia sẻ phái sinh"
    return "review", "review", "Giấy phép chưa rõ"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--checker", default="Nguyen Thai Duong")
    args = ap.parse_args()
    today = dt.date.today().isoformat()
    subset = D.load_subset()
    lic = {l["id"]: l for l in subset["licenses"]}
    rows = []
    for im in subset["images"]:
        l = lic.get(im["license"], {})
        status, share, _ = rights_for(l.get("url"))
        rows.append({
            "sample_id": D.sample_id_of(im["id"]), "source_name": "COCO 2017 val",
            "source_url": im["coco_url"], "source_version": "instances_val2017.json (annotations_trainval2017.zip)",
            "source_item_id": im["id"], "access_date": subset["meta"]["access_date"],
            "license_ref": f"image: {l.get('name', '?')} {l.get('url', '')} | labels: COCO CC BY 4.0",
            "rights_status": status, "approved_use": APPROVED_USE,
            "rights_checked_on": today, "rights_checked_by": args.checker, "share_allowed": share,
            "transformations": "none (ảnh giữ nguyên; nhãn chuyển COCO xywh -> xyxy_pixel theo mapping v1)",
            "checksum": f"sha256:{im['sha256']}" if im.get("sha256") else "",
            "role": "pool" if status == "allowed" else "excluded", "group_id": "unknown",
        })
    syn_hash = hashlib.sha256(P.SYNTHETIC_CASES.read_bytes()).hexdigest() if P.SYNTHETIC_CASES.exists() else ""
    for sid in sorted({r["sample_id"] for r in D.read_csv(P.SYNTHETIC_CASES)}) if syn_hash else []:
        rows.append({
            "sample_id": sid, "source_name": "Ca biên tự tạo", "source_url": "edge_cases/synthetic_cases.csv",
            "source_version": "v1", "source_item_id": sid, "access_date": today,
            "license_ref": "Tự tạo bởi học viên; không chứa ảnh thật", "rights_status": "allowed",
            "approved_use": APPROVED_USE, "rights_checked_on": today, "rights_checked_by": args.checker,
            "share_allowed": "yes", "transformations": "none", "checksum": f"sha256:{syn_hash}",
            "role": "pool", "group_id": "synthetic",
        })
    D.write_csv(P.MANIFEST_CSV, rows, COLUMNS)
    from collections import Counter
    print(f"Ghi {len(rows)} dòng -> {P.MANIFEST_CSV}")
    print("  share_allowed:", dict(Counter(r["share_allowed"] for r in rows)))
    print("  role:", dict(Counter(r["role"] for r in rows)))


if __name__ == "__main__":
    main()
