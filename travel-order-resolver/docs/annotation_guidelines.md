# Règles d'annotation NER (Sprint 1)

## 1. Quoi annoter ?
Annoter uniquement :
- la ville ou la gare de départ → LOC_ORIGIN
- la ville ou la gare d'arrivée → LOC-DEST

## 2. Portée (span)
- Annoter le nom complet du lieu : "Port-Boulet" entier, pas "Boulet".
- Inclure les tirets et espaces internes (ex: "Saint Pierre des Corps").

## 3. Casse, accents, variantes
- Annoter même si tout est en minuscules.
- Annoter même sans accents ("a" au lieu de "à").
- Ne pas “corriger” le texte : on annote tel quel.

## 4. Ambiguïtés (prénoms vs villes)
- Si un mot ressemble à une ville mais est clairement utilisé comme prénom ("mon ami Albert"), NE PAS annoter.
- Si une phrase contient des prénoms-villes ("Paris", "Florence") : annoter seulement les lieux qui jouent le rôle origine/destination.

## 5. Multiples lieux dans la phrase
- Une phrase peut contenir plusieurs lieux, mais pour l'instant on sort 1 origine et 1 destination max.
- Si la phrase mentionne une ville “contexte” (ex: "je vais à Tours voir mon ami"), mais que la destination du trajet est ailleurs, on annote uniquement origine/destination du trajet.



