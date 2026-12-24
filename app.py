from __future__ import annotations

import base64
import csv
import json
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

import streamlit as st

from garden_journal import render_journal, save_note
from jardinbot_engine import Engine
from plant_diagnostic import render_diagnostic


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
LANGUAGES = {
    "fr": "Français",
    "en": "English",
    "ar": "العربية",
    "es": "Español",
    "de": "Deutsch",
}
PROMPTS = {
    "fr": "Ex. Pourquoi mon basilic se flétrit-il ?",
    "en": "E.g. Why are my basil leaves wilting?",
    "ar": "مثال: لماذا تذبل أوراق الريحان؟",
    "es": "P. ej. ¿Por qué se marchita mi albahaca?",
    "de": "Z. B. Warum welkt mein Basilikum?",
}
NAVIGATION = {
    "assistant": "Assistant",
    "diagnostic": "Diagnostic",
    "library": "Bibliothèque",
    "journal": "Carnet",
    "quality": "Qualité",
}
VIGNETTES = ("arrosage", "pucerons", "semis")


@st.cache_data(show_spinner=False)
def read_json(name, default=None):
    path = DATA / name
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_constant=lambda _: None) if path.is_file() else default


@st.cache_data(show_spinner=False)
def read_csv(name):
    path = DATA / name
    if not path.is_file():
        return []
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


@st.cache_data(show_spinner=False)
def read_guides():
    guides = []
    for name in ("conseils_jardinage.jsonl", "conseils_extension.jsonl"):
        path = DATA / name
        if path.is_file():
            guides.extend(
                json.loads(line)
                for line in path.read_text(encoding="utf-8").splitlines()
                if line.strip()
            )
    return guides


@st.cache_data(show_spinner=False)
def photo_markup():
    for name in ("serre.jpg", "semis.jpg"):
        path = ROOT / "assets" / name
        if path.is_file():
            data = base64.b64encode(path.read_bytes()).decode("ascii")
            alt = "Jeune laitue cultivée sous serre" if name == "serre.jpg" else "Semis de tomate et de basilic"
            return f"<img src='data:image/jpeg;base64,{data}' alt='{alt}'>"
    return ""


@st.cache_resource(show_spinner=False)
def engine():
    return Engine(ROOT)


def go_to(page, question=None, language=None):
    st.session_state.atelier_nav = page
    if question:
        st.session_state.atelier_pending = (question, language or st.session_state.atelier_language)


def clear_chat():
    st.session_state.atelier_turns = []


def display_text(text, language="fr", css="atelier-copy"):
    dir_attr = "rtl" if language == "ar" else "ltr"
    st.markdown(
        f'<div class="{css}" dir="{dir_attr}" lang="{language}">{escape(str(text))}</div>',
        unsafe_allow_html=True,
    )


def page_heading(title, description):
    st.markdown(
        '<header class="atelier-pagehead">'
        f'<h1>{escape(title)}</h1><p>{escape(description)}</p></header>',
        unsafe_allow_html=True,
    )


def source_link(title, url):
    try:
        parsed = urlsplit(url or "")
    except (TypeError, ValueError):
        parsed = urlsplit("")
    if parsed.scheme in ("https", "http") and parsed.netloc:
        st.link_button(title, url)
    else:
        st.caption(title)


def profile(status):
    if status.get("available"):
        labels = {
            "auto": "Automatique",
            "retrieval": "Conseils sourcés",
            "model": "Modèle mT5",
        }
        return st.radio("Mode de réponse", tuple(labels), format_func=labels.__getitem__)
    st.markdown('<span class="atelier-meta">Réponses immédiates · sources vérifiables</span>', unsafe_allow_html=True)
    return "retrieval"


def hero():
    st.markdown(
        '<section class="atelier-hero">'
        '<div class="atelier-hero-content"><div class="atelier-kicker">Atelier de jardinage</div>'
        '<h1>Comprendre<br>ses plantes.</h1>'
        '<p>Pose une question, observe un symptôme ou planifie le prochain geste au jardin.</p></div>'
        f'<div class="atelier-photo">{photo_markup()}</div></section>',
        unsafe_allow_html=True,
    )


def save_toast(title, detail, language, sources):
    if save_note(title, detail, language, sources):
        st.toast("Ajouté à ton carnet")
    else:
        st.toast("Cette note figure déjà dans ton carnet")


