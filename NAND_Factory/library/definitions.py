"""Packet definition models, interface generation, and validation."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import TYPE_CHECKING

from core.components import ComponentType, PacketReference
from core.component_registry import PacketDefinitionResolver
from core.ports import PortDefinition, PortDirection, PortReference
from core.validation import validate_circuit

from .categories import normalize_category

from core.ports import (
    PortDefinition,
    PortDirection,
    PortReference,
    PortSide,
    rotate_side,
    opposite_side,
)

if TYPE_CHECKING:
    from core.circuit import Circuit


@dataclass(frozen=True)
class PacketInterfacePort:
    """A public packet port mapped to an internal boundary component port."""

    definition: PortDefinition
    boundary: PortReference

    @property
    def id(self) -> str:
        return self.definition.id

    @property
    def label(self) -> str:
        return self.definition.label

    @property
    def direction(self) -> PortDirection:
        return self.definition.direction


@dataclass(frozen=True)
class PacketDefinition:
    """One version of a reusable circuit definition.

    Published definitions should be treated as immutable. The factory below
    takes a deep copy of the source circuit so later edits to the workspace
    circuit do not alter the packet's stored implementation.
    """

    id: str
    version: int
    name: str
    circuit: "Circuit"
    interface: tuple[PacketInterfacePort, ...]
    description: str = ""
    category: str = "Uncategorized"
    dependencies: tuple[PacketReference, ...] = ()
    dependency_height: int = 1

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("Packet definition ID cannot be empty.")
        if self.version < 1:
            raise ValueError("Packet version must be at least 1.")
        if self.dependency_height < 1:
            raise ValueError("Packet dependency height must be at least 1.")
        if not self.name:
            raise ValueError("Packet name cannot be empty.")
        object.__setattr__(
            self,
            "category",
            normalize_category(self.category),
        )        


def _boundary_label(component, default: str) -> str:
    """Read an editable boundary label, falling back to its component type."""
    label = component.parameters.get("label", default)
    if not isinstance(label, str) or not label:
        raise ValueError(
            f"Boundary component {component.id!r} must have a non-empty label."
        )
    return label


def build_packet_interface(circuit: "Circuit") -> tuple[PacketInterfacePort, ...]:
    """Build the immutable public interface from boundary components.

    Boundary component rotation determines the exposed packet port side.

    An INPUT component's internal output faces right by default, so its
    corresponding public packet input faces left.

    An OUTPUT component's internal input faces left by default, so its
    corresponding public packet output faces right.

    Rotating a boundary component rotates its internal port. The public
    packet port is placed on the opposite edge.
    """
    interface: list[PacketInterfacePort] = []

    for component in circuit.components.values():
        if component.type is ComponentType.INPUT:
            internal_side = rotate_side(
                PortSide.RIGHT,
                component.rotation,
            )
            public_side = opposite_side(internal_side)

            definition = PortDefinition(
                id=f"boundary:{component.id}",
                label=_boundary_label(component, "INPUT"),
                direction=PortDirection.INPUT,
                side=public_side,
            )
            boundary = PortReference(component.id, "OUT")

        elif component.type is ComponentType.OUTPUT:
            internal_side = rotate_side(
                PortSide.LEFT,
                component.rotation,
            )
            public_side = opposite_side(internal_side)

            definition = PortDefinition(
                id=f"boundary:{component.id}",
                label=_boundary_label(component, "OUTPUT"),
                direction=PortDirection.OUTPUT,
                side=public_side,
            )
            boundary = PortReference(component.id, "IN")

        else:
            continue

        interface.append(
            PacketInterfacePort(
                definition=definition,
                boundary=boundary,
            )
        )

    return tuple(interface)

def extract_packet_dependencies(circuit: "Circuit") -> tuple[PacketReference, ...]:
    """Return unique exact packet references used by a circuit, in encounter order."""
    found: list[PacketReference] = []
    seen: set[tuple[str, int]] = set()
    for component in circuit.components.values():
        reference = component.packet_reference
        if reference is None:
            continue
        key = (reference.definition_id, reference.version)
        if key not in seen:
            seen.add(key)
            found.append(reference)
    return tuple(found)


def validate_packet_definition(
    definition: PacketDefinition,
    packet_library: PacketDefinitionResolver | None = None,
) -> list[str]:
    """Return packet-specific and contained-circuit structural errors."""
    errors = validate_circuit(definition.circuit, packet_library)
    mapped_boundaries: set[str] = set()
    seen_port_ids: set[str] = set()

    for entry in definition.interface:
        port = entry.definition
        if port.id in seen_port_ids:
            errors.append(f"Duplicate public port ID {port.id!r}.")
        seen_port_ids.add(port.id)

        component = definition.circuit.components.get(entry.boundary.component_id)
        if component is None:
            errors.append(
                f"Interface port {port.id!r} references missing boundary component "
                f"{entry.boundary.component_id!r}."
            )
            continue

        if component.id in mapped_boundaries:
            errors.append(
                f"Boundary component {component.id!r} is mapped more than once."
            )
        mapped_boundaries.add(component.id)

        if component.type is ComponentType.INPUT:
            expected_port = "OUT"
            expected_direction = PortDirection.INPUT
        elif component.type is ComponentType.OUTPUT:
            expected_port = "IN"
            expected_direction = PortDirection.OUTPUT
        else:
            errors.append(
                f"Interface port {port.id!r} must map to an INPUT or OUTPUT boundary."
            )
            continue

        if entry.boundary.port_id != expected_port:
            errors.append(
                f"Interface port {port.id!r} maps to {component.type.value} port "
                f"{entry.boundary.port_id!r}; expected {expected_port!r}."
            )
        if port.direction is not expected_direction:
            errors.append(
                f"Interface port {port.id!r} has the wrong direction for its "
                f"{component.type.value} boundary."
            )

    for component in definition.circuit.components.values():
        if component.type in (ComponentType.INPUT, ComponentType.OUTPUT):
            if component.id not in mapped_boundaries:
                errors.append(
                    f"Boundary component {component.id!r} is missing from the "
                    "packet interface."
                )

    expected_dependencies = extract_packet_dependencies(definition.circuit)
    if definition.dependencies != expected_dependencies:
        errors.append("Packet dependency metadata does not match circuit references.")

    if packet_library is not None:
        try:
            expected_height = 1 + max(
                (
                    packet_library.get_definition(reference).dependency_height
                    for reference in definition.dependencies
                ),
                default=0,
            )
            if definition.dependency_height != expected_height:
                errors.append(
                    f"Packet dependency height is {definition.dependency_height}; "
                    f"expected {expected_height}."
                )
        except LookupError:
            # Circuit validation already reports unavailable exact dependencies.
            pass

    return errors


def create_packet_definition(
    circuit: "Circuit",
    *,
    definition_id: str,
    version: int,
    name: str,
    description: str = "",
    category: str = "Uncategorized",
    packet_library: PacketDefinitionResolver | None = None,
) -> PacketDefinition:
    """Create a validated packet snapshot from a workspace circuit.

    This does not persist or register the definition. Persistence and library
    lifecycle are intentionally handled by the packet manager/storage layer.
    """
    if not definition_id:
        raise ValueError("Packet definition ID cannot be empty.")
    if version < 1:
        raise ValueError("Packet version must be at least 1.")
    if not name:
        raise ValueError("Packet name cannot be empty.")

    circuit_snapshot = deepcopy(circuit)
    circuit_errors = validate_circuit(circuit_snapshot, packet_library)
    if circuit_errors:
        raise ValueError("Cannot create packet from invalid circuit: " + "; ".join(circuit_errors))

    dependencies = extract_packet_dependencies(circuit_snapshot)
    dependency_height = 1
    if packet_library is not None and dependencies:
        dependency_height = 1 + max(
            packet_library.get_definition(reference).dependency_height
            for reference in dependencies
        )

    definition = PacketDefinition(
        id=definition_id,
        version=version,
        name=name,
        description=description,
        circuit=circuit_snapshot,
        interface=build_packet_interface(circuit_snapshot),
        category=category,
        dependencies=dependencies,
        dependency_height=dependency_height,
    )
    errors = validate_packet_definition(definition, packet_library)
    if errors:
        raise ValueError("Invalid packet definition: " + "; ".join(errors))
    return definition
