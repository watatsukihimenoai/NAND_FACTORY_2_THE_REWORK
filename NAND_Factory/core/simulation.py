
"""Combinational circuit simulation."""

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
    """Raised when the circuit has structural errors."""


class CombinationalLoopError(SimulationError):
    """Raised when a combinational feedback loop is detected."""


class UnsupportedComponentError(SimulationError):
    """Raised when a component type is not yet supported."""


@dataclass
class SimulationState:
    """Signals and calculated values from one evaluation."""

    signals: dict[PortReference, Signal] = field(default_factory=dict)
    component_states: dict[str, dict] = field(default_factory=dict)
    output_values: dict[str, Signal] = field(default_factory=dict)

    def get_signal(self, component_id: str, port_id: str) -> Signal:
        """Get the current signal on a component port."""
        return self.signals.get(PortReference(component_id, port_id))


class SimulationEngine:
    """Evaluate combinational circuits using dependency ordering."""

    def evaluate(
        self,
        circuit: Circuit,
        input_values: Mapping[str, int | bool] | None = None,
        packet_library=None,
    ) -> SimulationState:
        """Evaluate a circuit and return its current signals.

        Unspecified INPUT components default to 0.

        A NAND input that is not connected, or receives an unknown signal,
        is represented by None. NAND output follows three-valued logic:
        - If either input is 0, output is 1.
        - If both inputs are 1, output is 0.
        - Otherwise, output is unknown (None).

        PACKET evaluation is intentionally deferred to the hierarchical
        simulation milestone.
        """
        input_values = input_values or {}

        packet_components = [
            component.id
            for component in circuit.components.values()
            if component.type is ComponentType.PACKET
        ]
        if packet_components:
            raise UnsupportedComponentError(
                "PACKET simulation is not implemented yet. "
                f"Unsupported components: {', '.join(packet_components)}."
            )

        self._validate_input_values(circuit, input_values)

        errors = validate_circuit(circuit, packet_library)
        if errors:
            raise InvalidCircuitError(
                "Cannot simulate an invalid circuit:\n- "
                + "\n- ".join(errors)
            )

        evaluation_order = self._get_evaluation_order(circuit)

        state = SimulationState()

        # Initialize every known port as unknown.
        for component in circuit.components.values():
            for port in get_component_ports(component, packet_library):
                state.signals[PortReference(component.id, port.id)] = None

        # Evaluate components only after all their source components.
        for component_id in evaluation_order:
            component = circuit.components[component_id]

            ports = get_component_ports(component, packet_library)
            input_ports = [
                port for port in ports
                if port.direction is PortDirection.INPUT
            ]
            output_ports = [
                port for port in ports
                if port.direction is PortDirection.OUTPUT
            ]

            component_inputs = {}
            for port in input_ports:
                value = self._read_input_signal(
                    circuit,
                    state,
                    component.id,
                    port.id,
                )
                component_inputs[port.id] = value
                # Record the received value on the destination port too.
                state.signals[PortReference(component.id, port.id)] = value
            component_outputs: dict[str, Signal] = {}

            if component.type is ComponentType.INPUT:
                value = int(input_values.get(component.id, 0))
                component_outputs["OUT"] = value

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

            else:
                raise UnsupportedComponentError(
                    f"Unsupported component type: {component.type!r}."
                )

            for port_id, value in component_outputs.items():
                state.signals[PortReference(component.id, port_id)] = value

            state.component_states[component.id] = {
                "inputs": component_inputs,
                "outputs": component_outputs,
            }

        return state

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
                    f"Input value supplied for unknown component {component_id!r}."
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
        circuit: Circuit,
        state: SimulationState,
        component_id: str,
        port_id: str,
    ) -> Signal:
        """Read the signal connected to an input port, or None if unconnected."""
        for connection in circuit.connections.values():
            if (
                connection.target.component_id == component_id
                and connection.target.port_id == port_id
            ):
                return state.signals.get(connection.source)

        return None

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

        # Multiple wires between the same pair of components still represent
        # only one dependency for evaluation ordering.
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
