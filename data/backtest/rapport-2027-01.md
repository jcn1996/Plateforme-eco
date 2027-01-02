# Backtest des règles de notation — 2027-01

Rapport produit automatiquement par l'agent backtest (`agents/backtest/`, méthode : `agents/backtest/methode.md`). Rééquilibrage mensuel ; meilleurs 20 % contre pires 20 % et contre l'indice de référence ; coefficient d'information (IC, corrélation de rang entre le signal et la performance future) ; frais de transaction inclus dans l'écart annuel. Les verdicts se jugent hors échantillon (seconde moitié de l'historique).

**Rien n'est modifié automatiquement** : les nouvelles pondérations sont seulement proposées dans une pull request séparée.

## Synthèse

Alléger : 37 · Données insuffisantes : 4 · Garder : 2 · Supprimer : 25

## Pays

**Biais du survivant mesuré** : l'univers actuel, équipondéré et rejoué dans le passé, fait −3,6 pt/an par rapport à l'indice. Les pays suivis existent tous depuis le début : l'écart traduit surtout le poids des États-Unis dans l'indice, pas un biais du survivant ; les signaux se jugent entre pays.

Horizon de référence : 6 mois · indice : ACWI · séparation apprentissage / vérification : 2018-07-31 · période 2009-12 → 2026-12, 30 actifs.

| Signal | Verdict | IC apprentissage | IC hors échantillon | Meilleurs − pires (6 m) | Meilleurs − indice (6 m) | Écart après frais, hors échantillon (/an) | Réussite des meilleurs | IC calme / tension | Années positives | Mois |
|---|---|---|---|---|---|---|---|---|---|---|
| Momentum 12 mois | **Alléger** | +0,003 | +0,059 (t = 1,3) | +0,34 % | −1,69 % | +0,2 % | 43 % | +0,031 / +0,025 | 53 % | 198 |
| Valorisation relative | **Alléger** | −0,008 | +0,043 (t = 0,8) | +0,55 % | −1,43 % | +4,9 % | 40 % | +0,021 / +0,003 | 53 % | 197 |
| Indicateur avancé (OCDE) — variation 3 mois | **Alléger** | +0,078 | −0,054 (t = −1,3) | +0,98 % | −2,01 % | +8,0 % | 42 % | +0,029 / −0,046 | 47 % | 196 |
| Inflation — variation 3 mois | **Alléger** | −0,025 | +0,061 (t = 2,4) | +0,57 % | −1,97 % | +2,5 % | 39 % | +0,006 / +0,058 | 47 % | 196 |
| Inflation — variation 6 mois | **Alléger** | −0,056 | +0,036 (t = 1,4) | +0,11 % | −2,56 % | +0,8 % | 40 % | −0,030 / +0,066 | 41 % | 193 |
| Croissance du PIB | **Supprimer** | −0,079 | −0,044 (t = −1,1) | −2,48 % | −3,54 % | −5,7 % | 36 % | −0,097 / +0,070 | 39 % | 199 |
| Devise sur 3 mois | **Supprimer** | −0,031 | −0,064 (t = −2,3) | −2,31 % | −2,88 % | −13,8 % | 38 % | −0,038 / −0,081 | 28 % | 199 |
| Indicateur avancé (OCDE) | **Supprimer** | −0,163 | −0,149 (t = −4,1) | −5,47 % | −5,71 % | −4,4 % | 33 % | −0,188 / −0,035 | 17 % | 199 |
| Inflation | **Supprimer** | +0,034 | −0,054 (t = −1,3) | −0,51 % | −2,05 % | −4,8 % | 41 % | −0,010 / −0,001 | 50 % | 199 |
| Devise sur 3 mois — variation 3 mois | **Supprimer** | +0,015 | −0,035 (t = −1,2) | −0,95 % | −2,37 % | −7,0 % | 41 % | −0,000 / −0,046 | 47 % | 196 |
| Valorisation relative — variation 3 mois | **Supprimer** | +0,015 | −0,008 (t = −0,3) | +0,16 % | −1,58 % | −2,8 % | 42 % | +0,002 / +0,010 | 47 % | 194 |
| Croissance du PIB — variation 6 mois | **Supprimer** | −0,035 | −0,089 (t = −1,6) | −1,44 % | −3,35 % | +0,1 % | 37 % | −0,107 / +0,116 | 47 % | 97 |
| Devise sur 3 mois — variation 6 mois | **Supprimer** | +0,031 | −0,054 (t = −1,7) | −0,93 % | −2,20 % | −11,1 % | 41 % | −0,009 / −0,015 | 59 % | 193 |
| Indicateur avancé (OCDE) — variation 6 mois | **Supprimer** | −0,006 | −0,065 (t = −1,5) | −0,75 % | −2,99 % | −1,8 % | 38 % | −0,041 / −0,010 | 53 % | 193 |
| Valorisation relative — variation 6 mois | **Supprimer** | +0,017 | −0,004 (t = −0,1) | −0,48 % | −1,85 % | +1,2 % | 40 % | −0,000 / +0,035 | 47 % | 191 |
| Croissance du PIB — variation 3 mois | **Données insuffisantes** | −0,015 | −0,049 (t = −1,2) | −0,57 % | −3,63 % | +6,3 % | 35 % | −0,089 / +0,237 | 53 % | 50 |
| Note globale actuelle | **Supprimer** | −0,071 | −0,040 (t = −0,9) | −1,86 % | −2,76 % | −3,2 % | 37 % | −0,065 / −0,020 | 22 % | 199 |
| Note globale sans règle de prudence | **Supprimer** | −0,068 | −0,038 (t = −0,8) | −1,94 % | −2,81 % | −3,2 % | 37 % | −0,064 / −0,015 | 28 % | 199 |
| Note recalibrée | **Supprimer** | −0,049 | −0,048 (t = −1,0) | −1,61 % | −3,04 % | −2,9 % | 36 % | −0,061 / +0,001 | 33 % | 199 |

Raisons des verdicts :
- Momentum 12 mois — Alléger : signal faible ou instable : peu significatif hors échantillon (t = 1,3).
- Valorisation relative — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,008), peu significatif hors échantillon (t = 0,8).
- Indicateur avancé (OCDE) — variation 3 mois — Alléger : signal faible ou instable : IC hors échantillon faible (−0,054).
- Inflation — variation 3 mois — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,025).
- Inflation — variation 6 mois — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,056), peu significatif hors échantillon (t = 1,4).
- Croissance du PIB — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,062 sur tout l'historique, −0,044 hors échantillon.
- Devise sur 3 mois — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,047 sur tout l'historique, −0,064 hors échantillon.
- Indicateur avancé (OCDE) — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,156 sur tout l'historique, −0,149 hors échantillon.
- Inflation — Supprimer : aucun pouvoir prédictif : IC −0,008 sur tout l'historique, −0,054 hors échantillon.
- Devise sur 3 mois — variation 3 mois — Supprimer : aucun pouvoir prédictif : IC −0,009 sur tout l'historique, −0,035 hors échantillon.
- Valorisation relative — variation 3 mois — Supprimer : aucun pouvoir prédictif : IC +0,004 sur tout l'historique, −0,008 hors échantillon.
- Croissance du PIB — variation 6 mois — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,061 sur tout l'historique, −0,089 hors échantillon.
- Devise sur 3 mois — variation 6 mois — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,011 sur tout l'historique, −0,054 hors échantillon.
- Indicateur avancé (OCDE) — variation 6 mois — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,035 sur tout l'historique, −0,065 hors échantillon.
- Valorisation relative — variation 6 mois — Supprimer : aucun pouvoir prédictif : IC +0,006 sur tout l'historique, −0,004 hors échantillon.
- Croissance du PIB — variation 3 mois — Données insuffisantes : 50 mois mesurés dont 23 hors échantillon, 30 actifs en moyenne : pas de conclusion (minimum 48 mois, 24 hors échantillon, 8 actifs).
- Note globale actuelle — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,056 sur tout l'historique, −0,040 hors échantillon.
- Note globale sans règle de prudence — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,054 sur tout l'historique, −0,038 hors échantillon.
- Note recalibrée — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,048 sur tout l'historique, −0,048 hors échantillon.

### Cible et comparaison au « momentum seul »

Référence « momentum seul » (meilleurs 20 % sur 12 mois hors dernier mois, rééquilibrage mensuel, frais compris) hors échantillon : +10,8 %/an, soit −0,0 pt/an face à l'indice (+10,8 %/an) ; ses actifs retenus battent l'indice 45 % du temps à 3 mois, 43 % à 6 mois (gain / perte 0,80).

