#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script de compilation portable pour `alix_hades_core.c` (Noyau CDCL C99 natif V16.1).
Supporte automatiquement `zig cc`, `clang`, `gcc` ou `cl` (Windows / Linux / macOS).
"""
from __future__ import annotations

import platform
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "alix_hades_core.c"


def target_lib_path() -> Path:
    sys_name = platform.system().lower()
    if sys_name == "windows":
        return HERE / "alix_hades_core.dll"
    if sys_name == "darwin":
        return HERE / "libalix_hades_core.dylib"
    return HERE / "libalix_hades_core.so"


def build() -> Path:
    out = target_lib_path()
    is_win = platform.system().lower() == "windows"
    pic_flags = [] if is_win else ["-fPIC"]

    if shutil.which("zig"):
        cmd = ["zig", "cc", "-O3", "-std=c99", "-shared", *pic_flags, "-o", str(out), str(SRC)]
    elif shutil.which("clang"):
        cmd = ["clang", "-O3", "-std=c99", "-shared", *pic_flags, "-o", str(out), str(SRC)]
    elif shutil.which("gcc"):
        cmd = ["gcc", "-O3", "-std=c99", "-shared", *pic_flags, "-o", str(out), str(SRC)]
    else:
        raise RuntimeError("Aucun compilateur C99 trouvé (`zig`, `clang` ou `gcc`).")

    print("Compilation C99 :", " ".join(cmd))
    subprocess.run(cmd, check=True)
    print(f"OK : {out} ({out.stat().st_size:,} octets)")
    return out


if __name__ == "__main__":
    build()
