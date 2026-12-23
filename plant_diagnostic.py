"""Aide à l'observation de plantes à partir de signes déclarés."""

from dataclasses import dataclass
from html import escape
from urllib.parse import urlsplit

import streamlit as st


PLACES = {
    "indoor": "En pot à l’intérieur",
    "outdoor": "En pot à l’extérieur",
    "bed": "En pleine terre",
    "unknown": "Autre ou inconnu",
}
SYMPTOMS = {
    "unknown": "Choisir ce que tu observes",
    "wilt": "Feuilles qui tombent ou se fanent",
    "yellow": "Feuilles qui jaunissent",
    "crisp": "Bords secs ou bruns",
    "powder": "Dépôt blanc ou gris",
    "insects": "Petits insectes ou feuilles collantes",
    "stretch": "Tiges longues et fines",
    "slow": "Croissance ralentie",
}
MOISTURE = {
    "unknown": "Je n’ai pas encore vérifié",
    "dry": "Sec sous la surface",
    "damp": "Légèrement humide",
    "wet": "Très humide ou détrempé",
}
CHECKS = {
    "standing": "Eau stagnante ou pot sans évacuation",
    "soft_roots": "Racines brunes et molles",
    "crowded": "Racines très serrées dans le pot",
    "low_light": "Endroit peu lumineux",
    "colonies": "Petits insectes groupés sur des pousses",
    "sticky": "Feuilles collantes",
    "powdery": "Dépôt d’aspect farineux",
    "cold": "Exposition récente au gel ou au froid",
}
SOURCES = {
    "arrosage": (
        "RHS · Arroser les plantes en pot",
        "https://www.rhs.org.uk/container-gardening/how-to-water-containers",
    ),
    "pourriture-racines": (
        "Université du Wisconsin · Pourriture des racines",
        "https://hort.extension.wisc.edu/articles/root-rots-houseplants/",
    ),
    "pucerons": (
        "RHS · Reconnaître les pucerons",
        "https://www.rhs.org.uk/biodiversity/aphids",
    ),
    "oidium": (
        "Université du Minnesota · Reconnaître l’oïdium",
        "https://extension.umn.edu/garden-and-home/yard-and-garden/gardening-in-minnesota/yard-and-garden-problems/powdery-mildew-in-the-flower-garden",
    ),
    "lumiere": (
        "Université du Minnesota · Éclairage des plantes et des semis",
        "https://extension.umn.edu/garden-and-home/yard-and-garden/gardening-in-minnesota/lighting-for-indoor-plants",
    ),
    "rempotage": (
        "RHS · Vérifier les racines et rempoter",
        "https://www.rhs.org.uk/container-gardening/how-to-repot-a-plant",
    ),
    "gel": (
        "RHS · Protéger les jeunes plants du gel",
        "https://www.rhs.org.uk/garden-jobs/when-to-plant-out-tender-plants-avoiding-late-frosts",
    ),
}


@dataclass(frozen=True)
class Observation:
    plant: str = ""
    place: str = "unknown"
    symptom: str = "unknown"
    moisture: str = "unknown"
    checks: frozenset[str] = frozenset()


@dataclass(frozen=True)
class Lead:
    key: str
    title: str
    score: int
    evidence: tuple[str, ...]
    caveats: tuple[str, ...]
    next_step: str


