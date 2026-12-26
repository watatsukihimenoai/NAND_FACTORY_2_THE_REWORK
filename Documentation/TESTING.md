# NAND Factory 2.0 — Testing Strategy

**Status:** Active; automated unit tests are implemented for the core model, packet definitions, and in-memory packet manager.

## 1. Purpose

Tests are evidence that each milestone works. A milestone is not complete merely because code runs or a feature appears to work manually.

The core must be testable without launching the graphical interface.

## 2. Testing principles

- Test core behavior independently of the UI.
- Prefer small unit tests for individual domain rules.
- Add integration tests when multiple systems interact.
- Test invalid inputs and failure cases, not only successful paths.
- Test serialization with round trips.
- Keep regression tests for every fixed bug.
- Make tests deterministic; avoid depending on timing or GUI interaction unless specifically testing those behaviors.

## 3. Initial acceptance tests

### Circuit model
- Create a circuit.
- Add INPUT, NAND, and OUTPUT components.
- Connect compatible ports.
- Allow one output to drive multiple input ports.
- Reject an input with multiple drivers.
- Reject input-to-input and output-to-output connections.
- Reject invalid or nonexistent endpoints.
- Preserve stable component and port identities.

### NAND simulation
- Verify the NAND truth table:
  - 0, 0 -> 1
  - 0, 1 -> 1
  - 1, 0 -> 1
  - 1, 1 -> 0
- Verify a connected input-to-NAND-to-output circuit.

### Project storage
- Save and reload a circuit.
- Verify the reconstructed structure matches.
- Verify simulation behavior before and after loading is equivalent.
- Reject unsupported format versions and malformed data with useful errors.

### Packets and dependencies
- Save a NOT circuit as a packet definition.
- Instantiate NOT in another circuit using a reference.
- Verify the instance does not contain a copied internal NOT implementation.
- Verify exact definition-version references.
- Verify dependency-height calculation.
- Detect missing dependencies and circular packet-definition dependencies.
- Verify feedback connections inside a circuit are not mistaken for packet dependency cycles.

### Stateful behavior (later milestone)
- Verify separate instances have independent state.
- Verify latch retention and reset behavior.
- Verify project reopening resets runtime state by default.
- Test unresolved or oscillating feedback according to the simulation rules eventually selected.

## 4. Test organization

Introduce a `tests/` directory when implementation begins. Organize tests by responsibility, for example:

```text
tests/
├── test_ports.py
├── test_circuit.py
├── test_simulation.py
├── test_project_storage.py
├── test_packet_definitions.py
├── test_dependencies.py
├── test_packet_definitions.py
├── test_packet_manager.py
└── test_nested_packet_integration.py
```

The exact test framework and naming conventions can be selected when the Python project is initialized.

### Initial core model tests

The starter implementation includes tests for primitive port lookup, packet interface lookup by exact version, duplicate public labels, valid point-to-point wiring, output fan-out, rejection of multiple drivers on one input, invalid connection directions, and allowing internal feedback connections.

## Implemented test coverage

Current automated suite: **31 tests passing**.

- Core circuit validation and port lookup.
- Packet interface generation, duplicate labels, stable IDs, snapshots, and invalid boundary mappings.
- Packet registration, exact and latest lookup, sequential versioning, missing dependencies, nested dependency height, circular dependency rejection, and manager snapshot isolation.

Run the full suite with `python -m unittest discover -s tests -v` from the project directory.

Still to add: NAND-based nested packet integration, hierarchical simulation behavior, and persistent JSON storage round-trip/error handling.

### Packet JSON persistence

- One JSON file per packet definition version.
- Round-trip preservation of circuit structure, components, connections,
  interfaces, dependencies, and metadata.
- Dependency-ordered loading, including nested definitions.
- Recalculation and reporting of incorrect cached dependency heights.
- Missing dependencies and version gaps remain pending.
- Malformed files and unsupported format versions are reported individually.
- Existing definition versions cannot be overwritten.

### Nested packet integration coverage

The nested packet integration tests build actual connected circuits:

- NOT is implemented with one NAND whose two inputs share the same INPUT signal.
- AND is implemented using a NAND followed by a NOT packet instance.
- OR is implemented using two NOT packet instances followed by a NAND.
- A combined packet contains both AND and OR packet instances.
- Packet interfaces are resolved through exact definition versions.
- Creating a new NOT version preserves the older version and does not retarget existing dependencies.
- Dependency heights are checked across three levels of packet composition.

These tests verify circuit structure, packet references, interfaces, and dependency metadata. They do not test hierarchical signal simulation, which remains a separate milestone.

### Packet JSON persistence

- One JSON file per packet definition version.
- Round-trip preservation of circuit structure, components, connections,
  interfaces, dependencies, and metadata.
- Dependency-ordered loading, including nested definitions.
- Recalculation and reporting of incorrect cached dependency heights.
- Missing dependencies and version gaps remain pending.
- Malformed files and unsupported format versions are reported individually.
- Existing definition versions cannot be overwritten.

