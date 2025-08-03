import os
import shutil
import subprocess
import kenlm  # type: ignore
import numpy as np
from tqdm import tqdm
from text_normalizer import normalize
from datasets import Dataset, load_from_disk
from transformers import AutoTokenizer

# ===============================
# CONFIGURATION
# ===============================
PERPLEXITY_THRESHOLD = 15000.0
SOURCE_ROOT = "/storage/ic39149/math_llm/datasets/arxiv_papers"
DEST_ROOT = "/storage/ic39149/math_llm/output/arXivPerplexityFiltered"
KENLM_MODEL_PATH = "/storage/ic39149/math_llm/filtering-models/lm-v2.binary"
PERPLEXITY_LOG_FILE = "/storage/ic39149/math_llm/logs/arXiv_filtered_perplexity_log.txt"
PERP_FILTERED_HF_DATASET_PATH = (
    "/storage/ic39149/math_llm/output/arXivPerpFiltHFDataset"
)
DEDUP_HF_DATASET_PATH = "/storage/ic39149/math_llm/output/arXivPerpDedupHFDataset"
MINHASH_COLUMN = "content"
SMOLLM2_MODEL_NAME = "HuggingFaceTB/SmolLM2-1.7B"

# ===============================
# STEP 1: Perplexity Filtering
# ===============================


# Taken from OWM's example code for perplexity score calculation
def document_perplexity(model, text):
    text = normalize(text)
    score = model.score(text)
    return 10 ** (-score / len(text.split())) if text.strip() else float("inf")


def perplexity_filter():
    model = kenlm.Model(KENLM_MODEL_PATH)
    perplexities = []
    included = []

    tex_files = [
        os.path.join(root, f)
        for root, _, files in os.walk(SOURCE_ROOT)
        for f in files
        if f.endswith(".tex")
    ]

    with open(PERPLEXITY_LOG_FILE, "w", encoding="utf-8") as log:
        for path in tqdm(tex_files, desc="Filtering Documents"):
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
            ppl = document_perplexity(model, content)
            perplexities.append(ppl)
            log.write(f"{path}\t{ppl:.2f}\n")

            if ppl < PERPLEXITY_THRESHOLD:
                rel_path = os.path.relpath(path, SOURCE_ROOT)
                dest_path = os.path.join(DEST_ROOT, rel_path)
                os.makedirs(os.path.dirname(dest_path), exist_ok=True)
                shutil.copy2(path, dest_path)
                included.append(ppl)

    # Stats
    print("\n--- Perplexity Filtering Stats ---")
    perplexities = np.array(perplexities)
    included = np.array(included)
    print(f"Total .tex files: {len(perplexities)}")
    print(f"Filtered files  : {len(included)}")
    if included.size > 0:
        print(f"Mean perplexity: {np.mean(included):.2f}")
        print(f"Min perplexity : {np.min(included):.2f}")
        print(f"Max perplexity : {np.max(included):.2f}")
        for pct in [25, 50, 75, 90, 95, 99]:
            print(f"{pct}th percentile: {np.percentile(included, pct):.2f}")


# ===============================
# STEP 2: Convert to Hugging Face Dataset
# ===============================


def find_tex_files(root_dir):
    for dirpath, _, filenames in os.walk(root_dir):
        for filename in filenames:
            if filename.endswith(".tex"):
                yield os.path.join(dirpath, filename)


def read_tex_file(file_path):
    try:
        with open(file_path, "r", encoding="utf-8") as file:
            return file.read()
    except UnicodeDecodeError:
        with open(file_path, "r", encoding="latin-1") as file:
            return file.read()


def dataset_generator(root_dir):
    for file_path in find_tex_files(root_dir):
        yield {"file_path": file_path, "content": read_tex_file(file_path)}


def create_hf_dataset(root_dir, output_path):
    dataset = Dataset.from_generator(
        dataset_generator, gen_kwargs={"root_dir": root_dir}
    )
    dataset.save_to_disk(output_path)
    print(f"Saved dataset with {len(dataset)} documents at: {output_path}")


# ===============================
# STEP 3: Deduplicate with MinHash
# ===============================


def run_minhash_dedup():
    cmd = [
        "python",
        "-m",
        "text_dedup.minhash",
        "--path",
        PERP_FILTERED_HF_DATASET_PATH,
        "--local",
        "--output",
        DEDUP_HF_DATASET_PATH,
        "--column",
        MINHASH_COLUMN,
    ]
    subprocess.run(cmd, check=True)
    print("Deduplication completed.")


# ===============================
# STEP 4: Token Counting
# ===============================


def count_total_tokens(dataset, tokenizer, batch_size=1000):
    total = 0
    for i in tqdm(range(0, len(dataset), batch_size), desc="Tokenizing"):
        batch = dataset[i : i + batch_size]["content"]
        tokenized = tokenizer(
            batch, padding=False, truncation=False, add_special_tokens=False
        )
        total += sum(len(toks) for toks in tokenized["input_ids"])
    return total


def compare_token_counts():
    tokenizer = AutoTokenizer.from_pretrained(SMOLLM2_MODEL_NAME)

    print("Loading perplexity-filtered dataset...")
    ds_before = load_from_disk(PERP_FILTERED_HF_DATASET_PATH)
    print("Loading deduplicated dataset...")
    ds_after = load_from_disk(DEDUP_HF_DATASET_PATH)

    print("\nCounting tokens BEFORE deduplication...")
    tokens_before = count_total_tokens(ds_before, tokenizer)

    print("\nCounting tokens AFTER deduplication...")
    tokens_after = count_total_tokens(ds_after, tokenizer)

    reduction = tokens_before - tokens_after
    percent = (reduction / tokens_before) * 100 if tokens_before else 0

    print("\n--- Token Count Comparison ---")
    print(f"Tokens before deduplication : {tokens_before:,}")
    print(f"Tokens after deduplication  : {tokens_after:,}")
    print(f"Token reduction             : {reduction:,} ({percent:.2f}%)")


# ===============================
# MAIN PIPELINE
# ===============================

if __name__ == "__main__":
    # print("\n[Stage 1] Starting perplexity filtering...")
    # perplexity_filter()

    print("\n[Stage 2] Creating HuggingFace Dataset from filtered files...")
    create_hf_dataset(DEST_ROOT, PERP_FILTERED_HF_DATASET_PATH)

    print("\n[Stage 3] Running MinHash Deduplication with `text-dedup`...")
    run_minhash_dedup()

    print("\n[Stage 4] Token Count Comparison using SmolLM2's tokenizer...")
    compare_token_counts()
