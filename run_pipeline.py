# """
# Iterates over a text-file of topics and calls wiki_scrapper.py
# for each one as a separate child process.

# Usage
# -----
# python run_pipeline.py --topics probability_topics.txt \
#                        --outdir Project\\Wikipedia\\probability_data
# """
# import argparse, subprocess, sys, pathlib, shlex

# def main():
#     p = argparse.ArgumentParser()
#     p.add_argument("--topics", required=True,
#                    help="Plain-text file: one topic per line")
#     p.add_argument("--outdir", required=True,
#                    help="Root folder where topic sub-dirs will be written")
#     p.add_argument("--python", default=sys.executable,
#                    help="Python interpreter (defaults to current)")
#     args = p.parse_args()

#     topics_path = pathlib.Path(args.topics).expanduser()
#     if not topics_path.is_file():
#         sys.exit(f"❌  topics file not found: {topics_path}")

#     scraper = pathlib.Path(__file__).with_name("wiki_scrapper.py")
#     if not scraper.is_file():
#         sys.exit(f"❌  wiki_scrapper.py not found next to this script")

#     topics = [ln.strip().strip('"') for ln in topics_path.read_text(encoding="utf-8").splitlines()
#               if ln.strip() and not ln.lstrip().startswith("#")]

#     for i, topic in enumerate(topics, 1):
#         print(f"\n[{i}/{len(topics)}]  {topic}")
#         cmd = [args.python, str(scraper), topic,
#                "--outdir", args.outdir]
#         # use check=False so the loop continues even if one topic fails
#         subprocess.run(cmd, check=False)

# if __name__ == "__main__":
#     main()


"""
Iterate over a list of Wikipedia topics and invoke wiki_scrapper.py
for each one as a child process.

You can feed topics in two ways:

1.  --topics  myfile.txt
    (plain text, one topic per line)

2.  --list    module_name:list_name
    Example:
       --list probability_topics:probability_topics
       --list statistics_topics:combined_statistics_topics

Usage examples
--------------
# From a Python list (recommended)
python run_pipeline.py --list statistics_topics:statistics_topics ^
                       --outdir Project\\Wikipedia\\statistics_data

# From a .txt file (old style)
python run_pipeline.py --topics probability_topics.txt ^
                       --outdir Project\\Wikipedia\\probability_data
"""
import argparse, importlib, pathlib, subprocess, sys, inspect

# ---------------------------------------------------------------------
def load_from_txt(path: pathlib.Path):
    return [ln.strip().strip('"') for ln in path.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.lstrip().startswith("#")]

def load_from_list_spec(spec: str):
    """
    spec format  module:list_name   or   module   (defaults to a
    variable literally called 'topics' inside that module)
    """
    if ":" in spec:
        mod_name, var_name = spec.split(":", 1)
    else:
        mod_name, var_name = spec, "topics"
    mod = importlib.import_module(mod_name)
    if not hasattr(mod, var_name):
        sys.exit(f"❌  {mod_name} has no attribute '{var_name}'")
    lst = getattr(mod, var_name)
    if not isinstance(lst, (list, tuple)):
        sys.exit(f"❌  {mod_name}:{var_name} is not a list/tuple")
    # convert to list of strings
    return [str(x).strip() for x in lst if str(x).strip()]

def main():
    p = argparse.ArgumentParser()
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--topics", help="Path to a .txt file of topics")
    g.add_argument("--list",   help="Python list spec: module:list_name")

    p.add_argument("--outdir", required=True,
                   help="Root directory where topic sub-folders are written")
    p.add_argument("--python", default=sys.executable,
                   help="Python interpreter (defaults to current)")

    args = p.parse_args()

    # -------- load topics --------------------------------------------
    if args.topics:
        topics_path = pathlib.Path(args.topics).expanduser()
        if not topics_path.is_file():
            sys.exit(f"❌  topics file not found: {topics_path}")
        topics = load_from_txt(topics_path)
    else:
        topics = load_from_list_spec(args.list)

    if not topics:
        sys.exit("❌  No topics found")

    scraper = pathlib.Path(__file__).with_name("wiki_scraper.py")
    if not scraper.is_file():
        sys.exit("❌  wiki_scrapper.py missing next to run_pipeline.py")

    # -------- iterate -------------------------------------------------
    for i, topic in enumerate(topics, 1):
        print(f"\n[{i}/{len(topics)}]  {topic}")
        cmd = [args.python, str(scraper), topic,
               "--outdir", args.outdir]
        subprocess.run(cmd, check=False)   # keep going even if one fails

if __name__ == "__main__":
    main()
