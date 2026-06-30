"""
database.py
Couche d'accès à la base SQLite pour le logiciel de dépouillement d'état civil.
Toutes les interactions avec la base passent par ce module.

Usage :
    from database import Database
    db = Database("mon_projet.db")
    db.initialiser()
"""

import sqlite3
import os
from pathlib import Path
from typing import Optional


SCHEMA_SQL = Path(__file__).parent / "schema.sql"

# ════════════════════════════════════════════════════════════════════════════════
# PHONÉTIQUE FRANÇAISE
# ════════════════════════════════════════════════════════════════════════════════

def soundex_fr(nom: str) -> str:
    """
    Soundex adapté au français.
    Retourne un code de 4 caractères (lettre + 3 chiffres).
    Gère les spécificités françaises : PH=F, GU=G, QU=K, etc.
    """
    if not nom:
        return "0000"

    # Normalisation : majuscules, suppression accents
    import unicodedata
    nom = nom.upper().strip()
    nom = unicodedata.normalize("NFD", nom)
    nom = "".join(c for c in nom if unicodedata.category(c) != "Mn")

    # Substitutions françaises avant encodage
    substitutions = [
        ("PH", "F"), ("GU", "G"), ("QU", "K"), ("CH", "X"),
        ("SCH", "X"), ("AIN", "AN"), ("EIN", "AN"), ("IN", "AN"),
        ("AIM", "AM"), ("EIM", "AM"), ("IM", "AM"),
        ("OIN", "ON"), ("OIM", "OM"),
        ("Y", "I"), ("W", "V"),
    ]
    for old, new in substitutions:
        nom = nom.replace(old, new)

    # Supprimer les caractères non alphabétiques
    nom = "".join(c for c in nom if c.isalpha())
    if not nom:
        return "0000"

    # Table de codage Soundex français
    table = {
        "A": "0", "E": "0", "I": "0", "O": "0", "U": "0",
        "B": "1", "P": "1",
        "C": "2", "G": "2", "J": "2", "K": "2", "Q": "2",
        "S": "2", "X": "2", "Z": "2",
        "D": "3", "T": "3",
        "L": "4",
        "M": "5", "N": "5",
        "R": "6",
        "F": "7", "V": "7",
    }

    premiere = nom[0]
    codes = [table.get(c, "0") for c in nom[1:]]

    # Supprimer les doublons consécutifs et les voyelles (code 0)
    resultat = []
    dernier = table.get(premiere, "0")
    for c in codes:
        if c != "0" and c != dernier:
            resultat.append(c)
            dernier = c

    code = (premiere + "".join(resultat) + "000")[:4]
    return code


def levenshtein(s1: str, s2: str) -> int:
    """Distance de Levenshtein entre deux chaînes (nombre de modifications)."""
    if s1 == s2:
        return 0
    if not s1:
        return len(s2)
    if not s2:
        return len(s1)
    matrice = list(range(len(s2) + 1))
    for i, c1 in enumerate(s1):
        nouvelle = [i + 1]
        for j, c2 in enumerate(s2):
            cost = 0 if c1 == c2 else 1
            nouvelle.append(min(matrice[j + 1] + 1,
                                nouvelle[j] + 1,
                                matrice[j] + cost))
        matrice = nouvelle
    return matrice[-1]


def noms_similaires(nom1: str, nom2: str, seuil_lev: int = 2) -> bool:
    """
    Retourne True si deux noms sont phonétiquement proches OU
    ont une distance d'édition ≤ seuil_lev.
    """
    n1 = nom1.upper().strip()
    n2 = nom2.upper().strip()
    if not n1 or not n2:
        return False
    if soundex_fr(n1) == soundex_fr(n2):
        return True
    if levenshtein(n1, n2) <= seuil_lev:
        return True
    return False




