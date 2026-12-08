"""Split raw export parts that contain more than one CSV glued together.

Some Dubai Pulse parts (e.g. metro_ridership_2026-12-07_16-46-33_3171.csv) contain a second header row
partway through, with the line endings switching from \\r\\n to \\n. This writes each block to
<out_dir>/<stem>_blockN.csv with \\n line endings, reports the row counts, and never edits the original.

Usage:  python scripts/00_split_concatenated.py <raw_csv> <out_dir>
"""
import sys
from pathlib import Path

src, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
out_dir.mkdir(parents=True, exist_ok=True)

header, block, out, counts, total = None, 0, None, [], 0
with open(src, "rb") as f:
    for line in f:
        total += 1
        norm = line.rstrip(b"\r\n") + b"\n"
        if header is None:
            header = norm
        if norm == header:  # start of a new block
            if out:
                out.close()
            block += 1
            counts.append(0)
            out = open(out_dir / f"{src.stem}_block{block}.csv", "wb")
            out.write(header)
            continue
        out.write(norm)
        counts[-1] += 1
if out:
    out.close()

print(f"{src.name}: {total:,} lines, {block} header row(s)")
for i, n in enumerate(counts, 1):
    print(f"  block{i}: {n:,} data rows")
print(f"  check: {sum(counts):,} data rows + {block} headers = {sum(counts) + block:,} lines")
