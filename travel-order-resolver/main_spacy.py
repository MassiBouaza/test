import spacy

nlp = spacy.load('models/model-best')
text = input(print("Enter text to analyze: "))
doc = nlp(text)
for ent in doc.ents:
    print(f'{ent.text} -> {ent.label_}')