def assess_observation(observation: Observation) -> tuple[Lead, ...]:
    """Return the strongest leads, using only the selected observations."""
    s, m, c = observation.symptom, observation.moisture, observation.checks
    in_pot = observation.place in {"indoor", "outdoor"}
    candidates: list[Lead] = []

    def add(key, title, signals, caveats, next_step):
        evidence = [item for item in signals if item[0]]
        counter = tuple(message for active, message in caveats if active)
        score = sum(weight for _, weight, _ in evidence) - 2 * len(counter)
        if score >= 3:
            candidates.append(
                Lead(key, title, score, tuple(message for _, _, message in evidence), counter, next_step)
            )

    add(
        "arrosage", "Substrat trop sec",
        (
            (m == "dry", 3, "Le substrat est sec sous la surface."),
            (s in {"wilt", "crisp"}, 1, "Le feuillage flétrit ou se dessèche."),
        ),
        (("standing" in c, "L’eau stagnante invite à vérifier l’humidité à plusieurs endroits."),),
        ("Vérifie l’humidité autour de la motte et les besoins de cette plante. "
         "Si elle a besoin d’eau, arrose progressivement et laisse l’excédent s’égoutter.")
        if in_pot else
        "Vérifie l’humidité près des racines et les besoins en eau de l’espèce avant d’arroser.",
    )
    add(
        "pourriture-racines", "Humidité excessive autour des racines",
        (
            (m == "wet", 2, "Le substrat est très humide."),
            (s in {"wilt", "yellow"}, 1, "Le feuillage flétrit ou jaunit."),
            ("standing" in c, 2, "Tu as observé de l’eau stagnante ou un pot sans évacuation."),
            ("soft_roots" in c, 4, "Tu as observé des racines brunes et molles."),
        ),
        ((m == "dry", "Le substrat est sec au point contrôlé. Vérifie aussi le centre de la motte."),),
        ("Vide la soucoupe et vérifie les trous d’évacuation. Avant le prochain arrosage, vérifie l’humidité à nouveau."
         if in_pot else
         "Vérifie si l’eau s’accumule autour du pied de la plante et observe son évolution avant de modifier l’arrosage."),
    )
    add(
        "lumiere", "Lumière insuffisante",
        (
            (s == "stretch", 3, "De longues tiges fines ont été observées."),
            ("low_light" in c, 2, "L’emplacement reçoit peu de lumière."),
            (s == "slow", 1, "La croissance a ralenti."),
        ),
        (),
        "Compare l’emplacement aux besoins de l’espèce, puis observe les nouvelles pousses après un déplacement progressif vers plus de lumière.",
    )
    add(
        "pucerons", "Pucerons ou autres insectes à identifier",
        (
            (s == "insects", 3, "Tu signales des petits insectes ou des feuilles collantes."),
            ("colonies" in c, 3, "Des insectes sont groupés sur des pousses."),
            ("sticky" in c, 1, "Les feuilles collent."),
        ),
        (),
        "Examine le dessous des feuilles et les jeunes pousses. Prends une photo de près pour identifier les insectes avant d’agir.",
    )
    add(
        "oidium", "Dépôt poudreux compatible avec l’oïdium",
        (
            (s == "powder", 2, "Un dépôt blanc ou gris est visible."),
            ("powdery" in c, 3, "Le dépôt a un aspect farineux."),
        ),
        (),
        "Vérifie si le dépôt s’étend à de nouvelles feuilles. Si les plantes se touchent, espace les pots pour faciliter la circulation de l’air.",
    )
    add(
        "rempotage", "Racines à l’étroit",
        (
            (in_pot and "crowded" in c, 4, "Les racines occupent beaucoup de place dans le pot."),
            (in_pot and s == "slow", 1, "La croissance a ralenti."),
        ),
        (("soft_roots" in c, "Des racines molles justifient aussi de vérifier le drainage."),),
        "Observe si les racines forment une masse serrée autour de la motte et si les trous d’évacuation sont libres avant d’envisager un rempotage.",
    )
    add(
        "gel", "Effet possible du froid",
        (
            ("cold" in c, 3, "Tu signales une exposition récente au froid ou au gel."),
            ("cold" in c and s in {"wilt", "crisp"}, 1, "Le feuillage est fané ou bruni."),
        ),
        (),
        "Note la date de l’épisode froid, vérifie la tolérance de l’espèce et mets les jeunes plants en pot à l’abri si une nouvelle gelée est prévue.",
    )
    return tuple(sorted(candidates, key=lambda lead: lead.score, reverse=True)[:3])


def _guide_for(guides, key, language):
    return next((guide for guide in guides if guide.get("id") == f"{key}-{language}"), None)


def _source_for(guides, key, language):
    guide = _guide_for(guides, key, language)
    url = guide.get("source_url", "") if guide else ""
    parts = urlsplit(url)
    if parts.scheme == "https" and parts.hostname and guide.get("source_title"):
        return {"title": guide["source_title"], "url": url}
    title, url = SOURCES[key]
    return {"title": title, "url": url}


