"""
main.py
Point d'entrée du logiciel de dépouillement d'état civil.
Lancement : python3 main.py
"""

import sys
from pathlib import Path

from PySide6.QtWidgets import (
    QFileDialog, QScrollArea, QSizePolicy,
    QMenu, QMenuBar,
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QSplitter, QTableWidget, QTableWidgetItem, QLineEdit, QComboBox,
    QPushButton, QLabel, QStatusBar, QDialog, QFormLayout, QSpinBox,
    QTextEdit, QDialogButtonBox, QHeaderView, QGroupBox, QMessageBox,
    QFrame
)
from PySide6.QtCore import Qt, QSize, QTimer
from PySide6.QtGui import QFont, QColor, QAction, QPixmap, QIcon

from database import Database
from prenoms_fr import deduire_sexe, afficher_prenom

DB_CHEMIN = Path(__file__).parent / "depouillements.db"

TYPES = {"": "Tous", "N": "Naissance", "M": "Mariage", "D": "Décès", "V": "Divers"}
ROLES_NMD = {
    "N": ["enfant", "père", "mère", "parrain", "marraine",
          "témoin 1", "témoin 2", "déclarant", "officier état civil"],
    "M": ["époux", "épouse", "père époux", "mère époux",
          "père épouse", "mère épouse", "témoin 1", "témoin 2", "témoin 3", "témoin 4",
          "officier état civil"],
    "D": ["défunt·e", "conjoint·e", "père", "mère",
          "déclarant", "témoin 1", "témoin 2", "officier état civil"],
    "V": ["intervenant 1", "intervenant 2", "père intv.1", "mère intv.1",
          "père intv.2", "mère intv.2", "témoin 1", "témoin 2", "témoin 3", "témoin 4",
          "officier état civil"],
}
COULEURS = {"N": "#d4edda", "M": "#cce5ff", "D": "#f8d7da", "V": "#fff3cd"}



def formater_nom(texte: str) -> str:
    """Convertit en MAJUSCULES avec accents : maraval -> MARAVAL, déjà -> DÉJÀ"""
    return texte.upper()


def formater_prenom(texte: str) -> str:
    """Capitalise chaque prénom : jean-marie -> Jean-Marie, anne marie -> Anne Marie"""
    if not texte:
        return texte
    # Gère les prénoms composés avec tiret ou espace
    import re
    def cap(mot):
        return mot[0].upper() + mot[1:].lower() if mot else mot
    # Séparer sur tiret en préservant le tiret
    parties = re.split(r'(-)', texte)
    resultat = []
    for p in parties:
        if p == '-':
            resultat.append('-')
        else:
            # Chaque partie peut contenir des prénoms séparés par espace
            mots = p.split(' ')
            resultat.append(' '.join(cap(m) for m in mots if m))
    return ''.join(resultat)



# ════════════════════════════════════════════════════════════════════════════════
# TRANSCRIPTION D'ACTE
# ════════════════════════════════════════════════════════════════════════════════

def generer_transcription(acte: dict) -> str:
    """
    Génère le texte de transcription d'un acte au format narratif,
    inspiré du modèle Geneanet (voir exemple cousin).
    """
    lignes = []
    type_acte = acte.get("type_acte", "")
    details   = acte.get("details", {})
    personnes = acte.get("personnes", [])

    TYPES_LABEL = {"N": "Naissance", "M": "Mariage", "D": "Décès", "V": "Acte divers"}

    def get_p(role):
        """Retourne la première personne avec ce rôle."""
        return next((p for p in personnes if p.get("role") == role), None)

    def fmt_personne(p, avec_age=True, avec_comment=True):
        """Formate nom prénom (âge, commentaire)."""
        if not p:
            return ""
        s = f"{p.get('nom','')} {p.get('prenom','')}".strip()
        extras = []
        if avec_age and p.get("age_declare"):
            extras.append(f"{p['age_declare']} ans")
        if avec_comment and p.get("notes"):
            extras.append(p["notes"])
        if extras:
            s += f" ({', '.join(extras)})"
        return s

    def fmt_temoins(roles):
        """Formate la liste des témoins."""
        temoins = [p for p in personnes if p.get("role") in roles]
        if not temoins:
            return ""
        return ", ".join(fmt_personne(t) for t in temoins)

    # ── En-tête : date et type ────────────────────────────────────────────────
    date_evt  = acte.get("date_evenement", "") or ""
    date_acte = acte.get("date_acte", "") or ""
    date_republ = details.get("date_republ", "") or ""

    if date_republ and date_acte:
        lignes.append(f"Le {date_republ} ({date_acte}) :")
    elif date_evt and date_acte and date_evt != date_acte:
        lignes.append(f"Acte du {date_acte} — Événement du {date_evt} :")
    elif date_acte:
        lignes.append(f"Le {date_acte} :")
    elif acte.get("annee"):
        lignes.append(f"{acte['annee']} :")

    # ── Corps selon le type ───────────────────────────────────────────────────
    commune   = acte.get("commune", "")
    dept      = acte.get("departement", "")
    lieu_str  = f"{commune} -{dept}-" if dept else commune

    def fmt_prenom_nom(p):
        """Prénom NOM (ordre civil français)."""
        if not p: return ""
        return f"{p.get('prenom','')} {p.get('nom','')}".strip()

    if type_acte == "N":
        enfant = get_p("enfant")
        pere   = get_p("père")
        mere   = get_p("mère")

        ligne_type = TYPES_LABEL["N"]
        if enfant:
            sexe_str = {"M": "d'un garçon", "F": "d'une fille"}.get(
                enfant.get("sexe","?"), "d'un enfant")
            ligne_type += f" {sexe_str} — {fmt_personne(enfant, avec_age=False)}"
        lieu_nais = acte.get("lieu_naissance","") or ""
        if lieu_nais:
            ligne_type += f" — né(e) à {lieu_nais}"
        elif lieu_str:
            ligne_type += f" — {lieu_str}"
        lignes.append(ligne_type)

        if pere or mere:
            parents = []
            if pere:  parents.append(f"Père : {fmt_personne(pere, avec_age=False)}")
            if mere:  parents.append(f"Mère : {fmt_personne(mere, avec_age=False)}")
            lignes.append("  " + " / ".join(parents))

        parrain  = get_p("parrain")
        marraine = get_p("marraine")
        if parrain or marraine:
            pp = []
            if parrain:  pp.append(f"Parrain : {fmt_personne(parrain)}")
            if marraine: pp.append(f"Marraine : {fmt_personne(marraine)}")
            lignes.append("  " + " / ".join(pp))

        temoins_n = [p for p in personnes if p.get("role","") in ["témoin 1","témoin 2"]]
        if temoins_n:
            lignes.append(f"	Témoins :")
            for t in temoins_n:
                lignes.append(f"		{fmt_personne(t)}")

    elif type_acte == "M":
        epoux  = get_p("époux")
        epouse = get_p("épouse")

        # En-tête
        noms_titre = " et ".join(filter(None, [
            fmt_prenom_nom(epoux)  if epoux  else "",
            fmt_prenom_nom(epouse) if epouse else "",
        ]))
        lignes.append(f"Mariage de {noms_titre}")
        lignes.append("")

        def bloc_conjoint(p, titre, role_pere, role_mere, role_ex,
                          det_lieu, det_nais, det_statut):
            """Formate un bloc époux ou épouse avec parents."""
            if not p:
                return
            parties = [fmt_prenom_nom(p)]
            if p.get("age_declare"):   parties.append(f"{p['age_declare']} ans")
            if p.get("profession"):    parties.append(p["profession"])
            if p.get("notes"):         parties.append(p["notes"])
            nais_parts = []
            if det_nais: nais_parts.append(f"né(e) le {det_nais}")
            if det_lieu: nais_parts.append(f"à {det_lieu}")
            if nais_parts: parties.append(" ".join(nais_parts))
            if det_statut: parties.append(det_statut)
            lignes.append(f"	{titre} : {', '.join(parties)}")

            pere = get_p(role_pere)
            mere = get_p(role_mere)
            lignes.append(f"		Père : {fmt_personne(pere) if pere else 'inconnu'}")
            lignes.append(f"		Mère : {fmt_personne(mere) if mere else 'inconnue'}")

            ex = get_p(role_ex)
            if ex:
                lignes.append(f"		Ex-conjoint(e) : {fmt_personne(ex, avec_age=False)}")
            lignes.append("")

        bloc_conjoint(epoux,  "Époux",
                      "père époux",  "mère époux",  "ex-conjoint époux",
                      details.get("lieu_naissance_epoux",""),
                      details.get("date_nais_epoux",""),
                      details.get("statut_epoux",""))

        bloc_conjoint(epouse, "Épouse",
                      "père épouse", "mère épouse", "ex-conjoint épouse",
                      details.get("lieu_naissance_epouse",""),
                      details.get("date_nais_epouse",""),
                      details.get("statut_epouse",""))

        temoins_liste = [p for p in personnes
                          if p.get("role","").startswith("témoin")]
        if temoins_liste:
            lignes.append(f"	Témoins :")
            for t in temoins_liste:
                lignes.append(f"		{fmt_personne(t)}")
            lignes.append("")

    elif type_acte == "D":
        defunt  = get_p("défunt·e")
        conjoint = get_p("conjoint·e")
        pere    = get_p("père")
        mere    = get_p("mère")
        declarant_d = get_p("déclarant")

        # En-tête
        lieu_deces = acte.get("lieu_deces","") or ""
        ligne_type = TYPES_LABEL["D"]
        if defunt:
            ligne_type += f" — {fmt_personne(defunt, avec_age=False)}"
        if lieu_deces:
            ligne_type += f" — à {lieu_deces}"
        elif lieu_str:
            ligne_type += f" — {lieu_str}"
        lignes.append(ligne_type)
        lignes.append("")

        # Infos défunt
        infos_d = []
        if details.get("date_naissance"):
            infos_d.append(f"né(e) le {details['date_naissance']}")
        if details.get("lieu_origine"):
            infos_d.append(f"originaire de {details['lieu_origine']}")
        if infos_d:
            lignes.append("	" + ", ".join(infos_d))

        if conjoint:
            lignes.append(f"	Conjoint(e) : {fmt_personne(conjoint, avec_age=False)}")

        if pere or mere:
            pp = []
            if pere: pp.append(f"Père : {fmt_personne(pere)}")
            if mere: pp.append(f"Mère : {fmt_personne(mere)}")
            lignes.append("	" + " / ".join(pp))
        lignes.append("")

        temoins_d = [p for p in personnes if p.get("role","") in ["témoin 1","témoin 2"]]
        if temoins_d:
            lignes.append(f"	Témoins :")
            for t in temoins_d:
                lignes.append(f"		{fmt_personne(t)}")
            lignes.append("")

    elif type_acte == "V":
        sigle = details.get("sigle_acte","") or ""
        lib   = details.get("type_acte_lib","") or ""
        ligne_type = lib or sigle or TYPES_LABEL["V"]
        if lieu_str: ligne_type += f" — {lieu_str}"
        lignes.append(ligne_type)

        intv1 = get_p("intervenant 1")
        intv2 = get_p("intervenant 2")
        if intv1: lignes.append(f"  Intervenant 1 : {fmt_personne(intv1)}")
        if intv2: lignes.append(f"  Intervenant 2 : {fmt_personne(intv2)}")

        temoins = fmt_temoins(["témoin 1","témoin 2","témoin 3","témoin 4"])
        if temoins:
            lignes.append(f"  Témoins : {temoins}")

    # ── Officier et déclarant (communs à tous types) ──────────────────────────
    officier   = get_p("officier état civil")
    declarant  = get_p("déclarant")
    if declarant:
        lignes.append(f"	Déclarant : {fmt_personne(declarant)}")
    if officier:
        prenom_off = officier.get("prenom","") or ""
        nom_off    = officier.get("nom","") or ""
        nom_off_str = f"{prenom_off} {nom_off}".strip()
        extras_off  = []
        if officier.get("notes"): extras_off.append(officier["notes"])
        if extras_off: nom_off_str += f" ({chr(44).join(extras_off)})"
        lignes.append(f"	Enregistré par : {nom_off_str}")
    lignes.append("")

    # ── Référence ─────────────────────────────────────────────────────────────
    ref_parts = []
    if lieu_str:                  ref_parts.append(lieu_str)
    if acte.get("source_titre"):  ref_parts.append(acte["source_titre"])
    if acte.get("cote_archive"):  ref_parts.append(acte["cote_archive"])
    folio_num = []
    if acte.get("folio"):         folio_num.append(f"folio {acte['folio']}")
    if acte.get("numero_acte"):   folio_num.append(f"acte n°{acte['numero_acte']}")
    if folio_num:                 ref_parts.append(", ".join(folio_num))
    if ref_parts:
        lignes.append(f"	Sources : {' — '.join(ref_parts)}")

    # ── Notes et mentions marginales ─────────────────────────────────────────
    if acte.get("notes"):
        lignes.append("")
        for i, ln in enumerate(acte["notes"].splitlines()):
            lignes.append(f"	Note : {ln}" if i == 0 else f"	       {ln}")
    if acte.get("mention_marginale"):
        lignes.append("")
        for i, ln in enumerate(acte["mention_marginale"].splitlines()):
            lignes.append(f"	Mentions marginales : {ln}" if i == 0 else f"	                      {ln}")

    return "\n".join(lignes)



