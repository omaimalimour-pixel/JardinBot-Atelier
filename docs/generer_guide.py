from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "Guide_Explicatif_JardinBot.pdf"
CAPTURES = ROOT / "captures"

INK = colors.HexColor("#173A30")
GREEN = colors.HexColor("#2D6249")
MINT = colors.HexColor("#EAF1E8")
PAPER = colors.HexColor("#FAF9F3")
GOLD = colors.HexColor("#D4A451")
MUTED = colors.HexColor("#52645A")
LINE = colors.HexColor("#D6DED4")
RED = colors.HexColor("#9D453B")

FONT_CANDIDATES = [
    (Path(r"C:\Windows\Fonts"), "segoeui.ttf", "segoeuib.ttf", "georgia.ttf", "georgiab.ttf"),
    (Path("/usr/share/fonts/truetype/dejavu"), "DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "DejaVuSerif.ttf", "DejaVuSerif-Bold.ttf"),
]
FONT_DIR, SANS, SANS_BOLD, SERIF, SERIF_BOLD = next(
    (directory, sans, sans_bold, serif, serif_bold)
    for directory, sans, sans_bold, serif, serif_bold in FONT_CANDIDATES
    if all((directory / name).is_file() for name in (sans, sans_bold, serif, serif_bold))
)
pdfmetrics.registerFont(TTFont("JardinSans", str(FONT_DIR / SANS)))
pdfmetrics.registerFont(TTFont("JardinSans-Bold", str(FONT_DIR / SANS_BOLD)))
pdfmetrics.registerFont(TTFont("JardinSerif", str(FONT_DIR / SERIF)))
pdfmetrics.registerFont(TTFont("JardinSerif-Bold", str(FONT_DIR / SERIF_BOLD)))

PAGE_W, PAGE_H = A4
MARGIN = 42
CONTENT_W = PAGE_W - 2 * MARGIN

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(
    name="BodyFR", fontName="JardinSans", fontSize=9.5, leading=13.7,
    textColor=INK, spaceAfter=6,
))
styles.add(ParagraphStyle(
    name="SmallFR", fontName="JardinSans", fontSize=8.2, leading=11.2,
    textColor=MUTED, spaceAfter=3,
))
styles.add(ParagraphStyle(
    name="H1FR", fontName="JardinSerif-Bold", fontSize=23, leading=27,
    textColor=INK, spaceBefore=2, spaceAfter=7,
))
styles.add(ParagraphStyle(
    name="H2FR", fontName="JardinSans-Bold", fontSize=12, leading=15,
    textColor=GREEN, spaceBefore=7, spaceAfter=4,
))
styles.add(ParagraphStyle(
    name="KickerFR", fontName="JardinSans-Bold", fontSize=8, leading=10,
    textColor=GOLD, spaceAfter=5,
))
styles.add(ParagraphStyle(
    name="CoverTitleFR", fontName="JardinSerif-Bold", fontSize=31, leading=36,
    textColor=colors.white, alignment=TA_LEFT,
))
styles.add(ParagraphStyle(
    name="CoverSubFR", fontName="JardinSans", fontSize=12, leading=17,
    textColor=colors.HexColor("#E4EEE5"),
))
styles.add(ParagraphStyle(
    name="CoverTagFR", fontName="JardinSans-Bold", fontSize=8, leading=11,
    textColor=GOLD, alignment=TA_LEFT,
))
styles.add(ParagraphStyle(
    name="CellFR", fontName="JardinSans", fontSize=8.3, leading=11,
    textColor=INK,
))
styles.add(ParagraphStyle(
    name="CellHeadFR", fontName="JardinSans-Bold", fontSize=8.3, leading=11,
    textColor=colors.white,
))
styles.add(ParagraphStyle(
    name="CardFR", fontName="JardinSans-Bold", fontSize=9, leading=12,
    textColor=INK, alignment=TA_CENTER,
))
styles.add(ParagraphStyle(
    name="ScreenCaptionFR", fontName="JardinSans", fontSize=8, leading=10.5,
    textColor=MUTED, alignment=TA_CENTER,
))


def para(text: str, style: str = "BodyFR") -> Paragraph:
    return Paragraph(text, styles[style])


def cell(text: str, header: bool = False) -> Paragraph:
    return para(text, "CellHeadFR" if header else "CellFR")


