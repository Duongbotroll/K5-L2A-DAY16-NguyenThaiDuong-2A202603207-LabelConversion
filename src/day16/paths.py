"""Đường dẫn dùng chung. Đặt biến môi trường DAY16_ROOT để chạy trên thư mục khác (dùng cho test)."""
import os
from pathlib import Path

ROOT = Path(os.environ.get("DAY16_ROOT", Path(__file__).resolve().parents[2]))

DATA = ROOT / "data"                      # không commit (xem .gitignore)
RAW = DATA / "raw"
IMAGES = DATA / "images"
SOURCE_JSON = DATA / "source" / "subset.json"

WORK = ROOT / "work"                      # không commit: ảnh review, file tạm
REVIEW_DIR = WORK / "review"
PRIVATE_OVERLAYS = WORK / "overlays_private"

EDGE = ROOT / "edge_cases"
SYNTHETIC_CASES = EDGE / "synthetic_cases.csv"
EXPECTED_REAL = EDGE / "expected_real.csv"
LOCK_FILE = EDGE / "LOCK.txt"

EVIDENCE = ROOT / "evidence"
ANNOTATIONS_CSV = EVIDENCE / "annotations.csv"
MAPPING_CSV = EVIDENCE / "mapping.csv"
OVERLAYS = EVIDENCE / "overlays"

OUTPUTS = ROOT / "outputs"
MANIFEST_CSV = ROOT / "data_manifest.csv"
SUBMISSION_JSON = ROOT / "submission.json"
README = ROOT / "README.md"