def generer_transcription_acte(acte: dict) -> str:
    """
    Génère une transcription au format "style acte" — présentation structurée
    similaire à un document d'archive, inspirée du PDF exemple.
    """
    lignes = []
    type_acte = acte.get("type_acte", "")
    details   = acte.get("details", {})
    personnes = acte.get("personnes", [])
    commune   = acte.get("commune", "")
    dept      = acte.get("departement", "")
    TYPES_LABEL = {"N": "Acte de naissance", "M": "Acte de mariage",
                   "D": "Acte de décès",    "V": "Acte divers"}

    def get_p(role):
        return next((p for p in personnes if p.get("role") == role), None)

    def fmt_pp(p, ordre="prenom_nom"):
        """Prénom NOM ou NOM Prénom selon ordre."""
        if not p: return ""
        if ordre == "prenom_nom":
            return f"{p.get('prenom','')} {p.get('nom','')}".strip()
        return f"{p.get('nom','')} {p.get('prenom','')}".strip()

    def fmt_infos(p, avec_age=True, avec_prof=True, avec_comment=True):
        """Formate les infos complémentaires d'une personne."""
        if not p: return ""
        parties = []
        if avec_age and p.get("age_declare"):
            parties.append(f"{p['age_declare']} ans")
        if avec_prof and p.get("profession"):
            parties.append(p["profession"])
        if avec_comment and p.get("notes"):
            parties.append(p["notes"])
        return ", ".join(parties)

    sep = "─" * 60

    # ── En-tête ───────────────────────────────────────────────────────────────
    lieu_dept = f"{commune} ({dept})" if dept else commune
    lignes.append(f"Commune de {lieu_dept}")
    lignes.append(f"Acte du : {acte.get('date_acte','')}")
    date_republ = details.get("date_republ","") or acte.get("date_evenement","") or ""
    if date_republ:
        lignes.append(f"({date_republ})")
    lignes.append("")

    # ── Type et référence ─────────────────────────────────────────────────────
    lignes.append(TYPES_LABEL.get(type_acte, "Acte"))
    ref = f"Acte N°{acte.get('numero_acte','')}" if acte.get("numero_acte") else ""
    if ref: lignes.append(ref)
    lignes.append("")

    if type_acte == "M":
        epoux  = get_p("époux")
        epouse = get_p("épouse")

        # Identité en titre
        statut_r_e  = details.get("statut_epoux","") or ""
        statut_r_ep = details.get("statut_epouse","") or ""
        nom_epoux  = fmt_pp(epoux, "nom_prenom") if epoux else ""
        nom_epouse = fmt_pp(epouse, "nom_prenom") if epouse else ""
        if statut_r_e:  nom_epoux  += f" ({statut_r_e})"
        if statut_r_ep: nom_epouse += f" ({statut_r_ep})"
        lignes.append(f"{'ÉPOUX':<20} {nom_epoux}")
        lignes.append(f"{'ÉPOUSE':<20} {nom_epouse}")

        # Cote archive
        cote = acte.get("cote_archive","") or ""
        num  = acte.get("numero_acte","") or ""
        if cote or num:
            lignes.append(f"{cote}{'  Acte N°'+num if num else ''}")
        lignes.append(sep)

        # ── Bloc époux ────────────────────────────────────────────────────────
        if epoux:
            inf = fmt_infos(epoux)
            det_nais = details.get("date_nais_epoux","") or ""
            det_lieu = details.get("lieu_naissance_epoux","") or ""
            nais_str = ""
            if det_nais or det_lieu:
                nais_str = " ".join(filter(None,[
                    f"Né le {det_nais}" if det_nais else "",
                    det_lieu
                ]))
            dom = ""  # domicile dans notes époux si renseigné
            ligne_e = f"{fmt_pp(epoux)}"
            if inf: ligne_e += f", {inf}"
            if nais_str: ligne_e += f". {nais_str}."
            lignes.append(f"Époux :  {ligne_e}")

            # Parents époux
            pere_e = get_p("père époux")
            mere_e = get_p("mère époux")
            if pere_e or mere_e:
                lignes.append("")
                lignes.append("  Fils de :")
                if pere_e:
                    lignes.append(f"    {fmt_pp(pere_e)}, {fmt_infos(pere_e)}")
                if mere_e:
                    lignes.append(f"    et de {fmt_pp(mere_e)}, {fmt_infos(mere_e)}")
            ex_e = get_p("ex-conjoint époux")
            if ex_e: lignes.append(f"    Précédemment marié(e) avec : {fmt_pp(ex_e)}")
            lignes.append("")

        lignes.append(sep)

        # ── Bloc épouse ───────────────────────────────────────────────────────
        if epouse:
            inf = fmt_infos(epouse)
            det_nais = details.get("date_nais_epouse","") or ""
            det_lieu = details.get("lieu_naissance_epouse","") or ""
            nais_str = ""
            if det_nais or det_lieu:
                nais_str = " ".join(filter(None,[
                    f"Née le {det_nais}" if det_nais else "",
                    det_lieu
                ]))
            ligne_ep = f"{fmt_pp(epouse)}"
            if inf: ligne_ep += f", {inf}"
            if nais_str: ligne_ep += f". {nais_str}."
            lignes.append(f"Épouse : {ligne_ep}")

            pere_ep = get_p("père épouse")
            mere_ep = get_p("mère épouse")
            if pere_ep or mere_ep:
                lignes.append("")
                lignes.append("  Fille de :")
                if pere_ep:
                    lignes.append(f"    {fmt_pp(pere_ep)}, {fmt_infos(pere_ep)}")
                if mere_ep:
                    lignes.append(f"    et de {fmt_pp(mere_ep)}, {fmt_infos(mere_ep)}")
            ex_ep = get_p("ex-conjoint épouse")
            if ex_ep: lignes.append(f"    Précédemment marié(e) avec : {fmt_pp(ex_ep)}")
            lignes.append("")

        lignes.append(sep)

        # ── Témoins ───────────────────────────────────────────────────────────
        roles_temoins = ["témoin 1","témoin 2","témoin 3","témoin 4"]
        temoins = [p for p in personnes if p.get("role","") in roles_temoins]
        if temoins:
            lignes.append("Témoins :")
            for t in temoins:
                inf = fmt_infos(t)
                ligne_t = f"  {fmt_pp(t)}"
                if inf: ligne_t += f", {inf}"
                lignes.append(ligne_t)
            lignes.append("")

    elif type_acte == "N":
        enfant = get_p("enfant")
        pere   = get_p("père")
        mere   = get_p("mère")
        if enfant:
            sexe = {"M":"Garçon","F":"Fille","?":"Enfant"}.get(
                enfant.get("sexe","?"),"Enfant")
            lieu_nais = acte.get("lieu_naissance","") or ""
            nais_str = f"{fmt_pp(enfant)}"
            if lieu_nais: nais_str += f" — né(e) à {lieu_nais}"
            lignes.append(f"{sexe} : {nais_str}")
        lignes.append(sep)
        if pere:
            lignes.append(f"Père :   {fmt_pp(pere)}, {fmt_infos(pere)}")
        if mere:
            lignes.append(f"Mère :   {fmt_pp(mere)}, {fmt_infos(mere)}")
        parrain  = get_p("parrain");  marraine = get_p("marraine")
        if parrain or marraine:
            lignes.append(sep)
            if parrain:  lignes.append(f"Parrain :  {fmt_pp(parrain)}, {fmt_infos(parrain)}")
            if marraine: lignes.append(f"Marraine : {fmt_pp(marraine)}, {fmt_infos(marraine)}")

        temoins_n = [p for p in personnes if p.get("role","") in ["témoin 1","témoin 2"]]
        if temoins_n:
            lignes.append(sep)
            lignes.append("Témoins :")
            for t in temoins_n:
                inf = fmt_infos(t)
                ligne_t = f"  {fmt_pp(t)}"
                if inf: ligne_t += f", {inf}"
                lignes.append(ligne_t)

    elif type_acte == "D":
        defunt   = get_p("défunt·e")
        conjoint = get_p("conjoint·e")
        pere     = get_p("père")
        mere     = get_p("mère")

        # Titre
        lieu_deces_str = acte.get("lieu_deces","") or ""
        if defunt:
            inf_def = fmt_infos(defunt)
            titre_d = f"{fmt_pp(defunt)}"
            if inf_def: titre_d += f", {inf_def}"
            lignes.append(f"Défunt(e) : {titre_d}")

        lignes.append(sep)

        # Infos biographiques
        nais = details.get("date_naissance","") or ""
        orig = details.get("lieu_origine","") or ""
        if lieu_deces_str: lignes.append(f"Lieu de décès :     {lieu_deces_str}")
        if nais:           lignes.append(f"Né(e) le :          {nais}")
        if orig:           lignes.append(f"Lieu de naissance : {orig}")

        # Famille
        if conjoint or pere or mere:
            lignes.append("")
            if conjoint: lignes.append(f"Conjoint(e) : {fmt_pp(conjoint)}, {fmt_infos(conjoint)}")
            if pere:     lignes.append(f"Père :        {fmt_pp(pere)}, {fmt_infos(pere)}")
            if mere:     lignes.append(f"Mère :        {fmt_pp(mere)}, {fmt_infos(mere)}")

        # Témoins
        temoins_d = [p for p in personnes if p.get("role","") in ["témoin 1","témoin 2"]]
        if temoins_d:
            lignes.append(sep)
            lignes.append("Témoins :")
            for t in temoins_d:
                inf = fmt_infos(t)
                ligne_t = f"  {fmt_pp(t)}"
                if inf: ligne_t += f", {inf}"
                lignes.append(ligne_t)

    # ── Officier ──────────────────────────────────────────────────────────────
    officier  = get_p("officier état civil")
    declarant = get_p("déclarant")
    if declarant or officier:
        lignes.append(sep)
        if declarant: lignes.append(f"Déclarant : {fmt_pp(declarant)}, {fmt_infos(declarant)}")
        if officier:
            off_str = f"{officier.get('prenom','')} {officier.get('nom','')}".strip()
            if officier.get("notes"): off_str += f", {officier['notes']}"
            lignes.append(f"Officier :  {off_str}")

    # ── Source ────────────────────────────────────────────────────────────────
    lignes.append(sep)
    ref_parts = []
    if acte.get("source_titre"):  ref_parts.append(acte["source_titre"])
    if acte.get("cote_archive"):  ref_parts.append(acte["cote_archive"])
    folio_num = []
    if acte.get("folio"):         folio_num.append(f"folio {acte['folio']}")
    if acte.get("numero_acte"):   folio_num.append(f"acte n°{acte['numero_acte']}")
    if folio_num:                 ref_parts.append(", ".join(folio_num))
    if ref_parts:
        lignes.append(f"Source : {' — '.join(ref_parts)}")

    # ── Notes ─────────────────────────────────────────────────────────────────
    if acte.get("notes"):
        lignes.append("")
        lignes.append(sep)
        for i, ln in enumerate(acte["notes"].splitlines()):
            prefix = "Note : " if i == 0 else "       "
            lignes.append(f"{prefix}{ln}")
    if acte.get("mention_marginale"):
        lignes.append("")
        lignes.append(sep)
        lignes.append("Mentions marginales :")
        for ln in acte["mention_marginale"].splitlines():
            lignes.append(f"  {ln}")

    return "\n".join(lignes)

# ── Dialogue : affichage et export de la transcription ───────────────────────

class DialogueTranscription(QDialog):
    """Affiche la transcription d'un acte avec options de copie et export."""

    def __init__(self, texte: str, acte: dict, db: Database, parent=None):
        super().__init__(parent)
        self.texte = texte
        self.acte  = acte
        self.db    = db
        type_label = {"N":"Naissance","M":"Mariage","D":"Décès","V":"Divers"}.get(
            acte.get("type_acte",""), "Acte")
        self.setWindowTitle(f"Transcription — {type_label} {acte.get('date_acte','')}")
        self.setMinimumSize(560, 380)
        self._construire()

    def _construire(self):
        from PySide6.QtWidgets import QTabWidget
        layout = QVBoxLayout(self)

        # Deux onglets : narratif et style acte
        tabs = QTabWidget()

        # Onglet 1 : narratif
        self.txt = QTextEdit()
        self.txt.setPlainText(self.texte)
        self.txt.setFont(QFont("Courier New", 10))
        self.txt.setReadOnly(False)
        tabs.addTab(self.txt, "📝 Format narratif")

        # Onglet 2 : style acte
        self.txt_acte = QTextEdit()
        self.txt_acte.setPlainText(generer_transcription_acte(self.acte))
        self.txt_acte.setFont(QFont("Courier New", 10))
        self.txt_acte.setReadOnly(False)
        tabs.addTab(self.txt_acte, "📄 Style acte")

        layout.addWidget(tabs)
        self.tabs = tabs

        info = QLabel("Vous pouvez modifier le texte avant de le copier ou l'exporter.")
        info.setStyleSheet("color:#888; font-style:italic; font-size:10px;")
        layout.addWidget(info)

        btn_row = QHBoxLayout()

        btn_copier = QPushButton("📋 Copier")
        btn_copier.setToolTip("Copier dans le presse-papier")
        btn_copier.clicked.connect(self._copier)
        btn_row.addWidget(btn_copier)

        btn_export = QPushButton("💾 Enregistrer en .txt")
        btn_export.clicked.connect(self._exporter_txt)
        btn_row.addWidget(btn_export)

        btn_row.addStretch()

        btn_fermer = QPushButton("Fermer")
        btn_fermer.clicked.connect(self.accept)
        btn_row.addWidget(btn_fermer)

        layout.addLayout(btn_row)

    def _copier(self):
        from PySide6.QtWidgets import QApplication
        txt_actif = self.txt_acte if self.tabs.currentIndex() == 1 else self.txt
        QApplication.clipboard().setText(txt_actif.toPlainText())

    def _exporter_txt(self):
        type_label = {"N":"naissance","M":"mariage","D":"deces","V":"divers"}.get(
            self.acte.get("type_acte",""), "acte")
        date = (self.acte.get("date_acte","") or str(self.acte.get("annee",""))).replace("/","-")
        nom_def = f"transcription_{type_label}_{date}.txt"
        chemin, _ = QFileDialog.getSaveFileName(
            self, "Enregistrer la transcription", nom_def,
            "Fichiers texte (*.txt)"
        )
        if chemin:
            txt_actif = self.txt_acte if self.tabs.currentIndex() == 1 else self.txt
            with open(chemin, "w", encoding="utf-8") as f:
                f.write(txt_actif.toPlainText())


# ── Dialogue : saisie d'une source ──────────────────────────────────────────

