import json
import logging
from contextlib import asynccontextmanager
from urllib.parse import parse_qsl

from fastapi import BackgroundTasks, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse, Response

from app import bot, db, gowa, medias, twilio_wa, whatsapp
from app.config import CORS_ORIGINS, WHATSAPP_VERIFY_TOKEN

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.pool.open()
    yield
    db.pool.close()


app = FastAPI(title="Prix agricoles", lifespan=lifespan)

if CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_methods=["GET"],
        allow_headers=["*"],
    )


@app.get("/health")
def health():
    return {"ok": db.ping()}


@app.get("/produits")
def lister_produits():
    return db.produits()


@app.get("/marches")
def lister_marches(produit_id: int | None = None):
    return [
        {k: v for k, v in m.items() if k != "nom_normalise"}
        for m in db.marches(produit_id)
    ]


@app.get("/prix")
def lister_prix(produit_id: int | None = None, marche_id: int | None = None):
    return db.prix(produit_id, marche_id)


@app.get("/webhook", response_class=PlainTextResponse)
def verifier_webhook(
    mode: str = Query("", alias="hub.mode"),
    token: str = Query("", alias="hub.verify_token"),
    challenge: str = Query("", alias="hub.challenge"),
):
    if mode == "subscribe" and WHATSAPP_VERIFY_TOKEN and token == WHATSAPP_VERIFY_TOKEN:
        return challenge
    raise HTTPException(status_code=403)


@app.post("/webhook")
async def recevoir_webhook(request: Request, taches: BackgroundTasks):
    corps = await request.body()
    if not whatsapp.signature_valide(corps, request.headers.get("X-Hub-Signature-256")):
        raise HTTPException(status_code=401)
    # Répondre 200 tout de suite : sinon Meta renvoie le message.
    for message in whatsapp.messages_entrants(json.loads(corps)):
        taches.add_task(bot.traiter, message)
    return {"ok": True}


@app.post("/webhook/gowa")
async def recevoir_webhook_gowa(request: Request, taches: BackgroundTasks):
    corps = await request.body()
    if not gowa.signature_valide(corps, request.headers.get("X-Hub-Signature-256")):
        raise HTTPException(status_code=401)
    for message in gowa.messages_entrants(json.loads(corps)):
        taches.add_task(bot.traiter, message)
    return {"ok": True}


@app.post(twilio_wa.CHEMIN_WEBHOOK)
async def recevoir_webhook_twilio(request: Request, taches: BackgroundTasks):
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


@app.get("/medias/{nom}")
def servir_media(nom: str):
    contenu = medias.lire(nom.removesuffix(".ogg"))
    if contenu is None:
        raise HTTPException(status_code=404)
    return Response(contenu, media_type="audio/ogg")
