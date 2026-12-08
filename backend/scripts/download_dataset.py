from pathlib import Path

import kagglehub

DATASET = "californianbill/patch-25-14-lol-league-of-legends-ranked-games"
MATCH_FILE = "matchData.csv"


def download_dataset() -> Path:
    return Path(kagglehub.dataset_download(DATASET)) / MATCH_FILE


if __name__ == "__main__":
    print(download_dataset())
