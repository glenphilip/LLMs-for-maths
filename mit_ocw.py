import os
import time
import json
import requests
import hashlib
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.keys import Keys
from webdriver_manager.chrome import ChromeDriverManager
from datetime import datetime, timedelta
from pathlib import Path

download_folder = Path(r"F:\MIT_New")
download_folder.mkdir(exist_ok=True)

# Checkpoint file paths
checkpoint_folder = download_folder / "checkpoints"
checkpoint_folder.mkdir(exist_ok=True)

resource_links_checkpoint = checkpoint_folder / "resource_links.json"
pdf_links_checkpoint = checkpoint_folder / "pdf_links.json"
download_progress_checkpoint = checkpoint_folder / "download_progress.json"

# Rate limiting configuration
RATE_LIMIT_DELAY = 0.5  # Delay in seconds between requests
BATCH_DELAY = 2.0  # Additional delay every N requests
BATCH_SIZE = 500  # Number of requests before batch delay
DOWNLOAD_DELAY = 0.5  # Delay between downloads

def stable_hash(url):
    """Generate a stable hash for the URL to use as filename"""
    return hashlib.md5(url.encode()).hexdigest()

def get_safe_filename(pdf_url, downloaded_files):
    """Get a safe filename, using hash if original is empty or duplicate"""
    try:
        # Extract filename from URL
        original_filename = pdf_url.split("/")[-1]
        
        # Check if filename is empty, invalid, or duplicate
        if not original_filename or not original_filename.endswith('.pdf') or original_filename in downloaded_files:
            # Use hash-based filename
            hash_filename = f"{stable_hash(pdf_url)}.pdf"
            print(f"[HASH] Using hash filename: {hash_filename} for {pdf_url}")
            return hash_filename
        
        return original_filename
    except Exception as e:
        # Fallback to hash if any error occurs
        print(f"[HASH] Error getting filename, using hash: {e}")
        return f"{stable_hash(pdf_url)}.pdf"

def save_checkpoint(data, filepath):
    """Save checkpoint data to file"""
    try:
        with open(filepath, 'w') as f:
            if isinstance(data, set):
                json.dump(list(data), f, indent=2)
            else:
                json.dump(data, f, indent=2)
        print(f"[CHECKPOINT] Saved to {filepath}")
    except Exception as e:
        print(f"[ERROR] Failed to save checkpoint {filepath}: {e}")

def load_checkpoint(filepath):
    """Load checkpoint data from file"""
    try:
        if filepath.exists():
            with open(filepath, 'r') as f:
                data = json.load(f)
                print(f"[CHECKPOINT] Loaded from {filepath}")
                return data
        return None
    except Exception as e:
        print(f"[ERROR] Failed to load checkpoint {filepath}: {e}")
        return None

def rate_limited_request(session, url, timeout=10, request_count=0):
    """Make a rate-limited request with delays"""
    try:
        # Basic delay between all requests
        time.sleep(RATE_LIMIT_DELAY)
        
        # Additional delay every batch of requests
        if request_count > 0 and request_count % BATCH_SIZE == 0:
            print(f"[RATE-LIMIT] Batch delay after {request_count} requests...")
            time.sleep(BATCH_DELAY)
        
        response = session.get(url, timeout=timeout)
        return response
    except Exception as e:
        print(f"[ERROR] Request failed for {url}: {e}")
        return None

# Setup Selenium with automatic driver management
chrome_options = Options()
chrome_options.add_argument("--headless")
chrome_options.add_argument("--disable-gpu")
chrome_options.add_argument("--log-level=3")
chrome_options.add_argument("--no-sandbox")  # Helpful for Linux systems
chrome_options.add_argument("--disable-dev-shm-usage")  # Helpful for Linux systems

