from pathlib import Path
import argparse
import sys

PROJECT_ROOT = Path(__file__).resolve().parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from epistemic_bias.pipeline import run_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the epistemic bias analysis pipeline.")
    parser.add_argument("--query", required=True, help="OpenAlex search query defining the corpus.")
    parser.add_argument("--n-works", type=int, default=250, help="Maximum number of works to fetch.")
    parser.add_argument(
        "--output-dir",
        default=str(PROJECT_ROOT / "outputs"),
        help="Directory where results will be written.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for permutation baselines and reproducible outputs.",
    )
    args = parser.parse_args()

    output_path = run_pipeline(
        query=args.query,
        n_works=args.n_works,
        output_root=Path(args.output_dir),
        random_seed=args.seed,
    )
    print(output_path)


if __name__ == "__main__":
    main()
