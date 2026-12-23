"""Local inference and traceable, language-specific lookup for JardinBot."""

from __future__ import annotations

from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
import json
import math
from pathlib import Path
import re
from string import Formatter
from threading import Lock
import unicodedata
from urllib.parse import urlsplit


LANGUAGES = ("fr", "en", "ar", "es", "de")
MAX_QUESTION_CHARS = 1000
DATASET_URL = "https://www.kaggle.com/datasets/gabriellaamorim/gardening-q-and-a"

COPY = {
    "fr": {
        "empty": "Écris une question sur une plante ou sur le jardinage.",
        "long": "Raccourcis ta question à 1 000 caractères maximum.",
        "miss": "Je ne trouve pas de conseil assez proche en français. Précise la plante et ce que tu observes.",
        "model": "Le modèle mT5 local ne peut pas répondre pour le moment.",
        "fallback": "Le modèle mT5 est indisponible ou sa réponse est inexploitable. Voici un conseil trouvé dans le corpus.",
    },
    "en": {
        "empty": "Enter a question about a plant or gardening.",
        "long": "Please shorten your question to 1,000 characters or fewer.",
        "miss": "I could not find a close enough answer in English. Tell me which plant you have and what you notice.",
        "model": "The local mT5 model cannot answer right now.",
        "fallback": "The mT5 model is unavailable or did not produce a usable answer. This advice comes from the indexed sources.",
    },
    "ar": {
        "empty": "اكتب سؤالاً عن نبات أو عن البستنة.",
        "long": "اختصر سؤالك إلى ١٠٠٠ حرف كحد أقصى.",
        "miss": "لم أجد نصيحة قريبة بما يكفي باللغة العربية. اذكر اسم النبات وما تلاحظه عليه.",
        "model": "يتعذر على نموذج mT5 المحلي الإجابة حالياً.",
        "fallback": "نموذج mT5 غير متاح أو لم ينتج إجابة قابلة للاستخدام. هذه النصيحة مسترجعة من المصادر.",
    },
    "es": {
        "empty": "Escribe una pregunta sobre una planta o sobre jardinería.",
        "long": "Reduce la pregunta a un máximo de 1000 caracteres.",
        "miss": "No encuentro un consejo lo bastante cercano en español. Indica la planta y qué has observado.",
        "model": "El modelo mT5 local no puede responder en este momento.",
        "fallback": "El modelo mT5 no está disponible o no dio una respuesta utilizable. Este consejo procede de las fuentes indexadas.",
    },
    "de": {
        "empty": "Schreibe eine Frage über eine Pflanze oder über das Gärtnern.",
        "long": "Kürze deine Frage auf höchstens 1.000 Zeichen.",
        "miss": "Ich finde keinen ausreichend passenden Rat auf Deutsch. Nenne die Pflanze und beschreibe deine Beobachtung.",
        "model": "Das lokale mT5-Modell kann im Moment nicht antworten.",
        "fallback": "Das mT5-Modell ist nicht verfügbar oder lieferte keine brauchbare Antwort. Dieser Rat stammt aus den erfassten Quellen.",
    },
}

STOP_WORDS = {
    "fr": set("a au aux avec ce ces c comment combien dans de des du el elle en est et il ils j je l la le les leur mes mon ne nos notre ou par pas pour puis que quel quelle quelles quels qu qui s sa se ses si son sur t tes ton tu un une vos vous y".split()),
    "en": set("a am an and are as at be by can could did do does for from had has have how i in into is it its me my of on or our should than that the their them then there these they this to was were what when where which who will with would you your".split()),
    "ar": set("ما ماذا كيف كم لماذا ماذا اي أي هل هو هي هذا هذه ذلك تلك في عن من مع علي على الى إلى و او أو ثم ان أن انه إنه الذي التي عند اريد أريد يمكن يجب انني أنني بعد قبل لي لها لهم لك ني نا".split()),
    "es": set("a al como cual cuando de del donde el ella en es esta este esto hay la las lo los me mi mis o para por puedo que se si sin su sus tengo tu un una unos unas y yo".split()),
    "de": set("am an auf aus bei bin das dem den der des die du ein eine einem einen einer es fur gut habe haben ich im in ist kann konnen man mein meine mit noch oder sein sie sind soll sollte sich um und von vor wann warum was welche welcher wie wir zu zum zur".split()),
}

