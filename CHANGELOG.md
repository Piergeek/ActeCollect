# Changelog — ActeCollect

Toutes les évolutions notables du projet sont documentées ici.

---

## [0.4] — 2026-06-30

### Ajouté
- Logo et identité visuelle de l'application
- Barre de menus (Fichier / Actes / Outils) remplaçant la barre d'icônes surchargée
- Détection automatique du sexe à partir du prénom (base intégrée ~500 prénoms français)
- Arbitrage par rôle pour les prénoms mixtes (Dominique, Camille, Claude...)
- Gestion des prénoms personnalisés (ajout, correction, suppression) avec vue complète triée
- Affichage correct des prénoms avec accents dans la liste (André, Noël, Stéphane...)
- Tri du tableau principal sur plusieurs niveaux, configurable via Outils
- Colonnes redimensionnables à la souris (tableau principal + gestion des sources)
- Colonne « Source » dans le tableau principal
- Mode consultation (lecture seule) à l'ouverture d'un acte, avec bouton « Modifier » pour déverrouiller — évite les modifications accidentelles à la molette
- Export en lot des transcriptions (fichier unique ou un fichier par acte)
- Bouton `=` avec logique généalogique : copie le nom de la bonne personne principale selon le rôle (père copie l'enfant/époux/défunt concerné, pas systématiquement la première ligne)

### Corrigé
- Bug de collision entre l'id d'un acte et l'id d'une personne dans le tableau (empêchait la modification de certains actes)
- Doublon de personnes à l'ouverture du formulaire de modification
- Sexe du père non enregistré en cas d'homonymie avec l'époux/enfant
- Libellés fantômes restant affichés malgré le masquage de champs conditionnels (QFormLayout + setRowVisible)
- Sauvegarde des commentaires par personne (étaient silencieusement ignorés en modification)
- Changement de source non pris en compte lors de la modification d'un acte

---

## [0.3] — 2026-06-25

### Ajouté
- Visionneur de scans intégré (JPEG, PNG, PDF) en fenêtre unique avec le formulaire de saisie (scan à gauche, saisie à droite)
- Zoom, navigation entre images, légendes
- Génération de transcriptions au format narratif et au format « style acte »
- Export CSV compatible Geneanet
- Recherche phonétique (Soundex français + distance de Levenshtein)
- Gestion des variantes orthographiques des noms
- Champs spécifiques par type d'acte (lieu de naissance, lieu de décès, statut marital, mentions marginales, date républicaine)
- Rôles ex-conjoint, officier d'état civil, témoins multiples
- Suppression d'un acte avec confirmation

---

## [0.2] — 2026-06-20

### Ajouté
- Structure hybride de base de données compatible avec les 4 types d'actes Nimègue (Naissance, Mariage, Décès, Divers)
- Tables de détails spécifiques par type d'acte
- Formulaire de saisie adaptatif selon le type
- Formatage automatique des noms (MAJUSCULES) et prénoms (Capitalisé)
- Gestion des sources/registres (création, modification, suppression)
- Boutons d'aide à la saisie : copier le nom, dupliquer une personne

---

## [0.1] — 2026-06-18

### Ajouté
- Première version fonctionnelle : interface PySide6, base SQLite, saisie et recherche d'actes
- Modèle de données initial (lieux, sources, actes, personnes, liaisons)
