# Améliorations qualité · Chatbot agricole

## Changements

- Ajout de 65 fiches sourcées sur 13 sujets en français, anglais, arabe, espagnol et allemand.
- Ajout de règles multilingues pour diriger les reformulations vers les fiches adaptées.
- Mise à jour de la bibliothèque, de la rubrique Qualité et du calcul d’évaluation.
- Ajout d’un état de comparaison avant/après extension, avec une limite claire sur l’usage du jeu historique.
- Onze tests automatisés couvrent les fiches et leurs sources, les entrées invalides, le diagnostic, le carnet, l’évaluation et les cinq pages Streamlit.

## Résultats observés

Sous Python 3.11.9 et Streamlit 1.52.2, les onze tests passent. Sur les 70 questions classées dans le périmètre, le moteur retrouve 49 réponses après extension (70,0 %; F1 lexical 13,2 %), contre 13 avant extension (18,6 %; 3,3 %). Au total, il retrouve 50 réponses sur 90. Aucune des dix questions hors périmètre ne reçoit de réponse.

Les thèmes du jeu historique ont guidé l’extension. Les résultats après extension sont exploratoires, pas une validation indépendante. L’équipe doit confirmer les catégories, relire les traductions et évaluer la pertinence horticole. Le F1 lexical ne mesure pas la justesse d’un conseil.

## Éléments encore requis pour la remise

Le notebook mT5 n’a pas été exécuté faute de session GPU/Colab active. Les poids entraînés et validés restent absents. L’application n’a pas encore d’URL publique vérifiée, faute de session de déploiement connectée.