# Pronouns and function words whose distribution gives a short, conservative
# language check for generated replies. Botanical names remain neutral.
LANGUAGE_MARKERS = {
    "fr": set("avec ainsi dans doit elles est il ils leur lorsque sont sous une votre vous".split()),
    "en": set("and are can could from have should that the their them this when which with would your".split()),
    "es": set("como cuando debe deben del estas estas estos las los para pero puede pueden que una unos usted".split()),
    "de": set("auch damit das dem den der die durch fur ihrem ist kann konnen nicht sind sollte und unter wird".split()),
}

# Symptoms alone are reasons to suggest observations, not to return a diagnosis.
SYMPTOM_CUES = {
    "fr": "feuilles jaunes|feuille jaune|jaunissent|jaunit|plante flétrit|plante flétrie|plante est flétrie",
    "en": "yellow leaves|yellowing leaves|leaves turn yellow|leaves are yellow|plant is wilting|plant is drooping",
    "ar": "أوراق صفراء|أوراق صفر|اصفرار الأوراق|الأوراق صفراء|النبات يذبل|ذبول النبات",
    "es": "hojas amarillas|hoja amarilla|hojas se ponen amarillas|amarillean|planta se marchita",
    "de": "gelbe blätter|blätter werden gelb|blätter sind gelb|pflanze welkt|pflanze ist welk",
}
SYMPTOM_SUGGESTIONS = ("arrosage", "pourriture-racines", "fertilisation-pot")
SUGGEST_CUES = {
    "fr": {
        "arrosage": "arrosage|arroser|irrigation|soif",
        "semis": "semis|semer|graine|graines",
        "lumiere": "lumière|éclairage|exposition",
        "fertilisation-pot": "engrais|fertiliser|fertilisation",
    },
    "en": {
        "arrosage": "water|watering|irrigation|thirsty",
        "semis": "seed|seeds|sow|sowing",
        "lumiere": "light|lighting|sunlight",
        "fertilisation-pot": "fertilizer|fertiliser|fertilizing|fertilising|plant food",
    },
    "ar": {
        "arrosage": "الري|ري|السقي|سقي|أسقي",
        "semis": "بذور|البذور|بذر|البذر",
        "lumiere": "ضوء|الضوء|إضاءة|الإضاءة",
        "fertilisation-pot": "السماد|سماد|التسميد|تسميد",
    },
    "es": {
        "arrosage": "regar|riego|regadío",
        "semis": "semilla|semillas|sembrar|siembra",
        "lumiere": "luz|iluminación|soleado",
        "fertilisation-pot": "abono|abonar|fertilizante|fertilización",
    },
    "de": {
        "arrosage": "gießen|bewässerung|wässern",
        "semis": "saat|aussaat|samen|säen",
        "lumiere": "licht|beleuchtung|sonnenlicht",
        "fertilisation-pot": "düngen|dünger|düngung",
    },
}
NEGATION_CUES = {
    "fr": ("pas de", "pas d", "aucun", "aucune", "sans", "sans signe de", "pas de trace de"),
    "en": ("no", "without", "not", "no sign of", "no signs of"),
    "ar": ("لا يوجد", "لا توجد", "ليس هناك", "بدون"),
    "es": ("sin", "no hay", "no tengo", "ninguno de", "ninguna de"),
    "de": ("keine", "kein", "keinen", "ohne", "nicht wegen"),
}

# Source groups about clinical claims and recipes are outside the app's garden scope.
_NONGARDEN = re.compile(
    r"antioxidant|hepatoprotect|therapeutic|medicinal|blood (?:pressure|sugar)|"
    r"\bcancer\b|health (?:benefit|effect)|health-promoting|"
    r"\brecipe\b|pasta dish|in a dish|while cooking|when cooking|"
    r"between cooking|nutrition(?:al)? (?:value|benefit|profile)",
    re.I,
)
_WORDS = re.compile(r"[^\W_]+", re.UNICODE)
_ARABIC_TRANS = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ـ": ""})