class DialogueSource(QDialog):
    """Formulaire de création d'un lieu et d'une source/registre."""

    def __init__(self, db: Database, parent=None):
        super().__init__(parent)
        self.db = db
        self.setWindowTitle("Nouvelle source / registre")
        self.setMinimumWidth(480)
        self._construire()

    def _construire(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # ── Lieu ────────────────────────────────────────────────────────────
        grp_lieu = QGroupBox("Lieu")
        form_lieu = QFormLayout(grp_lieu)
        form_lieu.setSpacing(8)

        self.cmb_lieu = QComboBox()
        self._lieux = self.db.lieux_lister()
        self.cmb_lieu.addItem("— Nouveau lieu —", None)
        for l in self._lieux:
            label = f"{l['commune']} ({l['departement']})" if l['departement'] else l['commune']
            self.cmb_lieu.addItem(label, l["id"])
        self.cmb_lieu.currentIndexChanged.connect(self._maj_lieu)
        form_lieu.addRow("Lieu existant", self.cmb_lieu)

        self.txt_commune    = QLineEdit(); self.txt_commune.setPlaceholderText("Commune *")
        self.txt_departement = QLineEdit(); self.txt_departement.setPlaceholderText("ex : Tarn")
        self.txt_insee      = QLineEdit(); self.txt_insee.setPlaceholderText("ex : 81001")
        self.txt_paroisse   = QLineEdit(); self.txt_paroisse.setPlaceholderText("facultatif")
        form_lieu.addRow("Commune *",     self.txt_commune)
        form_lieu.addRow("Département",   self.txt_departement)
        form_lieu.addRow("Code INSEE",    self.txt_insee)
        form_lieu.addRow("Paroisse",      self.txt_paroisse)
        layout.addWidget(grp_lieu)

        # ── Source ───────────────────────────────────────────────────────────
        grp_src = QGroupBox("Source / Registre")
        form_src = QFormLayout(grp_src)
        form_src.setSpacing(8)

        self.txt_titre = QLineEdit(); self.txt_titre.setPlaceholderText("ex : Registre NMD 1820-1870 *")
        self.cmb_type_reg = QComboBox()
        for code, label in [("NMD","Naissances + Mariages + Décès"),
                             ("N","Naissances seules"), ("M","Mariages seuls"),
                             ("D","Décès seuls"), ("BMS","BMS paroissiaux"),
                             ("autre","Autre")]:
            self.cmb_type_reg.addItem(label, code)

        self.spn_debut = QSpinBox(); self.spn_debut.setRange(1000, 2100); self.spn_debut.setValue(1800)
        self.spn_fin   = QSpinBox(); self.spn_fin.setRange(1000, 2100);   self.spn_fin.setValue(1900)
        self.txt_cote  = QLineEdit(); self.txt_cote.setPlaceholderText("ex : 5 MI 81001")
        self.txt_url   = QLineEdit(); self.txt_url.setPlaceholderText("URL des images numérisées")

        form_src.addRow("Titre *",         self.txt_titre)
        form_src.addRow("Type de registre", self.cmb_type_reg)
        form_src.addRow("Année début",     self.spn_debut)
        form_src.addRow("Année fin",       self.spn_fin)
        form_src.addRow("Cote d'archive",  self.txt_cote)
        form_src.addRow("URL images",      self.txt_url)
        layout.addWidget(grp_src)

        # ── Boutons ──────────────────────────────────────────────────────────
        boutons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        boutons.accepted.connect(self._valider)
        boutons.rejected.connect(self.reject)
        boutons.button(QDialogButtonBox.Save).setText("Créer la source")
        boutons.button(QDialogButtonBox.Cancel).setText("Annuler")
        layout.addWidget(boutons)

        self.new_source_id = None

    def _maj_lieu(self):
        lieu_id = self.cmb_lieu.currentData()
        has_new = (lieu_id is None)
        for w in [self.txt_commune, self.txt_departement,
                  self.txt_insee, self.txt_paroisse]:
            w.setVisible(has_new)
            w.setEnabled(has_new)
        if not has_new:
            l = next((x for x in self._lieux if x["id"] == lieu_id), None)
            if l:
                self.txt_commune.setText(l["commune"])
                self.txt_departement.setText(l.get("departement", ""))

    def _valider(self):
        titre = self.txt_titre.text().strip()
        if not titre:
            QMessageBox.warning(self, "Champ manquant", "Le titre de la source est obligatoire.")
            return

        lieu_id = self.cmb_lieu.currentData()
        if lieu_id is None:
            commune = self.txt_commune.text().strip()
            if not commune:
                QMessageBox.warning(self, "Champ manquant", "La commune est obligatoire.")
                return
            lieu_id = self.db.lieu_get_ou_creer(
                commune,
                self.txt_departement.text().strip(),
                self.txt_paroisse.text().strip()
            )
            # Mettre à jour code INSEE si fourni
            if self.txt_insee.text().strip():
                self.db._exec(
                    "UPDATE lieux SET code_insee=? WHERE id=?",
                    (self.txt_insee.text().strip(), lieu_id)
                )
                self.db.connecter().commit()

        self.new_source_id = self.db.source_creer(
            lieu_id=lieu_id,
            titre=titre,
            type_registre=self.cmb_type_reg.currentData(),
            annee_debut=self.spn_debut.value(),
            annee_fin=self.spn_fin.value(),
            cote_archive=self.txt_cote.text().strip(),
            url_images=self.txt_url.text().strip()
        )
        self.accept()


# ── Dialogue : saisie d'un acte ──────────────────────────────────────────────

class DialogueActe(QDialog):
    """Formulaire de saisie / modification d'un acte."""

    def __init__(self, db: Database, acte: dict = None, parent=None,
                 mode_lecture: bool = False):
        super().__init__(parent)
        self.db           = db
        self.acte         = acte
        self.mode_lecture = mode_lecture and acte is not None
        titre = "Nouvel acte" if acte is None else (
            "Consulter l'acte" if self.mode_lecture else "Modifier l'acte")
        self.setWindowTitle(titre)
        self.setMinimumWidth(560)
        self._construire()
        if acte:
            self._remplir(acte)
        if self.mode_lecture:
            self._activer_lecture()

    def _construire(self):
        # Layout principal du dialogue : scroll + boutons fixes en bas
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 8)

        # Zone défilante pour tout le contenu du formulaire
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll_widget = QWidget()
        layout = QVBoxLayout(scroll_widget)
        layout.setSpacing(12)
        layout.setContentsMargins(12, 12, 12, 4)
        scroll.setWidget(scroll_widget)
        main_layout.addWidget(scroll, 1)

        # ── Acte ────────────────────────────────────────────────────────────
        grp_acte = QGroupBox("Acte")
        form = QFormLayout(grp_acte)
        form.setSpacing(8)
        self._form_acte = form  # référence pour _maj_champs_acte

        self.cmb_type = QComboBox()
        for code, label in [("N", "Naissance"), ("M", "Mariage"), ("D", "Décès")]:
            self.cmb_type.addItem(label, code)
        self.cmb_type.currentIndexChanged.connect(self._maj_roles)
        self.cmb_type.currentIndexChanged.connect(self._maj_details)
        self.cmb_type.currentIndexChanged.connect(
            lambda: QTimer.singleShot(0, self._maj_champs_acte))
        form.addRow("Type *", self.cmb_type)

        self.txt_date = QLineEdit(); self.txt_date.setPlaceholderText("AAAA-MM-JJ")
        form.addRow("Date acte *", self.txt_date)

        # Date événement — directement dans le form, setRowVisible gère le label
        self.txt_date_evt = QLineEdit()
        self.txt_date_evt.setPlaceholderText("AAAA-MM-JJ  (si différente de la date de l'acte)")
        form.addRow("Date événement", self.txt_date_evt)

        self.txt_date_republ = QLineEdit()
        self.txt_date_republ.setPlaceholderText("ex : 21 Vend. an III")
        form.addRow("Date républicaine", self.txt_date_republ)

        # Lieu naissance — directement dans le form
        self.txt_lieu_naissance = QLineEdit()
        self.txt_lieu_naissance.setPlaceholderText("Commune de naissance")
        form.addRow("Lieu de naissance", self.txt_lieu_naissance)

        # Lieu décès — directement dans le form
        self.txt_lieu_deces = QLineEdit()
        self.txt_lieu_deces.setPlaceholderText("Commune du décès")
        form.addRow("Lieu de décès", self.txt_lieu_deces)

        self.txt_mention = QLineEdit()
        self.txt_mention.setPlaceholderText("Mentions marginales…")
        form.addRow("Mentions marginales", self.txt_mention)

        self.spn_annee = QSpinBox()
        self.spn_annee.setRange(1500, 2100); self.spn_annee.setValue(1850)
        form.addRow("Année", self.spn_annee)

        self.txt_folio = QLineEdit(); self.txt_folio.setPlaceholderText("ex : 14v")
        form.addRow("Folio / page", self.txt_folio)

        self.txt_numero = QLineEdit(); self.txt_numero.setPlaceholderText("ex : 23")
        form.addRow("N° acte", self.txt_numero)

        # Source
        src_row = QWidget()
        src_hbox = QHBoxLayout(src_row)
        src_hbox.setContentsMargins(0, 0, 0, 0)
        src_hbox.setSpacing(4)
        self.cmb_source = QComboBox()
        self.cmb_source.setSizePolicy(
            self.cmb_source.sizePolicy().horizontalPolicy(),
            self.cmb_source.sizePolicy().verticalPolicy()
        )
        self.cmb_source.currentIndexChanged.connect(self._maj_commune)
        btn_new_src = QPushButton("＋")
        btn_new_src.setFixedWidth(28)
        btn_new_src.setToolTip("Créer une nouvelle source")
        btn_new_src.clicked.connect(self._nouvelle_source)
        src_hbox.addWidget(self.cmb_source, 1)
        src_hbox.addWidget(btn_new_src)
        form.addRow("Source / registre *", src_row)

        self.lbl_commune = QLabel("")
        self.lbl_commune.setStyleSheet("color: #555; font-style: italic;")
        form.addRow("Commune", self.lbl_commune)

        self._charger_sources()

        layout.addWidget(grp_acte)

        # ── Personnes ────────────────────────────────────────────────────────
        grp_pers = QGroupBox("Personnes")
        gp_layout = QVBoxLayout(grp_pers)

        self.lignes_personnes = []
        self.container_pers = QWidget()
        self.pers_layout = QVBoxLayout(self.container_pers)
        self.pers_layout.setSpacing(6)
        self.pers_layout.setContentsMargins(0, 0, 0, 0)
        gp_layout.addWidget(self.container_pers)

        btn_ajouter_pers = QPushButton("+ Ajouter une personne")
        btn_ajouter_pers.clicked.connect(self._ajouter_ligne_personne)
        gp_layout.addWidget(btn_ajouter_pers)
        layout.addWidget(grp_pers)

        # Pré-remplir les rôles selon le type par défaut
        self._maj_roles()

        # ── Détails spécifiques au type ──────────────────────────────────────
        self.grp_details = QGroupBox("Détails spécifiques")
        self.details_layout = QFormLayout(self.grp_details)
        self.details_layout.setSpacing(6)
        self._champs_details = {}
        layout.addWidget(self.grp_details)
        self._maj_details()
        QTimer.singleShot(0, self._maj_champs_acte)

        # ── Notes ────────────────────────────────────────────────────────────
        grp_notes = QGroupBox("Notes")
        n_layout = QVBoxLayout(grp_notes)
        self.txt_notes = QTextEdit(); self.txt_notes.setMaximumHeight(70)
        n_layout.addWidget(self.txt_notes)
        layout.addWidget(grp_notes)

        layout.addStretch()

        # ── Boutons fixes en bas (hors scroll) ───────────────────────────────
        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(12, 4, 12, 0)

        btn_images_form = QPushButton("🖼 Images")
        btn_images_form.setToolTip("Gérer les scans de cet acte")
        btn_images_form.clicked.connect(self._voir_images)
        btn_row.addWidget(btn_images_form)

        btn_transcrire = QPushButton("📄 Voir la transcription")
        btn_transcrire.setToolTip("Générer le texte de transcription de cet acte")
        btn_transcrire.clicked.connect(self._voir_transcription)
        btn_row.addWidget(btn_transcrire)
        btn_row.addStretch()

        self.btn_modifier = QPushButton("✏️ Modifier")
        self.btn_modifier.setStyleSheet(
            "background:#28a745;color:white;font-weight:bold;"
            "padding:4px 12px;border-radius:4px;")
        self.btn_modifier.clicked.connect(self._basculer_modification)
        self.btn_modifier.setVisible(False)
        btn_row.addWidget(self.btn_modifier)

        self.boutons_dialog = QDialogButtonBox(
            QDialogButtonBox.Save | QDialogButtonBox.Cancel
        )
        self.boutons_dialog.accepted.connect(self._valider)
        self.boutons_dialog.rejected.connect(self.reject)
        self.boutons_dialog.button(QDialogButtonBox.Save).setText("Enregistrer")
        self.boutons_dialog.button(QDialogButtonBox.Cancel).setText("Fermer")
        btn_row.addWidget(self.boutons_dialog)
        main_layout.addLayout(btn_row)

    def _activer_lecture(self):
        """Passe tous les champs en lecture seule."""
        self.btn_modifier.setVisible(True)
        self.boutons_dialog.button(QDialogButtonBox.Save).setVisible(False)
        self.boutons_dialog.button(QDialogButtonBox.Cancel).setText("Fermer")
        for w in self.findChildren(QLineEdit):
            w.setReadOnly(True)
            w.setStyleSheet("background:#f5f5f5; color:#555;")
        for w in self.findChildren(QComboBox):
            w.setEnabled(False)
        for w in self.findChildren(QSpinBox):
            w.setReadOnly(True)
            w.setButtonSymbols(QSpinBox.NoButtons)
        for w in self.findChildren(QTextEdit):
            w.setReadOnly(True)
            w.setStyleSheet("background:#f5f5f5; color:#555;")
        for w in self.findChildren(QPushButton):
            if w.text() in ("✕", "⎘", "~", "="):
                w.setEnabled(False)

    def _basculer_modification(self):
        """Déverrouille le formulaire pour modification."""
        self.mode_lecture = False
        self.setWindowTitle("Modifier l'acte")
        self.btn_modifier.setVisible(False)
        self.boutons_dialog.button(QDialogButtonBox.Save).setVisible(True)
        self.boutons_dialog.button(QDialogButtonBox.Cancel).setText("Annuler")
        for w in self.findChildren(QLineEdit):
            w.setReadOnly(False)
            w.setStyleSheet("")
        for w in self.findChildren(QComboBox):
            w.setEnabled(True)
        for w in self.findChildren(QSpinBox):
            w.setReadOnly(False)
            w.setButtonSymbols(QSpinBox.UpDownArrows)
        for w in self.findChildren(QTextEdit):
            w.setReadOnly(False)
            w.setStyleSheet("")
        for w in self.findChildren(QPushButton):
            if w.text() in ("✕", "⎘", "~", "="):
                w.setEnabled(True)

    def _voir_images(self):
        """Ouvre la fenêtre unifiée scan+formulaire et ferme ce formulaire."""
        if not self.acte:
            QMessageBox.information(self, "Images",
                "Enregistrez d'abord l'acte avant d'ajouter des images.")
            return
        dossier = str(Path(self.db.chemin).parent)
        # Stocker les infos nécessaires et fermer le formulaire
        # La fenêtre unifiée sera ouverte par la fenêtre parente
        self._ouvrir_images_apres = (self.db, self.acte, dossier)
        self.done(2)  # Code spécial pour signaler "ouvrir images"

    def _voir_transcription(self):
        """Génère et affiche la transcription de l'acte en cours de saisie."""
        # Construire un dict acte à partir des champs actuels
        source_id = self.cmb_source.currentData()
        src = self.db.source_get(source_id) if source_id else {}
        type_acte = self.cmb_type.currentData()

        acte = {
            "type_acte":      type_acte,
            "date_acte":      self.txt_date.text().strip(),
            "date_evenement": self.txt_date_evt.text().strip(),
            "annee":          self.spn_annee.value(),
            "folio":          self.txt_folio.text().strip(),
            "numero_acte":    self.txt_numero.text().strip(),
            "notes":          self.txt_notes.toPlainText().strip(),
            "commune":        src.get("commune", ""),
            "departement":    src.get("departement", ""),
            "source_titre":   src.get("titre", ""),
            "cote_archive":   src.get("cote_archive", ""),
            "details":        {**{k: w.text().strip()
                               for k, w in self._champs_details.items()},
                               "date_republ": self.txt_date_republ.text().strip()},
            "mention_marginale": self.txt_mention.text().strip(),
            "personnes":      [
                {
                    "role":        l["role"].currentText(),
                    "nom":         l["nom"].text().strip(),
                    "prenom":      l["prenom"].text().strip(),
                    "sexe":        l["sexe"].currentText(),
                    "age_declare": l["age"].text().strip(),
                    "notes":       l["comment"].text().strip(),
                }
                for l in self.lignes_personnes
                if l["nom"].text().strip()
            ],
        }

        texte = generer_transcription(acte)
        dlg = DialogueTranscription(texte, acte, self.db, parent=self)
        dlg.exec()

    def _maj_champs_acte(self):
        """Affiche/masque les champs conditionnels via setRowVisible (Qt 6.4+)."""
        t = self.cmb_type.currentData()
        f = self._form_acte
        f.setRowVisible(self.txt_date_evt,       t != "M")
        f.setRowVisible(self.txt_lieu_naissance, t == "N")
        f.setRowVisible(self.txt_lieu_deces,     t == "D")

    def _form_row_visible(self, form, widget, visible: bool):
        """Masque/affiche le label ET le champ d'une ligne de QFormLayout."""
        from PySide6.QtWidgets import QFormLayout
        idx = form.indexOf(widget)
        if idx >= 0:
            row, role = form.getItemPosition(idx)
            # Masquer/afficher le champ
            item_field = form.itemAt(row, QFormLayout.FieldRole)
            item_label = form.itemAt(row, QFormLayout.LabelRole)
            if item_field and item_field.widget():
                item_field.widget().setVisible(visible)
            if item_label and item_label.widget():
                item_label.widget().setVisible(visible)

    def _maj_details(self):
        """Reconstruit les champs de détail selon le type d'acte sélectionné."""
        type_code = self.cmb_type.currentData()
        # Vider les champs existants
        while self.details_layout.rowCount():
            self.details_layout.removeRow(0)
        self._champs_details = {}

        def add(key, label, placeholder=""):
            w = QLineEdit(); w.setPlaceholderText(placeholder)
            self.details_layout.addRow(label, w)
            self._champs_details[key] = w
            return w

        if type_code == "N":
            add("libre", "Champ libre")

        elif type_code == "M":
            add("lieu_naissance_epoux",  "Lieu de naissance époux")
            add("date_nais_epoux",       "Date naissance époux", "JJ/MM/AAAA")
            add("statut_epoux",          "Statut époux",
                "célibataire / veuf / divorcé")
            add("lieu_naissance_epouse", "Lieu de naissance épouse")
            add("date_nais_epouse",      "Date naissance épouse", "JJ/MM/AAAA")
            add("statut_epouse",         "Statut épouse",
                "célibataire / veuve / divorcée")
            add("libre",                 "Champ libre")

        elif type_code == "D":
            add("lieu_origine",   "Lieu de naissance du défunt")
            add("date_naissance", "Date de naissance", "JJ/MM/AAAA")
            add("libre",          "Champ libre")

        elif type_code == "V":
            add("sigle_acte",        "Sigle acte", "ex : CNT")
            add("type_acte_lib",     "Type d'acte (libellé)", "ex : Contrat de mariage")
            add("lieu_origine_intv1","Lieu de naissance interv. 1")
            add("date_nais_intv1",   "Date naissance interv. 1")
            add("age_intv1",         "Âge interv. 1")
            add("lieu_origine_intv2","Lieu de naissance interv. 2")
            add("date_nais_intv2",   "Date naissance interv. 2")
            add("age_intv2",         "Âge interv. 2")
            add("libre",             "Champ libre")

        self.grp_details.setVisible(bool(self._champs_details))

    def _charger_sources(self):
        self.cmb_source.clear()
        self._sources = self.db.sources_lister()
        for s in self._sources:
            self.cmb_source.addItem(
                f"{s['commune']} — {s['titre']} ({s['annee_debut']}–{s['annee_fin']})",
                s["id"]
            )
        self._maj_commune()

    def _maj_commune(self):
        """Met à jour le label commune quand on change de source."""
        source_id = self.cmb_source.currentData()
        if source_id:
            src = self.db.source_get(source_id)
            if src:
                commune = src.get("commune", "")
                dept    = src.get("departement", "")
                self.lbl_commune.setText(f"{commune} ({dept})" if dept else commune)
        else:
            self.lbl_commune.setText("")

    def _nouvelle_source(self):
        """Ouvre le dialogue de création de source."""
        dlg = DialogueSource(self.db, parent=self)
        if dlg.exec() and dlg.new_source_id:
            self._charger_sources()
            # Sélectionner la source nouvellement créée
            idx = self.cmb_source.findData(dlg.new_source_id)
            if idx >= 0:
                self.cmb_source.setCurrentIndex(idx)
            self._maj_commune()

    def _maj_roles(self):
        type_code = self.cmb_type.currentData()
        roles = ROLES_NMD.get(type_code, [])
        # Mettre à jour les combos de rôle existants
        for ligne in self.lignes_personnes:
            cmb = ligne["role"]
            current = cmb.currentText()
            cmb.clear()
            cmb.addItems(roles)
            idx = cmb.findText(current)
            if idx >= 0:
                cmb.setCurrentIndex(idx)
        # Pré-remplir si aucune ligne — structure par type
        if not self.lignes_personnes:
            if type_code == "M":
                roles_defaut = [
                    "époux", "père époux", "mère époux",
                    "épouse", "père épouse", "mère épouse",
                    "témoin 1", "témoin 2", "témoin 3", "témoin 4",
                ]
            elif type_code == "N":
                roles_defaut = ["enfant", "père", "mère", "parrain", "marraine"]
            elif type_code == "D":
                roles_defaut = ["défunt·e", "père", "mère"]
            elif type_code == "V":
                roles_defaut = ["intervenant 1", "intervenant 2"]
            else:
                roles_defaut = roles[:3]
            for role in roles_defaut:
                self._ajouter_ligne_personne(role_defaut=role)

    def _ajouter_ligne_personne(self, checked=False, role_defaut="",
                                 nom_init="", prenom_init="", sexe_init="?"):
        type_code = self.cmb_type.currentData()
        roles = ROLES_NMD.get(type_code, [])

        # Ligne 1 : rôle, nom, prénom, sexe, âge, boutons
        row1 = QHBoxLayout()
        row1.setSpacing(4)

        cmb_role = QComboBox(); cmb_role.addItems(roles)
        cmb_role.setMinimumWidth(130)
        if role_defaut and (idx := cmb_role.findText(role_defaut)) >= 0:
            cmb_role.setCurrentIndex(idx)

        txt_nom    = QLineEdit(); txt_nom.setPlaceholderText("Nom")
        txt_prenom = QLineEdit(); txt_prenom.setPlaceholderText("Prénom")
        cmb_sexe   = QComboBox(); cmb_sexe.addItems(["?", "M", "F"])
        cmb_sexe.setFixedWidth(46)
        if sexe_init: cmb_sexe.setCurrentText(sexe_init)

        txt_nom.editingFinished.connect(
            lambda w=txt_nom: w.setText(formater_nom(w.text())))
        def _prenom_modifie(w=txt_prenom, cmb_s=cmb_sexe, cmb_r=cmb_role):
            w.setText(formater_prenom(w.text()))
            if cmb_s.currentText() == "?":
                # Vérifier d'abord les prénoms personnalisés (priorité utilisateur)
                premier = w.text().split("-")[0].split(" ")[0]
                sexe_perso = self.db.prenom_personnalise_get(premier)
                if sexe_perso:
                    cmb_s.setCurrentText(sexe_perso)
                else:
                    sexe_auto = deduire_sexe(w.text(), cmb_r.currentText())
                    if sexe_auto != "?":
                        cmb_s.setCurrentText(sexe_auto)
        txt_prenom.editingFinished.connect(_prenom_modifie)
        if nom_init:    txt_nom.setText(formater_nom(nom_init))
        if prenom_init: txt_prenom.setText(formater_prenom(prenom_init))

        txt_age = QLineEdit(); txt_age.setPlaceholderText("Âge")
        txt_age.setFixedWidth(50)

        # Ligne 2 : commentaire (pleine largeur)
        txt_comment = QLineEdit()
        txt_comment.setPlaceholderText("Commentaire (signature, marque, remarque…)")
        txt_comment.setStyleSheet("color: #555; font-style: italic;")

        ligne = {"role": cmb_role, "nom": txt_nom, "prenom": txt_prenom,
                 "sexe": cmb_sexe, "age": txt_age, "comment": txt_comment}

        # Boutons
        btn_var = QPushButton("~")
        btn_var.setFixedWidth(24)
        btn_var.setToolTip("Variantes orthographiques de ce nom")
        btn_var.clicked.connect(lambda l=ligne: self._gerer_variantes(l))

        btn_eq = QPushButton("=")
        btn_eq.setFixedWidth(24)
        btn_eq.setToolTip("Copier le nom de la 1ère personne")
        btn_eq.clicked.connect(lambda: self._copier_nom_premier(ligne))

        btn_dup = QPushButton("⎘")
        btn_dup.setFixedWidth(24)
        btn_dup.setToolTip("Dupliquer cette personne avec un autre rôle")
        btn_dup.clicked.connect(lambda: self._dupliquer_ligne(ligne))

        btn_sup = QPushButton("✕")
        btn_sup.setFixedWidth(24)
        btn_sup.clicked.connect(lambda: self._supprimer_ligne(ligne, row_widget))

        for w in [cmb_role, txt_nom, btn_var, btn_eq, txt_prenom, cmb_sexe, txt_age,
                  btn_dup, btn_sup]:
            row1.addWidget(w)

        row2 = QHBoxLayout()
        row2.setSpacing(4)
        row2.addSpacing(134)   # alignement sous le rôle
        row2.addWidget(txt_comment)

        vbox = QVBoxLayout()
        vbox.setSpacing(2)
        vbox.setContentsMargins(0, 0, 0, 4)
        vbox.addLayout(row1)
        vbox.addLayout(row2)

        row_widget = QWidget()
        row_widget.setLayout(vbox)
        row_widget.setStyleSheet(
            "QWidget { border-bottom: 1px solid #e0e0e0; }"
        )
        self.pers_layout.addWidget(row_widget)
        self.lignes_personnes.append(ligne)
        ligne["_widget"] = row_widget

    def _gerer_variantes(self, ligne):
        """Ouvre le dialogue de gestion des variantes pour la personne de cette ligne."""
        nom = ligne["nom"].text().strip()
        if not nom:
            QMessageBox.information(self, "Variantes", "Saisissez d'abord un nom.")
            return
        # Chercher la personne en base
        p = self.db._one(
            "SELECT id, nom, nom_variante FROM personnes WHERE nom = ?", (nom,)
        )
        if not p:
            QMessageBox.information(self, "Variantes",
                "Enregistrez l'acte d'abord pour gérer les variantes.")
            return
        dlg = DialogueVariantes(self.db, p, parent=self)
        dlg.exec()

    def _copier_nom_premier(self, ligne_cible):
        """Copie le nom de la personne principale selon le rôle de la ligne cible.
        Logique généalogique : père/mère copient le nom de l'enfant/époux/défunt."""
        role_cible = ligne_cible["role"].currentText()
        type_acte  = self.cmb_type.currentData()

        # Rôles "sources" selon le type d'acte
        roles_source = {
            "N": ["enfant"],
            "M": ["époux", "épouse"],
            "D": ["défunt·e"],
            "V": ["intervenant 1"],
        }
        # Rôles "père/mère" qui héritent du nom de la personne principale
        roles_pere_mere = [
            "père", "mère",
            "père époux", "mère époux",
            "père épouse", "mère épouse",
            "père intv.1", "mère intv.1",
            "père intv.2", "mère intv.2",
        ]

        if role_cible in roles_pere_mere:
            # Chercher la personne principale correspondante
            roles_cibles_src = roles_source.get(type_acte, [])
            # Pour père/mère époux → source = époux, pour père/mère épouse → source = épouse
            if "époux" in role_cible:
                roles_cibles_src = ["époux"]
            elif "épouse" in role_cible:
                roles_cibles_src = ["épouse"]
            elif "intv.1" in role_cible:
                roles_cibles_src = ["intervenant 1"]
            elif "intv.2" in role_cible:
                roles_cibles_src = ["intervenant 2"]

            for l in self.lignes_personnes:
                if l is ligne_cible:
                    continue
                if l["role"].currentText() in roles_cibles_src:
                    nom = l["nom"].text().strip()
                    if nom:
                        ligne_cible["nom"].setText(nom)
                    return
        else:
            # Comportement par défaut : copier le nom de la première personne
            for l in self.lignes_personnes:
                if l is ligne_cible:
                    continue
                nom = l["nom"].text().strip()
                if nom:
                    ligne_cible["nom"].setText(nom)
                    return

    def _dupliquer_ligne(self, ligne_source):
        """Duplique une ligne personne avec le rôle suivant dans la liste."""
        type_code = self.cmb_type.currentData()
        roles = ROLES_NMD.get(type_code, [])
        role_actuel = ligne_source["role"].currentText()
        # Trouver le rôle suivant
        try:
            idx_role = roles.index(role_actuel)
            role_suivant = roles[idx_role + 1] if idx_role + 1 < len(roles) else roles[0]
        except ValueError:
            role_suivant = roles[0] if roles else ""

        self._ajouter_ligne_personne(
            role_defaut=role_suivant,
            nom_init=ligne_source["nom"].text(),
            prenom_init=ligne_source["prenom"].text(),
            sexe_init=ligne_source["sexe"].currentText()
        )
        # Ne pas copier le commentaire lors d'une duplication

    def _supprimer_ligne(self, ligne, widget):
        self.lignes_personnes.remove(ligne)
        widget.setParent(None)

    def _remplir(self, acte: dict):
        idx = self.cmb_type.findData(acte["type_acte"])
        if idx >= 0:
            self.cmb_type.setCurrentIndex(idx)
        self.txt_date.setText(acte.get("date_acte", ""))
        self.txt_date_evt.setText(acte.get("date_evenement", "") or "")
        det = acte.get("details", {})
        self.txt_date_republ.setText(det.get("date_republ", "") or "")
        self.txt_mention.setText(acte.get("mention_marginale", "") or "")
        self.txt_lieu_naissance.setText(acte.get("lieu_naissance", "") or "")
        self.txt_lieu_deces.setText(acte.get("lieu_deces", "") or "")
        self.spn_annee.setValue(acte.get("annee") or 1850)
        self.txt_folio.setText(acte.get("folio", ""))
        self.txt_numero.setText(acte.get("numero_acte", ""))
        self.txt_notes.setPlainText(acte.get("notes", ""))
        idx_src = self.cmb_source.findData(acte.get("source_id"))
        if idx_src >= 0:
            self.cmb_source.setCurrentIndex(idx_src)
        # Détails spécifiques
        details = acte.get("details", {})
        for key, widget in self._champs_details.items():
            widget.setText(str(details.get(key, "") or ""))

        # Vider les lignes pré-remplies par _maj_roles avant de charger les vraies
        for ligne in list(self.lignes_personnes):
            self._supprimer_ligne(ligne, ligne["_widget"])

        # Personnes existantes depuis la base
        for p in acte.get("personnes", []):
            self._ajouter_ligne_personne(
                role_defaut=p["role"],
                nom_init=p["nom"],
                prenom_init=p["prenom"],
                sexe_init=p.get("sexe", "?")
            )
            self.lignes_personnes[-1]["age"].setText(p.get("age_declare", "") or "")
            self.lignes_personnes[-1]["comment"].setText(p.get("notes", "") or "")

    def _valider(self):
        source_id = self.cmb_source.currentData()
        if not source_id:
            QMessageBox.warning(self, "Champ manquant", "Veuillez sélectionner une source.")
            return

        # Récupérer le lieu depuis la source
        source = self.db.source_get(source_id)
        lieu_id = source["lieu_id"] if source else None

        type_acte  = self.cmb_type.currentData()
        date_acte  = self.txt_date.text().strip()
        annee      = self.spn_annee.value()

        date_evenement    = self.txt_date_evt.text().strip() if self.txt_date_evt.isVisible() else ""
        mention_marginale = self.txt_mention.text().strip()
        lieu_naissance    = self.txt_lieu_naissance.text().strip()
        lieu_deces        = self.txt_lieu_deces.text().strip()

        if self.acte:
            acte_id = self.acte["id"]
            self.db.acte_modifier(acte_id,
                                   source_id=source_id, lieu_id=lieu_id,
                                   type_acte=type_acte,
                                   date_acte=date_acte, annee=annee,
                                   date_evenement=date_evenement,
                                   mention_marginale=mention_marginale,
                                   lieu_naissance=lieu_naissance,
                                   lieu_deces=lieu_deces,
                                   folio=self.txt_folio.text().strip(),
                                   numero_acte=self.txt_numero.text().strip(),
                                   notes=self.txt_notes.toPlainText())
        else:
            acte_id = self.db.acte_creer(
                source_id=source_id, lieu_id=lieu_id,
                type_acte=type_acte, date_acte=date_acte, annee=annee,
                date_evenement=date_evenement,
                mention_marginale=mention_marginale,
                lieu_naissance=lieu_naissance,
                lieu_deces=lieu_deces,
                folio=self.txt_folio.text().strip(),
                numero_acte=self.txt_numero.text().strip(),
                notes=self.txt_notes.toPlainText()
            )

        # Détails spécifiques
        kwargs_details = {k: w.text().strip() for k, w in self._champs_details.items()}
        # date_republ commune à tous les types
        kwargs_details["date_republ"] = self.txt_date_republ.text().strip()
        if kwargs_details:
            self.db.detail_sauver(acte_id, type_acte, **kwargs_details)

        # Personnes — en mode modification, on efface et recrée les liaisons
        if self.acte:
            self.db._exec(
                "DELETE FROM actes_personnes WHERE acte_id = ?", (acte_id,)
            )
            self.db.connecter().commit()

        for ligne in self.lignes_personnes:
            nom = ligne["nom"].text().strip()
            if not nom:
                continue
            p_id = self.db.personne_get_ou_creer(
                nom, ligne["prenom"].text().strip(),
                ligne["sexe"].currentText()
            )
            try:
                self.db.acte_ajouter_personne(
                    acte_id, p_id, ligne["role"].currentText(),
                    age_declare=ligne["age"].text().strip(),
                    notes=ligne["comment"].text().strip()
                )
            except Exception:
                pass  # doublon strict acte+personne+rôle — ignoré

        self.accept()



