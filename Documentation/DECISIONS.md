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