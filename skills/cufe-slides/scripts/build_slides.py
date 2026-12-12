#!/usr/bin/env python3
"""Compile a multi-file CUFE deck with XeLaTeX and optional BibTeX."""

import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess


def run(command: list[str], cwd: Path, log: Path, env: dict | None = None) -> None:
    try:
        result = subprocess.run(command, cwd=cwd, env=env, capture_output=True, timeout=180)
    except subprocess.TimeoutExpired as error:
        log.write_bytes((error.stdout or b"") + (error.stderr or b""))
        raise SystemExit(f"Compiler timed out; see {log}") from error
    output = result.stdout + result.stderr
    log.write_bytes(output)
    if result.returncode:
        print("\n".join(output.decode("utf-8", errors="replace").splitlines()[-50:]))
        raise SystemExit(f"Build failed ({result.returncode}); see {log}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output-dir", type=Path, help="Default: <source directory>/build")
    args = parser.parse_args()
    source = args.source.expanduser().resolve()
    if not source.is_file() or source.suffix.lower() != ".tex":
        parser.error(f"Expected an existing .tex file: {source}")
    engine = shutil.which("xelatex")
    if engine is None:
        parser.error("XeLaTeX is missing; install TeX Live or MiKTeX with Chinese support.")
    output = (args.output_dir or source.parent / "build").expanduser().resolve()
    output.mkdir(parents=True, exist_ok=True)
    flags = ["-interaction=nonstopmode", "-halt-on-error", "-file-line-error", "-no-shell-escape"]
    version = subprocess.run([engine, "--version"], capture_output=True, timeout=20)
    if b"MiKTeX" in version.stdout:
        flags.append("--disable-installer")
    command = [engine, *flags, f"-output-directory={output}", source.name]
    run(command, source.parent, output / "xelatex-pass1.txt")
    auxiliary = output / f"{source.stem}.aux"
    aux_text = auxiliary.read_text(encoding="utf-8", errors="replace")
    if r"\bibdata{" in aux_text and r"\citation{" in aux_text:
        bibtex = shutil.which("bibtex")
        if bibtex is None:
            raise SystemExit("BibTeX is missing; the deck contains bibliography citations.")
        env = os.environ.copy()
        env["BIBINPUTS"] = str(source.parent) + os.pathsep + env.get("BIBINPUTS", "")
        run([bibtex, source.stem], output, output / "bibtex-console.txt", env)
    for number in (2, 3):
        run(command, source.parent, output / f"xelatex-pass{number}.txt")
    pdf = output / f"{source.stem}.pdf"
    if not pdf.is_file() or pdf.stat().st_size == 0:
        raise SystemExit("Compiler finished without a PDF.")
    log_text = (output / f"{source.stem}.log").read_text(encoding="utf-8", errors="replace")
    warnings = [line.strip() for line in log_text.splitlines() if re.search(
        r"Overfull \\[hv]box|Missing character:|LaTeX Font Warning|Package (?:fontspec|xeCJK) Warning|Warning:.*(?:undefined|not found)|There were undefined|Rerun to get cross-references", line)]
    print(f"PDF: {pdf}\nBytes: {pdf.stat().st_size}")
    if warnings:
        print("Review warnings:\n" + "\n".join(warnings[:30]))


if __name__ == "__main__":
    main()