# ── Dialogue : gestion des sources (modifier / supprimer) ────────────────────

class DialogueGestionSources(QDialog):
    """Liste des sources avec possibilité de modifier ou supprimer."""

    def __init__(self, db: Database, parent=None):
        super().__init__(parent)
        self.db = db
        self.setWindowTitle("Gérer les sources")
        self.setMinimumSize(700, 400)
        self._construire()
        self._charger()

    def _construire(self):
        layout = QVBoxLayout(self)

        self.tableau = QTableWidget()
        self.tableau.setColumnCount(6)
        self.tableau.setHorizontalHeaderLabels([
            "ID", "Commune", "Titre", "Type", "Années", "Cote"
        ])
        self.tableau.setSelectionBehavior(QTableWidget.SelectRows)
        self.tableau.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tableau.verticalHeader().setVisible(False)
        hdr = self.tableau.horizontalHeader()
        hdr.setSectionResizeMode(QHeaderView.Interactive)
        hdr.setSectionResizeMode(2, QHeaderView.Stretch)  # Titre non redimensionnable
        hdr.setStretchLastSection(False)
        self.tableau.setColumnWidth(0, 40)
        self.tableau.setColumnWidth(1, 150)
        self.tableau.setColumnWidth(3, 60)
        self.tableau.setColumnWidth(4, 90)
        self.tableau.doubleClicked.connect(self._modifier)
        layout.addWidget(self.tableau)

        btn_layout = QHBoxLayout()
        btn_modifier = QPushButton("✏️ Modifier")
        btn_modifier.clicked.connect(self._modifier)
        btn_supprimer = QPushButton("🗑 Supprimer")
        btn_supprimer.clicked.connect(self._supprimer)
        btn_fermer = QPushButton("Fermer")
        btn_fermer.clicked.connect(self.accept)
        btn_layout.addWidget(btn_modifier)
        btn_layout.addWidget(btn_supprimer)
        btn_layout.addStretch()
        btn_layout.addWidget(btn_fermer)
        layout.addLayout(btn_layout)

    def _charger(self):
        self._sources = self.db.sources_lister()
        self.tableau.setRowCount(len(self._sources))
        for i, s in enumerate(self._sources):
            annees = f"{s.get('annee_debut','')}–{s.get('annee_fin','')}"
            vals = [str(s["id"]), s.get("commune",""), s.get("titre",""),
                    s.get("type_registre",""), annees, s.get("cote_archive","")]
            for j, v in enumerate(vals):
                item = QTableWidgetItem(v or "")
                item.setData(Qt.UserRole, s["id"])
                self.tableau.setItem(i, j, item)

    def _source_selectionnee(self):
        row = self.tableau.currentRow()
        if row < 0:
            return None
        src_id = self.tableau.item(row, 0).data(Qt.UserRole)
        return next((s for s in self._sources if s["id"] == src_id), None)

    def _modifier(self):
        src = self._source_selectionnee()
        if not src:
            QMessageBox.information(self, "Sélection", "Sélectionnez une source.")
            return
        dlg = DialogueModifierSource(self.db, src, parent=self)
        if dlg.exec():
            self._charger()

    def _supprimer(self):
        src = self._source_selectionnee()
        if not src:
            QMessageBox.information(self, "Sélection", "Sélectionnez une source.")
            return
        boite = QMessageBox(self)
        boite.setWindowTitle("Confirmer la suppression")
        boite.setText(
            f"Supprimer la source «{src['titre']}» ?\n\n"
            "Les actes liés à cette source ne pourront plus être affichés."
        )
        btn_oui = boite.addButton("Oui, supprimer", QMessageBox.YesRole)
        boite.addButton("Annuler", QMessageBox.NoRole)
        boite.exec()
        if boite.clickedButton() is btn_oui:
            try:
                self.db._exec("DELETE FROM sources WHERE id = ?", (src["id"],))
                self.db.connecter().commit()
                self._charger()
            except Exception as e:
                QMessageBox.warning(self, "Erreur",
                    f"Impossible de supprimer : des actes utilisent cette source.\n{e}")


