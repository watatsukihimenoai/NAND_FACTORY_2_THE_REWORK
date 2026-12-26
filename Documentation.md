# Start of file: ARCHITECTURE.md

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

# End of file: ARCHITECTURE.md

# Start of file: CHANGELOG.md

## 2026-12-25 - Json persistance
- JSON persistence for versioned packet definitions.
- Dependency-aware library loading.
- Atomic packet file writes and overwrite protection.
- Diagnostics for malformed files, missing dependencies, and version gaps.
- Automated persistence and loading tests.

## 2026-12-25 — Nested packet composition tests

- Added NAND-based NOT packet integration coverage.
- Added AND composition using a NOT packet instance.
- Added OR composition using two NOT packet instances.
- Added a combined parent packet containing AND and OR instances.
- Verified exact dependency references and three-level dependency heights.
- Verified packet interface lookup and preservation of older definition versions.
- Hierarchical simulation remains unimplemented.

## 2026-12-25 — Packet definition foundation

- Implemented packet definition and public interface models.
- Added interface generation from INPUT/OUTPUT boundary blocks, preserving labels and stable boundary-derived port IDs.
- Added packet dependency extraction using exact definition/version references.
- Added packet-definition validation and circuit snapshot creation.
- Added 9 packet-definition tests; full suite now passes 22 tests.
- Packet manager and persistence remain future work.

# NAND Factory 2.0 — Changelog

All notable project changes are recorded here, newest entries first. Keep entries concise and describe user-visible behavior, architecture, documentation, or tests that changed.

## 2026-12-25 — Confirmed primitive gate and branching rules

- Confirmed NAND as the only primitive logic gate; INPUT and OUTPUT are signal-boundary components.
- Confirmed output fan-out: one output may drive multiple inputs.
- Confirmed the single-driver rule: each input may have at most one driver.
- Updated architecture, decisions, roadmap, testing criteria, and handoff accordingly.
- Left the internal representation choice (individual edges versus explicit shared nets) open for the port/connection design discussion.

## 2026-12-25 — Initial architecture documentation

- Established the initial NAND Factory vision and hierarchical packet model.
- Documented primitive components, packet definitions, packet instances, ports, categories, and dependency references.
- Defined dependency height and its role in loading order.
- Recorded version-pinned packet references and explicit upgrades.
- Separated circuit structure, runtime state, and optional simulation snapshots.
- Distinguished valid circuit feedback from invalid circular packet dependencies.
- Created the initial roadmap, known-issues register, handoff, decisions log, and testing plan.
- No Python implementation or automated tests exist yet.

## Session: initial core model
- Confirmed duplicate packet interface labels are permitted.
- Confirmed public interface renaming creates a new packet definition version.
- Implemented port definitions/references, component types/instances, packet references, primitive component registry, packet-aware port lookup, circuit/connection structures, and structural validation.
- Added packet interface model and 13 passing unit tests.


## 2026-12-25 — In-memory packet manager

- Implemented `PacketManager` with registration, exact-version lookup, latest-version lookup, and sequential version creation.
- Added dependency existence checks, circular dependency rejection, and dependency-height calculation/validation.
- Added deep-copy boundaries around manager registration and retrieval.
- Added 9 packet-manager tests; full suite now passes 31 tests.
- Persistent JSON storage remains intentionally deferred until nested packet composition is verified.


# End of file: CHANGELOG.md

# Start of file: DECISIONS.md

# NAND Factory 2.0 — Architecture Decisions

This is a chronological record of important decisions and the reasoning behind them. Add new entries; do not silently rewrite historical decisions. If a decision is superseded, record a new decision that references the earlier one.

## Decision record format

- **ID:** Sequential identifier, e.g. `D-001`.
- **Status:** Proposed, Accepted, Superseded, or Rejected.
- **Date:** YYYY-MM-DD.
- **Decision:** What was chosen.
- **Context:** The problem being addressed.
- **Consequences:** Benefits, costs, and follow-up work.

---

## D-001 — Keep the core independent of the graphical interface

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** Circuit modeling and simulation must work without opening the UI and must not depend on a UI framework.
- **Context:** The engine needs to be testable, reusable, and reliable independently of presentation.
- **Consequences:** UI code consumes core interfaces; core code must not import or call UI modules.

## D-002 — Packet instances reference definitions instead of copying internals

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** A packet instance stores a definition reference and instance-specific information, not a copy of the packet's internal circuit.
- **Context:** Reuse and hierarchical composition are central to NAND Factory.
- **Consequences:** Definition lookup, version references, and dependency validation are core library responsibilities.

## D-003 — Use dependency height to order packet loading

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** Primitive components have height 0. A packet's height is one plus the maximum height of its direct packet dependencies. A packet with no packet dependencies has height 1.
- **Context:** Definitions must be available before dependent definitions are loaded.
- **Consequences:** Height is cached ordering metadata and must be checked against the actual dependency graph. It does not replace cycle detection or missing-dependency validation.

