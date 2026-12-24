"""Benchmark reproductible du temps de réponse de JardinBot (mode recherche).

Usage: python benchmark_reponses.py
Ce script ne mesure PAS mT5 si les poids ne sont pas installés.
"""
import json
import statistics
import time
from pathlib import Path

from jardinbot_engine import Engine

QUESTIONS = {
    "fr": "Quand arroser une plante en pot ?",
    "en": "When should I water a container plant?",
    "ar": "متى يجب سقي النباتات في الأصص؟",
    "es": "¿Cuándo debo regar una planta en maceta?",
    "de": "Wann sollte ich eine Topfpflanze gießen?",
}


def main():
    start = time.perf_counter()
    engine = Engine(Path(__file__).resolve().parent)
    setup_ms = (time.perf_counter() - start) * 1000
    samples = []
    for language, question in QUESTIONS.items():
        for iteration in range(5):
            t0 = time.perf_counter()
            answer = engine.answer(question, language, mode="retrieval")
            elapsed_ms = (time.perf_counter() - t0) * 1000
            samples.append({
                "langue": language,
                "iteration": iteration + 1,
                "ms": round(elapsed_ms, 2),
                "mode": answer.mode,
                "reponse_trouvee": answer.mode == "retrieval",
            })
    values = [item["ms"] for item in samples]
    report = {
        "mode": "retrieval",
        "avertissement": "Mesure locale du moteur de recherche, pas de la génération mT5.",
        "initialisation_ms": round(setup_ms, 2),
        "moyenne_ms": round(statistics.mean(values), 2),
        "mediane_ms": round(statistics.median(values), 2),
        "max_ms": round(max(values), 2),
        "echantillons": samples,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
