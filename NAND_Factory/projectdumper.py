
from pathlib import Path

# Project root (folder where this script is located)
ROOT = Path(__file__).resolve().parent

# Output file
OUTPUT = ROOT / "project_dump.txt"

# Specific files to collect
FILES = [
    # Core
    "core/ports.py",
    "core/components.py",
    "core/circuit.py",
    "core/simulation.py",

    # Library
    "library/definitions.py",
    "library/packet_manager.py",
    "library/categories.py",

    # Project configuration
    "main.py",
    "setup_nand_factory.py",
    "requirements.txt",
    "pyproject.toml",
]

# Collect files
collected = []

for relative_path in FILES:
    path = ROOT / relative_path
    if path.is_file():
        collected.append(path)

# All Python files inside library/
library_dir = ROOT / "library"
if library_dir.exists():
    collected.extend(
        p for p in library_dir.rglob("*.py")
        if p.is_file()
    )

# All existing files inside tests/
tests_dir = ROOT / "tests"
if tests_dir.exists():
    collected.extend(
        p for p in tests_dir.rglob("*")
        if p.is_file()
    )

# Remove duplicates and sort
collected = sorted(set(collected))

# Generate combined output
with OUTPUT.open("w", encoding="utf-8") as output:
    for path in collected:
        relative_path = path.relative_to(ROOT).as_posix()

        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            print(f"Skipping non-text file: {relative_path}")
            continue

        output.write(f"# Start of file: {relative_path}\n\n")
        output.write(content)
        output.write(f"\n\n# End of file: {relative_path}\n\n")

print(f"Successfully combined {len(collected)} files!")
print(f"Output: {OUTPUT}")
