# NAND Factory 2.0 — Architecture Decisions

This is a chronological record of important decisions and the reasoning behind them.

Add new entries rather than silently rewriting historical decisions. If a decision is superseded, record a new decision that references the earlier one.

## Decision record format

- **ID:** Sequential identifier.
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
- **Consequences:** Definition lookup, version references, and dependency validation are library responsibilities.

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
- **Consequences:** The library must retain referenced versions and provide an explicit upgrade/migration workflow.

## D-005 — Separate circuit structure from runtime state

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** Definitions store structure. Runtime signal and memory state belongs to simulation instances. Each stateful packet instance has independent state.
- **Context:** Stateful circuits such as latches retain information, while reusable definitions must remain shared.
- **Consequences:** The simulator needs per-instance runtime state. Simulation snapshots remain a future option.

## D-006 — Permit feedback in circuit structure, reject circular packet dependencies

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** Feedback connections within a circuit are structurally valid. Cycles in the packet-definition dependency graph are invalid.
- **Context:** Cross-coupled NAND gates can form latches, but recursive packet definitions cannot be loaded safely under this model.
- **Consequences:** Circuit validation and dependency validation must be distinct. The current simulator rejects combinational loops it cannot evaluate topologically. Stable-state feedback simulation is future work.

## D-007 — NAND is the only primitive logic gate

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** NAND is the only primitive logic gate. Other logic gates are constructed from NAND and saved as packets. INPUT and OUTPUT are built-in signal-boundary components, not additional logic gates.
- **Context:** NAND is functionally complete and is intended to be the foundation of the user's logic library.
- **Consequences:** The initial core needs native NAND behavior plus input and output boundary behavior. AND, OR, NOT, XOR, and other gates are not hard-coded as primitive gates.

## D-008 — Output fan-out is allowed; each input has at most one driver

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** A single output port may drive multiple input ports. Each input port may have no more than one driver. Input-to-input, output-to-output, and multiple-driver input connections are invalid.
- **Context:** Branching/fan-out is essential for practical digital logic construction.
- **Consequences:** The circuit model and validator support one-to-many signal distribution while enforcing a single driver per input. The implementation stores branches as individual edges.

## D-009 — Stable port identity and editable labels

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** Every port has a stable internal ID, a direction, and a user-visible label. Labels may be renamed without changing the port ID. Duplicate labels are permitted.
- **Context:** Display labels should remain understandable and editable without invalidating connections.
- **Consequences:** Connections use stable port IDs rather than labels.

## D-010 — Primitive port registry and packet interfaces

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** Primitive component ports are defined centrally by component type and are not duplicated on every component instance. Packet instances expose the public interface of the exact packet definition version they reference.
- **Context:** Primitive and packet components need a consistent port lookup model.
- **Consequences:** Both primitive and packet ports resolve to the same `PortDefinition` shape.

## D-011 — Packet interface changes create versions

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** Renaming a packet's public interface port creates a new packet definition version. Existing versions and instances pinned to them remain unchanged.
- **Context:** A packet's public interface is part of its reusable contract.
- **Consequences:** A public interface port maps to an internal INPUT or OUTPUT boundary component port. The boundary component remains internally typed as INPUT or OUTPUT.

## D-012 — Manage packet definitions in memory before persistence

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** Implement packet registration, exact-version lookup, sequential version creation, dependency validation, cycle rejection, and dependency-height calculation in an in-memory `PacketManager` before adding disk persistence.
- **Context:** Nested packet composition and dependency behavior needed to be verified before finalizing the storage workflow.
- **Consequences:** The manager became the library lifecycle authority. This initial milestone was completed before persistent library storage was introduced.

## D-013 — Store each packet definition version in its own JSON file

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** Store packet definitions as individual JSON files in one shared definitions directory.
- **Context:** Packet circuits can grow considerably, and a single monolithic definitions file would become cumbersome.
- **Consequences:** A definition version is stored using a version-specific filename, such as `<id>.v1.json`. The loader discovers and validates definitions from the shared directory. Existing versions are not overwritten.

## D-014 — Keep category organization independent of packet definitions

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** Category membership is library organization metadata, separate from packet definition versions.
- **Context:** Moving a packet between categories should not alter its implementation or create a new version.
- **Consequences:** Category data is stored separately from packet definitions. Initial membership is exclusive, but the data model should remain extensible to multiple categories. Uncategorized packets remain accessible.

## D-015 — Boundary labels become packet public interface labels

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** The editable labels of INPUT and OUTPUT boundary components become the public interface labels when a circuit is saved as a packet.
- **Context:** Users should be able to choose meaningful names for the ports exposed by their packets.
- **Consequences:** Public interface labels can differ from internal component or port names. Stable boundary-derived IDs preserve identity independently of labels.

## D-016 — Rotate components as a whole

- **Status:** Accepted
- **Date:** 2026-12-26
- **Decision:** Components rotate as complete units, including their ports. Rotation is stored on the component rather than as independent port rotation.
- **Context:** Component orientation should be intuitive and consistent in the editor.
- **Consequences:** Rotation is represented in multiples of 90 degrees. Q rotates counterclockwise and E rotates clockwise. Port sides are transformed using the component's rotation.

## D-017 — Packet interface orientation comes from boundary orientation

- **Status:** Accepted
- **Date:** 2026-12-26
- **Decision:** The rotation of an internal INPUT or OUTPUT boundary component determines the corresponding public packet interface side.
- **Context:** Users should control packet interface orientation by rotating the boundary components in the circuit they are constructing.
- **Consequences:** Packet interface orientation is fixed for each saved packet version. Rotating a packet instance in a parent circuit rotates its exposed ports without modifying the referenced definition.

## D-018 — Establish minimum component dimensions and adaptive geometry

- **Status:** Accepted
- **Date:** 2026-12-26
- **Decision:** Components have a predetermined minimum size, even when they have no inputs or outputs. Their dimensions grow according to label length, port count, port sides, and required spacing.
- **Context:** Components must remain visually consistent while accommodating different interfaces.
- **Consequences:** Minimum port separation is a lower bound. Ports distribute evenly when more edge space is available. Geometry constants are centralized and configurable in code initially.

## D-019 — Keep component properties hidden by default

- **Status:** Accepted
- **Date:** 2026-12-26
- **Decision:** Component properties should not occupy permanent workspace space. They are accessed through a compact right-click interaction.
- **Context:** The circuit itself should remain the main visual focus.
- **Consequences:** The editor will use a small contextual properties popup. Custom labels and descriptions belong to component instance presentation data, not component type identity.

## D-020 — Use a world-coordinate camera and configurable grid snapping

- **Status:** Accepted
- **Date:** 2026-12-26
- **Decision:** Circuit coordinates remain stable independently of camera panning and zoom. Shift enables snapping to a configurable grid.
- **Context:** The editor needs to support larger circuits without tying circuit structure to screen coordinates.
- **Consequences:** The initial grid interval is 10 units. Snapping applies to component placement, component movement, and camera movement. The camera supports cursor-centered zoom and drag panning.