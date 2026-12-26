
"""JSON persistence for versioned NAND Factory packet definitions.

Each packet definition version is stored in its own JSON file:

    saves/library/definitions/not.v1.json
    saves/library/definitions/not.v2.json
    saves/library/definitions/and.v1.json

The storage layer does not duplicate packet lifecycle rules. It reconstructs
definitions and delegates dependency/version validation to PacketManager.
"""

from __future__ import annotations

import json
import math
import os
import re
import tempfile

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from core.circuit import Circuit, Connection
from core.components import Component, ComponentType, PacketReference
from core.ports import PortDefinition, PortDirection, PortReference
from .definitions import PacketDefinition, PacketInterfacePort
from .packet_manager import (
    PacketDependencyError,
    PacketManager,
    PacketManagerError,
    PacketNotFoundError,
    PacketVersionError,
)

from core.ports import (
    PortDefinition,
    PortDirection,
    PortReference,
    PortSide,
)

from .categories import UNCATEGORIZED_CATEGORY

FORMAT_VERSION = 1
_FILENAME_PATTERN = re.compile(r"^(?P<id>.+)\.v(?P<version>[1-9][0-9]*)\.json$")


class LibraryStorageError(Exception):
    """Base class for packet library storage errors."""


class PacketFileError(LibraryStorageError):
    """A packet file could not be read, parsed, or reconstructed."""


class PacketFileExistsError(LibraryStorageError, FileExistsError):
    """Saving would overwrite an existing packet definition version."""


@dataclass(frozen=True)
class StorageDiagnostic:
    """One file-specific loading or saving diagnostic."""

    path: str
    message: str


@dataclass
class LibraryLoadReport:
    """Result of loading a directory of packet definition files."""

    manager: PacketManager
    loaded: list[PacketReference] = field(default_factory=list)
    pending: dict[PacketReference, str] = field(default_factory=dict)
    errors: list[StorageDiagnostic] = field(default_factory=list)
    warnings: list[StorageDiagnostic] = field(default_factory=list)

    @property
    def success(self) -> bool:
        """True when every discovered packet file was loaded without errors."""
        return not self.pending and not self.errors


def _require_dict(value: Any, description: str) -> dict:
    if not isinstance(value, dict):
        raise PacketFileError(f"{description} must be a JSON object.")
    return value


def _require_list(value: Any, description: str) -> list:
    if not isinstance(value, list):
        raise PacketFileError(f"{description} must be a JSON array.")
    return value


def _require_string(value: Any, description: str) -> str:
    if not isinstance(value, str) or not value:
        raise PacketFileError(f"{description} must be a non-empty string.")
    return value


def _require_int(value: Any, description: str) -> int:
    # bool is a subclass of int, but is never a valid version/height.
    if isinstance(value, bool) or not isinstance(value, int):
        raise PacketFileError(f"{description} must be an integer.")
    return value


