# Agent anticipation — règles

Question posée : quels mouvements haussiers se préparent, **avant** qu'ils soient installés ? Les autres agents
confirment surtout des tendances déjà faites (momentum, verdicts) ; celui-ci cherche les signes qui les précèdent :
achats discrets des banques centrales, retour des flux, positionnement des professionnels, révisions de bénéfices que
le cours n'a pas encore suivies, retournement d'un indicateur avancé, compression de la volatilité.

## Rythme

| Mode | Quand | Ce qui est fait |
|---|---|---|
| `complet` | chaque lundi, 6 h 53 UTC | toutes les sources ; tous les signaux ; convergence (signaux forts) ; point d'entrée ; suivi |
| `entree` (léger) | du mardi au vendredi, 6 h 53 UTC | cours et parts des ETF or chez les émetteurs (historique d'IAU) : point d'entrée, signal « compression » et convergence recalculée ; les autres signaux de la dernière exécution complète sont repris tels quels (exécution complète forcée si les règles ont changé) |

Sans exécution complète précédente, le mode léger passe en mode complet.

## Sources

### Nouvelles sources (gratuites)

| Donnée | Source | Rythme, décalage |
|---|---|---|
| Réserves d'or des banques centrales | FMI, API SDMX 2.1 (`api.imf.org`, jeu « IL », indicateur `RGV_REVS`, onces fines) : agrégat mondial `G001` | mensuel, **1 à 2 mois de décalage** |
| Réserves d'or de la Chine | réserves déclarées par la PBoC (série `CHN` du même jeu du FMI, reprise des publications de la PBoC/SAFE) | mensuel, environ 1 mois de décalage |
| Vérification croisée | World Gold Council, « Monthly central bank statistics » | mensuel ; fichier souvent refusé aux robots : son échec est une **information**, jamais une dégradation |
| Flux des ETF or | **émetteurs** (Yahoo Finance ne renvoie aucun historique de parts pour GLD et IAU) : SSGA, fichier des VL quotidiennes de GLD (parts en circulation depuis 2004) ; iShares, page du fonds IAU (parts du jour, historique accumulé par l'agent et complété par les relevés quotidiens de l'agent matières premières depuis novembre 2026). Variation mensuelle des parts, moyenne des deux fonds disponibles. Si les deux émetteurs échouent, la source est **déclarée manquante** (santé « échec » et mention dans le signal « Or ») | quotidien |
| Rachats d'actions | Yahoo Finance, 4 derniers trimestres : rachats (« Repurchase Of Capital Stock »), cash-flow disponible (« Free Cash Flow ») et nombre d'actions ordinaires (bilans trimestriels, dernier contre un an plus tôt) ; chaque donnée absente est prise dans les comptes annuels de l'agent entreprises (data/entreprises/comptes.json) | trimestriel |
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
| `or` | **un seul signal** (une seule fiche) qui regroupe les constats sur l'or, pour ne pas compter plusieurs fois le même phénomène : achats nets ≥ 1 t pendant au moins 3 mois consécutifs (monde, Chine) ; accélération (achats des 6 derniers mois ≥ 1,25 × ceux des 6 mois précédents) ; retour des flux des ETF (parts de GLD et IAU en hausse d'au moins 0,5 % sur le mois après au moins 3 mois de décollecte sur les 6 précédents) |
| `commerciaux_extreme` | position nette des commerciaux sous le percentile 10 (« baissier ») ou au-dessus du percentile 90 (« haussier ») sur 3 ans |
| `revisions_sous_mm200` | estimation de BPA de l'exercice relevée d'au moins **5 %** sur 90 jours, au moins **5 analystes**, cours **entre 5 % et 25 % sous sa MM200** (moins : pas de retard ; plus : c'est une chute, pas un retard) et note de l'agent entreprises d'au moins **55** |
| `rachats_importants` | rachats sur 12 mois d'au moins **5 %** de la capitalisation, **payés par le cash-flow disponible** (rachats ≤ FCF sur 12 mois : un rachat financé par la dette n'est pas un signal) et nombre d'actions **en baisse d'au moins 3 %** sur un an, net des émissions |
| `achats_groupes` | au moins 3 dirigeants **distincts** acheteurs sur 30 jours, ou au moins 2 super-investisseurs **distincts** qui ouvrent ou renforcent une position au dernier 13F. Chaque personne ne compte qu'une fois par société, quel que soit le nombre de déclarations ou l'écriture de son nom (majuscules, ordre des mots) ; toutes les entités juridiques déclarantes (fonds, sociétés d'un même groupe) comptent pour un seul acheteur ; un super-investisseur présent par plusieurs fonds compte une fois. Les dirigeants sont comptés sur les achats détaillés de l'agent initiés, pas sur son compteur `acheteurs_30j` (qui compte des déclarations) |
| `pays_retournement_cli` | indicateur avancé de l'OCDE en hausse d'au moins 0,1 pt après un creux sous 100 précédé d'une baisse (7 derniers mois), et valorisation relative basse (PER sous la médiane des pays suivis, ou note de valorisation ≥ 55 ; valeur « à vérifier » exclue) |
| `compression` | volatilité à 3 mois dans le décile bas de ses 3 ans, et cours qui vient de franchir sa MM200 (moins de 5 % au-dessus, sous la MM200 il y a 10 séances au plus) |

L'historique de l'indicateur avancé et du PER des pays est accumulé par l'agent (data/historique/anticipation/).

Les signaux qui passaient l'ancienne règle (BPA relevé de 3 %, 3 analystes, rachats de 3 %, comptes bruts de l'agent
initiés) mais pas la nouvelle sont comptés comme **écartés**, avec leur raison (data/anticipation.json, `ecartes`).

