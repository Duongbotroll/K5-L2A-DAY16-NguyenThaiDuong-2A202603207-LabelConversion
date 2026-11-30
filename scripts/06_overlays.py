"""Bước 6: vẽ ảnh chồng box (baseline | proposed, kỳ vọng nét đứt).

Ảnh có share_allowed=yes (và ca tự tạo) -> evidence/overlays/ (được commit).
Ảnh còn lại -> work/overlays_private/ (không commit).
"""
import argparse
import random
from collections import defaultdict

import _bootstrap  # noqa: F401
from day16 import data as D
from day16 import overlay as O
from day16 import paths as P

EXP_COLOR = (255, 200, 0)   # vàng: kết quả kỳ vọng (nét đứt)


def items_for(rows, focus_id=None):
    out = []
    for r in rows:
        if r["x1"] == "":
            continue
        box = tuple(int(r[k]) for k in ("x1", "y1", "x2", "y2"))
        color = O.COLORS.get(r["target_class"], O.COLORS["review"])
        lab = r["target_class"] or r["status"]
        if r["ignore"] == "true":
            lab += " (ignore)"
        out.append({"box": box, "color": color, "dashed": r["ignore"] == "true",
                    "thick": r["annotation_id"] == focus_id, "label": f"{r['annotation_id']} {lab}"})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--random", type=int, default=6, help="số ảnh ngẫu nhiên thêm để kiểm bằng mắt")
    ap.add_argument("--seed", type=int, default=16)
    args = ap.parse_args()

    rows = D.read_csv(P.ANNOTATIONS_CSV)
    manifest = {r["sample_id"]: r for r in D.read_csv(P.MANIFEST_CSV)}
    files = {}
    lic = {}
    if P.SOURCE_JSON.exists():
        subset = D.load_subset()
        licmap = {l["id"]: l for l in subset["licenses"]}
        for im in subset["images"]:
            sid = D.sample_id_of(im["id"])
            files[sid] = P.IMAGES / im["file_name"]
            lic[sid] = (im, licmap.get(im["license"], {}))
    by_img = defaultdict(lambda: defaultdict(list))
    for r in rows:
        by_img[r["sample_id"]][r["method"]].append(r)

    P.OVERLAYS.mkdir(parents=True, exist_ok=True)
    P.PRIVATE_OVERLAYS.mkdir(parents=True, exist_ok=True)
    shared, private = [], 0

    def save(img, sid, name):
        nonlocal private
        if manifest.get(sid, {}).get("share_allowed") == "yes":
            img.save(P.OVERLAYS / name, quality=88); shared.append((name, sid))
        else:
            img.save(P.PRIVATE_OVERLAYS / name, quality=88); private += 1

    exp_rows = [r for r in rows if r["method"] == "expected"]
    for e in exp_rows:
        sid, aid = e["sample_id"], e["annotation_id"]
        W, H = int(e["width"]), int(e["height"])
        base_img = O.open_or_blank(files.get(sid), W, H)
        exp_item = items_for([e])
        for it in exp_item:
            it.update(color=EXP_COLOR, dashed=True, label="kỳ vọng", thick=False)
        panels = []
        for m in ("baseline", "proposed"):
            mine = [r for r in by_img[sid][m] if r["annotation_id"] == aid][0]
            others = [r for r in by_img[sid][m] if r["annotation_id"] != aid]
            panels.append(O.draw_boxes(base_img, items_for(others) + exp_item + items_for([mine], aid),
                                       title=f"{m}: {aid} -> {mine['status']} {mine['target_class']} | nét đứt vàng = kỳ vọng"))
        save(O.side_by_side(*panels), sid, f"case_{e['case_tag']}_{aid}_{sid}.jpg")

    real_share = sorted(s for s in by_img if s.startswith("coco-") and manifest.get(s, {}).get("share_allowed") == "yes")
    for sid in random.Random(args.seed).sample(real_share, min(args.random, len(real_share))):
        im = O.open_or_blank(files.get(sid), int(by_img[sid]["proposed"][0]["width"]), int(by_img[sid]["proposed"][0]["height"]))
        save(O.draw_boxes(im, items_for(by_img[sid]["proposed"]), title=f"proposed v1 - mẫu ngẫu nhiên {sid}"),
             sid, f"random_{sid}.jpg")

    lines = ["# Ghi công ảnh chồng box", "",
             "Ảnh nền lấy từ COCO 2017 val (Lin et al., 2014); ảnh gốc thuộc tác giả trên Flickr theo giấy phép ghi bên dưới.",
             "Box vẽ chồng là bản phái sinh do học viên tạo cho lab Day 16 (phi thương mại). Ảnh có điều khoản SA được chia sẻ lại theo cùng giấy phép.",
             "Ảnh `case_*_syn-*` là nền trống của ca tự tạo, không chứa ảnh thật.", "",
             "| File | Mẫu | Ảnh gốc | Flickr | Giấy phép |", "| --- | --- | --- | --- | --- |"]
    for name, sid in shared:
        if sid in lic:
            im, l = lic[sid]
            lines.append(f"| {name} | {sid} | {im['coco_url']} | {im.get('flickr_url', '')} | [{l.get('name', '?')}]({l.get('url', '')}) |")
    (P.OVERLAYS / "ATTRIBUTION.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Ảnh được chia sẻ: {len(shared)} -> {P.OVERLAYS}; ảnh riêng tư: {private} -> {P.PRIVATE_OVERLAYS}")


if __name__ == "__main__":
    main()
