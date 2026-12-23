# Modèle mT5

Extrais ici le contenu du dossier `jardinbot_model` produit par le notebook du membre 2. Le chargement demande `config.json`, les poids `safetensors`, `spiece.model` et les fichiers du tokenizer. Les exports du notebook incluent également `serving_config.json` et les métriques.

```text
jardinbot_model/
  config.json
  model.safetensors
  spiece.model
  tokenizer_config.json
  serving_config.json
  jardinbot_metrics.json
```

Le format d’entrée de l’export est une question seule (`input_format: plain`). Garde le contrat d’export associé aux poids.
