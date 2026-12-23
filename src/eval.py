import csv
import json
from pathlib import Path
import numpy as np
from db import BASE_DIR, get_connection
from features import extract_rgb_hist_48d
from index_faiss import MAP_PATH, VECTORS_PATH
from search import r5_similaires_faiss

def verifier_faiss_vs_numpy(query_rel_path: str, k: int = 5) -> dict:
    faiss_res = r5_similaires_faiss(query_rel_path, k=k)
    id_map = json.loads(MAP_PATH.read_text(encoding="utf-8"))
    vectors = np.load(VECTORS_PATH)
    q = extract_rgb_hist_48d(query_rel_path)

    dists = np.sum((vectors - q) ** 2, axis=1)
    top_idx = np.argsort(dists)[:k]
    numpy_ids = [id_map[i] for i in top_idx]
    faiss_ids = [r["id"] for r in faiss_res]
    return {"exact_match_ids": faiss_ids == numpy_ids, "faiss_ids": faiss_ids, "numpy_ids": numpy_ids}

def precision_at_5_queries(queries_csv: Path = BASE_DIR / "manifests" / "queries_manifest.csv") -> dict:
    scores = []
    with get_connection() as conn, queries_csv.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            q_path = row["chemin_relatif"].strip()
            cat_attendue = row["categorie_attendue"].strip()
            top5 = r5_similaires_faiss(q_path, k=5)
            ids = [r["id"] for r in top5]
            if not ids:
                p5 = 0.0
            else:
                placeholders = ",".join("?" for _ in ids)
                matches = conn.execute(
                    f"""
                    SELECT COUNT(*) AS n
                    FROM media m JOIN categorie c ON c.id = m.categorie_id
                    WHERE m.id IN ({placeholders}) AND c.nom = ?
                    """,
                    (*ids, cat_attendue),
                ).fetchone()["n"]
                p5 = matches / 5.0
            scores.append({"requete": row["id_requete"], "precision_at_5": p5})
    moyenne = sum(s["precision_at_5"] for s in scores) / len(scores) if scores else 0.0
    return {"details": scores, "moyenne": moyenne}
