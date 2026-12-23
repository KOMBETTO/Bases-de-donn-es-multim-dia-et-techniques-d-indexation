PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS categorie (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT NOT NULL UNIQUE,
    description TEXT
);

CREATE TABLE IF NOT EXISTS auteur (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT NOT NULL UNIQUE,
    structure TEXT
);

CREATE TABLE IF NOT EXISTS media (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code_stable TEXT NOT NULL UNIQUE,
    titre TEXT NOT NULL,
    chemin_relatif TEXT NOT NULL UNIQUE,
    date_prise TEXT NOT NULL CHECK (length(date_prise) = 10),
    licence TEXT NOT NULL,
    sha256 TEXT NOT NULL UNIQUE CHECK (length(sha256) = 64),
    largeur INTEGER NOT NULL CHECK (largeur > 0),
    hauteur INTEGER NOT NULL CHECK (hauteur > 0),
    format_fichier TEXT NOT NULL,
    categorie_id INTEGER NOT NULL,
    auteur_id INTEGER NOT NULL,
    cree_le TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (categorie_id) REFERENCES categorie(id) ON DELETE RESTRICT,
    FOREIGN KEY (auteur_id) REFERENCES auteur(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS tag (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    libelle TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS media_tag (
    media_id INTEGER NOT NULL,
    tag_id INTEGER NOT NULL,
    PRIMARY KEY (media_id, tag_id),
    FOREIGN KEY (media_id) REFERENCES media(id) ON DELETE CASCADE,
    FOREIGN KEY (tag_id) REFERENCES tag(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_media_categorie ON media(categorie_id);
CREATE INDEX IF NOT EXISTS idx_media_date ON media(date_prise);
CREATE INDEX IF NOT EXISTS idx_media_auteur ON media(auteur_id);
CREATE INDEX IF NOT EXISTS idx_media_taille ON media(largeur, hauteur);
CREATE INDEX IF NOT EXISTS idx_media_tag_tag_id ON media_tag(tag_id);
