# Chatbot agricole · JardinBot Atelier

**Conseils généraux sur les cultures, l’irrigation et les maladies des plantes**

Pour la remise, consulte [le tableau de suivi MINI](REMISE_MINI.md).

Ce dépôt contient l’application JardinBot Atelier, deux notebooks Colab, les données et les documents de remise. L’application utilise le corpus préparé par le membre 1 et peut charger un modèle mT5 exporté par le notebook du membre 2. Les conseils sont proposés en français, anglais, arabe, espagnol et allemand.

## Ouvrir l’application sur Windows

1. Décompresse l’archive dans un dossier.
2. Avec Python 3.11 installé, double-clique sur **Lancer_JardinBot.cmd**. La première installation peut prendre quelques minutes.
3. Le navigateur s’ouvre sur l’application. Sinon, ouvre l’adresse locale affichée dans la fenêtre de lancement.

Tu peux aussi lancer ces commandes dans un terminal ouvert dans le dossier JardinBot.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address localhost
```

L’application démarre en recherche sourcée lorsque les poids de mT5 ne sont pas installés. Elle reconnaît des formulations courantes, cherche dans les fiches sourcées et le corpus d’entraînement de la langue choisie, affiche la source et propose des questions proches si la demande manque de précision. Les nouvelles fiches horticoles sont dans `data/conseils_extension.jsonl`.

## Parcours de démonstration

| Rubrique | À essayer |
|---|---|
| **Assistant** | Pose « Quel est le bon moment pour arroser ? », ouvre la source et garde le conseil. |
| **Diagnostic** | Saisis « Basilic », indique un flétrissement et un terreau détrempé. Examine les indices et enregistre l’observation. Les pistes orientent des vérifications. |
| **Bibliothèque** | Filtre les fiches puis ouvre **Comparer les langues** pour lire les deux versions côte à côte. |
| **Carnet** | Ajoute une observation, fixe une date à une action et coche-la. Télécharge le calendrier `.ics` ou sauvegarde les éléments en JSON pour les réimporter lors d’une autre session. |
| **Qualité** | Parcours les chiffres du corpus et les évaluations de la recherche et de mT5. |

Le carnet reste dans la session en cours. La sauvegarde JSON permet de conserver tes notes et tes actions. Le diagnostic guidé utilise des observations et des règles horticoles. Il affiche des pistes plutôt que des certitudes.

## Lire les résultats du jeu de test

data/evaluation_recherche.json rassemble la couverture et le F1 lexical du mode recherche sur les 90 questions, avec un tableau par langue et par périmètre. Les 90 lignes correspondent à 18 questions d’origine traduites en cinq langues. Après l’ajout de 65 fiches sourcées dans `data/conseils_extension.jsonl`, la recherche retrouve 49 réponses sur les 70 questions classées dans le périmètre (70,0 %; F1 lexical moyen 13,2 %), contre 13 (18,6 %; 3,3 %) avant l’extension.

La relecture dans data/evaluation_portee_test.csv classe les 18 questions d’origine comme dans le périmètre, connexes ou hors périmètre. Les thèmes du jeu test ont ensuite orienté l’extension des fiches. Les chiffres après extension sont donc exploratoires et ne remplacent pas un nouveau jeu de test indépendant. Les catégories, réponses et traductions sont à relire en équipe; le F1 lexical ne juge pas la justesse horticole.

Depuis le dossier du projet, la mesure se reproduit avec python evaluer_recherche.py donnees/JardinBot_Membre1_5_langues.zip. Elle concerne la recherche du corpus et ne mesure ni mT5 ni la justesse horticole des conseils. Le fichier `data/evaluation_recherche_avant_extension.json` conserve le point de comparaison initial.

## Contrôles locaux

Les tests automatisés couvrent les fiches des cinq langues, le refus de questions vides ou trop longues, plusieurs pistes du diagnostic, la fusion d’une sauvegarde du carnet et les cinq rubriques Streamlit. Après l’installation, lance-les dans PowerShell avec :

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Le même contrôle s’exécute automatiquement à chaque push sur `main` et pour chaque pull request avec [GitHub Actions](.github/workflows/tests.yml).

## Entraîner et intégrer mT5

1. Ouvre le notebook `notebooks/JardinBot_Membre2_Entrainement_Colab.ipynb` dans Colab. Choisis un environnement GPU et utilise `donnees/JardinBot_Membre1_5_langues.zip` quand le notebook demande les données.
2. Exécute la chaîne d’entraînement et relis les prédictions rapportées par langue. La version reçue du membre 2 présentait une perte de test non calculable et des scores BLEU et ROUGE à zéro. La rubrique **Qualité** garde cet historique.
3. Quand le notebook exporte une archive, extrais le dossier `jardinbot_model` au même niveau que `app.py` et installe les dépendances du modèle.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-mt5.txt
```

