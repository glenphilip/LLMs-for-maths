import os
from transformers import AutoTokenizer
from tqdm import tqdm

# Load tokenizer
tokenizer = AutoTokenizer.from_pretrained("HuggingFaceTB/SmolLM2-1.7B-Instruct")

def extract_tex_texts(root_folder):
    tex_texts = []
    for dirpath, _, filenames in os.walk(root_folder):
        for file in filenames:
            if file.endswith(".tex"):
                file_path = os.path.join(dirpath, file)
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        content = f.read().strip()
                        if content:
                            tex_texts.append(content)
                except Exception as e:
                    print(f"⚠️ Failed to read {file_path}: {e}")
    return tex_texts

def count_tokens(texts, tokenizer, batch_size=1000):
    total_tokens = 0
    for i in tqdm(range(0, len(texts), batch_size), desc="Tokenizing"):
        batch = texts[i:i+batch_size]
        try:
            tokenized = tokenizer(
                batch,
                padding=False,
                truncation=False,
                add_special_tokens=False,
                return_attention_mask=False,
                return_token_type_ids=False,
            )
            total_tokens += sum(len(toks) for toks in tokenized["input_ids"])
        except Exception as e:
            print(f"⚠️ Skipping batch {i}: {e}")
    return total_tokens

def count_tokens_in_wiki_folder(folder_path):
    print(f"\n🔍 Scanning LaTeX files in: {folder_path}")
    texts = extract_tex_texts(folder_path)
    print(f"📄 Total valid .tex files: {len(texts)}")
    total_tokens = count_tokens(texts, tokenizer)
    print(f"✅ Total tokens in {folder_path}: {total_tokens:,}")
    return total_tokens

# 🔧 Example usage
if __name__ == "__main__":
    probability_path = "probability_data"
    statistics_path = "statistics_data"

    prob_tokens = count_tokens_in_wiki_folder(probability_path)
    stats_tokens = count_tokens_in_wiki_folder(statistics_path)

    print(f"\n🧮 Final Token Counts:")
    print(f" - Probability Articles: {prob_tokens:,} tokens")
    print(f" - Statistics Articles: {stats_tokens:,} tokens")
    print(f" - Total: {prob_tokens + stats_tokens:,} tokens")
