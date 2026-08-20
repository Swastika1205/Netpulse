from dataclasses import dataclass
from enum import Enum


class IncidentStatus(str, Enum):
    OPEN = "OPEN"
    RESOLVED = "RESOLVED"


@dataclass
class IncidentState:
    status: IncidentStatus = IncidentStatus.RESOLVED
    consecutive_failures: int = 0


def transition(state: IncidentState, success: bool, threshold: int = 2) -> IncidentState:
    if success:
        state.consecutive_failures = 0
        state.status = IncidentStatus.RESOLVED
    else:
        state.consecutive_failures += 1
        if state.consecutive_failures >= threshold:
            state.status = IncidentStatus.OPEN
    return state