| Signal | Battent l'indice à 3 m | à 6 m | Gain / perte à 3 m | à 6 m | Panier − indice (/an, hors éch.) | Panier − momentum seul (/an, hors éch.) |
|---|---|---|---|---|---|---|
| **Note globale actuelle** | 40 % | 37 % | 0,97 | 0,85 | −4,7 pt | −4,7 pt |
| **Note recalibrée** | 40 % | 36 % | 0,92 | 0,81 | −6,3 pt | −6,3 pt |
| Valorisation relative | 44 % | 40 % | 1,07 | 1,07 | +1,2 pt | +1,2 pt |
| Momentum 12 mois | 46 % | 43 % | 0,98 | 0,94 | +0,5 pt | +0,5 pt |
| Indicateur avancé (OCDE) — variation 3 mois | 45 % | 42 % | 1,04 | 0,88 | −0,5 pt | −0,5 pt |
| Croissance du PIB — variation 3 mois | 40 % | 35 % | 0,79 | 0,73 | −0,6 pt | −0,6 pt |
| Valorisation relative — variation 6 mois | 45 % | 40 % | 1,02 | 0,98 | −1,4 pt | −1,4 pt |
| Inflation — variation 3 mois | 44 % | 39 % | 1,00 | 0,99 | −1,5 pt | −1,5 pt |
| Inflation — variation 6 mois | 44 % | 40 % | 0,93 | 0,85 | −2,9 pt | −2,9 pt |
| Croissance du PIB — variation 6 mois | 39 % | 37 % | 0,82 | 0,78 | −4,0 pt | −4,0 pt |
| Inflation | 46 % | 41 % | 0,87 | 0,90 | −4,5 pt | −4,5 pt |
| Note globale sans règle de prudence | 39 % | 37 % | 0,99 | 0,86 | −4,7 pt | −4,7 pt |
| Devise sur 3 mois — variation 3 mois | 44 % | 41 % | 0,84 | 0,83 | −5,8 pt | −5,8 pt |
| Valorisation relative — variation 3 mois | 44 % | 42 % | 1,01 | 0,99 | −6,0 pt | −6,0 pt |
| Indicateur avancé (OCDE) — variation 6 mois | 43 % | 38 % | 0,96 | 0,83 | −6,1 pt | −6,1 pt |
| Devise sur 3 mois — variation 6 mois | 43 % | 41 % | 0,88 | 0,86 | −6,4 pt | −6,4 pt |
| Croissance du PIB | 40 % | 36 % | 0,89 | 0,86 | −6,7 pt | −6,7 pt |
| Devise sur 3 mois | 43 % | 38 % | 0,79 | 0,78 | −8,9 pt | −8,9 pt |
| Indicateur avancé (OCDE) | 34 % | 33 % | 0,80 | 0,54 | −10,0 pt | −10,0 pt |

Gain / perte : gain moyen des actifs retenus qui battent l'indice ÷ perte moyenne de ceux qui font moins bien (au-dessus de 1, les gagnants gagnent plus que les perdants ne perdent).

### Combinaisons de signaux

