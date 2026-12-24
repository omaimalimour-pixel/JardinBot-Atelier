# Chatbot agricole · Dossier de remise MINI

Sujet · Conseils généraux sur les cultures, l’irrigation et les maladies des plantes. Le nom de l’application du dépôt est JardinBot Atelier. Les conseils sont proposés en français, anglais, arabe, espagnol et allemand.

| Livrable demandé | Où le retrouver | État vérifié |
|---|---|---|
| Notebooks Google Colab | [Préparation](notebooks/JardinBot_Membre1_5_langues_Colab.ipynb) et [entraînement](notebooks/JardinBot_Membre2_Entrainement_Colab.ipynb) | La préparation a produit les jeux livrés. Le notebook d’entraînement contrôle les pertes et les prédictions. Sa copie publiée ne contient pas encore de résultats enregistrés d’un entraînement complet ni d’archive de poids. |
| Dataset utilisé et source | [Archive des données](donnees/JardinBot_Membre1_5_langues.zip) et [métadonnées](data/dataset_metadata.json) | 600 exemples, 420 pour l’entraînement, 90 pour la validation et 90 pour le test. Les identifiants de source restent séparés entre les jeux. |
| Code source | [Application](app.py), [moteur](jardinbot_engine.py), [diagnostic guidé](plant_diagnostic.py) et [carnet](garden_journal.py) | Démarrage, conversation sourcée, sauvegarde de conseils et cinq rubriques vérifiés depuis une copie du dépôt public. |
| Fiches horticoles sourcées | [Extension multilingue](data/conseils_extension.jsonl) et [note de périmètre](data/EXTENSION_CONSEILS.md) | 65 fiches sur 13 sujets, chacune avec une référence; français, anglais, arabe, espagnol et allemand. Les traductions attendent une relecture d’équipe. |
| Tests automatisés | [Tests du projet](tests/test_project.py) et [GitHub Actions](.github/workflows/tests.yml) | Douze contrôles couvrent la recherche, les sources, le diagnostic, le carnet et les rubriques de l’application. Les 12 passent en local sous Python 3.11.9 et Streamlit 1.52.2. La CI les lance sur Python 3.11 à chaque push sur `main` et chaque pull request. |
| Dépendances | [Application légère](requirements.txt) et [mode mT5](requirements-mt5.txt) | Python 3.11 et Streamlit 1.52.2 utilisés pour la vérification locale. |
| Rapport technique | [Rapport PDF](rapport/JardinBot_Rapport_Technique.pdf) | Version Atelier, avec les résultats observés et leurs limites. |
| Rapport professionnel | [Rapport du projet](rapport/Rapport_Professionnel_JardinBot.pdf) | Inclut l’analyse actualisée, la comparaison de recherche avant/après et les limites. |
| Guide visuel | [Guide illustré PDF](rapport/Guide_Visuel_JardinBot.pdf) | Parcours de l’assistant, du diagnostic, de la bibliothèque et des résultats. |
| Présentation | [Diapositives PowerPoint](soutenance/JardinBot_Soutenance.pptx) | Soutenance mise à jour avec les résultats après extension et l’état réel de mT5. |
| Guide pédagogique | [Guide explicatif illustré](docs/Guide_Explicatif_JardinBot.pdf) | Définitions simples, parcours des données et du modèle, mesures Colab datées et quatre captures de l’application. |
| Lien GitHub | [JardinBot-Atelier](https://github.com/omaimalimour-pixel/JardinBot-Atelier) | Dépôt public. Un clonage sans authentification a été vérifié. |
| Lien public de l’application | Streamlit Community Cloud, fichier `app.py` sur `main` | À valider après connexion au service d’hébergement. |

## Valider le mode Transformer

Le premier rapport du membre 2 contenait une perte non finie et des scores BLEU et ROUGE à zéro. Le notebook corrigé prévoit un entraînement en float32, un contrôle des gradients et une sélection sur le jeu de validation avant l’évaluation sur le test. Le succès de ce parcours doit être confirmé par les résultats de la nouvelle exécution.

Après export, installe les dépendances mT5 et place les poids Safetensors, le tokenizer et le fichier de configuration du même export dans [`jardinbot_model/`](jardinbot_model/). Teste ensuite une question dans chacune des cinq langues et reporte les métriques issues d’un nouveau jeu tenu à l’écart. Après extension des fiches, la recherche retrouve 49 réponses parmi les 70 questions classées dans le périmètre (70,0 %; F1 lexical 13,2 %), contre 13 (18,6 %; 3,3 %) avant l’extension. Le jeu historique a guidé les changements et ne constitue plus un test indépendant; ces chiffres ne valident pas mT5 ni la justesse horticole.

## Publier la démonstration

Dans [Streamlit Community Cloud](https://share.streamlit.io/), déploie `omaimalimour-pixel/JardinBot-Atelier`, branche `main`, fichier `app.py`. Choisis Python 3.11. Vérifie le démarrage et une réponse depuis l’URL hébergée sur un second appareil avant de l’ajouter à la remise. Le déploiement léger présente les conseils sourcés. Le mode mT5 nécessite son export validé et un hébergeur disposant de la mémoire suffisante.

## Sources

- Corpus [Gardening_Q&A sur Kaggle](https://www.kaggle.com/datasets/gabriellaamorim/gardening-q-and-a), licence CC0 indiquée dans les métadonnées Kaggle.
- Modèle de base [google/mt5-small](https://huggingface.co/google/mt5-small). Traduction des données avec [OPUS-MT de Helsinki-NLP](https://huggingface.co/Helsinki-NLP).
- Les conseils horticoles et les crédits des images figurent dans [le guide du projet](README.md).
