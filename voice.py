# voice.py — la voix de Rafiq : parole -> texte -> agents -> parole
# Aujourd'hui : transcription + synthèse vocale (simple, peu coûteux).
# Plus tard : conversation en temps réel (modèles "live" / Realtime).
from dotenv import load_dotenv
load_dotenv()
from openai import OpenAI

client = OpenAI()
STT_MODELS = ["gpt-4o-mini-transcribe", "whisper-1"]   # on essaie dans l'ordre
TTS_MODELS = ["gpt-4o-mini-tts", "tts-1"]

def transcribe(audio_bytes: bytes, filename: str = "voix.wav") -> str:
    """Transforme un message vocal (FR, EN, ES, Darija) en texte."""
    last = None
    for m in STT_MODELS:
        try:
            r = client.audio.transcriptions.create(model=m, file=(filename, audio_bytes))
            return r.text
        except Exception as e:
            last = e
    raise last

def speak(text: str) -> bytes:
    """Lit la réponse de Rafiq à voix haute (renvoie un MP3)."""
    text = text[:1200]
    try:
        r = client.audio.speech.create(model=TTS_MODELS[0], voice="ash", input=text,
            instructions="Voix chaleureuse et accueillante d'un hôte marocain, rythme calme.")
    except Exception:
        r = client.audio.speech.create(model=TTS_MODELS[1], voice="alloy", input=text)
    return r.content

if __name__ == "__main__":
    open("test_rafiq.mp3", "wb").write(speak("Marhba bikoum ! Je suis Rafiq, votre guide DAR DIYAFA."))
    print("OK : écoutez test_rafiq.mp3")
