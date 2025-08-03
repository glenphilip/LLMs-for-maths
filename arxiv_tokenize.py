import os
from transformers import AutoTokenizer
from tqdm import tqdm

# --- CONFIG ---
tokenizer = AutoTokenizer.from_pretrained("HuggingFaceTB/SmolLM2-1.7B-Instruct")
folder_path = "/storage/ic39149/math_llm/datasets/arxiv_papers"
batch_size = 1000
log_errors = True

error_log_path = "logs/read_errors.log" if log_errors else os.devnull


def load_tex_files_from_folder(folder_path):
    file_paths = []
    for root, _, files in os.walk(folder_path):
        for file in files:
            if file.endswith(".tex"):
                file_paths.append(os.path.join(root, file))
    return file_paths


def read_file_safe(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except UnicodeDecodeError:
        try:
            with open(path, "r", encoding="latin-1") as f:
                return f.read()
        except Exception as e:
            with open(error_log_path, "a") as log_file:
                log_file.write(f"Error reading {path}: {e}\n")
            return None


def read_files_in_batches(file_paths, batch_size):
    """Generator that yields batches of text content from file paths."""
    batch = []
    for content in tqdm(
        map(read_file_safe, file_paths), total=len(file_paths), desc="Reading files"
    ):
        if content is not None:
            batch.append(content)
        if len(batch) == batch_size:
            yield batch
            batch = []
    if batch:
        yield batch


def count_total_tokens_in_folder(folder_path, tokenizer, batch_size=1000):
    total_tokens = 0
    file_paths = load_tex_files_from_folder(folder_path)
    print(f"Total .tex files found: {len(file_paths)}")

    for batch in tqdm(
        read_files_in_batches(file_paths, batch_size),
        desc="Tokenizing",
        total=(len(file_paths) // batch_size) + 1,
    ):
        tokenized = tokenizer(
            batch,
            padding=False,
            truncation=False,
            add_special_tokens=False,
        )
        total_tokens += sum(len(toks) for toks in tokenized["input_ids"])
    return total_tokens


# --- RUN ---
print("\nCounting tokens in the .tex file dataset...")
tokens_total = count_total_tokens_in_folder(folder_path, tokenizer, batch_size)

print("\n--- Token Count ---")
print(f"Total tokens in .tex folder dataset: {tokens_total:,}")