def _render_results(observation, leads, language, guides, on_save):
    plant = observation.plant or "Plante sans nom"
    st.caption(f"{plant} · {PLACES[observation.place]}")
    st.markdown("**Ce qui ressort de ton observation**")
    if observation.symptom == "powder" and "powdery" not in observation.checks:
        st.info("Vérifie l’aspect du dépôt et observe s’il apparaît sur d’autres feuilles avant de privilégier une piste.")
    if observation.moisture == "dry" and "standing" in observation.checks:
        st.info("Le substrat sec et l’eau stagnante donnent des indications différentes. Compare l’humidité au centre et sur les bords du pot.")
    if not leads:
        st.info("Il manque un signe précis pour classer les pistes. Vérifie l’humidité sous la surface et examine le dessous des feuilles.")
        return

    st.caption("Les pistes sont classées d’après tes observations. Un même symptôme peut avoir plusieurs causes.")
    sources = []
    report = [
        f"Lieu : {PLACES[observation.place]}",
        f"Symptôme : {SYMPTOMS[observation.symptom]}",
        f"Humidité : {MOISTURE[observation.moisture]}",
    ]
    if observation.checks:
        report.append("Signes observés : " + ", ".join(CHECKS[key] for key in CHECKS if key in observation.checks))

    for index, lead in enumerate(leads):
        source = _source_for(guides, lead.key, language)
        sources.append(source)
        with st.expander(lead.title, expanded=index == 0):
            st.markdown("**Indices observés**")
            for text in lead.evidence:
                st.markdown(f"• {text}")
            for caveat in lead.caveats:
                st.caption(caveat)
            st.markdown("**Vérification à faire**")
            st.write(lead.next_step)
            guide = _guide_for(guides, lead.key, language)
            if guide and language != "fr":
                direction = "rtl" if language == "ar" else "ltr"
                st.caption("Fiche dans la langue choisie")
                st.markdown(f'<div dir="{direction}">{escape(guide["answer"])}</div>', unsafe_allow_html=True)
            st.link_button(source["title"], source["url"])
        report.extend(["", lead.title, *lead.evidence, *lead.caveats, lead.next_step])

    if st.button("Conserver l’observation", key="diagnostic_keep", width="stretch"):
        on_save(f"Observation · {plant}", "\n".join(report), "fr", sources)
        st.toast("Observation ajoutée au carnet.")


def render_diagnostic(language, guides, on_save):
    """Render the observation form and let the app save a report."""

    form_col, result_col = st.columns([1, 1.16], gap="large")
    with form_col:
        with st.form("guided_plant_observation", border=True):
            plant = st.text_input("Plante (facultatif)", placeholder="Ex. basilic du balcon", max_chars=72)
            place = st.selectbox("Où pousse-t-elle ?", list(PLACES), index=3, format_func=PLACES.get)
            symptom = st.selectbox("Signe principal", list(SYMPTOMS), format_func=SYMPTOMS.get)
            moisture = st.selectbox("Humidité au niveau des racines", list(MOISTURE), format_func=MOISTURE.get)
            checks = st.multiselect(
                "Autres signes observés",
                list(CHECKS),
                format_func=CHECKS.get,
                placeholder="Ajoute les indices que tu as vérifiés",
            )
            submitted = st.form_submit_button("Comparer les pistes", type="primary", width="stretch")

    if submitted:
        observation = Observation(plant.strip(), place, symptom, moisture, frozenset(checks))
        st.session_state["atelier_last_observation"] = observation

    with result_col:
        observation = st.session_state.get("atelier_last_observation")
        if observation is None:
            with st.container(border=True):
                st.markdown("**Avant de comparer**")
                st.markdown("• Touche le substrat sous la surface.\n\n"
                            "• Retourne quelques feuilles pour regarder le revers.\n\n"
                            "• Note si la plante a récemment changé de place.")
                st.caption("Un même signe peut avoir plusieurs causes. Les observations servent à orienter la prochaine vérification.")
        else:
            _render_results(observation, assess_observation(observation), language, guides, on_save)