Règle : actif retenu s'il est dans les meilleurs 30 % sur chaque signal combiné. Candidats (2) : Indicateur avancé (OCDE) — variation 3 mois, Momentum 12 mois. 1 paires et triplets essayés, classés sur l'apprentissage seulement ; seuil de Bonferroni pour 1 essais : t ≥ 1,64 (0 combinaison(s) le franchissent sur l'apprentissage). Les 0 meilleures sont jugées hors échantillon, avec une correction de Holm (seuil 0,05).

Aucune combinaison testable (pas assez de candidats ou d'actifs retenus).

Note globale actuelle, par horizon :

| Horizon | IC moyen | t | Meilleurs | Pires | Indice | Réussite meilleurs | Réussite pires |
|---|---|---|---|---|---|---|---|
| 1 mois | −0,016 | −1,2 | +0,48 % | +0,72 % | +0,87 % | 43 % | 53 % |
| 3 mois | −0,034 | −1,6 | +1,47 % | +2,29 % | +2,68 % | 40 % | 54 % |
| 6 mois | −0,056 | −2,1 | +2,73 % | +4,60 % | +5,49 % | 37 % | 56 % |
| 12 mois | −0,055 | −1,4 | +5,99 % | +9,30 % | +11,38 % | 30 % | 62 % |

## Chef d'orchestre (rejoué sur les pays)

Familles reconstituées : fondamentaux, valorisation, tendance, cycle ; les familles sans historique (flux, risque, géopolitique, dynamique des résultats) sont retirées et les poids renormalisés. Régime de marché (VIX) → palier Calme ou Tension pour les multiplicateurs de poids.

Horizon de référence : 6 mois · indice : ACWI · séparation apprentissage / vérification : 2018-07-31 · période 2009-12 → 2026-12, 30 actifs.

| Signal | Verdict | IC apprentissage | IC hors échantillon | Meilleurs − pires (6 m) | Meilleurs − indice (6 m) | Écart après frais, hors échantillon (/an) | Réussite des meilleurs | IC calme / tension | Années positives | Mois |
|---|---|---|---|---|---|---|---|---|---|---|
| Famille Tendance | **Alléger** | +0,003 | +0,059 (t = 1,3) | +0,34 % | −1,69 % | +0,2 % | 43 % | +0,031 / +0,025 | 53 % | 198 |
| Famille Valorisation | **Alléger** | −0,008 | +0,043 (t = 0,8) | +0,55 % | −1,43 % | +4,9 % | 40 % | +0,021 / +0,003 | 53 % | 197 |
| Famille Cycle | **Supprimer** | −0,049 | −0,053 (t = −1,1) | −0,92 % | −2,59 % | −5,9 % | 35 % | −0,038 / −0,103 | 29 % | 195 |
| Famille Fondamentaux | **Supprimer** | −0,107 | −0,140 (t = −3,7) | −4,07 % | −4,29 % | −7,9 % | 34 % | −0,137 / −0,067 | 28 % | 199 |
| Score du chef d'orchestre | **Supprimer** | −0,073 | −0,033 (t = −0,8) | −1,81 % | −3,04 % | −0,7 % | 37 % | −0,055 / −0,049 | 35 % | 198 |
| Familles équipondérées | **Supprimer** | −0,065 | −0,017 (t = −0,4) | −1,18 % | −2,71 % | −0,7 % | 38 % | −0,041 / −0,044 | 33 % | 199 |
| Score recalibré | **Supprimer** | −0,074 | −0,021 (t = −0,5) | −1,21 % | −2,63 % | −0,0 % | 38 % | −0,045 / −0,062 | 39 % | 199 |

Raisons des verdicts :
- Famille Tendance — Alléger : signal faible ou instable : peu significatif hors échantillon (t = 1,3).
- Famille Valorisation — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,008), peu significatif hors échantillon (t = 0,8).
- Famille Cycle — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,051 sur tout l'historique, −0,053 hors échantillon.
- Famille Fondamentaux — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,122 sur tout l'historique, −0,140 hors échantillon.
- Score du chef d'orchestre — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,054 sur tout l'historique, −0,033 hors échantillon.
- Familles équipondérées — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,042 sur tout l'historique, −0,017 hors échantillon.
- Score recalibré — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,048 sur tout l'historique, −0,021 hors échantillon.

### Cible et comparaison au « momentum seul »

Référence « momentum seul » (meilleurs 20 % sur 12 mois hors dernier mois, rééquilibrage mensuel, frais compris) hors échantillon : +10,8 %/an, soit −0,0 pt/an face à l'indice (+10,8 %/an) ; ses actifs retenus battent l'indice 45 % du temps à 3 mois, 43 % à 6 mois (gain / perte 0,80).

| Signal | Battent l'indice à 3 m | à 6 m | Gain / perte à 3 m | à 6 m | Panier − indice (/an, hors éch.) | Panier − momentum seul (/an, hors éch.) |
|---|---|---|---|---|---|---|
| **Score du chef d'orchestre** | 42 % | 37 % | 0,88 | 0,83 | −4,8 pt | −4,8 pt |
| **Score recalibré** | 42 % | 38 % | 0,93 | 0,86 | −3,8 pt | −3,8 pt |
| Famille Valorisation | 44 % | 40 % | 1,07 | 1,07 | +1,2 pt | +1,2 pt |
| Famille Tendance | 46 % | 43 % | 0,98 | 0,94 | +0,5 pt | +0,5 pt |
| Familles équipondérées | 42 % | 38 % | 0,93 | 0,87 | −5,0 pt | −5,0 pt |
| Famille Fondamentaux | 40 % | 34 % | 0,80 | 0,74 | −6,6 pt | −6,6 pt |
| Famille Cycle | 40 % | 35 % | 1,00 | 0,99 | −9,4 pt | −9,4 pt |

Gain / perte : gain moyen des actifs retenus qui battent l'indice ÷ perte moyenne de ceux qui font moins bien (au-dessus de 1, les gagnants gagnent plus que les perdants ne perdent).

### Règles testées

- **Seuils des verdicts** (6 mois) : Renforcer fortement −3,53 pt (414 cas, réussite 36 %) ; Renforcer −1,93 pt (1783 cas, réussite 41 %) ; Neutre −1,85 pt (2706 cas, réussite 44 %) ; Alléger +0,34 pt (657 cas, réussite 54 %) ; Éviter −0,41 pt (183 cas, réussite 52 %). Verdicts **non ordonnés** : les seuils ne séparent pas nettement les pays.
- **Conviction** (verdicts positifs) : forte : réussite 38 %, −2,53 pt (570 cas) ; moyenne : réussite 41 %, −1,95 pt (1255 cas) ; faible : réussite 41 %, −2,72 pt (372 cas).
- **Groupes concordants** (seuil actuel : 3 pour « forte », 2 pour « moyenne ») : 1 groupe(s) 42 % (266) ; 2 groupe(s) 41 % (1178) ; 3 groupe(s) 40 % (631) ; 4 groupe(s) 30 % (122).
- **Suivi de tendance** : tendances fortes saines −1,76 pt (800 cas), tendances fortes en excès −2,65 pt (527 cas), autres pays −1,57 pt (4416 cas). Les tendances fortes saines **n'ont pas mieux fini** que les autres pays sur cet horizon.
- **Concentration du trader, ancienne méthode** (cœur pays, plafond 15 % par ligne, règle d'alors : 12 lignes au plus ; hors échantillon) : 4 lignes +3,0 %/an, Sharpe 0,08, perte max −24 % ; 6 lignes +5,9 %/an, Sharpe 0,25, perte max −24 % ; 8 lignes +6,7 %/an, Sharpe 0,29, perte max −25 % ; 12 lignes +8,0 %/an, Sharpe 0,38, perte max −24 % ; 15 lignes +8,2 %/an, Sharpe 0,39, perte max −24 % ; toutes lignes +8,2 %/an, Sharpe 0,39, perte max −24 % ; pays équipondérés +8,3 %/an ; indice +10,8 %/an.

## Entreprises américaines

**Biais du survivant mesuré** : l'univers actuel, équipondéré et rejoué dans le passé, fait +4,2 pt/an par rapport à l'indice ; en ne gardant à chaque date que les sociétés valant déjà au moins 2 Md$ à cette date (univers testé, 148 sociétés en moyenne), +0,6 pt/an. Plus cet écart est grand, plus les signaux de qualité et de solidité sont faussés (les sociétés faibles d'hier encore cotées aujourd'hui sont surtout celles qui ont réussi).

Horizon de référence : 12 mois · indice : SPY · séparation apprentissage / vérification : 2018-07-31 · période 2009-12 → 2026-12, 270 actifs.

| Signal | Verdict | IC apprentissage | IC hors échantillon | Meilleurs − pires (12 m) | Meilleurs − indice (12 m) | Écart après frais, hors échantillon (/an) | Réussite des meilleurs | IC calme / tension | Années positives | Mois |
|---|---|---|---|---|---|---|---|---|---|---|
| Rendement pour l'actionnaire | **Garder** | +0,050 | +0,055 (t = 1,7) | +0,91 % | +1,68 % | +0,0 % | 47 % | +0,043 / +0,087 | 75 % | 191 |
| Bénéfices normalisés | **Alléger** | +0,015 | +0,035 (t = 1,4) | +0,14 % | −1,19 % | −0,3 % | 45 % | +0,038 / −0,028 | 69 % | 191 |
| Capex / amortissements | **Alléger** | +0,037 | −0,008 (t = −0,4) | +0,18 % | −0,27 % | +2,9 % | 43 % | +0,015 / +0,023 | 50 % | 191 |
| Conversion du bénéfice en cash | **Alléger** | +0,048 | −0,015 (t = −0,5) | −2,29 % | −0,04 % | −7,5 % | 44 % | +0,018 / +0,022 | 69 % | 191 |
| Couverture des intérêts | **Alléger** | −0,023 | +0,024 (t = 0,7) | −6,32 % | +0,99 % | −2,0 % | 45 % | −0,021 / +0,072 | 50 % | 191 |
| Croissance du bénéfice | **Alléger** | −0,052 | +0,023 (t = 1,2) | −2,65 % | −0,01 % | +0,9 % | 43 % | −0,013 / −0,030 | 38 % | 191 |
| Croissance du CA | **Alléger** | −0,010 | +0,033 (t = 1,3) | +2,68 % | +1,99 % | +4,4 % | 45 % | +0,017 / −0,013 | 50 % | 191 |
| Current ratio | **Alléger** | −0,018 | +0,025 (t = 0,7) | +2,38 % | +1,77 % | +4,0 % | 44 % | −0,022 / +0,093 | 50 % | 191 |
| Évolution du nombre d'actions | **Alléger** | +0,074 | +0,033 (t = 1,2) | −0,31 % | +0,84 % | −3,5 % | 46 % | +0,045 / +0,091 | 80 % | 179 |
| Rendement du FCF | **Alléger** | −0,017 | +0,019 (t = 0,6) | −4,58 % | −1,12 % | −2,2 % | 42 % | −0,015 / +0,059 | 44 % | 191 |
| F-score de Piotroski | **Alléger** | +0,018 | +0,019 (t = 1,0) | −4,81 % | −1,22 % | −5,8 % | 46 % | +0,013 / +0,038 | 62 % | 191 |
| Goodwill / actif | **Alléger** | +0,043 | −0,013 (t = −0,8) | +2,71 % | +1,68 % | −0,9 % | 45 % | +0,013 / +0,032 | 56 % | 191 |
| Intensité en R&D | **Alléger** | +0,038 | +0,034 (t = 0,6) | −0,05 % | +2,45 % | +4,5 % | 48 % | +0,067 / −0,096 | 47 % | 179 |
| Marge brute | **Alléger** | +0,057 | −0,031 (t = −0,9) | −3,69 % | +0,11 % | −5,7 % | 45 % | +0,053 / −0,124 | 56 % | 191 |
| Momentum 12 mois | **Alléger** | +0,049 | +0,004 (t = 0,1) | +2,93 % | +3,21 % | +0,7 % | 45 % | +0,047 / −0,041 | 56 % | 191 |
| PER relatif au secteur | **Alléger** | −0,105 | +0,012 (t = 0,4) | −4,11 % | −1,84 % | +1,8 % | 42 % | −0,054 / −0,039 | 31 % | 191 |
| Régularité | **Alléger** | +0,085 | +0,032 (t = 1,5) | +0,97 % | −0,53 % | −0,9 % | 47 % | +0,064 / +0,036 | 73 % | 179 |
| ROIC | **Alléger** | −0,016 | +0,012 (t = 0,5) | −7,23 % | −1,93 % | −2,2 % | 44 % | −0,005 / +0,005 | 38 % | 191 |
| ROIC − coût du capital | **Alléger** | −0,011 | +0,017 (t = 0,7) | −5,84 % | −1,24 % | −1,0 % | 45 % | −0,001 / +0,012 | 38 % | 191 |
| Croissance du CA — accélération | **Alléger** | −0,039 | +0,011 (t = 0,5) | +0,81 % | +1,73 % | +1,9 % | 45 % | −0,002 / −0,069 | 50 % | 191 |
| Intensité en R&D — variation annuelle | **Alléger** | +0,101 | −0,037 (t = −1,6) | +0,59 % | +5,86 % | −12,7 % | 48 % | +0,056 / −0,038 | 62 % | 190 |
| Marge brute — variation annuelle | **Alléger** | −0,016 | +0,034 (t = 1,8) | +1,78 % | +1,75 % | +0,8 % | 44 % | +0,006 / +0,013 | 62 % | 191 |
| Marge opérationnelle — variation annuelle | **Alléger** | −0,067 | +0,037 (t = 1,9) | +1,97 % | +3,07 % | +4,2 % | 43 % | −0,025 / +0,003 | 44 % | 191 |
| Z-score d'Altman | **Supprimer** | −0,087 | −0,004 (t = −0,1) | −9,03 % | −1,03 % | −4,0 % | 43 % | −0,033 / −0,107 | 50 % | 191 |
| Cycle de conversion du cash | **Supprimer** | +0,029 | −0,104 (t = −4,2) | −4,81 % | +2,29 % | −11,1 % | 42 % | −0,018 / −0,090 | 38 % | 191 |
| Dette nette / EBITDA | **Supprimer** | −0,001 | −0,031 (t = −1,6) | +0,69 % | +2,93 % | +4,2 % | 46 % | −0,025 / +0,022 | 31 % | 191 |
| VE/EBITDA relatif au secteur | **Supprimer** | −0,041 | −0,014 (t = −0,3) | −2,28 % | −0,94 % | −3,4 % | 43 % | −0,053 / +0,082 | 44 % | 181 |
| Marge opérationnelle | **Supprimer** | −0,045 | −0,004 (t = −0,1) | −10,26 % | −2,14 % | −5,0 % | 44 % | −0,024 / −0,035 | 44 % | 191 |
| M-score de Beneish | **Supprimer** | +0,028 | −0,033 (t = −0,9) | −0,93 % | +4,55 % | −7,7 % | 47 % | +0,000 / −0,002 | 62 % | 191 |
| Note globale actuelle | **Alléger** | −0,004 | +0,024 (t = 1,1) | −4,32 % | −0,36 % | −3,2 % | 45 % | +0,008 / +0,013 | 62 % | 191 |
| Note globale sans règle de prudence | **Alléger** | −0,004 | +0,023 (t = 1,1) | −4,57 % | −0,55 % | −3,0 % | 45 % | +0,008 / +0,013 | 62 % | 191 |
| Note recalibrée | **Alléger** | +0,024 | +0,029 (t = 1,2) | −3,15 % | +0,46 % | −1,9 % | 47 % | +0,031 / +0,009 | 75 % | 191 |

Raisons des verdicts :
- Rendement pour l'actionnaire — Garder : prédictif dans les deux moitiés (IC +0,050 puis +0,055 hors échantillon, t = 1,7), écart meilleurs − pires de +0,0 %/an après frais hors échantillon.
- Bénéfices normalisés — Alléger : signal faible ou instable : peu significatif hors échantillon (t = 1,4), écart effacé par les frais (−0,3 %/an).
- Capex / amortissements — Alléger : signal faible ou instable : IC hors échantillon faible (−0,008).
- Conversion du bénéfice en cash — Alléger : signal faible ou instable : IC hors échantillon faible (−0,015), écart effacé par les frais (−7,5 %/an).
- Couverture des intérêts — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,023), IC hors échantillon faible (+0,024), écart effacé par les frais (−2,0 %/an).
- Croissance du bénéfice — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,052), IC hors échantillon faible (+0,023).
- Croissance du CA — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,010), peu significatif hors échantillon (t = 1,3).
- Current ratio — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,018), IC hors échantillon faible (+0,025).
- Évolution du nombre d'actions — Alléger : signal faible ou instable : peu significatif hors échantillon (t = 1,2), écart effacé par les frais (−3,5 %/an).
- Rendement du FCF — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,017), IC hors échantillon faible (+0,019), écart effacé par les frais (−2,2 %/an).
- F-score de Piotroski — Alléger : signal faible ou instable : IC hors échantillon faible (+0,019), écart effacé par les frais (−5,8 %/an).
- Goodwill / actif — Alléger : signal faible ou instable : IC hors échantillon faible (−0,013), écart effacé par les frais (−0,9 %/an).
- Intensité en R&D — Alléger : signal faible ou instable : peu significatif hors échantillon (t = 0,6).
- Marge brute — Alléger : signal faible ou instable : IC hors échantillon faible (−0,031), écart effacé par les frais (−5,7 %/an).
- Momentum 12 mois — Alléger : signal faible ou instable : IC hors échantillon faible (+0,004).
- PER relatif au secteur — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,105), IC hors échantillon faible (+0,012).
- Régularité — Alléger : signal faible ou instable : écart effacé par les frais (−0,9 %/an).
- ROIC — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,016), IC hors échantillon faible (+0,012), écart effacé par les frais (−2,2 %/an).
- ROIC − coût du capital — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,011), IC hors échantillon faible (+0,017), écart effacé par les frais (−1,0 %/an).
- Croissance du CA — accélération — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,039), IC hors échantillon faible (+0,011).
- Intensité en R&D — variation annuelle — Alléger : signal faible ou instable : IC hors échantillon faible (−0,037), écart effacé par les frais (−12,7 %/an).
- Marge brute — variation annuelle — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,016).
- Marge opérationnelle — variation annuelle — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,067).
- Z-score d'Altman — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,048 sur tout l'historique, −0,004 hors échantillon.
- Cycle de conversion du cash — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,033 sur tout l'historique, −0,104 hors échantillon.
- Dette nette / EBITDA — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,015 sur tout l'historique, −0,031 hors échantillon.
- VE/EBITDA relatif au secteur — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,028 sur tout l'historique, −0,014 hors échantillon.
- Marge opérationnelle — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,026 sur tout l'historique, −0,004 hors échantillon.
- M-score de Beneish — Supprimer : aucun pouvoir prédictif : IC −0,000 sur tout l'historique, −0,033 hors échantillon.
- Note globale actuelle — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,004), IC hors échantillon faible (+0,024), écart effacé par les frais (−3,2 %/an).
- Note globale sans règle de prudence — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,004), IC hors échantillon faible (+0,023), écart effacé par les frais (−3,0 %/an).
- Note recalibrée — Alléger : signal faible ou instable : IC hors échantillon faible (+0,029), écart effacé par les frais (−1,9 %/an).