# Mathematical Optimization search terms
search_terms = [
    # ===== CORE OPTIMIZATION FUNDAMENTALS =====
    "mathematical+optimization",
    "linear+programming",
    "nonlinear+programming",
    "constrained+optimization",
    "unconstrained+optimization",
    "convex+optimization",
    "optimization+theory",
    "optimization+methods",
    "optimization+algorithms",
    "optimization+techniques",
    "optimization",
    
    # ===== PROGRAMMING TYPES =====
    "quadratic+programming",
    "integer+programming",
    "mixed+integer+programming",
    "semidefinite+programming",
    "second+order+cone+programming",
    "conic+programming",
    "dynamic+programming",
    "geometric+programming",
    "mathematical+programming",

    # ===== OPTIMIZATION CLASSES =====
    "multi+objective+optimization",
    "stochastic+optimization",
    "robust+optimization",
    "combinatorial+optimization",
    "global+optimization",
    "distributed+optimization",
    "continuous+optimization",
    "discrete+optimization",
    "online+optimization",

    # ===== CLASSICAL METHODS =====
    "simplex+method",
    "gradient+descent",
    "steepest+descent",
    "newton+method+optimization",
    "quasi+newton+methods",
    "interior+point+method",
    "lagrange+multipliers",
    "KKT+conditions",
    "karush+kuhn+tucker",
    "augmented+lagrangian",

    # ===== ADVANCED ALGORITHMS =====
    "conjugate+gradient+method",
    "bfgs+optimization",
    "trust+region+methods",
    "sequential+quadratic+programming",
    "alternating+direction+method+multipliers",
    "admm+optimization",
    "proximal+gradient+methods",
    "cutting+plane+method",
    "active+set+methods",
    "subgradient+methods",

    # ===== METAHEURISTICS =====
    "genetic+algorithms",
    "simulated+annealing",
    "particle+swarm+optimization",
    "ant+colony+optimization",

    # ===== MACHINE LEARNING OPTIMIZATION =====
    "optimization+for+machine+learning",
    "stochastic+gradient+descent",
    "adam+optimizer",
    "bayesian+optimization",
    "hyperparameter+optimization",
    "gradient+free+optimization",

    # ===== ENGINEERING OPTIMIZATION =====
    "engineering+optimization",
    "structural+optimization",
    "topology+optimization",
    "shape+optimization",
    "mechanical+design+optimization",
    "civil+engineering+optimization",
    "aerospace+optimization",
    "chemical+process+optimization",
    "electrical+engineering+optimization",
    "manufacturing+optimization",
    "multidisciplinary+design+optimization",

    # ===== SPECIALIZED APPLICATIONS =====
    "network+optimization",
    "portfolio+optimization",
    "supply+chain+optimization",
    "energy+optimization",
    "power+system+optimization",
    "healthcare+optimization",
    "bioinformatics+optimization",
    "operations+research",
    "scheduling+optimization",
    "transportation+optimization",
    "finance+optimization",

    # ===== MATHEMATICAL FOUNDATIONS =====
    "convex+analysis",
    "convex+functions",
    "duality+theory",
    "optimality+conditions",
    "variational+inequalities",
    "sensitivity+analysis",

    # ===== UNCERTAINTY AND ROBUSTNESS =====
    "stochastic+programming",
    "robust+counterpart+optimization",
    "optimization+under+uncertainty",
    "distributionally+robust+optimization",
    "chance+constrained+programming",

    # ===== ADVANCED TOPICS =====
    "bilevel+optimization",
    "inverse+optimization",
    "sparse+optimization",
    "low+rank+optimization",
    "optimization+on+manifolds",
    "game+theory+optimization",

    # ===== PROBLEM FORMULATION =====
    "optimization+problem+formulation",
    "mathematical+modeling+optimization",
    "constraint+formulation",
    # ===== VARIATIONAL & FUNCTIONAL METHODS =====
    "calculus+of+variations",
    "variational+methods",
    "functional+optimization",

    # ===== NUMERICAL OPTIMIZATION METHODS =====
    "line+search+methods",
    "penalty+methods+optimization",
    "barrier+methods",
    "projection+methods",
    "feasible+direction+methods",

    # ===== LARGE SCALE OPTIMIZATION =====
    "large+scale+optimization",
    "decomposition+methods+optimization",
    "column+generation+optimization",

    # ===== NONSMOOTH & NONCONVEX OPTIMIZATION =====
    "nonsmooth+optimization",
    "nonconvex+optimization",
    "dc+programming",
    "complementarity+problems",

    # ===== TIME-DEPENDENT OPTIMIZATION =====
    "optimal+control",
    "dynamic+optimization",
    "real+time+optimization",
    "trajectory+optimization",

    # ===== ENERGY AND PHYSICS BASED OPTIMIZATION =====
    "variational+principles+in+optimization",
    "physics+informed+optimization",
    "energy+minimization+methods",

    # ===== STATISTICAL & PROBABILISTIC OPTIMIZATION =====
    "maximum+likelihood+optimization",
    "maximum+entropy+optimization",
    "expectation+maximization+optimization",

    # ===== ECONOMIC & DECISION MODELS =====
    "utility+optimization",
    "equilibrium+optimization",
    "decision+theory+optimization",

    # ===== GEOMETRIC & ALGEBRAIC METHODS =====
    "polyhedral+optimization",
    "algebraic+geometry+optimization",
    "convex+geometry+optimization",

    # ===== OTHER SPECIALIZED DOMAINS =====
    "water+resources+optimization",
    "urban+planning+optimization",
    "traffic+flow+optimization",
    "telecommunication+optimization",
    "logistics+optimization",
    "resource+allocation"
]


