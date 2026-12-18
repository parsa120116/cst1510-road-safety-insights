"""Create the small data sample shipped with the repository.

The full DfT 2025 collision file is about 19 MB (101,525 rows). The app only
needs a representative sample, so this script draws 8,000 random rows with a
fixed seed (1510) so the sample can be rebuilt exactly.

Usage:
    python scripts/make_sample.py path/to/dft-road-casualty-statistics-collision-2025.csv
"""
import sys
from pathlib import Path

import pandas as pd

SAMPLE_SIZE = 8000
RANDOM_SEED = 1510
OUTPUT = Path(__file__).resolve().parent.parent / "data" / "dft_collisions_2025_sample.csv"


def main(source: str) -> None:
    # dtype=str keeps codes such as "-1" and references such as "17M101925" exactly as published.
    full = pd.read_csv(source, dtype=str, low_memory=False)
    sample = full.sample(n=SAMPLE_SIZE, random_state=RANDOM_SEED)
    sample.to_csv(OUTPUT, index=False)
    print(f"Wrote {len(sample)} rows to {OUTPUT}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
