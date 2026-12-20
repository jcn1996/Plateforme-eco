# Agent entreprises — signaux d'achat (consigne n° 13)

Trois signaux supplémentaires, calculés pour chaque société analysée et publiés dans le bloc `signaux_achat` de sa fiche (`data/entreprises/<TICKER>.json`). Code : `signaux_achat.py` ; paramètres : `config.json` → `signaux_achat`.

**Poids de 0** : ces signaux n'entrent ni dans la note, ni dans la recommandation, ni dans les sélections du chef d'orchestre ou du trader (méthode gelée jusqu'à fin février 2027). Ils servent à l'écran « Signaux d'achat forts » (`agents/chef/methode.md` § 4 quater) et au backtest mensuel (`agents/backtest/methode.md` § 3 quinquies). Sources gratuites seulement ; **une donnée absente reste absente** (jamais estimée).

Chaque signal est publié sous la forme `{ disponible, sens (1 positif, 0 neutre, −1 négatif), valeurs, texte, source }`.

## 1. Surprise sur les résultats

- **Donnée** : bénéfice par action publié et estimation moyenne des analystes pour les **4 derniers trimestres** (Yahoo Finance, module `earningsHistory`), date de publication de chaque trimestre (module `earnings`, `earningsChart.quarterly` : fin de trimestre → date de publication). Collectée avec la dynamique des résultats (rythme hebdomadaire de `dynamique.md`).
- **Surprise** = (BPA publié − estimation) / |estimation|.
- **Signal positif** si la **dernière** surprise dépasse **+5 %** et a été publiée il y a **moins de 60 jours**. Date de publication inconnue : neutre (« date de publication inconnue »), jamais supposée récente.

## 2. Proximité du plus haut sur 52 semaines

- **Donnée** : clôtures quotidiennes ajustées (Yahoo Finance), plus haute clôture des 365 derniers jours, mise à jour chaque jour avec les cours (`plus_haut_52s` dans le stock de l'agent). À défaut, clôtures hebdomadaires de la fiche (le texte le précise).
- **Ratio** = dernier cours / plus haut sur 52 semaines.
- **Signal positif** au-dessus de **90 %**.

## 3. Vente à découvert

- **Donnée** : part du flottant vendue à découvert et nombre de jours pour couvrir (Yahoo Finance, module `defaultKeyStatistics` : `shortPercentOfFloat`, `shortRatio`, `sharesShort`, `floatShares`, `dateShortInterest`). Part manquante mais positions et flottant connus : part recalculée (positions / flottant).
- **Secours FINRA** (sociétés américaines seulement) : quand Yahoo ne donne pas la part, dernier relevé bimensuel de FINRA (`consolidatedShortInterest` : positions courtes, jours pour couvrir, date de règlement) rapporté au flottant de Yahoo. 400 sociétés au plus par exécution, chacune revue au plus une fois par semaine.
- **Signal négatif** au-dessus de **10 % du flottant** : il **exclut** la société de l'écran « Signaux d'achat forts ». Sous le seuil : neutre (ce n'est pas un signal d'achat). Relevé de plus de 45 jours : non retenu.
- **Hors États-Unis** : aucune source gratuite (« non publiée »).
- **Backtest** : « non testable » (pas d'historique gratuit du flottant) ; filtre d'exclusion seulement.
