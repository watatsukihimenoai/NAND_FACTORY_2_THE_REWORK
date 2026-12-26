
"""Hierarchical combinational circuit simulation."""

from __future__ import annotations

from dataclasses import dataclass, field
from heapq import heappop, heappush
from typing import Mapping

from .circuit import Circuit
from .components import ComponentType
from .component_registry import get_component_ports
from .ports import PortDirection, PortReference
from .validation import validate_circuit


Signal = int | None


class SimulationError(Exception):
    """Base exception for simulation failures."""


class InvalidCircuitError(SimulationError):
    """Raised when a circuit has structural errors."""


class CombinationalLoopError(SimulationError):
    """Raised when a combinational feedback loop is detected."""


class PacketEvaluationError(SimulationError):
    """Raised when a packet cannot be evaluated."""


@dataclass
class SimulationState:
    """Signals and calculated values from one evaluation."""

    signals: dict[PortReference, Signal] = field(default_factory=dict)
    component_states: dict[str, dict] = field(default_factory=dict)
    output_values: dict[str, Signal] = field(default_factory=dict)

    def get_signal(self, component_id: str, port_id: str) -> Signal:
        return self.signals.get(PortReference(component_id, port_id))


class SimulationEngine:
    """Evaluate primitive and hierarchical circuits combinationally."""

    def evaluate(
        self,
        circuit: Circuit,
        input_values: Mapping[str, int | bool] | None = None,
        packet_library=None,
    ) -> SimulationState:
        """Evaluate a circuit using its exact packet dependency versions."""
        input_values = input_values or {}

        self._validate_input_values(circuit, input_values)

        return self._evaluate_circuit(
            circuit,
            input_values,
            packet_library,
        )

    def _evaluate_circuit(
        self,
        circuit: Circuit,
        input_values: Mapping[str, int | bool],
        packet_library,
    ) -> SimulationState:
        """Evaluate one circuit level, recursively evaluating packet instances."""

        errors = validate_circuit(circuit, packet_library)
        if errors:
            raise InvalidCircuitError(
                "Cannot simulate an invalid circuit:\n- "
                + "\n- ".join(errors)
            )

        evaluation_order = self._get_evaluation_order(circuit)
        state = SimulationState()
        
        # Index each input's driver once instead of scanning every connection
        # whenever a component input is evaluated.
        incoming_connections = {
            connection.target: connection.source
            for connection in circuit.connections.values()
        }
        
        # Initialize every port as unknown.
        for component in circuit.components.values():
            for port in get_component_ports(component, packet_library):
                state.signals[
                    PortReference(component.id, port.id)
                ] = None

        for component_id in evaluation_order:
            component = circuit.components[component_id]

            ports = get_component_ports(component, packet_library)

            input_ports = [
                port for port in ports
                if port.direction is PortDirection.INPUT
            ]

            component_inputs = {}

            for port in input_ports:
                value = self._read_input_signal(
                    state,
                    incoming_connections,
                    component.id,
                    port.id,
                )

                component_inputs[port.id] = value

                state.signals[
                    PortReference(component.id, port.id)
                ] = value

            component_outputs: dict[str, Signal] = {}
            nested_state = None

            if component.type is ComponentType.INPUT:
                value = input_values.get(component.id, 0)
                component_outputs["OUT"] = (
                    None if value is None else int(value)
                )

            elif component.type is ComponentType.NAND:
                a = component_inputs["A"]
                b = component_inputs["B"]

                if a == 0 or b == 0:
                    result = 1
                elif a == 1 and b == 1:
                    result = 0
                else:
                    result = None

                component_outputs["OUT"] = result

            elif component.type is ComponentType.OUTPUT:
                state.output_values[component.id] = component_inputs["IN"]

            elif component.type is ComponentType.PACKET:
                component_outputs, nested_state = self._evaluate_packet(
                    component,
                    component_inputs,
                    packet_library,
                )

            else:
                raise SimulationError(
                    f"Unsupported component type: {component.type!r}."
                )

            for port_id, value in component_outputs.items():
                state.signals[
                    PortReference(component.id, port_id)
                ] = value

            state.component_states[component.id] = {
                "inputs": component_inputs,
                "outputs": component_outputs,
                "nested_state": nested_state,
            }

        return state

    def _evaluate_packet(
        self,
        component,
        component_inputs: Mapping[str, Signal],
        packet_library,
    ) -> tuple[dict[str, Signal], SimulationState]:
        """Evaluate one packet instance using its exact referenced version."""

        if packet_library is None:
            raise PacketEvaluationError(
                f"Packet {component.id!r} requires a packet library."
            )

        reference = component.packet_reference

        if reference is None:
            raise PacketEvaluationError(
                f"Packet component {component.id!r} has no packet reference."
            )

        try:
            definition = packet_library.get_definition(reference)
        except LookupError as exc:
            raise PacketEvaluationError(
                f"Cannot resolve packet {reference.definition_id!r} "
                f"version {reference.version}."
            ) from exc

        # Map public packet inputs to internal INPUT boundary components.
        internal_inputs: dict[str, Signal] = {}

        for entry in definition.interface:
            if entry.direction is not PortDirection.INPUT:
                continue

            internal_inputs[entry.boundary.component_id] = (
                component_inputs.get(entry.id)
            )

        # Recursively evaluate the stored circuit snapshot.
        nested_state = self._evaluate_circuit(
            definition.circuit,
            internal_inputs,
            packet_library,
        )

        # Map internal OUTPUT boundary values to public packet outputs.
        component_outputs: dict[str, Signal] = {}

        for entry in definition.interface:
            if entry.direction is not PortDirection.OUTPUT:
                continue

            value = nested_state.output_values.get(
                entry.boundary.component_id
            )

            component_outputs[entry.id] = value

        return component_outputs, nested_state

    @staticmethod
    def _validate_input_values(
        circuit: Circuit,
        input_values: Mapping[str, int | bool],
    ) -> None:
        """Ensure supplied values belong to INPUT components and are binary."""

        for component_id, value in input_values.items():
            component = circuit.components.get(component_id)

            if component is None:
                raise ValueError(
                    f"Input value supplied for unknown component "
                    f"{component_id!r}."
                )

            if component.type is not ComponentType.INPUT:
                raise ValueError(
                    f"Component {component_id!r} is not an INPUT component."
                )

            if not isinstance(value, (bool, int)) or value not in (0, 1):
                raise ValueError(
                    f"Input {component_id!r} must have value 0 or 1."
                )

    @staticmethod
    def _read_input_signal(
        state: SimulationState,
        incoming_connections: Mapping[PortReference, PortReference],
        component_id: str,
        port_id: str,
    ) -> Signal:
        """Read an input signal using the prebuilt connection index."""

        target = PortReference(component_id, port_id)
        source = incoming_connections.get(target)

        if source is None:
            return None

        return state.signals.get(source)
    
    @staticmethod
    def _get_evaluation_order(circuit: Circuit) -> list[str]:
        """Return a stable topological order or reject combinational feedback."""

        component_ids = list(circuit.components)

        insertion_order = {
            component_id: index
            for index, component_id in enumerate(component_ids)
        }

        adjacency: dict[str, set[str]] = {
            component_id: set()
            for component_id in component_ids
        }

        indegree = {
            component_id: 0
            for component_id in component_ids
        }

        for connection in circuit.connections.values():
            source_id = connection.source.component_id
            target_id = connection.target.component_id

            if target_id not in adjacency[source_id]:
                adjacency[source_id].add(target_id)
                indegree[target_id] += 1

        ready = []

        for component_id in component_ids:
            if indegree[component_id] == 0:
                heappush(
                    ready,
                    (insertion_order[component_id], component_id),
                )

        order = []

        while ready:
            _, component_id = heappop(ready)
            order.append(component_id)

            for target_id in adjacency[component_id]:
                indegree[target_id] -= 1

                if indegree[target_id] == 0:
                    heappush(
                        ready,
                        (insertion_order[target_id], target_id),
                    )

        if len(order) != len(component_ids):
            blocked = [
                component_id
                for component_id in component_ids
                if indegree[component_id] > 0
            ]

            raise CombinationalLoopError(
                "Combinational feedback detected involving: "
                + ", ".join(blocked)
            )

        return order
