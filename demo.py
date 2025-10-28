import spacy

nlp = spacy.load("en_core_web_md")

text = """Update for Parameter List Droplet Size ST1 the limits from DV 50 Count Out range, DV 90 Avg
Act 15 to Dv90 Count, Droplets ≤ 10 µm Avg Act 15
"""

doc = nlp(text)

for token in doc:
    print(token.text+"  "+token.tag_)



