# Session 01 · Agriculture · Prix des marchés agricoles sur WhatsApp

## Le cas d'usage en une phrase

Pour une petite productrice de maïs qui ne sait pas, au moment de vendre, si l'offre reçue est juste, notre solution lui donne sur WhatsApp les prix à jour de son produit sur les marchés du Bénin, ce qui lui permet de décider de vendre, négocier ou attendre.

## Le problème de départ

Femi, productrice de maïs et de soja à Kétou (persona issue du cadrage de l'équipe, à valider sur le terrain), ne sait pas, au moment de vendre, si l'offre reçue est juste. Les prix des marchés sont publiés par le SIM Agricole harmonisé du Bénin, mais sur un site web, en français et à l'écrit.

## Ce que fait la solution

1. **Collecte quotidienne** des prix publiés par le SIM Agricole (simagricole-harmonise.bj), conservés avec leur date et leur source.
2. **API** qui sert le dernier prix connu par produit et par marché (`/produits`, `/marches`, `/prix`).
3. **Chatbot WhatsApp** : l'utilisateur choisit un produit puis un marché, et reçoit le prix, la fourchette observée, la source et la date. Les chiffres viennent uniquement de la base, jamais d'un modèle d'IA.

À venir : questions et réponses vocales en yoruba (transcription, extraction du produit et du marché, synthèse vocale).

## Architecture

```
SIM Agricole ──(collecte quotidienne)──> PostgreSQL (Supabase) ──> API FastAPI ──> WhatsApp
                                          vue prix_actuel                       Meta Cloud API
                                                                                ou GOWA (WhatsApp Web)
```

- `frontend/` : squelette d'interface React, TypeScript et Vite (à développer).
- `backend/src/collector/` : collecte des prix. L'API du SIM n'est pas documentée : recherche par nom exact de produit, pagination, filtre `market=` inutilisable, identifiant produit tiré de l'URL de l'image.
- `backend/src/app/` : API FastAPI, bot (`bot.py`), gabarits de réponse (`gabarits.py`), canaux WhatsApp `whatsapp.py` (Meta) et `gowa.py`.
- `backend/db/schema.sql` : schéma PostgreSQL portable ; `backend/db/supabase.sql` : réglages propres à Supabase (RLS) ; `backend/db/migrer.py` : copie d'une base vers une autre (ex. Supabase vers un serveur iSHEERO).
- `backend/tests/` : tests unitaires du backend.

## Lancer le projet

Prérequis : Python 3.12+ (CI en 3.14), une base PostgreSQL (Supabase ou locale).

```bash
cd 01-agriculture/backend
python -m venv .venv && .venv/Scripts/activate      # Linux/macOS : source .venv/bin/activate
pip install -r requirements.txt
cd ..
cp .env.example .env                                 # puis renseigner DATABASE_URL
psql "$DATABASE_URL" -f backend/db/schema.sql         # une seule fois ; sur Supabase, aussi backend/db/supabase.sql
```

Depuis `01-agriculture/backend/`, avec `src` dans le chemin Python :

```bash
PYTHONPATH=src python -m collector.collect --dry-run   # affiche les prix sans écrire
PYTHONPATH=src python -m collector.collect             # collecte et enregistre
PYTHONPATH=src uvicorn app.main:app --reload           # API sur http://localhost:8000/docs
PYTHONPATH=src pytest                                  # tests unitaires, sans base ni réseau (pip install pytest)
```

Sous PowerShell, remplacer `PYTHONPATH=src` par `$env:PYTHONPATH="src";` en début de ligne.

Pour lancer le front séparément, depuis la racine du dépôt : `cd 01-agriculture/frontend`, `npm ci`, puis `npm run dev`.

### Bot WhatsApp avec GOWA (Docker)

```bash
cd 01-agriculture
docker compose -f docker-compose.bot.yml up -d --build
```

Puis ouvrir http://localhost:3000 (identifiants `GOWA_BASIC_AUTH` du `.env`), ajouter un appareil et scanner le QR code avec le téléphone de la puce dédiée. GOWA n'est pas officiel : utiliser un numéro dédié, jamais un numéro personnel.

### Serveur autonome (PostgreSQL + API)

```bash
cd 01-agriculture
docker compose up -d                                  # POSTGRES_PASSWORD dans .env
docker compose run --rm collecte                      # à placer dans le crontab du serveur
```

## Déploiement de la démo

- Base : Supabase. API : Render (Docker, *Root Directory* `01-agriculture`, variable `DATABASE_URL`).
- Collecte quotidienne : workflow GitHub Actions, aujourd'hui hébergé sur le dépôt de développement (le dossier `.github/` de ce dépôt est réservé au contrôle qualité).

## Structure

```
frontend/    squelette d'interface React / Vite
backend/src/ code API, bot WhatsApp et collecte (contrôlé par Quality Guard)
backend/tests/ tests pytest (contrôlés)
backend/db/  schéma SQL et script de migration
backend/     Dockerfile et dépendances Python
```

## Démo

[Lien vers la vidéo ou les captures, et la présentation de la plénière du 28 novembre 2026]
