"""
prenoms_fr.py
Base de prénoms français avec sexe associé, pour ActeCollect.
Compilée à partir des prénoms les plus courants en France (XIXe-XXIe s.)
Licence : domaine public / données ouvertes
"""

# Prénoms strictement masculins (les plus courants, incluant variantes anciennes)
PRENOMS_M = {
    "AARON","ABEL","ADOLPHE","ADRIEN","ALAIN","ALBAN","ALBERT","ALEXANDRE","ALEXIS",
    "ALFRED","ALPHONSE","AMAND","AMBROISE","ANATOLE","ANDRE","ANGE","ANSELME","ANTOINE",
    "ANTONIN","ARISTIDE","ARMAND","ARNAUD","ARSENE","ARTHUR","AUGUSTE","AUGUSTIN","AUREL",
    "AURELIEN","AUGUSTE","AYMERIC","BALTHAZAR","BAPTISTE","BARNABE","BARTHELEMY","BASILE",
    "BENEDICT","BENJAMIN","BENOIT","BERNARD","BERTRAND","BLAISE","BORIS","BRICE","BRUNO",
    "CALIXTE","CASIMIR","CEDRIC","CELESTIN","CESAR","CHARLES","CHRISTIAN","CHRISTOPHE",
    "CLAUDE","CLEMENT","CLOVIS","COLIN","CONSTANT","CONSTANTIN","CORENTIN","CYPRIEN",
    "CYRIL","CYRILLE","DAMIEN","DANIEL","DAVID","DENIS","DESIRE","DIDIER","DIEUDONNE",
    "DONATIEN","EDGAR","EDMOND","EDOUARD","ELIE","ELOI","EMERIC","EMILE",
    "EMMANUEL","ERIC","ERNEST","ETIENNE","EUGENE","EVARISTE","FABIEN","FABRICE","FELICIEN",
    "FELIX","FERDINAND","FIRMIN","FLORENT","FLORENTIN","FLORIAN","FRANCIS","FRANCOIS",
    "FREDERIC","GABRIEL","GASTON","GAUTHIER","GEDEON","GEOFFROY","GEORGES","GERALD",
    "GERARD","GERMAIN","GILBERT","GILLES","GODEFROY","GONTRAN","GREGOIRE","GUILLAUME",
    "GUSTAVE","GUY","HECTOR","HENRI","HERVE","HILAIRE","HIPPOLYTE","HONORE","HUBERT",
    "HUGO","HUGUES","HUMBERT","IGNACE","ISAAC","ISIDORE","IVAN","JACQUES","JEAN",
    "JEROME","JOACHIM","JOEL","JONAS","JORDAN","JOSEPH","JOSSE","JOACHIM","JULES",
    "JULIEN","JUSTIN","LANDRY","LAURENT","LAZARE","LEANDRE","LEON","LEONARD","LEOPOLD",
    "LIONEL","LOIC","LOUIS","LUC","LUCAS","LUCIEN","LUDOVIC","MAGLOIRE","MARC","MARCEL",
    "MARCELIN","MARIUS","MARTIAL","MARTIN","MATHIAS","MATHIEU","MATTHIEU","MAURICE",
    "MAXENCE","MAXIME","MAXIMILIEN","MICHEL","NARCISSE","NATHAN","NATHANAEL","NESTOR",
    "NICOLAS","NOE","NOEL","NORBERT","OCTAVE","OLIVIER","ONESIME","OSCAR","OTHON",
    "PASCAL","PATRICE","PAUL","PHILBERT","PHILEMON","PHILIPPE","PIERRE","PROSPER",
    "RAPHAEL","RAYMOND","REGIS","REMI","REMY","RENAUD","RENE","RICHARD","ROBERT",
    "ROCH","RODOLPHE","ROGER","ROLAND","ROMAIN","ROMUALD","SAMUEL","SEBASTIEN",
    "SEVERIN","SIDOINE","SIGISMOND","SILVAIN","SIMEON","SIMON","STANISLAS","STEPHANE",
    "SYLVAIN","SYLVESTRE","TANGUY","THADDEE","THEO","THEODORE","THEOPHILE","THIBAUD",
    "THIBAULT","THIERRY","THOMAS","TIMOTHEE","TITUS","TOUSSAINT","TRISTAN","ULYSSE",
    "URBAIN","VALENTIN","VALERE","VALERIAN","VICTOR","VICTORIEN","VINCENT","VIRGILE",
    "VIVIEN","WILFRID","WILLIAM","XAVIER","YANN","YOANN","YVES","ZACHARIE","ZENON",
}

