# Format dataset NER (JSONL)

Chaque ligne = 1 exemple JSON.

Champs : 
- id (string) : identifiant unique
- text (string) : phrase originale
- entities (list) : entités annotés en offsets caractères
    - start (int) : index du 1er caractère inclus
    - end (int) : index du caractère exclus
    - label (string) : LOC_ORIGIN ou LOC_DEST

Exemple :
{"id":"s0001","text":"Je veux aller de Toulouse à Paris.","entities":[{"start":15,"end":23,"label":"LOC_ORIGIN"},{"start":26,"end":31,"label":"LOC_DEST"}]}