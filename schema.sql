-- ============================================================
--  schema.sql — Base de données SQLite
--  Logiciel de dépouillement d'actes d'état civil
--  Version : 0.2 — structure hybride compatible Nimègue V3
-- ============================================================

PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

-- ── LIEUX ────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS lieux (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    commune     TEXT    NOT NULL,
    departement TEXT,
    code_insee  TEXT,
    paroisse    TEXT,
    pays        TEXT    NOT NULL DEFAULT 'France',

    UNIQUE (commune, departement, paroisse)
);

-- ── SOURCES / REGISTRES ──────────────────────────────────────
CREATE TABLE IF NOT EXISTS sources (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    lieu_id         INTEGER NOT NULL REFERENCES lieux(id)
                            ON UPDATE CASCADE ON DELETE RESTRICT,

    titre           TEXT    NOT NULL,
    type_registre   TEXT    NOT NULL
                            CHECK (type_registre IN ('NMD','N','M','D','BMS','B','S','autre')),
    annee_debut     INTEGER CHECK (annee_debut BETWEEN 1000 AND 2100),
    annee_fin       INTEGER CHECK (annee_fin   BETWEEN 1000 AND 2100),
    cote_archive    TEXT,
    url_images      TEXT,
    notes           TEXT,

    cree_le         TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%S','now')),
    modifie_le      TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%S','now'))
);

-- ── ACTES ────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS actes (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id         INTEGER NOT NULL REFERENCES sources(id)
                              ON UPDATE CASCADE ON DELETE RESTRICT,
    lieu_id           INTEGER REFERENCES lieux(id)
                              ON UPDATE CASCADE ON DELETE SET NULL,

    type_acte         TEXT    NOT NULL
                              CHECK (type_acte IN ('N','M','D','V')),
    date_acte         TEXT,           -- date de l'acte (enregistrement)
    date_evenement    TEXT,           -- date de l'événement réel si différente
    annee             INTEGER,        -- pour faciliter les tris/filtres rapides
    folio             TEXT,
    numero_acte       TEXT,
    notes             TEXT,
    image_path        TEXT,

    depouilleur       TEXT,
    cree_le           TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%S','now')),
    modifie_le        TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%S','now'))
);

-- ── PERSONNES ────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS personnes (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    nom             TEXT    NOT NULL COLLATE NOCASE,
    prenom          TEXT             COLLATE NOCASE,
    nom_variante    TEXT,            -- orthographes alternatives (séparées par |)
    soundex         TEXT,            -- code Soundex français du nom (calculé auto)
    sexe            TEXT    CHECK (sexe IN ('M','F','?')),
    profession      TEXT,
    age_approx      INTEGER,
    notes           TEXT,

    cree_le         TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%S','now')),
    modifie_le      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%S','now'))
);

-- ── ACTES_PERSONNES (liaison) ─────────────────────────────────
CREATE TABLE IF NOT EXISTS actes_personnes (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    acte_id         INTEGER NOT NULL REFERENCES actes(id)
                            ON UPDATE CASCADE ON DELETE CASCADE,
    personne_id     INTEGER NOT NULL REFERENCES personnes(id)
                            ON UPDATE CASCADE ON DELETE RESTRICT,

    role            TEXT    NOT NULL, -- défini plus tard (enfant, père, mère, époux…)
    age_declare     TEXT,             -- tel que mentionné dans l'acte
    signature       TEXT    CHECK (signature IN ('O','N','?')),
    notes           TEXT,

    UNIQUE (acte_id, personne_id, role)
);

-- ── DÉTAILS NAISSANCE ────────────────────────────────────────
-- Champs spécifiques aux actes de naissance (type N)
-- Personnes : enfant, père, mère, parrain, marraine → actes_personnes
CREATE TABLE IF NOT EXISTS detail_naissance (
    acte_id         INTEGER PRIMARY KEY REFERENCES actes(id)
                            ON UPDATE CASCADE ON DELETE CASCADE,
    date_republ     TEXT,   -- date républicaine (ex : 01/Vend/02)
    libre           TEXT    -- champ libre Nimègue
);

-- ── DÉTAILS MARIAGE ──────────────────────────────────────────
-- Champs spécifiques aux actes de mariage (type M)
-- Personnes : époux, épouse, père époux, mère époux,
--             père épouse, mère épouse, témoins 1-4 → actes_personnes
CREATE TABLE IF NOT EXISTS detail_mariage (
    acte_id             INTEGER PRIMARY KEY REFERENCES actes(id)
                                ON UPDATE CASCADE ON DELETE CASCADE,
    -- Époux
    lieu_origine_epoux  TEXT,
    date_nais_epoux     TEXT,
    age_epoux           TEXT,
    ex_conjoint_epoux   TEXT,   -- nom ex-conjoint (veuf/veuve)
    prenom_ex_epoux     TEXT,
    -- Épouse
    lieu_origine_epouse TEXT,
    date_nais_epouse    TEXT,
    age_epouse          TEXT,
    ex_conjoint_epouse  TEXT,
    prenom_ex_epouse    TEXT,
    -- Commun
    date_republ         TEXT,
    libre               TEXT
);

