import streamlit as st
import streamlit.components.v1 as components
import pickle
import pandas as pd
import requests
import os
import time
import random
import logging
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from dotenv import load_dotenv

# Make Streamlit content area wide so our iframe can expand
st.set_page_config(layout="wide")

# -------------------------------
# 🔑 Setup TMDB API
# -------------------------------
load_dotenv()
ACCESS_TOKEN = os.getenv("TMDB_ACCESS_TOKEN")
BASE_URL = "https://api.themoviedb.org/3/search/movie"
DETAILS_URL = "https://api.themoviedb.org/3/movie"
IMAGE_BASE = "https://image.tmdb.org/t/p/w500"
HEADERS = {
    "Authorization": f"Bearer {ACCESS_TOKEN}",
    "Accept": "application/json",
    "User-Agent": "movie-recommender/1.0"
}

def _build_session():
    session = requests.Session()
    retries = Retry(
        total=5, connect=3, read=3, status=3,
        backoff_factor=0.6,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["HEAD", "GET", "OPTIONS"]
    )
    adapter = HTTPAdapter(max_retries=retries, pool_connections=10, pool_maxsize=10)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers.update(HEADERS)
    return session

session = _build_session()

def fetch_movie_details(title, max_local_retries=3):
    """Return poster, genres, cast, director for a movie."""
    params = {"query": title, "include_adult": "false", "language": "en-US"}
    for attempt in range(1, max_local_retries + 1):
        try:
            resp = session.get(BASE_URL, params=params, timeout=(5, 20))
            if resp.status_code == 200:
                results = resp.json().get("results", [])
                if results:
                    movie_id = results[0]["id"]
                    poster = IMAGE_BASE + results[0]["poster_path"] if results[0].get("poster_path") else "https://via.placeholder.com/500x750?text=No+Poster"

                    # Fetch details (genres, credits)
                    details = session.get(f"{DETAILS_URL}/{movie_id}", params={"append_to_response": "credits"}, timeout=(5, 20))
                    if details.status_code == 200:
                        djson = details.json()
                        genres = [g["name"] for g in djson.get("genres", [])]
                        cast = [c["name"] for c in djson.get("credits", {}).get("cast", [])[:3]]
                        crew = djson.get("credits", {}).get("crew", [])
                        director = next((c["name"] for c in crew if c.get("job") == "Director"), None)
                        return poster, genres, cast, director
                    return poster, [], [], None
        except requests.exceptions.RequestException as e:
            logging.warning("Details fetch failed (%s, attempt %d/%d): %s", title, attempt, max_local_retries, e)
        time.sleep((2 ** (attempt - 1)) * 0.5 + random.uniform(0, 0.3))
    return "https://via.placeholder.com/500x750?text=No+Poster", [], [], None

# -------------------------------
# 📂 Load Models & Data
# -------------------------------
try:
    movies_dict = pickle.load(open('movie_dict_enhanced.pkl', 'rb'))
    similarity = pickle.load(open('similarity_enhanced.pkl', 'rb'))
    model_type = "enhanced"
except FileNotFoundError:
    movies_dict = pickle.load(open('movie_dict.pkl', 'rb'))
    similarity = pickle.load(open('similarity.pkl', 'rb'))
    model_type = "basic"

movies = pd.DataFrame(movies_dict)

# -------------------------------
# 🎬 Recommendation Logic
# -------------------------------
def recommend(movie):
    idx = movies[movies['title'] == movie].index[0]
    distances = list(enumerate(similarity[idx]))
    movies_list = sorted(distances, key=lambda x: x[1], reverse=True)[1:6]

    recommendations = []
    for i in movies_list:
        title = movies.iloc[i[0]].title
        poster, genres, cast, director = fetch_movie_details(title)
        recommendations.append({
            "title": title,
            "poster": poster,
            "genres": genres,
            "cast": cast,
            "director": director
        })
    return recommendations

# -------------------------------
# 🖥️ Streamlit UI
# -------------------------------
st.markdown(
    "<h1 style='text-align:center;font-size:42px;color:white;background-color:#141414;padding:20px;border-radius:10px;'>🎬 Movie Recommender System</h1>",
    unsafe_allow_html=True
)

