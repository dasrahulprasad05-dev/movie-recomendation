// ── Autocomplete ──────────────────────────────────────────────────────────
const input = document.getElementById('movieInput');
const acList = document.getElementById('autocomplete');
let acTimeout = null;

if (input) {
  input.addEventListener('input', () => {
    clearTimeout(acTimeout);
    const q = input.value.trim();
    if (q.length < 2) { acList.classList.add('hidden'); return; }
    acTimeout = setTimeout(async () => {
      const res = await fetch(`/autocomplete?q=${encodeURIComponent(q)}`);
      const data = await res.json();
      if (!data.length) { acList.classList.add('hidden'); return; }
      acList.innerHTML = data.map(t =>
        `<div class="auto-item" onclick="selectTitle('${t.replace(/'/g,"\\'")}')">🎬 ${t}</div>`
      ).join('');
      acList.classList.remove('hidden');
    }, 250);
  });

  input.addEventListener('keydown', e => {
    if (e.key === 'Enter') searchMovie();
    if (e.key === 'Escape') acList.classList.add('hidden');
  });

  document.addEventListener('click', e => {
    if (!e.target.closest('#searchBox')) acList.classList.add('hidden');
  });
}

function selectTitle(t) {
  input.value = t;
  acList.classList.add('hidden');
  searchMovie();
}

function quickSearch(t) {
  if (input) {
    input.value = t;
    input.scrollIntoView({ behavior: 'smooth', block: 'center' });
    setTimeout(searchMovie, 300);
  }
}

// ── Search & Recommend ────────────────────────────────────────────────────
async function searchMovie() {
  const movie = input ? input.value.trim() : '';
  if (!movie) return;
  acList && acList.classList.add('hidden');

  document.getElementById('loader').classList.remove('hidden');

  try {
    const res = await fetch('/recommend', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ movie })
    });
    const data = await res.json();

    document.getElementById('loader').classList.add('hidden');

    if (!data.success) {
      showToast(data.msg, 'error'); return;
    }
    renderResults(data.results, data.query_info);
  } catch (err) {
    document.getElementById('loader').classList.add('hidden');
    showToast('Something went wrong. Please try again.', 'error');
  }
}

function renderResults(results, qi) {
  const section = document.getElementById('resultsSection');
  const grid = document.getElementById('resultsGrid');
  const titleEl = document.getElementById('queryTitle');
  const metaEl = document.getElementById('queryMeta');

  titleEl.textContent = qi.title;
  metaEl.textContent = `${qi.year} · Rated ${qi.rating}/10 · Genres: ${qi.genres.join(', ')}`;

  grid.innerHTML = results.map(m => `
    <div class="movie-card" onclick="quickSearch('${m.title.replace(/'/g,"\\'")}')">
      <div class="card-poster">
        <span class="poster-initial">${m.title[0]}</span>
        <div class="card-rating">⭐ ${m.rating}</div>
      </div>
      <div class="card-info">
        <span class="score-badge">🎯 ${m.score}% match</span>
        <h3 class="card-title">${m.title}</h3>
        <div class="card-meta">📅 ${m.year} &nbsp;|&nbsp; ⏱ ${m.runtime} min &nbsp;|&nbsp; 🗳 ${m.votes.toLocaleString()}</div>
        <div class="card-genres">${m.genres.map(g => `<span class="genre-tag">${g}</span>`).join('')}</div>
        <p class="card-overview">${m.overview}</p>
      </div>
    </div>
  `).join('');

  section.classList.remove('hidden');
  section.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function clearResults() {
  document.getElementById('resultsSection').classList.add('hidden');
  if (input) input.value = '';
}

// ── Toast ─────────────────────────────────────────────────────────────────
function showToast(msg, type = 'info') {
  const t = document.createElement('div');
  t.className = `toast toast-${type}`;
  t.textContent = msg;
  Object.assign(t.style, {
    position: 'fixed', bottom: '2rem', right: '2rem',
    background: type === 'error' ? 'rgba(255,101,132,0.15)' : 'rgba(67,197,158,0.15)',
    border: `1px solid ${type === 'error' ? 'rgba(255,101,132,0.4)' : 'rgba(67,197,158,0.4)'}`,
    color: type === 'error' ? '#ff6584' : '#43c59e',
    padding: '0.85rem 1.4rem', borderRadius: '10px',
    fontFamily: 'Inter,sans-serif', fontSize: '0.9rem', zIndex: 9999,
    boxShadow: '0 8px 32px rgba(0,0,0,0.4)',
    animation: 'fadeIn .3s ease'
  });
  document.body.appendChild(t);
  setTimeout(() => t.remove(), 3500);
}

// ── Pre-fill from URL query param ─────────────────────────────────────────
window.addEventListener('DOMContentLoaded', () => {
  const params = new URLSearchParams(window.location.search);
  const q = params.get('q');
  if (q && input) { input.value = q; setTimeout(searchMovie, 500); }
});
