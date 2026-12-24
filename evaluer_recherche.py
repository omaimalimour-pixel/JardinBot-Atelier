"""Évalue la recherche seule sur le CSV de test du membre 1."""

import argparse
import csv
import io
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

from jardinbot_engine import Engine


def words(text):
    normalized = unicodedata.normalize("NFKC", text).casefold()
    return Counter(re.findall(r"[^\W_]+", normalized))


def lexical_f1(prediction, reference):
    predicted, expected = words(prediction), words(reference)
    size = sum(predicted.values()) + sum(expected.values())
    return 2 * sum((predicted & expected).values()) / size if size else 0.0


def evaluate(project, archive):
    with ZipFile(archive) as source:
        data = list(csv.DictReader(io.StringIO(source.read("dataset_test.csv").decode("utf-8-sig"))))
    if not data or any(row.get("split") != "test" for row in data):
        raise ValueError("L’archive doit contenir le jeu Test du membre 1.")

    scope_path = project / "data" / "evaluation_portee_test.csv"
    with scope_path.open(newline="", encoding="utf-8-sig") as source:
        reviewed = {row["original_id"]: row for row in csv.DictReader(source)}
    allowed_scopes = {"in_scope", "adjacent", "out_of_scope"}
    identifiers = {row["original_id"] for row in data}
    if identifiers != set(reviewed):
        raise ValueError("La relecture de périmètre doit couvrir chaque question d’origine du jeu test.")
    if any(row.get("scope") not in allowed_scopes for row in reviewed.values()):
        raise ValueError("Chaque question doit être classée in_scope, adjacent ou out_of_scope.")

    engine = Engine(project)
    by_language = {}
    by_scope = {}
    for row in data:
        selected = by_language.setdefault(row["language"], {"total": 0, "answered": 0, "f1": 0.0})
        selected["total"] += 1
        answer = engine.answer(row["question"], row["language"], mode="retrieval")
        scope = reviewed[row["original_id"]]["scope"]
        scoped = by_scope.setdefault(scope, {"total": 0, "answered": 0, "f1": 0.0})
        scoped["total"] += 1
        if answer.mode == "retrieval":
            selected["answered"] += 1
            score = lexical_f1(answer.text, row["answer"])
            selected["f1"] += score
            scoped["answered"] += 1
            scoped["f1"] += score
    before_path = project / "data" / "evaluation_recherche_avant_extension.json"
    before = {}
    if before_path.is_file():
        with before_path.open(encoding="utf-8-sig") as source:
            historic = json.load(source)
        before = next(
            (row for row in historic.get("par_perimetre", []) if row.get("Perimetre") == "in_scope"),
            {},
        )
    return {
        "mode": "recherche",
        "jeu": "test",
        "reference": "dataset_test.csv",
        "nombre_questions": len(data),
        "par_langue": [
            {
                "Langue": lang,
                "Questions": v["total"],
                "Réponses trouvées": v["answered"],
                "Couverture (%)": round(100 * v["answered"] / v["total"], 1),
                "F1 mots (%)": round(100 * v["f1"] / v["total"], 1),
            }
            for lang, v in sorted(by_language.items())
        ],
        "par_perimetre": [
            {
                "Perimetre": scope,
                "Questions": values["total"],
                "Réponses trouvées": values["answered"],
                "Couverture (%)": round(100 * values["answered"] / values["total"], 1),
                "F1 mots (%)": round(100 * values["f1"] / values["total"], 1),
            }
            for scope, values in sorted(by_scope.items())
        ],
        "relecture_perimetre": {
            "reference": "evaluation_portee_test.csv",
            "source_de_classification": "Question d’origine en anglais",
            "limite": "Les catégories et traductions sont à relire par l’équipe. Les thèmes du jeu test ont guidé l’extension du corpus : les résultats après extension sont exploratoires, pas une validation indépendante.",
        },
        "avant_extension": {
            "Questions": before.get("Questions", 70),
            "Réponses trouvées": before.get("Réponses trouvées", 13),
            "Couverture (%)": before.get("Couverture (%)", 18.6),
            "F1 mots (%)": before.get("F1 mots (%)", 3.3),
        },
        "note": "Le F1 compare les mots, y compris les réponses manquantes (score zéro). Il ne juge pas la justesse horticole et ne mesure pas mT5. Le test a guidé l’extension du corpus et doit être remplacé par un nouveau jeu indépendant.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Archive ZIP des données du membre 1")
    parser.add_argument("--sortie", type=Path, default=Path(__file__).parent / "data/evaluation_recherche.json")
    args = parser.parse_args()
    results = evaluate(Path(__file__).resolve().parent, args.archive)
    args.sortie.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{results['nombre_questions']} questions test · {args.sortie.name}")


if __name__ == "__main__":
    main()
