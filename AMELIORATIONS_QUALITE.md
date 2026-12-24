# Améliorations qualité · Chatbot agricole

## Changements

- Ajout de 65 fiches sourcées sur 13 sujets en français, anglais, arabe, espagnol et allemand.
- Ajout de règles multilingues pour diriger les reformulations vers les fiches adaptées.
- Mise à jour de la bibliothèque, de la rubrique Qualité et du calcul d’évaluation.
- Ajout d’un état de comparaison avant/après extension, avec une limite claire sur l’usage du jeu historique.
- Douze tests automatisés couvrent les fiches et leurs sources, les entrées invalides, le diagnostic, le carnet, l’évaluation et les cinq pages Streamlit. Le test du benchmark a repéré puis corrigé une variante plurielle arabe pour « pots ».
- Ajout d’une intégration continue GitHub Actions qui exécute ces tests sous Python 3.11 sur chaque push vers `main` et chaque pull request.

## Résultats observés

Sous Python 3.11.9 et Streamlit 1.52.2, les douze tests passent. Les cinq questions du benchmark de recherche obtiennent maintenant une réponse, une par langue. Sur les 70 questions historiques classées dans le périmètre, le moteur retrouve 49 réponses après extension (70,0 %; F1 lexical 13,2 %), contre 13 avant extension (18,6 %; 3,3 %). Au total, il retrouve 50 réponses sur 90. Aucune des dix questions hors périmètre ne reçoit de réponse.

Les thèmes du jeu historique ont guidé l’extension. Les résultats après extension sont exploratoires, pas une validation indépendante. L’équipe doit confirmer les catégories, relire les traductions et évaluer la pertinence horticole. Le F1 lexical ne mesure pas la justesse d’un conseil.

## Éléments encore requis pour la remise

Le notebook mT5 a configuré un GPU et monté Drive, mais la copie publiée ne contient pas les sorties d’un entraînement complet, du test et de l’export. Les poids entraînés et validés restent absents. L’application n’a pas encore d’URL publique; l’autorisation GitHub requise par Streamlit n’a pas été acceptée.
