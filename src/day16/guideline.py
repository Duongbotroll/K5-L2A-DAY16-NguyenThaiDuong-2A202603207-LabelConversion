"""Hằng số và bảng ánh xạ của guideline DAY16-TARGET v1 (xem guideline/target_guideline_v1.md)."""

VERSION = "v1"
TARGET_CLASSES = ("person", "cyclist", "car")
SOURCE_CLASSES = ("person", "bicycle", "motorcycle", "car", "truck", "bus")
TWO_WHEELERS = ("bicycle", "motorcycle")

MIN_HEIGHT_PX = 10          # G3
RIDER_MIN_IOA = 0.30        # mục 5, điều kiện 1
AMBIGUOUS_MIN_IOA = 0.05    # mục 5, ngưỡng review
TOLERANCE_PX = 1

# Baseline: chỉ đổi tên lớp theo tên gần nhất, không xét ngữ cảnh.
BASELINE_RENAME = {
    "person": "person", "bicycle": "cyclist", "motorcycle": "cyclist",
    "car": "car", "truck": "car", "bus": "car",
}

# Bảng ghi vào evidence/mapping.csv: source_class, target_class, action, rule, version
MAPPING_ROWS = [
    ("person", "person", "converted", "Người không ngồi trên xe hai bánh; đám đông -> ignore (G2); cao <10px -> ignore (G3)"),
    ("person", "", "blocked", "Người ngồi trên xe hai bánh: gộp vào box cyclist của xe (G4)"),
    ("person", "", "review", "Người chồng lấn xe hai bánh nhưng không đủ điều kiện người lái (G5)"),
    ("bicycle", "cyclist", "converted", "Xe đạp có người ngồi trên: box = hợp box xe và người (G4)"),
    ("bicycle", "", "blocked", "Xe đạp không có người: ngoài lớp đích v1 (G8)"),
    ("bicycle", "", "review", "Đám đông xe đạp: không xác định được người lái (G8)"),
    ("motorcycle", "cyclist", "converted", "Xe máy có người ngồi trên: box = hợp box xe và người (G4)"),
    ("motorcycle", "", "blocked", "Xe máy không có người: ngoài lớp đích v1 (G8)"),
    ("motorcycle", "", "review", "Đám đông xe máy: không xác định được người lái (G8)"),
    ("car", "car", "converted", "Ô tô con; đám đông -> ignore (G2); cao <10px -> ignore (G3)"),
    ("truck", "", "review", "COCO truck gộp pickup và xe tải nặng; cần người xem (G6)"),
    ("bus", "", "blocked", "Xe buýt ngoài lớp đích v1 (G8)"),
    ("*", "", "blocked", "Mọi lớp nguồn: box rỗng hoặc ngoài ảnh sau khi cắt về biên (G7)"),
]