def add_turn(question, language, mode):
    question = question.strip()
    if not question:
        return
    with st.spinner("JardinBot prépare sa réponse…"):
        result = engine().answer(question, language, mode)
    st.session_state.atelier_turns.append({
        "question": question,
        "language": language,
        "text": result.text,
        "mode": result.mode,
        "sources": list(result.sources or []),
        "notice": result.notice,
    })


def show_turn(item, index):
    lang = item["language"]
    with st.chat_message("user"):
        display_text(item["question"], lang)
    with st.chat_message("assistant"):
        caption = {
            "model": "Généré par mT5",
            "retrieval": "Réponse de JardinBot · source vérifiable",
            "unavailable": "Question à préciser",
        }.get(item["mode"], "JardinBot")
        st.markdown(f'<span class="atelier-meta">{caption}</span>', unsafe_allow_html=True)
        display_text(item["text"], lang)
        if item.get("notice"):
            st.caption(item["notice"])
        if item["sources"]:
            first = item["sources"][0]
            title = first.get("title", "Source")
            with st.expander(f"Référence du conseil · {title}"):
                for source in item["sources"]:
                    if source.get("question"):
                        display_text(source["question"], lang)
                    source_link(source.get("title", "Voir la référence"), source.get("url"))
        if item["mode"] in ("model", "retrieval"):
            if st.button("Garder ce conseil", key=f"atelier_note_{index}"):
                save_toast(item["question"], item["text"], lang, item["sources"])
        elif index == len(st.session_state.atelier_turns) - 1:
            proposals = engine().suggest(item["question"], lang, limit=2)
            if proposals:
                st.caption("Questions proches à essayer")
            for i, proposal in enumerate(proposals):
                st.button(
                    proposal["question"], key=f"atelier_retry_{index}_{i}",
                    on_click=go_to, args=("assistant", proposal["question"], lang), width="stretch",
                )


def assistant(language, guides, status):
    hero()
    workbench, shortcuts = st.columns([2.0, 1], gap="large", vertical_alignment="top")
    with shortcuts:
        with st.container(border=True, key="atelier_shortcuts"):
            st.markdown('<div class="atelier-panel-title">Cerner un problème</div>', unsafe_allow_html=True)
            st.markdown(
                '<p class="atelier-side-copy">Feuilles jaunes, plante molle, petits insectes ? Pars de ce que tu vois.</p>',
                unsafe_allow_html=True,
            )
            st.button("Observer une plante", on_click=go_to, args=("diagnostic",), type="primary", width="stretch")
            st.button("Explorer les fiches", on_click=go_to, args=("library",), width="stretch")
            st.divider()
            mode = profile(status)

    with workbench:
        with st.container(border=True, key="atelier_workbench"):
            header, reset = st.columns([2.0, 1], vertical_alignment="center")
            header.markdown('<div class="atelier-panel-title">Discuter avec JardinBot</div>', unsafe_allow_html=True)
            reset.button(
                "Nouvelle discussion", key="atelier_clear_chat",
                on_click=clear_chat, disabled=not st.session_state.atelier_turns, width="stretch",
            )
            pending = st.session_state.pop("atelier_pending", None)
            if pending:
                add_turn(pending[0], pending[1], mode)
            if not st.session_state.atelier_turns:
                st.markdown(
                    '<p class="atelier-empty-intro">Indique la plante, son emplacement et ce que tu remarques. '
                    'Choisis un exemple pour démarrer.</p>',
                    unsafe_allow_html=True,
                )
                lookup = {item["id"]: item for item in guides}
                for index, name in enumerate(VIGNETTES):
                    item = lookup.get(f"{name}-{language}")
                    if item:
                        st.button(
                            item["question"], key=f"atelier_example_{index}", width="stretch",
                            on_click=go_to, args=("assistant", item["question"], language),
                        )
            for index, turn in enumerate(st.session_state.atelier_turns):
                show_turn(turn, index)
            question = st.chat_input(PROMPTS[language], key=f"atelier_input_{language}", max_chars=450)
            if question:
                add_turn(question, language, mode)
                st.rerun()