def is_optimization_related(text):
    """Check if content is related to mathematical optimization"""
    optimization_keywords = [ "optimization", "dynamic programming", "operations research",
    "linear programming", "quadratic programming", "nonlinear programming",
    "integer programming", "convex optimization", "global optimization",
    "constrained optimization", "unconstrained optimization",
    "multi-objective optimization", "stochastic optimization",
    "robust optimization", "online optimization", "discrete optimization",
    "combinatorial optimization", "mathematical programming",
    "formulation of optimization problems", "simplex method",
    "two-phase simplex method", "big m method", "dual simplex method",
    "graphical method","graphical methods", "degeneracy in lp", "cycling in simplex",
    "sensitivity analysis", "duality in lp", "integer linear programming",
    "branch and bound method", "cutting plane method", "gomory cuts",
    "convex quadratic programming", "wolfe's method", "active set method",
    "univariate optimization", "bisection method", "golden section search",
    "newton's method", "multivariate optimization", "gradient descent",
    "steepest descent", "newton-raphson method", "quasi-newton methods",
    "bfgs method", "dfp method", "conjugate gradient method","gradient methods",
    "line search method", "trust region method","penalty method","trust region methods",
    "line search methods", "backtracking line search", "armijo rule","line search method",
    "wolfe conditions", "trust region methods", "saddle points","projection method",
    "local minimizer", "global minimizer", "local maxima", "global maxima",
    "first order optimality condition", "second order optimality condition",
    "hessian matrix", "positive definite hessian", "kkt conditions",
    "karush-kuhn-tucker", "karush-kuhn-tucker conditions","barrier method",
    "lagrange multipliers", "lagrangian function", "stationarity condition",
    "primal feasibility", "dual feasibility", "complementary slackness",
    "constraint qualifications", "slater's condition", "penalty methods",
    "barrier methods", "augmented lagrangian method", "lagrangian duality",
    "strong duality", "weak duality", "dual function", "dual problem",
    "duality gap", "interior point method", "feasible direction method",
    "sequential quadratic programming", "active set strategy",
    "convex sets", "convex functions", "strict convexity","subgradient method"
    "subgradient methods", "projection methods", "primal-dual methods","primal-dual method",
    "ellipsoid method", "pareto optimality", "weighted sum method",
    "goal programming", "ε-constraint method", "multi-objective tradeoff",
    "simulated annealing", "genetic algorithms", "particle swarm optimization",
    "ant colony optimization", "differential evolution", "evolutionary strategies",
    "deterministic global optimization", "random search", "nelder-mead method",
    "portfolio optimization", "network flow optimization", "resource allocation",
    "scheduling optimization", "timetabling problems", "energy optimization",
    "supply chain optimization", "optimization in machine learning",
    "stochastic gradient descent", "mini-batch gradient descent",
    "adam optimizer", "rmsprop", "momentum-based optimization",
    "regularization techniques", "learning rate scheduling",
    "hyperparameter optimization", "bayesian optimization",
    "random search for hyperparameters", "constraint handling techniques",
    "lagrangian relaxation", "quadratic constraints", "equality constraints",
    "inequality constraints", "optimality conditions with constraints",
    "convex constraints", "kkt with multivariate and constraints",
    "optimization under uncertainty", "robust formulations",
    "expected value models", "chance-constrained programming",
    "online convex optimization", "regret minimization",
    "matrix-free optimization methods", "sparse optimization",
    "optimization over manifolds", "distributed optimization",
    "federated optimization", "meta-optimization", "hypergradient descent",
    "trust region reflective algorithm", "block coordinate descent",
    "alternating direction method of multipliers",
    "proximal gradient methods", "variational inequality problems",
    "interior penalty methods", "exterior penalty methods",
    "constraint qualification violations", "non-convex optimization",
    "optimisation","maximize","maximise","minimize","minimise","extrema","objective function", 
    "variational method","cost function", "optimization model", "optimization framework",
    "calculus of variations", "variational principles", "variational methods", "functional optimization",
    "optimal control", "trajectory optimization", "control optimization",
    "bilevel optimization", "inverse optimization", "nonconvex optimization", "complementarity problem",
    "design optimization", "engineering optimization", "structural optimization", "topology optimization",
    "mechanical optimization", "aerospace optimization", "chemical process optimization",
    "electrical optimization", "power system optimization", "manufacturing optimization",
    "convex analysis", "duality theory", "variational inequality",
    "resource optimization", "logistics optimization", "transportation optimization", "urban planning optimization",
    "telecommunication optimization", "water resource optimization", "bioinformatics optimization",
    "expectation maximization", "maximum likelihood estimation", "maximum entropy optimization",
    "game theory", "decision optimization", "equilibrium optimization", "utility optimization",
    # ===== SIMPLE AND BASIC TERMS =====
    "maximize", "minimize", "optimal", "optimize", "optimizing", "maximizing", "minimizing", "least cost", "target function",

    # ===== COMPUTER SCIENCE & ML CONTEXT =====
    "loss minimization", "cost minimization", "objective minimization",
    "model selection", "parameter tuning", "parameter optimization",
    "feature selection", "feature optimization", "model compression",
    "quantization", "pruning", "architecture optimization", "latency optimization",
    "speedup", "inference optimization", "computational graph optimization",
    "gradient clipping", "weight decay", "adaptive learning", "learning optimization",
    "training optimization", "early stopping", "regularized loss", "loss surface",
    "loss landscape", "flat minima", "sharp minima", "overfitting prevention", "search strategy", "search space", "parameter search",

    # ===== EMERGING AND INTERDISCIPLINARY CONTEXTS =====
    "green scheduling", "resource balancing", "edge optimization", "cloud optimization",
    "latency reduction", "energy-efficient computing", "multi-modal optimization",
    "multi-fidelity optimization", "constraint-aware learning", "resource-constrained optimization",
    "bio-inspired optimization", "neuroevolution", "neural architecture tuning",

    # ===== MATH & THEORY EXTENSIONS =====
    "objective landscape", "solution manifold", "search heuristic", "penalized objective",
    "constraint relaxation", "multi-funnel landscape", "noisy optimization", "blackbox tuning",
    "exploration-exploitation", "adaptive strategy", "fitness landscape", "gradient flow",
    "search heuristic", "adaptive objective", "regularized objective", "functional landscape",

    # ===== CONTROL AND SYSTEMS =====
    "system optimization", "model predictive optimization", "resource-constrained control",
    "dynamic resource allocation", "optimal switching", "real-time control optimization"]


    
    # Convert both text and keywords to lowercase for case-insensitive matching
    text_lower = text.lower()
    return any(keyword in text_lower for keyword in optimization_keywords)

