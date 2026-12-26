# NAND Factory 2.0 — Architecture

**Status:** Active architecture
**Last updated:** 2026-12-26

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
9. **Stable identity:** Internal IDs must remain independent of editable display labels.
10. **Presentation separation:** Visual properties must not change the logical identity of components or ports.

## 3. Conceptual hierarchy

- **Primitive components:** `NAND` is the only primitive logic gate. `INPUT` and `OUTPUT` are built-in boundary/interface components that introduce and expose signals; they are not additional logic gates.
- **Packets:** User-created reusable circuit definitions, such as `NOT`, `AND`, `OR`, and `XOR`. Other logic gates can be constructed from NAND.
- **Higher-level circuits:** Packets composed from other packets, such as adders, multiplexers, registers, and eventually larger systems.

There is no fixed maximum hierarchy depth.

## 4. Core domain concepts

### 4.1 Ports

Ports are explicit parts of a component or packet interface.

Each port has:
- A stable internal ID.
- A direction (`INPUT` or `OUTPUT`).
- An editable display label.
- An orientation side.

Port labels are presentation information. Connections identify ports using stable IDs, not display names.

Duplicate labels are permitted.

Primitive component port definitions are stored centrally in the component registry. Component instances do not duplicate those definitions.

Packet components resolve their ports from the public interface of the exact packet definition version they reference.

### 4.2 Circuit

A circuit is a collection of component instances and connections.

It describes structure, not current simulation values.

The circuit model can be constructed and validated without opening the graphical interface.

### 4.3 Components

A component instance has:
- A unique instance ID.
- A component type.
- A position.
- An optional packet definition reference.
- Instance-specific parameters.
- A rotation value.

The component's logical type and identity are independent of its visual label.

Primitive component ports are resolved from the component registry. Packet component ports are resolved from the exact referenced packet definition.

Component rotation is stored separately from port identity and port definitions. Rotation is normalized to multiples of 90 degrees.

### 4.4 Connections and branching

Connections carry a logical signal from an output port to an input port.

The current representation uses individual source-to-destination connections.

Rules:
- An output may drive multiple input ports.
- An input may have at most one driver.
- Multiple outputs may not drive the same input.
- Input-to-input connections are invalid.
- Output-to-output connections are invalid.
- Every connection identifies its source and destination using component and port IDs.

All branches from one output carry the same logical signal.

The circuit model permits feedback connections structurally. This does not mean the current simulator can resolve every feedback circuit.

### 4.5 Primitive components

The primitive component types are:
- `INPUT`
- `NAND`
- `OUTPUT`

`NAND` is the only primitive logic gate.

`INPUT` and `OUTPUT` are boundary components used to introduce and expose signals.

Primitive ports are defined centrally by component type.

Primitive components have dependency height 0.

### 4.6 Packet definitions

A packet definition is a reusable, versioned circuit definition.

It contains:
- Stable definition ID.
- Definition version.
- Name and descriptive metadata.
- Public input and output interface.
- Internal component instances.
- Internal connections.
- Direct dependency references, including exact versions.
- Dependency-height metadata.

A packet definition owns its internal circuit structure. It does not embed copies of the internal circuits of its dependencies.

Published versions are treated as immutable. Changes to a packet's implementation or public interface require a new version.

### 4.7 Packet instances

A packet instance is a component placed in another circuit.

It contains:
- A unique instance ID.
- A reference to an exact definition ID and version.
- Position and presentation metadata.
- Component rotation.
- Instance-specific runtime state when required.

It does not contain the referenced definition's internal implementation.

The referenced packet definition determines the instance's available ports.

### 4.8 Categories

Categories organize packet definitions independently of packet definitions themselves.

A category has:
- A stable category ID.
- A display name.
- Membership information referencing packet definition IDs.

Category names are not identifiers.

Renaming or reorganizing a category must not require changing packet definitions.

The initial user-facing behavior is exclusive membership: a packet belongs to at most one category at a time. The data model should not make future multiple-category membership difficult.

Moving a packet between categories must not create a new packet version. Uncategorized packets must remain accessible.

Category membership belongs to library organization metadata, not to the immutable packet definition.

### 4.9 Runtime state

Circuit structure and runtime state are separate.

- **Structure:** components, ports, references, and connections.
- **Runtime state:** current signal values and memory held by stateful elements.
- **Persistent simulation snapshot:** an optional saved representation of runtime state, separate from the circuit definition.

Each instance of a stateful packet must have independent state, even when multiple instances reference the same packet definition.

The current simulation state tracks port signals, component state, and observed output values.

## 5. Port identity and packet interfaces

### 5.1 Primitive ports

Primitive ports are defined centrally by component type:

- `INPUT` exposes one output port.
- `OUTPUT` exposes one input port.
- `NAND` exposes two input ports and one output port.