@dataclass(frozen=True)
class Answer:
    text: str
    mode: str
    sources: tuple[dict[str, str], ...] = ()
    backend: str = ""
    confidence: float | None = None
    notice: str | None = None


@dataclass(frozen=True)
class _Entry:
    record_id: str
    question: str
    answer: str
    language: str
    category: str
    title: str
    url: str
    kind: str

    def citation(self) -> dict[str, str]:
        return {
            "id": self.record_id,
            "title": self.title,
            "url": self.url,
            "question": self.question,
            "category": self.category,
            "language": self.language,
            "kind": self.kind,
        }


def _load_object(path: Path) -> dict:
    with path.open(encoding="utf-8-sig") as file:
        value = json.load(file)
    if not isinstance(value, dict):
        raise ValueError(f"{path.name} doit contenir un objet JSON.")
    return value


def _valid_url(value: str) -> str:
    try:
        address = urlsplit(value)
        if address.scheme in {"http", "https"} and address.netloc:
            return value
    except ValueError:
        pass
    return ""


def _normal_words(text: str) -> list[str]:
    folded = unicodedata.normalize("NFKD", text.casefold()).translate(_ARABIC_TRANS)
    return _WORDS.findall("".join(c for c in folded if not unicodedata.combining(c)))


def _content_words(text: str, language: str) -> list[str]:
    return [word for word in _normal_words(text) if len(word) > 1 and word not in STOP_WORDS[language]]


def _variants(cell: str) -> tuple[str, ...]:
    phrases = (" ".join(_normal_words(alias)) for alias in cell.split("|"))
    return tuple(dict.fromkeys(phrase for phrase in phrases if phrase))


def _mentions(
    text: str, variants: tuple[str, ...], negation: tuple[str, ...], *, negated: bool = False
) -> bool:
    for variant in variants:
        needle = f" {variant} "
        start = text.find(needle)
        while start >= 0:
            preceding = text[:start].strip()
            is_negated = any(preceding == cue or preceding.endswith(f" {cue}") for cue in negation)
            if is_negated == negated:
                return True
            start = text.find(needle, start + 1)
    return False


def _trigrams(words: list[str]) -> set[str]:
    grams = set()
    for word in words:
        padded = f" {word} "
        grams.update(padded[i : i + 3] for i in range(len(padded) - 2))
    return grams


def _make_entry(row: dict, origin: str, source_url: str) -> _Entry | None:
    language = str(row.get("language") or "").strip().lower()
    question, answer = (str(row.get(field) or "").strip() for field in ("question", "answer"))
    record_id = str(row.get("original_id") or row.get("id") or "").strip()
    if not (record_id and language in LANGUAGES and question and answer):
        return None
    return _Entry(
        record_id=record_id,
        question=question,
        answer=answer,
        language=language,
        category=str(row.get("category") or "").strip(),
        title=str(row.get("source_title") or ("Gardening_Q&A · Kaggle" if origin == "train" else "JardinBot · Conseils de démonstration")),
        url=_valid_url(str(row.get("source_url") or source_url)),
        kind=origin,
    )


