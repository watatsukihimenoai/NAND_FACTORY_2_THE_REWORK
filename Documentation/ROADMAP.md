# NAND Factory 2.0 — Roadmap

**Last updated:** 2026-12-26

**Status key:** Planned · In progress · Completed · Blocked

This roadmap tracks deliverables, not just ideas. Mark an item completed only when its acceptance criteria are met and tests pass.

## Phase 0 — Project definition

- [x] Establish the product vision and hierarchical packet concept.
- [x] Establish initial behavioral principles.
- [x] Create the documentation set.
- [x] Define the initial core public interfaces.
- [x] Establish NAND as the only primitive logic gate.
- [x] Establish output fan-out and single-driver input rules.
- [x] Establish stable port identities independent of display labels.
- [x] Establish exact packet version references.

**Exit criteria:** The architecture and initial data contracts are established.

## Phase 1 — Core circuit model

- [x] Define port identity, direction, and interface rules.
- [x] Define primitive component representation.
- [x] Define circuit and connection representation.
- [x] Implement circuit construction operations.
- [x] Validate connection endpoints and port directions.
- [x] Allow one output to drive multiple inputs.
- [x] Reject inputs with multiple drivers.
- [x] Add unit tests for circuit construction.
- [x] Add primitive component port registry.
- [x] Add packet-aware port lookup.
- [x] Add component rotation data.
- [x] Add port-side orientation and rotation helpers.

**Exit criteria:** A circuit can be built and validated without a GUI.

## Phase 2 — Basic simulation

- [x] Define three-valued signal representation.
- [x] Implement INPUT behavior.
- [x] Implement NAND behavior.
- [x] Implement OUTPUT observation.
- [x] Test NAND truth table and simple connected circuits.
- [x] Implement combinational topological evaluation.
- [x] Detect unsupported combinational loops.
- [x] Track simulation signals and output values.

**Exit criteria:** Basic combinational circuits produce verified outputs.

## Phase 3 — Packet definitions and instances

- [x] Define packet interface metadata.
- [x] Convert a circuit into a packet definition and snapshot its circuit.
- [x] Generate public interfaces from INPUT/OUTPUT boundary components.
- [x] Preserve stable boundary-derived public port IDs.
- [x] Preserve editable public interface labels.
- [x] Extract exact packet dependency references.
- [x] Define packet instance references.
- [x] Implement packet registration.
- [x] Implement exact-version lookup.
- [x] Implement latest-version lookup.
- [x] Implement sequential version creation.
- [x] Validate exact dependencies.
- [x] Reject circular packet dependencies.
- [x] Calculate dependency height.
- [x] Add packet definition tests.
- [x] Test nested packet composition.

**Exit criteria:** Packet definitions can be created, registered, and resolved through exact references.

## Phase 4 — Persistent packet library

- [x] Define one JSON file per packet definition version.
- [x] Implement packet definition serialization.
- [x] Implement packet definition deserialization.
- [x] Implement atomic definition saves.
- [x] Prevent overwriting existing definition versions.
- [x] Load definitions from a shared directory.
- [x] Load definitions in dependency-height order.
- [x] Report loaded definitions, errors, pending definitions, and warnings.
- [x] Integrate library loading into application startup.
- [x] Save a circuit as a persistent packet definition.
- [ ] Verify category membership is fully independent of packet definitions.
- [ ] Complete category organization and membership behavior.

**Exit criteria:** The packet library can be loaded reliably and exposes available definitions.

## Phase 5 — Hierarchical simulation

- [x] Simulate packet instances through their definitions.
- [x] Resolve exact packet versions during evaluation.
- [x] Propagate nested packet inputs and outputs.
- [x] Preserve independent nested component state.
- [ ] Ensure all stateful packet instances have independent runtime state.
- [ ] Define feedback evaluation and stable-state behavior.
- [ ] Implement a NAND latch test.
- [ ] Define reset behavior.
- [ ] Evaluate optional simulation snapshots.

**Exit criteria:** Hierarchical combinational circuits behave predictably, followed by initial stateful circuits.

## Phase 6 — Initial graphical editor