def library(language, guides):
    page_heading("Bibliothèque du jardin", "Parcours les fiches, retrouve leurs sources et compare leurs versions dans les cinq langues.")
    local = [row for row in guides if row["language"] == language]
    controls = st.columns([2, 1], gap="large")
    query = controls[0].text_input("Rechercher une fiche", placeholder="Arrosage, semis, feuilles…").strip().casefold()
    categories = sorted({row["category"] for row in local})
    topic = controls[1].selectbox("Thème", ["Tous les thèmes", *categories], key="atelier_library_topic")
    shown = [
        row for row in local
        if (topic == "Tous les thèmes" or row["category"] == topic)
        and (not query or query in f'{row["question"]} {row["answer"]} {row["category"]}'.casefold())
    ]
    st.caption(f"{len(shown)} fiche{'s' if len(shown) != 1 else ''} · {LANGUAGES[language]}")
    if not shown:
        st.info("Aucune fiche ne correspond à cette recherche.")
        return

    by_id = {row["id"]: row for row in guides}
    for row in shown:
        identifiant = row["id"]
        groupe = identifiant.rsplit("-", 1)[0]
        with st.container(border=True):
            st.markdown(f'<span class="atelier-meta">{escape(row["category"])}</span>', unsafe_allow_html=True)
            display_text(row["question"], language, css="atelier-guide-title")
            display_text(row["answer"], language)
            actions = st.container(horizontal=True, gap="small")
            with actions:
                source_link(row["source_title"], row["source_url"])
                st.button("En parler", key=f"atelier_discuss_{identifiant}", on_click=go_to,
                          args=("assistant", row["question"], language))
                if st.button("Garder la fiche", key=f"atelier_keep_{identifiant}"):
                    save_toast(row["question"], row["answer"], language,
                               [{"title": row["source_title"], "url": row["source_url"]}])
            with st.expander("Comparer les langues"):
                alternatives = [
                    code for code in LANGUAGES if code != language and f"{groupe}-{code}" in by_id
                ]
                if not alternatives:
                    st.caption("Cette fiche ne propose pas de traduction supplémentaire.")
                    continue
                alternate = st.selectbox(
                    "Comparer avec", alternatives, format_func=LANGUAGES.__getitem__,
                    key=f"atelier_cmp_{identifiant}",
                )
                a, b = st.columns(2)
                for column, version in ((a, row), (b, by_id[f"{groupe}-{alternate}"])):
                    with column:
                        st.caption(LANGUAGES[version["language"]])
                        display_text(version["question"], version["language"], "atelier-guide-title")
                        display_text(version["answer"], version["language"])


