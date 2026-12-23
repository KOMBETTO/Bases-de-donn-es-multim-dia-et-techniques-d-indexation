# Photothèque du Patrimoine (SQLite + FAISS)

Moteur de photothèque hybride combinant :
- **SQLite** pour les métadonnées relationnelles (sans BLOB)
- **Disque local** (`media/`) pour le stockage des fichiers images
- **FAISS (`IndexFlatL2`)** pour la recherche par similarité visuelle (histogrammes RGB 48D normalisés L2)

## Structure du projet
- `schema.sql` : schéma relationnel SQLite avec clés étrangères et index
- `manifests/` : `media_manifest.csv` (60 médias) et `queries_manifest.csv` (8 requêtes)
- `media/` : 60 images réparties en 4 catégories (15 chacune) + `media/queries/` (8 requêtes)
- `data/` : `phototheque.sqlite`, `index.faiss`, `id_map.json`, `vectors_48d.npy`
- `src/` : `db.py`, `ingest.py`, `features.py`, `index_faiss.py`, `search.py`, `eval.py`, `build_manifests.py`, `run_preuves.py`
- `preuves/` : sorties JSON des requêtes R1–R6, `EXPLAIN QUERY PLAN`, évaluation Précision@5 et test d'erreur

## Installation & Exécution
1. Activer l'environnement : `.venv\Scripts\Activate.ps1`
2. Installer les dépendances : `pip install -r requirements.txt`
3. Initialiser la base : `python -c "from pathlib import Path; import sys; sys.path.append('src'); import db; db.init_db(Path('data/phototheque.sqlite'), Path('schema.sql'))"`
4. Générer les manifestes : `python src\build_manifests.py`
5. Ingestion idempotente : `python src\ingest.py` (puis une 2e fois pour vérifier `doublons: 60`)
6. Indexer : `python src\index_faiss.py`
7. Générer les preuves : `python src\run_preuves.py`

## Résultats clés
- Ingestion idempotente : 60 admis au 1er passage, 60 doublons au 2e, 0 refusé
- `EXPLAIN QUERY PLAN` : `SEARCH media USING INDEX idx_media_categorie (categorie_id=?)`
- Vérification FAISS vs NumPy (Q01) : `exact_match_ids = True`
- Test d'erreur d'ingestion (fichier manquant) : 1 refusé
- Précision@5 moyenne (histogramme RGB 48D sur photos réelles) : `0.08`
