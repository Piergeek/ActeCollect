# ActeCollect

**ActeCollect** est un logiciel libre de dépouillement d'actes d'état civil (naissances, mariages, décès), conçu comme une alternative multiplateforme à Nimègue.

Développé en Python avec PySide6, il fonctionne sur **macOS, Windows et Linux** sans installation complexe.

---

## Fonctionnalités

- Saisie des actes **N**aissance, **M**ariage, **D**écès et **D**ivers
- Gestion des personnes avec rôles (enfant, père, mère, parrain, marraine, témoins, officier d'état civil…)
- Recherche **phonétique** (Soundex français + distance de Levenshtein)
- Variantes orthographiques des noms
- Association de **scans** (JPEG, PNG, PDF) à chaque acte
- Génération de **transcriptions** (format narratif et style acte)
- Export **CSV compatible Geneanet**
- Mode consultation / modification
- Base de données locale SQLite (un seul fichier portable)

---

## Installation

### Prérequis

- Python 3.9 ou supérieur
- pip

### Installation des dépendances

```bash
pip install PySide6 openpyxl
```

Sur macOS avec Homebrew Python :
```bash
pip install PySide6 openpyxl --break-system-packages
```

### Lancement

```bash
python3 main.py
```

---

## Structure du projet

```
ActeCollect/
├── main.py          # Interface graphique (PySide6)
├── database.py      # Couche d'accès à la base SQLite
├── schema.sql       # Schéma de la base de données
├── requirements.txt # Dépendances Python
└── README.md
```

La base de données `depouillements.db` et le dossier `images/` sont créés automatiquement au premier lancement dans le même répertoire que `main.py`.

---

## Formats supportés

| Format | Description |
|--------|-------------|
| SQLite | Base locale portable |
| CSV | Export compatible Geneanet |
| TXT | Transcriptions exportables |
| JPEG/PNG/PDF | Scans associés aux actes |

---

## Comparaison avec Nimègue

| Fonctionnalité | Nimègue | ActeCollect |
|---|---|---|
| Windows | ✅ | ✅ |
| macOS | ❌ | ✅ |
| Linux | ❌ | ✅ |
| Gratuit | ✅ | ✅ |
| Open source | ❌ | ✅ |
| Recherche phonétique | ❌ | ✅ |
| Scans intégrés | ❌ | ✅ |
| Transcriptions | ❌ | ✅ |
| Export Geneanet CSV | ✅ | ✅ |

---

## Contribuer

Les contributions sont les bienvenues ! N'hésitez pas à :
- Signaler un bug via les [Issues](../../issues)
- Proposer une amélioration
- Soumettre une Pull Request

---

## Licence

ActeCollect est distribué sous licence **GNU GPL v3**.
Voir le fichier [LICENSE](LICENSE) pour les détails.

---

## Auteur

Projet initié par Pierre Maraval — généalogiste et passionné d'informatique.