4. Redémarre l’application. Dans la barre latérale, choisis **Modèle mT5** ou **Automatique**. Utilise les poids et le tokenizer du même export. Le mode automatique bascule vers une fiche si le chargement ou la génération échoue.

## État de conformité MINI (à vérifier avant la soutenance)

Le dépôt contient les notebooks Colab, les données et leur provenance, le code Streamlit,
les dépendances, le rapport technique et la présentation. La présence des fichiers
ne prouve pas à elle seule la conformité fonctionnelle.

**Points encore bloquants :**
- Le dossier `jardinbot_model/` ne contient pas de poids mT5 validés : en l'état,
  l'application répond principalement par recherche dans les fiches. Ne pas présenter
  ces réponses comme des générations Transformer.
- Le notebook contient des changements qui enregistrent les meilleurs checkpoints,
  mais la copie publiée ne contient pas encore les sorties d'un entraînement, du test
  et de l'export terminés.
- Les résultats historiques de mT5 sont faibles et montrent des marqueurs
  `<extra_id_0>`. Réexécuter le notebook sur GPU, vérifier les sorties et
  exporter un checkpoint exploitable avant de l'intégrer.
- Le lien public Streamlit n'est pas encore disponible. Publier l'application puis
  tester l'URL depuis un autre appareil.
- Harmoniser les diapositives avec les résultats du rapport : cinq époques ont été
  exécutées, mais cela ne valide pas la qualité du modèle.
- Mesurer la latence réelle avec `python benchmark_reponses.py` (mode recherche
  uniquement), puis mesurer séparément mT5 une fois le checkpoint installé.

La couverture de 70 % et le F1 lexical de 13,2 % portent sur la recherche,
sur un jeu qui a guidé l'extension des fiches. Ils ne mesurent pas mT5 et
ne constituent pas un test indépendant après extension.

Consulter [l'audit des livrables](AUDIT_CONFORMITE_MINI.md).

## Publier

Dans un dépôt GitHub que l’équipe administre, place `app.py`, `jardinbot_engine.py`, `plant_diagnostic.py`, `garden_journal.py`, les dépendances, `.streamlit`, `assets` et `data`. Utilise `app.py` comme point d’entrée et choisis Python 3.11 dans le service d’hébergement. [Guide Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app)

Le mode léger s’appuie sur `requirements.txt`. Pour une instance avec mT5, installe les dépendances complètes et monte le dossier de poids sur un hébergement disposant de la mémoire nécessaire. Garde les poids volumineux dans un stockage adapté. Renseigne les liens GitHub et Streamlit dans la remise après publication.

## Sources

- Corpus fourni par le membre 1 à partir de [Gardening_Q&A sur Kaggle](https://www.kaggle.com/datasets/gabriellaamorim/gardening-q-and-a). Sa provenance détaillée figure dans `dataset_metadata.json`. Vérifie les conditions du corpus avant une redistribution publique.
- Les fiches JardinBot sont accompagnées de leur référence [RHS](https://www.rhs.org.uk/), [University of Minnesota Extension](https://extension.umn.edu/) ou [Oregon State University Extension](https://extension.oregonstate.edu/). Les formulations traduites doivent être relues avant une publication destinée au public.
- Modèle de base [google/mt5-small](https://huggingface.co/google/mt5-small). Traductions du corpus par les modèles [Helsinki-NLP OPUS-MT](https://huggingface.co/Helsinki-NLP).
- Photo de couverture [laitue cultivée sous serre](https://commons.wikimedia.org/wiki/File:20180927-FPAC-PJK-0248_TONED.jpg) de Preston Keres, USDA, domaine public. Photo de secours [semis de tomate et de basilic](https://commons.wikimedia.org/wiki/File:Tomato_and_basil_plant_seedlings_growing_in_tray.JPG) de Tomwsulcer, CC0.

## Documents d’équipe

Le [guide explicatif illustré](docs/Guide_Explicatif_JardinBot.pdf) présente le projet, le vocabulaire et quatre écrans de l’application. Le [rapport professionnel](rapport/Rapport_Professionnel_JardinBot.pdf), le [guide visuel](rapport/Guide_Visuel_JardinBot.pdf) et la [présentation PowerPoint](soutenance/JardinBot_Soutenance.pptx) sont aussi disponibles. Le suivi détaillé se trouve dans [REMISE_MINI.md](REMISE_MINI.md). Le rapport distingue les résultats exploratoires de la validation mT5 et du déploiement public, qui restent à compléter.