def section_title(kicker: str, title: str, intro: str | None = None) -> list:
    flow = [para(kicker.upper(), "KickerFR"), para(title, "H1FR")]
    if intro:
        flow.append(para(intro, "BodyFR"))
    return flow


def box(title: str, body: str, background=MINT, accent=GREEN):
    content = [
        para(f'<font color="{accent.hexval()}"><b>{title}</b></font>', "BodyFR"),
        para(body, "SmallFR"),
    ]
    table = Table([[content]], colWidths=[CONTENT_W])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), background),
        ("BOX", (0, 0), (-1, -1), 0.5, LINE),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return table


def table(rows, widths, header=True, row_bgs=True):
    data = [[cell(str(value), header=(header and row == 0)) for value in row_data]
            for row, row_data in enumerate(rows)]
    result = Table(data, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    commands = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.45, LINE),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]
    if header:
        commands.append(("BACKGROUND", (0, 0), (-1, 0), GREEN))
    if row_bgs:
        start = 1 if header else 0
        for index in range(start, len(rows)):
            if (index - start) % 2 == 1:
                commands.append(("BACKGROUND", (0, index), (-1, index), PAPER))
    result.setStyle(TableStyle(commands))
    return result


def cover_stats():
    labels = [
        "5 langues<br/><font name='JardinSans' size='7'>FR · EN · AR · ES · DE</font>",
        "600 exemples<br/><font name='JardinSans' size='7'>420 / 90 / 90</font>",
        "5 rubriques<br/><font name='JardinSans' size='7'>Assistant · Diagnostic · ...</font>",
        "12 tests<br/><font name='JardinSans' size='7'>locaux et automatisés</font>",
    ]
    card = Table([[para(label, "CardFR") for label in labels]], colWidths=[CONTENT_W / 4] * 4)
    card.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F0F3EA")),
        ("BOX", (0, 0), (-1, -1), 0.5, LINE),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, LINE),
        ("TOPPADDING", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]))
    return card


def cover_page(story):
    cover = Table([
        [para("GUIDE DE COMPRÉHENSION · ÉDITION ÉQUIPE", "CoverTagFR")],
        [Spacer(1, 12)],
        [para("JardinBot<br/>expliqué simplement", "CoverTitleFR")],
        [Spacer(1, 10)],
        [para("Les données, le modèle mT5 et une visite illustrée de l’application.", "CoverSubFR")],
        [Spacer(1, 22)],
        [para("PROJET MULTILINGUE · FRANÇAIS · ANGLAIS · ARABE · ESPAGNOL · ALLEMAND", "CoverTagFR")],
    ], colWidths=[CONTENT_W])
    cover.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), INK),
        ("LEFTPADDING", (0, 0), (-1, -1), 23),
        ("RIGHTPADDING", (0, 0), (-1, -1), 23),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.extend([Spacer(1, 48), cover, Spacer(1, 18), cover_stats(), Spacer(1, 34)])
    story.append(para("À quoi sert ce guide ?", "H2FR"))
    story.append(para(
        "À comprendre le chemin complet du projet, les mots techniques rencontrés dans les notebooks et "
        "les actions possibles dans l’application. Les captures viennent de la démonstration locale de JardinBot Atelier.",
        "BodyFR",
    ))
    story.append(para("Version préparée le 24 décembre 2026 · Dépôt public : github.com/omaimalimour-pixel/JardinBot-Atelier", "SmallFR"))
    story.append(PageBreak())


