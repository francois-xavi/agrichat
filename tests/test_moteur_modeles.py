from app.moteur.modeles import ErreurMoteur, Langue


def test_langues_ont_le_code_iso():
    assert Langue.FRANCAIS == "fr"
    assert Langue.YORUBA == "yo"
    assert Langue("yo") is Langue.YORUBA


def test_erreur_moteur_est_une_exception():
    assert issubclass(ErreurMoteur, Exception)