def _require_number(value: Any, description: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise PacketFileError(f"{description} must be a number.")
    number = float(value)
    if not math.isfinite(number):
        raise PacketFileError(f"{description} must be finite.")
    return number


def _packet_reference_to_json(reference: PacketReference) -> dict:
    return {
        "definition_id": reference.definition_id,
        "version": reference.version,
    }


def _packet_reference_from_json(value: Any) -> PacketReference:
    data = _require_dict(value, "Packet reference")
    try:
        return PacketReference(
            definition_id=_require_string(
                data.get("definition_id"), "Packet reference definition_id"
            ),
            version=_require_int(
                data.get("version"), "Packet reference version"
            ),
        )
    except (TypeError, ValueError) as exc:
        raise PacketFileError(f"Invalid packet reference: {exc}") from exc


def _port_reference_to_json(reference: PortReference) -> dict:
    return {
        "component_id": reference.component_id,
        "port_id": reference.port_id,
    }


def _port_reference_from_json(value: Any) -> PortReference:
    data = _require_dict(value, "Port reference")
    try:
        return PortReference(
            component_id=_require_string(
                data.get("component_id"), "Port reference component_id"
            ),
            port_id=_require_string(
                data.get("port_id"), "Port reference port_id"
            ),
        )
    except (TypeError, ValueError) as exc:
        raise PacketFileError(f"Invalid port reference: {exc}") from exc


def _component_to_json(component: Component) -> dict:
    return {
        "id": component.id,
        "type": component.type.value,
        "x": component.x,
        "y": component.y,
        "rotation": component.rotation,
        "packet_reference": (
            _packet_reference_to_json(component.packet_reference)
            if component.packet_reference is not None
            else None
        ),
        "parameters": component.parameters,
    }


def _component_from_json(value: Any) -> Component:
    data = _require_dict(value, "Component")
    try:
        component_type = ComponentType(
            _require_string(data.get("type"), "Component type")
        )
        packet_data = data.get("packet_reference")
        packet_reference = (
            _packet_reference_from_json(packet_data)
            if packet_data is not None
            else None
        )
        parameters = data.get("parameters", {})
        if not isinstance(parameters, dict):
            raise PacketFileError("Component parameters must be a JSON object.")

        return Component(
            id=_require_string(data.get("id"), "Component ID"),
            type=component_type,
            x=_require_number(data.get("x"), "Component x position"),
            y=_require_number(data.get("y"), "Component y position"),
            packet_reference=packet_reference,
            parameters=parameters,
            rotation=data.get("rotation", 0),
)
    except (TypeError, ValueError) as exc:
        raise PacketFileError(f"Invalid component: {exc}") from exc


def _connection_to_json(connection: Connection) -> dict:
    return {
        "id": connection.id,
        "source": _port_reference_to_json(connection.source),
        "target": _port_reference_to_json(connection.target),
    }


def _connection_from_json(value: Any) -> Connection:
    data = _require_dict(value, "Connection")
    try:
        return Connection(
            id=_require_string(data.get("id"), "Connection ID"),
            source=_port_reference_from_json(data.get("source")),
            target=_port_reference_from_json(data.get("target")),
        )
    except (TypeError, ValueError) as exc:
        raise PacketFileError(f"Invalid connection: {exc}") from exc


def _interface_port_to_json(entry: PacketInterfacePort) -> dict:
    return {
        "definition": {
            "id": entry.definition.id,
            "label": entry.definition.label,
            "direction": entry.definition.direction.value,
            "side": entry.definition.side.value,
        },
        "boundary": _port_reference_to_json(entry.boundary),
    }

def _interface_port_from_json(value: Any) -> PacketInterfacePort:
    data = _require_dict(value, "Interface entry")
    definition_data = _require_dict(
        data.get("definition"), "Interface port definition"
    )

    try:
        direction = PortDirection(
            _require_string(
                definition_data.get("direction"),
                "Interface port direction",
            )
        )

        side_value = definition_data.get("side")
        side = PortSide(side_value) if side_value is not None else None

        port_definition = PortDefinition(
            id=_require_string(
                definition_data.get("id"), "Interface port ID"
            ),
            label=_require_string(
                definition_data.get("label"), "Interface port label"
            ),
            direction=direction,
            side=side,
        )

        return PacketInterfacePort(
            definition=port_definition,
            boundary=_port_reference_from_json(data.get("boundary")),
        )

    except (TypeError, ValueError) as exc:
        raise PacketFileError(
            f"Invalid interface entry: {exc}"
        ) from exc

def packet_definition_to_dict(definition: PacketDefinition) -> dict:
    """Convert one packet definition into its versioned JSON representation."""
    if not isinstance(definition, PacketDefinition):
        raise TypeError("Expected a PacketDefinition.")

    components = [
        _component_to_json(component)
        for component in definition.circuit.components.values()
    ]
    connections = [
        _connection_to_json(connection)
        for connection in definition.circuit.connections.values()
    ]

    return {
        "format_version": FORMAT_VERSION,
        "definition": {
            "id": definition.id,
            "version": definition.version,
            "name": definition.name,
            "description": definition.description,
            "category": definition.category,
            "dependency_height": definition.dependency_height,
            "dependencies": [
                _packet_reference_to_json(reference)
                for reference in definition.dependencies
            ],
            "interface": [
                _interface_port_to_json(entry)
                for entry in definition.interface
            ],
            "circuit": {
                "id": definition.circuit.id,
                "name": definition.circuit.name,
                "components": components,
                "connections": connections,
            },
        },
    }


def packet_definition_from_dict(value: Any) -> PacketDefinition:
    """Reconstruct a packet definition without registering its dependencies."""
    root = _require_dict(value, "Packet file")

    format_version = _require_int(
        root.get("format_version"), "Format version"
    )
    if format_version != FORMAT_VERSION:
        raise PacketFileError(
            f"Unsupported packet format version {format_version}; "
            f"this application supports version {FORMAT_VERSION}."
        )

    data = _require_dict(root.get("definition"), "Definition")
    circuit_data = _require_dict(data.get("circuit"), "Circuit")

    component_list = _require_list(
        circuit_data.get("components"), "Circuit components"
    )
    connection_list = _require_list(
        circuit_data.get("connections"), "Circuit connections"
    )
    interface_list = _require_list(
        data.get("interface"), "Packet interface"
    )
    dependency_list = _require_list(
        data.get("dependencies"), "Packet dependencies"
    )

    components = {}
    for raw_component in component_list:
        component = _component_from_json(raw_component)
        if component.id in components:
            raise PacketFileError(
                f"Duplicate component ID {component.id!r}."
            )
        components[component.id] = component

    connections = {}
    for raw_connection in connection_list:
        connection = _connection_from_json(raw_connection)
        if connection.id in connections:
            raise PacketFileError(
                f"Duplicate connection ID {connection.id!r}."
            )
        connections[connection.id] = connection

    try:
        circuit = Circuit(
            id=_require_string(circuit_data.get("id"), "Circuit ID"),
            name=_require_string(circuit_data.get("name"), "Circuit name"),
            components=components,
            connections=connections,
        )

        dependencies = tuple(
            _packet_reference_from_json(item)
            for item in dependency_list
        )
        interface = tuple(
            _interface_port_from_json(item)
            for item in interface_list
        )

        return PacketDefinition(
            id=_require_string(data.get("id"), "Definition ID"),
            version=_require_int(data.get("version"), "Definition version"),
            name=_require_string(data.get("name"), "Definition name"),
            description=data.get("description", ""),
            category=data.get("category", UNCATEGORIZED_CATEGORY),
            dependency_height=_require_int(
                data.get("dependency_height"), "Dependency height"
            ),
            dependencies=dependencies,
            interface=interface,
            circuit=circuit,
        )
    except (TypeError, ValueError) as exc:
        raise PacketFileError(f"Invalid packet definition: {exc}") from exc


def _reject_json_constant(value: str):
    raise PacketFileError(f"Invalid non-standard JSON numeric value {value!r}.")


def _next_version(manager: PacketManager, definition_id: str) -> int:
    """Return the next sequential version using the manager's public API."""
    try:
        versions = manager.get_versions(definition_id)
    except PacketNotFoundError:
        return 1
    return versions[-1] + 1


class LibraryStorage:
    """Save and load packet definitions from one shared directory."""

    def __init__(self, definitions_directory: str | Path):
        self.directory = Path(definitions_directory)

    @classmethod
    def from_project_root(cls, project_root: str | Path) -> "LibraryStorage":
        """Create storage for saves/library/definitions under a project root."""
        return cls(Path(project_root) / "saves" / "library" / "definitions")

    @staticmethod
    def filename_for(definition: PacketDefinition) -> str:
        """Return the canonical filename for a definition version."""
        definition_id = definition.id
        if (
            not definition_id
            or definition_id in {".", ".."}
            or not re.fullmatch(r"[A-Za-z0-9_-]+", definition_id)
        ):
            raise LibraryStorageError(
                "Packet IDs used for filenames may contain only letters, "
                "numbers, underscores, and hyphens."
            )
        if definition.version < 1:
            raise LibraryStorageError("Packet versions must be positive.")
        return f"{definition_id}.v{definition.version}.json"

    def path_for(self, definition: PacketDefinition) -> Path:
        return self.directory / self.filename_for(definition)

    def save_definition(self, definition: PacketDefinition) -> Path:
        """Atomically save one version, refusing to overwrite an existing file."""
        destination = self.path_for(definition)
        self.directory.mkdir(parents=True, exist_ok=True)

        if destination.exists():
            raise PacketFileExistsError(
                f"Packet version already exists and will not be overwritten: "
                f"{destination}"
            )

        payload = packet_definition_to_dict(definition)
        temporary_path = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                newline="\n",
                dir=self.directory,
                prefix=f".{destination.name}.",
                suffix=".tmp",
                delete=False,
            ) as temporary:
                temporary_path = Path(temporary.name)
                json.dump(
                    payload,
                    temporary,
                    indent=2,
                    ensure_ascii=False,
                    allow_nan=False,
                )
                temporary.write("\n")
                temporary.flush()
                os.fsync(temporary.fileno())

            # A hard link creates the destination atomically and fails if it
            # already exists. Unlike os.replace(), it cannot overwrite a
            # concurrently-created version file.
            try:
                os.link(temporary_path, destination)
            except FileExistsError as exc:
                raise PacketFileExistsError(
                    f"Packet version already exists and will not be "
                    f"overwritten: {destination}"
                ) from exc

            temporary_path.unlink()
            return destination

        except (TypeError, ValueError, OSError) as exc:
            if isinstance(exc, PacketFileExistsError):
                raise
            raise LibraryStorageError(
                f"Could not save packet definition to {destination}: {exc}"
            ) from exc
        finally:
            if temporary_path is not None and temporary_path.exists():
                temporary_path.unlink()

    def load_library(
        self,
        manager: PacketManager | None = None,
    ) -> LibraryLoadReport:
        """Load all valid files, resolving dependencies in height order.

        Files with malformed JSON or invalid structures are reported
        individually. Definitions whose dependencies are unavailable remain
        pending and do not prevent unrelated definitions from loading.
        """
        manager = manager or PacketManager()
        report = LibraryLoadReport(manager=manager)

        self.directory.mkdir(parents=True, exist_ok=True)

        parsed: list[tuple[Path, PacketDefinition]] = []

        for path in sorted(self.directory.glob("*.json")):
            try:
                match = _FILENAME_PATTERN.fullmatch(path.name)
                if match is None:
                    raise PacketFileError(
                        "Filename must follow '<definition_id>.v<version>.json'."
                    )

                filename_id = match.group("id")
                filename_version = int(match.group("version"))

                with path.open("r", encoding="utf-8") as file:
                    raw = json.load(
                        file,
                        parse_constant=_reject_json_constant,
                    )

                definition = packet_definition_from_dict(raw)

                if definition.id != filename_id:
                    raise PacketFileError(
                        f"Filename ID {filename_id!r} does not match "
                        f"stored definition ID {definition.id!r}."
                    )
                if definition.version != filename_version:
                    raise PacketFileError(
                        f"Filename version {filename_version} does not match "
                        f"stored definition version {definition.version}."
                    )

                parsed.append((path, definition))

            except (OSError, json.JSONDecodeError, PacketFileError) as exc:
                report.errors.append(
                    StorageDiagnostic(str(path), str(exc))
                )

        pending = list(parsed)

        # A definition can be registered only after all exact dependencies
        # exist and all earlier versions of the same ID have been registered.
        while pending:
            pending.sort(
                key=lambda item: (
                    item[1].dependency_height,
                    item[1].id,
                    item[1].version,
                )
            )
            progress = False
            remaining = []

            for path, definition in pending:
                reference = PacketReference(definition.id, definition.version)

                missing = [
                    dependency
                    for dependency in definition.dependencies
                    if not manager.contains(dependency)
                ]
                if missing:
                    remaining.append((path, definition))
                    continue

                expected_version = _next_version(manager, definition.id)

                if definition.version != expected_version:
                    remaining.append((path, definition))
                    continue

                try:
                    registered = manager.register(definition)
                    report.loaded.append(
                        PacketReference(registered.id, registered.version)
                    )
                    progress = True

                    if registered.dependency_height != definition.dependency_height:
                        report.warnings.append(
                            StorageDiagnostic(
                                str(path),
                                f"Stored dependency height "
                                f"{definition.dependency_height} disagrees with "
                                f"calculated height "
                                f"{registered.dependency_height}; the calculated "
                                f"value is being used in memory.",
                            )
                        )

                except (
                    PacketManagerError,
                    PacketDependencyError,
                    PacketVersionError,
                    ValueError,
                ) as exc:
                    # A definition that is otherwise ready but structurally
                    # invalid is a file error, not a pending dependency.
                    report.errors.append(
                        StorageDiagnostic(str(path), str(exc))
                    )

            if not progress:
                pending = remaining
                break

            pending = remaining

        for path, definition in pending:
            reference = PacketReference(definition.id, definition.version)
            missing = [
                f"{dependency.definition_id}.v{dependency.version}"
                for dependency in definition.dependencies
                if not manager.contains(dependency)
            ]

            if missing:
                reason = "Missing dependencies: " + ", ".join(missing)
            else:
                expected_version = _next_version(manager, definition.id)
                if definition.version > expected_version:
                    reason = (
                        f"Version gap: expected version {expected_version} "
                        f"before version {definition.version}."
                    )
                elif definition.version < expected_version:
                    reason = (
                        f"Version {definition.version} is already registered "
                        f"or conflicts with the loaded version sequence."
                    )
                else:
                    reason = (
                        "Could not resolve dependencies. The remaining "
                        "definitions may contain a circular dependency."
                    )

            report.pending[reference] = reason

        return report
