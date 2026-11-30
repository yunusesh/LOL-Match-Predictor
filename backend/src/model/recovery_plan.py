from dataclasses import dataclass, field

from .draft_adjustment import DraftAdjustment


@dataclass
class RecoveryPlan:
    session_id: str
    current_outcome: float
    recovery_found: bool
    recommendations: list[DraftAdjustment] = field(default_factory=list)
