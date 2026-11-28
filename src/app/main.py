import json
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import parse_qsl

from fastapi import BackgroundTasks, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, PlainTextResponse, Response
from pydantic import BaseModel, Field

from app import bot, db, gowa, medias, simulateur, twilio_wa, whatsapp
from app.config import CORS_ORIGINS, SIMULATEUR, WHATSAPP_VERIFY_TOKEN

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.pool.open()
    yield
    db.pool.close()


DESCRIPTION = """
Prix des marchés agricoles du Bénin, collectés chaque jour sur le SIM Agricole
(simagricole-harmonise.bj) et servis au chatbot WhatsApp.

* **Prix** : lecture seule, dernier prix connu par produit et par marché. Les chiffres
  viennent uniquement de la base, jamais d'un modèle d'IA.
* **WhatsApp** : webhooks appelés par Meta, GOWA ou Twilio, pas par un client humain.
"""

TAGS = [
    {"name": "Prix", "description": "Produits, marchés et derniers prix collectés."},
    {"name": "WhatsApp", "description": "Webhooks des canaux WhatsApp (signés)."},
    {"name": "Supervision", "description": "État du service."},
    {
        "name": "Démo",
        "description": "Conversation simulée sans WhatsApp (SIMULATEUR=1).",
    },
]

app = FastAPI(
    title="AgriChat : prix des marchés agricoles",
    description=DESCRIPTION,
    version="1.1.0",
    openapi_tags=TAGS,
    lifespan=lifespan,
)

if CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_methods=["GET"],
        allow_headers=["*"],
    )


@app.get("/health", tags=["Supervision"])
def health():
    """Vérifie que l'API répond et que la base est joignable."""
    return {"ok": db.ping()}


@app.get("/produits", tags=["Prix"])
def lister_produits():
    """Produits qui ont au moins un prix collecté (`produit_id`, `sim_id`, `produit`)."""
    return db.produits()


@app.get("/marches", tags=["Prix"])
def lister_marches(produit_id: int | None = None):
    """Marchés qui ont un prix, éventuellement pour un seul produit (`marche_id`, `marche`, `ville`)."""
    return [
        {k: v for k, v in m.items() if k != "nom_normalise"}
        for m in db.marches(produit_id)
    ]


@app.get("/prix", tags=["Prix"])
def lister_prix(produit_id: int | None = None, marche_id: int | None = None):
    """Dernier prix connu par produit et par marché, filtrable par `produit_id` et `marche_id`.

    Champs : `prix_reference`, `prix_min`, `prix_max` (FCFA), `unite`, `nb_observations`,
    `collecte_le` (date de collecte), `source`, plus les identifiants et noms du produit et du marché.
    """
    return db.prix(produit_id, marche_id)


@app.get("/webhook", response_class=PlainTextResponse, tags=["WhatsApp"])
def verifier_webhook(
    mode: str = Query("", alias="hub.mode"),
    token: str = Query("", alias="hub.verify_token"),
    challenge: str = Query("", alias="hub.challenge"),
):
    """Vérification du webhook par Meta (renvoie `hub.challenge` si le jeton est bon)."""
    if mode == "subscribe" and WHATSAPP_VERIFY_TOKEN and token == WHATSAPP_VERIFY_TOKEN:
        return challenge
    raise HTTPException(status_code=403)


@app.post("/webhook", tags=["WhatsApp"])
async def recevoir_webhook(request: Request, taches: BackgroundTasks):
    """Messages Meta Cloud API, signés par `X-Hub-Signature-256` (sinon 401)."""
    corps = await request.body()
    if not whatsapp.signature_valide(corps, request.headers.get("X-Hub-Signature-256")):
        raise HTTPException(status_code=401)
    # Répondre 200 tout de suite : sinon Meta renvoie le message.
    for message in whatsapp.messages_entrants(json.loads(corps)):
        taches.add_task(bot.traiter, message)
    return {"ok": True}


@app.post("/webhook/gowa", tags=["WhatsApp"])
async def recevoir_webhook_gowa(request: Request, taches: BackgroundTasks):
    """Messages GOWA (WhatsApp Web), signés par `X-Hub-Signature-256` (sinon 401)."""
    corps = await request.body()
    if not gowa.signature_valide(corps, request.headers.get("X-Hub-Signature-256")):
        raise HTTPException(status_code=401)
    for message in gowa.messages_entrants(json.loads(corps)):
        taches.add_task(bot.traiter, message)
    return {"ok": True}


@app.post(twilio_wa.CHEMIN_WEBHOOK, tags=["WhatsApp"])
async def recevoir_webhook_twilio(request: Request, taches: BackgroundTasks):
    """Messages Twilio (formulaire), signés par `X-Twilio-Signature` (sinon 401)."""
    # Twilio envoie un formulaire ; la réponse part ensuite par l'API REST
    # (le moteur vocal peut dépasser le délai d'attente du webhook).
    parametres = dict(
        parse_qsl((await request.body()).decode(), keep_blank_values=True)
    )
    if not twilio_wa.signature_valide(
        parametres, request.headers.get("X-Twilio-Signature")
    ):
        raise HTTPException(status_code=401)
    for message in twilio_wa.messages_entrants(parametres):
        taches.add_task(bot.traiter, message)
    return Response("<Response/>", media_type="text/xml")


@app.get("/medias/{nom}", tags=["WhatsApp"])
def servir_media(nom: str):
    """Réponse vocale (ogg) gardée 15 minutes, le temps que Twilio la récupère."""
    contenu = medias.lire(nom.removesuffix(".ogg"))
    if contenu is None:
        raise HTTPException(status_code=404)
    return Response(contenu, media_type="audio/ogg")


PAGE_DEMO = Path(__file__).with_name("demo.html")


class MessageDemo(BaseModel):
    session: str = Field(min_length=8, max_length=64)
    texte: str = Field(default="", max_length=500)
    # Note vocale du navigateur, en base64 (≈ 5 Mo au plus une fois décodée).
    audio: str | None = Field(default=None, max_length=7_000_000)


def _simulateur_actif() -> None:
    if not SIMULATEUR:
        raise HTTPException(status_code=404)


@app.get("/demo", response_class=HTMLResponse, include_in_schema=False)
def page_demo():
    _simulateur_actif()
    return HTMLResponse(PAGE_DEMO.read_text(encoding="utf-8"))


@app.post("/demo/messages", tags=["Démo"])
def message_demo(message: MessageDemo):
    """Envoie un message (texte ou note vocale) au bot et renvoie ses réponses.

    Même traitement que sur WhatsApp : menus, prix, moteur vocal. Les réponses audio
    sont servies par `/medias/{clé}.ogg`.
    """
    _simulateur_actif()
    if not message.texte.strip() and not message.audio:
        raise HTTPException(status_code=422, detail="message vide")
    try:
        reponses = simulateur.traiter(message.session, message.texte, message.audio)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    return {"reponses": reponses}
