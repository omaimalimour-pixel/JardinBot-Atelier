# Chatbot agricole · Dossier de remise MINI

Sujet · Conseils généraux sur les cultures, l’irrigation et les maladies des plantes. Le nom de l’application du dépôt est JardinBot Atelier. Les conseils sont proposés en français, anglais, arabe, espagnol et allemand.

| Livrable demandé | Où le retrouver | État vérifié |
|---|---|---|
| Notebooks Google Colab | [Préparation](notebooks/JardinBot_Membre1_5_langues_Colab.ipynb) et [entraînement](notebooks/JardinBot_Membre2_Entrainement_Colab.ipynb) | La préparation a produit les jeux livrés. Le notebook d’entraînement contrôle les pertes, les prédictions et les fichiers exportés. |
| Dataset utilisé et source | [Archive des données](donnees/JardinBot_Membre1_5_langues.zip) et [métadonnées](data/dataset_metadata.json) | 600 exemples, 420 pour l’entraînement, 90 pour la validation et 90 pour le test. Les identifiants de source restent séparés entre les jeux. |
| Code source | [Application](app.py), [moteur](jardinbot_engine.py), [diagnostic guidé](plant_diagnostic.py) et [carnet](garden_journal.py) | Démarrage, conversation sourcée, sauvegarde de conseils et cinq rubriques vérifiés depuis une copie du dépôt public. |
| Tests automatisés | [Tests du projet](tests/test_project.py) | Dix contrôles passent sous Python 3.11.9 et Streamlit 1.52.2. Ils couvrent les rubriques, les réponses, le diagnostic, le carnet et l’évaluation. |
| Dépendances | [Application légère](requirements.txt) et [mode mT5](requirements-mt5.txt) | Python 3.11 et Streamlit 1.52.2 utilisés pour la vérification locale. |
| Rapport technique | [Rapport PDF](rapport/JardinBot_Rapport_Technique.pdf) | Version Atelier, avec les résultats observés et leurs limites. |
| Présentation | [Diapositives PowerPoint](soutenance/JardinBot_Soutenance.pptx) | Version Atelier pour la soutenance. |
| Lien GitHub | [JardinBot-Atelier](https://github.com/omaimalimour-pixel/JardinBot-Atelier) | Dépôt public. Un clonage sans authentification a été vérifié. |
| Lien public de l’application | Streamlit Community Cloud, fichier `app.py` sur `main` | À valider après connexion au service d’hébergement. |

## Valider le mode Transformer

Le premier rapport du membre 2 contenait une perte non finie et des scores BLEU et ROUGE à zéro. Le notebook corrigé prévoit un entraînement en float32, un contrôle des gradients et une sélection sur le jeu de validation avant l’évaluation sur le test. Le succès de ce parcours doit être confirmé par les résultats de la nouvelle exécution.

Après export, installe les dépendances mT5 et place les poids Safetensors, le tokenizer et le fichier de configuration du même export dans [`jardinbot_model/`](jardinbot_model/). Teste ensuite une question dans chacune des cinq langues et reporte les métriques issues du jeu de test. La recherche de l’Atelier a trouvé une correspondance pour 14 questions sur 90. Une relecture distingue 70 questions dans le périmètre, 10 sujets connexes et 10 hors périmètre. Ces classements figurent dans data/evaluation_portee_test.csv et sont à confirmer en équipe. Le score de recherche ne valide pas le modèle mT5.

## Publier la démonstration

Dans [Streamlit Community Cloud](https://share.streamlit.io/), déploie `omaimalimour-pixel/JardinBot-Atelier`, branche `main`, fichier `app.py`. Choisis Python 3.11. Vérifie le démarrage et une réponse depuis l’URL hébergée sur un second appareil avant de l’ajouter à la remise. Le déploiement léger présente les conseils sourcés. Le mode mT5 nécessite son export validé et un hébergeur disposant de la mémoire suffisante.

## Sources

- Corpus [Gardening_Q&A sur Kaggle](https://www.kaggle.com/datasets/gabriellaamorim/gardening-q-and-a), licence CC0 indiquée dans les métadonnées Kaggle.
- Modèle de base [google/mt5-small](https://huggingface.co/google/mt5-small). Traduction des données avec [OPUS-MT de Helsinki-NLP](https://huggingface.co/Helsinki-NLP).
- Les conseils horticoles et les crédits des images figurent dans [le guide du projet](README.md).
