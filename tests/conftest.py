import os
import sys
from pathlib import Path

# Quality Guard ajoute src/ au chemin ; on fait de même pour un simple `pytest` en local.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

# app.config exige DATABASE_URL à l'import ; les tests unitaires n'ouvrent jamais la base.
os.environ.setdefault("DATABASE_URL", "postgresql://test:test@localhost:5432/test")