### Cible et comparaison au « momentum seul »

Référence « momentum seul » (meilleurs 20 % sur 12 mois hors dernier mois, rééquilibrage mensuel, frais compris) hors échantillon : +12,0 %/an, soit −1,3 pt/an face à l'indice (+13,3 %/an) ; ses actifs retenus battent l'indice 48 % du temps à 3 mois, 48 % à 6 mois (gain / perte 1,29).

| Signal | Battent l'indice à 3 m | à 6 m | Gain / perte à 3 m | à 6 m | Panier − indice (/an, hors éch.) | Panier − momentum seul (/an, hors éch.) |
|---|---|---|---|---|---|---|
| **Note globale actuelle** | 48 % | 47 % | 1,03 | 1,04 | −3,3 pt | −2,0 pt |
| **Note recalibrée** | 50 % | 49 % | 1,05 | 1,05 | −2,8 pt | −1,4 pt |
| Intensité en R&D | 49 % | 50 % | 1,19 | 1,21 | +6,5 pt | +7,8 pt |
| Dette nette / EBITDA | 50 % | 50 % | 1,16 | 1,18 | +4,2 pt | +5,5 pt |
| Croissance du CA | 48 % | 46 % | 1,14 | 1,23 | +0,6 pt | +1,9 pt |
| Couverture des intérêts | 48 % | 47 % | 1,11 | 1,16 | +0,4 pt | +1,7 pt |
| Marge opérationnelle — variation annuelle | 47 % | 45 % | 1,19 | 1,31 | −0,1 pt | +1,3 pt |
| Marge brute — variation annuelle | 47 % | 46 % | 1,15 | 1,20 | −0,3 pt | +1,1 pt |
| Current ratio | 48 % | 47 % | 1,12 | 1,23 | −0,6 pt | +0,8 pt |
| Croissance du CA — accélération | 48 % | 45 % | 1,11 | 1,22 | −1,0 pt | +0,3 pt |
| Croissance du bénéfice | 47 % | 45 % | 1,11 | 1,19 | −1,1 pt | +0,2 pt |
| Momentum 12 mois | 48 % | 47 % | 1,19 | 1,28 | −2,0 pt | −0,7 pt |
| ROIC | 48 % | 46 % | 1,03 | 1,04 | −2,0 pt | −0,7 pt |
| ROIC − coût du capital | 48 % | 47 % | 1,02 | 1,06 | −2,1 pt | −0,8 pt |
| Z-score d'Altman | 47 % | 44 % | 1,05 | 1,17 | −2,5 pt | −1,2 pt |
| Capex / amortissements | 48 % | 47 % | 1,08 | 1,12 | −2,8 pt | −1,5 pt |
| Rendement pour l'actionnaire | 49 % | 49 % | 1,09 | 1,10 | −2,8 pt | −1,5 pt |
| M-score de Beneish | 49 % | 48 % | 1,11 | 1,22 | −3,0 pt | −1,7 pt |
| Note globale sans règle de prudence | 48 % | 47 % | 1,04 | 1,03 | −3,1 pt | −1,8 pt |
| Bénéfices normalisés | 47 % | 47 % | 1,05 | 1,03 | −3,3 pt | −2,0 pt |
| Rendement du FCF | 46 % | 45 % | 1,08 | 1,09 | −3,4 pt | −2,0 pt |
| Marge brute | 49 % | 47 % | 1,04 | 1,07 | −3,5 pt | −2,1 pt |
| Régularité | 49 % | 49 % | 1,00 | 0,95 | −3,5 pt | −2,2 pt |
| Évolution du nombre d'actions | 48 % | 48 % | 1,04 | 1,08 | −3,6 pt | −2,3 pt |
| Marge opérationnelle | 48 % | 46 % | 0,97 | 0,93 | −4,0 pt | −2,7 pt |
| PER relatif au secteur | 46 % | 44 % | 1,07 | 1,09 | −4,2 pt | −2,8 pt |
| Goodwill / actif | 47 % | 46 % | 1,09 | 1,13 | −4,7 pt | −3,4 pt |
| VE/EBITDA relatif au secteur | 47 % | 46 % | 1,06 | 1,06 | −5,8 pt | −4,5 pt |
| Cycle de conversion du cash | 48 % | 44 % | 1,06 | 1,20 | −6,5 pt | −5,2 pt |
| Intensité en R&D — variation annuelle | 46 % | 47 % | 1,12 | 1,21 | −7,0 pt | −5,6 pt |
| F-score de Piotroski | 48 % | 46 % | 0,95 | 0,97 | −7,6 pt | −6,2 pt |
| Conversion du bénéfice en cash | 48 % | 46 % | 0,96 | 0,98 | −7,8 pt | −6,5 pt |

Gain / perte : gain moyen des actifs retenus qui battent l'indice ÷ perte moyenne de ceux qui font moins bien (au-dessus de 1, les gagnants gagnent plus que les perdants ne perdent).

### Combinaisons de signaux

