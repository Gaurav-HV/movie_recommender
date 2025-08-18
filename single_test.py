import os
import requests
from dotenv import load_dotenv

load_dotenv()
ACCESS_TOKEN = os.getenv("TMDB_ACCESS_TOKEN")

BASE_URL = "https://api.themoviedb.org/3/search/movie"
headers = {"Authorization": f"Bearer {ACCESS_TOKEN}"}

title = "The Dark Knight"
params = {"query": title}

print("Fetching:", title)
resp = requests.get(BASE_URL, headers=headers, params=params, timeout=10)
print("Status:", resp.status_code)
print("Body:", resp.text[:400])  # first 400 chars
