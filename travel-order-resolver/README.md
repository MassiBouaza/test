# Travel Order Resolver

Système d'extraction d'origine et destination depuis des commandes de voyage en français utilisant le NER (Named Entity Recognition).

**Projet** : T-AIA-901 Epitech
**Statut** : Phase 2 terminée ✅

---

## 📋 Vue d'ensemble

Ce projet extrait les villes d'origine et de destination depuis des phrases en français, puis calcule l'itinéraire de train optimal via les horaires SNCF.

**Exemple** :
```
Input  : "Je veux aller de Paris à Lyon"
Output : Origine: Paris, Destination: Lyon
```

## 🚀 Installation

```bash
# Créer l'environnement virtuel
python -m venv .venv
source .venv/bin/activate  # macOS/Linux
# .venv\Scripts\activate   # Windows

# Installer les dépendances
pip install -r requirements.txt
```

---

## 📊 Utilisation

### Générer le dataset

```bash
# Extraire les villes depuis SNCF CSV
python data/extract_cities_from_sncf.py

# Générer les datasets train/val/test
python data/dataset_generator.py
```

### Baseline NLP

```bash
# Générer les prédictions
python main_baseline.py datasets/test.csv

# Évaluer les résultats
python evaluation/evaluate.py
```

### Modèle SpaCy NER 

```bash
# Générer les prédictions
python main_spacy.py
```

---

## 🔬 Algorithme Baseline

### Pipeline

```
1. Normalisation (lowercase + accents)
2. Tokenisation (préservation tirets)
3. Extraction N-grams (4 → 3 → 2 → 1 mots, longest match)
4. Classification par prépositions
   - Origine : "de", "depuis", "en partance de"
   - Destination : "à", "vers", "pour"
5. Fallback par position (1ère ville = origine, 2ème = destination)
6. Validation (min 2 villes, origine ≠ destination)
```

### Exemples

```python
"de Paris à Lyon"                  → VALID: Paris → Lyon
"à Lyon depuis Paris"              → VALID: Paris → Lyon (ordre inversé)
"Bordeaux Toulouse"                → VALID: Bordeaux → Toulouse (position)
"de Aix-en-Provence à La Rochelle" → VALID: Aix-en-Provence → La Rochelle
"Je vais à Paris"                  → INVALID (1 seule ville)
```