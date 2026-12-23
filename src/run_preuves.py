import json
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parent))

from db import BASE_DIR
from ingest import ingest_manifest
from eval import precision_at_5_queries, verifier_faiss_vs_numpy
from search import (
    explain_query_plan,
    r1_par_categorie,
    r2_dates_et_taille,
    r3_effectifs_categories,
    r4_deux_tags,
    r5_similaires_faiss,
    r6_hybride_sql_puis_l2,
)

PREUVES_DIR = BASE_DIR / "preuves"
PREUVES_DIR.mkdir(parents=True, exist_ok=True)

r1 = r1_par_categorie("batiment")
r2 = r2_dates_et_taille("2018-01-01", "2024-12-31", 500_000)
r3 = r3_effectifs_categories()
r4 = r4_deux_tags("architecture", "campus")
r5 = r5_similaires_faiss("media/queries/q_01_batiment.jpg", k=5)
r6 = r6_hybride_sql_puis_l2("media/queries/q_01_batiment.jpg", "batiment", "2017-01-01", "2026-12-31", k=5)
plan = explain_query_plan()

verif_q1 = verifier_faiss_vs_numpy("media/queries/q_01_batiment.jpg", k=5)
p5 = precision_at_5_queries()

# Test d'erreur contrôlé (manifeste temporaire avec fichier inexistant)
tmp_manifest = PREUVES_DIR / "_test_erreur_manifest.csv"
tmp_manifest.write_text(
    "code_stable,titre,chemin_relatif,date_prise,licence,categorie,auteur,tags\n"
    "ERR-001,Fichier absent,media/inexistant_999.jpg,2024-01-01,CC0,objet,Test,archive\n",
    encoding="utf-8",
)
bilan_erreur = ingest_manifest(tmp_manifest)
tmp_manifest.unlink(missing_ok=True)

(PREUVES_DIR / "requetes_sql_r1_r4.json").write_text(
    json.dumps({"r1_count": len(r1), "r1": r1[:5], "r2": r2[:5], "r3": r3, "r4": r4[:5]}, indent=2, ensure_ascii=False),
    encoding="utf-8",
)
(PREUVES_DIR / "requetes_faiss_r5_r6.json").write_text(
    json.dumps({"r5": r5, "r6": r6}, indent=2, ensure_ascii=False),
    encoding="utf-8",
)
(PREUVES_DIR / "explain_query_plan.json").write_text(
    json.dumps(plan, indent=2, ensure_ascii=False),
    encoding="utf-8",
)
(PREUVES_DIR / "evaluation_p5.json").write_text(
    json.dumps({"verif_faiss_vs_numpy_q1": verif_q1, "precision_at_5": p5, "test_erreur_ingestion": bilan_erreur}, indent=2, ensure_ascii=False),
    encoding="utf-8",
)

print("R3 (effectifs) :", r3)
print("EXPLAIN QUERY PLAN :", plan)
print("FAISS vs NumPy (Q01) :", verif_q1["exact_match_ids"])
print(f"Précision@5 moyenne : {p5['moyenne']:.2f}")
print("Test erreur refusés :", bilan_erreur["refuses"])
