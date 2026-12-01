# Agent anticipation — règles

Question posée : quels mouvements haussiers se préparent, **avant** qu'ils soient installés ? Les autres agents
confirment surtout des tendances déjà faites (momentum, verdicts) ; celui-ci cherche les signes qui les précèdent :
achats discrets des banques centrales, retour des flux, positionnement des professionnels, révisions de bénéfices que
le cours n'a pas encore suivies, retournement d'un indicateur avancé, compression de la volatilité.

## Rythme

| Mode | Quand | Ce qui est fait |
|---|---|---|
| `complet` | chaque lundi, 6 h 50 UTC | toutes les sources ; tous les signaux ; point d'entrée ; suivi |
| `entree` (léger) | du mardi au vendredi, 6 h 50 UTC | cours seulement : point d'entrée et signal « compression » ; les autres signaux de la dernière exécution complète sont repris tels quels |

Sans exécution complète précédente, le mode léger passe en mode complet.

## Sources

### Nouvelles sources (gratuites)

| Donnée | Source | Rythme, décalage |
|---|---|---|
| Réserves d'or des banques centrales | FMI, API SDMX 2.1 (`api.imf.org`, jeu « IL », indicateur `RGV_REVS`, onces fines) : agrégat mondial `G001` | mensuel, **1 à 2 mois de décalage** |
| Réserves d'or de la Chine | réserves déclarées par la PBoC (série `CHN` du même jeu du FMI, reprise des publications de la PBoC/SAFE) | mensuel, environ 1 mois de décalage |
| Vérification croisée | World Gold Council, « Monthly central bank statistics » | mensuel ; fichier souvent refusé aux robots : son échec est une **information**, jamais une dégradation |
| Flux des ETF or | Yahoo Finance : historique des parts en circulation de GLD et IAU (variation mensuelle, en parts) | quotidien |
| Rachats d'actions | Yahoo Finance : tableau des flux de trésorerie trimestriel (« Repurchase Of Capital Stock », 4 derniers trimestres) pour les entreprises suivies ; à défaut, rachats du dernier exercice (data/entreprises/comptes.json) | trimestriel |
| Cours | Yahoo Finance : 6 ans de clôtures quotidiennes des actifs suivis (ETF des pays, contrats des matières premières, actions) | quotidien |

**Mention obligatoire** pour l'or : achats non déclarés possibles ; une partie des achats officiels n'apparaît dans
aucune statistique.

### Sources réutilisées (lecture seule, aucune nouvelle collecte)

