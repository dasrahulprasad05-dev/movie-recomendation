from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import pickle, json, sqlite3, hashlib, os
import pandas as pd
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'movieml_secret_2024'

# ── Load model ──────────────────────────────────────────────────────────────
BASE = os.path.dirname(os.path.abspath(__file__))
df = pd.read_pickle(os.path.join(BASE, 'model', 'movies_df.pkl'))
with open(os.path.join(BASE, 'model', 'cosine_sim.pkl'), 'rb') as f:
    cosine_sim = pickle.load(f)

titles = df['title'].tolist()
title_index = {t.lower(): i for i, t in enumerate(titles)}

# ── DB setup ─────────────────────────────────────────────────────────────────
DB = os.path.join(BASE, 'users.db')

def init_db():
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.execute('''CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        created_at TEXT NOT NULL
    )''')
    cur.execute('''CREATE TABLE IF NOT EXISTS history(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        query_movie TEXT NOT NULL,
        recommended TEXT NOT NULL,
        searched_at TEXT NOT NULL,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )''')
    con.commit()
    con.close()

init_db()

def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

def get_db():
    return sqlite3.connect(DB)

# ── Recommendation logic ─────────────────────────────────────────────────────
def recommend(movie_title, n=10):
    key = movie_title.lower().strip()
    if key not in title_index:
        matches = [t for t in title_index if key in t]
        if not matches:
            return [], None
        key = matches[0]
    idx = title_index[key]
    scores = list(enumerate(cosine_sim[idx]))
    scores = sorted(scores, key=lambda x: x[1], reverse=True)[1:n+1]
    results = []
    for i, score in scores:
        row = df.iloc[i]
        results.append({
            'title': row['title'],
            'genres': row['genres_list'],
            'cast': row['cast_list'],
            'director': row['director'],
            'rating': round(float(row['vote_average']), 1),
            'votes': int(row['vote_count']),
            'year': str(row['year']),
            'runtime': int(row['runtime']) if pd.notna(row['runtime']) else 'N/A',
            'overview': str(row['overview'])[:200] + '...' if len(str(row['overview'])) > 200 else str(row['overview']),
            'score': round(float(score) * 100, 1)
        })
    query_info = {
        'title': df.iloc[idx]['title'],
        'genres': df.iloc[idx]['genres_list'],
        'rating': round(float(df.iloc[idx]['vote_average']), 1),
        'year': str(df.iloc[idx]['year'])
    }
    return results, query_info

def get_popular(n=12):
    top = df.nlargest(n, 'popularity')
    return [{
        'title': row['title'],
        'genres': row['genres_list'],
        'rating': round(float(row['vote_average']), 1),
        'year': str(row['year']),
        'overview': str(row['overview'])[:150] + '...'
    } for _, row in top.iterrows()]

def get_stats():
    from collections import Counter
    genres_flat = [g for gl in df['genres_list'] for g in gl]
    genre_counts = Counter(genres_flat).most_common(8)
    avg_rating = round(df['vote_average'].mean(), 2)
    top_year = df['year'].value_counts().idxmax()
    return {
        'total_movies': len(df),
        'avg_rating': avg_rating,
        'top_genre': genre_counts[0][0] if genre_counts else 'N/A',
        'top_year': top_year,
        'genre_counts': dict(genre_counts)
    }

# ── Routes ───────────────────────────────────────────────────────────────────
@app.route('/')
def index():
    popular = get_popular()
    stats = get_stats()
    return render_template('index.html', popular=popular, stats=stats,
                           user=session.get('username'))

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        data = request.get_json()
        username = data.get('username', '').strip()
        email    = data.get('email', '').strip()
        password = data.get('password', '')
        if not username or not email or not password:
            return jsonify({'success': False, 'msg': 'All fields required.'})
        if len(password) < 6:
            return jsonify({'success': False, 'msg': 'Password must be at least 6 characters.'})
        con = get_db()
        try:
            con.execute(
                'INSERT INTO users(username,email,password,created_at) VALUES(?,?,?,?)',
                (username, email, hash_pw(password), datetime.now().strftime('%Y-%m-%d %H:%M'))
            )
            con.commit()
            return jsonify({'success': True, 'msg': 'Account created! Please login.'})
        except sqlite3.IntegrityError:
            return jsonify({'success': False, 'msg': 'Username or email already exists.'})
        finally:
            con.close()
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        data = request.get_json()
        username = data.get('username', '').strip()
        password = data.get('password', '')
        con = get_db()
        user = con.execute(
            'SELECT id, username FROM users WHERE username=? AND password=?',
            (username, hash_pw(password))
        ).fetchone()
        con.close()
        if user:
            session['user_id']  = user[0]
            session['username'] = user[1]
            return jsonify({'success': True})
        return jsonify({'success': False, 'msg': 'Invalid credentials.'})
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    con = get_db()
    rows = con.execute(
        'SELECT query_movie, recommended, searched_at FROM history '
        'WHERE user_id=? ORDER BY searched_at DESC LIMIT 50',
        (session['user_id'],)
    ).fetchall()
    con.close()
    history = [{'query': r[0], 'recommended': json.loads(r[1]), 'time': r[2]} for r in rows]
    return render_template('dashboard.html', history=history, username=session['username'])

@app.route('/recommend', methods=['POST'])
def recommend_api():
    data  = request.get_json()
    movie = data.get('movie', '').strip()
    if not movie:
        return jsonify({'success': False, 'msg': 'Enter a movie title.'})
    results, query_info = recommend(movie)
    if not results:
        return jsonify({'success': False, 'msg': f'Movie "{movie}" not found in dataset.'})
    if 'user_id' in session:
        con = get_db()
        con.execute(
            'INSERT INTO history(user_id,query_movie,recommended,searched_at) VALUES(?,?,?,?)',
            (session['user_id'], query_info['title'],
             json.dumps([r['title'] for r in results[:5]]),
             datetime.now().strftime('%Y-%m-%d %H:%M'))
        )
        con.commit()
        con.close()
    return jsonify({'success': True, 'results': results, 'query_info': query_info})

@app.route('/autocomplete')
def autocomplete():
    q = request.args.get('q', '').lower().strip()
    if len(q) < 2:
        return jsonify([])
    matches = [t for t in titles if q in t.lower()][:8]
    return jsonify(matches)

@app.route('/api/stats')
def api_stats():
    return jsonify(get_stats())

if __name__ == '__main__':
    app.run(debug=True, port=5000)