# PHASE 1: Collect resource links with checkpointing
print("=" * 50)
print("PHASE 1: Collecting resource links")
print("=" * 50)

# Try to load existing resource links
all_resource_links = load_checkpoint(resource_links_checkpoint)
if all_resource_links:
    all_resource_links = set(all_resource_links)
    print(f"[RESUME] Found {len(all_resource_links)} resource links from previous run")
else:
    all_resource_links = set()
    print("[START] Starting fresh resource link collection")

# Load search progress
search_progress = load_checkpoint(checkpoint_folder / "search_progress.json") or {}

BASE_URL = "https://ocw.mit.edu"

# Automatic driver management - works on any system
service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service, options=chrome_options)

for search_term in search_terms:
    # Skip if already processed
    if search_progress.get(search_term, False):
        print(f"[SKIP] Already processed: {search_term.replace('+', ' ')}")
        continue
        
    print(f"[INFO] Searching for: {search_term.replace('+', ' ')}")
    URL = f"https://ocw.mit.edu/search/?q={search_term}&type=resourcefile"
    
    try:
        driver.get(URL)
        
        # Add delay after page load
        time.sleep(2)
        
        # Scroll to load more content
        print("[INFO] Scrolling through page...")
        scroll_pause = 10
        last_height = driver.execute_script("return document.body.scrollHeight")
        scroll_round = 0
        
        # Store the page source at last valid height
        page_source_at_last_height = driver.page_source
        
        while True:
            scroll_round += 1
            driver.find_element(By.TAG_NAME, "body").send_keys(Keys.END)
            time.sleep(scroll_pause)
            new_height = driver.execute_script("return document.body.scrollHeight")
            print(f"[SCROLL] Round {scroll_round}: new height = {new_height}")
            
            # Check if height decreased by 10% or more
            if new_height < last_height * 0.9:
                print(f"[HEIGHT-DROP] Height decreased from {last_height} to {new_height} (>10% drop). Stopping scroll.")
                break
            
            # Normal exit condition
            if new_height == last_height:
                # Update page source since we reached the end normally
                page_source_at_last_height = driver.page_source
                break
            
            # Update for next iteration
            last_height = new_height
            page_source_at_last_height = driver.page_source
        
        print("✅ Finished scrolling. Parsing HTML...")
        
        # Parse HTML from the last valid height state
        soup = BeautifulSoup(page_source_at_last_height, "html.parser")
        
        # Get resource page links
        resource_links = set()
        for idx, link in enumerate(soup.find_all("a", href=True)):
            href = link["href"]
            if "/resources/" in href:
                full_url = urljoin(BASE_URL, href)
                resource_links.add(full_url)
            if idx % 100 == 0:
                print(f"[LINKS] Scanned {idx} links... found {len(resource_links)} resource links so far.")
        
        all_resource_links.update(resource_links)
        print(f"✅ Found {len(resource_links)} resource pages for '{search_term.replace('+', ' ')}'.")
        
        # Mark search term as completed
        search_progress[search_term] = True
        save_checkpoint(search_progress, checkpoint_folder / "search_progress.json")
        
        # Save resource links checkpoint after each search
        save_checkpoint(all_resource_links, resource_links_checkpoint)
        
        # Add delay between search terms
        print(f"[RATE-LIMIT] Waiting {BATCH_DELAY} seconds before next search...")
        time.sleep(BATCH_DELAY)
        
    except Exception as e:
        print(f"[ERROR] Failed to search for {search_term}: {e}")
        continue

