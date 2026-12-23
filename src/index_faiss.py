import json
import faiss
import numpy as np
from db import BASE_DIR, get_connection
from features import extract_rgb_hist_48d

INDEX_PATH = BASE_DIR / "data" / "index.faiss"
MAP_PATH = BASE_DIR / "data" / "id_map.json"
VECTORS_PATH = BASE_DIR / "data" / "vectors_48d.npy"

def build_and_save_index() -> None:
    with get_connection() as conn:
        rows = conn.execute("SELECT id, chemin_relatif FROM media ORDER BY id ASC").fetchall()

    vectors = []
    id_map = []
    for r in rows:
        vec = extract_rgb_hist_48d(r["chemin_relatif"])
        vectors.append(vec)
        id_map.append(r["id"])

    mat = np.vstack(vectors).astype(np.float32) if vectors else np.zeros((0, 48), dtype=np.float32)
    index = faiss.IndexFlatL2(48)
    if len(id_map) > 0:
        index.add(mat)

    INDEX_PATH.parent.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(INDEX_PATH))
    np.save(VECTORS_PATH, mat)
    MAP_PATH.write_text(json.dumps(id_map, indent=2), encoding="utf-8")
    print(f"Index reconstruit : {len(id_map)} vecteurs.")

if __name__ == "__main__":
    build_and_save_index()
