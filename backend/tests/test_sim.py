from decimal import Decimal

import pytest

from collector import sim


def carte(nom, image_id, marches):
    return {
        "product": {"name": nom, "image": f"https://exemple/product-image/{image_id}"},
        "markets": [{"name": n, "price": p} for n, p in marches],
    }


def page(cartes, derniere=1):
    return {"data": cartes, "pagination": {"last_page": derniere}}


def test_normaliser():
    assert sim.normaliser("  Marché de  Bembèrèkè ") == "MARCHE DE BEMBEREKE"


def test_collecte_filtre_nom_exact_et_prix_invalides(monkeypatch):
    reponses = {
        1: page(
            [
                carte(
                    "Maïs Grain Sec",
                    15797,
                    [(" Marché de X", "461.98"), ("Marché de Y", "0")],
                ),
                carte("Maïs Grain Sec Blanc", 99, [("Marché de Z", "100")]),
            ],
            derniere=2,
        ),
        2: {"message": "Aucun produit trouvé"},
    }
    monkeypatch.setattr(sim, "_get", lambda chemin, params: reponses[params["page"]])
    monkeypatch.setattr(sim, "PAUSE_ENTRE_APPELS_S", 0)
    monkeypatch.setattr(sim.time, "sleep", lambda s: None)

    r = sim.collecter_produit("Maïs Grain Sec")
    assert r.sim_id == 15797
    assert r.observations == [sim.Observation(0, "Marché de X", Decimal("461.98"))]


def test_collecte_sans_resultat(monkeypatch):
    monkeypatch.setattr(
        sim, "_get", lambda chemin, params: {"message": "Aucun produit trouvé"}
    )
    with pytest.raises(sim.ErreurSim):
        sim.collecter_produit("Inconnu")


def test_collecte_refuse_plusieurs_identifiants(monkeypatch):
    cartes = [carte("Soja", 1, [("A", "10")]), carte("Soja", 2, [("B", "20")])]
    monkeypatch.setattr(sim, "_get", lambda chemin, params: page(cartes))
    with pytest.raises(sim.ErreurSim, match="plusieurs identifiants"):
        sim.collecter_produit("Soja")
