import os
import re
import codecs
from tqdm import tqdm

# === CONFIGURABLE PATHS ===
SOURCE_DIR = "output/statistics_papers"  # Update as needed
OUTPUT_DIR = "cleaned_output/statistics_papers"             # Update as needed

# === REGEX PATTERNS ===
COMMANDS_TO_REMOVE = [
    r"author", r"address", r"email", r"thanks", r"date",
    r"affiliation", r"institute", r"dedicatory", r"curraddr"
]
COMMAND_START_PAT = re.compile(r"\\(" + "|".join(COMMANDS_TO_REMOVE) + r")\s*\{")
BIBLIO_START = re.compile(r"\\begin\{thebibliography\}")
BIBLIO_END = re.compile(r"\\end\{thebibliography\}")
BIB_COMMAND = re.compile(r"\\bibliography\s*\{.*?\}")  # e.g. \bibliography{refs}

def try_open_with_encodings(filepath, encodings=("utf-8", "latin-1", "windows-1252")):
    """Try opening a file with multiple encodings and return lines."""
    for enc in encodings:
        try:
            with codecs.open(filepath, "r", encoding=enc, errors="strict") as f:
                return f.readlines()
        except UnicodeDecodeError:
            continue
    raise UnicodeDecodeError(
        f"Could not decode {filepath} with tried encodings: {encodings}"
    )

def clean_tex_file(input_path, output_path):
    """Cleans a LaTeX file by removing metadata commands and references."""
    in_biblio = False
    skipping_command = False
    brace_depth = 0
    cleaned_lines = []

    try:
        lines = try_open_with_encodings(input_path)

        for line in lines:
            # Remove \bibliography{...}
            if BIB_COMMAND.search(line):
                continue

            # Remove thebibliography environment
            if in_biblio:
                if BIBLIO_END.search(line):
                    in_biblio = False
                continue

            if BIBLIO_START.search(line):
                in_biblio = True
                continue

            # Remove multiline commands like \author{...}
            if skipping_command:
                brace_depth += line.count("{") - line.count("}")
                if brace_depth <= 0:
                    skipping_command = False
                continue

            if COMMAND_START_PAT.search(line):
                skipping_command = True
                brace_depth = line.count("{") - line.count("}")
                if brace_depth <= 0:
                    skipping_command = False
                continue

            cleaned_lines.append(line.rstrip())

        # Remove excessive blank lines
        compact_lines = []
        blank_count = 0
        for line in cleaned_lines:
            if line.strip() == "":
                blank_count += 1
                if blank_count > 1:
                    continue
            else:
                blank_count = 0
            compact_lines.append(line)

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as outfile:
            outfile.write("\n".join(compact_lines) + "\n")

    except Exception as e:
        print(f"Failed to process {input_path}: {e}")

def process_all_tex_files():
    """Processes all .tex files recursively from SOURCE_DIR."""
    tex_files = []
    for root, _, files in os.walk(SOURCE_DIR):
        for file in files:
            if file.endswith(".tex"):
                tex_files.append(os.path.join(root, file))

    skipped_files = []
    success_count = 0

    for input_path in tqdm(tex_files, desc="Processing .tex files", unit="file"):
        rel_path = os.path.relpath(input_path, SOURCE_DIR)
        output_path = os.path.join(OUTPUT_DIR, rel_path)

        # Check for long path
        if len(output_path) > 240:
            skipped_files.append((input_path, "Skipped due to long output path"))
            continue

        try:
            clean_tex_file(input_path, output_path)
            success_count += 1
        except Exception as e:
            skipped_files.append((input_path, str(e)))

    # Save skipped files to log
    if skipped_files:
        with open("skipped_files.log", "w", encoding="utf-8") as f:
            for path, reason in skipped_files:
                f.write(f"{path}\n  Reason: {reason}\n\n")

    # Print summary
    print("\n=== Processing Summary ===")
    print(f"Total .tex files found: {len(tex_files)}")
    print(f"Successfully processed : {success_count}")
    print(f"Skipped (errors)       : {len(skipped_files)}")
    if skipped_files:
        print("See 'skipped_files.log' for details.")

if __name__ == "__main__":
    process_all_tex_files()