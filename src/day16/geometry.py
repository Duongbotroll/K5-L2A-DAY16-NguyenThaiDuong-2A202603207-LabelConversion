"""Hàm hình học cho box. Quy ước nội bộ: xyxy = (x1, y1, x2, y2)."""
import math


def coco_to_xyxy_float(b):
    x, y, w, h = b
    return (x, y, x + w, y + h)


def coco_to_xyxy_naive(b):
    """Cách của baseline: làm tròn từng giá trị, không cắt về biên."""
    x1, y1, x2, y2 = coco_to_xyxy_float(b)
    return (round(x1), round(y1), round(x2), round(y2))


def coco_to_xyxy_pixel(b, width, height):
    """Cách của guideline v1: làm tròn ra ngoài rồi cắt về biên ảnh.
    Trả về None nếu box rỗng sau khi cắt (G7)."""
    x1, y1, x2, y2 = coco_to_xyxy_float(b)
    return clip_box((math.floor(x1), math.floor(y1), math.ceil(x2), math.ceil(y2)), width, height)


def clip_box(box, width, height):
    x1, y1, x2, y2 = box
    x1, x2 = max(0, min(x1, width)), max(0, min(x2, width))
    y1, y2 = max(0, min(y1, height)), max(0, min(y2, height))
    if x2 <= x1 or y2 <= y1:
        return None
    return (int(x1), int(y1), int(x2), int(y2))


def area(box):
    x1, y1, x2, y2 = box
    return max(0.0, x2 - x1) * max(0.0, y2 - y1)


def intersection(a, b):
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    return max(0.0, x2 - x1) * max(0.0, y2 - y1)


def ioa(a, b):
    """Diện tích giao / diện tích của b."""
    ab = area(b)
    return intersection(a, b) / ab if ab > 0 else 0.0


def union_box(boxes):
    return (min(b[0] for b in boxes), min(b[1] for b in boxes),
            max(b[2] for b in boxes), max(b[3] for b in boxes))


def touches_border(b_float, width, height, eps=1.0):
    x1, y1, x2, y2 = b_float
    return x1 <= eps or y1 <= eps or x2 >= width - eps or y2 >= height - eps


# ---- chuyển đổi hai chiều (kiểm tra round-trip, slide 34) ----
def xyxy_to_coco(box):
    x1, y1, x2, y2 = box
    return [x1, y1, x2 - x1, y2 - y1]


def xyxy_to_yolo(box, width, height):
    x1, y1, x2, y2 = box
    return [(x1 + x2) / 2 / width, (y1 + y2) / 2 / height, (x2 - x1) / width, (y2 - y1) / height]


def yolo_to_xyxy(v, width, height):
    cx, cy, w, h = v
    return (round((cx - w / 2) * width), round((cy - h / 2) * height),
            round((cx + w / 2) * width), round((cy + h / 2) * height))
