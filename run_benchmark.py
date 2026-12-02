#!/usr/bin/env python3
"""
Reproducible cold-run benchmark for Python type checkers:
  ty 1.0.0 vs. Pyrefly 1.5.1 vs. Zuban 0.11.1 vs. mypy 2.4.1 vs. Pyright 1.1.414

Generates a deterministic 201-file (17,999-line) typed Python codebase in a
temporary directory and measures 3 cold cache-cleared runs per tool (wall time
and Peak RSS via `/usr/bin/time -l` on macOS or `/usr/bin/time -v` on Linux).
"""

from __future__ import annotations

import pathlib
import platform
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time


def generate_repo(root: pathlib.Path, modules: int = 200) -> int:
    app = root / "app"
    app.mkdir(parents=True, exist_ok=True)
    (app / "__init__.py").write_text("", encoding="utf-8")
    (app / "core.py").write_text(
        """from dataclasses import dataclass
from typing import Generic, Protocol, TypeVar, TypedDict

T = TypeVar("T")


class Repository(Protocol[T]):
    def get(self, key: str) -> T | None: ...
    def save(self, key: str, value: T) -> None: ...


@dataclass(frozen=True)
class AuditRecord:
    actor: str
    action: str
    latency_ms: float


class MetricsPayload(TypedDict):
    service: str
    rps: int
    ok: bool


class Box(Generic[T]):
    def __init__(self, item: T) -> None:
        self.item = item

    def unwrap(self) -> T:
        return self.item
""",
        encoding="utf-8",
    )

    lines_total = 0
    for i in range(modules):
        code = [
            "from __future__ import annotations",
            "from dataclasses import dataclass",
            "from typing import Sequence",
            "from app.core import AuditRecord, Box, MetricsPayload",
        ]
        if i > 0:
            code.append(f"from app.mod_{i - 1:03d} import Service{i - 1:03d}, run_batch_{i - 1:03d}")
        code.append(
            f"""
@dataclass
class Config{i:03d}:
    name: str
    retries: int = 3
    tags: tuple[str, ...] = ("prod", "v1")

class Service{i:03d}:
    def __init__(self, cfg: Config{i:03d}) -> None:
        self.cfg = cfg
        self.box: Box[str] = Box(cfg.name)

    async def process(self, items: Sequence[int]) -> list[AuditRecord]:
        out: list[AuditRecord] = []
        for idx, val in enumerate(items):
            out.append(AuditRecord(actor=self.box.unwrap(), action=f"step-{{idx}}", latency_ms=float(val) * 0.5))
        return out

    def payload(self, count: int) -> MetricsPayload:
        return {{"service": self.cfg.name, "rps": count, "ok": count >= 0}}

def run_batch_{i:03d}(vals: list[int]) -> int:
    svc = Service{i:03d}(Config{i:03d}(name="svc-{i:03d}"))
    res = svc.payload(len(vals))
    return res["rps"]
"""
        )
        for j in range(12):
            code.append(
                f"""
def helper_{i:03d}_{j:02d}(a: int, b: str, items: dict[str, list[int]]) -> tuple[int, str]:
    acc = a + sum(items.get(b, [0]))
    return acc, f"{{b}}:{{acc}}"
"""
            )
        txt = "\n".join(code)
        lines_total += txt.count("\n")
        (app / f"mod_{i:03d}.py").write_text(txt, encoding="utf-8")

    return lines_total


def parse_rss_mb(stderr: str) -> float:
    if platform.system() == "Darwin":
        m = re.search(r"(\d+)\s+maximum resident set size", stderr)
        return int(m.group(1)) / (1024 * 1024) if m else 0.0
    m = re.search(r"Maximum resident set size \(kbytes\):\s*(\d+)", stderr)
    return int(m.group(1)) / 1024.0 if m else 0.0


def main() -> None:
    bin_dir = pathlib.Path(sys.executable).parent
    time_flag = "-l" if platform.system() == "Darwin" else "-v"

    tools = [
        ("ty", [str(bin_dir / "ty"), "check", "app"]),
        ("pyrefly", [str(bin_dir / "pyrefly"), "check", "app"]),
        ("zuban", [str(bin_dir / "zuban"), "check", "app"]),
        ("mypy", [str(bin_dir / "mypy"), "--no-incremental", "app"]),
        ("pyright", [str(bin_dir / "pyright"), "app"]),
    ]

    with tempfile.TemporaryDirectory(prefix="py-typecheck-bench-") as tmp:
        repo = pathlib.Path(tmp)
        lines = generate_repo(repo)
        print(f"Benchmark corpus: 201 files, {lines} lines ({platform.platform()})\n")

        for name, cmd in tools:
            if not pathlib.Path(cmd[0]).exists():
                print(f"{name:10s} | SKIPPED (binary not found in {bin_dir})")
                continue
            times, rsses = [], []
            rc = None
            for _ in range(3):
                for cache in (".mypy_cache", ".ruff_cache", ".pyrefly_cache"):
                    shutil.rmtree(repo / cache, ignore_errors=True)
                t0 = time.perf_counter()
                proc = subprocess.run(["/usr/bin/time", time_flag] + cmd, cwd=repo, capture_output=True, text=True)
                times.append(time.perf_counter() - t0)
                rsses.append(parse_rss_mb(proc.stderr))
                rc = proc.returncode
            print(
                f"{name:10s} | rc={rc} | median={statistics.median(times):.3f}s "
                f"(runs={[round(x, 3) for x in times]}) | peak_rss={statistics.median(rsses):.1f} MB"
            )


if __name__ == "__main__":
    main()