def page_project(story):
    story.extend(section_title("01 · Vue d’ensemble", "Quel est le projet ?",
        "JardinBot est un assistant de jardinage. Il aide à chercher un conseil, observer un problème et organiser des gestes d’entretien dans cinq langues."))
    story.append(para("Le parcours du projet", "H2FR"))
    steps = [
        "1 · Collecter<br/>Questions et réponses",
        "2 · Préparer<br/>Nettoyer et séparer",
        "3 · Tokeniser<br/>Texte vers nombres",
        "4 · Entraîner<br/>Ajuster mT5",
        "5 · Utiliser<br/>Application Streamlit",
    ]
    flow = Table([[para(s, "CardFR") for s in steps]], colWidths=[CONTENT_W / 5] * 5)
    flow.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), MINT),
        ("BOX", (0, 0), (-1, -1), 0.5, LINE),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, LINE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 12),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.extend([flow, Spacer(1, 8)])
    story.append(para("Technologies et rôle", "H2FR"))
    story.append(table([
        ["Outil", "Rôle dans le projet"],
        ["Python 3.11", "Langage utilisé pour les données, les notebooks et l’application."],
        ["Google Colab + GPU Tesla T4", "Environnement cloud pour lancer l’entraînement mT5."],
        ["Transformers + PyTorch", "Chargement, ajustement et génération avec le modèle mT5."],
        ["SentencePiece", "Découpage du texte utilisé par le tokenizer mT5."],
        ["Streamlit", "Interface web avec cinq rubriques interactives."],
        ["GitHub + Actions", "Partager le code et relancer automatiquement les tests."],
    ], [145, CONTENT_W - 145]))
    story.append(Spacer(1, 10))
    story.append(box("Deux modes à distinguer",
        "<b>Conseil sourcé :</b> l’application retrouve une fiche et affiche sa référence. "
        "<b>mT5 :</b> le modèle génère une réponse à partir des poids entraînés. Dans la version lancée localement, "
        "le premier mode est actif; le checkpoint mT5 n’est pas intégré au dépôt."))
    story.append(PageBreak())


def page_data(story):
    story.extend(section_title("02 · Données et préparation", "D’où viennent les exemples ?",
        "Le membre 1 a préparé un jeu de questions-réponses de jardinage, puis l’a organisé pour le travail multilingue et l’entraînement."))
    story.append(para("Jeu préparé pour mT5", "H2FR"))
    story.append(table([
        ["Langue", "Entraînement", "Validation", "Test", "Total"],
        ["Français", "84", "18", "18", "120"],
        ["Anglais", "84", "18", "18", "120"],
        ["Arabe", "84", "18", "18", "120"],
        ["Espagnol", "84", "18", "18", "120"],
        ["Allemand", "84", "18", "18", "120"],
        ["Total", "420", "90", "90", "600"],
    ], [105, 90, 90, 75, CONTENT_W - 360]))
    story.append(Spacer(1, 7))
    story.append(para(
        "Les lignes traduites d’une même question d’origine restent dans la même partition. Cela évite qu’une question "
        "se retrouve à l’entraînement dans une langue et au test dans une autre.", "SmallFR"))
    story.append(para(
        "Source du corpus : <link href='https://www.kaggle.com/datasets/gabriellaamorim/gardening-q-and-a' color='#2D6249'>Gardening_Q&amp;A sur Kaggle</link>. "
        "Les traductions issues du projet doivent être relues avant diffusion.", "SmallFR"))
    story.append(para("Les étapes, en mots simples", "H2FR"))
    story.append(table([
        ["Terme", "Explication"],
        ["Corpus / dataset", "Collection d’exemples question-réponse utilisée pour construire et évaluer le chatbot."],
        ["Nettoyage", "Repérer les cellules vides, doublons et textes inutilisables avant de garder les paires."],
        ["Traduction", "Créer des versions française, anglaise, arabe, espagnole et allemande; faire relire les traductions par l’équipe."],
        ["Train / validation / test", "Apprendre / choisir les réglages / mesurer le résultat final sur des exemples tenus à part."],
        ["Fiche sourcée", "Conseil horticole rédigé avec un lien de référence. Le dépôt ajoute 65 fiches sur 13 sujets."],
    ], [135, CONTENT_W - 135]))
    story.append(Spacer(1, 8))
    story.append(box("Attention à la taille des deux collections",
        "Les <b>600 exemples</b> servent au parcours mT5. Les <b>65 fiches sourcées</b> enrichissent la recherche de l’application. "
        "Ce ne sont pas les mêmes éléments et les fiches ne prouvent pas la qualité du modèle.", background=PAPER))
    story.append(PageBreak())


