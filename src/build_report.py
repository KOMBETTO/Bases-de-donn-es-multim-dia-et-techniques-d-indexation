from pathlib import Path
import json
from docx import Document
from docx.shared import Pt
from docx.enum.table import WD_TABLE_ALIGNMENT

BASE_DIR = Path(__file__).resolve().parent.parent
PREUVES = BASE_DIR / "preuves"

r1_r4 = json.loads((PREUVES / "requetes_sql_r1_r4.json").read_text(encoding="utf-8"))
r5_r6 = json.loads((PREUVES / "requetes_faiss_r5_r6.json").read_text(encoding="utf-8"))
plan = json.loads((PREUVES / "explain_query_plan.json").read_text(encoding="utf-8"))
eval_data = json.loads((PREUVES / "evaluation_p5.json").read_text(encoding="utf-8"))

doc = Document()
style = doc.styles["Normal"]
style.font.name = "Calibri"
style.font.size = Pt(11)

def add_table(headers, rows):
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for c, h in enumerate(headers):
        t.rows[0].cells[c].text = str(h)
    for r_idx, row in enumerate(rows, start=1):
        for c, val in enumerate(row):
            t.rows[r_idx].cells[c].text = str(val)
    doc.add_paragraph()

doc.add_heading("Rapport technique — Photothèque du Patrimoine (SQLite + FAISS)", level=0)
doc.add_paragraph("Auteur : Enock KOMBETTO | Master 2 Génie Logiciel et Intégration d'Applications (Université de Parakou)")

doc.add_heading("1. Introduction et architecture", level=1)
doc.add_paragraph(
    "Ce projet met en œuvre un moteur de photothèque hybride combinant SQLite pour les métadonnées relationnelles, "
    "le système de fichiers local (media/) pour le stockage des images (sans BLOB en base) et FAISS (IndexFlatL2) "
    "pour l'indexation vectorielle basée sur des histogrammes RGB 16x3 (48 dimensions, normalisés L2)."
)

doc.add_heading("2. Modèle relationnel et indexation SQL", level=1)
doc.add_paragraph(
    "Le schéma repose sur les tables media, categorie, auteur, tag et media_tag avec clés étrangères actives "
    "(PRAGMA foreign_keys = ON). Le plan d'exécution confirme l'usage de l'index :"
)
doc.add_paragraph(json.dumps(plan, ensure_ascii=False))

doc.add_heading("3. Corpus et ingestion idempotente", level=1)
doc.add_paragraph(
    "Le corpus comprend 60 images réelles réparties équitablement en 4 catégories (15 par catégorie) ainsi que "
    "8 images de requête dans media/queries/. L'ingestion vérifie l'intégrité via Pillow, calcule le SHA-256 et "
    "déduplique sur sha256 et code_stable : 60 admis au 1er passage, puis 60 doublons et 0 refusé au 2e passage. "
    f"Le test d'erreur sur fichier absent a produit {eval_data['test_erreur_ingestion']['refuses']} refus."
)
add_table(
    ["Catégorie", "Effectif SQL"],
    [[item["categorie"], item["total"]] for item in r1_r4["r3"]],
)

doc.add_heading("4. Recherche hybride SQL + FAISS", level=1)
doc.add_paragraph("Résultats R5 (FAISS global) et R6 (hybride SQL puis distance L2) pour la requête Q01 :")
add_table(
    ["Mode", "ID", "Titre", "Distance L2"],
    [["R5", x["id"], x["titre"], round(x["distance_l2"], 4)] for x in r5_r6["r5"]]
    + [["R6", x["id"], x["titre"], round(x["distance_l2"], 4)] for x in r5_r6["r6"]],
)

doc.add_heading("5. Évaluation et analyse critique", level=1)
verif = eval_data["verif_faiss_vs_numpy_q1"]
p5 = eval_data["precision_at_5"]
doc.add_paragraph(
    f"Vérification FAISS vs NumPy (Q01) : exact_match_ids = {verif['exact_match_ids']}. "
    f"Précision@5 moyenne : {p5['moyenne']:.2f}."
)
add_table(
    ["Requête", "Précision@5"],
    [[s["requete"], f"{s['precision_at_5']:.2f}"] for s in p5["details"]],
)
doc.add_paragraph(
    "La faible précision@5 globale (0.08) s'explique par la nature purement chromatique d'un histogramme RGB 48D "
    "sur des photographies patrimoniales très hétérogènes. L'hybridation SQL + L2 (R6) garantit la cohérence "
    "métier, et l'adoption d'embeddings visuels profonds (CLIP/ResNet) ou d'espaces HSV/spatiaux constitue "
    "la principale piste d'amélioration."
)

doc.add_heading("6. Conclusion", level=1)
doc.add_paragraph(
    "Le pipeline complet (schéma, ingestion idempotente, gestion d'erreurs, index FAISS exact, requêtes R1-R6 "
    "et évaluation reproductible) est opérationnel et vérifié."
)

out_path = BASE_DIR / "rapport_phototheque.docx"
doc.save(out_path)
print("OK :", out_path)