def evaluation_page(guides, status):
    page_heading("Données et qualité", "Consulte la couverture des données et l’état du modèle utilisé par l’atelier.")
    coverage = read_csv("couverture_langues.csv")
    dataset = read_json("dataset_metadata.json", {})
    if coverage:
        counts = st.columns(3)
        splits = ("train", "validation", "test")
        counts[0].metric("Paires préparées", sum(int(row[key]) for row in coverage for key in splits))
        counts[1].metric("Langues du corpus", len(coverage))
        counts[2].metric("Fiches sourcées", len(guides))
        distribution = [{
            "Langue": LANGUAGES.get(row["language"], row["language"]),
            "Entraînement": int(row["train"]),
            "Validation": int(row["validation"]),
            "Test": int(row["test"]),
        } for row in coverage]
        with st.container(border=True):
            st.subheader("Répartition par langue")
            st.bar_chart(distribution, x="Langue", y=["Entraînement", "Validation", "Test"], stack=True,
                         color=["#30583F", "#88A077", "#CBA369"])
            source_link("Source du corpus", dataset.get("source_url"))

    evaluation = read_json("evaluation_membre2_historique.json", {})
    if evaluation:
        with st.container(border=True):
            st.subheader("Évaluation mT5 reçue")
            stats = st.columns(3)
            loss = evaluation.get("test_loss_metrics", {}).get("test_loss")
            stats[0].metric("Perte de test", "Indisponible" if loss is None else f"{loss:.3f}")
            stats[1].metric("ROUGE-L", evaluation.get("rouge", {}).get("rougeL", "—"))
            stats[2].metric("BLEU", evaluation.get("bleu", {}).get("score", "—"))
            if loss is None:
                st.caption("La perte est non calculable dans ce rapport. Une nouvelle évaluation est nécessaire.")
            st.caption("Poids disponibles pour cette instance." if status.get("available")
                       else "Le modèle mT5 entraîné est absent ou indisponible sur cette instance.")

    search = read_json("evaluation_recherche.json", {})
    if search.get("par_langue"):
        with st.container(border=True):
            st.subheader("Évaluation de la recherche")
            before = search.get("avant_extension", {})
            current_scope = next(
                (row for row in search.get("par_perimetre", []) if row.get("Perimetre") == "in_scope"),
                {},
            )
            if before:
                metrics = st.columns(3)
                metrics[0].metric("Couverture dans le périmètre", f"{current_scope.get('Couverture (%)', 0):.1f}%",
                                  delta=f"{current_scope.get('Couverture (%)', 0) - before.get('Couverture (%)', 0):+.1f} points")
                metrics[1].metric("Réponses retrouvées", f"{current_scope.get('Réponses trouvées', 0)} / {current_scope.get('Questions', 0)}",
                                  delta=f"+{current_scope.get('Réponses trouvées', 0) - before.get('Réponses trouvées', 0)} depuis l’extension")
                metrics[2].metric("F1 mots", f"{current_scope.get('F1 mots (%)', 0):.1f}%",
                                  delta=f"{current_scope.get('F1 mots (%)', 0) - before.get('F1 mots (%)', 0):+.1f} points")
            st.caption("Les thèmes du jeu de test ont guidé l’extension du corpus. Ces résultats sont exploratoires et doivent être confirmés sur un nouveau jeu indépendant et par une relecture horticole.")
            st.dataframe(search["par_langue"], hide_index=True, width="stretch")
            st.caption("Le F1 lexical mesure les mots en commun avec la réponse de référence.")
            if search.get("par_perimetre"):
                names = {
                    "in_scope": "Dans le périmètre",
                    "adjacent": "Sujet connexe",
                    "out_of_scope": "Hors périmètre",
                }
                scoped = [{
                    "Périmètre": names.get(row.get("Perimetre"), row.get("Perimetre")),
                    "Questions": row.get("Questions"),
                    "Réponses trouvées": row.get("Réponses trouvées"),
                    "Couverture (%)": row.get("Couverture (%)"),
                    "F1 mots (%)": row.get("F1 mots (%)"),
                } for row in search["par_perimetre"]]
                st.subheader("Lecture par périmètre")
                st.dataframe(scoped, hide_index=True, width="stretch")
                st.caption("Les questions ont été classées d’après leur sujet. L’équipe devrait confirmer les sujets connexes et hors périmètre.")

    audit = read_csv("audit_tokenisation.csv")
    if audit:
        with st.expander("Troncation lors de l’entraînement"):
            st.table([{
                "Langue": LANGUAGES.get(r["language"], r["language"]),
                "Questions tronquées (%)": r["questions_tronquees_pct"],
                "Réponses tronquées (%)": r["reponses_tronquees_pct"],
            } for r in audit])


def top_bar():
    brand, language_column = st.columns([3.1, 1.05], vertical_alignment="center")
    brand.markdown(
        '<div class="atelier-brand"><div class="atelier-emblem" aria-hidden="true">J</div>'
        '<div><div class="atelier-wordmark">JardinBot</div>'
        '<div class="atelier-edition">L’atelier des plantes</div></div></div>',
        unsafe_allow_html=True,
    )
    language = language_column.selectbox(
        "Langue des conseils", tuple(LANGUAGES), format_func=LANGUAGES.__getitem__,
        key="atelier_language",
    )
    route = st.radio("Rubriques", tuple(NAVIGATION), format_func=NAVIGATION.__getitem__,
                     key="atelier_nav", label_visibility="collapsed", horizontal=True)
    return route or "assistant", language


st.set_page_config(page_title="JardinBot Atelier", page_icon="🌿", layout="wide", initial_sidebar_state="collapsed")
styles = (ROOT / "assets" / "atelier.css").read_text(encoding="utf-8")
st.markdown("<style>" + styles + "</style>", unsafe_allow_html=True)
st.session_state.setdefault("atelier_turns", [])
page, language = top_bar()
guides = read_guides()

if page == "assistant":
    assistant(language, guides, engine().model_status())
elif page == "diagnostic":
    page_heading("Observer une plante", "Croise les symptômes et les conditions de culture pour savoir quoi vérifier en premier.")
    render_diagnostic(language, guides, save_note)
elif page == "library":
    library(language, guides)
elif page == "journal":
    page_heading("Carnet de culture", "Garde tes observations, planifie tes gestes et emmène tes notes avec toi.")
    render_journal()
elif page == "quality":
    evaluation_page(guides, engine().model_status())