-- ── DÉTAILS DÉCÈS ────────────────────────────────────────────
-- Champs spécifiques aux actes de décès (type D)
-- Personnes : défunt, conjoint, père, mère, témoins → actes_personnes
CREATE TABLE IF NOT EXISTS detail_deces (
    acte_id         INTEGER PRIMARY KEY REFERENCES actes(id)
                            ON UPDATE CASCADE ON DELETE CASCADE,
    lieu_origine    TEXT,   -- lieu d'origine du défunt
    date_naissance  TEXT,   -- date de naissance déclarée
    age_declare     TEXT,   -- âge tel que mentionné (ex : "5ans3mois2jours")
    date_republ     TEXT,
    libre           TEXT
);

-- ── DÉTAILS DIVERS ───────────────────────────────────────────
-- Champs spécifiques aux actes divers (type V)
-- Personnes : intervenant 1, intervenant 2, témoins 1-4 → actes_personnes
-- Les intervenants ont des champs étendus propres à ce type
CREATE TABLE IF NOT EXISTS detail_divers (
    acte_id             INTEGER PRIMARY KEY REFERENCES actes(id)
                                ON UPDATE CASCADE ON DELETE CASCADE,
    sigle_acte          TEXT,   -- code court libre (ex : "Azert")
    type_acte_lib       TEXT,   -- libellé du type d'acte (ex : "Contrat de mariage")
    -- Intervenant 1
    lieu_origine_intv1  TEXT,
    date_nais_intv1     TEXT,
    age_intv1           TEXT,
    ex_conjoint_intv1   TEXT,
    -- Intervenant 2
    lieu_origine_intv2  TEXT,
    date_nais_intv2     TEXT,
    age_intv2           TEXT,
    ex_conjoint_intv2   TEXT,
    -- Commun
    date_republ         TEXT,
    libre               TEXT
);


CREATE TRIGGER IF NOT EXISTS sources_modifie_le
    AFTER UPDATE ON sources
    BEGIN UPDATE sources SET modifie_le = strftime('%Y-%m-%dT%H:%M:%S','now')
          WHERE id = NEW.id; END;

CREATE TRIGGER IF NOT EXISTS actes_modifie_le
    AFTER UPDATE ON actes
    BEGIN UPDATE actes SET modifie_le = strftime('%Y-%m-%dT%H:%M:%S','now')
          WHERE id = NEW.id; END;

CREATE TRIGGER IF NOT EXISTS personnes_modifie_le
    AFTER UPDATE ON personnes
    BEGIN UPDATE personnes SET modifie_le = strftime('%Y-%m-%dT%H:%M:%S','now')
          WHERE id = NEW.id; END;

-- ── INDEX ─────────────────────────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_actes_source   ON actes (source_id);
CREATE INDEX IF NOT EXISTS idx_actes_lieu     ON actes (lieu_id);
CREATE INDEX IF NOT EXISTS idx_actes_type     ON actes (type_acte);
CREATE INDEX IF NOT EXISTS idx_actes_annee    ON actes (annee);
CREATE INDEX IF NOT EXISTS idx_personnes_nom     ON personnes (nom COLLATE NOCASE);
CREATE INDEX IF NOT EXISTS idx_personnes_soundex ON personnes (soundex);
CREATE INDEX IF NOT EXISTS idx_ap_acte        ON actes_personnes (acte_id);
CREATE INDEX IF NOT EXISTS idx_ap_personne    ON actes_personnes (personne_id);

CREATE INDEX IF NOT EXISTS idx_detail_naissance ON detail_naissance (acte_id);
CREATE INDEX IF NOT EXISTS idx_detail_mariage   ON detail_mariage   (acte_id);
CREATE INDEX IF NOT EXISTS idx_detail_deces     ON detail_deces     (acte_id);
CREATE INDEX IF NOT EXISTS idx_detail_divers    ON detail_divers    (acte_id);

-- ── MÉTADONNÉES DU PROJET ─────────────────────────────────────
CREATE TABLE IF NOT EXISTS meta (
    cle     TEXT PRIMARY KEY,
    valeur  TEXT
);

INSERT OR IGNORE INTO meta VALUES
    ('schema_version', '0.3'),
    ('nom_projet',     ''),
    ('auteur',         ''),
    ('date_creation',  strftime('%Y-%m-%d','now'));
