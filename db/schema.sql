-- PostgreSQL standard (12 ou plus), sans rien de propre à Supabase : voir supabase.sql.
-- Règle : on n'efface jamais, on ajoute des lignes datées.

create table departement (
    id   smallint generated always as identity primary key,
    nom  text not null unique
);

create table ville (
    id              integer generated always as identity primary key,
    nom             text not null unique,
    departement_id  smallint references departement (id)
);

create table marche (
    id             integer generated always as identity primary key,
    nom            text not null,
    nom_normalise  text not null unique,  -- sans accents, espaces réduits, majuscules
    ville_id       integer references ville (id),
    frequence      text
);

create table filiere (
    id   smallint generated always as identity primary key,
    nom  text not null unique
);

create table produit (
    id          integer generated always as identity primary key,
    sim_id      integer not null unique,  -- numéro de product-image/<id> côté SIM
    nom         text not null,
    filiere_id  smallint references filiere (id)
);

create table collecte (
    id         bigint generated always as identity primary key,
    debut      timestamptz not null default now(),
    fin        timestamptz,
    statut     text not null default 'en_cours'
               check (statut in ('en_cours', 'succes', 'partiel', 'echec')),
    nb_lignes  integer not null default 0,
    message    text
);

-- Réponses brutes de l'API, gardées pour pouvoir réinterpréter les cartes plus tard.
create table collecte_brute (
    id           bigint generated always as identity primary key,
    collecte_id  bigint not null references collecte (id),
    produit_nom  text not null,
    page         smallint not null,
    payload      jsonb not null,
    created_at   timestamptz not null default now()
);

-- Le SIM renvoie plusieurs cartes pour un même produit, et un marché peut y
-- apparaître plusieurs fois avec des prix différents, sans date de relevé.
-- rang_carte garde l'ordre de la carte dans la réponse de l'API.
create table observation_prix (
    id           bigint generated always as identity primary key,
    collecte_id  bigint not null references collecte (id),
    collecte_le  date not null,
    produit_id   integer not null references produit (id),
    marche_id    integer not null references marche (id),
    rang_carte   smallint not null,
    prix         numeric(10, 2) not null check (prix > 0),
    unite        text not null default 'FCFA/kg',
    source       text not null check (source in ('SIM', 'FACTICE')),
    created_at   timestamptz not null default now(),
    unique (produit_id, marche_id, collecte_le, source, rang_carte)
);

create index observation_prix_recherche
    on observation_prix (produit_id, marche_id, collecte_le desc);

-- Prix à citer : dernier jour collecté, SIM préféré à FACTICE ce jour-là.
-- prix_reference = carte la mieux classée par le SIM (hypothèse à valider) ;
-- prix_min / prix_max montrent l'écart entre les cartes du même jour.
create view prix_actuel as
with dernier as (
    select distinct on (produit_id, marche_id)
           produit_id, marche_id, collecte_le, source
    from observation_prix
    order by produit_id, marche_id, collecte_le desc, (source = 'SIM') desc
)
select d.produit_id,
       p.sim_id,
       p.nom                                          as produit,
       d.marche_id,
       m.nom                                          as marche,
       v.nom                                          as ville,
       d.collecte_le,
       d.source,
       (array_agg(o.prix order by o.rang_carte))[1]   as prix_reference,
       min(o.prix)                                    as prix_min,
       max(o.prix)                                    as prix_max,
       count(*)                                       as nb_observations,
       'FCFA/kg'                                      as unite
from dernier d
join observation_prix o using (produit_id, marche_id, collecte_le, source)
join produit p on p.id = d.produit_id
join marche m  on m.id = d.marche_id
left join ville v on v.id = m.ville_id
group by d.produit_id, p.sim_id, p.nom, d.marche_id, m.nom, v.nom, d.collecte_le, d.source;

insert into filiere (nom) values
    ('Arachide'), ('Caille'), ('Igname'), ('Poulet'), ('Soja'),
    ('Palmier à Huile'), ('Maïs'), ('Mil'), ('Niébé'), ('Pintade');
