# retry_failed.py
import os
import time
import random
import logging
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import pandas as pd
from dotenv import load_dotenv

load_dotenv()
ACCESS_TOKEN = os.getenv("TMDB_ACCESS_TOKEN")
if not ACCESS_TOKEN:
    raise SystemExit("TMDB_ACCESS_TOKEN not set in .env")

BASE_URL = "https://api.themoviedb.org/3/search/movie"
IMAGE_BASE = "https://image.tmdb.org/t/p/w500"
HEADERS = {
    "Authorization": f"Bearer {ACCESS_TOKEN}",
    "Accept": "application/json",
    "User-Agent": "movie-recommender/1.0"
}

logging.basicConfig(
    filename="retry_failed.log",
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)

def _build_session():
    session = requests.Session()
    retries = Retry(
        total=10, connect=5, read=5, status=5, backoff_factor=0.8,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["HEAD", "GET", "OPTIONS"]
    )
    adapter = HTTPAdapter(max_retries=retries, pool_connections=10, pool_maxsize=10)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers.update(HEADERS)
    return session

session = _build_session()

def fetch_one(title: str, tries: int = 3):
    params = {"query": title, "include_adult": "false", "language": "en-US"}
    for attempt in range(1, tries + 1):
        try:
            r = session.get(BASE_URL, params=params, timeout=(5, 20))
            if r.status_code == 200:
                j = r.json()
                res = j.get("results", [])
                if res and res[0].get("poster_path"):
                    return IMAGE_BASE + res[0]["poster_path"]
                return None
            elif r.status_code in (401, 403):
                logging.error("Auth error for %s: %s", title, r.text[:200])
                return None
            else:
                logging.warning("Status %s for %s: %s", r.status_code, title, r.text[:200])
        except requests.exceptions.RequestException as e:
            logging.warning("Network error for %s (attempt %d/%d): %r", title, attempt, tries, e)
        time.sleep((2 ** (attempt - 1)) * 0.5 + random.uniform(0, 0.4))
    return None

def main():
    csv_file = os.getenv("CSV_FILE", "tmdb_movies_with_posters.csv")
    errors_file = os.getenv("ERRORS_FILE", "errors.log")

    if not os.path.exists(errors_file):
        print("No errors.log found; nothing to retry.")
        return

    df = pd.read_csv(csv_file)
    if "title" not in df.columns or "poster_url" not in df.columns:
        raise SystemExit("CSV must have 'title' and 'poster_url' columns")

    with open(errors_file, "r", encoding="utf-8") as f:
        titles = [line.strip() for line in f if line.strip()]

    fixed, still = [], []
    for t in titles:
        print("🔁 Retrying:", t)
        url = fetch_one(t)
        if url:
            df.loc[df["title"] == t, "poster_url"] = url
            fixed.append(t)
        else:
            still.append(t)
        time.sleep(0.4)

    df.to_csv(csv_file, index=False)
    print(f"📁 Updated CSV saved: {csv_file}")

    with open(errors_file, "w", encoding="utf-8") as f:
        for t in still:
            f.write(t + "\n")

    print(f"🎉 Retry complete. Fixed: {len(fixed)} | Still failing: {len(still)}")

if __name__ == "__main__":
    main()
