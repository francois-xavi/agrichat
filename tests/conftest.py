import os
import sys
from pathlib import Path

# Quality Guard ajoute src/ au chemin ; on fait de même pour un simple `pytest` en local.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

# app.config exige DATABASE_URL à l'import ; les tests unitaires n'ouvrent jamais la base.
os.environ.setdefault("DATABASE_URL", "postgresql://test:test@localhost:5432/test")
# Moteur IA coupé par défaut, quel que soit le .env local : les tests qui en ont besoin l'activent eux-mêmes.
os.environ["MOTEUR_VOCAL"] = "0"


def pytest_configure(config):
    """Déclare le marqueur utilisé par Quality Guard (évite l'avertissement en local)."""
    config.addinivalue_line(
        "markers",
        "integration: test qui dépend d'un service externe (API, base de données, réseau)",
    )
