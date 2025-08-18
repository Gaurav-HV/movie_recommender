# fetch_posters.py
import os
import time
import random
import logging
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import pandas as pd
from dotenv import load_dotenv

# ----------------------- Setup -----------------------
load_dotenv()
ACCESS_TOKEN = os.getenv("TMDB_ACCESS_TOKEN")
if not ACCESS_TOKEN:
    raise SystemExit("TMDB_ACCESS_TOKEN not set in .env")

# Set TMDB_FORCE_IPV4=1 in your environment if you still get 10054
FORCE_IPV4 = os.getenv("TMDB_FORCE_IPV4", "0") == "1"

BASE_URL = "https://api.themoviedb.org/3/search/movie"
IMAGE_BASE = "https://image.tmdb.org/t/p/w500"

HEADERS = {
    "Authorization": f"Bearer {ACCESS_TOKEN}",
    "Accept": "application/json",
    "User-Agent": "movie-recommender/1.0 (+local)"
}

logging.basicConfig(
    filename="fetch_posters.log",
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)

def _build_session():
    session = requests.Session()
    retries = Retry(
        total=10,            # overall
        connect=5,           # TCP connect errors
        read=5,              # read timeouts / resets
        status=5,            # HTTP 429/5xx
        backoff_factor=0.8,  # 0.8, 1.6, 3.2, ...
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["HEAD", "GET", "OPTIONS"]
    )
    adapter = HTTPAdapter(max_retries=retries, pool_connections=10, pool_maxsize=10)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers.update(HEADERS)
    return session

session = _build_session()

# Optional IPv4-only workaround for some Windows networks/CDNs that reset IPv6 TCP
if FORCE_IPV4:
    try:
        import urllib3.util.connection as urllib3_cn, socket
        urllib3_cn.allowed_gai_family = lambda: socket.AF_INET
        logging.info("IPv4-only mode enabled.")
    except Exception as e:
        logging.warning("IPv4-only fallback failed to set: %s", e)

def fetch_poster_path(title: str, max_local_retries: int = 3):
    """Return full poster URL for the first TMDB search hit, or None."""
    params = {"query": title, "include_adult": "false", "language": "en-US"}

    # Local retries with jitter on top of adapter-level retries
    for attempt in range(1, max_local_retries + 1):
        try:
            resp = session.get(BASE_URL, params=params, timeout=(5, 20))
            if resp.status_code == 200:
                data = resp.json()
                results = data.get("results", [])
                if results:
                    poster_path = results[0].get("poster_path")
                    if poster_path:
                        return f"{IMAGE_BASE}{poster_path}"
                return None
            elif resp.status_code in (401, 403):
                # Token/permission issues — don't spin forever
                logging.error("Auth error (%s) for %s: %s", resp.status_code, title, resp.text[:300])
                return None
            else:
                logging.warning("Status %s for %s: %s", resp.status_code, title, resp.text[:200])
        except requests.exceptions.RequestException as e:
            logging.warning("Network error for %s (attempt %d/%d): %r", title, attempt, max_local_retries, e)

        # Exponential backoff with jitter
        time.sleep((2 ** (attempt - 1)) * 0.5 + random.uniform(0, 0.4))

    return None

def main():
    source_csv = os.getenv("SOURCE_CSV", "tmdb_movies.csv")
    out_csv = os.getenv("OUT_CSV", "tmdb_movies_with_posters.csv")

    df = pd.read_csv(source_csv)
    if "title" not in df.columns:
        raise SystemExit(f"'title' column missing in {source_csv}")

    posters, errors = [], []
    for title in df["title"]:
        print(f"🔍 Fetching: {title}")
        url = fetch_poster_path(title)
        posters.append(url)
        if not url:
            errors.append(title)
        time.sleep(0.4)  # be nice to the API/CDN

    df["poster_url"] = posters
    df.to_csv(out_csv, index=False)
    print(f"🎉 Done! Posters saved to {out_csv}")

    if errors:
        with open("errors.log", "w", encoding="utf-8") as f:
            f.write("\n".join(errors) + "\n")
        print(f"⚠️  {len(errors)} titles failed. See errors.log to retry later.")

if __name__ == "__main__":
    main()