def page_tokenizer_and_model(story):
    story.extend(section_title("03 · Tokenizer et mT5", "Comment une question devient une réponse ?",
        "Un modèle ne lit pas directement les phrases comme une personne. Le tokenizer les convertit d’abord en petites unités puis en nombres."))
    story.append(table([
        ["Mot", "Définition simple"],
        ["Tokenizer", "Outil qui découpe une phrase en unités de texte et attribue un identifiant numérique à chacune."],
        ["SentencePiece", "Méthode de découpage utilisée par le tokenizer multilingue de mT5."],
        ["input_ids", "La liste des nombres qui représente les mots ou morceaux de mots de la question."],
        ["attention_mask", "Une liste qui dit au modèle quelles positions contiennent du texte et lesquelles sont seulement du remplissage."],
        ["labels", "Les identifiants de la réponse attendue. Le modèle apprend à produire ces unités."],
        ["mT5", "Transformer multilingue qui lit une séquence de texte et produit une autre séquence, ici une réponse."],
        ["Époque", "Un passage complet sur les exemples d’entraînement."],
        ["Loss / perte", "Mesure l’écart entre la réponse produite et la réponse d’entraînement; une baisse est utile, mais ne garantit pas un bon conseil."],
    ], [125, CONTENT_W - 125]))
    story.append(Spacer(1, 8))
    story.append(box("Erreur SentencePiece rencontrée au début",
        "Le tokenizer ne pouvait pas lire le fichier <b>spiece.model</b>. Le notebook stabilisé fixe les versions de "
        "Transformers et SentencePiece et charge le tokenizer correspondant au modèle <b>google/mt5-small</b>."))
    story.append(Spacer(1, 9))
    story.append(para("Entraînement réalisé dans Colab", "H2FR"))
    story.append(para(
        "Les résultats fournis pour le 24 décembre décrivent cinq époques sur une Tesla T4, avec 420 exemples d’entraînement, "
        "90 de validation et 90 de test. L’époque 5 a été retenue. Le rapport mentionne aussi une archive "
        "<b>JardinBot_Membre2_Modele.zip</b> créée dans Google Drive (1,21 Go). Sa présence dans Drive n’implique pas qu’elle soit "
        "déjà installée dans l’application ou vérifiée dans GitHub.", "BodyFR"))
    story.append(para("Mesures du test pour l’exécution documentée le 24 décembre", "H2FR"))
    story.append(table([
        ["Langue", "ROUGE-L (%)", "BLEU", "chrF"],
        ["Français", "9,82", "2,00", "11,45"],
        ["Anglais", "13,79", "2,00", "14,87"],
        ["Arabe", "8,80", "1,24", "16,65"],
        ["Espagnol", "13,09", "1,20", "13,15"],
        ["Allemand", "10,01", "0,48", "11,88"],
    ], [CONTENT_W * .37, CONTENT_W * .22, CONTENT_W * .18, CONTENT_W * .23]))
    story.append(Spacer(1, 6))
    story.append(para(
        "Loss du test : 4,2221. Le rapport signale toutefois le marqueur spécial <b>&lt;extra_id_0&gt;</b> dans les sorties et "
        "des scores BLEU/ROUGE faibles. Le modèle a bien été entraîné; ces résultats ne valident pas encore la qualité de ses conseils.",
        "SmallFR"))
    story.append(para(
        "Pourquoi plusieurs fichiers donnent des chiffres différents ? Le fichier de métriques du 23 décembre correspond à un "
        "ancien essai de trois époques (loss non finie, BLEU/ROUGE à zéro). Le rapport du 24 décembre documente d’autres exécutions. "
        "Il faut garder chaque mesure avec la date et l’archive de son exécution.", "SmallFR"))
    story.append(para("Source des résultats : rapport d’équipe du 24 décembre 2026, annexe Colab; métriques historiques jointes au projet.", "SmallFR"))
    story.append(PageBreak())


def screen_page(story, kicker, title, intro, image_name, bullets, footer_note=None):
    story.extend(section_title(kicker, title, intro))
    path = CAPTURES / image_name
    image = Image(str(path), width=CONTENT_W - 20, height=(CONTENT_W - 20) * 906 / 1060)
    image.hAlign = "CENTER"
    story.append(image)
    story.append(Spacer(1, 4))
    story.append(para("Capture de la démonstration locale de JardinBot Atelier", "ScreenCaptionFR"))
    story.append(Spacer(1, 7))
    story.append(para("À quoi sert cet écran ?", "H2FR"))
    for bullet in bullets:
        story.append(para(f'<font color="{GREEN.hexval()}"><b>•</b></font> {bullet}', "BodyFR"))
    if footer_note:
        story.append(Spacer(1, 4))
        story.append(box("À retenir", footer_note, background=PAPER))
    story.append(PageBreak())


