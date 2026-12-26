# NAND Factory 2.0 — Development Handoff

**Last updated:** 2026-12-26
**Project stage:** Core, persistent packet library, hierarchical simulation, and initial graphical editor implemented and tested.

## 1. Current implementation

### Core

The project includes:

- Port definitions, references, directions, and sides.
- Primitive component types and component instances.
- Component rotation data.
- Central primitive component port registry.
- Circuit and connection models.
- Structural circuit validation.
- Output fan-out and one-driver-per-input validation.
- Three-valued signal simulation.
- NAND behavior.
- Simulation state tracking.

### Packet definitions and management

The project includes:

- Packet definition creation from circuit snapshots.
- Public interface generation from INPUT and OUTPUT boundary components.
- Stable boundary-derived public port IDs.
- Editable public interface labels.
- Public interface port orientation.
- Exact packet dependency extraction.
- Dependency-height calculation.
- Sequential packet version registration.
- Exact-version lookup.
- Latest-version lookup.
- Dependency existence validation.
- Circular packet dependency rejection.

### Persistent library

The project includes:

- One JSON file per packet definition version.
- Atomic packet definition saves.
- Overwrite protection.
- Library loading from the shared definitions directory.
- Dependency-height-based loading order.
- Load reports containing loaded definitions, errors, pending definitions, and warnings.
- Serialization and restoration of component rotation and interface side information.

### Simulation

The project includes:

- INPUT, NAND, and OUTPUT evaluation.
- Three-valued signals: `0`, `1`, and `None`.
- Topological evaluation of combinational circuits.
- Hierarchical packet evaluation.
- Exact packet version resolution.
- Nested input and output propagation.
- Independent nested component state.

Combinational loops are not currently supported by the simulator. A loop that cannot be evaluated topologically raises `CombinationalLoopError`.

### Graphical interface

The project includes:

- Application shell.
- Circuit canvas.
- Component placement and selection.
- Component deletion.
- Output-to-input drag connection creation.
- Temporary wire drawing while connecting.
- Rejection of invalid connections.
- Prevention of multiple drivers on one input.
- Wire disconnection.
- Live signal visualization.
- Saving the current circuit as a packet.
- Packet browsing foundation.

The user has manually tested the implemented interactions and reported them working.

## 2. Important architecture contracts

### Component and port identity

- Component IDs are stable instance identifiers.
- Port IDs are stable independently of labels.
- Primitive ports come from the component registry.
- Packet ports come from the exact referenced definition version.
- Duplicate labels are permitted.
- Connections use port references, not display names.

### Connections

- Connections are individual source-to-destination edges.
- One output may drive multiple inputs.
- Each input has at most one driver.
- Invalid connection directions are rejected.

### Packet definitions

- Packet instances reference exact definition versions.
- Packet instances do not duplicate internal packet circuits.
- Definitions are versioned sequentially.
- Existing versions remain unchanged.
- Dependencies are exact-version references.
- Dependency height is calculated by the manager.

### Packet storage

Packet definitions are stored in:

```text
saves/library/definitions/<definition-id>.v<version>.json
```

All definition files are in the same directory.
Component rotation
- Rotation is stored on the component.
- Rotation is normalized to multiples of 90 degrees.
- Port sides are rotated with the component.
- Packet public interface orientation comes from internal boundary component orientation.
- Rotation data is persisted.
- Interactive Q/E controls remain to be implemented.
Categories
The intended category model is independent of packet definitions.
- Category membership changes must not create packet versions.
- Initial membership is exclusive.
- The data model should remain extensible to multiple categories.
- Uncategorized packets remain accessible.
The category implementation should be checked for any remaining dependence on category fields inside immutable packet definitions before treating this separation as complete.
## 3. Running the application
From NAND_Factory/:
python main.py


## 4. Running the tests
From NAND_Factory/:
python -m unittest discover -s tests -v


Run the complete suite after each implementation milestone.
## 5. Agreed next development direction
The next major focus is improving the visual component system.
Component geometry
Agreed behavior:
- Every component has a predetermined minimum width and height, including components with zero ports.
- Component dimensions grow with display name length, up to a maximum width.
- Long labels wrap and increase component height.
- Left-facing and right-facing ports contribute to required height.
- Top-facing and bottom-facing ports contribute to required width.
- Minimum port separation is a lower bound, not a fixed spacing.
- When extra edge space is available, ports are distributed evenly.
- Each side distributes its ports independently.
- Port order is preserved within each side.
- Geometry settings are centralized as code-configurable constants.
Automatic port grouping by side is preferred. Manual port arrangement is deferred to a future dedicated chip editor.
Rotation controls
The data model and persistence support rotation.

The graphical behavior still needs implementation:
- Q rotates the selected component counterclockwise.
- E rotates the selected component clockwise.
- Small Q and E controls appear near the upper-right of a selected component.
- The whole component and its ports rotate together.
Component labels and properties
Agreed behavior:
- The actual component type name is visible by default.
- Every component can have a custom display label.
- Custom labels are visually distinguishable from type names.
- Right-clicking a component opens a compact properties popup.
- The popup contains a small text field.
- An empty label restores the original component type name.
- Properties are hidden by default.
- The popup disappears when focus moves elsewhere.
- Descriptions should also be editable.
For INPUT and OUTPUT boundary components, custom labels become the public packet interface labels when the circuit is saved as a packet.

Internal component labels must be preserved when the containing circuit is saved as a packet.
Camera and workspace
Agreed behavior:
- Middle-mouse drag pans the camera.
- Left-mouse drag pans when no component is selected.
- Mouse wheel zooms around the cursor.
- Circuit world coordinates remain independent of camera transformations.
- Shift enables snapping to the grid.
- Shift snapping applies to placement, movement, and camera movement.
Grid and placement preview
- Default grid interval: 10 units.
- Grid settings are centralized in code initially.
- Shift enables snapping.
- While Shift is held during placement, a translucent preview shows the component at its snapped position.
- The preview uses the component's actual geometry and ports.
- The preview disappears when Shift is released or placement is completed.
## 6. Other planned work
- Refine category membership so it is fully independent of packet definitions.
- Improve packet browser organization and interaction.
- Add project save/load persistence separately from library persistence.
- Add NAND latch simulation and stable-state feedback evaluation.
- Consider separating packet metadata and internal circuit data into different JSON files if packet definitions become large.
## 7. Development workflow
Continue incrementally.
- 1. Agree on the behavior and data model before implementation.
- 2. Implement one coherent milestone.
- 3. Add or update tests.
- 4. Run the full test suite.
- 5. Manually test graphical behavior where applicable.
- 6. Update documentation.
- 7. Only then proceed to the next milestone.
The user runs the application and tests locally and reports results.

The user handles Git commits and pushes unless explicitly requesting otherwise.