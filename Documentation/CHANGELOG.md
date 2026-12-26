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