A component instance does not store a duplicate copy of these definitions.

### 5.2 Packet public interfaces

A packet's public interface is generated from its internal boundary components.

- Every internal `INPUT` boundary component becomes a public packet input.
- Every internal `OUTPUT` boundary component becomes a public packet output.

Each public interface port maps to a specific internal boundary component and port.

Public port IDs derive from stable boundary identities. Changing a display label does not change the port ID.

Public labels may differ from internal component or port names. Duplicate public labels are allowed.

### 5.3 Boundary labels

The visible labels of `INPUT` and `OUTPUT` boundary components are editable.

When a circuit is saved as a packet, those labels become the public interface labels of the resulting packet version.

Internal boundary component types remain `INPUT` and `OUTPUT`. Their internal port identities remain stable.

Changing a public interface label requires creating a new packet version. Existing versions remain unchanged.

## 6. Component orientation

### 6.1 Rotation model

Every component has a rotation value in multiples of 90 degrees.

The component rotates as a whole. Its ports rotate with it.

Rotation is not stored as an independent property of each port.

The intended editor controls are:
- `Q`: rotate counterclockwise.
- `E`: rotate clockwise.

The graphical rotation controls are intended to appear near the selected component.

### 6.2 Port sides

Port orientation uses four sides:

- `LEFT`
- `TOP`
- `RIGHT`
- `BOTTOM`

A port's effective side is determined by its defined side and the rotation of its owning component.

### 6.3 Boundary orientation

At zero rotation:

- An internal `INPUT` boundary component has its internal output facing right. Its public packet input faces left.
- An internal `OUTPUT` boundary component has its internal input facing left. Its public packet output faces right.

Rotating a boundary component changes the corresponding public packet interface orientation.

### 6.4 Nested packet rotation

A packet definition stores its public interface orientation for that version.

When a packet instance is rotated in another circuit, its exposed ports rotate with the instance.

When the containing circuit is saved as a packet, the resulting public interface must reflect the combined orientation of the nested packet instance and its referenced definition.

## 7. Dependency model and loading

A packet's direct dependencies are the packet definitions referenced by its internal instances.

Primitive components are not packet dependencies.

Dependency height is defined as:

`height(packet) = 1 + max(height(each direct packet dependency))`

A packet with no packet dependencies has height 1. Primitive components have height 0.

The library loader uses dependency height to make lower-height dependencies available before loading dependent definitions.

Height is ordering metadata, not a replacement for validating the actual dependency graph.

Loading must validate:
- Every referenced definition and exact version exists.
- Required interfaces and port identities are compatible.
- Dependency metadata is consistent.
- The packet dependency graph contains no cycles.

Definitions with unavailable dependencies should be reported as pending or unavailable with useful diagnostics rather than crashing the application.

Feedback connections inside a circuit are not packet dependency cycles.

## 8. Definition versioning

Packet definitions are versioned.

Existing versions are treated as immutable once published and referenced by other definitions or projects.

Creating an improved implementation produces a new version rather than silently changing the meaning of an existing one.

Existing instances continue to reference their pinned version.

Upgrading an instance or a parent definition to a newer version is an explicit operation and must validate interface compatibility.

The packet manager enforces sequential versions for a definition ID.

## 9. Simulation

### 9.1 Signal values

The simulator uses three-valued signals:

- `0`
- `1`
- `None` (unknown)

### 9.2 Primitive behavior

The NAND truth table is:

| A | B | NAND |
|---|---|---|
| 0 | 0 | 1 |
| 0 | 1 | 1 |
| 1 | 0 | 1 |
| 1 | 1 | 0 |

Unknown values propagate according to NAND logic:

- If either input is `0`, the output is `1`.
- If both inputs are `1`, the output is `0`.
- Otherwise, the output is unknown.

`INPUT` components introduce externally supplied values.

`OUTPUT` components observe incoming values.

### 9.3 Hierarchical simulation

Packet instances are evaluated through their referenced definitions.

The simulator resolves the exact packet definition version, evaluates its internal circuit, propagates its input values, and exposes its output values to the containing circuit.

Nested packet instances retain their own component state.

### 9.4 Feedback limitations

The circuit model allows feedback connections, but the current simulator evaluates combinational circuits using topological ordering.

Combinational loops that cannot be topologically evaluated raise a `CombinationalLoopError`.

Stable-state resolution for feedback circuits such as cross-coupled NAND latches is future work.

Structural feedback validation must remain separate from packet dependency-cycle validation.

## 10. Storage

Project storage and library storage are separate concerns.

### 10.1 Packet library storage

Packet definitions are stored independently from project circuits.

The current layout stores one JSON file per packet definition version:

```text
saves/
└── library/
    ├── categories.json
    └── definitions/
        ├── <definition-id>.v1.json
        ├── <definition-id>.v2.json
        └── ...
```

