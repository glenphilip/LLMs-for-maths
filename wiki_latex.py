# """
# Converts raw Wiki-markup to cleaned LaTeX using pypandoc.
# You **must** have pandoc installed and on PATH
#   https://github.com/jgm/pandoc/releases
# """
# import re, pypandoc, wikipedia, textwrap
# import pypandoc
# pypandoc.download_pandoc()

# def _clean_wiki(text):
#     """remove references, templates, &nbsp; etc."""
#     text = re.sub(r"<ref[^>]*>.*?</ref>", " ", text, flags=re.S)
#     text = re.sub(r"{{.*?}}", " ", text, flags=re.S)
#     text = text.replace("&nbsp;", " ")
#     return text

# def page_to_latex(title: str) -> str:
#     raw = wikipedia.page(title).content
#     clean = _clean_wiki(raw)
#     latex = pypandoc.convert_text(clean, "latex", format="mediawiki")
#     # minimal post-processing
#     latex = re.sub(r"\s+\n", "\n", latex)
#     return textwrap.dedent(latex)

"""
Convert a Wikipedia article to LaTeX using pypandoc.
Requires:  pip install pypandoc wikipedia
Pandoc must be installed (or auto-downloaded below).
"""
import re, textwrap, pypandoc, wikipedia
import wikipedia.exceptions as wexp   # <-- import the exceptions

# ----------------------------------------------------------------------
# Optional: auto-download pandoc if the system doesn't have it
try:
    pypandoc.get_pandoc_path()
except OSError:
    print("↪ downloading a private copy of pandoc … (one-time)")
    pypandoc.download_pandoc()

# ----------------------------------------------------------------------
def _clean_wiki(text: str) -> str:
    """Remove <ref> tags, templates, &nbsp;"""
    text = re.sub(r"<ref[^>]*>.*?</ref>", " ", text, flags=re.S)
    text = re.sub(r"{{.*?}}", " ", text, flags=re.S)
    return text.replace("&nbsp;", " ")

def _fetch_page_content(title: str) -> str:
    """
    Try exact title first.  If it fails, fall back to the first
    result returned by wikipedia.search().
    """
    try:
        return wikipedia.page(title, auto_suggest=False).content
    except wexp.PageError:
        hits = wikipedia.search(title)
        if not hits:
            raise                       # nothing found at all
        return wikipedia.page(hits[0], auto_suggest=False).content

# ----------------------------------------------------------------------
def page_to_latex(title: str) -> str:
    raw = _fetch_page_content(title)
    clean = _clean_wiki(raw)
    latex = pypandoc.convert_text(clean, "latex", format="mediawiki")
    # quick whitespace tidy-up
    latex = re.sub(r"\s+\n", "\n", latex)
    return textwrap.dedent(latex)