## D-004 — Pin packet references to exact definition versions

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** Packet instances and dependencies reference exact definition versions. Published versions are immutable; upgrades are explicit.
- **Context:** Silently changing a shared definition could unexpectedly alter existing circuits.
- **Consequences:** The library must retain referenced versions and provide a future explicit upgrade/migration workflow.

## D-005 — Separate circuit structure from runtime state

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** Definitions store structure. Runtime signal and memory state belongs to simulation instances. Each stateful packet instance has independent state.
- **Context:** Stateful circuits such as latches retain information, while reusable definitions must remain shared.
- **Consequences:** The simulator needs per-instance runtime state. Project reopening resets runtime state by default; snapshots remain a future option.

## D-006 — Permit feedback inside circuits, reject circular packet dependencies

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** Feedback connections within a circuit are valid. Cycles in the packet-definition dependency graph are invalid.
- **Context:** Cross-coupled NAND gates can form latches, but recursive packet definitions cannot be loaded safely under this model.
- **Consequences:** Circuit validation and dependency validation must be distinct. Simulation must eventually resolve feedback and stateful behavior.

## D-007 — NAND is the only primitive logic gate

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** NAND is the only primitive logic gate. Other logic gates are constructed from NAND and saved as packets. INPUT and OUTPUT are built-in signal-boundary components, not additional logic gates.
- **Context:** NAND is functionally complete and is intended to be the foundation from which users construct their own logic library.
- **Consequences:** The initial core needs a native NAND behavior plus input and output boundary behavior. AND, OR, NOT, XOR, and other gates are not hard-coded as primitive gates.

## D-008 — Output fan-out is allowed; each input has at most one driver

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** A single output port may drive multiple input ports. Each input port may have no more than one driver. Input-to-input, output-to-output, and multiple-driver input connections are invalid.
- **Context:** Branching/fan-out is essential for practical digital logic construction.
- **Consequences:** The circuit model and validator must support one-to-many signal distribution while enforcing a single driver per input. The implementation may initially store branches as individual edges; an explicit shared-net model remains an open representation choice.

### D-009 — Stable port identity and editable labels
**Status:** Accepted

Every port has a stable internal ID, a direction, and a user-visible label. Labels may be renamed without changing the port ID, so existing connections remain valid. Duplicate labels are permitted; users are responsible for choosing understandable labels.

### D-010 — Primitive port registry and packet interfaces
**Status:** Accepted

Primitive component ports are defined centrally by component type and are not duplicated on every component instance. Packet instances expose the public interface of the exact packet definition version they reference. Both resolve to the same `PortDefinition` shape.

### D-011 — Packet interface changes create versions
**Status:** Accepted

Renaming a packet's public interface port creates a new packet definition version. Existing versions and instances pinned to them remain unchanged. A packet's public interface port maps to an internal INPUT or OUTPUT boundary component port; the boundary component remains internally typed as INPUT or OUTPUT.


## D-009 — Manage packet definitions in memory before persistence

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** Implement packet registration, exact-version lookup, sequential version creation, dependency validation, cycle rejection, and dependency-height calculation in an in-memory `PacketManager` before adding disk persistence.
- **Context:** Nested packet composition and dependency behavior should be verified before choosing and implementing the final storage workflow.
- **Consequences:** The manager is the library lifecycle authority; storage will serialize and restore its definitions later. The user's preferred persistent layout is one JSON file per packet definition/version, not one monolithic definitions file.


- One JSON file per packet version, all in the same directory.
- Published packet versions are immutable.
- Dependency height is persisted for convenience but is not authoritative.
- A malformed packet file must not prevent other valid packets from loading.

# End of file: DECISIONS.md

# Start of file: Documakertion.py


import os

# Folder containing the files
folder = "C:/Users/Jastin/Documents/Programming/Python/AI/NAND_FACTORY_2_THE_REWORK/Documentation"

# Output file
output_file = "Documentation.md"

with open(output_file, "w", encoding="utf-8") as output:
    for filename in sorted(os.listdir(folder)):
        filepath = os.path.join(folder, filename)

        # Skip directories and the output file itself
        if not os.path.isfile(filepath):
            continue

        with open(filepath, "r", encoding="utf-8") as file:
            content = file.read()

        output.write(f"# Start of file: {filename}\n\n")
        output.write(content)
        output.write(f"\n\n# End of file: {filename}\n\n")

print(f"Successfully combined files into '{output_file}'!")


# End of file: Documakertion.py

# Start of file: Documentation.md

# Start of file: ARCHITECTURE.md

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


# End of file: ARCHITECTURE.md

# Start of file: CHANGELOG.md

## 2026-12-25 — Packet definition foundation

- Implemented packet definition and public interface models.
- Added interface generation from INPUT/OUTPUT boundary blocks, preserving labels and stable boundary-derived port IDs.
- Added packet dependency extraction using exact definition/version references.
- Added packet-definition validation and circuit snapshot creation.
- Added 9 packet-definition tests; full suite now passes 22 tests.
- Packet manager and persistence remain future work.

