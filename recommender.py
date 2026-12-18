import os
import re
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer, ENGLISH_STOP_WORDS
from sklearn.metrics.pairwise import linear_kernel


class CineGrowEngine:
    def __init__(self, base_csv="filmtv_movies.csv", indian_csv="indian_movies.csv"):
        self.df = self._load_and_preprocess(base_csv, indian_csv)
        self.tfidf = TfidfVectorizer(
            stop_words="english",
            max_features=25000,
            ngram_range=(1, 2),
            sublinear_tf=True
        )
        self.tfidf_matrix = self.tfidf.fit_transform(self.df["combined_features"])
        self.title_to_idx = pd.Series(self.df.index, index=self.df["title"]).drop_duplicates()

        # Precompute normalized token sets for title-mention matching in Story Search
        self._title_tokens = [
            set(re.findall(r"[a-z0-9]+", t.lower())) - ENGLISH_STOP_WORDS
            for t in self.df["title"]
        ]

    def _load_and_preprocess(self, base_csv, indian_csv):
        """Loads FilmTV + Indian datasets, tags catalog origin, removes non-school friendly features, and fills missing values."""
        df = pd.read_csv(base_csv)
        df["catalog"] = "Global"
        if "country" in df.columns:
            is_indian_base = df["country"].fillna("").astype(str).str.contains("india", case=False, regex=False)
            df.loc[is_indian_base, "catalog"] = "Indian"

        if os.path.exists(indian_csv):
            indian_df = pd.read_csv(indian_csv)
            indian_df["catalog"] = "Indian"
            df = pd.concat([df, indian_df], ignore_index=True)

        # Drop erotism column if present (school-friendly filter)
        if "erotism" in df.columns:
            df = df.drop(columns=["erotism"])

        # Clean titles and deduplicate (keep="last" preserves Indian catalog entries on overlap)
        df["title"] = df["title"].astype(str).str.strip()
        df = df[df["title"] != ""].drop_duplicates(subset=["title"], keep="last").reset_index(drop=True)

        # Fill missing values in textual columns
        for col in ["description", "genre", "directors", "actors", "notes"]:
            if col not in df.columns:
                df[col] = ""
            df[col] = df[col].fillna("").astype(str)

        # Ensure numeric mood and metadata columns are valid
        for col in ["humor", "tension", "rhythm", "effort"]:
            if col not in df.columns:
                df[col] = 2.5
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(2.5).clip(0, 5)

        df["avg_vote"] = pd.to_numeric(df.get("avg_vote", 6.0), errors="coerce").fillna(6.0)
        df["year"] = pd.to_numeric(df.get("year", 2020), errors="coerce").fillna(2020).astype(int)

        clean_titles = df["title"].str.replace(r"[^a-zA-Z0-9\s]", " ", regex=True)

        # Weighted metadata soup so franchise titles, genres, directors, and plot keywords match reliably
        df["combined_features"] = (
            (clean_titles + " ") * 3
            + (df["genre"] + " ") * 2
            + (df["directors"] + " ") * 2
            + df["actors"] + " "
            + (df["description"] + " ") * 2
            + df["notes"]
        )
        return df

    def _calibrate_similarity(self, raw_sim):
        """Maps sparse TF-IDF cosine similarity onto an intuitive [0, 0.999] scale."""
        clipped = np.clip(raw_sim, 0.0, 1.0)
        return np.clip(np.power(clipped, 0.55) * 1.15, 0.0, 0.999)

    def _get_catalog_mask(self, catalog):
        if not catalog or catalog in ("All", "All Movies"):
            return np.ones(len(self.df), dtype=bool)
        if catalog in ("Indian", "Indian Movies"):
            return (self.df["catalog"] == "Indian").values
        if catalog in ("Global", "Global Movies"):
            return (self.df["catalog"] == "Global").values
        return np.ones(len(self.df), dtype=bool)

    def _mood_similarity(self, target_mood):
        mood_matrix = self.df[["humor", "tension", "rhythm", "effort"]].values
        target_vec = np.array(target_mood, dtype=float)
        # Normalized L1 Mean Absolute Difference mapped to [0, 1]
        mad = np.mean(np.abs(mood_matrix - target_vec), axis=1) / 5.0
        return 1.0 - mad

    def _expand_casual_query(self, query):
        expansions = {
            "don": "don mafia gangster crime underworld syndicate boss",
            "spy": "spy espionage undercover intelligence agent mission covert",
            "fight": "fight action battle combat martial arts",
            "scary": "scary horror thriller supernatural ghost terror",
            "funny": "funny comedy humor hilarious laugh",
            "sad": "sad emotional tragedy drama heartbreak",
            "love": "love romance relationship couple passion",
            "space": "space sci-fi science fiction alien galaxy future",
        }
        words = re.findall(r"[a-z0-9]+", query.lower())
        extra = [expansions[w] for w in words if w in expansions]
        return f"{query} {' '.join(extra)}".strip()

    def recommend_by_movie(self, title, u_humor=2.5, u_tension=2.5, u_rhythm=2.5, u_effort=2.5, top_n=5, catalog="All"):
        idx = self.title_to_idx[title]
        if isinstance(idx, pd.Series):
            idx = idx.iloc[0]

        raw_content_sim = linear_kernel(self.tfidf_matrix[idx], self.tfidf_matrix).flatten()
        content_sim = self._calibrate_similarity(raw_content_sim)
        mood_sim = self._mood_similarity([u_humor, u_tension, u_rhythm, u_effort])

        # Hybrid score: 70% Calibrated Story Similarity + 30% Mood Alignment
        hybrid_score = (0.70 * content_sim) + (0.30 * mood_sim)
        mask = self._get_catalog_mask(catalog)

        ranked_indices = np.argsort(hybrid_score)[::-1]
        top_indices = [i for i in ranked_indices if i != idx and mask[i]][:top_n]

        results = self.df.iloc[top_indices].copy()
        results["Similarity Score"] = [round(float(content_sim[i]), 3) for i in top_indices]
        results["Hybrid Match %"] = [round(float(hybrid_score[i]) * 100, 1) for i in top_indices]
        return results

    def recommend_from_text(
        self,
        custom_text,
        u_humor=2.5,
        u_tension=2.5,
        u_rhythm=2.5,
        u_effort=2.5,
        top_n=5,
        use_mood=False,
        catalog="All"
    ):
        expanded = self._expand_casual_query(custom_text)
        query_vec = self.tfidf.transform([expanded])

        raw_content_sim = linear_kernel(query_vec, self.tfidf_matrix).flatten()

        # Boost films whose title words appear directly in the storyline query (e.g., "Avengers")
        query_tokens = {
            w for w in re.findall(r"[a-z0-9]+", custom_text.lower())
            if len(w) >= 4 and w not in ENGLISH_STOP_WORDS and not w.isdigit()
        }
        if query_tokens:
            title_boost = np.array([
                (len(query_tokens & t_toks) / len(t_toks)) if t_toks else 0.0
                for t_toks in self._title_tokens
            ])
            raw_content_sim = np.clip(raw_content_sim + (0.28 * title_boost), 0.0, 1.0)

        content_sim = self._calibrate_similarity(raw_content_sim)

        if use_mood:
            mood_sim = self._mood_similarity([u_humor, u_tension, u_rhythm, u_effort])
            final_score = (0.75 * content_sim) + (0.25 * mood_sim)
        else:
            final_score = content_sim

        mask = self._get_catalog_mask(catalog)
        ranked_indices = np.argsort(final_score)[::-1]
        top_indices = [i for i in ranked_indices if mask[i]][:top_n]

        results = self.df.iloc[top_indices].copy()
        results["Similarity Score"] = [round(float(content_sim[i]), 3) for i in top_indices]
        results["Hybrid Match %"] = [round(float(final_score[i]) * 100, 1) for i in top_indices]
        return results

    def recommend_by_mood(self, user_humor, user_tension, user_rhythm, user_effort, mood_n=5, catalog="All"):
        mood_features = ["humor", "tension", "rhythm", "effort"]
        target_mood = np.array([user_humor, user_tension, user_rhythm, user_effort], dtype=float)

        mask = self._get_catalog_mask(catalog)
        subset_df = self.df[mask].copy()

        df_mood = subset_df[mood_features].values
        distances = np.linalg.norm(df_mood - target_mood, axis=1)
        mad = np.mean(np.abs(df_mood - target_mood), axis=1) / 5.0
        subset_df["Mood Match %"] = np.round((1.0 - mad) * 100, 1)

        top_pos = np.argsort(distances)[: mood_n * 3]
        mood_results = subset_df.iloc[top_pos].sort_values(by=["Mood Match %", "avg_vote"], ascending=False).head(mood_n)
        return mood_results

    def compare_movies(self, title_1, title_2):
        idx1 = self.title_to_idx[title_1]
        idx2 = self.title_to_idx[title_2]
        if isinstance(idx1, pd.Series):
            idx1 = idx1.iloc[0]
        if isinstance(idx2, pd.Series):
            idx2 = idx2.iloc[0]

        m1 = self.df.iloc[idx1]
        m2 = self.df.iloc[idx2]

        raw_story_sim = float(linear_kernel(self.tfidf_matrix[idx1], self.tfidf_matrix[idx2])[0][0])
        story_sim = float(self._calibrate_similarity(raw_story_sim))

        mood_1 = np.array([m1["humor"], m1["tension"], m1["rhythm"], m1["effort"]], dtype=float)
        mood_2 = np.array([m2["humor"], m2["tension"], m2["rhythm"], m2["effort"]], dtype=float)
        mood_sim = float(1.0 - (np.mean(np.abs(mood_1 - mood_2)) / 5.0))
        overall_sim = (0.70 * story_sim) + (0.30 * mood_sim)

        comparison_df = pd.DataFrame({
            "Attribute": ["Year", "Genre", "Avg Vote", "Humor (0-5)", "Tension (0-5)", "Rhythm (0-5)", "Effort (0-5)"],
            title_1: [m1["year"], m1["genre"], m1["avg_vote"], m1["humor"], m1["tension"], m1["rhythm"], m1["effort"]],
            title_2: [m2["year"], m2["genre"], m2["avg_vote"], m2["humor"], m2["tension"], m2["rhythm"], m2["effort"]],
        })

        return {
            "story_pct": round(story_sim * 100, 1),
            "mood_pct": round(mood_sim * 100, 1),
            "overall_pct": round(overall_sim * 100, 1),
            "m1": m1,
            "m2": m2,
            "table": comparison_df,
        }