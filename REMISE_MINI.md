# Chatbot agricole · Dossier de remise MINI

Sujet · Conseils généraux sur les cultures, l’irrigation et les maladies des plantes. Le nom de l’application du dépôt est JardinBot Atelier. Les conseils sont proposés en français, anglais, arabe, espagnol et allemand.

| Livrable demandé | Où le retrouver | État vérifié |
|---|---|---|
| Notebooks Google Colab | [Préparation](notebooks/JardinBot_Membre1_5_langues_Colab.ipynb) et [entraînement](notebooks/JardinBot_Membre2_Entrainement_Colab.ipynb) | Préparation livrée. Une exécution Colab du 24 décembre 2026 a terminé cinq époques, le test et l’export. L’archive a été sauvegardée dans Drive ; ses poids ne sont pas présents sur le déploiement public. |
| Dataset utilisé et source | [Archive des données](donnees/JardinBot_Membre1_5_langues.zip) et [métadonnées](data/dataset_metadata.json) | 600 exemples, 420 pour l’entraînement, 90 pour la validation et 90 pour le test. Les identifiants de source restent séparés entre les jeux. |
| Code source | [Application](app.py), [moteur](jardinbot_engine.py), [diagnostic guidé](plant_diagnostic.py) et [carnet](garden_journal.py) | Démarrage, conversation sourcée, sauvegarde de conseils et cinq rubriques vérifiés depuis une copie du dépôt public. |
| Dépendances | [Application légère](requirements.txt) et [mode mT5](requirements-mt5.txt) | Python 3.11 et Streamlit 1.52.2 utilisés pour la vérification locale. |
| Rapport technique | [Rapport PDF](rapport/JardinBot_Rapport_Technique.pdf) | Version Atelier, avec les résultats observés et leurs limites. |
| Présentation | [Diapositives PowerPoint](soutenance/JardinBot_Soutenance.pptx) | Soutenance mise à jour avec les résultats après extension et l’état réel de mT5. |
| Lien GitHub | [JardinBot-Atelier](https://github.com/omaimalimour-pixel/JardinBot-Atelier) | Dépôt public. Un clonage sans authentification a été vérifié. |
| Lien public de l’application | Streamlit Community Cloud, fichier `app.py` sur `main` | Application déployée et ouverte par l’équipe le 24 décembre 2026 ; mode recherche démontré. URL exacte et intégration mT5 à confirmer. |

## Valider le mode Transformer

Le premier rapport du membre 2 contenait une perte non finie et des scores BLEU et ROUGE à zéro. Le notebook corrigé prévoit un entraînement en float32, un contrôle des gradients et une sélection sur le jeu de validation avant l’évaluation sur le test. La nouvelle exécution Colab du 24 décembre 2026 a terminé cinq époques. Le checkpoint retenu est celui de l’époque 5 (perte de validation : 4,1873 ; chrF : 12,66). La perte de test est finie (4,1881). L’archive de 1,21 Go a été exportée et copiée dans Google Drive. Les exemples de test affichent cependant encore des marqueurs et des répétitions ; la qualité de génération n’est donc pas validée. Les poids doivent être intégrés et testés avant de présenter mT5 comme actif dans Streamlit.

Après export, installe les dépendances mT5 et place les poids Safetensors, le tokenizer et le fichier de configuration du même export dans [`jardinbot_model/`](jardinbot_model/). Teste ensuite une question dans chacune des cinq langues et reporte les métriques issues d’un nouveau jeu tenu à l’écart. Après extension des fiches, la recherche retrouve 49 réponses parmi les 70 questions classées dans le périmètre (70,0 %; F1 lexical 13,2 %), contre 13 (18,6 %; 3,3 %) avant l’extension. Le jeu historique a guidé les changements et ne constitue plus un test indépendant; ces chiffres ne valident pas mT5 ni la justesse horticole.

## Publier la démonstration

L’équipe a déployé `omaimalimour-pixel/JardinBot-Atelier` sur [Streamlit Community Cloud](https://share.streamlit.io/), branche `main`, fichier `app.py`. Vérifie le démarrage et une réponse depuis l’URL hébergée sur un second appareil avant de l’ajouter à la remise. Le déploiement léger présente les conseils sourcés. Le mode mT5 nécessite son export validé et un hébergeur disposant de la mémoire suffisante.

## Sources

- Corpus [Gardening_Q&A sur Kaggle](https://www.kaggle.com/datasets/gabriellaamorim/gardening-q-and-a), licence CC0 indiquée dans les métadonnées Kaggle.
- Modèle de base [google/mt5-small](https://huggingface.co/google/mt5-small). Traduction des données avec [OPUS-MT de Helsinki-NLP](https://huggingface.co/Helsinki-NLP).
- Les conseils horticoles et les crédits des images figurent dans [le guide du projet](README.md).