## Convergence : signaux forts

- Un actif devient **« signal fort »** seulement s'il cumule au moins **2 signaux haussiers de familles différentes**
  (familles : or ; positionnement des commerciaux ; révisions de bénéfices ; rachats d'actions ; achats d'initiés ;
  indicateur avancé ; compression de volatilité) **et** un point d'entrée connu et **non « Étiré »**. Deux signaux de la
  même famille ne comptent qu'une fois ; un signal « baissier » ne compte pas.
- **Plafond** : 10 signaux forts au plus, classés par nombre de familles concordantes, puis par note (décroissante),
  puis par percentile de valorisation (croissant).
- Les autres actifs signalés restent visibles dans la liste repliée **« à surveiller »**, avec la raison : signal isolé
  (une seule famille), point d'entrée « Étiré », point d'entrée indisponible, au-delà du plafond.
- Seuls les signaux forts sont publiés avec une importance « moyenne » dans data/signaux/anticipation.json (revus par
  le contradicteur) ; les signaux isolés y figurent avec une importance « faible ».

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

**Chaque signal fort est suivi séparément** (type `signal_fort`, avec ses familles), en plus des signaux individuels
(marqués « fort » ou « à surveiller »). `validation_convergence` compare, à 3, 6 et 12 mois, les signaux forts (au
total et par combinaison de familles) aux signaux isolés : c'est ce qui dira, dans 3 à 12 mois, si la convergence
apporte réellement quelque chose.

## Place dans la décision

- Le chef d'orchestre **affiche** les signaux, le point d'entrée et la mention « signal fort » sur les fiches, avec un
  **poids de 0** dans la note ; l'agent trader ne lit pas ces signaux (méthode gelée).
- Un type validé ne pèse pas automatiquement : il faut une décision humaine (liste `types_admis` de
  agents/chef/config.json, bloc « anticipation »). Le chef d'orchestre ne modifie pas sa méthode pendant la période de
  test en cours.
- Les signaux d'anticipation en test n'entrent pas dans les alertes du chef d'orchestre.
- Le contradicteur (agent risque) revoit chaque signal : point d'entrée « Étiré », fragilités propres à l'entreprise ou
  au pays, décalage des statistiques d'or, extrême des commerciaux qui peut durer.

## Rédaction

Textes factuels, chiffrés, sans superlatifs (même liste de mots interdits que l'agent matières premières). Analyse à
titre informatif, sans conseil d'investissement.
