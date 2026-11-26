"""Vocabulaire yoruba validé par un locuteur : à compléter avec le contact avant la démo."""

# Nom du produit tel qu'il est dans la base -> nom parlé en yoruba. Vide tant que rien n'est validé :
# le modèle choisit alors lui-même le mot. Dès qu'une entrée existe, la phrase yoruba DOIT contenir ce mot,
# sinon elle est refusée (la réponse doit toujours nommer le produit).
NOMS_PRODUITS_YORUBA: dict[str, str] = {}

# Phrases modèles validées par le contact : (faits donnés au modèle, phrase attendue). Vide au départ ;
# chaque exemple ajouté sert de guide au modèle (le prix y est écrit en toutes lettres).
EXEMPLES_YORUBA: list[tuple[dict[str, str | int], str]] = []
