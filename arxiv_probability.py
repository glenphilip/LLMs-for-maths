# import json
# import re
# import requests
# import tarfile
# import gzip
# import time
# import csv
# from pathlib import Path
# from tqdm import tqdm

# # ------------------- CONFIG -------------------
# RELEVANT_TAGS = {"math.PR"}
# MATCH_PHRASE = r"\bprobability\b"
# JSON_PATH = "datasets/arxiv_metadata/arxiv-metadata-oai-snapshot.json"
# OUTPUT_ROOT = Path("output/probability_papers")
# LOG_PATH = Path("logs/arxiv_match_log.csv")
# RATE_LIMIT_SECONDS = 3
# USER_AGENT = "Mozilla/5.0 (compatible; ArxivScraper/1.0)"
# # ----------------------------------------------

# phrase_regex = re.compile(MATCH_PHRASE, re.IGNORECASE)


# def ensure_dirs():
#     OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
#     LOG_PATH.parent.mkdir(parents=True, exist_ok=True)


# def get_downloaded_ids() -> set:
#     """Return set of arXiv base IDs already downloaded in the output folder."""
#     return {p.name for p in OUTPUT_ROOT.iterdir() if p.is_dir()}


# def matches_phrase(paper: dict):
#     """Check for phrase match in title, abstract, or comments."""
#     matched = []
#     for field in ["title", "abstract", "comments"]:
#         text = paper.get(field, "") or ""
#         if phrase_regex.search(text):
#             snippet = phrase_regex.search(text)
#             context = text[max(0, snippet.start() - 30): snippet.end() + 30].replace("\n", " ")
#             matched.append((field, context))
#     return matched


# def save_and_extract_source(base_id, arxiv_id_full, extract_dir):
#     """Download and extract .tex files into a structured folder."""
#     url = f"https://arxiv.org/e-print/{arxiv_id_full}"
#     temp_file = extract_dir / f"{base_id}.gz"

#     try:
#         response = requests.get(
#             url,
#             stream=True,
#             timeout=60,
#             headers={"User-Agent": USER_AGENT},
#         )
#     except Exception as e:
#         print(f"  [ERROR] HTTP request failed: {e}")
#         return False

#     if response.status_code != 200:
#         print(f"  [WARNING] HTTP {response.status_code} for {arxiv_id_full}")
#         return False

#     try:
#         with open(temp_file, "wb") as f:
#             for chunk in response.iter_content(chunk_size=8192):
#                 f.write(chunk)

#         try:
#             with tarfile.open(temp_file, "r:gz") as tar:
#                 for member in tar.getmembers():
#                     if member.isfile() and member.name.lower().endswith(".tex"):
#                         filename = f"{base_id}_{Path(member.name).name}"
#                         with tar.extractfile(member) as source, open(extract_dir / filename, "wb") as out_f:
#                             out_f.write(source.read())
#                 print(f"  [SUCCESS] Extracted tarball for {arxiv_id_full}")
#                 return True

#         except tarfile.ReadError:
#             with gzip.open(temp_file, "rb") as gz_f:
#                 tex_data = gz_f.read()
#                 with open(extract_dir / f"{base_id}.tex", "wb") as out_f:
#                     out_f.write(tex_data)
#             print(f"  [SUCCESS] Extracted .tex.gz for {arxiv_id_full}")
#             return True

#     except Exception as e:
#         print(f"  [ERROR] Failed to extract {arxiv_id_full}: {e}")
#         return False

#     finally:
#         if temp_file.exists():
#             temp_file.unlink()


# def main():
#     ensure_dirs()
#     downloaded_ids = get_downloaded_ids()
#     print(f"[INFO] Found {len(downloaded_ids)} downloaded entries.")

#     processed, downloaded = 0, 0

#     with open(JSON_PATH, "r", encoding="utf-8") as f_in, open(LOG_PATH, "w", newline="", encoding="utf-8") as f_log:
#         writer = csv.writer(f_log)
#         writer.writerow(["arxiv_id", "title", "categories", "matched_fields", "snippet"])

#         total_lines = sum(1 for _ in open(JSON_PATH, "r", encoding="utf-8"))
#         f_in.seek(0)

#         for line in tqdm(f_in, total=total_lines, desc="Scanning metadata"):
#             try:
#                 paper = json.loads(line)
#                 categories = paper.get("categories", "").split()

#                 if not any(cat in RELEVANT_TAGS for cat in categories):
#                     continue

#                 arxiv_id_full = paper.get("id", "")
#                 base_id = re.sub(r"v\d+$", "", arxiv_id_full)

#                 if base_id in downloaded_ids:
#                     continue

#                 matched = matches_phrase(paper)
#                 if not matched:
#                     continue

#                 matched_fields = "|".join(field for field, _ in matched)
#                 snippet_text = " | ".join(f"{field}:{snippet}" for field, snippet in matched)

#                 # Log to CSV
#                 writer.writerow([
#                     arxiv_id_full,
#                     paper.get("title", "").strip(),
#                     " ".join(categories),
#                     matched_fields,
#                     snippet_text
#                 ])

#                 processed += 1
#                 print(f"\n[{processed}] {arxiv_id_full}")
#                 print(f"  Title: {paper.get('title', '')[:80]}...")
#                 print(f"  Categories: {categories}")
#                 print(f"  Match: {matched_fields}")

#                 extract_dir = OUTPUT_ROOT / base_id
#                 extract_dir.mkdir(parents=True, exist_ok=True)

#                 success = save_and_extract_source(base_id, arxiv_id_full, extract_dir)
#                 if success:
#                     downloaded += 1
#                     downloaded_ids.add(base_id)