# NAND Factory 2.0 — Changelog

All notable project changes are recorded here, newest entries first. Keep entries concise and describe user-visible behavior, architecture, documentation, or tests that changed.

## 2026-12-25 — Confirmed primitive gate and branching rules

- Confirmed NAND as the only primitive logic gate; INPUT and OUTPUT are signal-boundary components.
- Confirmed output fan-out: one output may drive multiple inputs.
- Confirmed the single-driver rule: each input may have at most one driver.
- Updated architecture, decisions, roadmap, testing criteria, and handoff accordingly.
- Left the internal representation choice (individual edges versus explicit shared nets) open for the port/connection design discussion.

## 2026-12-25 — Initial architecture documentation

- Established the initial NAND Factory vision and hierarchical packet model.
- Documented primitive components, packet definitions, packet instances, ports, categories, and dependency references.
- Defined dependency height and its role in loading order.
- Recorded version-pinned packet references and explicit upgrades.
- Separated circuit structure, runtime state, and optional simulation snapshots.
- Distinguished valid circuit feedback from invalid circular packet dependencies.
- Created the initial roadmap, known-issues register, handoff, decisions log, and testing plan.
- No Python implementation or automated tests exist yet.

## Session: initial core model
- Confirmed duplicate packet interface labels are permitted.
- Confirmed public interface renaming creates a new packet definition version.
- Implemented port definitions/references, component types/instances, packet references, primitive component registry, packet-aware port lookup, circuit/connection structures, and structural validation.
- Added packet interface model and 13 passing unit tests.


## 2026-12-25 — In-memory packet manager

- Implemented `PacketManager` with registration, exact-version lookup, latest-version lookup, and sequential version creation.
- Added dependency existence checks, circular dependency rejection, and dependency-height calculation/validation.
- Added deep-copy boundaries around manager registration and retrieval.
- Added 9 packet-manager tests; full suite now passes 31 tests.
- Persistent JSON storage remains intentionally deferred until nested packet composition is verified.


# End of file: CHANGELOG.md

# Start of file: DECISIONS.md

# NAND Factory 2.0 — Architecture Decisions

This is a chronological record of important decisions and the reasoning behind them. Add new entries; do not silently rewrite historical decisions. If a decision is superseded, record a new decision that references the earlier one.

## Decision record format

- **ID:** Sequential identifier, e.g. `D-001`.
- **Status:** Proposed, Accepted, Superseded, or Rejected.
- **Date:** YYYY-MM-DD.
- **Decision:** What was chosen.
- **Context:** The problem being addressed.
- **Consequences:** Benefits, costs, and follow-up work.

---

## D-001 — Keep the core independent of the graphical interface

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** Circuit modeling and simulation must work without opening the UI and must not depend on a UI framework.
- **Context:** The engine needs to be testable, reusable, and reliable independently of presentation.
- **Consequences:** UI code consumes core interfaces; core code must not import or call UI modules.

## D-002 — Packet instances reference definitions instead of copying internals

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** A packet instance stores a definition reference and instance-specific information, not a copy of the packet's internal circuit.
- **Context:** Reuse and hierarchical composition are central to NAND Factory.
- **Consequences:** Definition lookup, version references, and dependency validation are core library responsibilities.

## D-003 — Use dependency height to order packet loading

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** Primitive components have height 0. A packet's height is one plus the maximum height of its direct packet dependencies. A packet with no packet dependencies has height 1.
- **Context:** Definitions must be available before dependent definitions are loaded.
- **Consequences:** Height is cached ordering metadata and must be checked against the actual dependency graph. It does not replace cycle detection or missing-dependency validation.

## D-004 — Pin packet references to exact definition versions

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** Packet instances and dependencies reference exact definition versions. Published versions are immutable; upgrades are explicit.
- **Context:** Silently changing a shared definition could unexpectedly alter existing circuits.
- **Consequences:** The library must retain referenced versions and provide a future explicit upgrade/migration workflow.

## D-005 — Separate circuit structure from runtime state

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** Definitions store structure. Runtime signal and memory state belongs to simulation instances. Each stateful packet instance has independent state.
- **Context:** Stateful circuits such as latches retain information, while reusable definitions must remain shared.
- **Consequences:** The simulator needs per-instance runtime state. Project reopening resets runtime state by default; snapshots remain a future option.

## D-006 — Permit feedback inside circuits, reject circular packet dependencies

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** Feedback connections within a circuit are valid. Cycles in the packet-definition dependency graph are invalid.
- **Context:** Cross-coupled NAND gates can form latches, but recursive packet definitions cannot be loaded safely under this model.
- **Consequences:** Circuit validation and dependency validation must be distinct. Simulation must eventually resolve feedback and stateful behavior.