| Donnée | Fichier |
|---|---|
| Positionnement des commerciaux (CFTC, producteurs, négociants et courtiers en swaps) | data/matieres_premieres.json (`sous_notes.positionnement.commerciaux`, ajouté à l'agent matières premières pour cet usage, sans effet sur ses notes) |
| 13F et achats de dirigeants | data/inities.json |
| Révisions de bénéfices et notes | data/entreprises.json, data/entreprises/dynamique.json, data/entreprises/comptes.json |
| Indicateurs avancés, valorisation des pays | data/pays.json, data/macro.json |
| Données alternatives | data/donnees_alternatives.json |

## Entreprises suivies

Liste de surveillance, portefeuille démo, pépites, liste et sélections du chef d'orchestre ; puis, jusqu'à 200, les
sociétés candidates à un signal (BPA relevé d'au moins 3 % sur 90 jours, achats groupés).

## Signaux d'anticipation

| Type | Règle |
|---|---|
| `or_achats_consecutifs` | achats nets ≥ 1 t pendant au moins 3 mois consécutifs (monde, Chine) |
| `or_acceleration` | achats des 6 derniers mois ≥ 1,25 × ceux des 6 mois précédents |
| `or_retour_flux_etf` | parts de GLD et IAU en hausse d'au moins 0,5 % sur le mois après au moins 3 mois de décollecte sur les 6 précédents |
| `commerciaux_extreme` | position nette des commerciaux sous le percentile 10 (« baissier ») ou au-dessus du percentile 90 (« haussier ») sur 3 ans |
| `revisions_sous_mm200` | estimation de BPA de l'exercice relevée d'au moins 3 % sur 90 jours (au moins 3 analystes) alors que le cours est sous sa MM200 |
| `rachats_importants` | rachats sur 12 mois > 3 % de la capitalisation |
| `achats_groupes` | au moins 3 dirigeants acheteurs sur 30 jours, ou au moins 2 super-investisseurs qui ouvrent ou renforcent une position au dernier 13F |
| `pays_retournement_cli` | indicateur avancé de l'OCDE en hausse d'au moins 0,1 pt après un creux sous 100 précédé d'une baisse (7 derniers mois), et valorisation relative basse (PER sous la médiane des pays suivis, ou note de valorisation ≥ 55 ; valeur « à vérifier » exclue) |
| `compression` | volatilité à 3 mois dans le décile bas de ses 3 ans, et cours qui vient de franchir sa MM200 (moins de 5 % au-dessus, sous la MM200 il y a 10 séances au plus) |

L'historique de l'indicateur avancé et du PER des pays est accumulé par l'agent (data/historique/anticipation/).

## Module « point d'entrée » (pays, matières premières, entreprises suivis)

Mesures : écart à la MM200, valorisation au percentile de son propre historique sur 5 ans (entreprise : PER
reconstitué semaine par semaine avec le bénéfice par action du dernier exercice publié ; bénéfice négatif : cours /
chiffre d'affaires ; pays : PER de l'ETF une fois un an d'historique accumulé ; à défaut, et pour les matières
premières : percentile du cours sur 5 ans, signalé comme approximation), RSI 14, positionnement (initiés et
super-investisseurs ; commerciaux ; flux étrangers).

| Statut | Règle (dans cet ordre) |
|---|---|
| « Étiré » | cours plus de 20 % au-dessus de sa MM200 (la mention « malgré une note haute » est ajoutée quand la note l'est) |
| « Bonne thèse, attendre un repli » | note haute (entreprise ≥ 65, pays et matière ≥ 60) et cours plus de 10 % au-dessus de la MM200 ou RSI > 70 |
| « Début de retournement » | cours repassé au-dessus de sa MM200 depuis 20 séances au plus (moins de 5 % au-dessus), ou RSI remonté au-dessus de 50 après un passage sous 35 ; et valorisation au percentile 50 au plus |
| « Délaissé à surveiller » | cours sous sa MM200 et valorisation au percentile 30 au plus |

Aucun des quatre cas : pas de badge.

**Règle centrale** : sont **retenus** les cas qui croisent une valorisation basse (percentile ≤ 40), des fondamentaux
qui s'améliorent (entreprise : BPA relevé ou note en progrès ; pays : indicateur avancé en hausse sur 3 mois ou données
alternatives en accélération ; matière première : stocks ou courbe favorables, ou commerciaux acheteurs) et un début de
retournement. Sont listés comme **étirés** les actifs dont la note est haute mais l'écart à la MM200 dépasse 20 %.

## Validation (suivi à 3, 6 et 12 mois)

Chaque signal est enregistré (data/anticipation/suivi.json) avec le cours de l'actif à la première clôture qui suit
(or : contrat GC=F), puis mesuré à 3, 6 et 12 mois. Réussite : rendement positif (négatif pour un signal « baissier »).
Un type est **validé** quand, à chaque horizon : au moins 20 mesures, taux de réussite ≥ 55 %, rendement moyen positif.
Un même actif n'est enregistré qu'une fois par type sur 30 jours.

## Place dans la décision

- Le chef d'orchestre **affiche** les signaux et le point d'entrée sur les fiches, avec un **poids de 0** dans la note.
- Un type validé ne pèse pas automatiquement : il faut une décision humaine (liste `types_admis` de
  agents/chef/config.json, bloc « anticipation »). Le chef d'orchestre ne modifie pas sa méthode pendant la période de
  test en cours.
- Les signaux d'anticipation en test n'entrent pas dans les alertes du chef d'orchestre.
- Le contradicteur (agent risque) revoit chaque signal : point d'entrée « Étiré », fragilités propres à l'entreprise ou
  au pays, décalage des statistiques d'or, extrême des commerciaux qui peut durer.

## Rédaction

Textes factuels, chiffrés, sans superlatifs (même liste de mots interdits que l'agent matières premières). Analyse à
titre informatif, sans conseil d'investissement.
