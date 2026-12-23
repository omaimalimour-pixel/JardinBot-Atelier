"""Carnet de culture isolé par session, avec sauvegarde portable."""

from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta, timezone
from html import escape
from urllib.parse import urlsplit
from uuid import uuid4

import streamlit as st


_STATE = "jardinbot_atelier_journal"
_FORMAT = "jardinbot-carnet"
_MAX_ITEMS = 500
_MAX_BYTES = 20 * 1024 * 1024
_LANGUAGES = {"fr": "Français", "en": "English", "ar": "العربية", "es": "Español", "de": "Deutsch"}


def _journal() -> dict:
    if _STATE not in st.session_state:
        st.session_state[_STATE] = {"notes": [], "actions": []}
    return st.session_state[_STATE]


def _text(value, limit: int, *, required: bool = False) -> str:
    if not isinstance(value, str):
        raise ValueError("Un champ texte est invalide.")
    value = value.strip()
    if len(value) > limit or required and not value:
        raise ValueError("Un champ est vide ou dépasse la longueur autorisée.")
    return value


def _day(value, *, optional: bool = False):
    if optional and value is None:
        return None
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("Une date n’est pas au format AAAA-MM-JJ.")
    return date.fromisoformat(value).isoformat()


def _identifier(value) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[a-f0-9]{32}", value):
        raise ValueError("Un identifiant de fiche est invalide.")
    return value


def _web_url(value) -> str:
    if not isinstance(value, str) or len(value) > 500 or re.search(r"[\x00-\x20]", value):
        return ""
    try:
        target = urlsplit(value)
        if target.scheme in {"https", "http"} and target.hostname and not (target.username or target.password):
            return value
    except ValueError:
        pass
    return ""


def _read_sources(items, *, strict: bool) -> list:
    if not isinstance(items, (list, tuple)) or strict and len(items) > 6:
        raise ValueError("La liste de sources est invalide.")
    result = []
    for item in items[:6]:
        if not isinstance(item, dict):
            if strict:
                raise ValueError("Une source est invalide.")
            continue
        url = _web_url(item.get("url"))
        if strict and item.get("url") and not url:
            raise ValueError("Une source contient une adresse non valide.")
        if url:
            title = str(item.get("title") or "Source").strip()[:150]
            result.append({"title": title or "Source", "url": url})
    return result


def _parse_note(item: dict) -> dict:
    if not isinstance(item, dict):
        raise ValueError("Une observation est invalide.")
    language = item.get("language")
    tags = item.get("tags")
    if not isinstance(language, str) or language not in _LANGUAGES:
        raise ValueError("La langue d’une observation est invalide.")
    if not isinstance(tags, list) or len(tags) > 8:
        raise ValueError("La liste des mots-clés est invalide.")
    return {
        "id": _identifier(item.get("id")),
        "date": _day(item.get("date")),
        "title": _text(item.get("title"), 160, required=True),
        "plant": _text(item.get("plant"), 100),
        "detail": _text(item.get("detail"), 4000, required=True),
        "language": language,
        "tags": [_text(tag, 40, required=True) for tag in tags],
        "sources": _read_sources(item.get("sources", []), strict=True),
    }


def _parse_action(item: dict) -> dict:
    if not isinstance(item, dict) or type(item.get("done")) is not bool:
        raise ValueError("Une action est invalide.")
    return {
        "id": _identifier(item.get("id")),
        "title": _text(item.get("title"), 160, required=True),
        "plant": _text(item.get("plant"), 100),
        "due": _day(item.get("due"), optional=True),
        "created": _day(item.get("created")),
        "done": item["done"],
    }


def _parse_backup(blob: bytes) -> dict:
    if len(blob) > _MAX_BYTES:
        raise ValueError("Cette sauvegarde dépasse 20 Mo.")
    try:
        value = json.loads(blob.decode("utf-8-sig"))
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        raise ValueError("Le fichier doit être une sauvegarde JSON valide.") from None
    if (
        not isinstance(value, dict)
        or value.get("format") != _FORMAT
        or type(value.get("version")) is not int
        or value["version"] != 1
    ):
        raise ValueError("Ce fichier n’est pas une sauvegarde JardinBot reconnue.")
    result = {}
    for section, validator in (("notes", _parse_note), ("actions", _parse_action)):
        entries = value.get(section)
        if not isinstance(entries, list) or len(entries) > _MAX_ITEMS:
            raise ValueError(f"La sauvegarde doit contenir jusqu’à {_MAX_ITEMS} éléments par section.")
        result[section] = [validator(item) for item in entries]
    return result


