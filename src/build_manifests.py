import csv
from pathlib import Path
from PIL import Image, UnidentifiedImageError

BASE_DIR = Path(__file__).resolve().parent.parent
MEDIA_DIR = BASE_DIR / "media"
QUERIES_DIR = MEDIA_DIR / "queries"
MANIFESTS_DIR = BASE_DIR / "manifests"

CATS = ["batiment", "affiche", "espace_vert", "objet"]
AUTEURS = ["Archives Universitaires", "Service Communication", "Phototheque IUT", "Fonds Patrimoine"]
TAGS_PAR_CAT = {
    "batiment": "architecture|campus|facade",
    "affiche": "archive|evenement|affiche",
    "espace_vert": "jardin|nature|campus",
    "objet": "patrimoine|exposition|collection",
}

def valid_image(path: Path) -> bool:
    try:
        with Image.open(path) as img:
            img.verify()
        with Image.open(path) as img:
            w, h = img.size
            return w > 0 and h > 0
    except (UnidentifiedImageError, OSError):
        return False

media_rows = []
errors = []
code_idx = 1

for cat in CATS:
    for i in range(1, 16):
        matches = [p for p in MEDIA_DIR.glob(f"{cat}_{i:02d}.*") if p.is_file()]
        if not matches:
            errors.append(f"Manquant : media/{cat}_{i:02d}.*")
            continue
        p = matches[0]
        if not valid_image(p):
            errors.append(f"Illisible : {p.relative_to(BASE_DIR)}")
            continue
        year = 2017 + ((code_idx - 1) % 9)
        month = ((code_idx - 1) % 12) + 1
        day = ((code_idx - 1) % 27) + 1
        media_rows.append({
            "code_stable": f"MED-{code_idx:03d}",
            "titre": f"{cat.replace('_', ' ').capitalize()} #{i:02d}",
            "chemin_relatif": p.relative_to(BASE_DIR).as_posix(),
            "date_prise": f"{year}-{month:02d}-{day:02d}",
            "licence": "CC BY 4.0",
            "categorie": cat,
            "auteur": AUTEURS[(code_idx - 1) % len(AUTEURS)],
            "tags": TAGS_PAR_CAT[cat],
        })
        code_idx += 1

query_rows = []
q_idx = 1
for cat in CATS:
    for j in range(1, 3):
        matches = [p for p in QUERIES_DIR.glob(f"q_{q_idx:02d}_{cat}.*") if p.is_file()]
        if not matches:
            errors.append(f"Requete manquante : media/queries/q_{q_idx:02d}_{cat}.*")
            q_idx += 1
            continue
        p = matches[0]
        if not valid_image(p):
            errors.append(f"Requete illisible : {p.relative_to(BASE_DIR)}")
            q_idx += 1
            continue
        query_rows.append({
            "id_requete": f"Q{q_idx:02d}",
            "chemin_relatif": p.relative_to(BASE_DIR).as_posix(),
            "categorie_attendue": cat,
            "description": f"Requete {cat} #{j}",
        })
        q_idx += 1

if errors:
    print("ERREURS DETECTEES :")
    for e in errors:
        print(" -", e)
else:
    MANIFESTS_DIR.mkdir(parents=True, exist_ok=True)
    with (MANIFESTS_DIR / "media_manifest.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(media_rows[0].keys()))
        w.writeheader()
        w.writerows(media_rows)
    with (MANIFESTS_DIR / "queries_manifest.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(query_rows[0].keys()))
        w.writeheader()
        w.writerows(query_rows)
    print(f"OK : {len(media_rows)} medias et {len(query_rows)} requetes verifies dans manifests/.")
