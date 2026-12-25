"""Circuit structure and point-to-point connections."""

from dataclasses import dataclass, field

from .components import Component
from .ports import PortReference


@dataclass
class Connection:
    """One output-to-input connection. Fan-out uses multiple connections."""

    id: str
    source: PortReference
    target: PortReference

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("Connection ID cannot be empty.")


@dataclass
class Circuit:
    """A circuit containing component instances and their connections."""

    id: str
    name: str
    components: dict[str, Component] = field(default_factory=dict)
    connections: dict[str, Connection] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("Circuit ID cannot be empty.")
        if not self.name:
            raise ValueError("Circuit name cannot be empty.")