## D-007 — NAND is the only primitive logic gate

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** NAND is the only primitive logic gate. Other logic gates are constructed from NAND and saved as packets. INPUT and OUTPUT are built-in signal-boundary components, not additional logic gates.
- **Context:** NAND is functionally complete and is intended to be the foundation from which users construct their own logic library.
- **Consequences:** The initial core needs a native NAND behavior plus input and output boundary behavior. AND, OR, NOT, XOR, and other gates are not hard-coded as primitive gates.

## D-008 — Output fan-out is allowed; each input has at most one driver

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** A single output port may drive multiple input ports. Each input port may have no more than one driver. Input-to-input, output-to-output, and multiple-driver input connections are invalid.
- **Context:** Branching/fan-out is essential for practical digital logic construction.
- **Consequences:** The circuit model and validator must support one-to-many signal distribution while enforcing a single driver per input. The implementation may initially store branches as individual edges; an explicit shared-net model remains an open representation choice.

### D-009 — Stable port identity and editable labels
**Status:** Accepted

Every port has a stable internal ID, a direction, and a user-visible label. Labels may be renamed without changing the port ID, so existing connections remain valid. Duplicate labels are permitted; users are responsible for choosing understandable labels.

### D-010 — Primitive port registry and packet interfaces
**Status:** Accepted

Primitive component ports are defined centrally by component type and are not duplicated on every component instance. Packet instances expose the public interface of the exact packet definition version they reference. Both resolve to the same `PortDefinition` shape.

### D-011 — Packet interface changes create versions
**Status:** Accepted

Renaming a packet's public interface port creates a new packet definition version. Existing versions and instances pinned to them remain unchanged. A packet's public interface port maps to an internal INPUT or OUTPUT boundary component port; the boundary component remains internally typed as INPUT or OUTPUT.


## D-009 — Manage packet definitions in memory before persistence

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** Implement packet registration, exact-version lookup, sequential version creation, dependency validation, cycle rejection, and dependency-height calculation in an in-memory `PacketManager` before adding disk persistence.
- **Context:** Nested packet composition and dependency behavior should be verified before choosing and implementing the final storage workflow.
- **Consequences:** The manager is the library lifecycle authority; storage will serialize and restore its definitions later. The user's preferred persistent layout is one JSON file per packet definition/version, not one monolithic definitions file.


# End of file: DECISIONS.md

# Start of file: Documakertion.py


import os

# Folder containing the files
folder = "C:/Users/Jastin/Documents/Programming/Python/AI/NAND_FACTORY_2_THE_REWORK/Documentation"

# Output file
output_file = "Documentation.md"

with open(output_file, "w", encoding="utf-8") as output:
    for filename in sorted(os.listdir(folder)):
        filepath = os.path.join(folder, filename)

        # Skip directories and the output file itself
        if not os.path.isfile(filepath):
            continue

        with open(filepath, "r", encoding="utf-8") as file:
            content = file.read()

        output.write(f"# Start of file: {filename}\n\n")
        output.write(content)
        output.write(f"\n\n# End of file: {filename}\n\n")

print(f"Successfully combined files into '{output_file}'!")


# End of file: Documakertion.py

# Start of file: Documentation.md

# Start of file: ARCHITECTURE.md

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


# End of file: ARCHITECTURE.md

# Start of file: CHANGELOG.md

## 2026-12-25 — Packet definition foundation

- Implemented packet definition and public interface models.
- Added interface generation from INPUT/OUTPUT boundary blocks, preserving labels and stable boundary-derived port IDs.
- Added packet dependency extraction using exact definition/version references.
- Added packet-definition validation and circuit snapshot creation.
- Added 9 packet-definition tests; full suite now passes 22 tests.
- Packet manager and persistence remain future work.

# NAND Factory 2.0 — Changelog

All notable project changes are recorded here, newest entries first. Keep entries concise and describe user-visible behavior, architecture, documentation, or tests that changed.

## 2026-12-25 — Confirmed primitive gate and branching rules

- Confirmed NAND as the only primitive logic gate; INPUT and OUTPUT are signal-boundary components.
- Confirmed output fan-out: one output may drive multiple inputs.
- Confirmed the single-driver rule: each input may have at most one driver.
- Updated architecture, decisions, roadmap, testing criteria, and handoff accordingly.
- Left the internal representation choice (individual edges versus explicit shared nets) open for the port/connection design discussion.

## 2026-12-25 — Initial architecture documentation

- Established the initial NAND Factory vision and hierarchical packet model.
- Documented primitive components, packet definitions, packet instances, ports, categories, and dependency references.
- Defined dependency height and its role in loading order.
- Recorded version-pinned packet references and explicit upgrades.
- Separated circuit structure, runtime state, and optional simulation snapshots.
- Distinguished valid circuit feedback from invalid circular packet dependencies.
- Created the initial roadmap, known-issues register, handoff, decisions log, and testing plan.
- No Python implementation or automated tests exist yet.