class Database:
    """Gestion de la base de données SQLite."""

    def __init__(self, chemin: str):
        self.chemin = chemin
        self._conn: Optional[sqlite3.Connection] = None

    # ── Connexion ────────────────────────────────────────────────────────────

    def connecter(self) -> sqlite3.Connection:
        """Ouvre (ou réutilise) la connexion. Appelé automatiquement."""
        if self._conn is None:
            self._conn = sqlite3.connect(self.chemin)
            self._conn.row_factory = sqlite3.Row   # résultats accessibles par nom de colonne
            self._conn.execute("PRAGMA foreign_keys = ON")
            self._conn.execute("PRAGMA journal_mode = WAL")
        return self._conn

    def fermer(self):
        if self._conn:
            self._conn.close()
            self._conn = None

    def initialiser(self):
        """Crée les tables si elles n'existent pas encore (premier lancement)."""
        conn = self.connecter()
        schema = Path(SCHEMA_SQL).read_text(encoding="utf-8")
        conn.executescript(schema)
        conn.commit()
        self._migrer()

    def _migrer(self):
        """Applique les migrations de schéma sur une base existante."""
        conn = self.connecter()

        # Migration v0.2 : colonne soundex dans personnes
        colonnes_pers = [r[1] for r in conn.execute("PRAGMA table_info(personnes)").fetchall()]
        if "soundex" not in colonnes_pers:
            conn.execute("ALTER TABLE personnes ADD COLUMN soundex TEXT")
            conn.commit()
            self.calculer_soundex_tous()

        # Migration v0.3 : mention_marginale dans actes
        colonnes_actes = [r[1] for r in conn.execute("PRAGMA table_info(actes)").fetchall()]
        if "mention_marginale" not in colonnes_actes:
            conn.execute("ALTER TABLE actes ADD COLUMN mention_marginale TEXT")
            conn.commit()

        # Migration v0.4 : lieu_naissance et lieu_deces dans actes
        colonnes_actes = [r[1] for r in conn.execute("PRAGMA table_info(actes)").fetchall()]
        if "lieu_naissance" not in colonnes_actes:
            conn.execute("ALTER TABLE actes ADD COLUMN lieu_naissance TEXT")
        if "lieu_deces" not in colonnes_actes:
            conn.execute("ALTER TABLE actes ADD COLUMN lieu_deces TEXT")
        conn.commit()

        # Migration v0.4 : table prenoms_personnalises
        tables = [r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        if "prenoms_personnalises" not in tables:
            conn.execute("""
                CREATE TABLE prenoms_personnalises (
                    prenom  TEXT PRIMARY KEY,
                    sexe    TEXT NOT NULL CHECK (sexe IN ('M','F'))
                )
            """)
            conn.commit()

        # Migration v0.3 : table actes_images
        tables = [r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        if "actes_images" not in tables:
            conn.execute("""
                CREATE TABLE actes_images (
                    id       INTEGER PRIMARY KEY AUTOINCREMENT,
                    acte_id  INTEGER NOT NULL REFERENCES actes(id)
                             ON UPDATE CASCADE ON DELETE CASCADE,
                    chemin   TEXT    NOT NULL,
                    legende  TEXT    DEFAULT '',
                    ordre    INTEGER DEFAULT 1
                )
            """)
            conn.execute("CREATE INDEX idx_actes_images ON actes_images(acte_id)")
            conn.commit()

        # Migration v0.3 : refonte detail_mariage
        colonnes_mar = [r[1] for r in conn.execute("PRAGMA table_info(detail_mariage)").fetchall()]
        if "lieu_naissance_epoux" not in colonnes_mar:
            for col in ["lieu_naissance_epoux", "statut_epoux",
                        "lieu_naissance_epouse", "statut_epouse",
                        "mention_marginale"]:
                try:
                    conn.execute(f"ALTER TABLE detail_mariage ADD COLUMN {col} TEXT")
                except Exception:
                    pass
            conn.commit()

    def __enter__(self):
        self.connecter()
        return self

    def __exit__(self, *_):
        self.fermer()

    # ── Utilitaire interne ───────────────────────────────────────────────────

    def _exec(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        return self.connecter().execute(sql, params)

    def _rows(self, sql: str, params: tuple = ()) -> list[dict]:
        return [dict(r) for r in self._exec(sql, params).fetchall()]

    def _one(self, sql: str, params: tuple = ()) -> Optional[dict]:
        row = self._exec(sql, params).fetchone()
        return dict(row) if row else None

    def _insert(self, sql: str, params: tuple = ()) -> int:
        cur = self._exec(sql, params)
        self.connecter().commit()
        return cur.lastrowid

    # ════════════════════════════════════════════════════════════════════════
    # LIEUX
    # ════════════════════════════════════════════════════════════════════════

    def lieux_lister(self) -> list[dict]:
        return self._rows("SELECT * FROM lieux ORDER BY commune, paroisse")

    def lieu_get(self, lieu_id: int) -> Optional[dict]:
        return self._one("SELECT * FROM lieux WHERE id = ?", (lieu_id,))

    def lieu_creer(self, commune: str, departement: str = "",
                   code_insee: str = "", paroisse: str = "",
                   pays: str = "France") -> int:
        return self._insert(
            """INSERT INTO lieux (commune, departement, code_insee, paroisse, pays)
               VALUES (?, ?, ?, ?, ?)""",
            (commune, departement, code_insee, paroisse, pays)
        )

    def lieu_get_ou_creer(self, commune: str, departement: str = "",
                          paroisse: str = "") -> int:
        """Retourne l'id d'un lieu existant ou le crée."""
        row = self._one(
            "SELECT id FROM lieux WHERE commune = ? AND departement = ? AND paroisse = ?",
            (commune, departement, paroisse)
        )
        if row:
            return row["id"]
        return self.lieu_creer(commune, departement, paroisse=paroisse)

    # ════════════════════════════════════════════════════════════════════════
    # SOURCES
    # ════════════════════════════════════════════════════════════════════════

    def sources_lister(self, lieu_id: int = None) -> list[dict]:
        if lieu_id:
            return self._rows(
                """SELECT s.*, l.commune, l.departement FROM sources s
                   JOIN lieux l ON l.id = s.lieu_id
                   WHERE s.lieu_id = ? ORDER BY s.annee_debut""",
                (lieu_id,)
            )
        return self._rows(
            """SELECT s.*, l.commune, l.departement FROM sources s
               JOIN lieux l ON l.id = s.lieu_id
               ORDER BY l.commune, s.annee_debut"""
        )

    def source_get(self, source_id: int) -> Optional[dict]:
        return self._one(
            """SELECT s.*, l.commune, l.departement FROM sources s
               JOIN lieux l ON l.id = s.lieu_id WHERE s.id = ?""",
            (source_id,)
        )

    def source_creer(self, lieu_id: int, titre: str,
                     type_registre: str = "NMD",
                     annee_debut: int = None, annee_fin: int = None,
                     cote_archive: str = "", url_images: str = "",
                     notes: str = "") -> int:
        return self._insert(
            """INSERT INTO sources
               (lieu_id, titre, type_registre, annee_debut, annee_fin,
                cote_archive, url_images, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (lieu_id, titre, type_registre, annee_debut, annee_fin,
             cote_archive, url_images, notes)
        )

    # ════════════════════════════════════════════════════════════════════════
    # ACTES
    # ════════════════════════════════════════════════════════════════════════

    def actes_rechercher(self,
                         nom: str = "",
                         prenom: str = "",
                         type_acte: str = "",
                         commune: str = "",
                         annee_min: int = None,
                         annee_max: int = None,
                         source_id: int = None,
                         limite: int = 200,
                         offset: int = 0) -> list[dict]:
        """
        Recherche multi-critères. Tous les filtres sont optionnels.
        Retourne les actes avec les personnes regroupées.
        """
        conditions = []
        params = []

        if nom:
            conditions.append("p.nom LIKE ?")
            params.append(f"%{nom}%")
        if prenom:
            conditions.append("p.prenom LIKE ?")
            params.append(f"%{prenom}%")
        if type_acte:
            conditions.append("a.type_acte = ?")
            params.append(type_acte)
        if commune:
            conditions.append("l.commune LIKE ?")
            params.append(f"%{commune}%")
        if annee_min:
            conditions.append("a.annee >= ?")
            params.append(annee_min)
        if annee_max:
            conditions.append("a.annee <= ?")
            params.append(annee_max)
        if source_id:
            conditions.append("a.source_id = ?")
            params.append(source_id)

        where = ("WHERE " + " AND ".join(conditions)) if conditions else ""

        sql = f"""
            SELECT DISTINCT
                a.id, a.type_acte, a.date_acte, a.annee,
                a.folio, a.numero_acte, a.notes,
                l.commune, l.departement,
                s.titre AS source_titre, s.cote_archive
            FROM actes a
            JOIN sources s ON s.id = a.source_id
            JOIN lieux l   ON l.id = a.lieu_id
            LEFT JOIN actes_personnes ap ON ap.acte_id = a.id
            LEFT JOIN personnes p ON p.id = ap.personne_id
            {where}
            ORDER BY a.annee, a.date_acte, a.id
            LIMIT ? OFFSET ?
        """
        params += [limite, offset]
        return self._rows(sql, tuple(params))

    def acte_get(self, acte_id: int) -> Optional[dict]:
        """Retourne un acte avec toutes ses personnes et ses détails spécifiques."""
        acte = self._one(
            """SELECT a.*, l.commune, l.departement,
                      s.titre AS source_titre, s.cote_archive
               FROM actes a
               JOIN sources s ON s.id = a.source_id
               JOIN lieux l   ON l.id = a.lieu_id
               WHERE a.id = ?""",
            (acte_id,)
        )
        if acte:
            acte["personnes"] = self.acte_personnes(acte_id)
            acte["details"]   = self.acte_details(acte_id, acte["type_acte"])
        return acte

    def acte_creer(self, source_id: int, lieu_id: int,
                   type_acte: str,
                   date_acte: str = "", date_evenement: str = "",
                   annee: int = None, folio: str = "",
                   numero_acte: str = "", notes: str = "",
                   image_path: str = "", depouilleur: str = "",
                   mention_marginale: str = "",
                   lieu_naissance: str = "", lieu_deces: str = "") -> int:
        return self._insert(
            """INSERT INTO actes
               (source_id, lieu_id, type_acte, date_acte, date_evenement,
                annee, folio, numero_acte, notes, image_path, depouilleur,
                mention_marginale, lieu_naissance, lieu_deces)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (source_id, lieu_id, type_acte, date_acte, date_evenement,
             annee, folio, numero_acte, notes, image_path, depouilleur,
             mention_marginale, lieu_naissance, lieu_deces)
        )

    def acte_modifier(self, acte_id: int, **champs) -> bool:
        """Mise à jour partielle : seuls les champs passés sont modifiés."""
        autorisés = {"source_id", "lieu_id", "type_acte", "date_acte", "date_evenement",
                     "annee", "folio", "numero_acte", "notes", "image_path",
                     "depouilleur", "mention_marginale", "lieu_naissance", "lieu_deces"}
        champs = {k: v for k, v in champs.items() if k in autorisés}
        if not champs:
            return False
        set_clause = ", ".join(f"{k} = ?" for k in champs)
        self._exec(f"UPDATE actes SET {set_clause} WHERE id = ?",
                   tuple(champs.values()) + (acte_id,))
        self.connecter().commit()
        return True

    def acte_supprimer(self, acte_id: int) -> bool:
        """Supprime l'acte et ses liaisons personnes (CASCADE)."""
        self._exec("DELETE FROM actes WHERE id = ?", (acte_id,))
        self.connecter().commit()
        return True

    # ════════════════════════════════════════════════════════════════════════
    # PERSONNES
    # ════════════════════════════════════════════════════════════════════════

    def personne_get_ou_creer(self, nom: str, prenom: str = "",
                               sexe: str = "?",
                               profession: str = "") -> int:
        """
        Cherche une personne par nom+prénom+sexe.
        Si sexe connu (M ou F), on différencie les homonymes de sexe différent.
        La crée si elle n'existe pas encore, avec calcul du Soundex.
        """
        if sexe and sexe != "?":
            # Chercher avec le sexe pour éviter de confondre époux/père homonymes
            row = self._one(
                "SELECT id FROM personnes WHERE nom = ? AND prenom = ? AND sexe = ?",
                (nom, prenom, sexe)
            )
        else:
            row = self._one(
                "SELECT id FROM personnes WHERE nom = ? AND prenom = ?",
                (nom, prenom)
            )
        if row:
            return row["id"]
        sdx = soundex_fr(nom)
        return self._insert(
            """INSERT INTO personnes (nom, prenom, sexe, profession, soundex)
               VALUES (?, ?, ?, ?, ?)""",
            (nom, prenom, sexe, profession, sdx)
        )

    def personnes_rechercher(self, nom: str = "", prenom: str = "",
                              phonetique: bool = False) -> list[dict]:
        conditions, params = [], []
        if nom:
            conditions.append("nom LIKE ?")
            params.append(f"%{nom}%")
        if prenom:
            conditions.append("prenom LIKE ?")
            params.append(f"%{prenom}%")
        where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
        resultats = self._rows(
            f"SELECT * FROM personnes {where} ORDER BY nom, prenom",
            tuple(params)
        )
        # En mode phonétique, ajouter les résultats similaires non encore trouvés
        if phonetique and nom:
            ids_trouves = {r["id"] for r in resultats}
            sdx_cible = soundex_fr(nom)
            # Chercher par Soundex
            par_sdx = self._rows(
                "SELECT * FROM personnes WHERE soundex = ? ORDER BY nom, prenom",
                (sdx_cible,)
            )
            # Chercher par distance d'édition sur tous les noms distincts
            tous = self._rows(
                "SELECT DISTINCT id, nom, prenom, sexe, profession, soundex, "
                "nom_variante, notes, cree_le, modifie_le FROM personnes"
            )
            par_lev = [p for p in tous
                       if p["id"] not in ids_trouves
                       and levenshtein(nom.upper(), (p["nom"] or "").upper()) <= 2]
            # Fusionner sans doublons
            for p in par_sdx + par_lev:
                if p["id"] not in ids_trouves:
                    p["_phonetique"] = True  # marquer comme résultat phonétique
                    resultats.append(p)
                    ids_trouves.add(p["id"])
        return resultats

    def personne_actes(self, personne_id: int) -> list[dict]:
        """Tous les actes où cette personne apparaît."""
        return self._rows(
            """SELECT a.id, a.type_acte, a.date_acte, a.annee,
                      l.commune, ap.role
               FROM actes_personnes ap
               JOIN actes a ON a.id = ap.acte_id
               JOIN lieux l ON l.id = a.lieu_id
               WHERE ap.personne_id = ?
               ORDER BY a.annee, a.date_acte""",
            (personne_id,)
        )

    # ════════════════════════════════════════════════════════════════════════
    # ACTES_PERSONNES (liaisons)
    # ════════════════════════════════════════════════════════════════════════

    def acte_personnes(self, acte_id: int) -> list[dict]:
        """Toutes les personnes liées à un acte, avec leur rôle."""
        return self._rows(
            """SELECT p.id, p.nom, p.prenom, p.sexe, p.profession,
                      ap.role, ap.age_declare, ap.signature, ap.notes
               FROM actes_personnes ap
               JOIN personnes p ON p.id = ap.personne_id
               WHERE ap.acte_id = ?
               ORDER BY ap.id""",
            (acte_id,)
        )

    def acte_ajouter_personne(self, acte_id: int, personne_id: int,
                               role: str, age_declare: str = "",
                               signature: str = "?", notes: str = "") -> int:
        return self._insert(
            """INSERT INTO actes_personnes
               (acte_id, personne_id, role, age_declare, signature, notes)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (acte_id, personne_id, role, age_declare, signature, notes)
        )

    def actes_rechercher_phonetique(self, nom: str, **kwargs) -> list[dict]:
        """
        Recherche d'actes avec correspondance phonétique sur le nom.
        Combine résultats exacts + Soundex + Levenshtein.
        """
        # Recherche exacte
        resultats = self.actes_rechercher(nom=nom, **kwargs)
        ids_trouves = {a["id"] for a in resultats}

        # Trouver les noms similaires en base
        sdx_cible = soundex_fr(nom)
        noms_sdx = self._rows(
            "SELECT DISTINCT nom FROM personnes WHERE soundex = ?", (sdx_cible,)
        )
        tous_noms = self._rows("SELECT DISTINCT nom FROM personnes")
        noms_lev  = [r["nom"] for r in tous_noms
                     if levenshtein(nom.upper(), (r["nom"] or "").upper()) <= 2]

        noms_a_chercher = {r["nom"] for r in noms_sdx} | set(noms_lev)
        noms_a_chercher.discard(nom.upper())

        for nom_alt in noms_a_chercher:
            for a in self.actes_rechercher(nom=nom_alt, **kwargs):
                if a["id"] not in ids_trouves:
                    a["_nom_trouve"] = nom_alt  # nom réellement trouvé
                    resultats.append(a)
                    ids_trouves.add(a["id"])

        return resultats

    def personne_ajouter_variante(self, personne_id: int, variante: str):
        """Ajoute une variante orthographique à une personne."""
        p = self._one("SELECT nom_variante FROM personnes WHERE id = ?", (personne_id,))
        if not p:
            return
        variantes = set(filter(None, (p["nom_variante"] or "").split("|")))
        variantes.add(variante.upper().strip())
        self._exec(
            "UPDATE personnes SET nom_variante = ? WHERE id = ?",
            ("|".join(sorted(variantes)), personne_id)
        )
        self.connecter().commit()

    def personne_supprimer_variante(self, personne_id: int, variante: str):
        """Supprime une variante orthographique."""
        p = self._one("SELECT nom_variante FROM personnes WHERE id = ?", (personne_id,))
        if not p:
            return
        variantes = set(filter(None, (p["nom_variante"] or "").split("|")))
        variantes.discard(variante.upper().strip())
        self._exec(
            "UPDATE personnes SET nom_variante = ? WHERE id = ?",
            ("|".join(sorted(variantes)), personne_id)
        )
        self.connecter().commit()

    def calculer_soundex_tous(self):
        """Recalcule le Soundex de toutes les personnes (migration)."""
        personnes = self._rows("SELECT id, nom FROM personnes")
        for p in personnes:
            self._exec(
                "UPDATE personnes SET soundex = ? WHERE id = ?",
                (soundex_fr(p["nom"] or ""), p["id"])
            )
        self.connecter().commit()
        return len(personnes)

    # ════════════════════════════════════════════════════════════════════════
    # DÉTAILS PAR TYPE D'ACTE
    # ════════════════════════════════════════════════════════════════════════

    def acte_details(self, acte_id: int, type_acte: str) -> dict:
        """Retourne les détails spécifiques d'un acte selon son type."""
        table = {"N": "detail_naissance", "M": "detail_mariage",
                 "D": "detail_deces",     "V": "detail_divers"}.get(type_acte)
        if not table:
            return {}
        row = self._one(f"SELECT * FROM {table} WHERE acte_id = ?", (acte_id,))
        return row or {}

    def detail_naissance_sauver(self, acte_id: int,
                                 date_republ: str = "", libre: str = "") -> int:
        """Crée ou met à jour les détails d'un acte de naissance."""
        existant = self._one("SELECT acte_id FROM detail_naissance WHERE acte_id = ?",
                             (acte_id,))
        if existant:
            self._exec(
                "UPDATE detail_naissance SET date_republ=?, libre=? WHERE acte_id=?",
                (date_republ, libre, acte_id)
            )
            self.connecter().commit()
            return acte_id
        return self._insert(
            "INSERT INTO detail_naissance (acte_id, date_republ, libre) VALUES (?,?,?)",
            (acte_id, date_republ, libre)
        )

    def detail_mariage_sauver(self, acte_id: int,
                               lieu_naissance_epoux: str = "",
                               date_nais_epoux: str = "",
                               statut_epoux: str = "",
                               lieu_naissance_epouse: str = "",
                               date_nais_epouse: str = "",
                               statut_epouse: str = "",
                               mention_marginale: str = "",
                               libre: str = "") -> int:
        """Crée ou met à jour les détails d'un acte de mariage."""
        existant = self._one("SELECT acte_id FROM detail_mariage WHERE acte_id = ?",
                             (acte_id,))
        champs = (lieu_naissance_epoux, date_nais_epoux, statut_epoux,
                  lieu_naissance_epouse, date_nais_epouse, statut_epouse,
                  mention_marginale, libre)
        if existant:
            self._exec(
                """UPDATE detail_mariage SET
                   lieu_naissance_epoux=?, date_nais_epoux=?, statut_epoux=?,
                   lieu_naissance_epouse=?, date_nais_epouse=?, statut_epouse=?,
                   mention_marginale=?, libre=?
                   WHERE acte_id=?""",
                champs + (acte_id,)
            )
            self.connecter().commit()
            return acte_id
        return self._insert(
            """INSERT INTO detail_mariage
               (acte_id, lieu_naissance_epoux, date_nais_epoux, statut_epoux,
                lieu_naissance_epouse, date_nais_epouse, statut_epouse,
                mention_marginale, libre)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (acte_id,) + champs
        )

    def detail_deces_sauver(self, acte_id: int,
                             lieu_origine: str = "", date_naissance: str = "",
                             age_declare: str = "", date_republ: str = "",
                             libre: str = "") -> int:
        """Crée ou met à jour les détails d'un acte de décès."""
        existant = self._one("SELECT acte_id FROM detail_deces WHERE acte_id = ?",
                             (acte_id,))
        champs = (lieu_origine, date_naissance, age_declare, date_republ, libre)
        if existant:
            self._exec(
                """UPDATE detail_deces SET
                   lieu_origine=?, date_naissance=?, age_declare=?,
                   date_republ=?, libre=? WHERE acte_id=?""",
                champs + (acte_id,)
            )
            self.connecter().commit()
            return acte_id
        return self._insert(
            """INSERT INTO detail_deces
               (acte_id, lieu_origine, date_naissance, age_declare, date_republ, libre)
               VALUES (?,?,?,?,?,?)""",
            (acte_id,) + champs
        )

    def detail_divers_sauver(self, acte_id: int,
                              sigle_acte: str = "", type_acte_lib: str = "",
                              lieu_origine_intv1: str = "", date_nais_intv1: str = "",
                              age_intv1: str = "", ex_conjoint_intv1: str = "",
                              lieu_origine_intv2: str = "", date_nais_intv2: str = "",
                              age_intv2: str = "", ex_conjoint_intv2: str = "",
                              date_republ: str = "", libre: str = "") -> int:
        """Crée ou met à jour les détails d'un acte divers."""
        existant = self._one("SELECT acte_id FROM detail_divers WHERE acte_id = ?",
                             (acte_id,))
        champs = (sigle_acte, type_acte_lib,
                  lieu_origine_intv1, date_nais_intv1, age_intv1, ex_conjoint_intv1,
                  lieu_origine_intv2, date_nais_intv2, age_intv2, ex_conjoint_intv2,
                  date_republ, libre)
        if existant:
            self._exec(
                """UPDATE detail_divers SET
                   sigle_acte=?, type_acte_lib=?,
                   lieu_origine_intv1=?, date_nais_intv1=?, age_intv1=?, ex_conjoint_intv1=?,
                   lieu_origine_intv2=?, date_nais_intv2=?, age_intv2=?, ex_conjoint_intv2=?,
                   date_republ=?, libre=? WHERE acte_id=?""",
                champs + (acte_id,)
            )
            self.connecter().commit()
            return acte_id
        return self._insert(
            """INSERT INTO detail_divers
               (acte_id, sigle_acte, type_acte_lib,
                lieu_origine_intv1, date_nais_intv1, age_intv1, ex_conjoint_intv1,
                lieu_origine_intv2, date_nais_intv2, age_intv2, ex_conjoint_intv2,
                date_republ, libre)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (acte_id,) + champs
        )

    def detail_sauver(self, acte_id: int, type_acte: str, **kwargs) -> int:
        """Point d'entrée unique pour sauver les détails quel que soit le type.
        Filtre automatiquement les kwargs inconnus pour chaque méthode."""
        import inspect

        def appel_filtre(fn, **kw):
            params = inspect.signature(fn).parameters
            kw_filtre = {k: v for k, v in kw.items() if k in params}
            return fn(acte_id, **kw_filtre)

        if type_acte == "N":
            return appel_filtre(self.detail_naissance_sauver, **kwargs)
        elif type_acte == "M":
            return appel_filtre(self.detail_mariage_sauver, **kwargs)
        elif type_acte == "D":
            return appel_filtre(self.detail_deces_sauver, **kwargs)
        elif type_acte == "V":
            return appel_filtre(self.detail_divers_sauver, **kwargs)
        return acte_id

    # ════════════════════════════════════════════════════════════════════════
    # PRÉNOMS PERSONNALISÉS
    # ════════════════════════════════════════════════════════════════════════

    def prenoms_personnalises_lister(self) -> list[dict]:
        return self._rows(
            "SELECT * FROM prenoms_personnalises ORDER BY prenom")

    def prenom_personnalise_ajouter(self, prenom: str, sexe: str):
        prenom = prenom.strip().upper()
        self._exec(
            "INSERT OR REPLACE INTO prenoms_personnalises (prenom, sexe) VALUES (?, ?)",
            (prenom, sexe)
        )
        self.connecter().commit()

    def prenom_personnalise_supprimer(self, prenom: str):
        self._exec(
            "DELETE FROM prenoms_personnalises WHERE prenom = ?",
            (prenom.strip().upper(),)
        )
        self.connecter().commit()

    def prenom_personnalise_get(self, prenom: str) -> str:
        """Retourne 'M', 'F' ou '' si le prénom n'est pas dans les personnalisés."""
        import unicodedata
        p = prenom.strip().upper()
        p = "".join(c for c in unicodedata.normalize("NFD", p)
                    if unicodedata.category(c) != "Mn")
        row = self._one(
            "SELECT sexe FROM prenoms_personnalises WHERE prenom = ?", (p,))
        return row["sexe"] if row else ""

    # ════════════════════════════════════════════════════════════════════════
    # IMAGES
    # ════════════════════════════════════════════════════════════════════════

    def images_acte(self, acte_id: int) -> list[dict]:
        """Retourne toutes les images associées à un acte."""
        return self._rows(
            "SELECT * FROM actes_images WHERE acte_id = ? ORDER BY ordre",
            (acte_id,)
        )

    def image_ajouter(self, acte_id: int, chemin: str,
                      legende: str = "", ordre: int = None) -> int:
        """Ajoute une image à un acte."""
        if ordre is None:
            row = self._one(
                "SELECT COALESCE(MAX(ordre),0)+1 AS n FROM actes_images WHERE acte_id=?",
                (acte_id,)
            )
            ordre = row["n"] if row else 1
        return self._insert(
            """INSERT INTO actes_images (acte_id, chemin, legende, ordre)
               VALUES (?, ?, ?, ?)""",
            (acte_id, chemin, legende, ordre)
        )

    def image_supprimer(self, image_id: int) -> bool:
        """Supprime la référence image (ne supprime pas le fichier)."""
        self._exec("DELETE FROM actes_images WHERE id = ?", (image_id,))
        self.connecter().commit()
        return True

    def image_modifier_legende(self, image_id: int, legende: str):
        self._exec("UPDATE actes_images SET legende=? WHERE id=?",
                   (legende, image_id))
        self.connecter().commit()

    # ════════════════════════════════════════════════════════════════════════
    # STATISTIQUES
    # ════════════════════════════════════════════════════════════════════════

    def statistiques(self) -> dict:
        """Chiffres clés pour le tableau de bord."""
        return {
            "nb_actes":     self._one("SELECT COUNT(*) AS n FROM actes")["n"],
            "nb_personnes": self._one("SELECT COUNT(*) AS n FROM personnes")["n"],
            "nb_sources":   self._one("SELECT COUNT(*) AS n FROM sources")["n"],
            "nb_lieux":     self._one("SELECT COUNT(*) AS n FROM lieux")["n"],
            "par_type":     self._rows(
                "SELECT type_acte, COUNT(*) AS n FROM actes GROUP BY type_acte"
            ),
            "par_annee":    self._rows(
                """SELECT annee, COUNT(*) AS n FROM actes
                   WHERE annee IS NOT NULL GROUP BY annee ORDER BY annee"""
            ),
        }

    # ════════════════════════════════════════════════════════════════════════
    # EXPORT
    # ════════════════════════════════════════════════════════════════════════

    def exporter_csv(self, chemin_sortie: str,
                     type_acte: str = "", source_id: int = None):
        """Export CSV simple, compatible tableur."""
        import csv
        actes = self.actes_rechercher(type_acte=type_acte, source_id=source_id,
                                       limite=100_000)
        if not actes:
            return 0
        with open(chemin_sortie, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=actes[0].keys())
            writer.writeheader()
            writer.writerows(actes)
        return len(actes)
