"""Bước 0: tải nhãn COCO 2017 val và một tập nhỏ ảnh (mặc định 100 ảnh, seed 16).

Chỉ chọn ảnh có ít nhất một nhãn thuộc 6 lớp nguồn trong phạm vi
(person, bicycle, motorcycle, car, truck, bus). Không cần FiftyOne hay GPU.
"""
import argparse
import datetime as dt
import hashlib
import json
import random
import urllib.request
import zipfile

import _bootstrap  # noqa: F401
from day16 import guideline as GL
from day16 import paths as P

ANN_ZIP_URL = "http://images.cocodataset.org/annotations/annotations_trainval2017.zip"
MEMBER = "annotations/instances_val2017.json"


def download(url, dest):
    if dest.exists() and dest.stat().st_size > 0:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    print(f"  tải {url}")
    with urllib.request.urlopen(url, timeout=120) as r, open(tmp, "wb") as f:
        total = int(r.headers.get("Content-Length", 0)); done = 0
        while chunk := r.read(1 << 20):
            f.write(chunk); done += len(chunk)
            if total > 50 << 20:
                print(f"\r    {done >> 20}/{total >> 20} MB", end="", flush=True)
    if total > 50 << 20:
        print()
    tmp.rename(dest)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=100, help="số ảnh (slide 40: 60–200)")
    ap.add_argument("--seed", type=int, default=16)
    ap.add_argument("--skip-images", action="store_true")
    args = ap.parse_args()

    ann_json = P.RAW / "instances_val2017.json"
    if not ann_json.exists():
        zpath = P.RAW / "annotations_trainval2017.zip"
        download(ANN_ZIP_URL, zpath)
        with zipfile.ZipFile(zpath) as z, open(ann_json, "wb") as out:
            out.write(z.read(MEMBER))
    print(f"Đọc {ann_json}")
    coco = json.loads(ann_json.read_text(encoding="utf-8"))

    cats = [c for c in coco["categories"] if c["name"] in GL.SOURCE_CLASSES]
    cat_ids = {c["id"] for c in cats}
    anns = [a for a in coco["annotations"] if a["category_id"] in cat_ids]
    candidates = sorted({a["image_id"] for a in anns})
    chosen = sorted(random.Random(args.seed).sample(candidates, args.n))
    chosen_set = set(chosen)
    imgs = {im["id"]: im for im in coco["images"]}

    images = []
    for iid in chosen:
        im = imgs[iid]
        rec = {k: im[k] for k in ("id", "file_name", "width", "height", "license", "coco_url", "flickr_url", "date_captured")}
        if not args.skip_images:
            dest = P.IMAGES / im["file_name"]
            download(im["coco_url"], dest)
            rec["sha256"] = sha256(dest)
        images.append(rec)

    subset = {
        "meta": {
            "source": "COCO 2017 val (instances_val2017.json)",
            "annotation_url": ANN_ZIP_URL,
            "annotation_json_sha256": sha256(ann_json),
            "seed": args.seed, "n_images": args.n, "n_candidates": len(candidates),
            "selection_rule": "Ảnh có >=1 nhãn thuộc " + ", ".join(GL.SOURCE_CLASSES) + "; random.Random(seed).sample",
            "access_date": dt.date.today().isoformat(),
        },
        "licenses": coco["licenses"],
        "categories": cats,
        "images": images,
        "annotations": [a for a in anns if a["image_id"] in chosen_set],
    }
    P.SOURCE_JSON.parent.mkdir(parents=True, exist_ok=True)
    P.SOURCE_JSON.write_text(json.dumps(subset, ensure_ascii=False, indent=1), encoding="utf-8")
    n_crowd = sum(a.get("iscrowd", 0) for a in subset["annotations"])
    print(f"Xong: {len(images)} ảnh / {len(candidates)} ứng viên, {len(subset['annotations'])} nhãn (crowd: {n_crowd}) -> {P.SOURCE_JSON}")


if __name__ == "__main__":
    main()