driver.quit()

print(f"✅ Total unique resource pages found: {len(all_resource_links)}")

# PHASE 2: Extract PDF links with checkpointing
print("=" * 50)
print("PHASE 2: Extracting PDF links")
print("=" * 50)

# Try to load existing PDF links
pdf_links = load_checkpoint(pdf_links_checkpoint)
if pdf_links:
    pdf_links = set(pdf_links)
    print(f"[RESUME] Found {len(pdf_links)} PDF links from previous run")
else:
    pdf_links = set()
    print("[START] Starting fresh PDF link extraction")

# Load processing progress
pdf_extraction_progress = load_checkpoint(checkpoint_folder / "pdf_extraction_progress.json") or {}
processed_resources = set(pdf_extraction_progress.get("processed_urls", []))

session = requests.Session()
start_time = datetime.now()
checkpoint_interval = 1000  # Save checkpoint every 50 processed pages
request_count = 0

for idx, resource_url in enumerate(all_resource_links):
    # Skip if already processed
    if resource_url in processed_resources:
        continue
        
    try:
        # Use rate-limited request
        r = rate_limited_request(session, resource_url, timeout=10, request_count=request_count)
        request_count += 1
        
        if r is None:
            continue
            
        page_soup = BeautifulSoup(r.text, "html.parser")
        
        # Get page context for relevance checking
        page_text = page_soup.get_text()
        
        # Only process if page seems related to optimization
        if is_optimization_related(page_text):
            for a in page_soup.find_all("a", href=True):
                if a['href'].endswith(".pdf"):
                    # Additional filtering based on link text and context
                    link_context = a.get_text() + " " + str(a.parent.get_text())
                    pdf_url = urljoin(BASE_URL, a['href'])
                    pdf_links.add(pdf_url)
        
        # Mark as processed
        processed_resources.add(resource_url)
        
        # Save checkpoint periodically
        if (idx + 1) % checkpoint_interval == 0:
            pdf_extraction_progress["processed_urls"] = list(processed_resources)
            save_checkpoint(pdf_extraction_progress, checkpoint_folder / "pdf_extraction_progress.json")
            save_checkpoint(pdf_links, pdf_links_checkpoint)
            print(f"[CHECKPOINT] Saved progress at {idx + 1}/{len(all_resource_links)} pages")
                    
    except Exception as e:
        print(f"[ERROR] Reading {resource_url}: {e}")
    
    # Print status every 60 seconds
    if (datetime.now() - start_time).seconds >= 60:
        print(f"[PDF-SCAN] Scanned {len(processed_resources)}/{len(all_resource_links)} pages — {len(pdf_links)} PDFs found.")
        start_time = datetime.now()  # reset

