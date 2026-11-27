import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone

import psycopg
from dotenv import load_dotenv

from collector.config import PRODUITS
from collector.sim import (
    ErreurSim,
    ResultatProduit,
    collecter_produit,
    normaliser,
    villes_et_marches,
)

BENIN = timezone(timedelta(hours=1))  # UTC+1, pas d'heure d'été


def upsert_ville(cur, nom: str) -> int:
    cur.execute(
        "insert into ville (nom) values (%s) on conflict (nom) do update set nom = excluded.nom returning id",
        (nom,),
    )
    return cur.fetchone()[0]


def upsert_marche(cur, nom: str, ville_id: int | None = None) -> int:
    cur.execute(
        """
        insert into marche (nom, nom_normalise, ville_id) values (%s, %s, %s)
        on conflict (nom_normalise) do update
            set ville_id = coalesce(excluded.ville_id, marche.ville_id)
        returning id
        """,
        (nom, normaliser(nom), ville_id),
    )
    return cur.fetchone()[0]


def upsert_produit(cur, res: ResultatProduit, avertissements: list[str]) -> int:
    cur.execute("select id, nom from produit where sim_id = %s", (res.sim_id,))
    ligne = cur.fetchone()
    if ligne:
        if ligne[1] != res.nom:
            avertissements.append(
                f"sim_id {res.sim_id} était {ligne[1]!r}, le SIM renvoie maintenant {res.nom!r}"
            )
        return ligne[0]
    cur.execute(
        """
        insert into produit (sim_id, nom, filiere_id)
        values (%s, %s, (select id from filiere where nom = %s))
        returning id
        """,
        (res.sim_id, res.nom, PRODUITS.get(res.nom)),
    )
    return cur.fetchone()[0]


def enregistrer(
    conn, collecte_id: int, jour, res: ResultatProduit, avertissements: list[str]
) -> int:
    inserees = 0
    with conn.transaction(), conn.cursor() as cur:
        for i, page in enumerate(res.pages, start=1):
            cur.execute(
                "insert into collecte_brute (collecte_id, produit_nom, page, payload) values (%s, %s, %s, %s)",
                (collecte_id, res.nom, i, json.dumps(page, ensure_ascii=False)),
            )
        produit_id = upsert_produit(cur, res, avertissements)
        for obs in res.observations:
            marche_id = upsert_marche(cur, obs.marche)
            cur.execute(
                """
                insert into observation_prix
                    (collecte_id, collecte_le, produit_id, marche_id, rang_carte, prix, source)
                values (%s, %s, %s, %s, %s, %s, 'SIM')
                on conflict do nothing
                """,
                (collecte_id, jour, produit_id, marche_id, obs.rang_carte, obs.prix),
            )
            inserees += cur.rowcount
    return inserees


def mettre_a_jour_referentiel(conn) -> None:
    with conn.transaction(), conn.cursor() as cur:
        for ville, marches in villes_et_marches().items():
            ville_id = upsert_ville(cur, ville)
            for nom in marches:
                upsert_marche(cur, nom, ville_id)


def essai_a_blanc() -> int:
    for nom in PRODUITS:
        try:
            res = collecter_produit(nom)
        except ErreurSim as e:
            print(f"[ERREUR] {e}")
            continue
        print(
            f"{res.nom} (sim_id {res.sim_id}) : {len(res.pages)} page(s), {len(res.observations)} prix"
        )
        for obs in res.observations:
            print(
                f"   carte {obs.rang_carte:>2}  {obs.marche:<35} {obs.prix:>9} FCFA/kg"
            )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Collecte quotidienne des prix du SIM Agricole"
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="affiche les prix sans écrire en base"
    )
    args = parser.parse_args()
    if args.dry_run:
        return essai_a_blanc()

    load_dotenv()
    jour = datetime.now(BENIN).date()
    avertissements: list[str] = []
    total, reussis = 0, 0
    statut = "echec"

    # prepare_threshold=None : compatible avec le pooler de connexions de Supabase.
    with psycopg.connect(
        os.environ["DATABASE_URL"], autocommit=True, prepare_threshold=None
    ) as conn:
        collecte_id = conn.execute(
            "insert into collecte default values returning id"
        ).fetchone()[0]
        try:
            try:
                mettre_a_jour_referentiel(conn)
            except ErreurSim as e:
                avertissements.append(
                    f"référentiel villes/marchés non mis à jour : {e}"
                )

            for nom in PRODUITS:
                try:
                    res = collecter_produit(nom)
                except ErreurSim as e:
                    avertissements.append(str(e))
                    continue
                total += enregistrer(conn, collecte_id, jour, res, avertissements)
                reussis += 1

            if reussis == 0:
                statut = "echec"
            elif reussis < len(PRODUITS) or avertissements:
                statut = "partiel"
            else:
                statut = "succes"
        except Exception as e:
            avertissements.append(f"erreur inattendue : {e!r}")
            raise
        finally:
            conn.execute(
                "update collecte set fin = now(), statut = %s, nb_lignes = %s, message = %s where id = %s",
                (statut, total, "\n".join(avertissements) or None, collecte_id),
            )
            print(
                f"collecte {collecte_id} du {jour} : {statut}, {total} ligne(s) ajoutée(s)"
            )
            for a in avertissements:
                print(f"  - {a}")

    return 1 if statut == "echec" else 0


if __name__ == "__main__":
    sys.exit(main())