## Session: initial core model
- Confirmed duplicate packet interface labels are permitted.
- Confirmed public interface renaming creates a new packet definition version.
- Implemented port definitions/references, component types/instances, packet references, primitive component registry, packet-aware port lookup, circuit/connection structures, and structural validation.
- Added packet interface model and 13 passing unit tests.


## 2026-12-25 — In-memory packet manager

- Implemented `PacketManager` with registration, exact-version lookup, latest-version lookup, and sequential version creation.
- Added dependency existence checks, circular dependency rejection, and dependency-height calculation/validation.
- Added deep-copy boundaries around manager registration and retrieval.
- Added 9 packet-manager tests; full suite now passes 31 tests.
- Persistent JSON storage remains intentionally deferred until nested packet composition is verified.


# End of file: CHANGELOG.md

# Start of file: DECISIONS.md

# NAND Factory 2.0 — Architecture Decisions

This is a chronological record of important decisions and the reasoning behind them. Add new entries; do not silently rewrite historical decisions. If a decision is superseded, record a new decision that references the earlier one.

## Decision record format

- **ID:** Sequential identifier, e.g. `D-001`.
- **Status:** Proposed, Accepted, Superseded, or Rejected.
- **Date:** YYYY-MM-DD.
- **Decision:** What was chosen.
- **Context:** The problem being addressed.
- **Consequences:** Benefits, costs, and follow-up work.

---

## D-001 — Keep the core independent of the graphical interface

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** Circuit modeling and simulation must work without opening the UI and must not depend on a UI framework.
- **Context:** The engine needs to be testable, reusable, and reliable independently of presentation.
- **Consequences:** UI code consumes core interfaces; core code must not import or call UI modules.

## D-002 — Packet instances reference definitions instead of copying internals

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** A packet instance stores a definition reference and instance-specific information, not a copy of the packet's internal circuit.
- **Context:** Reuse and hierarchical composition are central to NAND Factory.
- **Consequences:** Definition lookup, version references, and dependency validation are core library responsibilities.

## D-003 — Use dependency height to order packet loading

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** Primitive components have height 0. A packet's height is one plus the maximum height of its direct packet dependencies. A packet with no packet dependencies has height 1.
- **Context:** Definitions must be available before dependent definitions are loaded.
- **Consequences:** Height is cached ordering metadata and must be checked against the actual dependency graph. It does not replace cycle detection or missing-dependency validation.

## D-004 — Pin packet references to exact definition versions

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** Packet instances and dependencies reference exact definition versions. Published versions are immutable; upgrades are explicit.
- **Context:** Silently changing a shared definition could unexpectedly alter existing circuits.
- **Consequences:** The library must retain referenced versions and provide a future explicit upgrade/migration workflow.

## D-005 — Separate circuit structure from runtime state

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** Definitions store structure. Runtime signal and memory state belongs to simulation instances. Each stateful packet instance has independent state.
- **Context:** Stateful circuits such as latches retain information, while reusable definitions must remain shared.
- **Consequences:** The simulator needs per-instance runtime state. Project reopening resets runtime state by default; snapshots remain a future option.

## D-006 — Permit feedback inside circuits, reject circular packet dependencies

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** Feedback connections within a circuit are valid. Cycles in the packet-definition dependency graph are invalid.
- **Context:** Cross-coupled NAND gates can form latches, but recursive packet definitions cannot be loaded safely under this model.
- **Consequences:** Circuit validation and dependency validation must be distinct. Simulation must eventually resolve feedback and stateful behavior.

## D-007 — NAND is the only primitive logic gate

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** NAND is the only primitive logic gate. Other logic gates are constructed from NAND and saved as packets. INPUT and OUTPUT are built-in signal-boundary components, not additional logic gates.
- **Context:** NAND is functionally complete and is intended to be the foundation from which users construct their own logic library.
- **Consequences:** The initial core needs a native NAND behavior plus input and output boundary behavior. AND, OR, NOT, XOR, and other gates are not hard-coded as primitive gates.

## D-008 — Output fan-out is allowed; each input has at most one driver

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** A single output port may drive multiple input ports. Each input port may have no more than one driver. Input-to-input, output-to-output, and multiple-driver input connections are invalid.
- **Context:** Branching/fan-out is essential for practical digital logic construction.
- **Consequences:** The circuit model and validator must support one-to-many signal distribution while enforcing a single driver per input. The implementation may initially store branches as individual edges; an explicit shared-net model remains an open representation choice.

### D-009 — Stable port identity and editable labels
**Status:** Accepted

Every port has a stable internal ID, a direction, and a user-visible label. Labels may be renamed without changing the port ID, so existing connections remain valid. Duplicate labels are permitted; users are responsible for choosing understandable labels.

### D-010 — Primitive port registry and packet interfaces
**Status:** Accepted

Primitive component ports are defined centrally by component type and are not duplicated on every component instance. Packet instances expose the public interface of the exact packet definition version they reference. Both resolve to the same `PortDefinition` shape.

### D-011 — Packet interface changes create versions
**Status:** Accepted