# Final save of PDF extraction progress
pdf_extraction_progress["processed_urls"] = list(processed_resources)
save_checkpoint(pdf_extraction_progress, checkpoint_folder / "pdf_extraction_progress.json")
save_checkpoint(pdf_links, pdf_links_checkpoint)

print(f"✅ Finished extracting. Found {len(pdf_links)} PDF files.")

# PHASE 3: Download PDFs with checkpointing
print("=" * 50)
print("PHASE 3: Downloading PDFs")
print("=" * 50)

# Load download progress
download_progress = load_checkpoint(download_progress_checkpoint) or {
    "downloaded_files": [],
    "failed_downloads": [],
    "total_downloaded": 0,
    "url_to_filename": {}  # Track URL to filename mapping
}

downloaded_files = set(download_progress["downloaded_files"])
failed_downloads = set(download_progress["failed_downloads"])
total_downloaded = download_progress["total_downloaded"]
url_to_filename = download_progress.get("url_to_filename", {})

print("📥 Starting PDF downloads...")
download_checkpoint_interval = 50  # Save checkpoint every 10 downloads
download_request_count = 0

for i, pdf_url in enumerate(pdf_links):
    # Get safe filename (handles empty names and duplicates)
    safe_filename = get_safe_filename(pdf_url, downloaded_files)
    filename = download_folder / safe_filename
    
    # Skip if already downloaded or failed
    if pdf_url in url_to_filename:
        print(f"[SKIP] Already downloaded: {url_to_filename[pdf_url]}")
        continue
    if pdf_url in failed_downloads:
        print(f"[SKIP] Previously failed: {safe_filename}")
        continue
    
    if filename.exists():
        print(f"[SKIP] File already exists: {safe_filename}")
        downloaded_files.add(safe_filename)
        url_to_filename[pdf_url] = safe_filename
        continue
        
    try:
        print(f"[DOWNLOAD] Downloading {safe_filename}...")
        
        # Add delay before download
        time.sleep(DOWNLOAD_DELAY)
        
        # Additional delay every batch of downloads
        if download_request_count > 0 and download_request_count % BATCH_SIZE == 0:
            print(f"[RATE-LIMIT] Download batch delay after {download_request_count} downloads...")
            time.sleep(BATCH_DELAY)
        
        response = session.get(pdf_url, timeout=30)
        response.raise_for_status()
        download_request_count += 1
        
        with open(filename, "wb") as f:
            f.write(response.content)
        
        downloaded_files.add(safe_filename)
        url_to_filename[pdf_url] = safe_filename
        total_downloaded += 1
        
        if total_downloaded % download_checkpoint_interval == 0:
            print(f"[DOWNLOAD] {total_downloaded} PDFs downloaded so far...")
            # Save checkpoint
            download_progress["downloaded_files"] = list(downloaded_files)
            download_progress["failed_downloads"] = list(failed_downloads)
            download_progress["total_downloaded"] = total_downloaded
            download_progress["url_to_filename"] = url_to_filename
            save_checkpoint(download_progress, download_progress_checkpoint)
            
    except Exception as e:
        print(f"[ERROR] Failed to download {pdf_url}: {e}")
        failed_downloads.add(pdf_url)