Règle : actif retenu s'il est dans les meilleurs 30 % sur chaque signal combiné. Candidats (8) : Intensité en R&D — variation annuelle, Régularité, Évolution du nombre d'actions, Marge brute, Rendement pour l'actionnaire, Momentum 12 mois, Conversion du bénéfice en cash, Goodwill / actif. 84 paires et triplets essayés, classés sur l'apprentissage seulement ; seuil de Bonferroni pour 84 essais : t ≥ 3,24 (3 combinaison(s) le franchissent sur l'apprentissage). Les 5 meilleures sont jugées hors échantillon, avec une correction de Holm (seuil 0,05).

| Combinaison | Verdict | t apprentissage | Panier − indice (/an, hors éch.) | Panier − momentum seul | p corrigée | Battent l'indice 3 m / 6 m | Gain / perte 3 m / 6 m | Actifs retenus |
|---|---|---|---|---|---|---|---|---|
| Marge brute + Conversion du bénéfice en cash + Goodwill / actif | **Non confirmée** | 3,6 | −13,4 pt | −12,1 pt | 1,000 | 40 % / 39 % | 0,94 / 0,90 | 2,2 (88 % des mois) |
| Intensité en R&D — variation annuelle + Conversion du bénéfice en cash | **Non confirmée** | 3,4 | −6,5 pt | −5,2 pt | 1,000 | 44 % / 43 % | 1,03 / 0,98 | 6,5 (99 % des mois) |
| Intensité en R&D — variation annuelle + Marge brute + Conversion du bénéfice en cash | **Non confirmée** | 3,3 | −12,6 pt | −11,3 pt | 1,000 | 38 % / 34 % | 0,97 / 0,91 | 3,3 (95 % des mois) |
| Régularité + Momentum 12 mois | **Non confirmée** | 3,0 | −4,1 pt | −2,8 pt | 1,000 | 46 % / 44 % | 1,05 / 0,96 | 12,9 (93 % des mois) |
| Conversion du bénéfice en cash + Goodwill / actif | **Non confirmée** | 2,9 | −3,3 pt | −1,9 pt | 1,000 | 42 % / 42 % | 1,17 / 1,15 | 8,4 (99 % des mois) |

Note globale actuelle, par horizon :

| Horizon | IC moyen | t | Meilleurs | Pires | Indice | Réussite meilleurs | Réussite pires |
|---|---|---|---|---|---|---|---|
| 1 mois | +0,006 | 0,8 | +1,16 % | +1,42 % | +1,17 % | 49 % | 51 % |
| 3 mois | −0,003 | −0,3 | +3,38 % | +4,27 % | +3,47 % | 48 % | 52 % |
| 6 mois | −0,005 | −0,4 | +7,00 % | +8,86 % | +7,25 % | 47 % | 54 % |
| 12 mois | +0,009 | 0,6 | +14,57 % | +18,89 % | +14,93 % | 45 % | 56 % |

### Nouveaux signaux d'achat (poids 0, écran « Signaux d'achat forts »)

Poids de 0 : mesurés à part, hors combinaisons candidates, entretien des combinaisons et recalibrage (méthode du chef d'orchestre et du trader gelée jusqu'à fin février 2027).

Calendrier des résultats (Yahoo Finance) : historique lu pour 270 sociétés sur 270.

| Signal | Verdict | IC apprentissage | IC hors échantillon | Meilleurs − pires (12 m) | Meilleurs − indice (12 m) | Écart après frais, hors échantillon (/an) | Réussite des meilleurs | IC calme / tension | Années positives | Mois |
|---|---|---|---|---|---|---|---|---|---|---|
| Proximité du plus haut sur 52 semaines | **Alléger** | +0,044 | +0,022 (t = 0,5) | −2,03 % | −0,11 % | −3,2 % | 45 % | +0,063 / −0,079 | 62 % | 191 |
| Surprise sur les résultats (dernière, moins de 60 jours) | **Alléger** | +0,051 | +0,018 (t = 0,8) | +3,81 % | +2,82 % | +1,9 % | 45 % | +0,029 / +0,060 | 62 % | 191 |

- Proximité du plus haut sur 52 semaines — Alléger : signal faible ou instable : IC hors échantillon faible (+0,022), écart effacé par les frais (−3,2 %/an).
- Surprise sur les résultats (dernière, moins de 60 jours) — Alléger : signal faible ou instable : IC hors échantillon faible (+0,018).

Règles testées : règles de l'écran « Signaux d'achat forts » (seuils de l'agent entreprises), seules et combinées au momentum 12-1 (meilleurs 30 %) ; panier équipondéré, mensuel, frais compris ; correction de Holm sur les essais.

| Règle | Verdict | Actifs retenus (moyenne) | Écart à l'indice hors échantillon (/an) | Écart au momentum seul (/an) | p corrigée (Holm) |
|---|---|---|---|---|---|
| Plus haut sur 52 semaines (> 90 %) | **Non confirmée** | 74,6 | −4,2 % | −2,8 % | 1,000 |
| Surprise > +5 % (moins de 60 jours) | **Non confirmée** | 47,2 | −3,6 % | −2,2 % | 1,000 |
| Plus haut sur 52 semaines (> 90 %) + Momentum 12-1 (meilleurs 30 %) | **Non confirmée** | 32,4 | −2,5 % | −1,2 % | 1,000 |
| Surprise > +5 % (moins de 60 jours) + Momentum 12-1 (meilleurs 30 %) | **Prometteuse (non significative)** | 17,7 | +0,7 % | +2,0 % | 1,000 |
| Surprise > +5 % (moins de 60 jours) + Plus haut sur 52 semaines (> 90 %) + Momentum 12-1 (meilleurs 30 %) | **Non confirmée** | 12,5 | −1,5 % | −0,2 % | 1,000 |

Vente à découvert : non testable (historique gratuit du flottant indisponible), filtre d'exclusion seulement.

#### Valorisation historique (filtre de valorisation de l'écran, poids 0)

Méthode : moyenne des 60 mois précédents (36 au minimum) des PER et VE/EBITDA de fin de mois, connus à la date ; panier équipondéré, mensuel, frais compris ; correction de Holm sur les essais. Sociétés disposant d'un écart historique au moins un mois : 72 %.

| Signal | Verdict | IC apprentissage | IC hors échantillon | Meilleurs − pires (12 m) | Meilleurs − indice (12 m) | Écart après frais, hors échantillon (/an) | Réussite des meilleurs | IC calme / tension | Années positives | Mois |
|---|---|---|---|---|---|---|---|---|---|---|
| Valorisation historique (décote du PER et du VE/EBITDA sur leur moyenne de 5 ans) | **Alléger** | −0,077 | +0,006 (t = 0,1) | −0,44 % | −2,92 % | −0,0 % | 41 % | −0,061 / +0,109 | 38 % | 155 |

- Valorisation historique (décote du PER et du VE/EBITDA sur leur moyenne de 5 ans) — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,077), IC hors échantillon faible (+0,006), écart effacé par les frais (−0,0 %/an).

| Règle | Verdict | Actifs retenus (moyenne) | Écart à l'indice hors échantillon (/an) | Écart au momentum seul (/an) | p corrigée (Holm) |
|---|---|---|---|---|---|
| PER et VE/EBITDA sous leur moyenne de 5 ans | **Non confirmée** | 61,1 | −4,5 % | −3,1 % | 1,000 |
| Valorisation attractive (sous le secteur et sous la moyenne de 5 ans) | **Non confirmée** | n. d. | +0,0 % | +1,3 % | 1,000 |
| PER et VE/EBITDA sous leur moyenne de 5 ans + Momentum 12-1 (meilleurs 30 %) | **Non confirmée** | 10,0 | −2,7 % | −1,4 % | 1,000 |
| Valorisation attractive (sous le secteur et sous la moyenne de 5 ans) + Momentum 12-1 (meilleurs 30 %) | **Non confirmée** | n. d. | +0,0 % | +1,3 % | 1,000 |
| Hors valorisation excessive (pas à la fois > 30 % au-dessus du secteur et de la moyenne de 5 ans) + Momentum 12-1 (meilleurs 30 %) | **Non confirmée** | 43,2 | −1,2 % | +0,2 % | 1,000 |

« Hors valorisation excessive + momentum » se lit face au « momentum seul » (référence) : le filtre de l'écran apporte-t-il quelque chose au momentum ?

### Règles de l'ancienne méthode du trader (satellites, retirées en novembre 2026)

- **Stops et prise de bénéfices** (10 meilleures sociétés chaque mois, gardées 12 mois ; 890 positions hors échantillon) : avec les règles +4,43 % en moyenne (pire −31 %, réussite 53 %), sans +14,38 % (pire −68 %, réussite 62 %). Les stops **coûtent** du rendement moyen ; ils réduisent la dispersion (écart-type 24 % contre 37 %) — arbitrage à juger.
- Sorties : stop suiveur 551, prise de bénéfices puis échéance 297, stop 710, échéance 358.

## Matières premières

Horizon de référence : 3 mois · indice : moyenne équipondérée de l'univers · séparation apprentissage / vérification : 2018-06-30 · période 2009-12 → 2026-12, 17 actifs.

| Signal | Verdict | IC apprentissage | IC hors échantillon | Meilleurs − pires (3 m) | Meilleurs − indice (3 m) | Écart après frais, hors échantillon (/an) | Réussite des meilleurs | IC calme / tension | Années positives | Mois |
|---|---|---|---|---|---|---|---|---|---|---|
| Niveau historique | **Garder** | +0,127 | +0,148 (t = 2,9) | +5,91 % | +3,17 % | +28,4 % | 56 % | +0,103 / +0,296 | 77 % | 153 |
| Positionnement CFTC | **Alléger** | +0,102 | −0,026 (t = −0,6) | +1,41 % | −0,09 % | −0,4 % | 46 % | +0,021 / +0,113 | 56 % | 202 |
| Positionnement CFTC — variation 6 mois | **Alléger** | −0,075 | +0,004 (t = 0,1) | −0,93 % | −0,84 % | −13,9 % | 46 % | −0,018 / −0,102 | 47 % | 196 |
| Structure de la courbe (portage) | **Supprimer** | +0,011 | −0,002 (t = −0,1) | −0,68 % | −1,63 % | −17,8 % | 45 % | +0,012 / −0,035 | 50 % | 178 |
| Tendance | **Supprimer** | −0,082 | −0,042 (t = −0,8) | −3,05 % | −0,51 % | −8,6 % | 44 % | −0,037 / −0,164 | 33 % | 202 |
| Positionnement CFTC — variation 3 mois | **Supprimer** | −0,112 | −0,028 (t = −0,7) | −2,02 % | −1,66 % | −11,5 % | 41 % | −0,060 / −0,109 | 35 % | 199 |
| Stocks EIA | **Données insuffisantes** | n. d. | n. d. (t = n. d.) | n. d. | n. d. | n. d. | n. d. | n. d. / n. d. | n. d. | 0 |
| Stocks EIA — variation 3 mois | **Données insuffisantes** | n. d. | n. d. (t = n. d.) | n. d. | n. d. | n. d. | n. d. | n. d. / n. d. | n. d. | 0 |
| Stocks EIA — variation 6 mois | **Données insuffisantes** | n. d. | n. d. (t = n. d.) | n. d. | n. d. | n. d. | n. d. | n. d. / n. d. | n. d. | 0 |
| Note globale actuelle | **Alléger** | +0,042 | +0,005 (t = 0,1) | +0,73 % | +1,52 % | +11,7 % | 48 % | +0,009 / +0,080 | 44 % | 202 |
| Note recalibrée | **Alléger** | +0,064 | +0,048 (t = 1,0) | +2,16 % | +2,38 % | +15,0 % | 52 % | +0,026 / +0,173 | 61 % | 202 |

Raisons des verdicts :
- Niveau historique — Garder : prédictif dans les deux moitiés (IC +0,127 puis +0,148 hors échantillon, t = 2,9), écart meilleurs − pires de +28,4 %/an après frais hors échantillon.
- Positionnement CFTC — Alléger : signal faible ou instable : IC hors échantillon faible (−0,026), écart effacé par les frais (−0,4 %/an).
- Positionnement CFTC — variation 6 mois — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,075), IC hors échantillon faible (+0,004), écart effacé par les frais (−13,9 %/an).
- Structure de la courbe (portage) — Supprimer : aucun pouvoir prédictif : IC +0,004 sur tout l'historique, −0,002 hors échantillon.
- Tendance — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,062 sur tout l'historique, −0,042 hors échantillon.
- Positionnement CFTC — variation 3 mois — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,070 sur tout l'historique, −0,028 hors échantillon.
- Stocks EIA — Données insuffisantes : 0 mois mesurés dont 0 hors échantillon, 3 actifs en moyenne : pas de conclusion (minimum 48 mois, 24 hors échantillon, 8 actifs).
- Stocks EIA — variation 3 mois — Données insuffisantes : 0 mois mesurés dont 0 hors échantillon, 3 actifs en moyenne : pas de conclusion (minimum 48 mois, 24 hors échantillon, 8 actifs).
- Stocks EIA — variation 6 mois — Données insuffisantes : 0 mois mesurés dont 0 hors échantillon, 3 actifs en moyenne : pas de conclusion (minimum 48 mois, 24 hors échantillon, 8 actifs).
- Note globale actuelle — Alléger : signal faible ou instable : IC hors échantillon faible (+0,005).
- Note recalibrée — Alléger : signal faible ou instable : peu significatif hors échantillon (t = 1,0).

