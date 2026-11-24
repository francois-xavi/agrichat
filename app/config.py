import os

from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.environ["DATABASE_URL"]

WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN", "")
WHATSAPP_PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
WHATSAPP_VERIFY_TOKEN = os.getenv("WHATSAPP_VERIFY_TOKEN", "")
WHATSAPP_APP_SECRET = os.getenv("WHATSAPP_APP_SECRET", "")
GRAPH_API_VERSION = os.getenv("GRAPH_API_VERSION", "v23.0")

CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]

# Marchés proposés en premier dans le menu WhatsApp (noms normalisés, sans accents).
# Liste à confirmer en réunion ; les autres marchés avec un prix complètent jusqu'à 10.
MARCHES_PREFERES = [
    "MARCHE DE DANTOKPA",
    "MARCHE DE BOHICON",
    "MARCHE DE PAOUIGNAN",
    "MARCHE DE GLAZOUE",
    "MARCHE DE N'DALI",
]

# Au-delà, la réponse prévient que le prix est ancien.
JOURS_AVANT_ALERTE = 7
