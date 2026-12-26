
### `Documentation/CHANGELOG.md`

```md
# NAND Factory 2.0 — Changelog

All notable project changes are recorded here, newest entries first.

Entries describe implementation, user-visible behavior, architecture, or tests that changed.

---

## 2026-12-26 — Component rotation and packet interface orientation

- Added component rotation to the component data model.
- Rotation is stored independently of port identity.
- Added four port sides: LEFT, TOP, RIGHT, and BOTTOM.
- Added side-rotation and opposite-side helpers.
- Packet public interface orientation is derived from the orientation of its internal boundary components.
- Rotated component data and port-side information are serialized and restored.
- Added backward-compatible defaults for stored data without rotation or side information.
- Added component rotation tests.
- User verified the tests successfully.

## 2026-12-26 — Graphical editor connection interactions

- Implemented output-to-input drag connections.
- Added temporary wire drawing during connection dragging.
- Rejected invalid connection directions.
- Enforced one driver per input.
- Added wire disconnection through the editor.
- Added component selection and deletion.
- Deleting a component also removes its attached connections.
- Added live simulation signal visualization.
- Input and output states update visually during simulation.
- User manually verified the interactions.

## 2026-12-26 — Hierarchical packet simulation

- Added recursive evaluation of packet instances.
- Packet instances resolve their exact referenced definition versions.
- Added propagation of nested packet inputs and outputs.
- Preserved independent nested component state.
- Added component deletion and simulation-state cleanup.
- User manually verified hierarchical simulation behavior.

## 2026-12-26 — Persistent packet library

- Added persistent packet definition storage.
- Packet definitions are stored as individual JSON files, one per definition version.
- Added dependency-height-based library loading.
- Added library load reporting for loaded definitions, errors, pending definitions, and warnings.
- Added atomic definition saves and overwrite protection.
- Integrated library loading into application startup.
- Saving a circuit as a packet now persists and registers the new definition.
- User manually verified packet saving and loading.

## 2026-12-25 — Packet categories foundation

- Added category-related library functionality and packet browsing work.
- Established the intended separation between packet definitions and category organization.
- Confirmed that moving a packet between categories must not create a new packet version.
- Confirmed that packets initially belong to at most one category.
- The category data model should remain extensible to multiple memberships.
- Further work is required to ensure category membership is fully independent of immutable packet definitions.

## 2026-12-25 — Nested packet composition tests

- Added NAND-based NOT packet integration coverage.
- Added AND composition using a NOT packet instance.
- Added OR composition using two NOT packet instances.
- Added a combined parent packet containing AND and OR instances.
- Verified exact dependency references and three-level dependency heights.
- Verified packet interface lookup and preservation of older definition versions.
- Verified structural composition of nested packet definitions.

## 2026-12-25 — JSON packet persistence

- Added JSON persistence for versioned packet definitions.
- Added dependency-aware library loading.
- Added atomic packet file writes and overwrite protection.
- Added diagnostics for malformed files, missing dependencies, and version gaps.
- Added automated persistence and loading tests.

## 2026-12-25 — Packet definition foundation

- Implemented packet definition and public interface models.
- Added interface generation from INPUT/OUTPUT boundary blocks.
- Preserved boundary labels and stable boundary-derived port IDs.
- Added packet dependency extraction using exact definition/version references.
- Added packet-definition validation and circuit snapshot creation.

## 2026-12-25 — In-memory packet manager

- Implemented `PacketManager`.
- Added registration, exact-version lookup, latest-version lookup, and sequential version creation.
- Added dependency existence checks.
- Added circular packet dependency rejection.
- Added dependency-height calculation and validation.
- Added deep-copy boundaries around manager registration and retrieval.

## 2026-12-25 — Confirmed primitive gate and branching rules

- Confirmed NAND as the only primitive logic gate.
- Confirmed INPUT and OUTPUT as signal-boundary components.
- Confirmed output fan-out: one output may drive multiple inputs.
- Confirmed the single-driver rule: each input may have at most one driver.
- Confirmed that input-to-input and output-to-output connections are invalid.

## 2026-12-25 — Initial architecture documentation

- Established the NAND Factory vision and hierarchical packet model.
- Documented primitive components, packet definitions, packet instances, ports, categories, and dependency references.
- Defined dependency height and its role in loading order.
- Recorded version-pinned packet references and explicit upgrades.
- Separated circuit structure, runtime state, and optional simulation snapshots.
- Distinguished valid circuit feedback from invalid circular packet dependencies.

## Initial core model

- Implemented port definitions and references.
- Implemented component types and component instances.
- Added primitive component port registry.
- Implemented packet-aware port lookup.
- Implemented circuit and connection structures.
- Added structural validation.
- Added tests for port lookup, fan-out, single-driver inputs, connection directions, and feedback connections.