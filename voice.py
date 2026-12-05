"""Parole ↔ texte pour Rafiq."""
import re

from dotenv import load_dotenv
load_dotenv()
from openai import OpenAI

client = OpenAI()
STT_MODELS = ["gpt-4o-mini-transcribe", "whisper-1"]
TTS_MODELS = ["gpt-4o-mini-tts", "tts-1"]
STT_HINT = (
    "DAR DIYAFA, Rafiq, Darija, Maroc, Casablanca, Maârif, Rabat, Marrakech, Fès, "
    "hammam, souk, tajine, merhba, atay, sarout, Khadija, Lucía."
)

def transcribe(audio_bytes: bytes, filename: str = "voix.wav") -> str:
    """Transforme un message vocal (FR, EN, ES, Darija) en texte."""
    if not audio_bytes:
        raise ValueError("Enregistrement audio vide.")
    last = None
    for m in STT_MODELS:
        try:
            r = client.audio.transcriptions.create(
                model=m, file=(filename, audio_bytes), prompt=STT_HINT
            )
            return r.text.strip()
        except Exception as e:
            last = e
    raise last


def clean_for_speech(text: str) -> str:
    """Retire le balisage Markdown pour une lecture orale plus naturelle."""
    text = re.sub(r"!\[([^\]]*)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"[*_#>|~]", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def speak(text: str) -> bytes:
    """Lit la réponse de Rafiq à voix haute (renvoie un MP3)."""
    text = clean_for_speech(text)[:1200]
    if not text:
        raise ValueError("Texte vide : rien à lire.")
    try:
        r = client.audio.speech.create(model=TTS_MODELS[0], voice="ash", input=text,
            instructions="Voix chaleureuse et accueillante de Rafiq, rythme calme et naturel.")
    except Exception:
        r = client.audio.speech.create(model=TTS_MODELS[1], voice="alloy", input=text)
    return r.content

if __name__ == "__main__":
    open("test_rafiq.mp3", "wb").write(speak("Marhba bikoum ! Je suis Rafiq, votre guide DAR DIYAFA."))
    print("OK : écoutez test_rafiq.mp3")