selected_movie_name = st.selectbox(
    'Select a movie to get recommendations:',
    movies['title'].values
)

if st.button('Recommend'):
    recs = recommend(selected_movie_name)

    # Build card HTML
    cards = []
    for r in recs:
        genres = "🎭 " + ", ".join(r["genres"]) if r["genres"] else ""
        cast = "👥 " + ", ".join(r["cast"]) if r["cast"] else ""
        director = "🎬 " + r["director"] if r["director"] else ""
        cards.append(
            f'''
<div class="movie-card">
  <img src="{r["poster"]}" class="movie-poster" loading="lazy">
  <div class="movie-title">{r["title"]}</div>
  <div class="movie-meta">{genres}</div>
  <div class="movie-meta">{cast}</div>
  <div class="movie-meta">{director}</div>
</div>
'''.strip()
        )

    # NOTE: wrapper makes the black band full-width of the iframe; the iframe is made wide via width=1200 below.
    html = f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8" />
<style>
  /* keep the rest of the Streamlit page white; only the band is dark */
  body {{
    margin: 0;
    font-family: Arial, sans-serif;
    background: transparent;
  }}
  .carousel-wrapper {{
    max-width: 1200px;           /* desktop width */
    margin: 0 auto;              /* center in iframe */
  }}
  .movie-carousel {{
    position: relative;
    width: 100%;
    background-color: #141414;
    padding: 28px 0;
    border-radius: 10px;
    overflow: hidden;
  }}
  .movie-container {{
    display: flex;
    gap: 20px;
    overflow-x: auto;
    scroll-behavior: smooth;
    padding-left: 40px;
    padding-right: 120px;   /* more space at right so last card fully visible */
    box-sizing: border-box;
  }}
  .movie-container::-webkit-scrollbar {{
    display: none;
  }}
  .movie-card {{
    flex: 0 0 auto;
    width: 220px;
    color: white;
    transition: transform 0.3s ease;
  }}
  .movie-card:hover {{
    transform: scale(1.12);
  }}
  .movie-poster {{
    border-radius: 12px;
    box-shadow: 0 6px 12px rgba(0,0,0,0.6);
    width: 100%;
  }}
  .movie-title {{
    font-weight: bold;
    text-align: center;
    margin-top: 8px;
    font-size: 16px;
  }}
  .movie-meta {{
    font-size: 12px;
    color: #b3b3b3;
    text-align: center;
  }}
  .arrow {{
    position: absolute;
    top: 40%;
    font-size: 35px;
    background: rgba(20,20,20,0.7);
    color: white;
    border: none;
    cursor: pointer;
    z-index: 2;
    padding: 10px 14px;
    border-radius: 50%;
    opacity: 0;
    pointer-events: none;
    transition: opacity .3s ease;
  }}
  .arrow-left {{ left: 10px; }}
  .arrow-right {{ right: 10px; }}
  .movie-carousel:hover .arrow {{
    opacity: 1;
    pointer-events: auto;
  }}

  /* laptop/tablet responsiveness */
  @media (max-width: 1280px) {{
    .carousel-wrapper {{ max-width: calc(100vw - 80px); }}
  }}
</style>
</head>
<body>
  <div class="carousel-wrapper">
    <div class="movie-carousel">
      <button class="arrow arrow-left" onclick="scrollCarousel(-1)">&#10094;</button>
      <div class="movie-container" id="carousel">
        {''.join(cards)}
      </div>
      <button class="arrow arrow-right" onclick="scrollCarousel(1)">&#10095;</button>
    </div>
  </div>

<script>
  function scrollCarousel(dir) {{
    const c = document.getElementById('carousel');
    const amt = 240; // card width + gap
    c.scrollBy({{ left: dir * amt, behavior: 'smooth' }});
  }}
</script>
</body>
</html>
""".strip()

    # Make the iframe wide so the black band fills most of the page width
    components.html(html, height=680, width=1200, scrolling=False)
