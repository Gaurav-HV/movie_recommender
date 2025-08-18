# build_data.py

import pandas as pd
import pickle
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.metrics.pairwise import cosine_similarity

print("📂 Loading dataset...")
movies = pd.read_csv("tmdb_movies.csv")

# Keep only what we need (title + overview + genres if available)
movies = movies[['title', 'overview']].dropna()

print(f"✅ Loaded {len(movies)} movies")

# --- Step 1: Create movie_dict.pkl ---
movies_dict = movies.to_dict()
with open("movie_dict.pkl", "wb") as f:
    pickle.dump(movies_dict, f)
print("✅ movie_dict.pkl saved")

# --- Step 2: Create similarity.pkl ---
print("⚡ Computing similarity matrix...")

# Combine overview + title (for better recommendations)
movies['combined'] = movies['title'] + " " + movies['overview']

cv = CountVectorizer(max_features=5000, stop_words="english")
vectors = cv.fit_transform(movies['combined']).toarray()

similarity = cosine_similarity(vectors)

with open("similarity.pkl", "wb") as f:
    pickle.dump(similarity, f)

print("✅ similarity.pkl saved")
print("🎉 All files built successfully!")
