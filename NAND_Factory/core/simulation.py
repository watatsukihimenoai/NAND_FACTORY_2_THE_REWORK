"""Runtime simulation state, kept separate from circuit structure."""

from dataclasses import dataclass, field

from .ports import PortReference


@dataclass
class SimulationState:
    """Current signals and per-component state for one simulation run."""

    signals: dict[PortReference, int] = field(default_factory=dict)
    component_states: dict[str, dict] = field(default_factory=dict)
