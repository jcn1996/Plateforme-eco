# Agent entreprises — valorisation historique

PER et VE/EBITDA moyens de chaque société sur ses **5 derniers exercices (3 au minimum)**, comparés à sa valorisation actuelle. Code : `valorisation_historique.py` ; paramètres : `config.json` → `valorisation_historique` ; publié dans le bloc `valorisation_historique` de chaque fiche.

**Poids de 0** : n'entre ni dans la note, ni dans la recommandation, ni dans les règles du chef d'orchestre ou du trader. Sert au **filtre de valorisation** de l'écran « Signaux d'achat forts » (`agents/chef/methode.md` § 4 quater) et au backtest (`agents/backtest/methode.md` § 3 quinquies).

## Données (gratuites)

- **Comptes annuels** déjà collectés par l'agent (Yahoo Finance) : résultat net, EBITDA, dette totale, trésorerie, nombre d'actions de chaque exercice. Yahoo publie en général **4 exercices** (5 pour quelques sociétés) : la moyenne porte donc le plus souvent sur 4 ans ; la fiche indique la période et le nombre d'exercices.
- **Cours** : clôture mensuelle du mois de clôture de l'exercice (Yahoo Finance, 6 ans, **ajustée des seules divisions d'actions**, comme les nombres d'actions publiés ; pas des dividendes). Exercice de 52-53 semaines clos dans les 7 premiers jours d'un mois : clôture du mois précédent.
- **Change** : quand la devise de cotation diffère de celle des comptes, conversion au change mensuel du même mois (Yahoo Finance) ; cours en pence ou en centimes ramenés à l'unité.
- Relevé une fois par mois (`frequence_jours`) et à chaque nouvel exercice publié ; stocké dans `data/entreprises/comptes.json` (`valorisation_historique.prix` : cours par action à chaque clôture, dans la devise des comptes).

## Calcul

Pour chaque exercice clos depuis moins de 5 ans (et un trimestre) :

- capitalisation = cours de clôture × nombre d'actions de l'exercice ;
- **PER** = capitalisation / résultat net (exercice bénéficiaire ; PER retenu entre 0 et 200) ;
- **VE/EBITDA** = (capitalisation + dette totale − trésorerie) / EBITDA (EBITDA positif ; retenu entre 0 et 100), même définition que le VE/EBITDA actuel. Non utilisé pour les banques et assurances.

Moyenne arithmétique des exercices retenus, **au moins 3** ; sinon « non disponible ». Écart actuel = PER (VE/EBITDA) actuel / moyenne − 1 ; **écart historique** = moyenne des deux écarts disponibles.

## Jamais de donnée inventée

Un exercice est écarté (et la raison publiée dans `ecartes`) si : cours ou change du mois absent ; nombre d'actions absent ou incohérent (moins de la moitié ou plus du double du nombre actuel, signe d'une division d'actions non reportée) ; perte (PER) ou EBITDA négatif (VE/EBITDA).