class _Corpus:
    def __init__(self, root: Path):
        directory = root / "data"
        self.entries: dict[str, list[_Entry]] = defaultdict(list)
        self.errors: list[str] = []
        seen: set[tuple[str, str]] = set()
        curated_paths = [directory / name for name in (
            "conseils_jardinage.jsonl", "guide_jardinbot.jsonl", "demo_faq.jsonl",
        ) if (directory / name).is_file()]
        for path in curated_paths:
            try:
                with path.open(encoding="utf-8-sig") as file:
                    for line in file:
                        if line.strip():
                            row = json.loads(line)
                            if isinstance(row, dict):
                                self._add(_make_entry(row, "guide", ""), seen)
            except (OSError, ValueError) as error:
                self.errors.append(f"{path.name} ({type(error).__name__})")

        path = directory / "dataset_train.csv"
        if not path.is_file():
            path = root / "dataset_train.csv"
        if path.is_file():
            self._add_train(path, seen)

        self.guide_ids = {
            entry.record_id: entry
            for entries in self.entries.values()
            for entry in entries
            if entry.kind == "guide"
        }
        self.intents = self._load_intents(directory / "intents_jardin.json")
        self.exact = {
            (entry.language, tuple(_normal_words(entry.question))): entry
            for entries in self.entries.values()
            for entry in entries
        }
        self.search_index = {}
        for language, entries in self.entries.items():
            index = []
            for entry in entries:
                terms = set(_content_words(entry.question, language))
                index.append((entry, terms, _trigrams(list(terms))))
            document_frequency = Counter(term for _, terms, _ in index for term in terms)
            idf = {term: 1 + math.log((1 + len(index)) / (1 + count)) for term, count in document_frequency.items()}
            self.search_index[language] = (index, idf)

    def _load_intents(self, path: Path) -> dict:
        if not path.is_file():
            return {}
        try:
            definitions = _load_object(path)
            compiled = {}
            for language, subjects in definitions.items():
                if language not in LANGUAGES or not isinstance(subjects, dict):
                    raise ValueError("Langue d’intention inconnue.")
                compiled[language] = {}
                for subject, rules in subjects.items():
                    if not isinstance(rules, list) or not rules or any(
                        not isinstance(rule, list) or not rule or any(
                            not isinstance(clause, str) or not clause.strip() for clause in rule
                        ) for rule in rules
                    ):
                        raise ValueError("Règle d’intention incorrecte.")
                    compiled[language][subject] = tuple(
                        tuple(_variants(clause) for clause in rule) for rule in rules
                    )
            return compiled
        except (OSError, ValueError) as error:
            self.errors.append(f"{path.name} ({type(error).__name__})")
            return {}

    def _topics(self, text: str, language: str) -> list[_Entry]:
        negation = NEGATION_CUES[language]
        entries = []
        for subject, rules in self.intents.get(language, {}).items():
            entry = self.guide_ids.get(f"{subject}-{language}")
            if entry and any(
                all(_mentions(text, clause, negation) for clause in rule)
                for rule in rules
            ):
                entries.append(entry)
        return entries

    def _negated_topics(self, question: str, language: str) -> set[str]:
        text = " " + " ".join(_normal_words(question)) + " "
        negation = NEGATION_CUES[language]
        denied = set()
        for subject, rules in self.intents.get(language, {}).items():
            direct = tuple(phrase for rule in rules if len(rule) == 1 for phrase in rule[0])
            if direct and _mentions(text, direct, negation, negated=True) and not _mentions(text, direct, negation):
                denied.add(f"{subject}-{language}")
        return denied

    @staticmethod
    def _symptoms(text: str, language: str) -> bool:
        return _mentions(text, _variants(SYMPTOM_CUES[language]), NEGATION_CUES[language])

    def _add(self, entry: _Entry | None, seen: set[tuple[str, str]]) -> None:
        if entry is None:
            return
        key = (entry.language, " ".join(_normal_words(entry.question)))
        if key not in seen:
            self.entries[entry.language].append(entry)
            seen.add(key)

    def _add_train(self, path: Path, seen: set[tuple[str, str]]) -> None:
        try:
            with path.open(newline="", encoding="utf-8-sig") as file:
                rows = [row for row in csv.DictReader(file) if (row.get("split") or "train").strip() == "train"]
            excluded = {
                row.get("original_id") for row in rows
                if row.get("language") == "en" and _NONGARDEN.search(row.get("question") or "")
            }
            metadata_path = path.parent / "dataset_metadata.json"
            source_url = DATASET_URL
            if metadata_path.is_file():
                metadata = _load_object(metadata_path)
                source_url = _valid_url(str(metadata.get("source_url") or "")) or DATASET_URL
            for row in rows:
                if row.get("original_id") not in excluded:
                    self._add(_make_entry(row, "train", source_url), seen)
        except (OSError, ValueError, csv.Error) as error:
            self.errors.append(f"{path.name} ({type(error).__name__})")

    def _rank(self, question: str, language: str, *, related: bool = False) -> list[tuple[_Entry, float]]:
        index, idf = self.search_index.get(language, ([], {}))
        query = set(_content_words(question, language))
        if not query:
            return []
        grams = _trigrams(sorted(query))

        def weight(terms: set[str]) -> float:
            return sum(idf.get(term, 1.0) ** 2 for term in terms)

        query_weight = weight(query)
        candidates = []
        negated_topics = self._negated_topics(question, language)
        for entry, terms, entry_grams in index:
            if not terms or (entry.kind == "guide" and entry.record_id in negated_topics):
                continue
            overlap = terms & query
            lexical = weight(overlap) / math.sqrt(query_weight * weight(terms))
            similar = len(grams & entry_grams) / max(1, math.sqrt(len(grams) * len(entry_grams)))
            score = min(1.0, 0.62 * lexical + 0.38 * similar)
            if not overlap:
                continue
            if related and len(overlap) == 1 and (
                next(iter(overlap)) in {"plante", "plant", "plants", "pflanze", "pflanzen", "planta", "plantas", "نبات", "النبات"}
            ):
                continue
            if not related and len(query) > 2 and len(overlap) == 1 and score < 0.54:
                continue
            threshold = 0.32 if related else (0.48 if entry.kind == "guide" else 0.51)
            if score >= threshold:
                candidates.append((entry, score))
        return sorted(candidates, key=lambda match: (match[1], match[0].kind == "guide"), reverse=True)

    def lookup(self, question: str, language: str) -> tuple[_Entry, float | None] | None:
        words = tuple(_normal_words(question))
        exact = self.exact.get((language, words))
        if exact:
            return exact, 1.0
        text = " " + " ".join(words) + " "
        topics = self._topics(text, language)
        # On an open-ended symptom or competing topics, invite clarification.
        if len(topics) > 1 or (not topics and self._symptoms(text, language)):
            return None
        if topics:
            # This is a recognized topic. No numeric similarity is assigned.
            return topics[0], None
        candidates = self._rank(question, language)
        if not candidates:
            return None
        best = candidates[0]
        if len(candidates) > 1 and best[1] < 0.75 and best[1] - candidates[1][1] < 0.025:
            return None
        return best

    def suggest(self, question: str, language: str, limit: int) -> list[_Entry]:
        text = " " + " ".join(_normal_words(question)) + " "
        ranked = self._topics(text, language)
        if self._symptoms(text, language):
            ranked.extend(
                self.guide_ids[record_id]
                for topic in SYMPTOM_SUGGESTIONS
                if (record_id := f"{topic}-{language}") in self.guide_ids
            )
        ranked.extend(
            self.guide_ids[record_id]
            for topic, cues in SUGGEST_CUES[language].items()
            if _mentions(text, _variants(cues), NEGATION_CUES[language])
            and (record_id := f"{topic}-{language}") in self.guide_ids
        )
        ranked.extend(entry for entry, _ in self._rank(question, language, related=True))
        # Keep at most one version of each proposed rephrasing.
        return list(dict.fromkeys(ranked))[:limit]


