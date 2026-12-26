# NAND Factory 2.0 — Development Handoff

**Last updated:** 2026-12-25  
**Project stage:** Core circuit model, packet definitions, and in-memory packet manager implemented and tested.

## Current implementation

The project includes:
- Core port, component, circuit, connection, and simulation-state models.
- Primitive component port registry and packet-aware port lookup.
- Structural circuit validation, including output fan-out and one-driver-per-input.
- Packet definition creation from a circuit snapshot.
- Public interface generation from every INPUT/OUTPUT boundary, preserving labels and stable boundary-derived IDs.
- Exact packet dependency extraction.
- An in-memory `PacketManager` for registration, exact-version lookup, latest-version lookup, sequential version creation, dependency checks, cycle rejection, and dependency-height calculation.

`PacketManager` stores definitions by stable packet ID and version. It deep-copies definitions on registration and retrieval so ordinary caller edits do not mutate the manager's stored snapshot. This is an in-memory protection boundary, not a fully immutable object graph or a persistent format.

## Tests

Run from `NAND_Factory/`:

```bash
python -m unittest discover -s tests -v
```

Latest result: **31 tests passed** (13 original core tests, 9 packet-definition tests, and 9 packet-manager tests).

## Accepted behavior

- NAND is the only primitive logic gate; INPUT and OUTPUT are signal-boundary components.
- Output fan-out is allowed; each input has at most one driver.
- Connections are individual source-to-destination edges.
- Primitive ports come from the component registry; packet ports come from the exact referenced definition version.
- Port IDs are stable independently of editable labels. Duplicate labels are permitted.
- Every INPUT/OUTPUT boundary in a packet circuit becomes a public interface port.
- Renaming a packet interface label creates a new version; old versions remain unchanged.
- Packet instances and dependencies pin exact definition versions.
- Feedback within circuits is allowed; circular packet-definition dependencies are invalid.
- Packet dependency height is `1 + max(direct dependency heights)`; a packet with no packet dependencies has height 1.

## Next steps

1. Build nested packet integration tests using a meaningful NAND-based primitive packet (for example NOT) and a packet that depends on it.
2. Extend the manager only if those tests expose missing library behavior.
3. After nested packet composition is verified, design and implement persistent library storage. The user's preferred direction is one JSON file per packet definition/version rather than one monolithic JSON file; preserve exact version identity in the file layout.
4. Add JSON round-trip, malformed-file, missing-dependency, and load-order tests.
5. Later, implement hierarchical simulation and UI integration.

## Current boundaries and limitations

- Packet manager is in-memory only. No packet definitions are written to disk yet.
- Persistent storage is intentionally deferred until nested packet behavior is tested.
- The manager enforces sequential versions per packet ID and retains prior versions.
- The manager rejects missing exact dependencies and dependency cycles.
- Dependency height is stored on each definition and calculated by the manager during registration.
- Packet definitions contain a mutable `Circuit` object. Deep-copy boundaries protect manager-owned snapshots during normal use, but strict recursive immutability is not implemented.
- Nested packet definitions can be registered and resolved, but hierarchical simulation/flattening is not implemented.



# NAND Factory 2.0 — Development Handoff

**Last updated:** 2026-12-25
**Project stage:** Core model, packet definitions, packet manager, and nested packet composition tests.

## Current implementation

The project includes:

- Core port, component, circuit, connection, and simulation-state models.
- Primitive component port registry and packet-aware port lookup.
- Structural circuit validation, including fan-out and single-driver inputs.
- Packet definition creation from circuit snapshots.
- Stable public packet interfaces derived from INPUT/OUTPUT boundaries.
- Exact packet dependency extraction.
- In-memory PacketManager with sequential versions, exact-version lookup,
  dependency validation, cycle rejection, and dependency-height calculation.

## Nested packet composition

Integration tests now construct:

1. NOT from one NAND gate with its inputs connected together.
2. AND from a NAND gate followed by a NOT packet.
3. OR from two NOT packets followed by a NAND gate.
4. A combined packet containing AND and OR instances.

The tests also verify exact dependency references, dependency heights,
packet interface resolution, and preservation of old versions.

These tests validate structural composition only. Hierarchical simulation
and signal propagation through nested packet instances are not implemented.

## Run tests

From `NAND_Factory/`:

```bash
python -m unittest discover -s tests -v



- Packet management is implemented.
- JSON persistence is implemented and tested.
- Packet definitions are stored individually by version.
- Dependency ordering and pending definitions are supported.
- The next milestone is the minimal Tkinter graphical interface.

