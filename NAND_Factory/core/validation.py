"""Structural validation for circuits."""

from collections import defaultdict

from .circuit import Circuit
from .component_registry import (
    MissingPacketDefinitionError,
    PacketDefinitionResolver,
    get_component_ports,
)
from .ports import PortDirection


def validate_circuit(
    circuit: Circuit,
    packet_library: PacketDefinitionResolver | None = None,
) -> list[str]:
    """Return all detected structural problems; an empty list means valid.

    This validates connection direction, endpoint existence, and the
    single-driver rule for inputs. It intentionally permits feedback loops
    and output fan-out.
    """
    errors: list[str] = []

    # Ensure dictionary keys agree with the stable object IDs.
    for key, component in circuit.components.items():
        if key != component.id:
            errors.append(
                f"Component dictionary key {key!r} does not match "
                f"component ID {component.id!r}."
            )

    for key, connection in circuit.connections.items():
        if key != connection.id:
            errors.append(
                f"Connection dictionary key {key!r} does not match "
                f"connection ID {connection.id!r}."
            )

    ports_by_component = {}
    for component_id, component in circuit.components.items():
        try:
            ports_by_component[component_id] = {
                port.id: port
                for port in get_component_ports(component, packet_library)
            }
        except MissingPacketDefinitionError as exc:
            errors.append(str(exc))
        except (ValueError, KeyError) as exc:
            errors.append(f"Cannot resolve ports for component {component_id!r}: {exc}")

    driven_inputs: dict[tuple[str, str], str] = {}

    for connection in circuit.connections.values():
        source_component = circuit.components.get(connection.source.component_id)
        target_component = circuit.components.get(connection.target.component_id)

        if source_component is None:
            errors.append(
                f"Connection {connection.id!r} references missing source component "
                f"{connection.source.component_id!r}."
            )
        if target_component is None:
            errors.append(
                f"Connection {connection.id!r} references missing target component "
                f"{connection.target.component_id!r}."
            )
        if source_component is None or target_component is None:
            continue

        source_port = ports_by_component.get(source_component.id, {}).get(
            connection.source.port_id
        )
        target_port = ports_by_component.get(target_component.id, {}).get(
            connection.target.port_id
        )

        if source_port is None:
            errors.append(
                f"Connection {connection.id!r} references missing source port "
                f"{connection.source.port_id!r} on {source_component.id!r}."
            )
        elif source_port.direction is not PortDirection.OUTPUT:
            errors.append(
                f"Connection {connection.id!r} source port must be an output."
            )

        if target_port is None:
            errors.append(
                f"Connection {connection.id!r} references missing target port "
                f"{connection.target.port_id!r} on {target_component.id!r}."
            )
        elif target_port.direction is not PortDirection.INPUT:
            errors.append(
                f"Connection {connection.id!r} target port must be an input."
            )
        else:
            target_key = (target_component.id, target_port.id)
            previous = driven_inputs.get(target_key)
            if previous is not None:
                errors.append(
                    f"Input {target_component.id}.{target_port.id} is driven by "
                    f"multiple connections ({previous!r} and {connection.id!r})."
                )
            else:
                driven_inputs[target_key] = connection.id

    return errors
