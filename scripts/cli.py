"""Validate command arguments before loading or installing inference libraries."""

import argparse
from pathlib import Path


def parse_args(argv=None, *, worker=False):
    parser = argparse.ArgumentParser(
        prog="python run.py",
        description="Transcribe recordings locally and build a searchable HTML player.",
        epilog="Run python run.py --setup-only to prepare for offline use.",
        allow_abbrev=False,
    )
    parser.add_argument("files", type=Path, nargs="+", help="audio or video files")
    parser.add_argument(
        "--out", required=True, type=Path, help="private output directory"
    )
    parser.add_argument(
        "--speakers", type=int, default=-1, help="speaker count (default: estimate)"
    )
    parser.add_argument(
        "--language", default="en", help="language code or auto (default: en)"
    )
    parser.add_argument("--terms", default="", help="vocabulary hints for recognition")
    parser.add_argument(
        "--names", type=Path, help="speaker labels in JSON, grouped by filename stem"
    )
    parser.add_argument(
        "--spellings", type=Path, help="JSON dictionary of spelling corrections"
    )
    parser.add_argument(
        "--device", default="cpu", choices=["cpu", "auto", "cuda"], help="default: cpu"
    )
    parser.add_argument(
        "--phase",
        choices=["asr", "voices", "render", "all"],
        default="all",
        help="render reuses cached recognition and speaker labels",
    )
    parser.add_argument("--models", type=Path, required=worker, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.speakers == 0 or args.speakers < -1:
        parser.error("Use a positive speaker count or omit --speakers")
    if len({f.stem.casefold() for f in args.files}) != len(args.files):
        parser.error("Use separate output folders for files with the same base name")
    for path in [*args.files, args.names, args.spellings]:
        if path is not None and not path.is_file():
            parser.error(f"File not found: {path}")
    if args.out.exists() and not args.out.is_dir():
        parser.error(f"Not a directory: {args.out}")
    return args
