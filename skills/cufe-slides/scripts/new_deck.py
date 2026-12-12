#!/usr/bin/env python3
"""Create a CUFE Beamer work copy without overwriting an existing project."""

import argparse
from datetime import date
from pathlib import Path
import shutil


SKILL = Path(__file__).resolve().parents[1]
ESCAPES = {
    "\\": r"\textbackslash{}", "{": r"\{", "}": r"\}",
    "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
    "_": r"\_", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
}


def latex_text(value: str) -> str:
    return "".join(ESCAPES.get(char, char) for char in " ".join(value.splitlines()))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--title", default="演示标题")
    parser.add_argument("--subtitle", default="")
    parser.add_argument("--author", default="汇报人")
    parser.add_argument("--institute", default="中央财经大学")
    parser.add_argument("--short-institute", default="中央财经大学")
    parser.add_argument("--date", default=date.today().isoformat())
    parser.add_argument("--aspect", choices=("43", "169", "1610"), default="43")
    parser.add_argument("--example", action="store_true", help="Copy the complete upstream demo")
    args = parser.parse_args()
    destination = args.destination.expanduser().resolve()
    if destination.exists() and (not destination.is_dir() or any(destination.iterdir())):
        parser.error(f"Destination must be absent or empty: {destination}")

    upstream = SKILL / "assets/upstream"
    starter = SKILL / "assets/starter/slides.tex"
    assert (upstream / "cufe.sty").is_file() and starter.is_file()
    destination.mkdir(parents=True, exist_ok=True)
    shutil.copy2(upstream / "cufe.sty", destination / "cufe.sty")
    (destination / "pic").mkdir(exist_ok=True)
    shutil.copy2(upstream / "pic/logo_faint.png", destination / "pic/logo_faint.png")
    if args.example:
        shutil.copy2(upstream / "CUFE_beamer.tex", destination / "CUFE_beamer.tex")
        shutil.copy2(upstream / "ref.bib", destination / "ref.bib")
        shutil.copy2(upstream / "pic/dtmf.pdf", destination / "pic/dtmf.pdf")
        main_file = destination / "CUFE_beamer.tex"
    else:
        source = starter.read_text(encoding="utf-8")
        replacements = {
            "ASPECT": args.aspect, "TITLE": args.title, "SUBTITLE": args.subtitle,
            "AUTHOR": args.author, "INSTITUTE": args.institute,
            "SHORT_INSTITUTE": args.short_institute, "DATE": args.date,
        }
        for name, value in replacements.items():
            source = source.replace(f"@@{name}@@", latex_text(value))
        main_file = destination / "slides.tex"
        main_file.write_text(source, encoding="utf-8")
        (destination / "ref.bib").write_text("% Add verified bibliography entries here.\n", encoding="utf-8")
    print(f"Created: {main_file}")


if __name__ == "__main__":
    main()
