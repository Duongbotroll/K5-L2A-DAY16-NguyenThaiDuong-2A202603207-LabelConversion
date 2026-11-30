"""Ghi phiên bản Python, hệ điều hành và thư viện vào outputs/env.txt (UTF-8, chạy được trên mọi hệ điều hành)."""
import platform
import sys
from importlib import metadata

import _bootstrap  # noqa: F401
from day16 import paths as P

lines = [f"python {sys.version.split()[0]}", f"platform {platform.platform()}"]
for pkg in ("pillow", "pytest"):
    try:
        lines.append(f"{pkg}=={metadata.version(pkg)}")
    except metadata.PackageNotFoundError:
        lines.append(f"{pkg} (chưa cài)")
P.OUTPUTS.mkdir(exist_ok=True)
(P.OUTPUTS / "env.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
