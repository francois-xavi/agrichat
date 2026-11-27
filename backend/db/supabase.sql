-- À exécuter sur Supabase seulement, après schema.sql. Inutile sur un PostgreSQL classique.
-- Supabase publie le schéma public via une API REST : sans politique RLS, elle ne voit rien.
-- Le backend et la collecte passent par une connexion PostgreSQL directe, non concernée.
alter table departement      enable row level security;
alter table ville            enable row level security;
alter table marche           enable row level security;
alter table filiere          enable row level security;
alter table produit          enable row level security;
alter table collecte         enable row level security;
alter table collecte_brute   enable row level security;
alter table observation_prix enable row level security;

-- Sans cette option, la vue contournerait la RLS (PostgreSQL 15 ou plus).
alter view prix_actuel set (security_invoker = true);
