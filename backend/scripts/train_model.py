import argparse
import random
import sys
import time
from pathlib import Path

from download_dataset import download_dataset

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND / "src"))

from random_forest.evaluation import COIN_FLIP_LOG_LOSS, evaluate, k_fold_accuracy
from random_forest.historical_dataset import HistoricalDataset
from random_forest.random_forest import RandomForest
from random_forest.team_side import TeamSide

TOTAL_SLOTS = 10


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train and evaluate the random forest.")
    parser.add_argument("--data", help="path to matchData.csv (default: download from Kaggle)")
    parser.add_argument("--output", default=str(BACKEND / "models" / "random_forest.pkl"))
    parser.add_argument("--trees", type=int, default=101)
    parser.add_argument("--max-depth", type=int, default=12)
    parser.add_argument("--folds", type=int, default=5, help="0 skips cross-validation")
    parser.add_argument("--limit", type=int, help="only use this many matches, for a quick run")
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    rng = random.Random(args.seed)

    data = HistoricalDataset()
    path = args.data or str(download_dataset())
    if not data.load_historical_matches(path):
        sys.exit(f"Could not load any matches from {path}")
    if args.limit:
        data.records = rng.sample(data.records, min(args.limit, len(data.records)))

    split = data.split_data(0.8, rng)
    training, testing = split.training_data, split.testing_data
    print(f"{len(training.records)} training / {len(testing.records)} testing matches", flush=True)

    def make_forest() -> RandomForest:
        return RandomForest(
            model_version="1.3", tree_count=args.trees, max_depth=args.max_depth
        )

    start = time.perf_counter()
    forest = make_forest()
    calibration_split = training.split_data(0.8, rng)
    forest.train(calibration_split.training_data, rng)
    forest.calibrate(calibration_split.testing_data, rng)
    forest.save_model(args.output)
    print(f"Trained in {time.perf_counter() - start:.0f}s, saved to {args.output}", flush=True)
    print(f"Calibration scale: {forest.calibration_scale:.3f}")

    blue_wins = sum(match.winner == TeamSide.BLUE for match in testing.records)
    print(f"Always guessing Blue: {blue_wins / len(testing.records):.2%} accuracy")
    print(f"Always saying 50%: {COIN_FLIP_LOG_LOSS:.4f} log loss (lower is better)")
    for empty_slots in (0, 2, 5, 8):
        masked = HistoricalDataset(
            [testing.mask_draft(match, empty_slots, rng) for match in testing.records],
            testing.feature_count,
        )
        picks = TOTAL_SLOTS - empty_slots
        result = evaluate(forest, masked)
        print(
            f"\nTest set with {picks}/10 picks: "
            f"{result.accuracy:.2%} accuracy, {result.log_loss:.4f} log loss"
        )
        for group in result.calibration:
            print(
                f"  said {group.average_confidence:.1%}, "
                f"right {group.accuracy:.1%} ({group.matches} matches)",
                flush=True,
            )

    if args.folds:
        scores = k_fold_accuracy(training, make_forest, args.folds, rng)
        print("K-fold accuracy:", ", ".join(f"{score:.2%}" for score in scores))
        print(f"K-fold mean: {sum(scores) / len(scores):.2%}")


if __name__ == "__main__":
    main()