def _fingerprint(item: dict) -> str:
    return json.dumps({key: value for key, value in item.items() if key != "id"}, sort_keys=True)


def _merge_section(local: list, imported: list) -> tuple[list, int, int]:
    merged = list(local)
    existing = {entry["id"]: entry for entry in local}
    fingerprints = {_fingerprint(entry) for entry in local}
    added = conflicts = 0
    for entry in imported:
        content = _fingerprint(entry)
        if content in fingerprints:
            continue
        if entry["id"] in existing:
            entry = {**entry, "id": uuid4().hex}
            conflicts += 1
        merged.append(entry)
        existing[entry["id"]] = entry
        fingerprints.add(content)
        added += 1
    if len(merged) > _MAX_ITEMS:
        raise ValueError(f"La fusion dépasserait la limite de {_MAX_ITEMS} éléments dans une section.")
    return merged, added, conflicts


def save_note(title, detail, language="fr", sources=()) -> bool:
    """Ajoute une réponse ou une fiche aux observations de la session."""
    title = str(title or "").strip()[:160]
    detail = str(detail or "").strip()[:4000]
    if not title or not detail:
        return False
    notes = _journal()["notes"]
    source_list = _read_sources(list(sources or ()), strict=False)
    language = language if language in _LANGUAGES else "fr"
    if len(notes) >= _MAX_ITEMS or any(
        note["title"] == title and note["detail"] == detail and note["language"] == language
        for note in notes
    ):
        return False
    notes.append({
        "id": uuid4().hex, "date": date.today().isoformat(), "title": title,
        "plant": "", "detail": detail, "language": language,
        "tags": ["Conseil sauvegardé"], "sources": source_list,
    })
    return True


def journal_counts() -> dict:
    """Compte les observations et les actions ouvertes pour la page d’accueil."""
    state = _journal()
    today = date.today().isoformat()
    open_actions = [entry for entry in state["actions"] if not entry["done"]]
    return {
        "notes": len(state["notes"]),
        "open_actions": len(open_actions),
        "overdue": sum(bool(entry["due"] and entry["due"] < today) for entry in open_actions),
    }


def _display_date(value: str) -> str:
    return date.fromisoformat(value).strftime("%d/%m/%Y")


def _plain_body(text: str, language: str, *, title: bool = False) -> None:
    direction = "rtl" if language == "ar" else "ltr"
    value = escape(text)
    if title:
        value = f"<strong>{value}</strong>"
    st.markdown(
        f'<div dir="{direction}" style="white-space:pre-wrap;overflow-wrap:anywhere">{value}</div>',
        unsafe_allow_html=True,
    )


def _submitted(section: str, message: str) -> None:
    key = f"gjn_form_{section}"
    st.session_state[key] = st.session_state.get(key, 0) + 1
    st.session_state["gjn_flash"] = message
    st.rerun()