class DialogueModifierSource(QDialog):
    """Formulaire de modification d'une source existante."""

    def __init__(self, db: Database, source: dict, parent=None):
        super().__init__(parent)
        self.db = db
        self.source = source
        self.setWindowTitle("Modifier la source")
        self.setMinimumWidth(480)
        self._construire()
        self._remplir()

    def _construire(self):
        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(8)

        self.txt_titre = QLineEdit()
        self.cmb_type_reg = QComboBox()
        for code, label in [("NMD","Naissances + Mariages + Décès"),
                             ("N","Naissances seules"), ("M","Mariages seuls"),
                             ("D","Décès seuls"), ("BMS","BMS paroissiaux"),
                             ("autre","Autre")]:
            self.cmb_type_reg.addItem(label, code)
        self.spn_debut = QSpinBox(); self.spn_debut.setRange(1000, 2100)
        self.spn_fin   = QSpinBox(); self.spn_fin.setRange(1000, 2100)
        self.txt_cote  = QLineEdit()
        self.txt_url   = QLineEdit()
        self.lbl_commune = QLabel()
        self.lbl_commune.setStyleSheet("color:#555; font-style:italic;")

        form.addRow("Commune",         self.lbl_commune)
        form.addRow("Titre *",         self.txt_titre)
        form.addRow("Type de registre", self.cmb_type_reg)
        form.addRow("Année début",     self.spn_debut)
        form.addRow("Année fin",       self.spn_fin)
        form.addRow("Cote d'archive",  self.txt_cote)
        form.addRow("URL images",      self.txt_url)
        layout.addLayout(form)

        boutons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        boutons.accepted.connect(self._valider)
        boutons.rejected.connect(self.reject)
        boutons.button(QDialogButtonBox.Save).setText("Enregistrer")
        boutons.button(QDialogButtonBox.Cancel).setText("Annuler")
        layout.addWidget(boutons)

    def _remplir(self):
        self.lbl_commune.setText(
            f"{self.source.get('commune','')} ({self.source.get('departement','')})"
        )
        self.txt_titre.setText(self.source.get("titre", ""))
        idx = self.cmb_type_reg.findData(self.source.get("type_registre", "NMD"))
        if idx >= 0: self.cmb_type_reg.setCurrentIndex(idx)
        self.spn_debut.setValue(self.source.get("annee_debut") or 1800)
        self.spn_fin.setValue(self.source.get("annee_fin") or 1900)
        self.txt_cote.setText(self.source.get("cote_archive", "") or "")
        self.txt_url.setText(self.source.get("url_images", "") or "")

    def _valider(self):
        titre = self.txt_titre.text().strip()
        if not titre:
            QMessageBox.warning(self, "Champ manquant", "Le titre est obligatoire.")
            return
        self.db._exec(
            """UPDATE sources SET titre=?, type_registre=?,
               annee_debut=?, annee_fin=?, cote_archive=?, url_images=?
               WHERE id=?""",
            (titre, self.cmb_type_reg.currentData(),
             self.spn_debut.value(), self.spn_fin.value(),
             self.txt_cote.text().strip(), self.txt_url.text().strip(),
             self.source["id"])
        )
        self.db.connecter().commit()
        self.accept()


# ── Dialogue : variantes orthographiques ─────────────────────────────────────

class DialogueVariantes(QDialog):
    """Gestion des variantes orthographiques d'un nom."""

    def __init__(self, db, personne: dict, parent=None):
        super().__init__(parent)
        self.db = db
        self.personne = personne
        self.setWindowTitle(f"Variantes — {personne['nom']}")
        self.setMinimumWidth(380)
        self._construire()
        self._charger()

    def _construire(self):
        layout = QVBoxLayout(self)

        layout.addWidget(QLabel(
            f"Variantes orthographiques connues pour : <b>{self.personne['nom']}</b>"
        ))

        # Similarités phonétiques suggérées
        from database import soundex_fr, levenshtein
        sdx = soundex_fr(self.personne["nom"])
        similaires = self.db._rows(
            "SELECT DISTINCT nom FROM personnes WHERE soundex = ? AND nom != ?",
            (sdx, self.personne["nom"])
        )
        lev_sim = self.db._rows("SELECT DISTINCT nom FROM personnes WHERE nom != ?",
                                 (self.personne["nom"],))
        lev_sim = [r["nom"] for r in lev_sim
                   if levenshtein(self.personne["nom"], r["nom"]) <= 2]
        suggestions = list({r["nom"] for r in similaires} | set(lev_sim))

        if suggestions:
            grp = QGroupBox("Noms similaires détectés en base")
            g_layout = QVBoxLayout(grp)
            g_layout.addWidget(QLabel(
                "Ces noms ont le même son ou une orthographe proche :"
            ))
            for s in sorted(suggestions)[:10]:
                lbl = QLabel(f"  • {s}")
                lbl.setStyleSheet("color:#555;")
                g_layout.addWidget(lbl)
            layout.addWidget(grp)

        # Liste des variantes manuelles
        grp2 = QGroupBox("Variantes enregistrées")
        g2_layout = QVBoxLayout(grp2)
        self.lst_variantes = QTableWidget(0, 1)
        self.lst_variantes.setHorizontalHeaderLabels(["Variante"])
        self.lst_variantes.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.lst_variantes.setMaximumHeight(140)
        g2_layout.addWidget(self.lst_variantes)

        row_add = QHBoxLayout()
        self.txt_nouvelle = QLineEdit()
        self.txt_nouvelle.setPlaceholderText("Nouvelle variante…")
        self.txt_nouvelle.returnPressed.connect(self._ajouter)
        btn_add = QPushButton("Ajouter")
        btn_add.clicked.connect(self._ajouter)
        btn_del = QPushButton("Supprimer")
        btn_del.clicked.connect(self._supprimer)
        row_add.addWidget(self.txt_nouvelle)
        row_add.addWidget(btn_add)
        row_add.addWidget(btn_del)
        g2_layout.addLayout(row_add)
        layout.addWidget(grp2)

        btn_fermer = QPushButton("Fermer")
        btn_fermer.clicked.connect(self.accept)
        layout.addWidget(btn_fermer)

    def _charger(self):
        variantes = list(filter(None,
            (self.personne.get("nom_variante") or "").split("|")))
        self.lst_variantes.setRowCount(len(variantes))
        for i, v in enumerate(variantes):
            self.lst_variantes.setItem(i, 0, QTableWidgetItem(v))

    def _ajouter(self):
        val = self.txt_nouvelle.text().strip().upper()
        if not val:
            return
        self.db.personne_ajouter_variante(self.personne["id"], val)
        self.personne["nom_variante"] = (
            self.db._one("SELECT nom_variante FROM personnes WHERE id=?",
                         (self.personne["id"],)) or {}
        ).get("nom_variante", "")
        self.txt_nouvelle.clear()
        self._charger()

    def _supprimer(self):
        row = self.lst_variantes.currentRow()
        if row < 0:
            return
        val = self.lst_variantes.item(row, 0).text()
        self.db.personne_supprimer_variante(self.personne["id"], val)
        self.personne["nom_variante"] = (
            self.db._one("SELECT nom_variante FROM personnes WHERE id=?",
                         (self.personne["id"],)) or {}
        ).get("nom_variante", "")
        self._charger()


# ── Dialogue : export CSV Geneanet ───────────────────────────────────────────