# Final save of download progress
download_progress["downloaded_files"] = list(downloaded_files)
download_progress["failed_downloads"] = list(failed_downloads)
download_progress["total_downloaded"] = total_downloaded
download_progress["url_to_filename"] = url_to_filename
save_checkpoint(download_progress, download_progress_checkpoint)

print(f"✅ Done! Total PDFs downloaded: {total_downloaded}")
print(f"📁 Files saved to: {download_folder}")

if failed_downloads:
    print(f"❌ Failed to download {len(failed_downloads)} files:")
    for failed_url in list(failed_downloads)[:5]:  # Show first 5
        print(f"  - {failed_url}")
    if len(failed_downloads) > 5:
        print(f"  ... and {len(failed_downloads) - 5} more")

# Print URL to filename mapping for reference
print("\n" + "=" * 50)
print("URL TO FILENAME MAPPING")
print("=" * 50)
for url, filename in list(url_to_filename.items())[:10]:  # Show first 10
    print(f"{filename} <- {url}")
if len(url_to_filename) > 10:
    print(f"... and {len(url_to_filename) - 10} more mappings")

session.close()

print("\n" + "=" * 50)
print("CHECKPOINTS SUMMARY")
print("=" * 50)
print(f"Resource links: {resource_links_checkpoint}")
print(f"PDF links: {pdf_links_checkpoint}")
print(f"Download progress: {download_progress_checkpoint}")
print(f"Search progress: {checkpoint_folder / 'search_progress.json'}")
print(f"PDF extraction progress: {checkpoint_folder / 'pdf_extraction_progress.json'}")
print("\nTo resume from a checkpoint, simply run the script again!")

print("\n" + "=" * 50)
print("RATE LIMITING SUMMARY")
print("=" * 50)
print(f"Base delay between requests: {RATE_LIMIT_DELAY} seconds")
print(f"Batch delay every {BATCH_SIZE} requests: {BATCH_DELAY} seconds")
print(f"Download delay: {DOWNLOAD_DELAY} seconds")
print("You can adjust these values at the top of the script if needed.")