"""Localisation légère des réponses affichées dans le panneau Rafiq."""
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
_client = OpenAI()


def in_darija(text, user_msg):
    """Retourne text en Darija, dans l'écriture employée par l'hôte.

    Une seule requête est faite : le modèle conserve le texte s'il est déjà en Darija,
    ainsi que les nombres, prix en DH et emojis. En cas de problème, la réponse initiale
    reste affichable.
    """
    try:
        response = _client.chat.completions.create(
            model="gpt-4o-mini",
            temperature=0,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Transforme le texte fourni en Darija marocain. Si le texte est déjà "
                        "en Darija, renvoie-le exactement. Utilise l'alphabet arabe si le "
                        "message de l'hôte contient de l'arabe, sinon une translittération "
                        "latine Darija. Ne renvoie que la réponse, sans préambule ni traduction. "
                        "Conserve strictement les chiffres, les prix en DH, les noms et les emojis."
                    ),
                },
                {
                    "role": "user",
                    "content": "Message hôte :\n" + user_msg + "\n\nTexte à convertir :\n" + text,
                },
            ],
        )
        return (response.choices[0].message.content or text).strip()
    except Exception:
        return text
