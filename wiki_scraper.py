"""
Given a *single* Wikipedia page title, downloads

 • clean LaTeX (`<title>_latex.tex`)
 • image metadata JSON (`<title>_images.json`)

into   <OUTDIR>/<sanitised_title>/

Called by run_pipeline.py, but you can test manually:
python wiki_scrapper.py "Central limit theorem" --outdir Project\\Wikipedia\\probability_data
"""
import os, sys, json, argparse, re, pathlib, wikipedia, textwrap
from wiki_latex import page_to_latex
from wiki_image import page_images

# ---------------------------------------------------------------------
def sanitise(name: str) -> str:
    """folder-friendly slug"""
    return re.sub(r"[^a-zA-Z0-9_]+", "_", name.strip()).lower()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("title", help="Exact Wikipedia page title to scrape")
    ap.add_argument("--outdir", required=True,
                    help="Root output folder for all topics")
    args = ap.parse_args()

    page_title = args.title
    root_dir   = pathlib.Path(args.outdir).expanduser()
    topic_dir  = root_dir / sanitise(page_title)

    topic_dir.mkdir(parents=True, exist_ok=True)

    tex_path   = topic_dir / f"{sanitise(page_title)}_latex.tex"
    img_path   = topic_dir / f"{sanitise(page_title)}_images.json"

    # skip if both already exist (idempotent)
    if tex_path.exists() and img_path.exists():
        print("✓ already scraped – skipping")
        return

    # --- fetch LaTeX ---------------------------------------------------
    try:
        latex_text = page_to_latex(page_title)
        tex_path.write_text(latex_text, encoding="utf-8")
        print(f"  • LaTeX  → {tex_path}")
    except Exception as e:
        print(f"  ✖ LaTeX failed: {e}")

    # --- fetch images --------------------------------------------------
    try:
        images_dict = page_images(page_title)
        img_path.write_text(json.dumps(images_dict, indent=2, ensure_ascii=False),
                            encoding="utf-8")
        print(f"  • images → {img_path}")
    except Exception as e:
        print(f"  ✖ images failed: {e}")

if __name__ == "__main__":
    main()