### Cible et comparaison au « momentum seul »

Référence « momentum seul » (meilleurs 20 % sur 12 mois hors dernier mois, rééquilibrage mensuel, frais compris) hors échantillon : +0,1 %/an, soit −11,7 pt/an face à l'indice (+11,9 %/an) ; ses actifs retenus battent l'indice 44 % du temps à 3 mois, 42 % à 6 mois (gain / perte 1,28).

| Signal | Battent l'indice à 3 m | à 6 m | Gain / perte à 3 m | à 6 m | Panier − indice (/an, hors éch.) | Panier − momentum seul (/an, hors éch.) |
|---|---|---|---|---|---|---|
| **Note globale actuelle** | 48 % | 48 % | 1,48 | 1,58 | +11,6 pt | +23,3 pt |
| **Note recalibrée** | 52 % | 50 % | 1,46 | 1,57 | +13,2 pt | +24,9 pt |
| Niveau historique | 56 % | 61 % | 1,53 | 1,28 | +18,4 pt | +30,1 pt |
| Stocks EIA — variation 3 mois | n. d. | n. d. | n. d. | n. d. | +1,7 pt | +13,4 pt |
| Tendance | 44 % | 43 % | 1,17 | 1,31 | −2,8 pt | +8,9 pt |
| Stocks EIA | n. d. | n. d. | n. d. | n. d. | −3,1 pt | +8,6 pt |
| Positionnement CFTC | 46 % | 47 % | 1,08 | 0,96 | −5,0 pt | +6,7 pt |
| Positionnement CFTC — variation 6 mois | 46 % | 46 % | 0,99 | 1,01 | −8,4 pt | +3,3 pt |
| Positionnement CFTC — variation 3 mois | 41 % | 44 % | 0,95 | 1,02 | −8,9 pt | +2,8 pt |
| Stocks EIA — variation 6 mois | n. d. | n. d. | n. d. | n. d. | −14,9 pt | −3,2 pt |
| Structure de la courbe (portage) | 45 % | 41 % | 0,88 | 0,94 | −24,4 pt | −12,6 pt |

Gain / perte : gain moyen des actifs retenus qui battent l'indice ÷ perte moyenne de ceux qui font moins bien (au-dessus de 1, les gagnants gagnent plus que les perdants ne perdent).

### Combinaisons de signaux

Règle : actif retenu s'il est dans les meilleurs 30 % sur chaque signal combiné. Candidats (2) : Niveau historique, Positionnement CFTC. 1 paires et triplets essayés, classés sur l'apprentissage seulement ; seuil de Bonferroni pour 1 essais : t ≥ 1,64 (1 combinaison(s) le franchissent sur l'apprentissage). Les 1 meilleures sont jugées hors échantillon, avec une correction de Holm (seuil 0,05).

| Combinaison | Verdict | t apprentissage | Panier − indice (/an, hors éch.) | Panier − momentum seul | p corrigée | Battent l'indice 3 m / 6 m | Gain / perte 3 m / 6 m | Actifs retenus |
|---|---|---|---|---|---|---|---|---|
| Niveau historique + Positionnement CFTC | **Prometteuse (non significative)** | 2,2 | +4,7 pt | +16,5 pt | 0,198 | 50 % / 58 % | 1,45 / 1,14 | 2,5 (76 % des mois) |

Note globale actuelle, par horizon :

| Horizon | IC moyen | t | Meilleurs | Pires | Indice | Réussite meilleurs | Réussite pires |
|---|---|---|---|---|---|---|---|
| 1 mois | +0,015 | 0,7 | +1,44 % | +0,95 % | +0,63 % | 51 % | 48 % |
| 3 mois | +0,024 | 0,7 | +3,51 % | +2,78 % | +2,00 % | 48 % | 49 % |
| 6 mois | −0,006 | −0,1 | +6,95 % | +6,96 % | +4,13 % | 48 % | 48 % |
| 12 mois | −0,022 | −0,3 | +13,56 % | +12,97 % | +8,28 % | 44 % | 51 % |

## Secteurs (États-Unis)

Horizon de référence : 3 mois · indice : SPY · séparation apprentissage / vérification : 2018-08-31 · période 2009-12 → 2026-12, 11 actifs.

| Signal | Verdict | IC apprentissage | IC hors échantillon | Meilleurs − pires (3 m) | Meilleurs − indice (3 m) | Écart après frais, hors échantillon (/an) | Réussite des meilleurs | IC calme / tension | Années positives | Mois |
|---|---|---|---|---|---|---|---|---|---|---|
| Phase du cycle (rotation) | **Alléger** | −0,102 | +0,159 (t = 2,9) | +1,04 % | −0,27 % | +10,5 % | 42 % | −0,002 / +0,137 | 65 % | 198 |
| Momentum 12 mois | **Alléger** | −0,031 | +0,035 (t = 0,7) | −0,23 % | −0,45 % | +2,1 % | 46 % | +0,026 / −0,099 | 53 % | 190 |
| Note de rotation (tendance et cycle) | **Alléger** | −0,067 | +0,093 (t = 1,7) | +0,68 % | −0,38 % | +7,9 % | 44 % | +0,011 / +0,013 | 59 % | 198 |

Raisons des verdicts :
- Phase du cycle (rotation) — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,102).
- Momentum 12 mois — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,031), peu significatif hors échantillon (t = 0,7).
- Note de rotation (tendance et cycle) — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,067).

Note globale actuelle, par horizon :

| Horizon | IC moyen | t | Meilleurs | Pires | Indice | Réussite meilleurs | Réussite pires |
|---|---|---|---|---|---|---|---|
| 1 mois | +0,012 | 0,4 | +0,95 % | +0,70 % | +1,14 % | 45 % | 57 % |
| 3 mois | +0,011 | 0,2 | +3,18 % | +2,51 % | +3,57 % | 44 % | 60 % |
| 6 mois | +0,030 | 0,5 | +6,76 % | +5,96 % | +7,35 % | 42 % | 58 % |
| 12 mois | −0,046 | −0,7 | +12,36 % | +12,96 % | +14,88 % | 37 % | 55 % |

Phases reconstituées (mois) : Surchauffe 67, Reprise 51, Expansion sans inflation 44, Ralentissement inflationniste 39.

## Suivi de tendance (ETF pays, secteurs, matières)

Seuils du suivi de tendance du chef d'orchestre et de la poche « tendance » du trader (agents/backtest/tendance.py).

Période : 2010-01-31 → 2026-12-31 (204 mois), coupure apprentissage / vérification au 2018-07-31. Univers : pays 30, secteurs 11, matieres 9 ETF.

**Périodes de momentum** (IC moyen dans chaque catégorie ; écart mensuel premier − dernier tiers) :

