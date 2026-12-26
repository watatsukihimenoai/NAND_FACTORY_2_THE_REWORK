
"""Component sizing and port layout calculations."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Sequence

from .ports import PortDefinition, PortSide, rotate_side


@dataclass(frozen=True)
class GeometrySettings:
    """Centralized visual geometry settings."""

    minimum_width: float = 132
    minimum_height: float = 66
    maximum_label_width: float = 240

    horizontal_padding: float = 20
    vertical_padding: float = 16
    label_line_height: float = 18

    minimum_port_spacing: float = 22
    port_edge_padding: float = 12


@dataclass(frozen=True)
class ComponentGeometry:
    """Calculated dimensions and port offsets for one component."""

    width: float
    height: float
    label_lines: tuple[str, ...]
    port_offsets: dict[str, tuple[float, float]]


DEFAULT_GEOMETRY_SETTINGS = GeometrySettings()


def _wrap_label(
    label: str,
    maximum_width: float,
    measure_text: Callable[[str], float],
) -> tuple[str, ...]:
    """Wrap a label to fit the available width."""

    paragraphs = str(label).splitlines() or [""]
    result: list[str] = []

    for paragraph in paragraphs:
        words = paragraph.split()

        if not words:
            result.append("")
            continue

        current = ""

        for word in words:
            candidate = word if not current else f"{current} {word}"

            if measure_text(candidate) <= maximum_width:
                current = candidate
                continue

            if current:
                result.append(current)
                current = ""

            # Split individual words that are wider than the available area.
            remaining = word

            while remaining and measure_text(remaining) > maximum_width:
                chunk = ""

                for character in remaining:
                    candidate_chunk = chunk + character

                    if (
                        chunk
                        and measure_text(candidate_chunk) > maximum_width
                    ):
                        break

                    chunk = candidate_chunk

                result.append(chunk)
                remaining = remaining[len(chunk):]

            current = remaining

        if current:
            result.append(current)

    return tuple(result or [""])


def _even_positions(
    count: int,
    available_length: float,
) -> list[float]:
    """Return evenly distributed offsets centered around zero."""

    if count <= 0:
        return []

    if count == 1:
        return [0.0]

    start = -available_length / 2
    step = available_length / (count - 1)

    return [
        start + index * step
        for index in range(count)
    ]


def calculate_component_geometry(
    label: str,
    ports: Sequence[PortDefinition],
    measure_text: Callable[[str], float],
    rotation: int = 0,
    settings: GeometrySettings = DEFAULT_GEOMETRY_SETTINGS,
) -> ComponentGeometry:
    """Calculate component dimensions and rotated port positions.

    Port order is preserved within each side. Each side is laid out
    independently, so different sides can have different port counts.
    """

    if rotation % 90 != 0:
        raise ValueError("Rotation must be a multiple of 90 degrees.")

    maximum_text_width = (
        settings.maximum_label_width
        - settings.horizontal_padding * 2
    )

    label_lines = _wrap_label(
        label,
        maximum_text_width,
        measure_text,
    )

    measured_label_width = max(
        (measure_text(line) for line in label_lines),
        default=0,
    )

    label_width = max(
        settings.minimum_width,
        measured_label_width + settings.horizontal_padding * 2,
    )

    label_height = (
        len(label_lines) * settings.label_line_height
        + settings.vertical_padding * 2
    )

    ports_by_side: dict[PortSide, list[PortDefinition]] = {
        side: []
        for side in PortSide
    }

    for port in ports:
        side = rotate_side(port.side, rotation)
        ports_by_side[side].append(port)

    left_right_count = max(
        len(ports_by_side[PortSide.LEFT]),
        len(ports_by_side[PortSide.RIGHT]),
    )

    top_bottom_count = max(
        len(ports_by_side[PortSide.TOP]),
        len(ports_by_side[PortSide.BOTTOM]),
    )

    required_height = (
        settings.port_edge_padding * 2
        + max(0, left_right_count - 1)
        * settings.minimum_port_spacing
    )

    required_width = (
        settings.port_edge_padding * 2
        + max(0, top_bottom_count - 1)
        * settings.minimum_port_spacing
    )

    width = max(
        settings.minimum_width,
        label_width,
        required_width,
    )

    height = max(
        settings.minimum_height,
        label_height,
        required_height,
    )

    offsets: dict[str, tuple[float, float]] = {}

    vertical_length = max(
        0,
        height - settings.port_edge_padding * 2,
    )

    horizontal_length = max(
        0,
        width - settings.port_edge_padding * 2,
    )

    for side in (PortSide.LEFT, PortSide.RIGHT):
        group = ports_by_side[side]
        positions = _even_positions(len(group), vertical_length)

        x = -width / 2 if side is PortSide.LEFT else width / 2

        for port, y in zip(group, positions):
            offsets[port.id] = (x, y)

    for side in (PortSide.TOP, PortSide.BOTTOM):
        group = ports_by_side[side]
        positions = _even_positions(len(group), horizontal_length)

        y = -height / 2 if side is PortSide.TOP else height / 2

        for port, x in zip(group, positions):
            offsets[port.id] = (x, y)

    return ComponentGeometry(
        width=width,
        height=height,
        label_lines=label_lines,
        port_offsets=offsets,
    )
    