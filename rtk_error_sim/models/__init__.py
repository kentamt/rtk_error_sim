"""Per-mode error models.

Each error model maps a ground-truth :class:`TruthState` to a corrupted
:class:`GNSSMeasurement`. Models receive a shared ``internal_state`` dict so
they can keep state across steps (e.g. drift bias, false-fix offset).
"""

from .base import ErrorModel
from .normal_fix import NormalFixModel
from .degraded_fix import DegradedFixModel
from .float_solution import FloatSolutionModel
from .false_fix import FalseFixModel
from .outage import OutageModel
from .drift import DriftModel
from .jump import JumpModel

__all__ = [
    "ErrorModel",
    "NormalFixModel",
    "DegradedFixModel",
    "FloatSolutionModel",
    "FalseFixModel",
    "OutageModel",
    "DriftModel",
    "JumpModel",
    "DEFAULT_MODEL_CLASSES",
]


# Mapping from hidden-mode name to error-model class. The simulator builds an
# instance per mode using parameters from the YAML ``modes`` block.
DEFAULT_MODEL_CLASSES = {
    "NORMAL_FIX": NormalFixModel,
    "DEGRADED_FIX": DegradedFixModel,
    "FLOAT": FloatSolutionModel,
    "FALSE_FIX": FalseFixModel,
    "OUTAGE": OutageModel,
    "DRIFT": DriftModel,
    "JUMP": JumpModel,
}
