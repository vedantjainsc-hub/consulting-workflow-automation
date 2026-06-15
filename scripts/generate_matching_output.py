from pathlib import Path
import sys

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.matching import run_matching  # noqa: E402


def main() -> None:
    requests = pd.read_csv(ROOT / "data" / "client_requests.csv")
    consultants = pd.read_csv(ROOT / "data" / "consultants.csv")
    output = run_matching(requests, consultants)
    destination = ROOT / "data" / "matching_output.csv"
    output.to_csv(destination, index=False)
    print(f"Wrote {len(output)} recommendations to {destination}")


if __name__ == "__main__":
    main()

