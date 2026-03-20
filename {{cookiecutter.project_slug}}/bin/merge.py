#!/usr/bin/env python3
"""
merge.py — Step 3: Merge all compute outputs into one file (fan-in)
Project : {{cookiecutter.project_name}}
Author  : {{cookiecutter.author_name}}

Usage:
    python3 merge.py <output_file> <input1> [<input2> ...]
"""
import sys
import os


def main() -> None:
    if len(sys.argv) < 3:
        sys.exit("Usage: merge.py <output_file> <input1> [<input2> ...]")

    output_path = sys.argv[1]
    input_paths = sys.argv[2:]

    print(f"[merge] ▶  merging {len(input_paths)} file(s) → {output_path}")

    for p in input_paths:
        if not os.path.exists(p):
            sys.exit(f"ERROR: input not found: {p}")

    # -------------------------------------------------------------------------
    # TODO: add your merge logic here
    #   Examples: pandas concat, samtools merge, JSON aggregation …
    # -------------------------------------------------------------------------

    total = 0
    with open(output_path, "w") as out:
        out.write(f"# merged from {len(input_paths)} source(s)\n")
        for p in input_paths:
            with open(p) as f:
                for line in f:
                    out.write(line)
                    total += 1

    print(f"[merge] ✅  done  ({total} lines → {output_path})")


if __name__ == "__main__":
    main()
