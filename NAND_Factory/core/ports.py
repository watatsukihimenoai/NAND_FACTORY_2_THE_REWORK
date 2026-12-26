"""Shared port types used by primitive components and packet interfaces."""

from dataclasses import dataclass
from enum import Enum


class PortDirection(Enum):
    INPUT = "input"
    OUTPUT = "output"


class PortSide(Enum):
    """The component edge on which a port is displayed."""

    LEFT = "left"
    TOP = "top"
    RIGHT = "right"
    BOTTOM = "bottom"


def rotate_side(side: PortSide, clockwise_degrees: int) -> PortSide:
    """Rotate a side clockwise by a multiple of 90 degrees."""
    if clockwise_degrees % 90 != 0:
        raise ValueError("Rotation must be a multiple of 90 degrees.")

    clockwise_order = (
        PortSide.LEFT,
        PortSide.TOP,
        PortSide.RIGHT,
        PortSide.BOTTOM,
    )

    steps = (clockwise_degrees // 90) % 4
    index = clockwise_order.index(side)
    return clockwise_order[(index + steps) % 4]


def opposite_side(side: PortSide) -> PortSide:
    """Return the edge opposite the supplied edge."""
    opposites = {
        PortSide.LEFT: PortSide.RIGHT,
        PortSide.RIGHT: PortSide.LEFT,
        PortSide.TOP: PortSide.BOTTOM,
        PortSide.BOTTOM: PortSide.TOP,
    }
    return opposites[side]


@dataclass(frozen=True)
class PortDefinition:
    """A port's stable ID, editable label, direction, and default side."""

    id: str
    label: str
    direction: PortDirection
    side: PortSide | None = None

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("Port ID cannot be empty.")
        if not self.label:
            raise ValueError("Port label cannot be empty.")

        # Preserve the existing primitive convention:
        # inputs enter from the left, outputs leave from the right.
        if self.side is None:
            default_side = (
                PortSide.LEFT
                if self.direction is PortDirection.INPUT
                else PortSide.RIGHT
            )
            object.__setattr__(self, "side", default_side)


@dataclass(frozen=True)
class PortReference:
    """Identifies a port on one particular component instance."""

    component_id: str
    port_id: str

    def __post_init__(self) -> None:
        if not self.component_id or not self.port_id:
            raise ValueError("Port references require component and port IDs.")