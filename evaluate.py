import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import linear_kernel
from recommender import CineGrowEngine

engine = CineGrowEngine("filmtv_movies.csv", "indian_movies.csv")
df = engine.df


def get_relevance_grade(query_row, cand_row):
    """Graded relevance (0 to 3) based on shared genre, mood proximity, and rating alignment."""
    q_genres = set(str(query_row["genre"]).lower().replace(",", " ").split())
    c_genres = set(str(cand_row["genre"]).lower().replace(",", " ").split())
    genre_match = len(q_genres & c_genres) > 0

    mood_diff = np.mean([
        abs(query_row["humor"] - cand_row["humor"]),
        abs(query_row["tension"] - cand_row["tension"]),
        abs(query_row["rhythm"] - cand_row["rhythm"]),
        abs(query_row["effort"] - cand_row["effort"]),
    ])
    mood_match = mood_diff <= 1.0
    rating_match = abs(query_row["avg_vote"] - cand_row["avg_vote"]) <= 1.5

    score = int(genre_match) + int(mood_match) + int(rating_match)
    return score  # 2 or 3 = binary relevant; 0..3 = graded relevance for NDCG


def compute_average_precision(binary_rel):
    """Computes Average Precision (AP@K) for a single ranked list."""
    hits = 0
    sum_precisions = 0.0
    for rank, rel in enumerate(binary_rel, start=1):
        if rel == 1:
            hits += 1
            sum_precisions += hits / rank
    return sum_precisions / hits if hits > 0 else 0.0


def evaluate_engine(sample_size=200, k=10):
    np.random.seed(42)
    sample_indices = np.random.choice(len(df), size=min(sample_size, len(df)), replace=False)

    # Popularity proxy using total_votes if available, else avg_vote percentile
    if "total_votes" in df.columns:
        votes = pd.to_numeric(df["total_votes"], errors="coerce").fillna(1).clip(lower=1)
    else:
        votes = pd.to_numeric(df["avg_vote"], errors="coerce").fillna(5.0).clip(lower=1.0)
    item_prob = (votes / votes.sum()).values
    max_surprisal = -np.log2(item_prob.min())

    precisions, mrrs, maps, ndcgs = [], [], [], []
    hit_rates, diversities, mood_alignments, novelties = [], [], [], []
    recommended_pool = set()

    for idx in sample_indices:
        q_row = df.iloc[idx]
        recs = engine.recommend_by_movie(
            q_row["title"],
            q_row["humor"],
            q_row["tension"],
            q_row["rhythm"],
            q_row["effort"],
            top_n=k
        )

        rec_indices = recs.index.tolist()
        recommended_pool.update(rec_indices)

        grades = [get_relevance_grade(q_row, recs.loc[r_idx]) for r_idx in rec_indices]
        binary_rel = [1 if g >= 2 else 0 for g in grades]

        # 1. Precision@K
        precisions.append(sum(binary_rel) / k)

        # 2. Hit Rate@K
        hit_rates.append(1.0 if sum(binary_rel) > 0 else 0.0)

        # 3. MRR (Mean Reciprocal Rank)
        first_rel = next((rank + 1 for rank, rel in enumerate(binary_rel) if rel == 1), 0)
        mrrs.append(1.0 / first_rel if first_rel > 0 else 0.0)

        # 4. MAP@K (Mean Average Precision)
        maps.append(compute_average_precision(binary_rel))

        # 5. NDCG@K
        dcg = sum((2**g - 1) / np.log2(i + 2) for i, g in enumerate(grades))
        ideal_grades = sorted(grades, reverse=True)
        idcg = sum((2**g - 1) / np.log2(i + 2) for i, g in enumerate(ideal_grades))
        ndcgs.append(dcg / idcg if idcg > 0 else 0.0)

        # 6. Mood Alignment Score (1 - Normalized L1 distance across 4 mood axes)
        q_mood = np.array([q_row["humor"], q_row["tension"], q_row["rhythm"], q_row["effort"]], dtype=float)
        r_moods = recs[["humor", "tension", "rhythm", "effort"]].values
        mood_sim = 1.0 - (np.mean(np.abs(r_moods - q_mood)) / 5.0)
        mood_alignments.append(mood_sim)

        # 7. Intra-List Diversity (1 - avg pairwise TF-IDF similarity)
        sub_mat = engine.tfidf_matrix[rec_indices]
        sim_mat = linear_kernel(sub_mat, sub_mat)
        upper_tri = sim_mat[np.triu_indices(k, k=1)]
        diversities.append(1.0 - float(np.mean(upper_tri)))

        # 8. Novelty (Normalized Self-Information)
        rec_surprisal = -np.log2(item_prob[rec_indices]) / max_surprisal
        novelties.append(float(np.mean(rec_surprisal)))

    # 9. Catalog Coverage & Slot Uniqueness
    coverage = (len(recommended_pool) / len(df)) * 100
    slot_uniqueness = (len(recommended_pool) / (sample_size * k)) * 100

    print(f"=== CineGrow Evaluation Report (N={sample_size} queries, K={k}) ===")
    print(f"Precision@{k}          : {np.mean(precisions):.4f} ({np.mean(precisions)*100:.1f}%)")
    print(f"Hit Rate@{k}           : {np.mean(hit_rates):.4f} ({np.mean(hit_rates)*100:.1f}%)")
    print(f"Mean Reciprocal Rank : {np.mean(mrrs):.4f}")
    print(f"MAP@{k}                : {np.mean(maps):.4f}")
    print(f"NDCG@{k}               : {np.mean(ndcgs):.4f}")
    print(f"Mood Alignment       : {np.mean(mood_alignments):.4f} ({np.mean(mood_alignments)*100:.1f}%)")
    print(f"Intra-List Diversity : {np.mean(diversities):.4f}")
    print(f"Novelty Score        : {np.mean(novelties):.4f}")
    print(f"Catalog Coverage     : {coverage:.2f}% ({len(recommended_pool):,} unique films | {slot_uniqueness:.1f}% slot uniqueness)")


if __name__ == "__main__":
    evaluate_engine(sample_size=200, k=10)