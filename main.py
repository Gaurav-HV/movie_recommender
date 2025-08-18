import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import matplotlib.pyplot as plt
import seaborn as sns

# ===============================
# STEP 1: Load dataset
# ===============================
# Make sure your CSV has at least 'title' and 'overview' columns
movies = pd.read_csv("tmdb_movies.csv")  
movies = movies[['title', 'overview']].dropna()

# ===============================
# STEP 2: Text vectorization (TF-IDF)
# ===============================
tfidf = TfidfVectorizer(stop_words="english")
tfidf_matrix = tfidf.fit_transform(movies['overview'])

# ===============================
# STEP 3: Compute cosine similarity
# ===============================
cosine_sim = cosine_similarity(tfidf_matrix, tfidf_matrix)

# Map titles to index
indices = pd.Series(movies.index, index=movies['title']).drop_duplicates()

# ===============================
# STEP 4: Recommendation Function
# ===============================
def recommend_movies(title, num_recommendations=5, visualize=False):
    if title not in indices:
        print(f"❌ Movie '{title}' not found in dataset. Try another title.")
        return
    
    # Get index of the chosen movie
    idx = indices[title]

    # Get similarity scores
    sim_scores = list(enumerate(cosine_sim[idx]))
    sim_scores = sorted(sim_scores, key=lambda x: x[1], reverse=True)
    sim_scores = sim_scores[1:num_recommendations+1]  # skip the movie itself

    # Get recommended movie indices and scores
    movie_indices = [i[0] for i in sim_scores]
    scores = [i[1] for i in sim_scores]
    recommended_movies = movies['title'].iloc[movie_indices]

    # ===============================
    # TERMINAL OUTPUT
    # ===============================
    print(f"\n🎬 Because you watched: {title}")
    print("-------------------------------------------------")
    for i, (movie, score) in enumerate(zip(recommended_movies, scores), 1):
        print(f"{i}. {movie} (Score: {score:.2f})")
    print("-------------------------------------------------\n")

    # ===============================
    # VISUALIZATION (Optional)
    # ===============================
    if visualize:
        plt.figure(figsize=(8, 5))
        sns.barplot(x=scores, y=recommended_movies, palette="Blues_d")
        plt.xlabel("Similarity Score")
        plt.ylabel("Movie Title")
        plt.title(f"Top {num_recommendations} recommendations for '{title}'")
        plt.show()

        # Heatmap
        plt.figure(figsize=(7, 5))
        sim_matrix = cosine_sim[idx, movie_indices].reshape(1, -1)
        sns.heatmap(sim_matrix, annot=True, xticklabels=recommended_movies, yticklabels=[title], cmap="Blues")
        plt.title("Similarity Heatmap")
        plt.show()


# ===============================
# STEP 5: Test
# ===============================
# Example usage:
recommend_movies("The Dark Knight", visualize=True)
