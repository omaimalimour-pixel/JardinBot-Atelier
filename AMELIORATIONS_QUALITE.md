# Améliorations qualité · Chatbot agricole

## Portée de cette version

Le projet conserve JardinBot Atelier comme nom de l’application. Il vise des conseils généraux sur les cultures, l’irrigation et les maladies des plantes.

## Changements

- Le jeu de test comprend une relecture de périmètre par question d’origine dans data/evaluation_portee_test.csv. Les classements distinguent le contenu agricole, les thèmes connexes et les sujets hors périmètre.
- Le rapport d’évaluation du mode recherche contient une vue par langue et une vue par périmètre. L’application présente les deux tables dans la rubrique Qualité.
- Dix tests automatisés couvrent les fiches dans cinq langues, les questions vides et trop longues, les règles de diagnostic, la fusion du carnet, le jeu d’évaluation et l’ouverture des cinq pages.
- Le rapport MINI et le guide de remise expliquent la portée du test et la commande de tests.

## Résultats observés

Python 3.11.9 et Streamlit 1.52.2. Les dix tests passent. Sur le jeu complet, la recherche retrouve 14 réponses parmi 90 questions. Dans les 70 questions classées dans le périmètre, elle en retrouve 13. Le F1 lexical moyen est de 3,3 % sur ce sous-ensemble.

Le classement de périmètre est une première lecture des 18 questions d’origine en anglais. L’équipe doit confirmer les deux questions classées hors périmètre et les sujets connexes. Le F1 lexical ne remplace pas une évaluation horticole humaine.

## Éléments toujours requis pour la remise

Le notebook mT5 n’a pas été exécuté sur GPU dans cette session. Les poids entraînés et validés sont absents. L’application n’est pas encore disponible à une URL publique vérifiée. Ces résultats restent à fournir avec l’accès à Colab et au service de déploiement.
