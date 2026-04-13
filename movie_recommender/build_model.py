"""
build_model.py — Run this once to build and save the ML model.
Place tmdb_5000_movies.csv and tmdb_5000_credits.csv in the same folder.
"""
import pandas as pd
import numpy as np
import ast, pickle, os
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

print("📂 Loading data...")
movies = pd.read_csv('tmdb_5000_movies.csv')
credits = pd.read_csv('tmdb_5000_credits.csv')

print("🔗 Merging datasets...")
credits.rename(columns={'movie_id':'id'}, inplace=True)
df = movies.merge(credits, on='id')
df = df[['id','title_x','genres','keywords','cast','crew','overview','vote_average','vote_count','popularity','release_date','runtime']]
df.rename(columns={'title_x':'title'}, inplace=True)

print("🧹 Cleaning data...")
df = df.dropna(subset=['overview']).copy()
df['runtime'] = df['runtime'].fillna(df['runtime'].median())
df['release_date'] = df['release_date'].fillna('Unknown')

def extract_names(text, limit=3):
    try:
        return [i['name'] for i in ast.literal_eval(text)[:limit]]
    except: return []

def get_director(text):
    try:
        for c in ast.literal_eval(text):
            if c['job'] == 'Director': return [c['name'].replace(' ','')]
        return []
    except: return []

df['genres_list']   = df['genres'].apply(lambda x: extract_names(x, 5))
df['keywords_list'] = df['keywords'].apply(lambda x: extract_names(x, 5))
df['cast_list']     = df['cast'].apply(lambda x: extract_names(x, 3))
df['director']      = df['crew'].apply(get_director)
df['year']          = df['release_date'].apply(lambda x: str(x)[:4] if x != 'Unknown' else 'Unknown')

df['tags'] = (
    df['overview'].fillna('') + ' ' +
    df['genres_list'].apply(' '.join) + ' ' +
    df['keywords_list'].apply(' '.join) + ' ' +
    df['cast_list'].apply(' '.join) + ' ' +
    df['director'].apply(' '.join)
).str.lower()

print("🔢 Building TF-IDF matrix...")
tfidf = TfidfVectorizer(max_features=5000, stop_words='english')
matrix = tfidf.fit_transform(df['tags'])
cosine_sim = cosine_similarity(matrix)
print(f"   Matrix shape: {cosine_sim.shape}")

os.makedirs('model', exist_ok=True)
df_save = df[['id','title','genres_list','cast_list','director','vote_average','vote_count','popularity','year','runtime','overview']].reset_index(drop=True)
df_save.to_pickle('model/movies_df.pkl')
with open('model/cosine_sim.pkl','wb') as f:
    pickle.dump(cosine_sim, f)

print(f"✅ Model saved! {len(df_save)} movies indexed.")
