# Session 01 · Agriculture · Prix des marchés agricoles sur WhatsApp

## Le cas d'usage en une phrase

Pour une petite productrice de maïs qui ne sait pas, au moment de vendre, si l'offre reçue est juste, notre solution lui donne sur WhatsApp les prix à jour de son produit sur les marchés du Bénin, ce qui lui permet de décider de vendre, négocier ou attendre.

## Le problème de départ

Femi, productrice de maïs et de soja à Kétou (persona issue du cadrage de l'équipe, à valider sur le terrain), ne sait pas, au moment de vendre, si l'offre reçue est juste. Les prix des marchés sont publiés par le SIM Agricole harmonisé du Bénin, mais sur un site web, en français et à l'écrit.

## Ce que fait la solution

1. **Collecte quotidienne** des prix publiés par le SIM Agricole (simagricole-harmonise.bj), conservés avec leur date et leur source.
2. **API** qui sert le dernier prix connu par produit et par marché (`/produits`, `/marches`, `/prix`).
3. **Chatbot WhatsApp** : l'utilisateur choisit un produit puis une ville (menus numérotés), et reçoit le prix, la fourchette observée, la source et la date.
4. **Notes vocales en français ou en yoruba** : le moteur IA comprend la langue, le produit et la ville, puis répond par écrit et à l'oral. Si la note n'est pas comprise, le bot propose le menu.

Les chiffres viennent uniquement de la base, jamais d'un modèle d'IA : les modèles comprennent la demande et prononcent la réponse, le texte vient d'un gabarit.

## Architecture

```
SIM Agricole ──(collecte quotidienne)──> PostgreSQL (Supabase) ──> API FastAPI ──> WhatsApp
                                          vue prix_actuel             │           GOWA (WhatsApp Web),
                                                                      │           Meta Cloud API ou Twilio
                                                       moteur vocal ──┤
                                                                      ├── Gemini (langue, produit, ville, voix FR)
                                                                      └── serveur GPU Kaggle (yoruba : STT, TTS)
```

- `src/collector/` : collecte des prix. L'API du SIM n'est pas documentée : recherche par nom exact de produit, pagination, filtre `market=` inutilisable, identifiant produit tiré de l'URL de l'image.
- `src/app/` : API FastAPI (`main.py`), bot (`bot.py`), gabarits de réponse (`gabarits.py`), canaux WhatsApp `gowa.py`, `whatsapp.py` (Meta) et `twilio_wa.py`.
- `src/app/moteur/` : moteur vocal (voir plus bas).
- `db/schema.sql` : schéma PostgreSQL portable ; `db/supabase.sql` : réglages propres à Supabase (RLS) ; `db/migrer.py` : copie d'une base vers une autre (ex. Supabase vers un serveur iSHEERO).
- `notebooks/serveur-stt-tts.ipynb` : serveur GPU yoruba à lancer sur Kaggle (exposé par ngrok).
- `frontend/` : site web React, TypeScript et Vite (maquette sur données d'exemple, hors Quality Guard).

### Moteur vocal (`src/app/moteur/`)

Point d'entrée : `pipeline.repondre(note)`, appelé par `bot.repondre_note_vocale` quand `MOTEUR_VOCAL=1`.

| Étape | Fichier | Modèle |
|---|---|---|
| Conversion ogg vers mp3 | `audio.py` | ffmpeg, sans IA |
| Langue de la note ; en français, produit et ville | `routeur.py` | Gemini (`GEMINI_MODELES_LLM`) |
| Transcription yoruba | `serveur_gpu.py` | NCAIR1/Yoruba-ASR, GPU Kaggle |
| Produit et ville dans la transcription | `nlu.py` | Gemini |
| Rapprochement avec la base, prix | `nlu.py`, `db.py` | sans IA |
| Texte de la réponse | `gabarits.py` | sans IA |
| Phrase yoruba (prix en toutes lettres, vérifiée) | `redaction.py` | Gemini |
| Voix française | `tts_francais.py` | Gemini TTS (`GEMINI_MODELES_TTS`) |
| Voix yoruba | `serveur_gpu.py` | OmniVoice yoruba, GPU Kaggle |

Tous les appels Gemini passent par `llm.py` : si un modèle est saturé, le suivant de la liste prend le relais. En cas d'échec, le bot retombe sur le menu (note incomprise) ou envoie le texte sans audio (voix indisponible).

## Lancer le projet

Prérequis : Python 3.12+ (CI en 3.14), une base PostgreSQL (Supabase ou locale).

```bash
cd 01-agriculture
python -m venv .venv && .venv/Scripts/activate      # Linux/macOS : source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                                 # puis renseigner DATABASE_URL
psql "$DATABASE_URL" -f db/schema.sql                # une seule fois ; sur Supabase, aussi db/supabase.sql
```

Depuis `01-agriculture/`, avec `src` dans le chemin Python :

```bash
PYTHONPATH=src python -m collector.collect --dry-run   # affiche les prix sans écrire
PYTHONPATH=src python -m collector.collect             # collecte et enregistre
PYTHONPATH=src uvicorn app.main:app --reload           # API sur http://localhost:8000/docs
pytest                                                 # tests unitaires, sans base ni réseau (pip install pytest)
```

Sous PowerShell, remplacer `PYTHONPATH=src` par `$env:PYTHONPATH="src";` en début de ligne.

Site web : `cd 01-agriculture/frontend`, `npm ci`, puis `npm run dev`.

### Bot WhatsApp avec GOWA (Docker)

```bash
docker compose -f docker-compose.bot.yml up -d --build
```

Le fichier lance deux conteneurs sur la même machine : GOWA (connexion WhatsApp) et l'API (bot). Ils partagent le dossier des notes vocales, l'API appelle GOWA en `http://gowa:3000`.

Puis ouvrir http://localhost:3000 (identifiants `GOWA_BASIC_AUTH` du `.env`), ajouter un appareil et scanner le QR code avec le téléphone de la puce dédiée. GOWA n'est pas officiel : utiliser un numéro dédié, jamais un numéro personnel. Sur un serveur distant, passer par un tunnel SSH (`ssh -L 3000:localhost:3000 …`) : l'interface n'est pas exposée sur internet.

Pour les notes vocales : `MOTEUR_VOCAL=1`, `GEMINI_API_KEY`, et pour le yoruba le notebook Kaggle lancé (`KAGGLE_API_URL`, `KAGGLE_API_KEY`).

### Serveur autonome (PostgreSQL + API)

```bash
docker compose up -d                                  # POSTGRES_PASSWORD dans .env
docker compose run --rm collecte                      # à placer dans le crontab du serveur
```

## Routes de l'API

Documentation interactive : `/docs` (Swagger) ou `/redoc`.

| Route | Rôle |
|---|---|
| `GET /health` | état de l'API et de la base |
| `GET /produits` | produits qui ont un prix collecté |
| `GET /marches?produit_id=` | marchés qui ont un prix (pour un produit) |
| `GET /prix?produit_id=&marche_id=` | dernier prix : référence, min, max, unité, date de collecte, source |
| `GET/POST /webhook` | webhook Meta Cloud API |
| `POST /webhook/gowa` | webhook GOWA |
| `POST /webhook/twilio` | webhook Twilio |
| `GET /medias/{clé}.ogg` | réponse vocale publiée 15 min pour Twilio |

Les webhooks refusent tout message non signé (401).

## Variables d'environnement

Voir `.env.example` (jamais de vraie valeur dans le dépôt).

| Variable | Usage |
|---|---|
| `DATABASE_URL` | base PostgreSQL (obligatoire) |
| `WHATSAPP_FOURNISSEUR` | `gowa`, `meta` ou `twilio` (`docker-compose.bot.yml` force `gowa`) |
| `GOWA_BASIC_AUTH`, `GOWA_WEBHOOK_SECRET` | interface et signature GOWA |
| `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_VERIFY_TOKEN`, `WHATSAPP_APP_SECRET` | Meta Cloud API |
| `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_WHATSAPP_FROM`, `URL_PUBLIQUE` | Twilio |
| `MOTEUR_VOCAL` | `1` pour répondre aux notes vocales, sinon menu |
| `GEMINI_API_KEY`, `GEMINI_MODELES_LLM`, `GEMINI_MODELES_TTS`, `GEMINI_VOIX_TTS` | Gemini |
| `KAGGLE_API_URL`, `KAGGLE_API_KEY` | serveur GPU yoruba (même valeur que `SERVER_API_KEY` du notebook) |
| `CORS_ORIGINS` | origines autorisées pour le site web |

## Déploiement de la démo

- Base : Supabase.
- API publique (`/prix`, `/produits`, `/marches`) : Render (Docker, variable `DATABASE_URL`). Render s'endort sans trafic et n'a pas de disque permanent : il ne convient pas à GOWA.
- Bot WhatsApp (GOWA + API) : `docker-compose.bot.yml` sur une machine allumée en continu (PC de démo, serveur Dokploy ou serveur iSHEERO), avec un volume permanent pour la session WhatsApp.
- Serveur GPU yoruba : notebook Kaggle (session de 12 h au plus, à relancer avant la démo).
- Collecte quotidienne : workflow GitHub Actions, aujourd'hui hébergé sur le dépôt de développement (le dossier `.github/` de ce dépôt est réservé au contrôle qualité).

## Structure

```
src/         code de la solution (contrôlé par Quality Guard)
tests/       tests pytest (contrôlés)
db/          schéma SQL et script de migration
notebooks/   serveur GPU yoruba pour Kaggle (non contrôlé)
frontend/    site web React / Vite (non contrôlé)
docs/        présentation, captures (non contrôlés)
```

## Démo

[Lien vers la vidéo ou les captures, et la présentation de la plénière du 28 novembre 2026]
