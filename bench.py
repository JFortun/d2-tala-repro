#!/usr/bin/env python3
"""Times `d2 --layout tala` on the synthetic cases for d2 v0.10.1 (baseline) and v0.11.0.

The official release binaries come from github.com/d2lang/d2. Each archive is checked against the release
SHA256SUMS and only the bin/d2 member is extracted. Every case renders as
`d2 --layout tala cases/<case>.d2 out/<case>.<binary>.svg` from the project directory. For each case, binary and
configuration the script keeps the minimum wall time and the minimum CPU time (user + sys of the child process,
from getrusage deltas) over --runs runs, then prints a markdown table.

Usage:
  python3 bench.py                             all cases except reject*, v0.10.1 and v0.11.0, 3 runs
  python3 bench.py --cases reject --runs 1     a named case (reject* cases are skipped unless named)
  python3 bench.py --seeds 1                   also time --tala-seeds=1 for every binary
  python3 bench.py --versions --bin name=PATH  local binaries only, no downloads
The first binary in the run order is the baseline for the x-ratios. By default that is v0.10.1, so the x-ratio
on v0.11.0 rows is v0.11.0 CPU over v0.10.1 CPU.
"""

import argparse
import hashlib
import os
import platform
import resource
import subprocess
import sys
import tarfile
import time
import urllib.request
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BIN_DIR = ROOT / "bin"
CASES_DIR = ROOT / "cases"
OUT_DIR = ROOT / "out"
REPO = "d2lang/d2"
RELEASE_VERSIONS = ["v0.10.1", "v0.11.0"]
USER_AGENT = "d2-tala-repro-bench"
WORK_LIMIT = "work exceeds limit"
TIMEOUT_S = 900


@dataclass
class Sample:
    wall_s: float
    cpu_s: float
    returncode: int
    rejected: bool
    error_line: str
    svg_bytes: int


def platform_tag() -> str:
    systems = {"Darwin": "macos", "Linux": "linux"}
    machines = {
        "arm64": "arm64",
        "aarch64": "arm64",
        "x86_64": "amd64",
        "amd64": "amd64",
    }
    system, machine = platform.system(), platform.machine().lower()
    if system not in systems or machine not in machines:
        sys.exit(f"no release binary mapping for {system} {machine}")
    return f"{systems[system]}-{machines[machine]}"


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def expected_sha256(sums: str, asset: str) -> str:
    for line in sums.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1].lstrip("*") == asset:
            return parts[0]
    sys.exit(f"{asset} is not listed in SHA256SUMS")


def is_safe_member(name: str) -> bool:
    return not name.startswith("/") and ".." not in Path(name).parts


def extract_binary(archive: Path, target: Path) -> None:
    with tarfile.open(archive, "r:gz") as tar:
        members = tar.getmembers()
        unsafe = [m.name for m in members if not is_safe_member(m.name)]
        if unsafe:
            sys.exit(f"refusing {archive.name}: unsafe member path {unsafe[0]!r}")
        matches = [m for m in members if m.isfile() and m.name.endswith("/bin/d2")]
        if len(matches) != 1:
            sys.exit(f"expected one bin/d2 in {archive.name}, found {len(matches)}")
        data = tar.extractfile(matches[0]).read()
    target.write_bytes(data)
    target.chmod(0o755)


def install_release(version: str, tag: str) -> Path:
    directory = BIN_DIR / version
    directory.mkdir(parents=True, exist_ok=True)
    asset = f"d2-{version}-{tag}.tar.gz"
    base = f"https://github.com/{REPO}/releases/download/{version}"
    sums = fetch(f"{base}/SHA256SUMS").decode("utf-8")
    (directory / "SHA256SUMS").write_text(sums, encoding="utf-8")
    expected = expected_sha256(sums, asset)
    archive = directory / asset
    if not archive.exists() or sha256_of(archive) != expected:
        archive.write_bytes(fetch(f"{base}/{asset}"))
    if sha256_of(archive) != expected:
        archive.unlink()
        sys.exit(f"checksum mismatch for {asset}; download removed")
    binary = directory / "d2"
    extract_binary(archive, binary)
    if version_of(binary) != version:
        sys.exit(
            f"{binary} reports version {version_of(binary)!r}, expected {version!r}"
        )
    return binary


def version_of(binary: Path) -> str:
    return subprocess.run(
        [str(binary), "--version"], capture_output=True, text=True, check=True
    ).stdout.strip()


def cpu_seconds() -> float:
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    return usage.ru_utime + usage.ru_stime


def first_error(stderr: str) -> str:
    lines = stderr.splitlines()
    return next(
        (line for line in lines if line.startswith("err:")), lines[-1] if lines else ""
    )


