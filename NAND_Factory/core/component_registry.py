"""Primitive component port definitions and common port lookup."""

from typing import Protocol, Sequence

from .components import Component, ComponentType, PacketReference
from .ports import PortDefinition, PortDirection


class MissingPacketDefinitionError(LookupError):
    """Raised when an exact packet definition version cannot be resolved."""


class PacketInterfacePortLike(Protocol):
    """The portion of a packet interface entry needed by port lookup."""

    definition: PortDefinition


class PacketDefinitionLike(Protocol):
    interface: Sequence[PacketInterfacePortLike]


class PacketDefinitionResolver(Protocol):
    def get_definition(self, reference: PacketReference) -> PacketDefinitionLike:
        """Return the exact requested definition or raise LookupError."""


PRIMITIVE_COMPONENT_PORTS: dict[ComponentType, tuple[PortDefinition, ...]] = {
    ComponentType.INPUT: (
        PortDefinition("OUT", "OUT", PortDirection.OUTPUT),
    ),
    ComponentType.OUTPUT: (
        PortDefinition("IN", "IN", PortDirection.INPUT),
    ),
    ComponentType.NAND: (
        PortDefinition("A", "A", PortDirection.INPUT),
        PortDefinition("B", "B", PortDirection.INPUT),
        PortDefinition("OUT", "OUT", PortDirection.OUTPUT),
    ),
}


def get_component_ports(
    component: Component,
    packet_library: PacketDefinitionResolver | None = None,
) -> tuple[PortDefinition, ...]:
    """Return the ports exposed by a component instance.

    Primitive components use the central registry. Packet components expose
    the public interface of their exact referenced definition version.
    """
    if component.type is not ComponentType.PACKET:
        try:
            return PRIMITIVE_COMPONENT_PORTS[component.type]
        except KeyError as exc:
            raise ValueError(f"No port registry entry for {component.type!r}.") from exc

    if packet_library is None:
        raise MissingPacketDefinitionError(
            "A packet library is required to resolve packet component ports."
        )

    # Component.__post_init__ guarantees this for normally constructed objects.
    reference = component.packet_reference
    if reference is None:
        raise MissingPacketDefinitionError(
            f"Packet component {component.id!r} has no packet reference."
        )

    try:
        definition = packet_library.get_definition(reference)
    except LookupError as exc:
        raise MissingPacketDefinitionError(
            f"Packet definition {reference.definition_id!r} "
            f"version {reference.version} is unavailable."
        ) from exc

    return tuple(entry.definition for entry in definition.interface)