def _render_observations(notes: list) -> None:
    revision = st.session_state.get("gjn_form_observation", 0)
    with st.expander("Ajouter une observation", expanded=not notes):
        with st.form(f"gjn_observe_{revision}"):
            date_col, plant_col = st.columns(2)
            observed = date_col.date_input("Date de l’observation", value=date.today(), format="DD/MM/YYYY")
            plant = plant_col.text_input("Plante ou parcelle", max_chars=100, placeholder="Ex. Basilic du balcon")
            title = st.text_input("Titre", max_chars=160, placeholder="Ex. Feuilles qui se recroquevillent")
            detail = st.text_area("Ce que j’ai observé", max_chars=4000, placeholder="Décris les changements et leur contexte.")
            tags = st.text_input("Mots-clés séparés par des virgules", max_chars=320, placeholder="arrosage, balcon")
            submitted = st.form_submit_button("Enregistrer l’observation", type="primary")
        if submitted:
            if not title.strip() or not detail.strip():
                st.warning("Renseigne un titre et une observation.")
            elif len(notes) >= _MAX_ITEMS:
                st.warning("Le carnet contient déjà le nombre maximal d’observations.")
            else:
                notes.append({
                    "id": uuid4().hex,
                    "date": observed.isoformat(), "title": title.strip(), "plant": plant.strip(),
                    "detail": detail.strip(), "language": "fr",
                    "tags": list(dict.fromkeys(tag.strip()[:40] for tag in tags.split(",") if tag.strip()))[:8],
                    "sources": [],
                })
                _submitted("observation", "Observation enregistrée")

    if not notes:
        st.info("Enregistre une observation ou ajoute au carnet un conseil depuis une autre page.")
        return

    term = st.text_input("Chercher dans le carnet", placeholder="Plante, mot-clé ou texte", key="gjn_filter").casefold().strip()
    visible = [
        note for note in notes
        if term in " ".join((note["title"], note["plant"], note["detail"], *note["tags"])).casefold()
    ]
    if not visible:
        st.info("Aucune observation ne correspond à cette recherche.")
    visible.sort(key=lambda item: item["date"], reverse=True)
    for note in visible:
        with st.container(border=True):
            _plain_body(note["title"], note["language"], title=True)
            meta = [_display_date(note["date"]), note["plant"], _LANGUAGES[note["language"]], *note["tags"]]
            st.caption(" · ".join(value for value in meta if value))
            _plain_body(note["detail"], note["language"])
            for source in note["sources"]:
                st.link_button(f'Source · {source["title"]}', source["url"])


def _toggle_action(identifier: str) -> None:
    for action in _journal()["actions"]:
        if action["id"] == identifier:
            action["done"] = not action["done"]
            return


def _render_actions(actions: list) -> None:
    revision = st.session_state.get("gjn_form_action", 0)
    with st.expander("Planifier une action", expanded=not actions):
        with st.form(f"gjn_action_{revision}"):
            title = st.text_input("Action", max_chars=160, placeholder="Ex. Vérifier le drainage")
            plant_col, date_col = st.columns(2)
            plant = plant_col.text_input("Plante ou parcelle", max_chars=100, key=f"gjn_action_plant_{revision}")
            due = date_col.date_input("Échéance facultative", value=None, format="DD/MM/YYYY", key=f"gjn_due_{revision}")
            submitted = st.form_submit_button("Ajouter l’action", type="primary")
        if submitted:
            if not title.strip():
                st.warning("Renseigne l’action à planifier.")
            elif len(actions) >= _MAX_ITEMS:
                st.warning("Le carnet contient déjà le nombre maximal d’actions.")
            else:
                actions.append({
                    "id": uuid4().hex, "title": title.strip(), "plant": plant.strip(),
                    "due": due.isoformat() if due else None, "created": date.today().isoformat(), "done": False,
                })
                _submitted("action", "Action ajoutée")
    if not actions:
        st.info("Les interventions à faire apparaîtront ici.")
        return

    show_done = st.toggle("Afficher les actions terminées", value=True, key="gjn_show_done")
    visible = [action for action in actions if show_done or not action["done"]]
    today = date.today().isoformat()
    visible.sort(key=lambda item: (item["done"], item["due"] or "9999-12-31", item["created"]))
    if not visible:
        st.info("Toutes les actions sont terminées.")
    for action in visible:
        with st.container(border=True):
            _plain_body(action["title"], "fr", title=True)
            labels = [action["plant"]]
            if action["done"]:
                labels.append("Terminée")
            elif action["due"] and action["due"] < today:
                labels.append("En retard")
            elif action["due"] == today:
                labels.append("Aujourd’hui")
            if action["due"]:
                labels.append(_display_date(action["due"]))
            else:
                labels.append("Sans date")
            st.caption(" · ".join(label for label in labels if label))
            st.button(
                "Rouvrir" if action["done"] else "Marquer terminée",
                key=f'gjn_done_{action["id"]}',
                on_click=_toggle_action,
                args=(action["id"],),
            )


def _ics_text(value: str) -> str:
    return value.replace("\\", "\\\\").replace("\r\n", "\n").replace("\r", "\n").replace(
        "\n", "\\n"
    ).replace(",", "\\,").replace(";", "\\;")


