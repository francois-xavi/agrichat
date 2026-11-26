import os

from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.environ["DATABASE_URL"]

# "meta" (API Cloud officielle) ou "gowa" (WhatsApp Web via go-whatsapp-web-multidevice).
WHATSAPP_FOURNISSEUR = os.getenv("WHATSAPP_FOURNISSEUR", "meta")

GOWA_URL = os.getenv("GOWA_URL", "http://gowa:3000").rstrip("/")
GOWA_BASIC_AUTH = os.getenv("GOWA_BASIC_AUTH", "")
GOWA_WEBHOOK_SECRET = os.getenv("GOWA_WEBHOOK_SECRET", "")

WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN", "")
WHATSAPP_PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
WHATSAPP_VERIFY_TOKEN = os.getenv("WHATSAPP_VERIFY_TOKEN", "")
WHATSAPP_APP_SECRET = os.getenv("WHATSAPP_APP_SECRET", "")
GRAPH_API_VERSION = os.getenv("GRAPH_API_VERSION", "v23.0")

CORS_ORIGINS = [
    o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()
]

# Seuls marchés proposés dans le menu WhatsApp, un par ville, dans cet ordre
# (noms normalisés, sans accents). Un marché sans prix pour le produit demandé est omis.
# Porto-Novo : le marché de Ouando n'a aucun prix SIM, Avrankou (Ouémé) le remplace.
MARCHES_RETENUS = [
    "MARCHE DE DANTOKPA",  # Cotonou
    "MARCHE DE AVRANKOU",  # Avrankou, à côté de Porto-Novo
    "MARCHE DE BOHICON",  # Bohicon
    "MARCHE DE GLAZOUE",  # Glazoué
    "MARCHE DE ARZEKE",  # Parakou
    "MARCHE DE N'DALI",  # N'Dali
]

# Au-delà, la réponse prévient que le prix est ancien.
JOURS_AVANT_ALERTE = 7

# --- Moteur IA vocal (notes vocales WhatsApp, français et yoruba) ---
# Interrupteur : sans "1", les notes vocales reçoivent le menu comme avant.
MOTEUR_VOCAL = os.getenv("MOTEUR_VOCAL", "0") == "1"
# Serveur GPU (notebook Kaggle exposé par ngrok) : transcription et synthèse yoruba.
KAGGLE_API_URL = os.getenv("KAGGLE_API_URL", "").rstrip("/")
KAGGLE_API_KEY = os.getenv("KAGGLE_API_KEY", "")