# Prénoms strictement féminins
PRENOMS_F = {
    "ADELAIDE","ADELE","ADELINE","ADRIENNE","AGATHE","AGNES","AIMEE","ALBERTINE",
    "ALEXANDRA","ALEXANDRINE","ALICE","ALICIA","ALINE","ALIX","AMANDINE","AMELIE",
    "ANAIS","ANASTASIE","ANGELE","ANGELIQUE","ANGELINE","ANNA","ANNE","ANNETTE",
    "ANNICK","ANTOINETTE","APOLLINE","ARLETTE","ARMANDE","ARMELLE","AUDREY","AUGUSTINE",
    "AURELIE","AURORE","BARBARA","BEATRICE","BENEDICTE","BERENICE","BERNADETTE",
    "BERTHE","BLANCHE","BRIGITTE","CAROLE","CAROLINE","CATHERINE","CECILE",
    "CELESTINE","CELINE","CHANTAL","CHARLOTTE","CHRISTIANE","CHRISTELLE","CHRISTIANE",
    "CHRISTINE","CLAIRE","CLARISSE","CLAUDINE","CLAUDETTE","CLEMENCE","CLOTILDE",
    "COLETTE","COLOMBE","CONSTANCE","CORALIE","CORINNE","DANIELLE","DELPHINE","DENISE",
    "DIANE","DOROTHEE","EDITH","EDMEE","ELEONORE","ELIANE","ELISABETH",
    "ELISE","ELODIE","ELOISE","EMILIE","EMMA","EMMANUELLE","ESTELLE","ETIENNETTE",
    "EUGENIE","EULALIE","EUPHRASIE","EVE","EVELYNE","FABIENNE","FANNY","FELICIE",
    "FELICITE","FERNANDE","FLORE","FLORENCE","FLORENTINE","FLORIANE","FRANCINE",
    "FRANCOISE","FRIDA","GABRIELLE","GAELLE","GENEVIEVE","GEORGETTE","GERALDINE",
    "GERMAINE","GERTRUDE","GHISLAINE","GILBERTE","GINETTE","GISELE","GUILLEMETTE",
    "HELENE","HENRIETTE","HERMINE","HONORINE","HORTENSE","HUGUETTE","IRENE","IRMA",
    "ISABEAU","ISABELLE","ISALINE","JACQUELINE","JEANNE","JEANNETTE","JEANNINE",
    "JOCELYNE","JOSEPHINE","JOSETTE","JOSIANE","JULIE","JULIENNE","JULIETTE",
    "JUSTINE","KARINE","LAURE","LAURENCE","LAURENTINE","LAURETTE","LEA","LEONIE",
    "LEONTINE","LILIANE","LISE","LOUISE","LOUISETTE","LUCETTE","LUCIE","LUCIENNE",
    "LUDIVINE","LUDOVINE","LUCILE","MADELEINE","MAGALI","MAGUELONE","MANON",
    "MARCELLE","MARCELINE","MARGUERITE","MARIANNE","MARIE","MARIETTE","MARION",
    "MARTHE","MARTINE","MATHILDE","MAUD","MAURICETTE","MAXIMILIENNE","MELANIE",
    "MICHELE","MICHELINE","MIREILLE","MONIQUE","MORGANE","MURIEL","MYRIAM","NADIA",
    "NADINE","NATHALIE","NICOLE","NINON","NOELLE","NOEMIE","ODETTE","ODILE",
    "OLIVE","OLYMPE","PASCALE","PAULE","PAULETTE","PAULINE","PERRINE","PERPETUE",
    "PHILIPPINE","PRISCILLE","RACHEL","RAYMONDE","RENEE","REGINE","ROBERTE",
    "ROMAINE","ROSALIE","ROSE","ROSINE","SABINE","SANDRA","SANDRINE","SARAH",
    "SEGOLENE","SEVERINE","SIDONIE","SIMONE","SOLANGE","SOLENE","SOPHIE","STELLA",
    "STEPHANIE","SUZANNE","SUZON","SYLVIANE","SYLVIE","TERESE","THERESE","ULRIQUE",
    "URSULE","VALENTINE","VALERIE","VERONIQUE","VICTOIRE","VICTORINE","VINCENTE",
    "VIRGINIE","VIVIANE","WILHELMINE","XAVIERE","YOLANDE","YVETTE","YVONNE",
    "ZELIE","ZENAIDE","ZOE",
}

