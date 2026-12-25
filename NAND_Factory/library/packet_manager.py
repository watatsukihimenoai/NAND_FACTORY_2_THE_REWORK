"""In-memory packet library manager.

Persistent JSON storage is intentionally kept out of this module. The manager
owns packet identity/version rules and resolves exact immutable snapshots.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
from typing import Iterable

from core.components import PacketReference
from .definitions import (
    PacketDefinition,
    create_packet_definition,
    validate_packet_definition,
)


class PacketManagerError(Exception):
    """Base class for packet-library lifecycle errors."""


class PacketNotFoundError(PacketManagerError, LookupError):
    """The requested packet definition or version is not registered."""


class PacketVersionError(PacketManagerError, ValueError):
    """A packet version does not follow the library's version rules."""


class PacketDependencyError(PacketManagerError, ValueError):
    """A packet has a missing, invalid, or circular dependency."""


class PacketManager:
    """Manage packet definitions in memory, indexed by stable ID and version.

    Definitions are copied on insertion and retrieval so callers cannot mutate
    the manager's stored snapshots through ordinary object references.
    """

    def __init__(self) -> None:
        self._definitions: dict[str, dict[int, PacketDefinition]] = {}

    def get_definition(self, reference: PacketReference) -> PacketDefinition:
        """Resolve one exact definition version."""
        try:
            definition = self._definitions[reference.definition_id][reference.version]
        except KeyError as exc:
            raise PacketNotFoundError(
                f"Packet definition {reference.definition_id!r} "
                f"version {reference.version} is unavailable."
            ) from exc
        return deepcopy(definition)

    def get_latest(self, definition_id: str) -> PacketDefinition:
        """Return the highest registered version for a packet ID."""
        versions = self._definitions.get(definition_id)
        if not versions:
            raise PacketNotFoundError(
                f"Packet definition {definition_id!r} is unavailable."
            )
        return deepcopy(versions[max(versions)])

    def get_versions(self, definition_id: str) -> tuple[int, ...]:
        """Return registered version numbers in ascending order."""
        versions = self._definitions.get(definition_id)
        if not versions:
            raise PacketNotFoundError(
                f"Packet definition {definition_id!r} is unavailable."
            )
        return tuple(sorted(versions))

    def contains(self, reference: PacketReference) -> bool:
        """Whether the exact packet version is registered."""
        return (
            reference.definition_id in self._definitions
            and reference.version in self._definitions[reference.definition_id]
        )

    def register(self, definition: PacketDefinition) -> PacketDefinition:
        """Validate and register the next version of a packet definition."""
        existing = self._definitions.get(definition.id, {})
        expected_version = max(existing, default=0) + 1
        if definition.version != expected_version:
            raise PacketVersionError(
                f"Packet {definition.id!r} must be registered as version "
                f"{expected_version}; received version {definition.version}."
            )

        # Exact dependencies must already exist. This also makes dependency
        # load order explicit and prevents dangling references.
        for dependency in definition.dependencies:
            if not self.contains(dependency):
                raise PacketDependencyError(
                    f"Dependency {dependency.definition_id!r} version "
                    f"{dependency.version} is not registered."
                )

        self._ensure_acyclic(definition)

        expected_height = 1 + max(
            (
                self.get_definition(dependency).dependency_height
                for dependency in definition.dependencies
            ),
            default=0,
        )
        stored = replace(
            deepcopy(definition),
            dependency_height=expected_height,
        )

        errors = validate_packet_definition(stored, self)
        if errors:
            raise PacketManagerError(
                "Cannot register invalid packet definition: " + "; ".join(errors)
            )

        self._definitions.setdefault(stored.id, {})[stored.version] = stored
        return deepcopy(stored)

    def create_from_circuit(
        self,
        circuit,
        *,
        definition_id: str,
        name: str,
        description: str = "",
    ) -> PacketDefinition:
        """Create and register the next version from a workspace circuit.

        A first save creates version 1. Subsequent saves with the same stable
        definition ID create the next version and leave older versions intact.
        """
        next_version = max(self._definitions.get(definition_id, {}), default=0) + 1

        # Fail with a library-level dependency error before circuit validation
        # attempts to resolve packet component ports.
        from .definitions import extract_packet_dependencies
        for dependency in extract_packet_dependencies(circuit):
            if not self.contains(dependency):
                raise PacketDependencyError(
                    f"Dependency {dependency.definition_id!r} version "
                    f"{dependency.version} is not registered."
                )

        definition = create_packet_definition(
            circuit,
            definition_id=definition_id,
            version=next_version,
            name=name,
            description=description,
            packet_library=self,
        )
        return self.register(definition)

    def all_latest(self) -> tuple[PacketDefinition, ...]:
        """Return the latest version of every registered packet."""
        return tuple(
            deepcopy(versions[max(versions)])
            for _, versions in sorted(self._definitions.items())
            if versions
        )

    def _ensure_acyclic(self, candidate: PacketDefinition) -> None:
        """Reject a dependency path that reaches the candidate packet ID."""
        target_id = candidate.id
        visiting: set[tuple[str, int]] = set()
        visited: set[tuple[str, int]] = set()

        def visit(reference: PacketReference) -> None:
            key = (reference.definition_id, reference.version)
            if reference.definition_id == target_id:
                raise PacketDependencyError(
                    f"Circular packet dependency involving {target_id!r}."
                )
            if key in visiting:
                raise PacketDependencyError(
                    f"Circular packet dependency detected at "
                    f"{reference.definition_id!r} version {reference.version}."
                )
            if key in visited:
                return
            definition = self.get_definition(reference)
            visiting.add(key)
            for child in definition.dependencies:
                visit(child)
            visiting.remove(key)
            visited.add(key)

        for dependency in candidate.dependencies:
            visit(dependency)