Renaming a packet's public interface port creates a new packet definition version. Existing versions and instances pinned to them remain unchanged. A packet's public interface port maps to an internal INPUT or OUTPUT boundary component port; the boundary component remains internally typed as INPUT or OUTPUT.


## D-009 — Manage packet definitions in memory before persistence

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** Implement packet registration, exact-version lookup, sequential version creation, dependency validation, cycle rejection, and dependency-height calculation in an in-memory `PacketManager` before adding disk persistence.
- **Context:** Nested packet composition and dependency behavior should be verified before choosing and implementing the final storage workflow.
- **Consequences:** The manager is the library lifecycle authority; storage will serialize and restore its definitions later. The user's preferred persistent layout is one JSON file per packet definition/version, not one monolithic definitions file.


# End of file: Documentation.md

# Start of file: HANDOFF.md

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


# End of file: HANDOFF.md

# Start of file: KNOWN_ISSUES.md

# NAND Factory 2.0 — Known Issues and Limitations

Record confirmed bugs, current limitations, and temporary workarounds here. Do not use this file as a general idea list; put future features in `ROADMAP.md`.

## Status definitions

- **Open:** Confirmed and unresolved.
- **Investigating:** Cause or scope is being examined.
- **Workaround:** A temporary workaround exists.
- **Resolved:** Fixed and verified; retain the record for history.

## Current entries

No confirmed implementation bugs have been recorded yet.

## Design limitations to resolve before the relevant milestone

These are open design questions, not confirmed software defects:

| Topic | Current limitation / question | Needed by |
|---|---|---|
| Feedback simulation | Evaluation and stable-state rules are not yet defined. | Stateful simulation |
| Signal uncertainty | Behavior for unresolved or conflicting signals is undecided. | Simulation |
| Version upgrades | Exact migration and compatibility workflow is not defined. | Packet library |
| Missing dependencies | Pending status is agreed, but recovery and UI behavior are not defined. | Library |
| Simulation snapshots | Optional persistence format is undecided. | Project persistence / simulation |

## Issue template

### [ISSUE-ID] Short description

- **Status:** Open
- **Discovered:** YYYY-MM-DD
- **Affected area:** Module or behavior
- **Expected behavior:**
- **Actual behavior:**
- **Reproduction steps:**
- **Workaround:**
- **Resolution / verification:**


## Packet definition implementation limitations

- `PacketDefinition` is a frozen dataclass, but its nested `Circuit` is mutable. `create_packet_definition` deep-copies the source circuit to create an isolated snapshot; consumers must treat published definitions as immutable.
- Boundary display labels are currently read from `Component.parameters["label"]`; there is not yet a UI or dedicated label-editing API.
- Persistent library storage is not implemented yet; packet definitions currently exist only in the in-memory manager.\n- Hierarchical simulation/flattening of nested packet instances is not implemented yet.\n- Packet definitions contain a mutable nested Circuit; manager deep-copy boundaries reduce accidental mutation but do not provide recursive immutability.


# End of file: KNOWN_ISSUES.md

# Start of file: ROADMAP.md

# NAND Factory 2.0 — Roadmap

**Status key:** Planned · In progress · Completed · Blocked

This roadmap tracks deliverables, not just ideas. Mark an item completed only when its acceptance criteria are met and tests pass.

## Phase 0 — Project definition

- [x] Establish the product vision and hierarchical packet concept.
- [x] Establish initial behavioral principles.
- [x] Create the documentation set.
- [ ] Review and approve open architectural questions.
- [ ] Define the initial core public interfaces.

## Phase 1 — Core circuit model

- [ ] Define port identity, direction, and interface rules.
- [ ] Define primitive component representation (NAND as the only primitive logic gate; INPUT/OUTPUT as boundary components).
- [ ] Define circuit and connection representation, including output fan-out and single-driver inputs.
- [ ] Implement circuit construction operations.
- [ ] Validate connection endpoints and port directions.
- [ ] Allow one output to drive multiple inputs.
- [ ] Reject inputs with multiple drivers.
- [ ] Add unit tests for circuit construction.

**Exit criteria:** A circuit can be built and validated without a GUI.

## Phase 2 — Basic simulation

- [ ] Define binary signal representation.
- [ ] Implement INPUT behavior.
- [ ] Implement NAND behavior.
- [ ] Implement OUTPUT observation.
- [ ] Test NAND truth table and simple connected circuits.

**Exit criteria:** Basic combinational circuits produce verified outputs.

## Phase 3 — Project persistence

- [ ] Define versioned project format.
- [ ] Serialize and deserialize circuit structure.
- [ ] Validate loaded data.
- [ ] Implement atomic saves where practical.
- [ ] Add save/load round-trip tests, including behavior equivalence.

**Exit criteria:** A circuit can be saved, loaded, and shown to behave identically.

## Phase 4 — Packet definitions and instances

