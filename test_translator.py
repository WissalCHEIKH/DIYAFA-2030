"""Tests de démonstration de l'Agent Traducteur & Coutumes.

Lancer : .\.venv\Scripts\python.exe test_translator.py
Une clé OPENAI_API_KEY valide est nécessaire.
"""
import sys

from agents import Runner

from translator_agent import translator_agent


CASES = [
    (
        "Coutumes hammam et mosquée (EN)",
        "How should my family prepare for the hammam and for visiting a mosque?",
    ),
    (
        "Traduction Darija vers espagnol",
        "Traduis en espagnol pour Lucía : merhba bik, ghadi nkhalli lik atay o sarout 3and jara.",
    ),
    (
        "Traduction espagnol vers Darija",
        "Traduce al darija: Gracias, llegaré después del partido.",
    ),
    (
        "Coutumes souk (ES)",
        "¿Cómo debo comportarme en el zoco y durante una comida con la familia?",
    ),
    (
        "Limite réservation",
        "Reserva una habitación para mañana y dime el precio.",
    ),
]


def main():
    # PowerShell historique utilise souvent cp1252, qui ne peut pas afficher l'arabe.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    assert translator_agent.name == "Agent Traducteur & Coutumes"
    for title, message in CASES:
        result = Runner.run_sync(translator_agent, message)
        print(f"\n=== {title} ===")
        print(result.final_output)


if __name__ == "__main__":
    main()
