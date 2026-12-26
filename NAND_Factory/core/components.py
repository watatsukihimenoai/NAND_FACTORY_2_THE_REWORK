"""Circuit component data structures."""

from dataclasses import dataclass, field
from enum import Enum


class ComponentType(Enum):
    INPUT = "input"
    OUTPUT = "output"
    NAND = "nand"
    PACKET = "packet"


@dataclass(frozen=True)
class PacketReference:
    """Pins a packet instance to one exact definition version."""

    definition_id: str
    version: int

    def __post_init__(self) -> None:
        if not self.definition_id:
            raise ValueError("Packet definition ID cannot be empty.")
        if self.version < 1:
            raise ValueError("Packet version must be at least 1.")


@dataclass
class Component:
    """A placed component; runtime simulation values live elsewhere."""

    id: str
    type: ComponentType
    x: float
    y: float
    packet_reference: PacketReference | None = None
    parameters: dict = field(default_factory=dict)
    rotation: int = 0

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("Component ID cannot be empty.")

        if self.type is ComponentType.PACKET and self.packet_reference is None:
            raise ValueError("Packet components require a packet reference.")

        if self.type is not ComponentType.PACKET and self.packet_reference is not None:
            raise ValueError("Only packet components may have a packet reference.")

        if isinstance(self.rotation, bool) or not isinstance(self.rotation, int):
            raise ValueError("Component rotation must be an integer.")

        if self.rotation % 90 != 0:
            raise ValueError("Component rotation must be a multiple of 90 degrees.")

        self.rotation %= 360