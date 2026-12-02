"""Test réel du moteur vocal avec les vrais services (Gemini, serveur GPU Kaggle, base).

À lancer depuis le dossier 01-agriculture, avec le fichier .env rempli et l'environnement activé :

    python scripts/test_moteur.py tts "Le maïs coûte cent vingt-cinq francs"   # voix française (Gemini)
    python scripts/test_moteur.py yoruba                                       # phrase yoruba (Gemini) puis voix (Kaggle)
    python scripts/test_moteur.py routeur note.ogg                             # langue, produit et ville d'une note
    python scripts/test_moteur.py complet note.ogg                             # pipeline entier (demande aussi la base)
    python scripts/test_moteur.py texte "quel est le prix du maïs ?"           # message écrit (demande aussi la base)
    python scripts/test_moteur.py mots dossier_des_audios                      # serveur de transcription : un audio par produit

Les audios produits sont écrits dans le dossier courant (reponse_*.ogg) pour être écoutés.
"""

import os
import sys
from decimal import Decimal
from pathlib import Path

from dotenv import load_dotenv

if hasattr(
    sys.stdout, "reconfigure"
):  # consoles Windows en cp1252 : sans cela, « Ẹ̀wà » fait planter print
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

for dossier in (
    "src",
    "backend/src",
):  # structure avant/après la réorganisation du dépôt
    if Path(dossier).is_dir():
        sys.path.insert(0, dossier)
        break
load_dotenv()
# La configuration exige DATABASE_URL ; seule la commande « complet » s'en sert vraiment.
os.environ.setdefault("DATABASE_URL", "postgresql://inutile:inutile@localhost/inutile")

PRODUITS = [
    "Maïs Grain Sec",
    "Soja Grain Sec",
    "Igname Frais",
    "Niébé Grain Sec",
    "Arachide Sec Décortiqué",
    "Mil Grain Sec",
]
VILLES = [
    "Cotonou (marché de Dantokpa)",
    "Avrankou (marché de Avrankou)",
    "Bohicon (marché de Bohicon)",
    "Glazoué (marché de Glazoué)",
    "Parakou (marché de Arzeke)",
    "N'Dali (marché de N'Dali)",
]
LIGNE_EXEMPLE = {
    "produit": "Maïs Grain Sec",
    "marche": "Marché de Dantokpa",
    "ville": "COTONOU",
    "prix_reference": Decimal("125.00"),
    "unite": "FCFA/kg",
}


def ecrire(nom: str, ogg: bytes) -> None:
    """Enregistre un audio et dit où l'écouter."""
    Path(nom).write_bytes(ogg)
    print(f"→ audio écrit : {nom} ({len(ogg)} octets), à écouter")


def lire_note(chemin: str) -> bytes:
    """Lit la note vocale passée en argument."""
    if not Path(chemin).is_file():
        sys.exit(f"Fichier introuvable : {chemin}")
    return Path(chemin).read_bytes()


def commande_tts(texte: str) -> None:
    """Voix française : Gemini TTS, converti en ogg/opus."""
    from app.moteur import tts_francais

    ecrire("reponse_fr.ogg", tts_francais.synthetiser(texte))


def commande_yoruba() -> None:
    """Phrase yoruba rédigée par Gemini (avec ses vérifications), puis lue par le serveur GPU."""
    from app.moteur import redaction, serveur_gpu

    phrase = redaction.phrase_yoruba(LIGNE_EXEMPLE)
    print("Phrase yoruba :", phrase)
    ecrire("reponse_yo.ogg", serveur_gpu.synthetiser(phrase))


def commande_routeur(chemin: str) -> None:
    """Langue, produit et ville comprises par Gemini à partir d'une note vocale."""
    from app.moteur import audio, routeur

    print(routeur.router(audio.vers_mp3_16k(lire_note(chemin)), PRODUITS, VILLES))


def commande_complet(chemin: str) -> None:
    """Pipeline entier : comprend la note, interroge la base, répond par écrit et à l'oral."""
    from app.moteur import pipeline

    reponse = pipeline.repondre(lire_note(chemin))
    print(
        f"Langue : {reponse.langue}\n--- texte envoyé ---\n{reponse.texte}\n--------------------"
    )
    if reponse.audio_ogg:
        ecrire("reponse_complet.ogg", reponse.audio_ogg)
    else:
        print("Pas d'audio : le texte serait parti seul.")


EXTENSIONS_AUDIO = {".aac", ".m4a", ".mp3", ".ogg", ".opus", ".wav", ".amr", ".webm"}