def _finite(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _checkpoint_quality(directory: Path) -> tuple[str, str | None]:
    report = next(
        (directory / name for name in ("jardinbot_metrics.json", "metrics.json") if (directory / name).is_file()),
        None,
    )
    if report is None:
        return "unknown", None
    try:
        data = _load_object(report)
    except (OSError, ValueError):
        return "blocked", "Le rapport de métriques du checkpoint est illisible."

    test = data.get("test_loss_metrics")
    loss = test.get("test_loss") if isinstance(test, dict) else data.get("test_loss")
    if (isinstance(test, dict) and "test_loss" in test or "test_loss" in data) and not _finite(loss):
        return "blocked", "La perte de test du checkpoint est absente ou non finie."

    generation = data.get("generation")
    checks = list(generation.values()) if isinstance(generation, dict) else []
    if any(isinstance(check, dict) and check.get("ok") is False for check in checks):
        return "blocked", "Le rapport signale un échec du contrôle des générations."

    rouge = data.get("rouge")
    bleu = data.get("bleu")
    rouge_l = rouge.get("rougeL") if isinstance(rouge, dict) else None
    bleu_score = bleu.get("score") if isinstance(bleu, dict) else None
    if _finite(rouge_l) and _finite(bleu_score) and rouge_l <= 0 and bleu_score <= 0:
        return "blocked", "ROUGE-L et BLEU sont tous deux à zéro dans le rapport du checkpoint."
    return ("valid_report", None) if _finite(loss) and (_finite(rouge_l) or _finite(bleu_score)) else ("unknown", None)


def _shards_exist(directory: Path) -> bool:
    try:
        weights = _load_object(directory / "model.safetensors.index.json").get("weight_map")
        if not isinstance(weights, dict) or not weights:
            return False
        return all(
            isinstance(name, str)
            and re.fullmatch(r"model-[0-9]+-of-[0-9]+\.safetensors", name) is not None
            and (directory / name).is_file()
            for name in weights.values()
        )
    except (OSError, ValueError):
        return False


def _serving_config(directory: Path) -> dict:
    path = directory / "serving_config.json"
    config = _load_object(path) if path.is_file() else {}
    if config.get("version", 1) != 1 or config.get("model_kind", "seq2seq") != "seq2seq":
        raise ValueError("Le format de service du modèle est incompatible.")
    mode = config.get("input_format", "plain")
    if mode not in {"plain", "template"}:
        raise ValueError("Le format d’entrée doit être 'plain' ou 'template'.")
    if mode == "template":
        template = config.get("input_template")
        if not isinstance(template, str) or not 1 <= len(template) <= 1000:
            raise ValueError("Le gabarit des questions est absent ou trop long.")
        fields = set()
        for _, field, style, conversion in Formatter().parse(template):
            if field is not None:
                if field not in {"question", "language"} or style or conversion:
                    raise ValueError("Le gabarit utilise une variable inconnue ou un format non autorisé.")
                fields.add(field)
        if "question" not in fields:
            raise ValueError("Le gabarit doit contenir {question}.")
    for key, default, max_value in (("max_source_length", 128, 1024), ("max_new_tokens", 128, 512)):
        limit = config.get(key, default)
        if type(limit) is not int or not 8 <= limit <= max_value:
            raise ValueError(f"Valeur incorrecte pour {key}.")
    return config


def _usable_output(answer: str, question: str, language: str) -> bool:
    words = _normal_words(answer)
    if len(words) < 3 or words == _normal_words(question) or re.search(r"<(?:extra_id_\d+|unk)>", answer):
        return False
    if len(words) >= 8 and (len(set(words)) / len(words)) < 0.25:
        return False
    letters = [c for c in answer if c.isalpha()]
    arabic = sum("ARABIC" in unicodedata.name(c, "") for c in letters) / max(1, len(letters))
    if language == "ar":
        return arabic >= 0.33
    if arabic >= 0.40:
        return False
    scores = {lang: len(set(words) & markers) for lang, markers in LANGUAGE_MARKERS.items()}
    detected = max(scores, key=scores.get)
    return detected == language or scores[detected] < 4 or scores[detected] - scores[language] < 3


class Engine:
    """Prefer a local checkpoint when usable, with a separate cited lookup mode."""

    def __init__(self, root: Path, device: str = "auto"):
        self.root = Path(root)
        self.model_dir = self.root / "jardinbot_model"
        if device not in {"auto", "cpu", "cuda"}:
            raise ValueError("Le périphérique doit être auto, cpu ou cuda.")
        self.device = device
        self._corpus = _Corpus(self.root)
        self._model = None
        self._load_error = None
        self._load_lock = Lock()
        self._generation_lock = Lock()

    def model_status(self) -> dict:
        missing = [name for name in ("config.json", "spiece.model") if not (self.model_dir / name).is_file()]
        if not (self.model_dir / "model.safetensors").is_file() and not _shards_exist(self.model_dir):
            missing.append("model.safetensors")
        state, detail, quality = "ready", "Checkpoint local trouvé.", "unknown"
        if missing:
            state, detail = "missing", "Ajoute le dossier jardinbot_model issu de l’entraînement."
        else:
            try:
                config = _load_object(self.model_dir / "config.json")
                if config.get("model_type") != "mt5" or config.get("is_encoder_decoder", True) is not True:
                    raise ValueError("Le checkpoint local doit être un mT5 encodeur-décodeur.")
                _serving_config(self.model_dir)
            except (OSError, ValueError) as error:
                state, detail = "invalid", str(error)
            else:
                quality, warning = _checkpoint_quality(self.model_dir)
                if warning:
                    state, detail = "blocked", warning
                elif self._load_error is not None:
                    state, detail = "error", self._load_error
                elif self._model is not None:
                    state, detail = "loaded", "Le modèle mT5 est chargé."
        return {
            "available": state in {"ready", "loaded"},
            "state": state,
            "detail": detail,
            "quality": quality,
            "missing": missing,
            "model_dir": str(self.model_dir),
            "device": self._model[0] if self._model is not None else self.device,
            "corpus_counts": {lang: len(self._corpus.entries[lang]) for lang in LANGUAGES},
            "corpus_errors": tuple(self._corpus.errors),
        }

    def _load_model(self):
        with self._load_lock:
            if self._model is not None:
                return self._model
            if self._load_error is not None:
                raise RuntimeError(self._load_error)
            try:
                import torch
                from transformers import AutoModelForSeq2SeqLM, T5Tokenizer

                device = self.device
                if device == "auto":
                    device = "cuda" if torch.cuda.is_available() else "cpu"
                config = _serving_config(self.model_dir)
                tokenizer = T5Tokenizer.from_pretrained(self.model_dir, local_files_only=True, legacy=True)
                model = AutoModelForSeq2SeqLM.from_pretrained(
                    self.model_dir, local_files_only=True, trust_remote_code=False,
                    use_safetensors=True, dtype=torch.float32,
                ).to(device).eval()
                self._model = (device, config, torch, tokenizer, model)
            except Exception as error:
                self._load_error = f"Chargement du modèle impossible ({type(error).__name__})."
                raise RuntimeError(self._load_error) from error
            return self._model

    def _generate(self, question: str, language: str) -> str:
        device, config, torch, tokenizer, model = self._load_model()
        prompt = question
        if config.get("input_format", "plain") == "template":
            prompt = config["input_template"].format(question=question, language=language)
        tokens = tokenizer(
            prompt, return_tensors="pt", truncation=True,
            max_length=config.get("max_source_length", 128),
        ).to(device)
        with self._generation_lock, torch.inference_mode():
            ids = model.generate(
                **tokens, max_new_tokens=config.get("max_new_tokens", 128),
                do_sample=False, num_beams=2, no_repeat_ngram_size=3,
                renormalize_logits=True,
            )
        return tokenizer.decode(ids[0], skip_special_tokens=True).strip()

    def answer(self, question: str, language: str, mode: str = "auto") -> Answer:
        if language not in LANGUAGES:
            raise ValueError(f"Langue non prise en charge : {language}.")
        mode = {"mt5": "model", "corpus": "retrieval", "demo": "retrieval"}.get(mode, mode)
        if mode not in {"auto", "model", "retrieval"}:
            raise ValueError(f"Mode inconnu : {mode}.")
        messages = COPY[language]
        question = question.strip()
        if not question:
            return Answer(messages["empty"], "unavailable", backend="validation")
        if len(question) > MAX_QUESTION_CHARS:
            return Answer(messages["long"], "unavailable", backend="validation")

        if mode in {"model", "auto"}:
            status = self.model_status()
            if status["available"]:
                try:
                    generated = self._generate(question, language)
                except Exception:
                    generated = ""
                if _usable_output(generated, question, language):
                    return Answer(generated, "model", backend="mT5 local")
            if mode == "model":
                return Answer(messages["model"], "unavailable", backend="mT5 local")

        found = self._corpus.lookup(question, language)
        if found is None:
            return Answer(messages["miss"], "unavailable", backend="corpus")
        entry, similarity = found
        return Answer(
            entry.answer, "retrieval", (entry.citation(),), "corpus",
            round(similarity, 3) if similarity is not None else None,
            messages["fallback"] if mode == "auto" else None,
        )

    def suggest(self, question: str, language: str, limit: int = 3) -> list[dict[str, str]]:
        """Suggest trusted questions in the selected language after an inconclusive search."""
        if language not in LANGUAGES:
            raise ValueError(f"Langue non prise en charge : {language}.")
        if not question.strip() or len(question) > MAX_QUESTION_CHARS:
            return []
        entries = self._corpus.suggest(question, language, max(0, min(limit, 8)))
        return [
            {**entry.citation(), "source_title": entry.title, "source_url": entry.url}
            for entry in entries
        ]
