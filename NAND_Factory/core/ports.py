"""Shared port types used by primitive components and packet interfaces."""

from dataclasses import dataclass
from enum import Enum


class PortDirection(Enum):
    INPUT = "input"
    OUTPUT = "output"


@dataclass(frozen=True)
class PortDefinition:
    """A port's stable ID, editable display label, and direction."""

    id: str
    label: str
    direction: PortDirection

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("Port ID cannot be empty.")
        if not self.label:
            raise ValueError("Port label cannot be empty.")


@dataclass(frozen=True)
class PortReference:
    """Identifies a port on one particular component instance."""

    component_id: str
    port_id: str

    def __post_init__(self) -> None:
        if not self.component_id or not self.port_id:
            raise ValueError("Port references require component and port IDs.")