- [x] Define packet interface metadata.
- [x] Convert a circuit into a packet definition and snapshot its circuit.
- [x] Validate public interface mappings to all INPUT/OUTPUT boundaries.
- [x] Extract exact packet dependency references.
- [x] Define packet instance references.
- [x] Implement in-memory library registration, exact-version lookup, latest-version lookup, and sequential version creation.
- [x] Validate exact dependencies, reject circular packet dependencies, and calculate dependency height.
- [ ] Test a NOT packet built from NAND and used in another circuit through hierarchical simulation.

**Exit criteria:** A packet can be reused hierarchically through a definition reference.

## Phase 5 — Library and dependencies

- [ ] Persist packet definitions independently from projects.
- [x] Implement dependency extraction and validation in the in-memory manager.
- [x] Calculate dependency height and validate it against exact dependencies.
- [ ] Load persisted definitions in dependency order.
- [x] Detect missing definitions and exact versions in the in-memory manager.
- [x] Reject circular packet dependencies in the in-memory manager.
- [ ] Implement categories and stable category IDs.

**Exit criteria:** A library can be loaded reliably and exposes only valid, available definitions.

## Phase 6 — Hierarchical simulation and state

- [ ] Simulate packet instances through their definitions.
- [ ] Ensure each stateful instance has independent runtime state.
- [ ] Define feedback evaluation and stable-state behavior.
- [ ] Implement a NAND latch test.
- [ ] Define reset behavior.
- [ ] Evaluate optional simulation snapshots.

**Exit criteria:** Hierarchical combinational and initial stateful circuits behave predictably.

## Phase 7 — Graphical interface

- [ ] Choose and document the UI framework.
- [ ] Build the application shell.
- [ ] Build the circuit canvas.
- [ ] Add component placement and selection.
- [ ] Add wire creation and editing.
- [ ] Add simulation controls and signal visualization.
- [ ] Add packet browser and category navigation.
- [ ] Add hierarchical packet inspection.

**Exit criteria:** The UI operates through established core and library interfaces.

## Later possibilities

- Truth-table generation.
- Packet import/export.
- Definition comparison and explicit upgrades.
- Simulation snapshots.
- Multi-bit buses.
- Registers, memory, arithmetic units, ALUs, and processor construction.

These are ideas, not commitments to implement them in the initial milestones.

## Initial core model
- [x] Define stable port IDs separately from editable labels.
- [x] Define primitive port registry and packet-aware port lookup.
- [x] Define individual connection structure and structural validation.
- [x] Add initial tests for fan-out, single-driver inputs, directions, and feedback.
- [ ] Implement packet library resolution and persistence.
- [ ] Validate packet interface-to-boundary mappings.


# End of file: ROADMAP.md

# Start of file: TESTING.md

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
└── test_dependencies.py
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


# End of file: TESTING.md



# End of file: Documentation.md

# Start of file: HANDOFF.md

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



# End of file: HANDOFF.md

# Start of file: KNOWN_ISSUES.md

# NAND Factory 2.0 — Known Issues and Limitations

Record confirmed bugs, current limitations, and temporary workarounds here. Do not use this file as a general idea list; put future features in `ROADMAP.md`.

## Status definitions

- **Open:** Confirmed and unresolved.
- **Investigating:** Cause or scope is being examined.
- **Workaround:** A temporary workaround exists.
- **Resolved:** Fixed and verified; retain the record for history.

## Current entries

No confirmed implementation bugs have been recorded yet.

## Design limitations to resolve before the relevant milestone

These are open design questions, not confirmed software defects:

| Topic | Current limitation / question | Needed by |
|---|---|---|
| Feedback simulation | Evaluation and stable-state rules are not yet defined. | Stateful simulation |
| Signal uncertainty | Behavior for unresolved or conflicting signals is undecided. | Simulation |
| Version upgrades | Exact migration and compatibility workflow is not defined. | Packet library |
| Missing dependencies | Pending status is agreed, but recovery and UI behavior are not defined. | Library |
| Simulation snapshots | Optional persistence format is undecided. | Project persistence / simulation |

## Issue template

### [ISSUE-ID] Short description

- **Status:** Open
- **Discovered:** YYYY-MM-DD
- **Affected area:** Module or behavior
- **Expected behavior:**
- **Actual behavior:**
- **Reproduction steps:**
- **Workaround:**
- **Resolution / verification:**


## Packet definition implementation limitations

- `PacketDefinition` is a frozen dataclass, but its nested `Circuit` is mutable. `create_packet_definition` deep-copies the source circuit to create an isolated snapshot; consumers must treat published definitions as immutable.
- Boundary display labels are currently read from `Component.parameters["label"]`; there is not yet a UI or dedicated label-editing API.
- Persistent library storage is not implemented yet; packet definitions currently exist only in the in-memory manager.\n- Hierarchical simulation/flattening of nested packet instances is not implemented yet.\n- Packet definitions contain a mutable nested Circuit; manager deep-copy boundaries reduce accidental mutation but do not provide recursive immutability.


# End of file: KNOWN_ISSUES.md

