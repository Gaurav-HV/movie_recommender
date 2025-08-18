# build_data_enhanced.py

import pandas as pd
import pickle
import ast
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.metrics.pairwise import cosine_similarity

print("📂 Loading dataset...")
movies = pd.read_csv("tmdb_movies.csv")

# --- Step 1: Safe parsing of JSON-like columns ---
def safe_parse(x):
    try:
        return ast.literal_eval(x)
    except:
        return []

def convert_genres(obj):
    return [d['name'].replace(" ", "") for d in safe_parse(obj)]

def convert_cast(obj):
    return [d['name'].replace(" ", "") for d in safe_parse(obj)[:3]]  # top 3 actors

def fetch_director(obj):
    for d in safe_parse(obj):
        if d.get('job') == 'Director':
            return [d['name'].replace(" ", "")]
    return []

# --- Step 2: Keep only the useful columns ---
required_cols = ['id', 'title', 'genres', 'cast', 'crew', 'overview']
for col in required_cols:
    if col not in movies.columns:
        movies[col] = ""

movies = movies[required_cols]
movies.dropna(inplace=True)

# --- Step 3: Transform columns into clean tokens ---
movies['genres'] = movies['genres'].apply(convert_genres)
movies['cast'] = movies['cast'].apply(convert_cast)
movies['crew'] = movies['crew'].apply(fetch_director)
movies['overview'] = movies['overview'].apply(lambda x: x.split())

# Create tags = overview + genres + cast + crew
movies['tags'] = movies['overview'] + movies['genres'] + movies['cast'] + movies['crew']

# Final dataframe
new_df = movies[['id', 'title', 'tags']]
new_df['tags'] = new_df['tags'].apply(lambda x: " ".join(x).lower())

print(f"✅ Processed {len(new_df)} movies with enriched tags")

# --- Step 4: Vectorize + similarity ---
cv = CountVectorizer(max_features=5000, stop_words='english')
vectors = cv.fit_transform(new_df['tags']).toarray()

similarity = cosine_similarity(vectors)

# --- Step 5: Save Pickle Files ---
with open("movie_dict_enhanced.pkl", "wb") as f:
    pickle.dump(new_df.to_dict(), f)

with open("similarity_enhanced.pkl", "wb") as f:
    pickle.dump(similarity, f)

print("🎉 Enhanced files built successfully:")
print("   - movie_dict_enhanced.pkl")
print("   - similarity_enhanced.pkl")
