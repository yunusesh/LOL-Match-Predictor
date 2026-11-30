from dataclasses import dataclass, field


@dataclass
class FeatureVector:
    features: list[float] = field(default_factory=list)

    def get_feature(self, index: int) -> float:
        return self.features[index]
