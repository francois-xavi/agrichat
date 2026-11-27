"""Copie toutes les données d'une base vers une autre (ex. Supabase -> serveur iSHEERO).

Usage : python db/migrer.py <URL_SOURCE> <URL_CIBLE>
La cible doit être vide ; le schéma y est créé s'il manque. Les identifiants sont conservés.
"""

import sys
from pathlib import Path

import psycopg
from psycopg import sql

# Ordre imposé par les clés étrangères.
TABLES = [
    "departement",
    "ville",
    "marche",
    "filiere",
    "produit",
    "collecte",
    "collecte_brute",
    "observation_prix",
]
SCHEMA = Path(__file__).with_name("schema.sql")


def tables_existantes(conn) -> set[str]:
    rows = conn.execute(
        "select table_name from information_schema.tables where table_schema = 'public'"
    ).fetchall()
    return {r[0] for r in rows}


def compter(conn, table: str) -> int:
    return conn.execute(
        sql.SQL("select count(*) from {}").format(sql.Identifier(table))
    ).fetchone()[0]


def colonnes(conn, table: str) -> sql.Composed:
    rows = conn.execute(
        """
        select column_name from information_schema.columns
        where table_schema = 'public' and table_name = %s order by ordinal_position
        """,
        (table,),
    ).fetchall()
    return sql.SQL(", ").join(sql.Identifier(r[0]) for r in rows)


def main(source_url: str, cible_url: str) -> int:
    with psycopg.connect(source_url, prepare_threshold=None) as src, psycopg.connect(
        cible_url, prepare_threshold=None
    ) as dst:
        manquantes = set(TABLES) - tables_existantes(src)
        if manquantes:
            print(f"source incomplète, tables absentes : {sorted(manquantes)}")
            return 1

        presentes = tables_existantes(dst)
        if not presentes & set(TABLES):
            print("cible vide : création du schéma")
            dst.execute(SCHEMA.read_text(encoding="utf-8"))
        elif set(TABLES) - presentes:
            print(
                f"cible partielle, tables absentes : {sorted(set(TABLES) - presentes)}"
            )
            return 1
        elif compter(dst, "collecte") or compter(dst, "observation_prix"):
            print("la cible contient déjà des collectes : migration annulée")
            return 1

        # Une seule transaction : en cas d'erreur, la cible reste telle quelle.
        dst.execute(
            sql.SQL("truncate {} restart identity cascade").format(
                sql.SQL(", ").join(map(sql.Identifier, TABLES))
            )
        )
        for table in TABLES:
            t, cols = sql.Identifier(table), colonnes(dst, table)
            # COPY FROM écrit les id fournis, même pour une colonne generated always.
            with src.cursor().copy(
                sql.SQL("copy {} ({}) to stdout").format(t, cols)
            ) as sortie, dst.cursor().copy(
                sql.SQL("copy {} ({}) from stdin").format(t, cols)
            ) as entree:
                for bloc in sortie:
                    entree.write(bloc)
            dst.execute(
                sql.SQL(
                    "select setval(pg_get_serial_sequence({}, 'id'), "
                    "coalesce(max(id), 1), max(id) is not null) from {}"
                ).format(sql.Literal(table), t)
            )

        ecarts = []
        for table in TABLES:
            n_src, n_dst = compter(src, table), compter(dst, table)
            print(f"  {table:<17} {n_src:>7} -> {n_dst:>7}")
            if n_src != n_dst:
                ecarts.append(table)
        if ecarts:
            dst.rollback()
            print(f"écart de comptage sur {ecarts} : migration annulée")
            return 1
        dst.commit()
    print("migration terminée")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1], sys.argv[2]))