def _fold_line(line: str) -> str:
    size = 0
    fragments = []
    current = []
    for char in line:
        width = len(char.encode("utf-8"))
        if size + width > 75:
            fragments.append("".join(current))
            current, size = [" "], 1
        current.append(char)
        size += width
    fragments.append("".join(current))
    return "\r\n".join(fragments)


def _calendar(actions: list) -> bytes:
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//JardinBot//Carnet de culture//FR", "CALSCALE:GREGORIAN"]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    for action in actions:
        if action["done"] or not action["due"]:
            continue
        day = date.fromisoformat(action["due"])
        lines.extend([
            "BEGIN:VEVENT",
            f'UID:{action["id"]}@jardinbot',
            f"DTSTAMP:{stamp}",
            f"DTSTART;VALUE=DATE:{day:%Y%m%d}",
            f"DTEND;VALUE=DATE:{day + timedelta(days=1):%Y%m%d}" if day < date.max else "TRANSP:TRANSPARENT",
            f'SUMMARY:{_ics_text(action["title"])}',
            f'DESCRIPTION:{_ics_text(action["plant"])}',
            "END:VEVENT",
        ])
    lines.append("END:VCALENDAR")
    return ("\r\n".join(map(_fold_line, lines)) + "\r\n").encode("utf-8")


def _render_backup(state: dict) -> None:
    st.markdown("**Sauvegarder ton carnet**")
    st.caption("Ce carnet reste dans la session en cours. Utilise la sauvegarde JSON pour le reprendre plus tard.")
    backup = {"format": _FORMAT, "version": 1, "notes": state["notes"], "actions": state["actions"]}
    st.download_button(
        "Télécharger le carnet (JSON)", json.dumps(backup, ensure_ascii=False, indent=2),
        file_name="jardinbot_carnet.json", mime="application/json", on_click="ignore",
    )
    st.download_button(
        "Exporter les actions dans un agenda (.ics)", _calendar(state["actions"]),
        file_name="jardinbot_actions.ics", mime="text/calendar",
        disabled=not any(action["due"] and not action["done"] for action in state["actions"]),
        on_click="ignore",
    )

    st.markdown("**Restaurer une sauvegarde**")
    st.caption("Les éléments identiques sont ignorés. Si un élément a deux versions, elles sont conservées.")
    upload = st.file_uploader("Sauvegarde JardinBot (.json)", type=("json",), key="gjn_upload")
    if st.button("Fusionner avec mon carnet", disabled=upload is None, key="gjn_load"):
        try:
            if upload.size > _MAX_BYTES:
                raise ValueError("Cette sauvegarde dépasse 20 Mo.")
            incoming = _parse_backup(upload.getvalue())
            notes, added_notes, conflicts_notes = _merge_section(state["notes"], incoming["notes"])
            actions, added_actions, conflicts_actions = _merge_section(state["actions"], incoming["actions"])
        except ValueError as error:
            st.error(str(error))
        else:
            st.session_state[_STATE] = {"notes": notes, "actions": actions}
            st.session_state["gjn_import_report"] = (added_notes, added_actions, conflicts_notes + conflicts_actions)
            st.rerun()
    if "gjn_import_report" in st.session_state:
        add_notes, add_actions, conflicts = st.session_state.pop("gjn_import_report")
        st.success(f"Fusion terminée · {add_notes} observation(s), {add_actions} action(s) ajoutée(s).")
        if conflicts:
            st.caption(f"{conflicts} version(s) en conflit conservée(s) séparément.")


def render_journal() -> None:
    state = _journal()
    counts = journal_counts()
    if "gjn_flash" in st.session_state:
        st.toast(st.session_state.pop("gjn_flash"))
    notes, actions, overdue = st.columns(3)
    notes.metric("Observations", counts["notes"])
    actions.metric("Actions à faire", counts["open_actions"])
    overdue.metric("En retard", counts["overdue"])
    observations, pending, backup = st.tabs(["Observations", "Actions", "Sauvegarde"])
    with observations:
        _render_observations(state["notes"])
    with pending:
        _render_actions(state["actions"])
    with backup:
        _render_backup(state)
