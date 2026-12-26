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
