#!/usr/bin/env python
"""
probability_book_harvester.py
─────────────────────────────
Crawls GitHub for PDF / TeX files that could be probability textbooks.

• Multi-keyword  • Multi-page  • Rate-limit aware  • Resumable

Directory layout after run:
    probability_books/
        pdf/   <sha>.pdf
        tex/   <sha>.tex

Change KEYWORDS or MIN_STARS to widen / narrow the crawl.

Setup (PowerShell):
> pip install requests tqdm
> $Env:GITHUB_TOKEN = "ghp_yourPAT"   # PAT with 'public_repo' scope
> python probability_book_harvester.py
"""
from __future__ import annotations
import json, os, sys, time, hashlib, requests, pathlib
from pathlib import Path
from tqdm import tqdm

# ─────────── CONFIG ───────────
KEYWORDS  = ["probability",'"probability book"']
# ['"probability theory"','"probability textbook"','"probability book"',"probabilistic","stochastic",'"Bayesian probability"',]

MIN_STARS = 5                 # set to 5 or 10 for higher-quality repos
PER_PAGE  = 100               # API max
DEST_ROOT = Path("probability_books")
TOKEN     = os.getenv("GITHUB_TOKEN", "").strip()
if not TOKEN:
    sys.exit("❌  Set GITHUB_TOKEN environment variable (PAT, read-only).")

HEAD = {
    "Accept": "application/vnd.github+json",
    "Authorization": f"Bearer {TOKEN}",
    "User-Agent": "probability-book-harvester/3.0",
}

STATE_REPOS = Path("state_repos.json")   # visited repo full_names
STATE_SHA   = Path("state_sha.json")     # downloaded blob SHAs

# ─────────── persistence helpers ───────────
def load_set(path: Path) -> set[str]:
    if path.exists():
        return set(json.loads(path.read_text()))
    return set()

def save_set(path: Path, s: set[str]):
    path.write_text(json.dumps(sorted(s)))

visited_repos = load_set(STATE_REPOS)
seen_blobs    = load_set(STATE_SHA)

# ─────────── rate-limit helper ───────────
def gh(url: str, **params) -> dict:
    while True:
        r = requests.get(url, headers=HEAD, params=params, timeout=40)
        if r.status_code == 403 and r.headers.get("X-RateLimit-Remaining") == "0":
            reset = int(r.headers["X-RateLimit-Reset"])
            wait  = max(0, reset - int(time.time())) + 5
            print(f"⏳  Hit rate-limit – sleeping {wait}s")
            time.sleep(wait)
            continue
        r.raise_for_status()
        return r.json()

# ─────────── utils ───────────
PDF_DIR = DEST_ROOT / "pdf"; PDF_DIR.mkdir(parents=True, exist_ok=True)
TEX_DIR = DEST_ROOT / "tex"; TEX_DIR.mkdir(exist_ok=True)

def sha1_bytes(b: bytes) -> str:
    return hashlib.sha1(b).hexdigest()

def save_blob(raw_url: str, sha: str):
    if sha in seen_blobs:
        return
    ext = raw_url.rsplit(".", 1)[-1].lower()
    dest_dir = PDF_DIR if ext == "pdf" else TEX_DIR
    try:
        content = requests.get(raw_url, headers=HEAD, timeout=90).content
    except Exception as e:
        print("   ⚠  download failed:", raw_url, e)
        return
    dest_dir.joinpath(f"{sha}.{ext}").write_bytes(content)
    seen_blobs.add(sha)

# ─────────── repo processing ───────────
def process_repo(repo: dict):
    full = repo["full_name"]
    if full in visited_repos:
        return
    visited_repos.add(full)

    default_branch = repo.get("default_branch", "master")
    tree_url = f"https://api.github.com/repos/{full}/git/trees/{default_branch}"
    try:
        tree = gh(tree_url, recursive=1)
    except requests.HTTPError:
        return  # skip dead repos

    for file in tree.get("tree", []):
        path, sha, typ = file["path"], file["sha"], file["type"]
        if typ != "blob":
            continue
        if not path.lower().endswith((".pdf", ".tex")):
            continue
        # optional: require "probab" substring in filename
        # if "probab" not in path.lower(): continue
        raw = f"https://raw.githubusercontent.com/{full}/{default_branch}/{path}"
        save_blob(raw, sha)

# ─────────── main crawl loop ───────────
SEARCH_URL = "https://api.github.com/search/repositories"

