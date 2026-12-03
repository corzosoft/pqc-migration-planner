# Planificateur de migration postquantique

Cet outil produit un carnet de travaux priorisé au format CSV et une note de synthèse en Markdown. Chaque entrée identifie un responsable ou une lacune, explique la priorité et propose une prochaine action. Les fichiers sont traités localement avec la bibliothèque standard de Python.

## Démarrage rapide

Depuis la copie locale du dépôt, avec Python 3.10 ou une version ultérieure dans un environnement virtuel :

```sh
python -m pip install .
pqc-plan --inventory examples/standalone-inventory.csv --context examples/context.csv --out-dir output/first-plan
```

Consultez [la synthèse](examples/plan/briefing.md) et [le carnet détaillé](examples/plan/backlog.csv). Dans cet exemple fictif, la passerelle de règlement est classée P1. L’équipe des paiements doit confirmer l’échange de clés observé et relancer le fournisseur qui n’a pas répondu.

## Utilisation avec vos données

Utilisez la sortie de [PQC Inventory Kit](https://github.com/corzosoft/pqc-inventory-kit) ou copiez le [gabarit autonome](examples/standalone-inventory.csv). Dans le [fichier de contexte](examples/context.csv), conservez les mêmes `asset_id`. Indiquez la criticité, la durée de confidentialité en années entières, l’état du fournisseur et la date de changement prévue au format AAAA-MM-JJ. Les valeurs vides sont considérées comme inconnues. Les actifs sans ligne de contexte figurent toujours dans le résultat.

Un service critique ou une longue durée de confidentialité donne la priorité P1. Une criticité moyenne ou inconnue, une durée inconnue ou un fournisseur sans réponse donne ensuite P2. Les autres services sont en P3. Le seuil de dix ans se règle avec `--long-lived-years`. Il s’agit d’un choix de planification que vous pouvez adapter à votre organisation.

Les deux rapports sont publiés ensemble. Une exécution identique peut être répétée ; pour une nouvelle version, choisissez un autre répertoire de sortie. Validez les hypothèses avec les équipes concernées avant de planifier un changement en production. Pour lancer les tests : `python -m unittest discover -s tests -v`. [Documentation complète en anglais](README.md).
