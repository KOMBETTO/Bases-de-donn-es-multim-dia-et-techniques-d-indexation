import csv
import hashlib
import json
from pathlib import Path
from PIL import Image, UnidentifiedImageError
from db import BASE_DIR, get_connection

def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()

def get_or_create_id(conn, table: str, col: str, value: str) -> int:
    row = conn.execute(f"SELECT id FROM {table} WHERE {col} = ?", (value,)).fetchone()
    if row:
        return row["id"]
    cur = conn.execute(f"INSERT INTO {table} ({col}) VALUES (?)", (value,))
    return cur.lastrowid

def ingest_manifest(manifest_path: Path) -> dict:
    bilan = {"admis": 0, "doublons": 0, "refuses": 0, "erreurs": []}
    with get_connection() as conn, manifest_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader, start=2):
            rel_path = (row.get("chemin_relatif") or "").strip()
            abs_path = BASE_DIR / rel_path
            if not rel_path or not abs_path.exists():
                bilan["refuses"] += 1
                bilan["erreurs"].append(f"Ligne {i}: fichier manquant ({rel_path})")
                continue
            try:
                with Image.open(abs_path) as img:
                    img.verify()
                with Image.open(abs_path) as img:
                    largeur, hauteur = img.size
                    fmt = (img.format or abs_path.suffix.lstrip(".")).upper()
                if largeur <= 0 or hauteur <= 0:
                    raise ValueError("Dimensions invalides")
            except (UnidentifiedImageError, OSError, ValueError) as e:
                bilan["refuses"] += 1
                bilan["erreurs"].append(f"Ligne {i}: image illisible ({rel_path}) -> {e}")
                continue

            sha = compute_sha256(abs_path)
            code_stable = (row.get("code_stable") or "").strip()
            exists = conn.execute(
                "SELECT id FROM media WHERE sha256 = ? OR code_stable = ?",
                (sha, code_stable),
            ).fetchone()
            if exists:
                bilan["doublons"] += 1
                continue

            try:
                cat_id = get_or_create_id(conn, "categorie", "nom", row["categorie"].strip())
                aut_id = get_or_create_id(conn, "auteur", "nom", row["auteur"].strip())
                cur = conn.execute(
                    """
                    INSERT INTO media (
                        code_stable, titre, chemin_relatif, date_prise, licence,
                        sha256, largeur, hauteur, format_fichier, categorie_id, auteur_id
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        code_stable,
                        row["titre"].strip(),
                        rel_path,
                        row["date_prise"].strip(),
                        row["licence"].strip(),
                        sha,
                        largeur,
                        hauteur,
                        fmt,
                        cat_id,
                        aut_id,
                    ),
                )
                media_id = cur.lastrowid
                tags = [t.strip() for t in (row.get("tags") or "").split("|") if t.strip()]
                for t in tags:
                    tag_id = get_or_create_id(conn, "tag", "libelle", t)
                    conn.execute(
                        "INSERT OR IGNORE INTO media_tag (media_id, tag_id) VALUES (?, ?)",
                        (media_id, tag_id),
                    )
                conn.commit()
                bilan["admis"] += 1
            except Exception as e:
                conn.rollback()
                bilan["refuses"] += 1
                bilan["erreurs"].append(f"Ligne {i}: erreur SQL ({rel_path}) -> {e}")

    return bilan

if __name__ == "__main__":
    res = ingest_manifest(BASE_DIR / "manifests" / "media_manifest.csv")
    print(json.dumps(res, indent=2, ensure_ascii=False))
