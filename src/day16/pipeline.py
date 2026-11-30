"""Hàm dùng chung cho các bước 04-06."""
import hashlib

from . import data as D
from . import paths as P


def check_lock():
    if not P.LOCK_FILE.exists():
        return "chưa có edge_cases/LOCK.txt (chưa chạy 03_lock_expected.py)"
    lock = dict(l.split(": ", 1) for l in P.LOCK_FILE.read_text(encoding="utf-8").splitlines() if ": " in l)
    for p in (P.SYNTHETIC_CASES, P.EXPECTED_REAL):
        if p.exists():
            h = "sha256:" + hashlib.sha256(p.read_bytes()).hexdigest()
            if lock.get(p.name) != h:
                return f"{p.name} đã thay đổi sau khi chốt"
    return None


def load_all():
    anns = []
    if P.SOURCE_JSON.exists():
        excluded = set()
        if P.MANIFEST_CSV.exists():
            excluded = {r["sample_id"] for r in D.read_csv(P.MANIFEST_CSV) if r["role"] == "excluded"}
        anns = [a for a in D.load_real_annotations() if a["sample_id"] not in excluded]
    syn_anns, syn_exp = D.load_synthetic()
    anns += syn_anns
    by_id = {a["annotation_id"]: a for a in anns}
    real_exp, missing = D.load_expected_real(by_id)
    return anns, syn_exp + real_exp, missing
