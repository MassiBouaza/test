# SpaCy Converter

Convertisseur CSV vers format spaCy pour l'entraînement de modèles NER (Named Entity Recognition).

Ce module prend les datasets générés par `dataset_generator.py` (format CSV avec colonnes `sentence`, `origin`, `destination`) et les convertit au format `.spacy` pour l'entraînement de modèles spaCy.

## Installation

```bash
pip install spacy
```

## Architecture et dépendances

Le `SpacyConverter` utilise les fonctions de normalisation de texte définies dans `nlp/utils.py` pour éviter la duplication de code :
- `normalize_text()` : lowercase + suppression des accents (déjà utilisée par le baseline et autres modules NLP)
- La normalisation supplémentaire pour le matching d'entités (suppression des caractères spéciaux) est gérée en interne par `_normalize_for_matching()`

## Utilisation de base

```python
from data.spacy_converter import SpacyConverter

converter = SpacyConverter(lang="fr")

result = converter.convert(
    csv_path="datasets/train_full.csv",
    output_path="data/spacy/train.spacy",
    text_column="sentence",
    origin_column="origin",
    destination_column="destination",
    valid_column="is_valid",
    include_invalid=False,
    origin_label="LOC_ORIGIN",
    destination_label="LOC_DEST",
    verbose=True
)
```

## Paramètres

### Méthode `convert()`

- **csv_path** : Chemin vers le fichier CSV source
- **output_path** : Chemin où sauvegarder le fichier .spacy
- **text_column** : Nom de la colonne contenant le texte (défaut: "sentence")
- **origin_column** : Nom de la colonne contenant la ville d'origine (défaut: "origin")
- **destination_column** : Nom de la colonne contenant la ville de destination (défaut: "destination")
- **valid_column** : Nom de la colonne indiquant si la ligne est valide (défaut: "is_valid")
- **include_invalid** : Inclure les lignes invalides (défaut: False)
- **origin_label** : Label pour l'entité origine (défaut: "VILLE_DEPART")
- **destination_label** : Label pour l'entité destination (défaut: "VILLE_ARRIVEE")
- **verbose** : Afficher les détails de la conversion (défaut: True)

### Retour

Dictionnaire contenant :
- **stats** : Statistiques de conversion (processed, skipped, errors)
- **errors** : Liste des erreurs rencontrées
- **output_file** : Chemin du fichier généré

## Conversion multiple

Pour convertir plusieurs fichiers d'un coup :

```python
from data.spacy_converter import SpacyConverter

converter = SpacyConverter(lang="fr")

files = {
    "train": "datasets/train_full.csv",
    "dev": "datasets/val_full.csv",
    "test": "datasets/test_full.csv"
}

results = converter.convert_multiple(
    csv_files=files,
    output_dir="data/spacy",
    text_column="sentence",
    origin_column="origin",
    destination_column="destination",
    valid_column="is_valid",
    include_invalid=False,
    origin_label="LOC_ORIGIN",
    destination_label="LOC_DEST"
)
```

Ou directement depuis la ligne de commande :

```bash
python data/spacy_converter.py
```

Cela convertira automatiquement les 3 fichiers (train_full.csv, val_full.csv, test_full.csv) et créera les fichiers .spacy correspondants dans `data/spacy/`.

## Format CSV attendu

Le SpacyConverter utilise directement les datasets `*_full.csv` générés par `dataset_generator.py`.

Format du CSV source (généré par dataset_generator.py) :
```csv
sentence_id,sentence,origin,destination,is_valid,noise_type
000001,"Je veux aller de Paris à Lyon",Paris,Lyon,1,none
000002,"je veux aller de paris a lyon",Paris,Lyon,1,no_accents
000003,"je cherche une gare",,,0,none
```

Colonnes requises :
- `sentence` : Le texte de la phrase (peut contenir du bruit : lowercase, sans accents, typos)
- `origin` : Nom de la ville d'origine (format propre, ex: "Paris")
- `destination` : Nom de la ville de destination (format propre, ex: "Lyon")
- `is_valid` : 1 si la phrase contient origine + destination, 0 sinon

Le converter n'a PAS besoin de :
- ❌ Générer des phrases (déjà fait par dataset_generator)
- ❌ Appliquer du bruit (déjà fait par dataset_generator)
- ❌ Extraire les villes (déjà fait par dataset_generator)

