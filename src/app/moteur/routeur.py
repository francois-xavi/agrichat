"""Routeur de langue (étape 2) : écoute la note et décide du chemin français ou yoruba."""

from dataclasses import dataclass

from app.moteur import llm, prompts
from app.moteur.modeles import ErreurMoteur, Langue, Termes
from app.moteur.nlu import nettoyer_terme


@dataclass(frozen=True)
class Routage:
    """Langue de la note ; produit et ville déjà relevés quand elle est en français."""

    langue: Langue
    termes: Termes


def router(mp3: bytes, produits: list[str], villes: list[str]) -> Routage:
    """Écoute la note (mp3) et renvoie sa langue. Lève ErreurMoteur si ni français ni yoruba."""
    donnees = llm.interroger_json(
        [
            {"role": "system", "content": prompts.routeur(produits, villes)},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "Voici la note vocale."},
                    llm.partie_audio_mp3(mp3),
                ],
            },
        ]
    )
    try:
        langue = Langue(str(donnees.get("langue")).strip().lower())
    except ValueError as e:
        raise ErreurMoteur("langue non prise en charge") from e
    if langue is Langue.YORUBA:
        return Routage(langue, Termes())
    termes = Termes(
        produit=nettoyer_terme(donnees.get("produit")),
        ville=nettoyer_terme(donnees.get("ville")),
    )
    return Routage(langue, termes)