- [x] Build the application shell.
- [x] Build the circuit canvas.
- [x] Add component placement and selection.
- [x] Add component deletion.
- [x] Add wire creation and editing.
- [x] Add temporary wire drawing while connecting.
- [x] Reject invalid connections.
- [x] Prevent multiple wires from driving the same input.
- [x] Allow disconnecting existing wires.
- [x] Add simulation signal visualization.
- [x] Add saving the current circuit as a packet.
- [x] Add packet browser foundation.
- [ ] Complete category browsing and membership interaction.
- [ ] Add hierarchical packet inspection.

**Exit criteria:** The graphical editor operates through the established core and library interfaces.

## Phase 7 — Component geometry and rotation interaction

### Geometry

- [ ] Establish centralized component geometry constants.
- [ ] Add predetermined minimum component dimensions.
- [ ] Scale width according to display name length.
- [ ] Add text wrapping and corresponding height growth.
- [ ] Account for left-facing and right-facing ports in component height.
- [ ] Account for top-facing and bottom-facing ports in component width.
- [ ] Enforce minimum port separation.
- [ ] Distribute ports evenly when extra edge space is available.
- [ ] Distribute each side independently.
- [ ] Preserve interface order within each side.
- [ ] Support all four port orientations.

### Rotation interaction

- [x] Store component rotation.
- [x] Rotate port sides according to component rotation.
- [x] Derive packet interface orientation from boundary component rotation.
- [x] Persist component rotation and interface side.
- [ ] Add Q keyboard rotation.
- [ ] Add E keyboard rotation.
- [ ] Add small Q/E controls near the selected component.
- [ ] Update component geometry and wire endpoints after rotation.
- [ ] Verify nested packet instance rotation.

**Exit criteria:** Components resize correctly and can be rotated interactively without breaking their connections or interfaces.

## Phase 8 — Component labels and properties

- [ ] Display actual component type names by default.
- [ ] Add editable custom display labels.
- [ ] Visually distinguish custom labels from component type names.
- [ ] Add compact right-click properties popup.
- [ ] Add editable description field.
- [ ] Restore the original type name when the custom label is empty.
- [ ] Hide properties by default.
- [ ] Close the popup when focus moves elsewhere.
- [ ] Preserve internal custom labels when saving a circuit as a packet.
- [ ] Use INPUT/OUTPUT custom labels as public packet interface labels.
- [ ] Reveal port labels on hover.

**Exit criteria:** Components have compact, editable presentation properties without changing their logical identity.

## Phase 9 — Camera, workspace, and grid

- [ ] Implement middle-mouse camera panning.
- [ ] Implement left-mouse panning when no component is selected.
- [ ] Implement mouse-wheel zoom.
- [ ] Center zoom around the cursor.
- [ ] Keep circuit world coordinates independent of camera transformations.
- [ ] Add centralized grid interval setting.
- [ ] Use 10 units as the default grid interval.
- [ ] Add Shift-based snapping.
- [ ] Snap new component placement.
- [ ] Snap component movement.
- [ ] Snap camera movement.
- [ ] Add translucent placement preview while Shift is held.
- [ ] Use actual component geometry and ports in the preview.

**Exit criteria:** The workspace supports large circuits with predictable camera movement and grid-based placement.

## Phase 10 — Project persistence

- [ ] Define a versioned project format.
- [ ] Serialize circuit structure.
- [ ] Preserve exact packet references.
- [ ] Restore component position, rotation, and instance properties.
- [ ] Validate loaded data.
- [ ] Implement atomic saves where practical.
- [ ] Add save/load round-trip tests.
- [ ] Verify simulation behavior before and after loading is equivalent.

**Exit criteria:** A circuit project can be saved, loaded, and shown to behave identically.

## Later possibilities

- Truth-table generation.
- Packet import/export.
- Definition comparison and explicit upgrades.
- Simulation snapshots.
- Multi-bit buses.
- Manual port arrangement in a dedicated chip editor.
- Registers, memory, arithmetic units, ALUs, and processor construction.
- Separating packet metadata and circuit data into different files.
- User-configurable editor geometry and grid settings.

These are ideas, not commitments to implement them in the initial milestones.