# NAND Factory 2.0 — Architecture

**Status:** Initial architecture baseline  
**Document purpose:** Describe the system's responsibilities, boundaries, data concepts, and fundamental behavior.

## 1. Vision

NAND Factory is a hierarchical digital-logic construction environment. Users begin with primitive components, construct logic circuits, save those circuits as reusable packets, and combine packets to build increasingly complex systems.

The application should make it possible to build circuits out of circuits without duplicating the internal implementation of reusable definitions.

The engine is developed and tested independently of the graphical interface.

## 2. Fundamental principles

1. **Separation of responsibilities:** Circuit modeling, simulation, library management, storage, and interface code have distinct responsibilities.
2. **One source of truth:** Each piece of information has one authoritative owner.
3. **Reference-based reuse:** Packet instances reference definitions; they do not copy definition internals.
4. **Explicit interfaces:** Components and packets expose identifiable input and output ports.
5. **Incremental development:** Each milestone must work and be tested before the next is started.
6. **Versioned definitions:** A reference identifies an exact packet definition version.
7. **Core independence:** The core must not depend on Tkinter or another UI framework.
8. **Validated persistence:** Stored data is validated when loaded; invalid data must not silently enter the engine.

## 3. Conceptual hierarchy

- **Primitive components:** The only primitive logic gate is `NAND`. `INPUT` and `OUTPUT` are built-in boundary/interface components that introduce and expose signals; they are not additional logic gates.
- **Packets:** User-created reusable circuit definitions, such as `NOT`, `AND`, `OR`, and `XOR`. All other logic gates can be constructed from NAND.
- **Higher-level circuits:** Packets composed from other packets, such as adders, multiplexers, registers, and eventually larger systems.

There is no fixed maximum hierarchy depth.

## 4. Core domain concepts

### 4.1 Ports

Ports are explicit parts of a component or packet interface. Each port has a stable identity, direction, and defined role. Names such as `A`, `B`, and `Y` are useful labels, but connections should ultimately identify ports by stable IDs rather than relying only on display names.

A packet's public interface is independent of its internal implementation.

### 4.2 Circuit

A circuit is a collection of component instances and connections. It describes structure, not the current simulation values.

A circuit must be representable and testable without opening the graphical interface.

### 4.3 Connections and branching

Connections carry a logical signal from an output port to one or more input ports.

- An output may drive multiple input ports (fan-out/branching).
- An input may have at most one driver.
- Multiple outputs may not drive the same input.
- Input-to-input and output-to-output connections are invalid.
- A connection must identify its source output port and destination input port(s) unambiguously.

The initial model may represent each source-to-destination relationship separately. An explicit shared-net abstraction can be introduced later if it materially improves simulation or editing. Regardless of representation, all branches from one output carry the same logical signal.

Feedback through component connections is permitted where the circuit's logic requires it. Feedback is distinct from a circular packet-definition dependency.

### 4.4 Primitive component

A primitive component is implemented directly by the engine rather than by a user-defined packet. Initial primitives are `INPUT`, `NAND`, and `OUTPUT`.

Primitive components have dependency height 0.

### 4.5 Packet definition

A packet definition is a reusable, versioned circuit definition. It contains:

- Stable definition ID.
- Definition version.
- Name and descriptive metadata.
- Public input and output interface.
- Internal component instances.
- Internal connections.
- Direct dependency references, including exact versions.
- Dependency-height metadata.

A packet definition owns its internal circuit structure. It does not embed copies of the internal circuits of its dependencies.

### 4.6 Packet instance

A packet instance is a component placed in another circuit. It contains:

- A unique instance ID.
- A reference to an exact definition ID and version.
- Position or presentation metadata when needed by the editor.
- Instance-specific runtime state when the definition contains stateful behavior.

It does not contain the referenced definition's internal implementation.

### 4.7 Categories

Categories organize definitions. A category has a stable category ID and a name. Category membership refers to definition IDs; category names are not identifiers.

Renaming or reorganizing a category must not require changing packet definitions.

## 5. Dependency model and loading

A packet's direct dependencies are the packet definitions referenced by its internal instances. Primitive components are not packet dependencies.

Dependency height is defined as:

`height(packet) = 1 + max(height(each direct packet dependency))`

A packet with no packet dependencies has height 1. Primitive components have height 0.

Examples (illustrative):
- Primitive NAND: height 0.
- NOT built from NAND: height 1.
- XOR built using a height-1 packet: potentially height 2.
- A higher-level circuit: one greater than its highest-height packet dependency.

The library loader should make lower-height dependencies available before loading definitions that depend on them. Height is useful ordering metadata, but it is not a substitute for validating the actual dependency graph.

Loading must validate:
- Every referenced definition and exact version exists.
- Required interfaces and port identities are compatible.
- Dependency metadata is consistent.
- The packet dependency graph contains no cycles.

A definition with unavailable dependencies should be represented as pending/unavailable with a useful diagnostic, rather than crashing the application. The exact recovery and user-facing workflow will be specified later.

Feedback connections inside a circuit are allowed. They are not circular packet-definition dependencies and must not be rejected by the dependency-cycle check.

## 6. Definition versioning

Packet definitions are versioned. Existing versions are treated as immutable once published and referenced by other definitions or projects.

Creating an improved implementation produces a new version rather than silently changing the meaning of an existing version.

Existing instances continue to reference their pinned version. Upgrading an instance or a parent definition to a newer version is an explicit operation and must validate interface compatibility.

The detailed version-numbering scheme, migration workflow, and policy for deleting old versions remain open design details.

## 7. Simulation and state