The exact definition ID and version are represented in the filename and stored data.

The library loader discovers definitions, validates them, and orders loading by dependency height.

Writes are atomic where practical. Existing definition versions are not overwritten.
### 10.2 Stored component data
Component serialization includes component identity, type, position, packet reference where applicable, parameters, and rotation.

Older stored data without a rotation value uses the default orientation.

Port definitions and packet interfaces preserve their side information.
### 10.3 Category storage
Category organization is stored separately from packet definition files.

Category changes must not modify packet definition versions.
### 10.4 Project storage
Project circuit persistence remains a separate concern from packet library persistence.

Projects should store packet references rather than duplicate packet internals.

A project format should be versioned and validated when project persistence is implemented.
## 11. Module responsibilities
Core
- core/ports.py: Port identities, directions, sides, and port definitions.
- core/components.py: Primitive component types and component-instance modeling.
- core/component_registry.py: Central primitive port definitions and packet-aware port lookup support.
- core/circuit.py: Circuit structure, components, and connections.
- core/validation.py: Structural validation of circuits and connections.
- core/simulation.py: Simulation evaluation and runtime state. No UI dependencies.
Library
- library/definitions.py: Packet definition model, boundary-to-interface generation, dependency extraction, and packet-definition validation.
- library/packet_manager.py: Definition lookup, creation, registration, version management, and dependency resolution.
- library/categories.py: Category organization and membership.
- library/library_storage.py: Packet definition persistence and library loading.
Interface
- interface/app.py: Application lifecycle and coordination.
- interface/canvas.py: Circuit visualization and drawing.
- interface/interactions.py: User interaction behavior.
- interface/packet_browser.py: Packet and category browsing.
- interface/toolbar.py: Main editor controls.
The interface consumes core and library functionality. Core modules must not depend on interface modules.

## 12. Graphical editor

### 12.1 Components
Components are drawn as compact blocks.

Their actual component type name is visible by default.

A custom display label may override the visible label without changing the underlying component type.

Properties should be hidden by default and accessed through a compact right-click interaction.

### 12.2 Ports
Inputs are represented by small triangular indicators.

Their visual state changes according to the signal:
- Black: inactive/low.
- Green: active/high.
Outputs are represented by small dots.

Hovering over a port reveals its label.

### 12.3 Connections
Connections are drawn as wires.

The user can drag from an output dot to an input triangle to create a connection.

The editor displays a temporary wire during dragging.

Invalid connections are rejected.

Existing wires can be disconnected through the editor.

### 12.4 Component geometry
The agreed geometry system uses a predetermined minimum component size, including components with no ports.

Component size grows according to:
- Display name length.
- Number of ports.
- Port orientation.
- Required port spacing.
Long display names may wrap, increasing component height.

Ports on the left and right contribute to required component height.

Ports on the top and bottom contribute to required component width.

Minimum port separation is a lower bound, not a fixed spacing. When more edge space is available, ports are distributed evenly along that edge.

Each side distributes its ports independently while preserving interface order within that side.

Geometry constants should initially be centralized in code.

### 12.5 Camera and grid
Agreed editor behavior:
- Middle-mouse drag pans the workspace.
- Left-mouse drag pans when no component is selected.
- Mouse wheel zooms around the cursor.
- Shift enables grid snapping.
- The default grid interval is 10 units.
- Shift snapping applies to component placement, component movement, and camera movement.
- A placement preview shows the snapped component geometry while Shift is held.
Circuit world coordinates remain independent of camera movement and zoom.

## 13. Current implementation boundaries
Implemented and tested:
- Core circuit and port models.
- Primitive component registry.
- Structural circuit validation.
- NAND simulation using three-valued signals.
- Hierarchical packet simulation.
- Packet definition creation and version management.
- Exact packet reference resolution.
- Dependency validation and loading order.
- Per-version JSON packet storage.
- Live graphical signal visualization.
- Wire creation and disconnection.
- Component deletion.
- Saving circuits as packets.
- Component rotation data and packet interface orientation persistence.
Agreed but not yet fully implemented:
- Complete component geometry and automatic port distribution.
- Interactive Q/E rotation controls.
- Compact right-click component properties.
- Custom component display labels.
- Camera panning and cursor-centered zoom.
- Grid snapping and placement preview.
- Fully independent category membership metadata.
- Stable-state feedback simulation.
- Project save/load workflow.

## 14. Future design questions
- Exact feedback evaluation and stable-state rules.
- Stateful simulation scheduling and reset behavior.
- Simulation snapshot format.
- Explicit packet version upgrade workflow.
- Packet deletion and deprecation behavior.
- Project portability and library dependency bundling.
- Multi-bit buses.
- Whether packet definition metadata and internal circuit data should eventually be stored in separate files.