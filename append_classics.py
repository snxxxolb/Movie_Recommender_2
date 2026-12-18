import os
import time
import random
import requests
import pandas as pd
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

API_KEY = "4d0cc69a21cfb47e99ab79cddab21e57"
BASE_URL = "https://api.themoviedb.org/3/discover/movie"

GENRE_MAP = {
    28: "Action", 12: "Adventure", 16: "Animation", 35: "Comedy",
    80: "Crime", 99: "Documentary", 18: "Drama", 10751: "Family",
    14: "Fantasy", 36: "History", 27: "Horror", 10402: "Music",
    9648: "Mystery", 10749: "Romance", 878: "Science Fiction",
    53: "Thriller", 10752: "War"
}

LANG_TAGS = {
    "hi": "Indian Bollywood Hindi cinema",
    "kn": "Indian Sandalwood Kannada cinema",
    "ta": "Indian Kollywood Tamil cinema",
    "te": "Indian Tollywood Telugu cinema",
    "ml": "Indian Mollywood Malayalam cinema"
}

def impute_mood_scores(genre_list):
    humor, rhythm, effort, tension = 2.0, 2.5, 2.5, 2.0
    if "Comedy" in genre_list:
        humor = 4.3
    if any(g in genre_list for g in ["Thriller", "Horror", "Mystery", "Crime"]):
        tension = 4.4
    if any(g in genre_list for g in ["Action", "Adventure"]):
        rhythm = 4.3
        tension = max(tension, 3.8)
    if any(g in genre_list for g in ["Drama", "History", "Documentary"]):
        effort = 3.8
    if any(g in genre_list for g in ["Romance", "Family"]):
        humor = max(humor, 3.0)
        tension = min(tension, 2.0)
    return humor, rhythm, effort, tension

# Load existing 969 movies so we append rather than overwrite
rows = pd.read_csv("indian_movies.csv").to_dict("records") if os.path.exists("indian_movies.csv") else []
print(f"Loaded {len(rows)} existing Indian movies. Fetching all-time top-voted Indian classics...")

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
})
retries = Retry(total=5, backoff_factor=2.0, status_forcelist=[429, 500, 502, 503, 504])
session.mount("https://", HTTPAdapter(max_retries=retries))

for page in range(1, 41):  # 40 pages x 20 = 800 all-time top Indian movies
    params = {
        "api_key": API_KEY,
        "with_origin_country": "IN",
        "sort_by": "vote_count.desc",
        "page": page
    }

    page_fetched = False
    for attempt in range(1, 4):
        try:
            resp = session.get(BASE_URL, params=params, timeout=15)
            if resp.status_code != 200:
                print(f"Stopped at page {page}: HTTP {resp.status_code}")
                break

            for item in resp.json().get("results", []):
                title = item.get("title", "").strip()
                overview = item.get("overview", "").strip()
                if not title or not overview:
                    continue

                genre_names = [GENRE_MAP[gid] for gid in item.get("genre_ids", []) if gid in GENRE_MAP]
                genre_str = " ".join(genre_names) if genre_names else "Drama"
                release_date = item.get("release_date", "")
                year = int(release_date[:4]) if len(release_date) >= 4 else 2020
                lang_note = LANG_TAGS.get(item.get("original_language", ""), "Indian cinema")
                humor, rhythm, effort, tension = impute_mood_scores(genre_names)

                rows.append({
                    "title": title,
                    "year": year,
                    "genre": genre_str,
                    "directors": "",
                    "actors": "",
                    "description": overview,
                    "notes": lang_note,
                    "humor": humor,
                    "rhythm": rhythm,
                    "effort": effort,
                    "tension": tension,
                    "avg_vote": round(float(item.get("vote_average", 6.5)), 1)
                })

            df_combined = pd.DataFrame(rows).drop_duplicates(subset=["title", "year"])
            df_combined.to_csv("indian_movies.csv", index=False)
            print(f"Page {page}/40 saved ({len(df_combined)} total unique Indian movies)")
            page_fetched = True
            break

        except requests.exceptions.RequestException:
            print(f"Connection reset on page {page} (attempt {attempt}/3). Waiting 10s...")
            time.sleep(10)

    if not page_fetched:
        break

    time.sleep(random.uniform(1.5, 2.2))
    if page % 10 == 0 and page < 40:
        time.sleep(6)

print("Done! Delete append_classics.py and refresh Streamlit.")