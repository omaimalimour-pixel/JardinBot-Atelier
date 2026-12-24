import json
from pathlib import Path
import unittest

from garden_journal import _merge_section, _parse_backup
from jardinbot_engine import Engine
from plant_diagnostic import Observation, assess_observation
from evaluer_recherche import evaluate
from benchmark_reponses import QUESTIONS


ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "donnees" / "JardinBot_Membre1_5_langues.zip"


class SearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = Engine(ROOT)
        cls.guides = []
        for name in ("conseils_jardinage.jsonl", "conseils_extension.jsonl"):
            cls.guides.extend(
                json.loads(line)
                for line in (ROOT / "data" / name).read_text(encoding="utf-8").splitlines()
                if line.strip()
            )

    def test_exact_guide_is_available_in_every_language(self):
        for language in ("fr", "en", "ar", "es", "de"):
            with self.subTest(language=language):
                guide = next(item for item in self.guides if item["language"] == language)
                answer = self.engine.answer(guide["question"], language, "retrieval")
                self.assertEqual(answer.mode, "retrieval")
                self.assertTrue(answer.text)
                self.assertTrue(answer.sources)

    def test_new_topic_routes_to_a_cited_local_guide(self):
        cases = {
            "en": "How can I reduce slug damage in my garden?",
            "fr": "Comment contrôler les mauvaises herbes dans mon jardin ?",
            "ar": "كيف أتحقق من درجة حموضة تربة الحديقة؟",
            "es": "¿Cuándo están listas las patatas para cosechar?",
            "de": "Wie passe ich die Bewässerung an den Jahreszeitenwechsel an?",
        }
        for language, question in cases.items():
            with self.subTest(language=language):
                answer = self.engine.answer(question, language, "retrieval")
                self.assertEqual(answer.mode, "retrieval")
                self.assertEqual(answer.sources[0]["kind"], "guide")
                self.assertTrue(answer.sources[0]["url"].startswith("https://"))

    def test_benchmark_question_finds_a_response_in_all_five_languages(self):
        for language, question in QUESTIONS.items():
            with self.subTest(language=language):
                answer = self.engine.answer(question, language, "retrieval")
                self.assertEqual(answer.mode, "retrieval")
                self.assertTrue(answer.sources)

    def test_empty_and_overlong_questions_are_not_searched(self):
        self.assertEqual(self.engine.answer("  ", "fr").mode, "unavailable")
        self.assertEqual(self.engine.answer("x" * 1001, "fr").mode, "unavailable")

    def test_unknown_language_is_rejected(self):
        with self.assertRaises(ValueError):
            self.engine.answer("When should I water?", "it")


class DiagnosticTests(unittest.TestCase):
    def test_wet_substrate_and_wilting_rank_root_risk(self):
        observation = Observation(
            "Basilic", "indoor", "wilt", "wet", frozenset({"standing"})
        )
        leads = assess_observation(observation)
        self.assertEqual(leads[0].key, "pourriture-racines")
        self.assertEqual(leads[0].score, 5)

    def test_missing_observations_return_no_lead(self):
        self.assertEqual(assess_observation(Observation()), ())


class JournalTests(unittest.TestCase):
    def test_empty_backup_can_be_loaded(self):
        payload = {"format": "jardinbot-carnet", "version": 1, "notes": [], "actions": []}
        self.assertEqual(
            _parse_backup(json.dumps(payload).encode()),
            {"notes": [], "actions": []},
        )

    def test_same_entry_is_only_merged_once(self):
        item = {
            "id": "a" * 32,
            "date": "2026-12-24",
            "title": "Observation",
            "plant": "",
            "detail": "Feuilles fanées",
            "language": "fr",
            "tags": [],
            "sources": [],
        }
        merged, added, conflicts = _merge_section([item], [item])
        self.assertEqual(len(merged), 1)
        self.assertEqual(added, 0)
        self.assertEqual(conflicts, 0)


class EvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = evaluate(ROOT, ARCHIVE)

    def test_scope_review_covers_every_test_pair(self):
        per_scope = {row["Perimetre"]: row for row in self.report["par_perimetre"]}
        self.assertEqual(per_scope["in_scope"]["Questions"], 70)
        self.assertEqual(per_scope["adjacent"]["Questions"], 10)
        self.assertEqual(per_scope["out_of_scope"]["Questions"], 10)

    def test_out_of_scope_questions_do_not_get_retrieval_answers(self):
        per_scope = {row["Perimetre"]: row for row in self.report["par_perimetre"]}
        self.assertEqual(per_scope["out_of_scope"]["Réponses trouvées"], 0)


class InterfaceTests(unittest.TestCase):
    def test_five_routes_open_without_exceptions(self):
        from streamlit.testing.v1 import AppTest

        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
        for page in ("assistant", "diagnostic", "library", "journal", "quality"):
            with self.subTest(page=page):
                app.radio(key="atelier_nav").set_value(page).run()
                self.assertFalse(app.exception)


if __name__ == "__main__":
    unittest.main()
