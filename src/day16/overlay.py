"""Vẽ box chồng lên ảnh bằng Pillow."""
from PIL import Image, ImageDraw, ImageFont

COLORS = {"person": (230, 57, 70), "cyclist": (42, 157, 143), "car": (38, 70, 200),
          "src": (160, 160, 160), "review": (244, 162, 97), "focus": (255, 0, 255)}


def _font(size=14):
    import os
    windir = os.environ.get("WINDIR", r"C:\Windows")
    candidates = [
        "DejaVuSans.ttf", "arial.ttf",
        os.path.join(windir, "Fonts", "arial.ttf"),
        os.path.join(windir, "Fonts", "segoeui.ttf"),
        os.path.join(windir, "Fonts", "tahoma.ttf"),
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for name in candidates:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


def _dashed_rect(d, box, color, width=2, dash=6):
    x1, y1, x2, y2 = box
    for (a, b) in (((x1, y1), (x2, y1)), ((x2, y1), (x2, y2)), ((x2, y2), (x1, y2)), ((x1, y2), (x1, y1))):
        length = max(abs(b[0] - a[0]), abs(b[1] - a[1]))
        for s in range(0, int(length), dash * 2):
            t0, t1 = s / max(length, 1), min(s + dash, length) / max(length, 1)
            d.line([(a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0),
                    (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)], fill=color, width=width)


def open_or_blank(path, width, height):
    if path is not None and path.exists():
        return Image.open(path).convert("RGB")
    return Image.new("RGB", (width, height), (235, 235, 235))


def draw_boxes(img, items, title=""):
    """items: list of dict(box=(x1,y1,x2,y2), label=str, color=tuple, dashed=bool, thick=bool)."""
    im = img.copy()
    d = ImageDraw.Draw(im)
    f = _font(max(12, im.width // 60))
    for it in items:
        b = it["box"]
        w = 4 if it.get("thick") else 2
        if it.get("dashed"):
            _dashed_rect(d, b, it["color"], width=w)
        else:
            d.rectangle(b, outline=it["color"], width=w)
        if it.get("label"):
            tx, ty = b[0] + 2, max(0, b[1] - f.size - 4)
            tb = d.textbbox((tx, ty), it["label"], font=f)
            d.rectangle(tb, fill=(0, 0, 0))
            d.text((tx, ty), it["label"], fill=it["color"], font=f)
    if title:
        tb = d.textbbox((4, 4), title, font=f)
        d.rectangle(tb, fill=(255, 255, 255))
        d.text((4, 4), title, fill=(0, 0, 0), font=f)
    return im


def side_by_side(left, right, gap=8):
    w = left.width + right.width + gap
    h = max(left.height, right.height)
    out = Image.new("RGB", (w, h), (255, 255, 255))
    out.paste(left, (0, 0))
    out.paste(right, (left.width + gap, 0))
    return out