for kw in KEYWORDS:
    query = f"{kw} stars:>={MIN_STARS}"
    page  = 1
    print(f"\n🔍  keyword: {kw!r}")
    while True:
        repos = gh(SEARCH_URL, q=query, per_page=PER_PAGE, page=page)
        if page == 1:
            max_pages = min((repos["total_count"] + PER_PAGE - 1) // PER_PAGE, 10)
            pbar = tqdm(total=max_pages, desc=f"pages for '{kw}'")
        for repo in repos.get("items", []):
            process_repo(repo)
        pbar.update()
        if page >= max_pages:
            break
        page += 1
    pbar.close()
    # save progress after each keyword
    save_set(STATE_REPOS, visited_repos)
    save_set(STATE_SHA,   seen_blobs)

# ─────────── summary ───────────
save_set(STATE_REPOS, visited_repos)
save_set(STATE_SHA,   seen_blobs)
print(f"\n🎉  finished – repos visited: {len(visited_repos)}, "
      f"unique blobs saved: {len(seen_blobs)}  "
      f"(see '{DEST_ROOT}/')")


# #!/usr/bin/env python
# # refined_prob_book_harvester.py
# """
# Harvest probability PDFs / TeX with much stricter relevance filters.
# ────────────────────────────────────────────────────────────────────
# * Path must match BOTH a probability keyword AND a book-word
# * PDF  size ≥ 200 KB  |  TeX size ≥ 10 KB
# * Repository must have ≥ MIN_STARS and github-topic “probability”
# * Still resumable (state files) and rate-limit-aware
# """
# from __future__ import annotations
# import json, os, sys, time, re, hashlib, requests
# from pathlib import Path
# from tqdm import tqdm

# # ─────── CONFIG ───────
# SEARCH_KEYWORDS = [
#     '"probability"',
# ]
# MIN_STARS   = 5
# PER_PAGE    = 100
# SIZE_PDF_KB = 2          # skip tiny PDFs
# SIZE_TEX_KB = 1           # skip tiny TeX
# DEST        = Path("probability_books"); (DEST/"pdf").mkdir(parents=True, exist_ok=True); (DEST/"tex").mkdir(exist_ok=True)

# TOKEN = os.getenv("GITHUB_TOKEN", "").strip()
# if not TOKEN:
#     sys.exit("Set GITHUB_TOKEN (PAT, public_repo scope).")

# HEAD = {
#     "Accept": "application/vnd.github+json",
#     "Authorization": f"Bearer {TOKEN}",
#     "User-Agent": "probability-refined-harvester/1.0",
# }

# # keeps noise low: regex must hit FULL path
# PROB_RE   = re.compile(r"probab|stoch|bayes",  re.I)
# BOOK_RE   = re.compile(r"book|textbook|lecture|notes|chapter|chap", re.I)

# # state
# VISITED = Path(".visited_repos.json")
# SHAS    = Path(".downloaded_shas.json")
# visited = set(json.loads(VISITED.read_text())) if VISITED.exists() else set()
# shas    = set(json.loads(SHAS.read_text()))    if SHAS.exists()    else set()

# # helpers
# def save_state():
#     VISITED.write_text(json.dumps(sorted(visited)))
#     SHAS.write_text(json.dumps(sorted(shas)))

# def gh(url, **p):
#     while True:
#         r = requests.get(url, headers=HEAD, params=p, timeout=40)
#         if r.status_code==403 and r.headers.get("X-RateLimit-Remaining")=="0":
#             wait=max(0,int(r.headers["X-RateLimit-Reset"])-int(time.time()))+5
#             print(f"⏳  rate-limit, sleep {wait}s"); time.sleep(wait); continue
#         r.raise_for_status(); return r.json()

# def save_blob(raw_url:str, sha:str, ext:str):
#     if sha in shas: return
#     b = requests.get(raw_url, headers=HEAD, timeout=90).content
#     kb=len(b)//1024
#     if ext=="pdf" and kb < SIZE_PDF_KB: return
#     if ext=="tex" and kb < SIZE_TEX_KB: return
#     (DEST/ext).joinpath(f"{sha}.{ext}").write_bytes(b)
#     shas.add(sha)

# def process_repo(rep:dict):
#     full=rep["full_name"]
#     if full in visited: return
#     topics=rep.get("topics",[])
#     if "probability" not in topics: return
#     visited.add(full)

#     branch=rep.get("default_branch","master")
#     tree=gh(f"https://api.github.com/repos/{full}/git/trees/{branch}", recursive=1)
#     for node in tree.get("tree",[]):
#         if node["type"]!="blob": continue
#         path=node["path"].lower()
#         if not path.endswith((".pdf",".tex")): continue
#         if not PROB_RE.search(path): continue
#         if not BOOK_RE.search(path): continue
#         raw=f"https://raw.githubusercontent.com/{full}/{branch}/{node['path']}"
#         save_blob(raw,node["sha"],"pdf" if path.endswith(".pdf") else "tex")

# # main loop
# SEARCH_URL="https://api.github.com/search/repositories"
# for kw in SEARCH_KEYWORDS:
#     q=f"{kw} stars:>={MIN_STARS} topic:probability"
#     page=1
#     print(f"\n🔍  {kw}")
#     while True:
#         data=gh(SEARCH_URL,q=q,per_page=PER_PAGE,page=page)
#         if page==1: pages=min((data["total_count"]+99)//100,10); bar=tqdm(total=pages,desc="pages")
#         for repo in data.get("items",[]): process_repo(repo)
#         bar.update(); page+=1
#         if page>pages: break
#     bar.close(); save_state()

# save_state()
# print(f"\n🎉  repos: {len(visited)}  files saved: {len(shas)}  (see {DEST}/)")