class DialogueExport(QDialog):
    """Choix du périmètre et lancement de l'export CSV compatible Geneanet."""

    def __init__(self, db: Database, parent=None):
        super().__init__(parent)
        self.db = db
        self.setWindowTitle("Exporter vers Geneanet (CSV)")
        self.setMinimumWidth(440)
        self._construire()

    def _construire(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # ── Périmètre ────────────────────────────────────────────────────────
        grp_perim = QGroupBox("Périmètre d'export")
        form = QFormLayout(grp_perim)
        form.setSpacing(8)

        self.cmb_type = QComboBox()
        self.cmb_type.addItem("Tous les types", "")
        for code, label in [("N","Naissances"), ("M","Mariages"),
                             ("D","Décès"), ("V","Divers")]:
            self.cmb_type.addItem(label, code)
        form.addRow("Type d'acte", self.cmb_type)

        self.cmb_source = QComboBox()
        self.cmb_source.addItem("Toutes les sources", None)
        for s in self.db.sources_lister():
            self.cmb_source.addItem(
                f"{s['commune']} — {s['titre']}", s["id"]
            )
        form.addRow("Source / registre", self.cmb_source)

        self.spn_min = QSpinBox(); self.spn_min.setRange(0, 2100)
        self.spn_min.setSpecialValueText("—"); self.spn_min.setValue(0)
        self.spn_max = QSpinBox(); self.spn_max.setRange(0, 2100)
        self.spn_max.setSpecialValueText("—"); self.spn_max.setValue(0)
        annees_row = QWidget()
        annees_hbox = QHBoxLayout(annees_row)
        annees_hbox.setContentsMargins(0,0,0,0)
        annees_hbox.addWidget(self.spn_min)
        annees_hbox.addWidget(QLabel("à"))
        annees_hbox.addWidget(self.spn_max)
        annees_hbox.addStretch()
        form.addRow("Années", annees_row)
        layout.addWidget(grp_perim)

        # ── Options ──────────────────────────────────────────────────────────
        grp_opt = QGroupBox("Options")
        opt_layout = QVBoxLayout(grp_opt)
        from PySide6.QtWidgets import QCheckBox
        self.chk_un_fichier = QCheckBox(
            "Un fichier par type (N, M, D, V séparément)"
        )
        self.chk_un_fichier.setChecked(True)
        opt_layout.addWidget(self.chk_un_fichier)
        layout.addWidget(grp_opt)

        # ── Info ─────────────────────────────────────────────────────────────
        info = QLabel(
            "Le fichier CSV produit est directement importable sur Geneanet\n"
            "via Projets → Mes contributions → Relevés systématiques."
        )
        info.setStyleSheet("color:#555; font-style:italic;")
        layout.addWidget(info)

        # ── Boutons ──────────────────────────────────────────────────────────
        boutons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        boutons.button(QDialogButtonBox.Save).setText("Choisir le dossier et exporter")
        boutons.button(QDialogButtonBox.Cancel).setText("Annuler")
        boutons.accepted.connect(self._exporter)
        boutons.rejected.connect(self.reject)
        layout.addWidget(boutons)

    def _exporter(self):
        dossier = QFileDialog.getExistingDirectory(
            self, "Choisir le dossier de destination"
        )
        if not dossier:
            return

        type_acte = self.cmb_type.currentData()
        source_id = self.cmb_source.currentData()
        annee_min = self.spn_min.value() or None
        annee_max = self.spn_max.value() or None
        un_fichier_par_type = self.chk_un_fichier.isChecked()

        types_a_exporter = (
            [type_acte] if type_acte
            else (["N","M","D","V"] if un_fichier_par_type else [""])
        )

        total = 0
        fichiers = []
        for t in types_a_exporter:
            nb, chemin = exporter_csv_geneanet(
                self.db, dossier,
                type_acte=t, source_id=source_id,
                annee_min=annee_min, annee_max=annee_max
            )
            if nb > 0:
                total += nb
                fichiers.append(f"  • {chemin.split('/')[-1]} ({nb} actes)")

        if total == 0:
            QMessageBox.information(self, "Export", "Aucun acte à exporter.")
            return

        QMessageBox.information(
            self, "Export terminé",
            f"{total} acte(s) exporté(s) :\n" + "\n".join(fichiers) +
            "\n\nVous pouvez déposer ces fichiers sur Geneanet via\n"
            "Projets → Mes contributions → Relevés systématiques."
        )
        self.accept()


def exporter_csv_geneanet(db: Database, dossier: str,
                           type_acte: str = "", source_id: int = None,
                           annee_min: int = None, annee_max: int = None):
    """
    Génère un fichier CSV compatible Geneanet.
    Retourne (nb_actes, chemin_fichier).
    """
    import csv, os

    # Colonnes par type d'acte
    COLONNES = {
        "N": ["Type", "Date acte", "Année", "Commune", "Département",
              "Folio", "N° acte", "Source", "Cote archive",
              "Nom enfant", "Prénom enfant", "Sexe enfant",
              "Nom père", "Prénom père", "Profession père",
              "Nom mère", "Prénom mère",
              "Prénom parrain", "Prénom marraine",
              "Date républicaine", "Notes"],
        "M": ["Type", "Date acte", "Année", "Commune", "Département",
              "Folio", "N° acte", "Source", "Cote archive",
              "Nom époux", "Prénom époux", "Age époux",
              "Lieu origine époux", "Date naissance époux",
              "Ex-conjoint époux",
              "Nom épouse", "Prénom épouse", "Age épouse",
              "Lieu origine épouse", "Date naissance épouse",
              "Ex-conjoint épouse",
              "Nom père époux", "Prénom père époux",
              "Nom mère époux", "Prénom mère époux",
              "Nom père épouse", "Prénom père épouse",
              "Nom mère épouse", "Prénom mère épouse",
              "Prénom témoin 1", "Prénom témoin 2",
              "Prénom témoin 3", "Prénom témoin 4",
              "Date républicaine", "Notes"],
        "D": ["Type", "Date acte", "Année", "Commune", "Département",
              "Folio", "N° acte", "Source", "Cote archive",
              "Nom défunt", "Prénom défunt", "Sexe défunt",
              "Age déclaré", "Date naissance", "Lieu origine",
              "Nom conjoint", "Prénom conjoint",
              "Nom père", "Prénom père",
              "Nom mère", "Prénom mère",
              "Nom déclarant", "Prénom déclarant",
              "Date républicaine", "Notes"],
        "V": ["Type", "Date acte", "Année", "Commune", "Département",
              "Folio", "N° acte", "Source", "Cote archive",
              "Sigle acte", "Type acte libellé",
              "Nom intervenant 1", "Prénom intervenant 1", "Age interv. 1",
              "Nom intervenant 2", "Prénom intervenant 2", "Age interv. 2",
              "Prénom témoin 1", "Prénom témoin 2",
              "Date républicaine", "Notes"],
    }

    ROLES = {
        "N": {"enfant": ("Nom enfant","Prénom enfant","Sexe enfant"),
              "père":   ("Nom père","Prénom père","Profession père"),
              "mère":   ("Nom mère","Prénom mère",None),
              "parrain":   (None,"Prénom parrain",None),
              "marraine":  (None,"Prénom marraine",None)},
        "M": {"époux":        ("Nom époux","Prénom époux",None),
              "épouse":       ("Nom épouse","Prénom épouse",None),
              "père époux":   ("Nom père époux","Prénom père époux",None),
              "mère époux":   ("Nom mère époux","Prénom mère époux",None),
              "père épouse":  ("Nom père épouse","Prénom père épouse",None),
              "mère épouse":  ("Nom mère épouse","Prénom mère épouse",None),
              "témoin 1":     (None,"Prénom témoin 1",None),
              "témoin 2":     (None,"Prénom témoin 2",None),
              "témoin 3":     (None,"Prénom témoin 3",None),
              "témoin 4":     (None,"Prénom témoin 4",None)},
        "D": {"défunt·e":    ("Nom défunt","Prénom défunt","Sexe défunt"),
              "conjoint·e":  ("Nom conjoint","Prénom conjoint",None),
              "père":        ("Nom père","Prénom père",None),
              "mère":        ("Nom mère","Prénom mère",None),
              "déclarant":   ("Nom déclarant","Prénom déclarant",None)},
        "V": {"intervenant 1": ("Nom intervenant 1","Prénom intervenant 1",None),
              "intervenant 2": ("Nom intervenant 2","Prénom intervenant 2",None),
              "témoin 1":      (None,"Prénom témoin 1",None),
              "témoin 2":      (None,"Prénom témoin 2",None)},
    }

    types_export = [type_acte] if type_acte else ["N","M","D","V"]
    # Si pas de type spécifié et un seul fichier demandé, on utilise colonnes N par défaut
    colonnes = COLONNES.get(type_acte, COLONNES["N"]) if type_acte else COLONNES["N"]

    actes = db.actes_rechercher(
        type_acte=type_acte, source_id=source_id,
        annee_min=annee_min, annee_max=annee_max, limite=100_000
    )
    if not actes:
        return 0, ""

    label = {"N":"naissances","M":"mariages","D":"deces","V":"divers"}.get(type_acte, "tous")
    nom_fichier = f"geneanet_export_{label}.csv"
    chemin = os.path.join(dossier, nom_fichier)
    colonnes = COLONNES.get(type_acte, list({c for t in COLONNES.values() for c in t[:9]}))
    roles_map = ROLES.get(type_acte, {})

    lignes = []
    for a in actes:
        personnes = db.acte_personnes(a["id"])
        details   = db.acte_details(a["id"], a["type_acte"])

        row = {c: "" for c in colonnes}
        row["Type"]          = {"N":"Naissance","M":"Mariage","D":"Décès","V":"Divers"}.get(a["type_acte"],"")
        row["Date acte"]     = a.get("date_acte","") or ""
        row["Année"]         = str(a.get("annee","") or "")
        row["Commune"]       = a.get("commune","") or ""
        row["Département"]   = a.get("departement","") or ""
        row["Folio"]         = a.get("folio","") or ""
        row["N° acte"]       = a.get("numero_acte","") or ""
        row["Source"]        = a.get("source_titre","") or ""
        row["Cote archive"]  = a.get("cote_archive","") or ""
        row["Notes"]         = a.get("notes","") or ""

        # Champs spécifiques depuis details
        if "Date républicaine" in row:
            row["Date républicaine"] = details.get("date_republ","") or ""
        if "Sigle acte" in row:
            row["Sigle acte"] = details.get("sigle_acte","") or ""
        if "Type acte libellé" in row:
            row["Type acte libellé"] = details.get("type_acte_lib","") or ""
        if "Age déclaré" in row:
            row["Age déclaré"] = details.get("age_declare","") or ""
        if "Date naissance" in row:
            row["Date naissance"] = details.get("date_naissance","") or ""
        if "Lieu origine" in row:
            row["Lieu origine"] = details.get("lieu_origine","") or ""
        for suffixe, champ_detail in [
            ("époux","lieu_origine_epoux"), ("époux","age_epoux"),
            ("épouse","lieu_origine_epouse"), ("épouse","age_epouse"),
        ]:
            col_lieu = f"Lieu origine {suffixe}"
            col_age  = f"Age {suffixe}"
            if col_lieu in row: row[col_lieu] = details.get(f"lieu_origine_{suffixe}","") or ""
            if col_age  in row: row[col_age]  = details.get(f"age_{suffixe}","") or ""

        # Personnes
        for p in personnes:
            role = p.get("role","")
            mapping = roles_map.get(role)
            if not mapping:
                continue
            col_nom, col_prenom, col_extra = mapping
            if col_nom    and col_nom    in row: row[col_nom]    = p.get("nom","") or ""
            if col_prenom and col_prenom in row: row[col_prenom] = p.get("prenom","") or ""
            if col_extra  and col_extra  in row:
                if "Sexe" in col_extra:
                    row[col_extra] = p.get("sexe","") or ""
                elif "Profession" in col_extra:
                    row[col_extra] = p.get("profession","") or ""

        lignes.append(row)

    with open(chemin, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=colonnes, delimiter=";",
                                extrasaction="ignore")
        writer.writeheader()
        writer.writerows(lignes)

    return len(lignes), chemin


# ── Visionneur d'images ───────────────────────────────────────────────────────



class DialogueActeAvecScan(QDialog):
    """Fenêtre unifiée : scan à gauche, formulaire de saisie à droite."""

    def __init__(self, db, acte: dict, dossier_base: str, parent=None):
        super().__init__(parent)
        self.db           = db
        self.acte         = acte
        self.dossier_base = dossier_base
        self.idx_courant  = 0
        self._px          = None
        self._zoom_val    = 1.0
        type_label = {"N":"Naissance","M":"Mariage","D":"Décès","V":"Divers"}.get(
            acte.get("type_acte",""), "Acte")
        self.setWindowTitle(f"🖼 {type_label} {acte.get('date_acte','')} — Scan + Saisie")
        self.setMinimumSize(1100, 650)
        self.resize(1200, 700)
        self._construire()
        self._charger()

    def _dossier(self):
        d = Path(self.dossier_base) / "images"
        d.mkdir(exist_ok=True)
        return d

    def _construire(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        splitter = QSplitter(Qt.Horizontal)

        # ── Panneau gauche : scan ─────────────────────────────────────────────
        pan_scan = QWidget()
        scan_layout = QVBoxLayout(pan_scan)
        scan_layout.setContentsMargins(6, 6, 6, 6)
        scan_layout.setSpacing(4)

        # Barre scan
        barre = QHBoxLayout()
        btn_add = QPushButton("➕"); btn_add.setFixedWidth(32)
        btn_add.setToolTip("Ajouter un scan")
        btn_add.clicked.connect(self._ajouter)
        barre.addWidget(btn_add)

        btn_del = QPushButton("🗑"); btn_del.setFixedWidth(32)
        btn_del.setToolTip("Supprimer ce scan")
        btn_del.clicked.connect(self._supprimer)
        barre.addWidget(btn_del)

        barre.addStretch()

        self.lbl_count = QLabel("")
        barre.addWidget(self.lbl_count)

        btn_prev = QPushButton("◀"); btn_prev.setFixedWidth(28)
        btn_prev.clicked.connect(self._precedente)
        barre.addWidget(btn_prev)

        btn_next = QPushButton("▶"); btn_next.setFixedWidth(28)
        btn_next.clicked.connect(self._suivante)
        barre.addWidget(btn_next)

        barre.addSpacing(8)

        btn_zm = QPushButton("−"); btn_zm.setFixedWidth(26)
        btn_zm.clicked.connect(lambda: self._zoomer(-1))
        barre.addWidget(btn_zm)

        btn_fit = QPushButton("⊡"); btn_fit.setFixedWidth(26)
        btn_fit.setToolTip("Ajuster")
        btn_fit.clicked.connect(self._zoom_fit)
        barre.addWidget(btn_fit)

        btn_zp = QPushButton("+"); btn_zp.setFixedWidth(26)
        btn_zp.clicked.connect(lambda: self._zoomer(1))
        barre.addWidget(btn_zp)

        self.lbl_zoom = QLabel("100%"); self.lbl_zoom.setFixedWidth(40)
        barre.addWidget(self.lbl_zoom)

        scan_layout.addLayout(barre)

        # Zone image
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(False)
        self.scroll.setAlignment(Qt.AlignCenter)
        self.scroll.setStyleSheet("QScrollArea { background: #444; }")
        self.lbl_img = QLabel("Aucun scan")
        self.lbl_img.setAlignment(Qt.AlignCenter)
        self.lbl_img.setStyleSheet("background: #444; color: #ccc;")
        self.lbl_img.setMinimumSize(300, 200)
        self.scroll.setWidget(self.lbl_img)
        scan_layout.addWidget(self.scroll, 1)

        # Légende
        leg = QHBoxLayout()
        leg.addWidget(QLabel("Légende :"))
        self.txt_leg = QLineEdit()
        self.txt_leg.setPlaceholderText("Description…")
        self.txt_leg.editingFinished.connect(self._sauver_legende)
        leg.addWidget(self.txt_leg)
        scan_layout.addLayout(leg)

        splitter.addWidget(pan_scan)
        splitter.setSizes([500, 700])

        # ── Panneau droit : formulaire de saisie ──────────────────────────────
        self.formulaire = DialogueActe(self.db, acte=self.acte, parent=self)
        # Intercepter Enregistrer et Annuler pour fermer aussi cette fenêtre
        self.formulaire.finished.connect(self._formulaire_termine)
        splitter.addWidget(self.formulaire)

        root.addWidget(splitter, 1)

        # Bouton fermer en bas
        btn_close = QPushButton("Fermer")
        btn_close.clicked.connect(self.accept)
        root.addWidget(btn_close)

    def _formulaire_termine(self, result):
        """Appelé quand l'utilisateur clique Enregistrer ou Annuler dans le formulaire."""
        # Fermer la fenêtre combinée avec le même code
        self.done(result)

    def _charger(self):
        self._images = self.db.images_acte(self.acte["id"])
        if self._images:
            self._afficher(min(self.idx_courant, len(self._images)-1))
        else:
            self.lbl_img.setText("Aucun scan.\nCliquez ➕ pour en ajouter.")
            self.lbl_count.setText("")
            self.txt_leg.clear()

    def _afficher(self, idx: int):
        if not self._images or idx < 0 or idx >= len(self._images):
            return
        self.idx_courant = idx
        img    = self._images[idx]
        chemin = img["chemin"]
        self.txt_leg.setText(img.get("legende","") or "")
        self.lbl_count.setText(f"{idx+1}/{len(self._images)}")

        ext = Path(chemin).suffix.lower()
        if ext in (".jpg",".jpeg",".png",".bmp",".tiff",".tif",".gif"):
            px = QPixmap(chemin)
            if not px.isNull():
                self._px       = px
                self._zoom_val = 1.0
                self._zoom_fit()
            else:
                self._px = None
                self.lbl_img.setText(f"Impossible de charger :\n{chemin}")
        elif ext == ".pdf":
            self._px = None
            self.lbl_img.setText(
                f"📄 {Path(chemin).name}\n\nDouble-cliquez pour ouvrir."
            )
            self.lbl_img.setFixedSize(380, 180)
            self.lbl_img.mouseDoubleClickEvent = (
                lambda e, c=chemin: self._ouvrir(c)
            )
        else:
            self._px = None
            self.lbl_img.setText(f"Format non supporté")

    def _zoomer(self, direction: int):
        if not self._px:
            return
        if direction > 0:
            self._zoom_val = min(self._zoom_val * 1.25, 8.0)
        else:
            self._zoom_val = max(self._zoom_val / 1.25, 0.1)
        self._appliquer_zoom()

    def _zoom_fit(self):
        if not self._px:
            return
        zone = self.scroll.viewport().size()
        fx = zone.width()  / self._px.width()
        fy = zone.height() / self._px.height()
        self._zoom_val = min(fx, fy) * 0.97
        self._appliquer_zoom()

    def _appliquer_zoom(self):
        if not self._px:
            return
        w = max(1, int(self._px.width()  * self._zoom_val))
        h = max(1, int(self._px.height() * self._zoom_val))
        scaled = self._px.scaled(w, h, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.lbl_img.setPixmap(scaled)
        self.lbl_img.resize(scaled.size())
        self.lbl_zoom.setText(f"{int(self._zoom_val * 100)}%")

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._px:
            self._zoom_fit()

    def _ajouter(self):
        fichiers, _ = QFileDialog.getOpenFileNames(
            self, "Sélectionner les images", str(Path.home()),
            "Images et PDF (*.jpg *.jpeg *.png *.pdf *.tiff *.tif *.bmp)"
        )
        if not fichiers:
            return
        import shutil
        dossier = self._dossier()
        for f in fichiers:
            src = Path(f)
            dst = dossier / src.name
            i = 1
            while dst.exists():
                dst = dossier / f"{src.stem}_{i}{src.suffix}"
                i += 1
            shutil.copy2(str(src), str(dst))
            self.db.image_ajouter(self.acte["id"], str(dst))
        self._charger()

    def _supprimer(self):
        if not self._images:
            return
        img   = self._images[self.idx_courant]
        boite = QMessageBox(self)
        boite.setWindowTitle("Supprimer")
        boite.setText(f"Retirer {Path(img['chemin']).name} ?\n(Fichier conservé sur disque.)")
        btn_oui = boite.addButton("Oui", QMessageBox.YesRole)
        boite.addButton("Annuler", QMessageBox.NoRole)
        boite.exec()
        if boite.clickedButton() is btn_oui:
            self.db.image_supprimer(img["id"])
            self.idx_courant = max(0, self.idx_courant - 1)
            self._charger()

    def _precedente(self):
        if self._images:
            self._afficher((self.idx_courant - 1) % len(self._images))

    def _suivante(self):
        if self._images:
            self._afficher((self.idx_courant + 1) % len(self._images))

    def _sauver_legende(self):
        if self._images:
            self.db.image_modifier_legende(
                self._images[self.idx_courant]["id"],
                self.txt_leg.text().strip()
            )

    def _ouvrir(self, chemin: str):
        import subprocess, sys
        if sys.platform == "darwin":
            subprocess.run(["open", chemin])
        elif sys.platform == "win32":
            import os; os.startfile(chemin)
        else:
            subprocess.run(["xdg-open", chemin])


# Alias pour compatibilité avec le code existant
DialogueImages = DialogueActeAvecScan


# ── Dialogue : export lot transcriptions ─────────────────────────────────────

class DialogueExportLot(QDialog):
    """Export de transcriptions en lot — style acte."""

    def __init__(self, db: Database, parent=None):
        super().__init__(parent)
        self.db = db
        self.setWindowTitle("Export lot — Transcriptions style acte")
        self.setMinimumWidth(480)
        self._construire()

    def _construire(self):
        from PySide6.QtWidgets import QRadioButton
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        grp = QGroupBox("Périmètre")
        form = QFormLayout(grp)
        self.cmb_source = QComboBox()
        self.cmb_source.addItem("Toutes les sources", None)
        for s in self.db.sources_lister():
            self.cmb_source.addItem(f"{s['commune']} — {s['titre']}", s["id"])
        form.addRow("Source / registre", self.cmb_source)
        self.cmb_type = QComboBox()
        self.cmb_type.addItem("Tous les types", "")
        for code, label in [("N","Naissances"),("M","Mariages"),("D","Décès"),("V","Divers")]:
            self.cmb_type.addItem(label, code)
        form.addRow("Type d'acte", self.cmb_type)
        self.spn_min = QSpinBox(); self.spn_min.setRange(0,2100)
        self.spn_min.setSpecialValueText("—"); self.spn_min.setValue(0)
        self.spn_max = QSpinBox(); self.spn_max.setRange(0,2100)
        self.spn_max.setSpecialValueText("—"); self.spn_max.setValue(0)
        annees = QWidget()
        ah = QHBoxLayout(annees); ah.setContentsMargins(0,0,0,0)
        ah.addWidget(self.spn_min); ah.addWidget(QLabel("à"))
        ah.addWidget(self.spn_max); ah.addStretch()
        form.addRow("Années", annees)
        layout.addWidget(grp)

        grp2 = QGroupBox("Format de sortie")
        f2 = QVBoxLayout(grp2)
        self.rb_unique  = QRadioButton("Un fichier TXT unique (toutes les transcriptions à la suite)")
        self.rb_unique.setChecked(True)
        self.rb_dossier = QRadioButton("Un fichier TXT par acte (dans un sous-dossier)")
        f2.addWidget(self.rb_unique)
        f2.addWidget(self.rb_dossier)
        layout.addWidget(grp2)

        info = QLabel("Les transcriptions sont générées au format Style acte.")
        info.setStyleSheet("color:#666; font-style:italic;")
        layout.addWidget(info)

        btns = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        btns.button(QDialogButtonBox.Save).setText("Choisir le dossier et exporter")
        btns.button(QDialogButtonBox.Cancel).setText("Annuler")
        btns.accepted.connect(self._exporter)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

    def _exporter(self):
        import os
        dossier = QFileDialog.getExistingDirectory(self, "Choisir le dossier de destination")
        if not dossier:
            return
        source_id = self.cmb_source.currentData()
        type_acte = self.cmb_type.currentData()
        annee_min = self.spn_min.value() or None
        annee_max = self.spn_max.value() or None
        actes = self.db.actes_rechercher(
            type_acte=type_acte, source_id=source_id,
            annee_min=annee_min, annee_max=annee_max, limite=100_000)
        if not actes:
            QMessageBox.information(self, "Export", "Aucun acte à exporter.")
            return
        actes_complets = [self.db.acte_get(a["id"]) for a in actes]
        actes_complets = [a for a in actes_complets if a]
        nb  = len(actes_complets)
        sep = "═" * 60
        if self.rb_unique.isChecked():
            src_label = self.cmb_source.currentText().replace(" — ","_").replace("/","_")
            nom = f"ActeCollect_{src_label}_{type_acte or 'tous'}.txt"
            nom = "".join(c for c in nom if c.isalnum() or c in "._- ")
            chemin = os.path.join(dossier, nom)
            lignes = [
                "ActeCollect — Export transcriptions",
                f"Source : {self.cmb_source.currentText()}",
                f"Nombre d'actes : {nb}", sep, ""
            ]
            for ac in actes_complets:
                lignes.append(generer_transcription_acte(ac))
                lignes += ["", sep, ""]
            with open(chemin, "w", encoding="utf-8") as f:
                f.write("\n".join(lignes))
            QMessageBox.information(self, "Export terminé",
                f"{nb} transcription(s) exportée(s) dans :\n{chemin}")
        else:
            sous_dossier = os.path.join(dossier, "transcriptions_ActeCollect")
            os.makedirs(sous_dossier, exist_ok=True)
            for ac in actes_complets:
                type_l = {"N":"naissance","M":"mariage","D":"deces","V":"divers"}.get(
                    ac.get("type_acte",""), "acte")
                date_l = (ac.get("date_acte","") or str(ac.get("annee",""))).replace("/","-")
                nom_p  = ac.get("nom","") or ""
                nom_f  = "".join(c for c in f"{type_l}_{date_l}_{nom_p}.txt"
                                 if c.isalnum() or c in "._- ")
                with open(os.path.join(sous_dossier, nom_f), "w", encoding="utf-8") as f:
                    f.write(generer_transcription_acte(ac))
            QMessageBox.information(self, "Export terminé",
                f"{nb} fichier(s) créé(s) dans :\n{sous_dossier}")
        self.accept()



# ── Dialogue : tri du tableau ─────────────────────────────────────────────────

class DialogueTri(QDialog):
    """Configuration du tri multi-niveaux du tableau des actes."""

    COLONNES = ["Date", "Année", "Commune", "Nom", "Prénom", "Type", "Folio"]

    def __init__(self, tri_actuel: list, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Tri du tableau")
        self.setMinimumWidth(420)
        self.tri_resultat = tri_actuel[:]
        self._construire()
        self._charger(tri_actuel)

    def _construire(self):
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Définir jusqu'à 3 niveaux de tri :"))

        self.niveaux = []
        for i in range(3):
            row = QHBoxLayout()
            row.addWidget(QLabel(f"Niveau {i+1} :"))
            cmb = QComboBox()
            cmb.addItem("— Aucun —", None)
            for col in self.COLONNES:
                cmb.addItem(col, col)
            cmb_ordre = QComboBox()
            cmb_ordre.addItem("↑ Croissant", "asc")
            cmb_ordre.addItem("↓ Décroissant", "desc")
            row.addWidget(cmb)
            row.addWidget(cmb_ordre)
            layout.addLayout(row)
            self.niveaux.append((cmb, cmb_ordre))

        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(self._valider)
        btns.rejected.connect(self.reject)
        btns.button(QDialogButtonBox.Ok).setText("Appliquer")
        btns.button(QDialogButtonBox.Cancel).setText("Annuler")
        layout.addWidget(btns)

    def _charger(self, tri):
        for i, (cmb, cmb_ordre) in enumerate(self.niveaux):
            if i < len(tri):
                col, ordre = tri[i]
                idx = cmb.findData(col)
                if idx >= 0: cmb.setCurrentIndex(idx)
                cmb_ordre.setCurrentIndex(0 if ordre == "asc" else 1)

    def _valider(self):
        self.tri_resultat = []
        for cmb, cmb_ordre in self.niveaux:
            col = cmb.currentData()
            if col:
                self.tri_resultat.append((col, cmb_ordre.currentData()))
        self.accept()


# ── Dialogue : gestion des prénoms personnalisés ──────────────────────────────

class DialogueGestionPrenoms(QDialog):
    """Liste complète des prénoms (base intégrée + personnalisés),
    avec recherche, ajout et modification."""

    def __init__(self, db: Database, parent=None):
        super().__init__(parent)
        self.db = db
        self.setWindowTitle("Prénoms — Base intégrée + personnalisés")
        self.setMinimumSize(520, 560)
        self._construire()
        self._charger()

    def _construire(self):
        from prenoms_fr import PRENOMS_M, PRENOMS_F
        layout = QVBoxLayout(self)

        layout.addWidget(QLabel(
            "Liste de tous les prénoms connus. Les prénoms personnalisés "
            "(modifiables/supprimables) sont marqués ✎ ; ceux de la base "
            "intégrée sont en lecture seule mais vous pouvez les surcharger."
        ))

        # ── Recherche ────────────────────────────────────────────────────────
        row_rech = QHBoxLayout()
        row_rech.addWidget(QLabel("Rechercher :"))
        self.txt_recherche = QLineEdit()
        self.txt_recherche.setPlaceholderText("Filtrer par prénom…")
        self.txt_recherche.textChanged.connect(self._charger)
        row_rech.addWidget(self.txt_recherche)
        layout.addLayout(row_rech)

        # ── Ajout / modification ────────────────────────────────────────────
        row = QHBoxLayout()
        self.txt_prenom = QLineEdit()
        self.txt_prenom.setPlaceholderText("Prénom à ajouter ou corriger…")
        self.cmb_sexe = QComboBox()
        self.cmb_sexe.addItems(["M", "F"])
        btn_add = QPushButton("➕ Ajouter / Corriger")
        btn_add.setToolTip(
            "Ajoute le prénom à vos personnalisés, ou corrige son sexe\n"
            "s'il existe déjà dans la base intégrée."
        )
        btn_add.clicked.connect(self._ajouter)
        row.addWidget(self.txt_prenom)
        row.addWidget(self.cmb_sexe)
        row.addWidget(btn_add)
        layout.addLayout(row)

        # ── Liste complète ───────────────────────────────────────────────────
        self.tableau = QTableWidget(0, 3)
        self.tableau.setHorizontalHeaderLabels(["Prénom", "Sexe", "Origine"])
        self.tableau.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.tableau.setColumnWidth(1, 50)
        self.tableau.setColumnWidth(2, 110)
        self.tableau.setSelectionBehavior(QTableWidget.SelectRows)
        self.tableau.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tableau.doubleClicked.connect(self._charger_selection)
        layout.addWidget(self.tableau)

        self.lbl_compteur = QLabel("")
        self.lbl_compteur.setStyleSheet("color:#666; font-size:11px;")
        layout.addWidget(self.lbl_compteur)

        btn_del = QPushButton("🗑 Supprimer le prénom personnalisé sélectionné")
        btn_del.clicked.connect(self._supprimer)
        layout.addWidget(btn_del)

        btn_fermer = QPushButton("Fermer")
        btn_fermer.clicked.connect(self.accept)
        layout.addWidget(btn_fermer)

    def _charger(self):
        from prenoms_fr import PRENOMS_M, PRENOMS_F
        filtre = self.txt_recherche.text().strip().upper()

        # Prénoms personnalisés (priorité d'affichage)
        perso = {p["prenom"]: p["sexe"] for p in self.db.prenoms_personnalises_lister()}

        # Fusionner : base intégrée + personnalisés (personnalisés écrasent)
        tous = {}
        for p in PRENOMS_M:
            tous[p] = ("M", "Base intégrée")
        for p in PRENOMS_F:
            tous[p] = ("F", "Base intégrée")
        for p, sexe in perso.items():
            tous[p] = (sexe, "✎ Personnalisé")

        # Filtrer (comparaison sur la clé brute, insensible accents)
        if filtre:
            items = [(p, s, o) for p, (s, o) in tous.items() if filtre in p]
        else:
            items = [(p, s, o) for p, (s, o) in tous.items()]

        items.sort(key=lambda x: x[0])

        self.tableau.setRowCount(len(items))
        for i, (prenom, sexe, origine) in enumerate(items):
            self.tableau.setItem(i, 0, QTableWidgetItem(afficher_prenom(prenom)))
            self.tableau.setItem(i, 1, QTableWidgetItem(sexe))
            item_origine = QTableWidgetItem(origine)
            if origine.startswith("✎"):
                item_origine.setForeground(QColor("#2c7be5"))
            self.tableau.setItem(i, 2, item_origine)

        self.lbl_compteur.setText(
            f"{len(items)} prénom(s) affiché(s) — "
            f"{len(PRENOMS_M)+len(PRENOMS_F)} dans la base intégrée, "
            f"{len(perso)} personnalisé(s)"
        )

    def _charger_selection(self):
        row = self.tableau.currentRow()
        if row < 0:
            return
        self.txt_prenom.setText(self.tableau.item(row, 0).text())
        self.cmb_sexe.setCurrentText(self.tableau.item(row, 1).text())

    def _ajouter(self):
        prenom = self.txt_prenom.text().strip()
        if not prenom:
            return
        self.db.prenom_personnalise_ajouter(prenom, self.cmb_sexe.currentText())
        self.txt_prenom.clear()
        self._charger()

    def _supprimer(self):
        row = self.tableau.currentRow()
        if row < 0:
            return
        origine = self.tableau.item(row, 2).text()
        prenom  = self.tableau.item(row, 0).text()
        if not origine.startswith("✎"):
            QMessageBox.information(
                self, "Suppression impossible",
                "Ce prénom fait partie de la base intégrée et ne peut pas "
                "être supprimé. Vous pouvez en revanche corriger son sexe "
                "en l'ajoutant ci-dessus (il deviendra personnalisé)."
            )
            return
        self.db.prenom_personnalise_supprimer(prenom)
        self._charger()

class FenetrePrincipale(QMainWindow):

    def __init__(self, db: Database):
        super().__init__()
        self.db = db
        self.setWindowTitle("ActeCollect")
        self.setMinimumSize(QSize(1000, 650))
        self._tri_actuel = [("Date", "asc"), ("Nom", "asc")]  # tri par défaut
        self._construire()
        self._charger_actes()
        self._maj_stats()

    def _construire(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setSpacing(0)
        root.setContentsMargins(0, 0, 0, 0)

        # ── Barre de menus ───────────────────────────────────────────────────
        menubar = self.menuBar()

        # Menu Fichier
        m_fichier = menubar.addMenu("Fichier")
        a_source = m_fichier.addAction("📋 Gérer les sources")
        a_source.triggered.connect(self._gerer_sources)
        m_fichier.addSeparator()
        a_csv = m_fichier.addAction("📤 Exporter CSV (Geneanet)")
        a_csv.triggered.connect(self._exporter)
        a_lot = m_fichier.addAction("📑 Export lot (transcriptions)")
        a_lot.triggered.connect(self._exporter_lot)
        m_fichier.addSeparator()
        a_quit = m_fichier.addAction("Quitter")
        a_quit.triggered.connect(self.close)

        # Menu Actes
        m_actes = menubar.addMenu("Actes")
        a_nouvel = m_actes.addAction("＋ Nouvel acte")
        a_nouvel.setShortcut("Ctrl+N")
        a_nouvel.triggered.connect(self._nouvel_acte)
        m_actes.addSeparator()
        a_images = m_actes.addAction("🖼 Images")
        a_images.triggered.connect(self._gerer_images)
        a_transcrire = m_actes.addAction("📄 Transcrire")
        a_transcrire.triggered.connect(self._transcrire_acte)
        m_actes.addSeparator()
        a_suppr = m_actes.addAction("🗑 Supprimer l'acte")
        a_suppr.triggered.connect(self._supprimer_acte)

        # Menu Outils
        m_outils = menubar.addMenu("Outils")
        a_norm = m_outils.addAction("🔤 Normaliser les noms")
        a_norm.triggered.connect(self._normaliser_noms)
        m_outils.addSeparator()
        a_tri = m_outils.addAction("↕ Tri du tableau…")
        a_tri.triggered.connect(self._configurer_tri)
        m_outils.addSeparator()
        a_prenoms = m_outils.addAction("👤 Prénoms personnalisés…")
        a_prenoms.triggered.connect(self._gerer_prenoms)
        m_outils.addSeparator()
        a_apropos = m_outils.addAction("À propos d'ActeCollect")
        a_apropos.triggered.connect(self._a_propos)

        # ── Barre de recherche (épurée) ──────────────────────────────────────
        barre = QWidget()
        barre.setStyleSheet("background:#f0f0f0; border-bottom:1px solid #ddd;")
        barre_layout = QHBoxLayout(barre)
        barre_layout.setContentsMargins(12, 8, 12, 8)
        barre_layout.setSpacing(8)

        barre_layout.addWidget(QLabel("Nom :"))
        self.txt_nom = QLineEdit(); self.txt_nom.setPlaceholderText("Rechercher un nom…")
        self.txt_nom.setMinimumWidth(160)
        self.txt_nom.returnPressed.connect(self._charger_actes)
        barre_layout.addWidget(self.txt_nom)

        barre_layout.addWidget(QLabel("Prénom :"))
        self.txt_prenom = QLineEdit()
        self.txt_prenom.setMinimumWidth(120)
        self.txt_prenom.returnPressed.connect(self._charger_actes)
        barre_layout.addWidget(self.txt_prenom)

        barre_layout.addWidget(QLabel("Type :"))
        self.cmb_type = QComboBox()
        for code, label in TYPES.items():
            self.cmb_type.addItem(label, code)
        self.cmb_type.currentIndexChanged.connect(self._charger_actes)
        barre_layout.addWidget(self.cmb_type)

        barre_layout.addWidget(QLabel("De :"))
        self.spn_min = QSpinBox(); self.spn_min.setRange(0, 2100)
        self.spn_min.setSpecialValueText("—"); self.spn_min.setValue(0)
        self.spn_min.setFixedWidth(70)
        barre_layout.addWidget(self.spn_min)

        barre_layout.addWidget(QLabel("à :"))
        self.spn_max = QSpinBox(); self.spn_max.setRange(0, 2100)
        self.spn_max.setSpecialValueText("—"); self.spn_max.setValue(0)
        self.spn_max.setFixedWidth(70)
        barre_layout.addWidget(self.spn_max)

        from PySide6.QtWidgets import QCheckBox
        self.chk_phonetique = QCheckBox("🔊 Phonétique")
        self.chk_phonetique.setToolTip(
            "Recherche par sons similaires et orthographes proches\n"
            "Ex: DUPONT trouve aussi DUPOND, MARTIN trouve MARTEN"
        )
        barre_layout.addWidget(self.chk_phonetique)

        btn_chercher = QPushButton("🔍 Rechercher")
        btn_chercher.clicked.connect(self._charger_actes)
        barre_layout.addWidget(btn_chercher)

        btn_reset = QPushButton("✕ Effacer")
        btn_reset.clicked.connect(self._reset_recherche)
        barre_layout.addWidget(btn_reset)

        barre_layout.addStretch()

        btn_nouvel = QPushButton("＋ Nouvel acte")
        btn_nouvel.setStyleSheet(
            "background:#2c7be5;color:white;font-weight:bold;"
            "padding:4px 12px;border-radius:4px;"
        )
        btn_nouvel.clicked.connect(self._nouvel_acte)
        barre_layout.addWidget(btn_nouvel)

        root.addWidget(barre)

        # ── Tableau des actes ────────────────────────────────────────────────
        self.tableau = QTableWidget()
        self.tableau.setColumnCount(8)
        self.tableau.setColumnCount(9)
        self.tableau.setHorizontalHeaderLabels([
            "Type", "Date", "Année", "Commune",
            "Nom", "Prénom", "Rôle", "Folio", "Source"
        ])
        self.tableau.setSelectionBehavior(QTableWidget.SelectRows)
        self.tableau.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tableau.setAlternatingRowColors(True)
        self.tableau.verticalHeader().setVisible(False)

        # Colonnes redimensionnables à la souris
        hdr = self.tableau.horizontalHeader()
        hdr.setSectionResizeMode(QHeaderView.Interactive)
        hdr.setStretchLastSection(True)  # Source prend le reste

        self.tableau.doubleClicked.connect(self._modifier_acte)
        self.tableau.setContextMenuPolicy(Qt.ActionsContextMenu)

        # Tailles initiales des colonnes
        for col, w in [(0, 80), (1, 95), (2, 52), (3, 120),
                       (4, 130), (5, 110), (6, 90), (7, 55)]:
            self.tableau.setColumnWidth(col, w)

        # Raccourci clavier Suppr pour supprimer l'acte sélectionné
        action_suppr = QAction("Supprimer", self.tableau)
        action_suppr.setShortcut("Delete")
        action_suppr.triggered.connect(self._supprimer_acte)
        self.tableau.addAction(action_suppr)

        root.addWidget(self.tableau)

        # ── Barre de statut ──────────────────────────────────────────────────
        self.status = QStatusBar()
        self.setStatusBar(self.status)

    # ── Actions ──────────────────────────────────────────────────────────────

    def _charger_actes(self):
        nom    = self.txt_nom.text().strip()
        prenom = self.txt_prenom.text().strip()
        type_a = self.cmb_type.currentData()
        a_min  = self.spn_min.value() or None
        a_max  = self.spn_max.value() or None

        phonetique = self.chk_phonetique.isChecked()
        if phonetique and nom:
            actes = self.db.actes_rechercher_phonetique(
                nom=nom, prenom=prenom, type_acte=type_a,
                annee_min=a_min, annee_max=a_max
            )
        else:
            actes = self.db.actes_rechercher(
                nom=nom, prenom=prenom, type_acte=type_a,
                annee_min=a_min, annee_max=a_max
            )

        # Rôles "principaux" par type d'acte — définit ce qui s'affiche dans le tableau
        ROLES_PRINCIPAUX = {
            "N": ["enfant"],
            "M": ["époux", "épouse"],
            "D": ["défunt·e"],
            "V": ["intervenant 1"],
        }

        # Une ligne par acte avec la personne principale
        lignes = []
        for a in actes:
            acte_id   = a["id"]
            type_acte = a.get("type_acte", "")
            personnes = self.db.acte_personnes(acte_id)

            roles_cibles = ROLES_PRINCIPAUX.get(type_acte, [])

            if personnes:
                # Extraire les personnes principales selon le type
                principals = [p for p in personnes if p["role"] in roles_cibles]
                if not principals:
                    principals = [personnes[0]]  # fallback : première personne

                if type_acte == "M":
                    # Mariage : époux et épouse sur une seule ligne
                    epoux  = next((p for p in personnes if p["role"] == "époux"),  None)
                    epouse = next((p for p in personnes if p["role"] == "épouse"), None)
                    nom    = " / ".join(filter(None, [
                        f"{epoux['nom']} {epoux['prenom']}"  if epoux  else "",
                        f"{epouse['nom']} {epouse['prenom']}" if epouse else "",
                    ]))
                    lignes.append({**a, "_acte_id": acte_id,
                                   "nom": nom, "prenom": "", "role": "époux / épouse"})
                else:
                    p = principals[0]
                    lignes.append({**a, **p, "_acte_id": acte_id})
            else:
                lignes.append({**a, "_acte_id": acte_id,
                               "nom": "", "prenom": "", "role": ""})

        self.tableau.setRowCount(len(lignes))
        self._actes_data = actes

        for i, l in enumerate(lignes):
            type_code = l.get("type_acte", "")
            couleur   = QColor(COULEURS.get(type_code, "#ffffff"))

            valeurs = [
                TYPES.get(type_code, type_code),
                l.get("date_acte", ""),
                str(l.get("annee", "") or ""),
                l.get("commune", ""),
                l.get("nom", ""),
                l.get("prenom", ""),
                l.get("role", ""),
                l.get("folio", ""),
                l.get("source_titre", ""),
            ]
            # Résultat phonétique : teinte légèrement différente
            nom_trouve = l.get("_nom_trouve", "")
            for j, val in enumerate(valeurs):
                item = QTableWidgetItem(val or "")
                item.setData(Qt.UserRole, l["_acte_id"])
                item.setBackground(couleur)
                if nom_trouve and j == 4:  # colonne Nom
                    item.setToolTip(f"Trouvé via variante : {nom_trouve}")
                    item.setForeground(QColor("#7b4f00"))
                self.tableau.setItem(i, j, item)

        # Appliquer le tri
        COL_MAP = {
            "Date": "date_acte", "Année": "annee", "Commune": "commune",
            "Nom": "nom", "Prénom": "prenom", "Type": "type_acte", "Folio": "folio"
        }
        for col, ordre in reversed(self._tri_actuel):
            key = COL_MAP.get(col, "date_acte")
            lignes.sort(key=lambda x: (x.get(key) or ""), reverse=(ordre == "desc"))

        self.status.showMessage(f"{len(actes)} acte(s) trouvé(s)")

    def _reset_recherche(self):
        self.txt_nom.clear()
        self.txt_prenom.clear()
        self.cmb_type.setCurrentIndex(0)
        self.spn_min.setValue(0)
        self.spn_max.setValue(0)
        self._charger_actes()

    def _nouvel_acte(self):
        sources = self.db.sources_lister()
        if not sources:
            QMessageBox.information(
                self, "Aucune source",
                "Veuillez d'abord créer au moins un lieu et une source\n"
                "avant de saisir des actes.\n\n"
                "(Fonctionnalité de gestion des sources à venir)"
            )
            return
        dlg = DialogueActe(self.db, parent=self)
        if dlg.exec():
            self._charger_actes()
            self._maj_stats()

    def _normaliser_noms(self):
        """Reformate tous les noms/prénoms existants en base et recalcule le Soundex."""
        boite = QMessageBox(self)
        boite.setWindowTitle("Normaliser les noms")
        boite.setText(
            "Cette opération va convertir :\n"
            "• Tous les NOM en MAJUSCULES (avec accents)\n"
            "• Tous les Prénoms en Capitalisé (Jean-Marie, Anne Marie…)\n\n"
            "Continuer ?"
        )
        btn_oui = boite.addButton("Oui", QMessageBox.YesRole)
        boite.addButton("Non", QMessageBox.NoRole)
        boite.exec()
        if boite.clickedButton() is not btn_oui:
            return

        personnes = self.db._rows("SELECT id, nom, prenom FROM personnes")
        nb = 0
        for p in personnes:
            nom_new    = formater_nom(p["nom"] or "")
            prenom_new = formater_prenom(p["prenom"] or "")
            if nom_new != p["nom"] or prenom_new != p["prenom"]:
                self.db._exec(
                    "UPDATE personnes SET nom=?, prenom=? WHERE id=?",
                    (nom_new, prenom_new, p["id"])
                )
                nb += 1
        self.db.connecter().commit()
        # Recalculer le Soundex de toutes les personnes
        self.db.calculer_soundex_tous()
        self._charger_actes()
        QMessageBox.information(
            self, "Normalisation terminée",
            f"{nb} personne(s) mise(s) à jour sur {len(personnes)}.\n"
            "Index phonétique recalculé."
        )

    def _exporter_lot(self):
        dlg = DialogueExportLot(self.db, parent=self)
        dlg.exec()

    def _exporter_lot(self):
        dlg = DialogueExportLot(self.db, parent=self)
        dlg.exec()

    def _exporter(self):
        dlg = DialogueExport(self.db, parent=self)
        dlg.exec()

    def _gerer_prenoms(self):
        dlg = DialogueGestionPrenoms(self.db, parent=self)
        dlg.exec()

    def _configurer_tri(self):
        dlg = DialogueTri(self._tri_actuel, parent=self)
        if dlg.exec():
            self._tri_actuel = dlg.tri_resultat
            self._charger_actes()

    def _a_propos(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("À propos d'ActeCollect")
        dlg.setMinimumWidth(380)
        layout = QVBoxLayout(dlg)
        layout.setSpacing(12)

        # Logo
        logo_path = Path(self.db.chemin).parent / "logo_actescollect.jpg"
        if not logo_path.exists():
            logo_path = Path(__file__).parent / "logo_actescollect.jpg"
        if logo_path.exists():
            lbl_logo = QLabel()
            px = QPixmap(str(logo_path)).scaled(
                200, 80, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            lbl_logo.setPixmap(px)
            lbl_logo.setAlignment(Qt.AlignCenter)
            layout.addWidget(lbl_logo)

        lbl = QLabel(
            "<b style='font-size:14px'>ActeCollect</b> &nbsp; v0.3<br><br>"
            "Logiciel libre de dépouillement d'actes d'état civil.<br>"
            "Fonctionne sur macOS, Windows et Linux.<br><br>"
            "Développé en Python / PySide6<br>"
            "Licence : GNU GPL v3<br><br>"
            "<a href='https://github.com/Piergeek/ActeCollect'>"
            "github.com/Piergeek/ActeCollect</a>"
        )
        lbl.setOpenExternalLinks(True)
        lbl.setAlignment(Qt.AlignCenter)
        layout.addWidget(lbl)

        btn = QPushButton("Fermer")
        btn.clicked.connect(dlg.accept)
        layout.addWidget(btn)
        dlg.exec()

    def _gerer_sources(self):
        dlg = DialogueGestionSources(self.db, parent=self)
        dlg.exec()
        # Rafraîchir la liste en cas de modification
        self._charger_actes()

    def _gerer_images(self):
        row = self.tableau.currentRow()
        if row < 0:
            QMessageBox.information(self, "Sélection",
                "Sélectionnez un acte pour gérer ses images.")
            return
        acte_id = self.tableau.item(row, 0).data(Qt.UserRole)
        if not acte_id:
            return
        acte = self.db.acte_get(acte_id)
        if acte:
            dossier = str(Path(self.db.chemin).parent)
            dlg = DialogueImages(self.db, acte, dossier, parent=self)
            dlg.exec()
            self._charger_actes()

    def _transcrire_acte(self):
        """Génère la transcription de l'acte sélectionné dans le tableau."""
        row = self.tableau.currentRow()
        if row < 0:
            QMessageBox.information(self, "Sélection",
                "Sélectionnez un acte à transcrire.")
            return
        acte_id = self.tableau.item(row, 0).data(Qt.UserRole)
        if not acte_id:
            return
        acte = self.db.acte_get(acte_id)
        if not acte:
            return
        texte = generer_transcription(acte)
        dlg = DialogueTranscription(texte, acte, self.db, parent=self)
        dlg.exec()

    def _supprimer_acte(self):
        row = self.tableau.currentRow()
        if row < 0:
            QMessageBox.information(self, "Sélection", "Sélectionnez un acte à supprimer.")
            return
        acte_id = self.tableau.item(row, 0).data(Qt.UserRole)
        if not acte_id:
            return
        acte = self.db.acte_get(acte_id)
        if not acte:
            return

        # Résumé de l'acte pour la confirmation
        type_label = TYPES.get(acte["type_acte"], acte["type_acte"])
        personnes  = ", ".join(
            f"{p['nom']} {p['prenom']}" for p in acte.get("personnes", [])[:3]
        )
        boite = QMessageBox(self)
        boite.setWindowTitle("Supprimer l'acte")
        msg = (
            "Supprimer cet acte définitivement ?\n\n"
            f"Type : {type_label}\n"
            f"Date : {acte.get('date_acte', '—')}\n"
            f"Commune : {acte.get('commune', '—')}\n"
            f"Personnes : {personnes or '—'}\n\n"
            "Cette action est irréversible."
        )
        boite.setText(msg)
        btn_oui = boite.addButton("Oui, supprimer", QMessageBox.YesRole)
        boite.addButton("Annuler", QMessageBox.NoRole)
        boite.exec()
        if boite.clickedButton() is not btn_oui:
            return

        self.db.acte_supprimer(acte_id)
        self._charger_actes()
        self._maj_stats()
        self.status.showMessage("Acte supprimé.")

    def _modifier_acte(self):
        row = self.tableau.currentRow()
        if row < 0:
            return
        acte_id = self.tableau.item(row, 0).data(Qt.UserRole)
        if not acte_id:
            return
        acte = self.db.acte_get(acte_id)
        if acte:
            dlg = DialogueActe(self.db, acte=acte, parent=self, mode_lecture=True)
            result = dlg.exec()
            if result == 2:
                # L'utilisateur a cliqué "Images" — ouvrir la fenêtre unifiée
                db, acte_maj, dossier = dlg._ouvrir_images_apres
                acte_maj = self.db.acte_get(acte_maj["id"])
                dlg2 = DialogueImages(db, acte_maj, dossier, parent=self)
                dlg2.exec()
                self._charger_actes()
                self._maj_stats()
            elif result:
                self._charger_actes()
                self._maj_stats()

    def _maj_stats(self):
        stats = self.db.statistiques()
        self.setWindowTitle(
            f"ActeCollect  —  "
            f"{stats['nb_actes']} actes · {stats['nb_personnes']} personnes"
        )


# ── Lancement ────────────────────────────────────────────────────────────────

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("ActeCollect")
    app.setApplicationVersion("0.3")
    app.setStyle("Fusion")

    # Logo / icône application
    logo_path = Path(__file__).parent / "logo_actescollect.jpg"
    if logo_path.exists():
        app.setWindowIcon(QIcon(str(logo_path)))

    font = QFont("Arial", 12)
    app.setFont(font)

    db = Database(str(DB_CHEMIN))
    db.initialiser()

    # Données de démonstration si la base est vide
    if db.statistiques()["nb_actes"] == 0:
        _inserer_demo(db)

    fenetre = FenetrePrincipale(db)
    fenetre.show()
    sys.exit(app.exec())


def _inserer_demo(db: Database):
    """Quelques actes d'exemple pour démarrer."""
    lieu_id = db.lieu_creer("Berre-l'Étang", "Bouches-du-Rhône", "13014")
    src_id  = db.source_creer(lieu_id, "Registre NMD 1820–1870", "NMD",
                               1820, 1870, "5 MI 13014")

    donnees = [
        ("N", "1835-03-12", 1835, "12", "23",
         [("Maraval", "Jean", "M", "enfant", ""),
          ("Maraval", "Pierre", "M", "père", "38"),
          ("Escudier", "Marie", "F", "mère", "32")]),
        ("M", "1858-06-04", 1858, "28", "7",
         [("Maraval", "Jean", "M", "époux", "23"),
          ("Dupont", "Anne", "F", "épouse", "21")]),
        ("D", "1901-11-15", 1901, "67", "44",
         [("Maraval", "Jean", "M", "défunt·e", "66")]),
    ]
    for type_a, date, annee, folio, num, personnes in donnees:
        a_id = db.acte_creer(src_id, lieu_id, type_a, date, annee=annee,
                              folio=folio, numero_acte=num)
        for nom, prenom, sexe, role, age in personnes:
            p_id = db.personne_get_ou_creer(nom, prenom, sexe)
            db.acte_ajouter_personne(a_id, p_id, role, age_declare=age)


if __name__ == "__main__":
    main()
