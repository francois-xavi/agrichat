from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app.config import DATABASE_URL, MARCHES_PREFERES

pool = ConnectionPool(
    DATABASE_URL,
    min_size=1,
    max_size=5,
    open=False,
    kwargs={"autocommit": True, "prepare_threshold": None, "row_factory": dict_row},
)

_COLONNES_PRIX = """
    produit_id, sim_id, produit, marche_id, marche, ville, collecte_le, source,
    prix_reference, prix_min, prix_max, nb_observations, unite
"""


def produits() -> list[dict]:
    with pool.connection() as conn:
        return conn.execute(
            "select distinct produit_id, sim_id, produit from prix_actuel order by produit"
        ).fetchall()


def marches(produit_id: int | None = None) -> list[dict]:
    with pool.connection() as conn:
        return conn.execute(
            """
            select distinct pa.marche_id, pa.marche, pa.ville, m.nom_normalise
            from prix_actuel pa join marche m on m.id = pa.marche_id
            where %(p)s::int is null or pa.produit_id = %(p)s
            order by pa.marche
            """,
            {"p": produit_id},
        ).fetchall()


def marches_menu(produit_id: int, limite: int = 10) -> list[dict]:
    liste = marches(produit_id)
    rang = {nom: i for i, nom in enumerate(MARCHES_PREFERES)}
    liste.sort(key=lambda m: (rang.get(m["nom_normalise"], len(rang)), m["marche"]))
    return liste[:limite]


def prix(produit_id: int | None = None, marche_id: int | None = None) -> list[dict]:
    with pool.connection() as conn:
        return conn.execute(
            f"""
            select {_COLONNES_PRIX} from prix_actuel
            where (%(p)s::int is null or produit_id = %(p)s)
              and (%(m)s::int is null or marche_id = %(m)s)
            order by produit, marche
            """,
            {"p": produit_id, "m": marche_id},
        ).fetchall()


def ping() -> bool:
    with pool.connection() as conn:
        return conn.execute("select 1 as ok").fetchone()["ok"] == 1