def render_once(binary: Path, case: Path, out: Path, seeds: int | None) -> Sample:
    flags = [f"--tala-seeds={seeds}"] if seeds else []
    argv = [
        str(binary),
        "--layout",
        "tala",
        *flags,
        os.path.relpath(case, ROOT),
        os.path.relpath(out, ROOT),
    ]
    before = cpu_seconds()
    started = time.perf_counter()
    try:
        proc = subprocess.run(
            argv,
            check=False,
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=TIMEOUT_S,
        )
        returncode, stderr = proc.returncode, proc.stderr
    except subprocess.TimeoutExpired as exc:
        returncode, stderr = -1, f"TIMEOUT after {TIMEOUT_S} s " + str(exc.stderr or "")
    wall = time.perf_counter() - started
    cpu = cpu_seconds() - before
    return Sample(
        wall_s=wall,
        cpu_s=cpu,
        returncode=returncode,
        rejected=WORK_LIMIT in stderr,
        error_line=first_error(stderr),
        svg_bytes=out.stat().st_size if returncode == 0 else 0,
    )


def outcome(sample: Sample) -> str:
    if sample.returncode == 0:
        return "ok"
    return "rejected" if sample.rejected else "error"


def select_cases(names: list[str] | None) -> list[Path]:
    if names is None:
        return [
            path
            for path in sorted(CASES_DIR.glob("*.d2"))
            if not path.stem.startswith("reject")
        ]
    chosen = []
    for name in names:
        path = CASES_DIR / f"{name}.d2"
        if not path.exists():
            sys.exit(f"no case named {name!r} in cases/")
        chosen.append(path)
    return chosen


def run_matrix(
    binaries: list[tuple[str, Path]],
    cases: list[Path],
    configs: list[int | None],
    runs: int,
) -> tuple[list[str], list[str]]:
    OUT_DIR.mkdir(exist_ok=True)
    rows = [
        "| case | binary | seeds | min wall s | min CPU s | x CPU vs first binary | SVG bytes | outcome |",
        "|---|---|---:|---:|---:|---:|---:|---|",
    ]
    notes = []
    for case in cases:
        for seeds in configs:
            baseline_cpu = None
            for label, binary in binaries:
                suffix = f".seeds{seeds}" if seeds else ""
                out = OUT_DIR / f"{case.stem}.{label}{suffix}.svg"
                print(
                    f"running {case.stem} {label} seeds={seeds or 'default'}",
                    file=sys.stderr,
                    flush=True,
                )
                samples = [render_once(binary, case, out, seeds) for _ in range(runs)]
                last = samples[-1]
                min_cpu = min(s.cpu_s for s in samples)
                if baseline_cpu is None:
                    baseline_cpu = min_cpu
                rows.append(
                    f"| {case.stem} | {label} | {seeds or 'default'} | {min(s.wall_s for s in samples):.2f} | "
                    f"{min_cpu:.2f} | {min_cpu / baseline_cpu:.2f} | {last.svg_bytes} | {outcome(last)} |"
                )
                if last.returncode != 0:
                    notes.append(
                        f"- {case.stem}, {label}, seeds {seeds or 'default'}: {last.error_line}"
                    )
    return rows, notes


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument(
        "--cases",
        nargs="+",
        metavar="CASE",
        help="case names without .d2 (default: all but reject*)",
    )
    parser.add_argument(
        "--versions",
        nargs="*",
        default=RELEASE_VERSIONS,
        help="release versions to download",
    )
    parser.add_argument(
        "--bin",
        action="append",
        default=[],
        metavar="LABEL=PATH",
        help="local d2 binary",
    )
    parser.add_argument("--seeds", type=int, help="also time --tala-seeds=N")
    args = parser.parse_args()
    if args.runs < 1:
        sys.exit("--runs must be at least 1")

    print(f"platform: {platform.platform()}")
    binaries: list[tuple[str, Path]] = []
    for version in args.versions:
        binaries.append((version, install_release(version, platform_tag())))
    for spec in args.bin:
        label, _, path = spec.partition("=")
        if not label or not Path(path).exists():
            sys.exit(f"--bin expects LABEL=PATH to an existing file, got {spec!r}")
        binaries.append((label, Path(path).resolve()))
    if not binaries:
        sys.exit("no binaries to run")
    for label, binary in binaries:
        print(
            f"{label}: {version_of(binary)} ({binary.relative_to(ROOT) if binary.is_relative_to(ROOT) else 'local'})"
        )

    configs: list[int | None] = [None] + ([args.seeds] if args.seeds else [])
    rows, notes = run_matrix(binaries, select_cases(args.cases), configs, args.runs)
    print()
    print("\n".join(rows))
    if notes:
        print()
        print("First stderr error line of each run that did not return ok:")
        print("\n".join(notes))


if __name__ == "__main__":
    main()