| Définition | IC 1 mois (appr. / vérif.) | IC 3 mois (appr. / vérif.) | Écart des tiers à 1 mois, % (appr. / vérif.) |
|---|---|---|---|
| 12 mois hors dernier mois (retenue) | +0,015 / +0,017 | +0,003 / +0,034 | +0,68 / +0,18 |
| 12 mois | +0,006 / +0,019 | −0,003 / +0,020 | +0,60 / +0,22 |
| 6 mois hors dernier mois | −0,026 / +0,016 | −0,038 / +0,052 | +0,27 / +0,35 |
| 6 mois | −0,035 / +0,027 | −0,040 / +0,046 | +0,29 / +0,41 |
| 3 mois hors dernier mois | +0,009 / −0,042 | −0,022 / −0,006 | −0,06 / −0,35 |

**Filtre de tendance** (rendement à 3 mois relatif à la catégorie, premier tiers de force relative) : tendance positive +0,18 % (2414 cas), tendance négative −0,29 % (819 cas). Rendement absolu à 3 mois : +1,84 % en tendance positive, +1,86 % sinon.

**Excès** (tendances fortes ; écart de rendement relatif à 3 mois, actifs en excès − autres) :

| Critère | Seuil | Cas (appr. / vérif.) | Écart appr. % | Écart vérif. % |
|---|---|---|---|---|
| parabolique | 1.5 | 121 / 148 | +0,74 | +0,46 |
| parabolique | 2.0 | 53 / 67 | +0,37 | +2,45 |
| parabolique | 2.5 ✔ | 21 / 27 | −0,21 | −1,61 |
| parabolique | 3.0 | 8 / 14 | −4,28 | −2,96 |
| valorisation | 70 ✔ | 269 / 319 | −0,42 | −1,09 |
| valorisation | 80 | 207 / 262 | −0,35 | −1,23 |
| valorisation | 90 | 127 / 181 | −0,15 | −0,98 |
| positionnement | 80 | 56 / 79 | −0,46 | −0,82 |
| positionnement | 90 | 39 / 47 | −1,01 | −0,15 |
| positionnement | 95 ✔ | 28 / 27 | −1,02 | −2,11 |

**Poche « tendance »** (6 lignes au plus, frais 0,14 % par ordre) :

| Momentum | Variante | Rendement annuel % (appr. / vérif.) | Sharpe (appr. / vérif.) | Perte max % (appr. / vérif.) | Ordres par an |
|---|---|---|---|---|---|
| 12-1 | sans stop (sortie sur la force relative) | +1,1 / +8,4 | −0,06 / +0,39 | −32,3 / −23,3 | 25 |
| 12-1 | moyenne 200 jours | +1,5 / +4,6 | −0,04 / +0,17 | −28,1 / −22,9 | 29 |
| 12-1 | −8 % du plus haut | +2,9 / +4,7 | +0,08 / +0,20 | −20,8 / −19,7 | 43 |
| 12-1 | −12 % du plus haut | +2,4 / +6,7 | +0,03 / +0,33 | −25,8 / −20,1 | 32 |
| 12-1 | −15 % du plus haut | +2,0 / +9,1 | 0,00 / +0,49 | −24,8 / −15,9 | 28 |
| 12-1 | −20 % du plus haut | +0,6 / +9,5 | −0,10 / +0,51 | −34,6 / −20,2 | 26 |
| 12-1 | moyenne 200 jours ou −12 % | +2,1 / +6,5 | +0,01 / +0,31 | −23,9 / −16,9 | 34 |
| 12-1 | −12 %, sortie sous la médiane | +5,9 / +3,6 | +0,30 / +0,12 | −25,8 / −20,1 | 27 |
| 12-1 | −12 %, filtre des excès (retenue) | +3,3 / +7,9 | +0,11 / +0,40 | −25,8 / −16,6 | 32 |
| 12-1 | −15 %, filtre des excès | +2,8 / +8,9 | +0,06 / +0,46 | −24,2 / −17,5 | 29 |
| 12-1 | sans stop, filtre des excès | +1,7 / +9,7 | −0,02 / +0,46 | −31,6 / −23,5 | 25 |
| 6-1 | sans stop (sortie sur la force relative) | +0,3 / +5,3 | −0,14 / +0,20 | −45,8 / −23,8 | 33 |
| 6-1 | moyenne 200 jours | +1,3 / +4,3 | −0,06 / +0,14 | −40,9 / −26,1 | 36 |
| 6-1 | −8 % du plus haut | +1,2 / +2,4 | −0,07 / +0,03 | −29,9 / −22,7 | 54 |
| 6-1 | −12 % du plus haut | +1,1 / +2,9 | −0,07 / +0,06 | −41,4 / −23,9 | 42 |
| 6-1 | −15 % du plus haut | +1,5 / +4,0 | −0,04 / +0,13 | −40,3 / −21,2 | 37 |
| 6-1 | −20 % du plus haut | +0,5 / +6,5 | −0,12 / +0,28 | −44,6 / −20,8 | 35 |
| 6-1 | moyenne 200 jours ou −12 % | +1,0 / +5,4 | −0,09 / +0,22 | −41,8 / −21,4 | 42 |
| 6-1 | −12 %, sortie sous la médiane | +4,4 / +3,5 | +0,19 / +0,10 | −31,3 / −24,1 | 33 |
| 6-1 | −12 %, filtre des excès | +2,2 / +6,1 | +0,02 / +0,28 | −31,5 / −19,7 | 41 |
| 6-1 | −15 %, filtre des excès | +1,9 / +6,6 | −0,00 / +0,31 | −36,0 / −20,2 | 37 |
| 6-1 | sans stop, filtre des excès | +1,0 / +8,3 | −0,08 / +0,43 | −39,8 / −21,2 | 34 |
| — | Univers équipondéré | +4,8 / +8,5 | +0,20 / +0,44 | −23,8 / −26,5 | — |
| — | Indice mondial (ACWI) | +9,8 / +10,7 | +0,59 / +0,56 | −21,9 / −25,7 | — |

## Note actuelle contre note recalibrée

Poids réglés sur la première moitié de l'historique seulement, jugés sur la seconde. Une proposition n'est retenue que si la note recalibrée fait mieux hors échantillon (IC et écart après frais).

| Agent | Section | IC hors échantillon actuel → recalibré | Écart après frais actuel → recalibré | Retenue | Raison |
|---|---|---|---|---|---|
| pays | ponderations | −0,040 → −0,048 | −3,2 % → −2,9 % | non | pas d'amélioration hors échantillon (IC -0,040 → -0,048, écart après frais -3,2 → -2,9 %/an) : pondérations actuelles conservées |
| chef | poids → pays | −0,033 → −0,021 | −0,7 % → −0,0 % | oui | hors échantillon, IC -0,033 → -0,021 et écart après frais -0,7 → -0,0 %/an |
| entreprises | ponderations | +0,024 → +0,029 | −3,2 % → −1,9 % | oui | hors échantillon, IC +0,024 → +0,029 et écart après frais -3,2 → -1,9 %/an |
| matieres_premieres | familles → metaux_precieux → ponderations | +0,005 → +0,048 | +11,7 % → +15,0 % | non | hors échantillon, IC +0,005 → +0,048 et écart après frais +11,7 → +15,0 %/an ; non proposée : ces pondérations ont déjà été recalibrées par le backtest de 2026-11 (proposition appliquée), pas de nouveau réglage sur presque les mêmes données avant 6 mois |
| matieres_premieres | familles → metaux_industriels → ponderations | +0,005 → +0,048 | +11,7 % → +15,0 % | non | hors échantillon, IC +0,005 → +0,048 et écart après frais +11,7 → +15,0 %/an ; non proposée : ces pondérations ont déjà été recalibrées par le backtest de 2026-11 (proposition appliquée), pas de nouveau réglage sur presque les mêmes données avant 6 mois |
| matieres_premieres | familles → energie → ponderations | +0,005 → +0,048 | +11,7 % → +15,0 % | non | hors échantillon, IC +0,005 → +0,048 et écart après frais +11,7 → +15,0 %/an ; non proposée : ces pondérations ont déjà été recalibrées par le backtest de 2026-11 (proposition appliquée), pas de nouveau réglage sur presque les mêmes données avant 6 mois |
| matieres_premieres | familles → agricoles → ponderations | +0,005 → +0,048 | +11,7 % → +15,0 % | non | hors échantillon, IC +0,005 → +0,048 et écart après frais +11,7 → +15,0 %/an ; non proposée : ces pondérations ont déjà été recalibrées par le backtest de 2026-11 (proposition appliquée), pas de nouveau réglage sur presque les mêmes données avant 6 mois |

- `agents/chef/config.json` (poids → pays) : fondamentaux 20 → 19, tendance 15 → 16
- `agents/entreprises/config.json` (ponderations) : croissance_ca 0.07 → 0.052, croissance_benefice 0.06 → 0.045, marge_op 0.06 → 0.045, conversion_cash 0.05 → 0.073, dette_ebitda 0.05 → 0.037, couverture_interets 0.03 → 0.022, roic 0.06 → 0.045, per_secteur 0.06 → 0.045, ev_ebitda_secteur 0.04 → 0.03, momentum_12m 0.06 → 0.088, fscore 0.06 → 0.061, fcf_yield 0.05 → 0.037, benefices_normalises 0.03 → 0.029, roic_wacc 0.05 → 0.037, regularite 0.04 → 0.08, rendement_actionnaire 0.03 → 0.044, altman_z 0.04 → 0.03, mscore 0.02 → 0.023, goodwill_actif 0.02 → 0.027, current_ratio 0.02 → 0.015, marge_brute 0.03 → 0.048, cycle_cash 0.02 → 0.023, capex_amortissements 0.01 → 0.013, intensite_rd 0.01 → 0.013, evolution_actions 0.01 → 0.018

