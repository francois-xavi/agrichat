import math
import shutil
import struct
import subprocess
import wave
from io import BytesIO

import pytest

from app.moteur import audio
from app.moteur.modeles import ErreurMoteur


def faux_ffmpeg(monkeypatch, code=0, sortie=b"audio", erreur=None):
    """Remplace subprocess.run et mémorise l'appel (arguments, entrée)."""
    appels = []

    def faux_run(arguments, **options):
        appels.append((arguments, options["input"]))
        if erreur:
            raise erreur
        return subprocess.CompletedProcess(arguments, code, sortie, b"detail")

    monkeypatch.setattr(audio.subprocess, "run", faux_run)
    return appels


def test_mp3_arguments_et_sortie(monkeypatch):
    appels = faux_ffmpeg(monkeypatch, sortie=b"mp3")
    assert audio.vers_mp3_16k(b"note") == b"mp3"
    arguments, entree = appels[0]
    assert entree == b"note"
    assert arguments[0] == "ffmpeg"
    assert arguments[arguments.index("-ar") + 1] == "16000"
    assert arguments[arguments.index("-f") + 1] == "mp3"


def test_ogg_opus_conteneur_reconnu_par_ffmpeg(monkeypatch):
    appels = faux_ffmpeg(monkeypatch, sortie=b"OggS")
    assert audio.vers_ogg_opus(b"wav") == b"OggS"
    arguments = appels[0][0]
    assert "s16le" not in arguments
    assert "libopus" in arguments


def test_ogg_opus_pcm_brut_declare_son_format(monkeypatch):
    appels = faux_ffmpeg(monkeypatch)
    audio.vers_ogg_opus(b"pcm", brut_pcm_16_bits=True)
    arguments = appels[0][0]
    assert arguments.index("s16le") < arguments.index("-i")
    assert arguments[arguments.index("-ar") + 1] == "24000"


@pytest.mark.parametrize(
    "options",
    [
        {"erreur": FileNotFoundError()},
        {"erreur": subprocess.TimeoutExpired("ffmpeg", 60)},
        {"code": 1},
        {"sortie": b""},
    ],
)
def test_echecs_ffmpeg_deviennent_erreur_moteur(monkeypatch, options):
    faux_ffmpeg(monkeypatch, **options)
    with pytest.raises(ErreurMoteur):
        audio.vers_mp3_16k(b"note")


def wav_une_seconde() -> bytes:
    tampon = BytesIO()
    with wave.open(tampon, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(24000)
        w.writeframes(
            b"".join(
                struct.pack("<h", int(8000 * math.sin(i / 20))) for i in range(24000)
            )
        )
    return tampon.getvalue()


@pytest.mark.integration
@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg absent")
def test_conversions_avec_le_vrai_ffmpeg():
    wav = wav_une_seconde()
    assert audio.vers_ogg_opus(wav).startswith(b"OggS")
    assert len(audio.vers_mp3_16k(wav)) > 100
    brut = wav[44:]  # échantillons sans l'en-tête wav
    assert audio.vers_ogg_opus(brut, brut_pcm_16_bits=True).startswith(b"OggS")
