"""Vocabulaire yoruba validé par un locuteur."""

# Nom du produit tel qu'il est dans la base -> nom parlé en yoruba (liste fournie par le contact yoruba).
# Ces mots servent à reconnaître le produit dans une question, et la phrase yoruba DOIT en contenir un,
# sinon elle est refusée (la réponse doit toujours nommer le produit).
NOMS_PRODUITS_YORUBA: dict[str, str] = {
    "Arachide Sec Décortiqué": "Ẹ̀pà",
    "Igname Frais": "Ìṣu",
    "Maïs Grain Sec": "Àgbàdo",
    "Mil Grain Sec": "Jérò",
    "Niébé Grain Sec": "Ẹ̀wà",
    "Soja Grain Sec": "Ẹ̀wà soya",
}

# Phrases modèles validées par le contact : (faits donnés au modèle, phrase attendue). Vide au départ ;
# chaque exemple ajouté sert de guide au modèle (le prix y est écrit en toutes lettres).
EXEMPLES_YORUBA: list[tuple[dict[str, str | int], str]] = []