# Prénoms mixtes : la décision finale se fait selon le rôle dans l'acte
PRENOMS_MIXTES = {
    "DOMINIQUE", "CAMILLE", "CLAUDE", "STEPHANE", "MAXIME", "MICHEL",
}
# Note : certains de ces prénoms sont déjà classés majoritairement dans une
# liste (ex: DOMINIQUE en F, STEPHANE en M) ; PRENOMS_MIXTES sert surtout
# de garde-fou explicite si l'utilisateur veut signaler l'ambiguïté.

CORRECTIONS_ACCENTS = {'ADELE': 'Adèle', 'AGNES': 'Agnès', 'ALEXANDRE': 'Alexandre', 'ANDRE': 'André', 'ANGELE': 'Angèle', 'ANGELIQUE': 'Angélique', 'ANGELINE': 'Angéline', 'AUGUSTE': 'Auguste', 'AURELIE': 'Aurélie', 'AURELIEN': 'Aurélien', 'BARTHELEMY': 'Barthélemy', 'BENEDICT': 'Bénédict', 'BENEDICTE': 'Bénédicte', 'BERENICE': 'Bérénice', 'CECILE': 'Cécile', 'CELESTIN': 'Célestin', 'CELESTINE': 'Célestine', 'CELINE': 'Céline', 'CLEMENCE': 'Clémence', 'CLEMENT': 'Clément', 'CYPRIEN': 'Cyprien', 'DELPHINE': 'Delphine', 'DESIRE': 'Désiré', 'EDMEE': 'Edmée', 'ELEONORE': 'Éléonore', 'ELIANE': 'Éliane', 'ELISABETH': 'Élisabeth', 'ELISE': 'Élise', 'ELODIE': 'Élodie', 'ELOI': 'Éloi', 'ELOISE': 'Éloïse', 'EMERIC': 'Émeric', 'EMILE': 'Émile', 'EMILIE': 'Émilie', 'EMMANUELLE': 'Emmanuelle', 'ETIENNE': 'Étienne', 'ETIENNETTE': 'Étiennette', 'EUGENE': 'Eugène', 'EUGENIE': 'Eugénie', 'EULALIE': 'Eulalie', 'EUPHRASIE': 'Euphrasie', 'EVARISTE': 'Évariste', 'FELICIE': 'Félicie', 'FELICIEN': 'Félicien', 'FELICITE': 'Félicité', 'FELIX': 'Félix', 'FERDINAND': 'Ferdinand', 'FREDERIC': 'Frédéric', 'GERALD': 'Gérald', 'GERALDINE': 'Géraldine', 'GERARD': 'Gérard', 'GERMAIN': 'Germain', 'GERMAINE': 'Germaine', 'GERTRUDE': 'Gertrude', 'GHISLAINE': 'Ghislaine', 'HELENE': 'Hélène', 'HONORE': 'Honoré', 'HONORINE': 'Honorine', 'HYACINTHE': 'Hyacinthe', 'IRENE': 'Irène', 'ISABEAU': 'Isabeau', 'JEREMIE': 'Jérémie', 'JEROME': 'Jérôme', 'JOSEPHINE': 'Joséphine', 'LAURENCE': 'Laurence', 'LEA': 'Léa', 'LEANDRE': 'Léandre', 'LEON': 'Léon', 'LEONARD': 'Léonard', 'LEONIE': 'Léonie', 'LEONTINE': 'Léontine', 'LEOPOLD': 'Léopold', 'LUCIENNE': 'Lucienne', 'MAGUELONE': 'Maguelone', 'MARGUERITE': 'Marguerite', 'MELANIE': 'Mélanie', 'MICHELE': 'Michèle', 'NARCISSE': 'Narcisse', 'NATHANAEL': 'Nathanaël', 'NOEL': 'Noël', 'NOELLE': 'Noëlle', 'NOEMIE': 'Noémie', 'ONESIME': 'Onésime', 'PERPETUE': 'Perpétue', 'PHILEMON': 'Philémon', 'PROSPER': 'Prosper', 'RAPHAEL': 'Raphaël', 'REGINE': 'Régine', 'REGIS': 'Régis', 'REMI': 'Rémi', 'REMY': 'Rémy', 'RENE': 'René', 'RENEE': 'Renée', 'SEGOLENE': 'Ségolène', 'SEVERIN': 'Séverin', 'SEVERINE': 'Séverine', 'STANISLAS': 'Stanislas', 'STEPHANE': 'Stéphane', 'STEPHANIE': 'Stéphanie', 'TERESE': 'Térèse', 'THADDEE': 'Thaddée', 'THEO': 'Théo', 'THEODORE': 'Théodore', 'THEOPHILE': 'Théophile', 'URSULE': 'Ursule', 'VALERE': 'Valère', 'VALERIAN': 'Valérian', 'VALERIE': 'Valérie', 'VERONIQUE': 'Véronique', 'XAVIERE': 'Xavière', 'ZELIE': 'Zélie', 'ZENAIDE': 'Zénaïde', 'ZENON': 'Zénon'}