def page_screens(story):
    screen_page(story, "04 · Démonstration · 1/4", "Assistant", 
        "L’utilisateur pose une question. L’application affiche la réponse et son origine.",
        "assistant.png", [
            "Choisir la langue et poser une question ou ouvrir un exemple.",
            "Lire la réponse et ouvrir la source horticole.",
            "Garder un conseil pour le carnet.",
        ], "Sur cette capture, la réponse porte le label « Conseil issu du corpus ». C’est une fiche retrouvée, pas une génération mT5.")
    screen_page(story, "04 · Démonstration · 2/4", "Diagnostic guidé",
        "Le diagnostic croise des observations déclarées pour suggérer quoi vérifier en premier.",
        "diagnostic.png", [
            "Indiquer la plante, le signe, l’humidité et les autres observations visibles.",
            "Comparer les pistes et lire les indices qui les soutiennent.",
            "Conserver l’observation dans le carnet.",
        ], "Une piste est une aide à l’observation, pas une certitude ni un diagnostic professionnel.")
    screen_page(story, "04 · Démonstration · 3/4", "Bibliothèque",
        "La bibliothèque rassemble des fiches classées par thème avec une référence consultable.",
        "bibliotheque.png", [
            "Rechercher ou filtrer les fiches par thème.",
            "Comparer deux versions linguistiques côte à côte.",
            "Ouvrir la source, essayer la question dans l’assistant ou garder la fiche.",
        ], "Les 65 fiches ajoutées couvrent 13 sujets dans cinq langues; les traductions restent à relire en équipe.")
    screen_page(story, "04 · Démonstration · 4/4", "Carnet de culture",
        "Le carnet sert à garder des observations de plantes et à planifier des actions.",
        "carnet.png", [
            "Créer une observation datée avec plante, description et mots-clés.",
            "Suivre des actions à faire et leur date.",
            "Exporter une sauvegarde JSON ou des événements calendrier ICS.",
        ], "Le carnet est stocké dans la session. Télécharge le JSON pour garder une copie après la session.")
    story.extend(section_title("05 · Dernière rubrique", "Qualité et comment lancer l’application",
        "La cinquième rubrique complète la visite, même si cette capture n’est pas dans le guide visuel de départ."))
    story.append(table([
        ["Rubrique", "Ce qu’on y trouve"],
        ["Qualité", "Répartition des données, métriques de recherche et résultats historiques de mT5. Les métriques de recherche ne mesurent pas la génération du Transformer."],
        ["Démarrage local", "Dans le dépôt, lancer Lancer_JardinBot.cmd sous Windows, ou exécuter Streamlit avec Python 3.11."],
        ["Adresse locale", "http://127.0.0.1:8504 sur l’ordinateur où l’application est lancée."],
        ["GitHub", "Le code est public. Le lien Streamlit public reste à publier; il ne faut pas confondre l’adresse locale avec une URL Internet."],
    ], [115, CONTENT_W - 115]))
    story.append(Spacer(1, 8))
    story.append(box("État du projet en une phrase",
        "Les données, les cinq rubriques, les tests et l’entraînement Colab existent. L’application locale fonctionne en recherche sourcée. "
        "Il reste à contrôler les sorties mT5, intégrer un export validé et publier une URL publique.", background=MINT))


def draw_page(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(INK)
    canvas.rect(0, PAGE_H - 10, PAGE_W, 10, fill=1, stroke=0)
    canvas.setStrokeColor(LINE)
    canvas.line(MARGIN, 34, PAGE_W - MARGIN, 34)
    canvas.setFont("JardinSans", 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(MARGIN, 21, "JardinBot · guide du projet et de l’application")
    canvas.drawRightString(PAGE_W - MARGIN, 21, f"{doc.page}")
    canvas.restoreState()


def main():
    story = []
    cover_page(story)
    page_project(story)
    page_data(story)
    page_tokenizer_and_model(story)
    page_screens(story)
    doc = SimpleDocTemplate(
        str(OUTPUT), pagesize=A4, rightMargin=MARGIN, leftMargin=MARGIN,
        topMargin=38, bottomMargin=44, title="JardinBot - guide explicatif",
        author="Équipe JardinBot", subject="Guide pédagogique du projet et de l’application",
    )
    doc.build(story, onFirstPage=draw_page, onLaterPages=draw_page)
    print(OUTPUT)


if __name__ == "__main__":
    main()
