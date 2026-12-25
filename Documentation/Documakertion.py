
import os

# Folder containing the files
folder = "C:/Users/Jastin/Documents/Programming/Python/AI/NAND_FACTORY_2_THE_REWORK/Documentation"

# Output file
output_file = "Documentation.md"

with open(output_file, "w", encoding="utf-8") as output:
    for filename in sorted(os.listdir(folder)):
        filepath = os.path.join(folder, filename)

        # Skip directories and the output file itself
        if not os.path.isfile(filepath):
            continue

        with open(filepath, "r", encoding="utf-8") as file:
            content = file.read()

        output.write(f"# Start of file: {filename}\n\n")
        output.write(content)
        output.write(f"\n\n# End of file: {filename}\n\n")

print(f"Successfully combined files into '{output_file}'!")