def deduire_sexe(prenom: str, role: str = "") -> str:
    """
    Déduit le sexe probable à partir du prénom (premier prénom si composé),
    avec arbitrage par le rôle en cas d'ambiguïté.

    Args:
        prenom : le prénom saisi (peut être composé : "Jean-Marie", "Anne Marie")
        role   : le rôle de la personne dans l'acte (ex: "épouse", "père époux"...)

    Returns:
        "M", "F" ou "?" si indéterminé
    """
    if not prenom:
        return "?"

    # Isoler le premier prénom (avant tiret ou espace)
    import re
    premier = re.split(r"[-\s]", prenom.strip())[0].upper()
    # Retirer accents pour la comparaison
    import unicodedata
    premier_norm = "".join(
        c for c in unicodedata.normalize("NFD", premier)
        if unicodedata.category(c) != "Mn"
    )

    est_m = premier_norm in PRENOMS_M
    est_f = premier_norm in PRENOMS_F

    if est_m and not est_f:
        return "M"
    if est_f and not est_m:
        return "F"

    # Cas ambigu ou prénom inconnu : trancher via le rôle
    if role:
        role_l = role.lower()
        roles_f = ["épouse", "mère", "marraine", "défunt·e", "fille",
                   "intervenant 2"]  # heuristique faible, mais utile
        roles_m = ["époux", "père", "parrain", "enfant", "fils",
                   "intervenant 1", "officier état civil"]
        # Cas spéciaux explicites (priorité)
        if "épouse" in role_l or "épous" in role_l and "epoux" not in role_l:
            pass
        if role_l in ("mère", "mère époux", "mère épouse",
                      "épouse", "marraine", "ex-conjoint épouse"):
            return "F"
        if role_l in ("père", "père époux", "père épouse",
                      "époux", "parrain", "ex-conjoint époux",
                      "officier état civil"):
            return "M"

    return "?"  # vraiment indéterminé


def est_prenom_connu(prenom: str) -> bool:
    """Indique si le prénom est dans la base (pour debug/statistiques)."""
    if not prenom:
        return False
    import re, unicodedata
    premier = re.split(r"[-\s]", prenom.strip())[0].upper()
    premier_norm = "".join(
        c for c in unicodedata.normalize("NFD", premier)
        if unicodedata.category(c) != "Mn"
    )
    return premier_norm in PRENOMS_M or premier_norm in PRENOMS_F


def afficher_prenom(prenom_majuscule: str) -> str:
    """
    Retourne la forme d'affichage correcte d'un prénom de la base
    (avec accents et capitalisation), à partir de sa clé en majuscules.
    """
    p = prenom_majuscule.upper().strip()
    if p in CORRECTIONS_ACCENTS:
        return CORRECTIONS_ACCENTS[p]
    # Pas de correction connue : capitalisation simple
    return p[0] + p[1:].lower() if p else p