#                 time.sleep(RATE_LIMIT_SECONDS)

#             except Exception as e:
#                 print(f"  [ERROR] Skipping paper due to: {e}")
#                 continue

#     print("\n=== Summary ===")
#     print(f"Papers matched and processed: {processed}")
#     print(f"Papers downloaded and extracted: {downloaded}")

# if __name__ == "__main__":
#     main()



import json
import re
import requests
import tarfile
import gzip
import time
import csv
from pathlib import Path
from tqdm import tqdm

# ------------------- CONFIG -------------------
RELEVANT_TAGS = {"math.PR"}
MATCH_PHRASE = r"\bprobability\b"
JSON_PATH = "datasets/arxiv_metadata/arxiv-metadata-oai-snapshot.json"
OUTPUT_ROOT = Path("output/probability_papers")
LOG_PATH = Path("logs/arxiv_match_log.csv")
RATE_LIMIT_SECONDS = 3
USER_AGENT = "Mozilla/5.0 (compatible; ArxivScraper/1.0)"
# ----------------------------------------------

phrase_regex = re.compile(MATCH_PHRASE, re.IGNORECASE)

def ensure_dirs():
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

def get_downloaded_ids() -> set:
    return {p.name for p in OUTPUT_ROOT.iterdir() if p.is_dir()}

def matches_phrase(paper: dict):
    matched = []
    for field in ["title", "abstract", "comments"]:
        text = paper.get(field, "") or ""
        if phrase_regex.search(text):
            snippet = phrase_regex.search(text)
            context = text[max(0, snippet.start() - 30): snippet.end() + 30].replace("\n", " ")
            matched.append((field, context))
    return matched

def save_and_extract_source(safe_base_id, arxiv_id_full, extract_dir):
    url = f"https://arxiv.org/e-print/{arxiv_id_full}"
    temp_file = extract_dir / f"{safe_base_id}.gz"

    try:
        response = requests.get(
            url,
            stream=True,
            timeout=60,
            headers={"User-Agent": USER_AGENT},
        )
    except Exception as e:
        print(f"  [ERROR] HTTP request failed: {e}")
        return False

    if response.status_code != 200:
        print(f"  [WARNING] HTTP {response.status_code} for {arxiv_id_full}")
        return False

    try:
        with open(temp_file, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)

        try:
            with tarfile.open(temp_file, "r:gz") as tar:
                for member in tar.getmembers():
                    if member.isfile() and member.name.lower().endswith(".tex"):
                        filename = f"{safe_base_id}_{Path(member.name).name}"
                        with tar.extractfile(member) as source, open(extract_dir / filename, "wb") as out_f:
                            out_f.write(source.read())
                print(f"  [SUCCESS] Extracted tarball for {arxiv_id_full}")
                return True

        except tarfile.ReadError:
            with gzip.open(temp_file, "rb") as gz_f:
                tex_data = gz_f.read()
                with open(extract_dir / f"{safe_base_id}.tex", "wb") as out_f:
                    out_f.write(tex_data)
            print(f"  [SUCCESS] Extracted .tex.gz for {arxiv_id_full}")
            return True

    except Exception as e:
        print(f"  [ERROR] Failed to extract {arxiv_id_full}: {e}")
        print(f"  ↳ While accessing: {temp_file}")
        return False

    finally:
        if temp_file.exists():
            temp_file.unlink()

def main():
    ensure_dirs()
    downloaded_ids = get_downloaded_ids()
    print(f"[INFO] Found {len(downloaded_ids)} downloaded entries.")

    processed, downloaded = 0, 0

    with open(JSON_PATH, "r", encoding="utf-8") as f_in, open(LOG_PATH, "w", newline="", encoding="utf-8") as f_log:
        writer = csv.writer(f_log)
        writer.writerow(["arxiv_id", "title", "categories", "matched_fields", "snippet"])

        total_lines = sum(1 for _ in open(JSON_PATH, "r", encoding="utf-8"))
        f_in.seek(0)

        for line in tqdm(f_in, total=total_lines, desc="Scanning metadata"):
            try:
                paper = json.loads(line)
                categories = paper.get("categories", "").split()

                if not any(cat in RELEVANT_TAGS for cat in categories):
                    continue

                arxiv_id_full = paper.get("id", "")
                base_id = re.sub(r"v\d+$", "", arxiv_id_full)
                safe_base_id = base_id.replace("/", "_")

                if safe_base_id in downloaded_ids:
                    continue

                matched = matches_phrase(paper)
                if not matched:
                    continue

                matched_fields = "|".join(field for field, _ in matched)
                snippet_text = " | ".join(f"{field}:{snippet}" for field, snippet in matched)

                writer.writerow([
                    arxiv_id_full,
                    paper.get("title", "").strip(),
                    " ".join(categories),
                    matched_fields,
                    snippet_text
                ])

                processed += 1
                print(f"\n[{processed}] {arxiv_id_full}")
                print(f"  Title: {paper.get('title', '')[:80]}...")
                print(f"  Categories: {categories}")
                print(f"  Match: {matched_fields}")

                extract_dir = OUTPUT_ROOT / safe_base_id
                extract_dir.mkdir(parents=True, exist_ok=True)

                success = save_and_extract_source(safe_base_id, arxiv_id_full, extract_dir)
                if success:
                    downloaded += 1
                    downloaded_ids.add(safe_base_id)

                time.sleep(RATE_LIMIT_SECONDS)

            except Exception as e:
                print(f"  [ERROR] Skipping paper due to: {e}")
                continue

    print("\n=== Summary ===")
    print(f"Papers matched and processed: {processed}")
    print(f"Papers downloaded and extracted: {downloaded}")

if __name__ == "__main__":
    main()

