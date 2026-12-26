
### `Documentation/KNOWN_ISSUES.md`

```md
# NAND Factory 2.0 — Known Issues and Limitations

Record confirmed bugs, current limitations, and temporary workarounds here.

Do not use this file as a general feature wishlist; put future features in `ROADMAP.md`.

## Status definitions

- **Open:** Confirmed and unresolved.
- **Investigating:** Cause or scope is being examined.
- **Workaround:** A temporary workaround exists.
- **Resolved:** Fixed and verified; retain the record for history.

## 1. Confirmed implementation bugs

No confirmed, currently unresolved implementation bugs have been reported in the latest user testing.

This does not imply that every planned feature is implemented.

## 2. Current implementation limitations

### KI-001 — Feedback simulation is not implemented

- **Status:** Open
- **Affected area:** `core/simulation.py`
- **Description:** The circuit model permits feedback connections, but the current simulator evaluates combinational circuits using topological ordering.
- **Current behavior:** Combinational loops that cannot be topologically evaluated raise `CombinationalLoopError`.
- **Expected future behavior:** Support stable feedback behavior for circuits such as cross-coupled NAND latches.
- **Needed for:** Stateful simulation.

### KI-002 — Project persistence is not implemented

- **Status:** Open
- **Affected area:** Project storage
- **Description:** Packet definitions are persistently stored in the library, but project save/load remains a separate implementation task.
- **Expected future behavior:** Save and restore circuit structure while preserving exact packet references.
- **Needed for:** Complete project workflow.

### KI-003 — Category membership separation needs verification

- **Status:** Open
- **Affected area:** `library/categories.py`, `library/definitions.py`, `library/library_storage.py`
- **Description:** The intended architecture keeps category membership independent of packet definitions. Earlier implementation work may still retain category information on packet definitions.
- **Expected future behavior:** Category membership is stored as separate library metadata.
- **Constraints:** Moving a packet between categories must not create a new packet version. Initial membership is exclusive, but the data model should permit future multiple-category membership.
- **Needed for:** Final category architecture.

### KI-004 — Component geometry is not complete

- **Status:** Open
- **Affected area:** `interface/canvas.py`
- **Description:** The full adaptive component sizing and automatic port distribution design has been agreed but is not yet implemented.
- **Expected future behavior:** Components use minimum dimensions and grow according to labels, port counts, port sides, and minimum spacing.
- **Needed for:** Component geometry milestone.

### KI-005 — Interactive component rotation controls are not complete

- **Status:** Open
- **Affected area:** `interface/interactions.py`, `interface/canvas.py`
- **Description:** Component rotation exists in the data model and persistence, but the agreed keyboard and on-canvas controls still need implementation.
- **Expected future behavior:** Q/E keyboard shortcuts and small controls near the selected component rotate the complete component.
- **Needed for:** Rotation interaction milestone.

### KI-006 — Custom component labels and compact properties are not complete

- **Status:** Open
- **Affected area:** `interface/interactions.py`, `interface/canvas.py`, `interface/app.py`
- **Description:** The intended compact properties interaction has been designed but is not yet fully implemented.
- **Expected future behavior:** Right-clicking a component opens a small popup for its custom display label and description.
- **Needed for:** Component properties milestone.

### KI-007 — Camera and grid interaction are not complete

- **Status:** Open
- **Affected area:** `interface/canvas.py`, `interface/interactions.py`
- **Description:** Camera panning, cursor-centered zoom, Shift snapping, and placement previews are planned.
- **Expected future behavior:** Camera transformations remain independent of circuit world coordinates. Grid snapping uses a default interval of 10 units.
- **Needed for:** Workspace interaction milestone.

### KI-008 — Packet definition data may eventually need splitting

- **Status:** Open
- **Affected area:** `library/definitions.py`, `library/library_storage.py`
- **Description:** A packet definition and its internal circuit are currently stored together in one JSON file per version.
- **Expected future behavior:** Consider separating packet metadata from internal circuit data if circuit size becomes a practical problem.
- **Needed for:** Future storage optimization.
- **Priority:** Low.

## 3. Design limitations to resolve before the relevant milestone

| Topic | Current limitation / question | Needed by |
|---|---|---|
| Feedback simulation | Stable-state and evaluation rules are not defined. | Stateful simulation |
| Stateful behavior | Reset and scheduling behavior need further design. | Stateful simulation |
| Version upgrades | Explicit migration and compatibility workflow is not defined. | Packet library |
| Missing dependencies | Load reporting exists; complete user recovery workflow remains future work. | Library UI |
| Category membership | Full separation from packet definitions needs verification. | Library |
| Project storage | Project format and save/load behavior remain to be implemented. | Project workflow |
| Simulation snapshots | Optional persistence format is undecided. | Simulation |
| Large packet files | Metadata/circuit file separation may become useful. | Future storage work |

## 4. Issue template

### [ISSUE-ID] Short description

- **Status:** Open
- **Discovered:** YYYY-MM-DD
- **Affected area:** Module or behavior
- **Expected behavior:**
- **Actual behavior:**
- **Reproduction steps:**
- **Workaround:**
- **Resolution / verification:**