Le converter DOIT :
- ✅ Trouver les positions (offsets) des entités dans le texte bruité
- ✅ Créer les objets spaCy Doc avec les annotations
- ✅ Gérer le matching entre noms propres (Paris) et texte bruité (paris, pàris)

## Fonctionnement du matching d'entités

Le converter trouve les positions des entités en 2 étapes :

1. **Matching simple** : recherche directe en lowercase
   - Texte : "Je veux aller de Paris à Lyon"
   - Entity : "Paris"
   - Match direct : trouve "Paris" à la position [17, 22]

2. **Matching normalisé** (si le matching simple échoue) : suppression des accents + caractères spéciaux
   - Texte bruité : "je veux aller de pàris a lyon"
   - Entity : "Paris"
   - Texte normalisé : "je veux aller de paris a lyon"
   - Entity normalisé : "paris"
   - Match : trouve "paris" → reconstruit la position dans le texte original

Cette approche gère automatiquement :
- ✅ Variations de casse (Paris, paris, PARIS)
- ✅ Accents manquants ou différents (Paris, Pàris, pàris)
- ✅ Ponctuation (Paris!, Paris.)

Les erreurs sont rapportées et peuvent être consultées via `result['errors']` (entités non trouvées dans le texte).

## Structure de sortie

Le fichier `.spacy` généré contient des objets `Doc` avec :
- Le texte original
- Les entités annotées avec leurs positions et labels
- Prêt pour l'entraînement avec `spacy train`

## Exemple complet avec gestion d'erreurs

```python
from data.spacy_converter import SpacyConverter
from pathlib import Path

# Initialize converter
converter = SpacyConverter(lang="fr")

# Define input files
base_dir = Path(__file__).parent
files = {
    "train": str(base_dir / "datasets" / "train_full.csv"),
    "dev": str(base_dir / "datasets" / "val_full.csv"),
    "test": str(base_dir / "datasets" / "test_full.csv")
}

# Convert all files
results = converter.convert_multiple(
    csv_files=files,
    output_dir=str(base_dir / "data" / "spacy"),
    text_column="sentence",
    origin_column="origin",
    destination_column="destination",
    valid_column="is_valid",
    include_invalid=False,
    origin_label="LOC_ORIGIN",
    destination_label="LOC_DEST",
    verbose=True
)

# Print results
for name, result in results.items():
    print(f"\n{name}:")
    print(f"  ✅ {result['stats']['processed']} phrases converties")
    print(f"  ⏭️  {result['stats']['skipped']} phrases ignorées")
    if result['errors']:
        print(f"  ❌ {len(result['errors'])} erreurs détectées")
        # Print first error for debugging
        if result['errors']:
            error = result['errors'][0]
            print(f"     Exemple: '{error['text']}' (ligne {error['line']})")
```

## Pipeline complète

1. **Génération des datasets** (déjà fait) :
   ```bash
   python data/dataset_generator.py
   # Génère : datasets/train_full.csv, val_full.csv, test_full.csv
   ```

2. **Conversion au format spaCy** :
   ```bash
   python data/spacy_converter.py
   ```
   Ou en Python :
   ```python
   from data.spacy_converter import SpacyConverter

   converter = SpacyConverter(lang="fr")

   files = {
       "train": "datasets/train_full.csv",
       "dev": "datasets/val_full.csv",
       "test": "datasets/test_full.csv"
   }

   results = converter.convert_multiple(
       csv_files=files,
       output_dir="data/spacy",
       text_column="sentence",
       origin_column="origin",
       destination_column="destination",
       valid_column="is_valid",
       include_invalid=False,
       origin_label="LOC_ORIGIN",
       destination_label="LOC_DEST"
   )
   ```

3. **Entraînement du modèle spaCy** :
   ```bash
   python -m spacy init config config.cfg --lang fr --pipeline ner
   python -m spacy init fill-config config.cfg config_full.cfg
   python -m spacy train config_full.cfg \
       --output ./models \
       --paths.train ./data/spacy/train.spacy \
       --paths.dev ./data/spacy/dev.spacy
   ```

## Labels d'entités

Les labels utilisés correspondent à ceux définis dans `docs/labels.md` :
- `LOC_ORIGIN` : Ville de départ
- `LOC_DEST` : Ville d'arrivée

Note : Dans l'exemple du fichier, on utilise `VILLE_DEPART` et `VILLE_ARRIVEE`, mais les labels standards du projet sont `LOC_ORIGIN` et `LOC_DEST`.