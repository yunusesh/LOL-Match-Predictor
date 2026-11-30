from dataclasses import dataclass

from .historical_dataset import HistoricalDataset


@dataclass
class DataSplit:
    training_data: HistoricalDataset
    testing_data: HistoricalDataset
