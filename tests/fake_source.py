"""Tạo một 'COCO thu nhỏ' giả lập để chạy thử pipeline khi không có mạng (chỉ dùng cho test)."""
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw

LICENSES = [
    {"id": 1, "name": "Attribution-NonCommercial-ShareAlike License", "url": "http://creativecommons.org/licenses/by-nc-sa/2.0/"},
    {"id": 3, "name": "Attribution-NonCommercial-NoDerivs License", "url": "http://creativecommons.org/licenses/by-nc-nd/2.0/"},
    {"id": 4, "name": "Attribution License", "url": "http://creativecommons.org/licenses/by/2.0/"},
    {"id": 7, "name": "No known copyright restrictions", "url": "http://flickr.com/commons/usage/"},
]
CATS = [{"id": 1, "name": "person"}, {"id": 2, "name": "bicycle"}, {"id": 3, "name": "car"},
        {"id": 4, "name": "motorcycle"}, {"id": 6, "name": "bus"}, {"id": 8, "name": "truck"}]

# (image_id, license, [(ann_id, cat, iscrowd, [x,y,w,h])])
SPEC = [
    (101, 4, [(1, 1, 0, [50.3, 60.7, 40.2, 120.4]), (2, 3, 0, [500.5, 300.2, 139.5, 179.8]), (3, 1, 1, [0, 0, 200, 80])]),
    (102, 1, [(4, 4, 0, [200, 250, 120, 100]), (5, 1, 0, [220, 170, 70, 150]), (6, 2, 0, [400, 300, 90, 60]),
              (7, 1, 0, [480, 220, 40, 140])]),
    (103, 3, [(8, 8, 0, [10, 100, 200, 150]), (9, 6, 0, [300, 50, 300, 200]), (10, 1, 0, [600, 400, 5, 8])]),
    (104, 7, [(11, 3, 0, [100, 100, 80, 60]), (12, 2, 1, [300, 300, 200, 100])]),
]


def make(root: Path):
    img_dir = root / "data" / "images"; img_dir.mkdir(parents=True, exist_ok=True)
    images, anns = [], []
    for iid, lic, alist in SPEC:
        fn = f"{iid:012d}.jpg"
        im = Image.new("RGB", (640, 480), (90 + iid % 7 * 20, 120, 140))
        d = ImageDraw.Draw(im)
        for aid, cat, crowd, (x, y, w, h) in alist:
            d.rectangle([x, y, x + w, y + h], fill=(200, 200 - cat * 20, 80))
            anns.append({"id": aid, "image_id": iid, "category_id": cat, "iscrowd": crowd, "bbox": [x, y, w, h], "area": w * h})
        im.save(img_dir / fn)
        images.append({"id": iid, "file_name": fn, "width": 640, "height": 480, "license": lic,
                       "coco_url": f"http://images.cocodataset.org/val2017/{fn}", "flickr_url": f"http://farm.example/{iid}.jpg",
                       "date_captured": "2013-11-14", "sha256": hashlib.sha256((img_dir / fn).read_bytes()).hexdigest()})
    subset = {"meta": {"source": "FAKE", "seed": 16, "n_images": len(images), "n_candidates": len(images),
                       "access_date": "2026-11-30", "annotation_json_sha256": "fake"},
              "licenses": LICENSES, "categories": CATS, "images": images, "annotations": anns}
    p = root / "data" / "source" / "subset.json"; p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(subset), encoding="utf-8")