Circuit structure and runtime state are separate.

- **Structure:** components, ports, references, and connections.
- **Runtime state:** current signal values and memory held by stateful elements.
- **Persistent simulation snapshot:** an optional saved representation of runtime state, separate from the circuit definition.

Combinational circuits derive outputs from current inputs. Stateful circuits can depend on prior runtime state.

Each instance of a stateful packet must have independent state, even when multiple instances reference the same packet definition.

The initial default behavior is to reset runtime state when a project is opened. Saving and restoring simulation snapshots may be added later.

The simulator must eventually support feedback and stable state resolution for circuits such as cross-coupled NAND latches. The precise evaluation algorithm, scheduling model, and oscillation/unresolved-state behavior are open design decisions. The architecture must not assume that every circuit is an acyclic sequence of gates.

## 8. Storage

Project files and library definitions are separate storage concerns.

Initial conceptual layout:

```text
NAND_Factory/
├── main.py
├── core/
├── library/
├── storage/
├── interface/
├── saves/
│   ├── projects/
│   └── library/
│       ├── categories.json
│       └── definitions/
└── docs/
```

Stored formats must include format-version fields. Loading validates data before it is used by simulation. Writes should be atomic where practical (write a temporary file, then replace the target).

Projects store packet references, not duplicated packet internals. Library storage owns packet definitions and category organization.

## 9. Module responsibilities (target direction)

Modules should be introduced when their responsibilities exist; this is not a requirement to create every file immediately.

- `core/ports.py`: port identities, direction, and interface concepts.
- `core/components.py`: primitive component types and component-instance modeling.
- `core/circuit.py`: circuit structure, component instances, and connections.
- `core/simulation.py`: evaluation and runtime state; no UI dependencies.
- `library/definitions.py`: packet-definition model, boundary-to-interface generation, dependency extraction, and packet-definition validation.
- `library/packet_manager.py`: definition lookup, creation, dependency resolution, and lifecycle operations.
- `library/categories.py`: category organization and membership.
- `storage/project_storage.py`: project serialization and persistence.
- `storage/library_storage.py`: definition and category persistence.
- `interface/`: presentation and user interaction only.

## 10. Initial development sequence

1. Agree on core data contracts for ports, components, circuits, and connections.
2. Implement circuit construction without a GUI.
3. Implement and test basic NAND behavior.
4. Add project save/load and round-trip tests.
5. Introduce packet definitions and interfaces.
6. Instantiate packets through exact references.
7. Add dependency validation and loading order.
8. Simulate hierarchical circuits.
9. Add stateful behavior and feedback support.
10. Build the graphical editor around the proven backend.

## 11. Open design questions

These are intentionally unresolved and must be decided before the relevant implementation:
- Exact port model and whether multi-bit buses are in scope.
- Whether connections are stored as individual source-destination edges or as explicit shared nets.
- Exact definition version-numbering and upgrade/migration policy.
- Whether category membership is many-to-many.
- Simulation evaluation algorithm for feedback and stateful circuits.
- Representation of unknown, conflicting, or oscillating signal values.
- Snapshot format and whether snapshots are project-local.
- Definition deletion, deprecation, and dependency impact workflow.
- Whether projects may bundle or vendor required library versions for portability.

### Port definitions and lookup

Ports have a stable ID, direction, and editable display label. Duplicate labels are allowed. Primitive port definitions live in a central component-type registry: INPUT exposes one output port, OUTPUT exposes one input port, and NAND exposes two inputs and one output. A component instance does not store a duplicate copy of these definitions.

Packet components resolve their ports from the public interface of the exact packet definition version they reference. Each public packet interface port maps to an internal boundary port on an INPUT or OUTPUT component. The public label can differ from the internal component/port name. Renaming a public interface label creates a new packet version; prior versions remain unchanged.


## Implemented packet-definition foundation

The first packet-definition implementation snapshots a workspace circuit, derives a public interface from every INPUT and OUTPUT boundary block, preserves editable labels, and maps public ports to internal boundary ports. Public port IDs derive from stable boundary component IDs, so label changes do not change identity. INPUT boundary blocks expose public inputs; OUTPUT boundary blocks expose public outputs. Duplicate labels are allowed. Packet dependencies are extracted as unique exact definition/version references in circuit encounter order. Definition creation validates the circuit and the resulting interface, but does not persist or register it.


## Packet manager (current implementation)

The in-memory `PacketManager` owns packet definitions indexed by stable definition ID and version. It registers sequential versions, resolves exact references, exposes latest-version lookup, verifies that dependencies already exist, rejects circular packet-definition dependencies, and calculates dependency height. Definitions are deep-copied at manager boundaries.

Persistent storage is a separate responsibility and is intentionally deferred until nested packet composition has been tested. The planned library layout should support one JSON file per packet definition/version rather than a single monolithic definitions file.

## Nested packet composition verification

The integration test suite constructs NAND-based NOT, AND, and OR packets
and combines them in a higher-level packet. This verifies that packet
definitions can reference other exact packet versions, that packet instances
resolve their public ports from those definitions, and that dependency
height increases correctly through nested composition.

This is structural verification only; it does not imply that hierarchical
simulation or signal propagation through nested packet instances exists.


- Packet definitions are stored in saves/library/definitions/.
- Each packet version has its own JSON file (not.v1.json, and.v1.json, etc.).
- Dependencies reference exact packet IDs and versions.
- Dependency height is stored as cached metadata and recalculated during loading.
- Definitions are loaded in dependency order.
- Missing dependencies remain pending rather than crashing the library loader.
- Saving uses atomic writes and refuses to overwrite existing versions.