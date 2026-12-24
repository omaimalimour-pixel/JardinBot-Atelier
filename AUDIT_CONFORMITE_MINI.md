# Audit de conformité MINI — 24 décembre 2026

Référence : cahier des charges du mini-projet Intelligence Artificielle Avancée (IDD S3).

## Vérification des livrables

| Exigence | État | Action de validation |
|---|---|---|
| Dataset et source | Présents | Archive dans `donnees/`, métadonnées dans `data/`. Contrôler licence et traductions. |
| Prétraitement NLP | Présent dans le notebook du membre 1 | Exécuter toutes les cellules et conserver les sorties. |
| Transformer LSTM ou Transformer | Notebook mT5 présent, intégration **non validée** | Relancer Colab, contrôler les générations et exporter les poids. |
| Entraînement et évaluation | Résultats historiques faibles | Faire un nouveau test indépendant; séparer métriques de recherche et métriques mT5. |
| Chatbot | Application Streamlit présente | Tester le mode modèle réel et son origine affichée. |
| Interface Streamlit | Présente | Vérifier sur ordinateur et téléphone. |
| Déploiement public | **Non confirmé** | Publier puis ouvrir l'URL sur un autre appareil. |
| Notebook Colab | Deux fichiers présents | Vérifier reproductibilité. |
| requirements.txt | Présent | Vérifier les dépendances mT5 séparées. |
| Rapport PDF | Présent | Actualiser seulement avec des mesures vérifiées. |
| Présentation PPTX | Présente | Corriger l'incohérence entre slides 4/6 et rapport sur les cinq époques. |
| Guide visuel | Présent | Corriger la capture recadrée et la zone noire de la page 5. |
| GitHub | Public | Conserver une version finale identifiable. |

## Priorités bloquantes

1. **mT5** : le dossier `jardinbot_model/` ne contient pas de checkpoint exploitable. Les résultats historiques montrent des sorties avec `<extra_id_0>`; ne pas prétendre que le modèle est intégré ou validé.
2. **Vitesse** : mesurer la latence du mode recherche avec `python benchmark_reponses.py`. Ce script ne mesure pas mT5. Mesurer séparément le chargement et la génération mT5 lorsque les poids seront disponibles.
3. **Déploiement** : vérifier l'URL publique, le démarrage et une réponse depuis un second appareil.
4. **Cohérence documentaire** : le rapport mentionne cinq époques terminées, alors que la présentation parle encore d'un essai à trois époques et d'aucune exécution. Corriger après vérification des journaux.
5. **Évaluation** : la couverture 49/70 et le F1 lexical 13,2 % concernent la recherche, pas le Transformer; les questions du test ayant guidé l'extension, produire un jeu indépendant.

## Validation finale à exécuter

```bash
python -m unittest discover -s tests
python benchmark_reponses.py
streamlit run app.py
```

Exécuter ensuite le notebook sur Colab GPU, conserver le checkpoint et les métriques, installer le modèle, tester les cinq langues, puis déployer. Ne jamais inventer les résultats ni annoncer un 20/20 garanti.