## Entretien de la méthode (chef d'orchestre et trader)

Combinaisons en service (agents/chef/config.json → selections) rejugées hors échantillon avec les règles de ce rapport. Garde-fous : retrait seulement après deux mois « Non confirmée » de suite ; ajout seulement si la combinaison passe le seuil corrigé des essais sur l'apprentissage et bat l'indice et le momentum seul hors échantillon, une seule par trimestre ; aucun changement si le panier proposé (union des combinaisons) ne fait pas mieux hors échantillon.

### Entreprises américaines

| Combinaison en service | Verdict | Écart à l'indice (hors échantillon) | Écart au momentum seul |
|---|---|---|---|
| M-score de Beneish + Goodwill / actif | Non confirmée | −10,8 pt/an | −9,5 pt/an |
| Goodwill / actif + Rendement du FCF | Non confirmée | +0,0 pt/an | +1,3 pt/an |
| Conversion du bénéfice en cash + Goodwill / actif + Rendement du FCF | Non confirmée | −13,2 pt/an | −11,9 pt/an |

Candidate à l'ajout : aucune (Marge brute + Conversion du bénéfice en cash + Goodwill / actif : ne bat pas l'indice hors échantillon, ne bat pas le momentum seul hors échantillon; Intensité en R&D — variation annuelle + Conversion du bénéfice en cash : signal en variation, non calculé au quotidien par les agents, ne bat pas l'indice hors échantillon, ne bat pas le momentum seul hors échantillon; Intensité en R&D — variation annuelle + Marge brute + Conversion du bénéfice en cash : signal en variation, non calculé au quotidien par les agents, ne bat pas l'indice hors échantillon, ne bat pas le momentum seul hors échantillon).

### Matières premières

| Combinaison en service | Verdict | Écart à l'indice (hors échantillon) | Écart au momentum seul |
|---|---|---|---|
| Niveau historique + Positionnement CFTC | Prometteuse (non significative) | +4,7 pt/an | +16,5 pt/an |

Candidate à l'ajout : aucune (aucune combinaison retenue hors service).

**Recalibrage du mois à valider : nouvelles pondérations (chef d'orchestre, agent entreprises)**
- pondérations : agents/chef/config.json → poids → pays — hors échantillon, IC -0,033 → -0,021 et écart après frais -0,7 → -0,0 %/an
- pondérations : agents/entreprises/config.json → ponderations — hors échantillon, IC +0,024 → +0,029 et écart après frais -3,2 → -1,9 %/an

Non proposé :
- entreprises : dernière combinaison de la poche conservée faute de remplaçante


## Non testables (faute d'historique)

- **Géopolitique** (géopolitique / chef d'orchestre) : pas d'historique gratuit et daté des événements tels qu'ils étaient connus (le score est construit à partir de dépêches et d'une lecture par Gemini).
- **Flux des ETF pays et sectoriels** (pays / chef d'orchestre) : pas d'historique gratuit du nombre de parts en circulation : l'agent l'accumule depuis sa mise en service (quelques mois seulement).
- **Guidance et révisions des estimations** (entreprises (dynamique des résultats)) : historique des estimations des analystes payant ; guidance extraite des 8-K par Gemini, non reproductible à l'identique sur 15 ans.
- **Textes rédigés par Gemini** (tous) : textes, sans valeur numérique à tester.
- **Activité réelle (données alternatives)** (données alternatives) : séries (Google Trends, satellites, trafic) sans historique homogène gratuit sur 10 ans.
- **Achats d'initiés (formulaires 4)** (initiés) : testable en principe (EDGAR depuis 2003), mais des centaines de milliers de formulaires à lire : non retenu pour tenir dans le temps de calcul d'un job GitHub ; option à ajouter en lot séparé.
- **Risque pays, contradicteur** (risque) : objections et paliers construits à partir de sources sans historique (actualité, écarts de crédit souverains payants) ; seul le régime calme / tension est reconstitué (VIX).
- **Hystérésis des verdicts** (chef d'orchestre) : règle quotidienne (3 jours de confirmation) : sans objet en rééquilibrage mensuel.
- **Vente à découvert (part du flottant)** (entreprises (signaux d'achat, poids 0)) : historique gratuit insuffisant : Yahoo Finance ne publie que le dernier relevé ; FINRA publie l'historique des positions vendeuses, mais pas celui du flottant, au dénominateur de la mesure. Sert uniquement de filtre d'exclusion dans l'écran « Signaux d'achat forts ».

## Biais et limites

- **Biais du survivant** : l'univers est la liste actuelle (pays suivis, sociétés de l'agent entreprises). Les sociétés disparues, rachetées ou sorties de l'indice manquent, ce qui embellit surtout les signaux de qualité et de solidité (Z-score, F-score) et la performance absolue des paniers.
- **Sur-ajustement** : les poids recalibrés sont réglés sur la seule première moitié et retenus seulement s'ils font mieux sur la seconde ; le retrait vers les poids actuels limite les écarts. Un IC de 0,02 à 0,05 est habituel pour un signal utile ; au-delà de 0,10, se méfier d'une erreur de données.
- **Petits échantillons** : moins de 48 mois mesurés ou de 24 mois hors échantillon → « Données insuffisantes », sans conclusion. Les rendements à 6 et 12 mois se chevauchent d'un mois sur l'autre : la statistique t est corrigée (Newey-West).
- **Données révisées** : FMI, OCDE (inflation, indicateur avancé) publient des séries révisées, sans les millésimes d'origine ; un retard de publication est appliqué, mais une révision ultérieure peut subsister. Les comptes SEC sont, eux, datés par leur dépôt.
- **Approximations** : valorisation des pays par le rendement du dividende de l'ETF (le PER historique n'est pas gratuit), structure de la courbe par le portage des ETF à contrats, paliers de risque par le VIX.

## Sources

- FRED (CSV public) : 6 lecture(s) réussie(s), 0 en échec
- Yahoo Finance (yfinance) : 441 lecture(s) réussie(s), 1 en échec (USO : 'USO')
- OCDE (indicateur avancé) : 2 lecture(s) réussie(s), 0 en échec
- OCDE (inflation) : 2 lecture(s) réussie(s), 0 en échec
- BRI (taux directeurs) : 0 lecture(s) réussie(s), 1 en échec (https://stats.bis.org/api/v2/data/dataflow/BIS/WS_CBPOL/1.0/M.AE+AR+AU+BR+CA+CH+CL+CN+CO+EG+GB+ID+IN+JP+KR+MX+PL+SA+SE+SG+TH+TR+TW+US+VN+XM+ZA : HTTP 503)
- FMI (croissance du PIB) : 1 lecture(s) réussie(s), 0 en échec
- SEC (XBRL companyfacts) : 546 lecture(s) réussie(s), 0 en échec
- Yahoo Finance (calendrier des résultats) : 270 lecture(s) réussie(s), 0 en échec
- CFTC (Commitments of Traders) : 2 lecture(s) réussie(s), 0 en échec
- EIA (fichiers historiques) : 3 lecture(s) réussie(s), 0 en échec

## En bref

1. **Ce qui anticipe** (« Garder », jugé hors échantillon) : Niveau historique (matières), Rendement pour l'actionnaire (entreprises).
2. **Combinaisons** : 86 essais, confirmées après correction des essais multiples : aucune.
3. **Ce qui n'anticipe pas** (« Supprimer ») : Croissance du PIB — variation 6 mois (pays), Indicateur avancé (OCDE) — variation 6 mois (pays), Inflation (pays), Devise sur 3 mois — variation 6 mois (pays), Croissance du PIB (pays), Tendance (matières), et 11 autres.
4. **Ce qui marche à l'envers**, nettement (t ≤ −2) : Indicateur avancé (OCDE) (pays), Cycle de conversion du cash (entreprises), Devise sur 3 mois (pays).
5. **Momentum seul** (meilleurs 20 % sur 12 mois hors dernier mois), face à l'indice hors échantillon : pays −0,0 pt/an, entreprises −1,3 pt/an, matières −11,7 pt/an.
6. **Bat le momentum seul** (après frais, hors échantillon) : Note globale actuelle matières (+23,3 pt/an, non significatif), Note recalibrée matières (+24,9 pt/an, non significatif), combinaison Niveau historique + Positionnement CFTC (matières, +16,5 pt/an, non significatif).
7. **Ne bat pas le momentum seul** : Note globale actuelle pays (−4,7 pt/an, non significatif), Note recalibrée pays (−6,3 pt/an, non significatif), Score du chef d'orchestre pays (−4,8 pt/an, non significatif), Score recalibré pays (−3,8 pt/an, non significatif), Note globale actuelle entreprises (−2,0 pt/an, non significatif).
8. Bilan : sur 8 notes, 2 font mieux que le momentum seul hors échantillon : la règle sans analyse reste la référence à battre.
9. Prudence : univers actuel (biais du survivant), petits univers pour les pays et les matières, écarts souvent non significatifs.
10. **Recalibrage du mois à valider : nouvelles pondérations (chef d'orchestre, agent entreprises)** (pull request à valider ; rien n'est appliqué sans elle).
