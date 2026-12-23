import json
import faiss
import numpy as np
from db import get_connection
from features import extract_rgb_hist_48d
from index_faiss import INDEX_PATH, MAP_PATH, VECTORS_PATH

def r1_par_categorie(categorie: str):
    with get_connection() as conn:
        return [dict(r) for r in conn.execute(
            """
            SELECT m.id, m.titre, a.nom AS auteur, m.date_prise
            FROM media m
            JOIN categorie c ON c.id = m.categorie_id
            JOIN auteur a ON a.id = m.auteur_id
            WHERE c.nom = ?
            ORDER BY m.date_prise DESC
            """,
            (categorie,),
        ).fetchall()]

def r2_dates_et_taille(date_min: str, date_max: str, min_pixels: int):
    with get_connection() as conn:
        return [dict(r) for r in conn.execute(
            """
            SELECT id, titre, date_prise, largeur, hauteur, (largeur * hauteur) AS pixels
            FROM media
            WHERE date_prise BETWEEN ? AND ?
              AND (largeur * hauteur) >= ?
            ORDER BY pixels DESC
            """,
            (date_min, date_max, min_pixels),
        ).fetchall()]

def r3_effectifs_categories():
    with get_connection() as conn:
        return [dict(r) for r in conn.execute(
            """
            SELECT c.nom AS categorie, COUNT(m.id) AS total
            FROM categorie c
            LEFT JOIN media m ON m.categorie_id = c.id
            GROUP BY c.id, c.nom
            ORDER BY total DESC, c.nom ASC
            """
        ).fetchall()]

def r4_deux_tags(tag1: str, tag2: str):
    with get_connection() as conn:
        return [dict(r) for r in conn.execute(
            """
            SELECT m.id, m.titre, m.chemin_relatif
            FROM media m
            JOIN media_tag mt ON mt.media_id = m.id
            JOIN tag t ON t.id = mt.tag_id
            WHERE t.libelle IN (?, ?)
            GROUP BY m.id
            HAVING COUNT(DISTINCT t.libelle) = 2
            """,
            (tag1, tag2),
        ).fetchall()]

def r5_similaires_faiss(query_rel_path: str, k: int = 5):
    index = faiss.read_index(str(INDEX_PATH))
    id_map = json.loads(MAP_PATH.read_text(encoding="utf-8"))
    q = extract_rgb_hist_48d(query_rel_path).reshape(1, -1)
    distances, indices = index.search(q, min(k, len(id_map)))

    results = []
    with get_connection() as conn:
        for dist, idx in zip(distances[0], indices[0]):
            if idx < 0:
                continue
            media_id = id_map[idx]
            row = conn.execute(
                "SELECT id, titre, chemin_relatif FROM media WHERE id = ?", (media_id,)
            ).fetchone()
            if row:
                results.append({**dict(row), "distance_l2": float(dist)})
    return results

def r6_hybride_sql_puis_l2(query_rel_path: str, categorie: str, date_min: str, date_max: str, k: int = 5):
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT m.id, m.titre, m.chemin_relatif, m.date_prise
            FROM media m
            JOIN categorie c ON c.id = m.categorie_id
            WHERE c.nom = ? AND m.date_prise BETWEEN ? AND ?
            """,
            (categorie, date_min, date_max),
        ).fetchall()

    if not rows:
        return []

    id_map = json.loads(MAP_PATH.read_text(encoding="utf-8"))
    pos_by_id = {mid: pos for pos, mid in enumerate(id_map)}
    vectors = np.load(VECTORS_PATH)
    q = extract_rgb_hist_48d(query_rel_path)

    scored = []
    for r in rows:
        pos = pos_by_id.get(r["id"])
        if pos is None:
            continue
        dist = float(np.sum((vectors[pos] - q) ** 2))
        scored.append({**dict(r), "distance_l2": dist})

    scored.sort(key=lambda x: x["distance_l2"])
    return scored[:k]

def explain_query_plan():
    with get_connection() as conn:
        plan = conn.execute(
            "EXPLAIN QUERY PLAN SELECT id, titre FROM media WHERE categorie_id = 1 AND date_prise >= '2020-01-01'"
        ).fetchall()
        return [dict(r) for r in plan]