def transcrire_fichier(donnees: bytes) -> str:
    """Transcrit un audio par le serveur GPU ; si le format est refusé, le convertit d'abord en mp3 (ffmpeg local)."""
    from app.moteur import audio, serveur_gpu
    from app.moteur.modeles import ErreurMoteur

    try:
        return serveur_gpu.transcrire(donnees)
    except ErreurMoteur as e:
        print(f"   (envoi direct refusé : {e} ; nouvel essai après conversion en mp3)")
        return serveur_gpu.transcrire(audio.vers_mp3_16k(donnees))


def verdict(attendu: str | None, reconnu: str | None) -> str:
    """Ce que le système ferait de cette transcription."""
    if attendu is None:
        return "?  nom de fichier non reconnu"
    if reconnu == attendu:
        return "OK reconnu par les mots yoruba"
    if reconnu is None:
        return "!! non reconnu par les mots : Gemini devrait deviner"
    return f"XX confondu avec {reconnu}"


def commande_mots(dossier: str) -> None:
    """Passe les audios des noms yoruba (un fichier par produit) dans le serveur de transcription.

    Le nom du fichier dit le produit (« niebe.aac », « maïs.aac »...). Pour chacun : ce que le
    modèle a écrit, le nom attendu du contact, et si notre reconnaissance retrouverait le produit.
    """
    import csv
    import time

    from app.moteur import nlu
    from app.moteur.referentiel import NOMS_PRODUITS_YORUBA

    produits = list(NOMS_PRODUITS_YORUBA)
    fichiers = sorted(
        f for f in Path(dossier).glob("*") if f.suffix.lower() in EXTENSIONS_AUDIO
    )
    if not fichiers:
        sys.exit(f"Aucun fichier audio dans : {dossier}")
    lignes = []
    for fichier in fichiers:
        attendu = nlu.rapprocher(fichier.stem, produits)
        debut = time.time()
        transcription = transcrire_fichier(fichier.read_bytes())
        reconnu = nlu.produit_par_mot_yoruba(transcription, produits)
        lignes.append(
            {
                "fichier": fichier.name,
                "nom attendu": NOMS_PRODUITS_YORUBA.get(attendu or "", "?"),
                "transcription du modèle": transcription,
                "normalisée": nlu.normaliser(transcription),
                "verdict": verdict(attendu, reconnu),
                "secondes": round(time.time() - debut, 1),
            }
        )
        print(
            f"{fichier.name:16} attendu : {lignes[-1]['nom attendu']:12} "
            f"transcrit : {transcription!r:30} {lignes[-1]['verdict']}"
        )
    reussis = sum(1 for ligne in lignes if ligne["verdict"].startswith("OK"))
    print(
        f"\n{reussis} produit(s) sur {len(lignes)} retrouvé(s) par les mots yoruba seuls."
    )
    with open("mots_transcrits.csv", "w", newline="", encoding="utf-8-sig") as f:
        ecrivain = csv.DictWriter(f, fieldnames=list(lignes[0]), delimiter=";")
        ecrivain.writeheader()
        ecrivain.writerows(lignes)
    print("→ détail écrit dans mots_transcrits.csv (s'ouvre dans Excel)")


def commande_texte(message: str) -> None:
    """Message écrit en français : compris par Gemini, réponse écrite avec les prix de la base."""
    from app.moteur import pipeline

    reponse = pipeline.repondre_texte(message)
    print(f"--- texte envoyé ---\n{reponse.texte}\n--------------------")


def main(argv: list[str]) -> None:
    """Choisit la commande et traduit les échecs du moteur en messages lisibles."""
    from app.moteur.modeles import DemandeIncomplete, ErreurMoteur

    if len(argv) < 2:
        sys.exit(__doc__)
    commande, arguments = argv[1], argv[2:]
    try:
        if commande == "tts" and arguments:
            commande_tts(arguments[0])
        elif commande == "yoruba":
            commande_yoruba()
        elif commande == "routeur" and arguments:
            commande_routeur(arguments[0])
        elif commande == "complet" and arguments:
            commande_complet(arguments[0])
        elif commande == "texte" and arguments:
            commande_texte(arguments[0])
        elif commande == "mots" and arguments:
            commande_mots(arguments[0])
        else:
            sys.exit(__doc__)
    except DemandeIncomplete as e:
        print(
            f"Demande incomplète (produit connu : {e.produit_id}) : le bot afficherait un menu."
        )
    except ErreurMoteur as e:
        print(f"Échec du moteur : {e}")


if __name__ == "__main__":
    main(sys.argv)