# Start of file: ROADMAP.md

# NAND Factory 2.0 — Roadmap

**Status key:** Planned · In progress · Completed · Blocked

This roadmap tracks deliverables, not just ideas. Mark an item completed only when its acceptance criteria are met and tests pass.

## Phase 0 — Project definition

- [x] Establish the product vision and hierarchical packet concept.
- [x] Establish initial behavioral principles.
- [x] Create the documentation set.
- [ ] Review and approve open architectural questions.
- [ ] Define the initial core public interfaces.

## Phase 1 — Core circuit model

- [ ] Define port identity, direction, and interface rules.
- [ ] Define primitive component representation (NAND as the only primitive logic gate; INPUT/OUTPUT as boundary components).
- [ ] Define circuit and connection representation, including output fan-out and single-driver inputs.
- [ ] Implement circuit construction operations.
- [ ] Validate connection endpoints and port directions.
- [ ] Allow one output to drive multiple inputs.
- [ ] Reject inputs with multiple drivers.
- [ ] Add unit tests for circuit construction.

**Exit criteria:** A circuit can be built and validated without a GUI.

## Phase 2 — Basic simulation

- [ ] Define binary signal representation.
- [ ] Implement INPUT behavior.
- [ ] Implement NAND behavior.
- [ ] Implement OUTPUT observation.
- [ ] Test NAND truth table and simple connected circuits.

**Exit criteria:** Basic combinational circuits produce verified outputs.

## Phase 3 — Project persistence

- [ ] Define versioned project format.
- [ ] Serialize and deserialize circuit structure.
- [ ] Validate loaded data.
- [ ] Implement atomic saves where practical.
- [ ] Add save/load round-trip tests, including behavior equivalence.

**Exit criteria:** A circuit can be saved, loaded, and shown to behave identically.

## Phase 4 — Packet definitions and instances

- [x] Define packet interface metadata.
- [x] Convert a circuit into a packet definition and snapshot its circuit.
- [x] Validate public interface mappings to all INPUT/OUTPUT boundaries.
- [x] Extract exact packet dependency references.
- [x] Define packet instance references.
- [x] Implement in-memory library registration, exact-version lookup, latest-version lookup, and sequential version creation.
- [x] Validate exact dependencies, reject circular packet dependencies, and calculate dependency height.
- [x] Test a NOT packet built from NAND and used in another circuit through hierarchical simulation.
- [x] Save packet definitions as individual JSON files.
- [x] Load definitions and resolve dependencies in dependency order.
- [x] Recalculate and verify cached dependency heights.
- [x] Report malformed files without blocking valid definitions.
- [x] Preserve unresolved definitions as pending.
- [x] Test JSON round trips and overwrite protection.
**Exit criteria:** A packet can be reused hierarchically through a definition reference.

## Phase 5 — Library and dependencies

- [ ] Persist packet definitions independently from projects.
- [x] Implement dependency extraction and validation in the in-memory manager.
- [x] Calculate dependency height and validate it against exact dependencies.
- [ ] Load persisted definitions in dependency order.
- [x] Detect missing definitions and exact versions in the in-memory manager.
- [x] Reject circular packet dependencies in the in-memory manager.
- [ ] Implement categories and stable category IDs.

**Exit criteria:** A library can be loaded reliably and exposes only valid, available definitions.

## Phase 6 — Hierarchical simulation and state

- [ ] Simulate packet instances through their definitions.
- [ ] Ensure each stateful instance has independent runtime state.
- [ ] Define feedback evaluation and stable-state behavior.
- [ ] Implement a NAND latch test.
- [ ] Define reset behavior.
- [ ] Evaluate optional simulation snapshots.

**Exit criteria:** Hierarchical combinational and initial stateful circuits behave predictably.

## Phase 7 — Graphical interface

- [ ] Choose and document the UI framework.
- [ ] Build the application shell.
- [ ] Build the circuit canvas.
- [ ] Add component placement and selection.
- [ ] Add wire creation and editing.
- [ ] Add simulation controls and signal visualization.
- [ ] Add packet browser and category navigation.
- [ ] Add hierarchical packet inspection.

**Exit criteria:** The UI operates through established core and library interfaces.

## Later possibilities

- Truth-table generation.
- Packet import/export.
- Definition comparison and explicit upgrades.
- Simulation snapshots.
- Multi-bit buses.
- Registers, memory, arithmetic units, ALUs, and processor construction.

These are ideas, not commitments to implement them in the initial milestones.

## Initial core model
- [x] Define stable port IDs separately from editable labels.
- [x] Define primitive port registry and packet-aware port lookup.
- [x] Define individual connection structure and structural validation.
- [x] Add initial tests for fan-out, single-driver inputs, directions, and feedback.
- [ ] Implement packet library resolution and persistence.
- [ ] Validate packet interface-to-boundary mappings.


# End of file: ROADMAP.md

# Start of file: TESTING.md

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



# End of file: TESTING.md

