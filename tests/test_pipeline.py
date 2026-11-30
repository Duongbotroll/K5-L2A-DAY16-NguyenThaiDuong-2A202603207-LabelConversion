"""Chạy toàn bộ pipeline (bước 01 -> 07) trên COCO giả lập trong thư mục tạm."""
import csv
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fake_source  # noqa: E402

REPO = Path(__file__).resolve().parents[1]

# "Người xem" giả lập điền kết quả kỳ vọng cho các nhãn giả (status, target, ignore, box)
ORACLE = {
    "ann-1": ("converted", "person", "false", (50, 60, 91, 182)),
    "ann-2": ("converted", "car", "false", (500, 300, 640, 480)),
    "ann-3": ("converted", "person", "true", (0, 0, 200, 80)),
    "ann-4": ("converted", "cyclist", "false", (200, 170, 320, 350)),
    "ann-5": ("blocked", "", "false", None),
    "ann-6": ("blocked", "", "false", None),
    "ann-7": ("converted", "person", "false", (480, 220, 520, 360)),
    "ann-8": ("review", "", "false", (10, 100, 210, 250)),
    "ann-9": ("blocked", "", "false", None),
    "ann-10": ("converted", "person", "true", (600, 400, 605, 408)),
    "ann-11": ("converted", "car", "false", (100, 100, 180, 160)),
    "ann-12": ("review", "", "true", (300, 300, 500, 400)),
}


def run(root, script, *args, stdin=None):
    env = dict(os.environ, DAY16_ROOT=str(root), PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, str(root / "scripts" / script), *args], cwd=root, env=env,
                       capture_output=True, text=True, encoding="utf-8", input=stdin)
    print(r.stdout[-3000:], r.stderr[-3000:])
    return r


def test_pipeline_end_to_end(tmp_path):
    root = tmp_path / "repo"
    shutil.copytree(REPO, root, ignore=shutil.ignore_patterns("data", "work", ".git", "__pycache__", ".pytest_cache"))
    for f in (root / "evidence" / "overlays").glob("*"):
        f.unlink()
    for f in (root / "edge_cases").glob("*"):
        if f.name != "synthetic_cases.csv":
            f.unlink()
    fake_source.make(root)

    assert run(root, "01_build_manifest.py").returncode == 0
    assert run(root, "02_select_edge_cases.py").returncode == 0
    assert run(root, "04_convert.py").returncode != 0          # chưa chốt -> phải dừng

    p = root / "edge_cases" / "expected_real.csv"
    rows = list(csv.DictReader(open(p, encoding="utf-8")))
    assert rows, "phải chọn được ca biên"
    for r in rows:
        st, tc, ig, box = ORACLE[r["annotation_id"]]
        r.update(exp_status=st, exp_target_class=tc, exp_ignore=ig, exp_note="oracle test")
        for k, v in zip(("exp_x1", "exp_y1", "exp_x2", "exp_y2"), box or ("",) * 4):
            r[k] = v
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)

    assert run(root, "03_lock_expected.py").returncode == 0
    assert run(root, "04_convert.py").returncode == 0
    r = run(root, "05_evaluate.py")
    assert r.returncode == 0 and "AUTO-RESULTS" in (root / "README.md").read_text(encoding="utf-8")
    assert run(root, "06_overlays.py").returncode == 0
    shared = {f.name for f in (root / "evidence" / "overlays").glob("*.jpg")}
    assert not any("coco-000000000103" in n for n in shared), "ảnh ND không được chia sẻ"
    assert not any("coco-000000000104" in n for n in shared), "ảnh share=review không được chia sẻ"
    v = run(root, "07_validate_submission.py")
    assert v.returncode == 0, v.stdout

    # sửa kỳ vọng sau khi chốt -> bước 04 phải từ chối
    p.write_text(p.read_text(encoding="utf-8").replace("oracle test", "sua sau"), encoding="utf-8")
    assert run(root, "04_convert.py").returncode != 0


def test_interactive_fill(tmp_path):
    root = tmp_path / "repo"
    shutil.copytree(REPO, root, ignore=shutil.ignore_patterns("data", "work", ".git", "__pycache__", ".pytest_cache"))
    for f in (root / "edge_cases").glob("*"):
        if f.name != "synthetic_cases.csv":
            f.unlink()
    fake_source.make(root)
    assert run(root, "02_select_edge_cases.py").returncode == 0
    n = len(list(csv.DictReader(open(root / "edge_cases" / "expected_real.csv", encoding="utf-8"))))
    # ca đầu: converted person, ignore, box mặc định; ca 3 (xe-2-banh ann-4): cyclist hợp với ann-5; còn lại blocked
    answers = "c\n1\ny\n\nđám đông\n" + "b\n\n" + "c\nx\n2\nn\nu ann-5\nxe có người lái\n" + "b\n\n" * (n - 3)
    r = run(root, "02b_fill_expected.py", "--no-open", stdin=answers)
    assert r.returncode == 0 and "Xong!" in r.stdout
    rows = {x["annotation_id"]: x for x in csv.DictReader(open(root / "edge_cases" / "expected_real.csv", encoding="utf-8"))}
    first = list(rows.values())[0]
    assert first["exp_status"] == "converted" and first["exp_ignore"] == "true"
    if "ann-4" in rows and rows["ann-4"]["exp_target_class"] == "cyclist":
        assert (rows["ann-4"]["exp_y1"], rows["ann-4"]["exp_x2"]) == ("170", "320")
    assert run(root, "03_lock_expected.py").returncode == 0
