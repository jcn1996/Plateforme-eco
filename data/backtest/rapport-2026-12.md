# Backtest des règles de notation — 2026-12

Rapport produit automatiquement par l'agent backtest (`agents/backtest/`, méthode : `agents/backtest/methode.md`). Rééquilibrage mensuel ; meilleurs 20 % contre pires 20 % et contre l'indice de référence ; coefficient d'information (IC, corrélation de rang entre le signal et la performance future) ; frais de transaction inclus dans l'écart annuel. Les verdicts se jugent hors échantillon (seconde moitié de l'historique).

**Rien n'est modifié automatiquement** : les nouvelles pondérations sont seulement proposées dans une pull request séparée.

## Synthèse

Alléger : 36 · Données insuffisantes : 3 · Garder : 3 · Supprimer : 26

## Pays

**Biais du survivant mesuré** : l'univers actuel, équipondéré et rejoué dans le passé, fait −3,6 pt/an par rapport à l'indice. Les pays suivis existent tous depuis le début : l'écart traduit surtout le poids des États-Unis dans l'indice, pas un biais du survivant ; les signaux se jugent entre pays.

Horizon de référence : 6 mois · indice : ACWI · séparation apprentissage / vérification : 2018-06-30 · période 2009-12 → 2026-12, 30 actifs.

| Signal | Verdict | IC apprentissage | IC hors échantillon | Meilleurs − pires (6 m) | Meilleurs − indice (6 m) | Écart après frais, hors échantillon (/an) | Réussite des meilleurs | IC calme / tension | Années positives | Mois |
|---|---|---|---|---|---|---|---|---|---|---|
| Momentum 12 mois | **Alléger** | +0,002 | +0,059 (t = 1,4) | +0,34 % | −1,69 % | +0,9 % | 43 % | +0,031 / +0,025 | 53 % | 198 |
| Valorisation relative | **Alléger** | −0,006 | +0,042 (t = 0,8) | +0,55 % | −1,43 % | +4,4 % | 40 % | +0,021 / +0,003 | 53 % | 197 |
| Indicateur avancé (OCDE) — variation 3 mois | **Alléger** | +0,081 | −0,056 (t = −1,4) | +0,99 % | −2,01 % | +9,5 % | 42 % | +0,029 / −0,046 | 47 % | 196 |
| Inflation — variation 3 mois | **Alléger** | −0,023 | +0,057 (t = 2,2) | +0,57 % | −1,97 % | +2,8 % | 39 % | +0,006 / +0,058 | 47 % | 196 |
| Inflation — variation 6 mois | **Alléger** | −0,051 | +0,030 (t = 1,1) | +0,11 % | −2,56 % | +0,5 % | 40 % | −0,030 / +0,066 | 41 % | 193 |
| Croissance du PIB | **Supprimer** | −0,082 | −0,041 (t = −1,0) | −2,49 % | −3,55 % | −5,7 % | 36 % | −0,096 / +0,070 | 39 % | 199 |
| Devise sur 3 mois | **Supprimer** | −0,028 | −0,066 (t = −2,3) | −2,30 % | −2,88 % | −12,5 % | 38 % | −0,037 / −0,081 | 33 % | 199 |
| Indicateur avancé (OCDE) | **Supprimer** | −0,161 | −0,151 (t = −4,2) | −5,46 % | −5,71 % | −3,5 % | 33 % | −0,188 / −0,035 | 17 % | 199 |
| Inflation | **Supprimer** | +0,038 | −0,058 (t = −1,4) | −0,51 % | −2,05 % | −3,4 % | 41 % | −0,010 / −0,001 | 50 % | 199 |
| Croissance du PIB — variation 3 mois | **Supprimer** | −0,022 | −0,037 (t = −1,1) | −0,57 % | −3,63 % | +2,9 % | 35 % | −0,088 / +0,237 | 53 % | 50 |
| Devise sur 3 mois — variation 3 mois | **Supprimer** | +0,017 | −0,036 (t = −1,2) | −0,94 % | −2,37 % | −6,5 % | 41 % | +0,001 / −0,046 | 47 % | 196 |
| Valorisation relative — variation 3 mois | **Supprimer** | +0,015 | −0,007 (t = −0,2) | +0,16 % | −1,58 % | −3,6 % | 42 % | +0,002 / +0,010 | 47 % | 194 |
| Croissance du PIB — variation 6 mois | **Supprimer** | −0,040 | −0,082 (t = −1,5) | −1,44 % | −3,35 % | −1,4 % | 37 % | −0,107 / +0,116 | 47 % | 97 |
| Devise sur 3 mois — variation 6 mois | **Supprimer** | +0,032 | −0,053 (t = −1,7) | −0,92 % | −2,20 % | −10,4 % | 41 % | −0,009 / −0,015 | 59 % | 193 |
| Indicateur avancé (OCDE) — variation 6 mois | **Supprimer** | −0,004 | −0,067 (t = −1,6) | −0,75 % | −2,99 % | −0,0 % | 38 % | −0,042 / −0,010 | 53 % | 193 |
| Valorisation relative — variation 6 mois | **Supprimer** | +0,017 | −0,003 (t = −0,1) | −0,47 % | −1,85 % | +0,6 % | 40 % | −0,000 / +0,035 | 47 % | 191 |
| Note globale actuelle | **Supprimer** | −0,070 | −0,040 (t = −0,9) | −1,87 % | −2,77 % | −2,5 % | 37 % | −0,065 / −0,020 | 22 % | 199 |
| Note globale sans règle de prudence | **Supprimer** | −0,067 | −0,038 (t = −0,9) | −1,94 % | −2,82 % | −2,6 % | 37 % | −0,063 / −0,015 | 28 % | 199 |
| Note recalibrée | **Supprimer** | −0,048 | −0,050 (t = −1,1) | −1,55 % | −3,06 % | −1,9 % | 36 % | −0,061 / −0,002 | 39 % | 199 |

Raisons des verdicts :
- Momentum 12 mois — Alléger : signal faible ou instable : peu significatif hors échantillon (t = 1,4).
- Valorisation relative — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,006), peu significatif hors échantillon (t = 0,8).
- Indicateur avancé (OCDE) — variation 3 mois — Alléger : signal faible ou instable : IC hors échantillon faible (−0,056).
- Inflation — variation 3 mois — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,023).
- Inflation — variation 6 mois — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,051), peu significatif hors échantillon (t = 1,1).
- Croissance du PIB — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,062 sur tout l'historique, −0,041 hors échantillon.
- Devise sur 3 mois — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,046 sur tout l'historique, −0,066 hors échantillon.
- Indicateur avancé (OCDE) — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,156 sur tout l'historique, −0,151 hors échantillon.
- Inflation — Supprimer : aucun pouvoir prédictif : IC −0,008 sur tout l'historique, −0,058 hors échantillon.
- Croissance du PIB — variation 3 mois — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,029 sur tout l'historique, −0,037 hors échantillon.
- Devise sur 3 mois — variation 3 mois — Supprimer : aucun pouvoir prédictif : IC −0,009 sur tout l'historique, −0,036 hors échantillon.
- Valorisation relative — variation 3 mois — Supprimer : aucun pouvoir prédictif : IC +0,004 sur tout l'historique, −0,007 hors échantillon.
- Croissance du PIB — variation 6 mois — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,061 sur tout l'historique, −0,082 hors échantillon.
- Devise sur 3 mois — variation 6 mois — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,010 sur tout l'historique, −0,053 hors échantillon.
- Indicateur avancé (OCDE) — variation 6 mois — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,035 sur tout l'historique, −0,067 hors échantillon.
- Valorisation relative — variation 6 mois — Supprimer : aucun pouvoir prédictif : IC +0,007 sur tout l'historique, −0,003 hors échantillon.
- Note globale actuelle — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,056 sur tout l'historique, −0,040 hors échantillon.
- Note globale sans règle de prudence — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,053 sur tout l'historique, −0,038 hors échantillon.
- Note recalibrée — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,049 sur tout l'historique, −0,050 hors échantillon.

### Cible et comparaison au « momentum seul »

Référence « momentum seul » (meilleurs 20 % sur 12 mois hors dernier mois, rééquilibrage mensuel, frais compris) hors échantillon : +10,7 %/an, soit −0,4 pt/an face à l'indice (+11,0 %/an) ; ses actifs retenus battent l'indice 45 % du temps à 3 mois, 43 % à 6 mois (gain / perte 0,80).

| Signal | Battent l'indice à 3 m | à 6 m | Gain / perte à 3 m | à 6 m | Panier − indice (/an, hors éch.) | Panier − momentum seul (/an, hors éch.) |
|---|---|---|---|---|---|---|
| **Note globale actuelle** | 40 % | 37 % | 0,96 | 0,85 | −5,2 pt | −4,9 pt |
| **Note recalibrée** | 40 % | 36 % | 0,92 | 0,82 | −6,1 pt | −5,7 pt |
| Valorisation relative | 44 % | 40 % | 1,07 | 1,07 | +0,3 pt | +0,6 pt |
| Momentum 12 mois | 46 % | 43 % | 0,98 | 0,94 | +0,1 pt | +0,4 pt |
| Indicateur avancé (OCDE) — variation 3 mois | 45 % | 42 % | 1,04 | 0,88 | −1,0 pt | −0,6 pt |
| Croissance du PIB — variation 3 mois | 40 % | 35 % | 0,79 | 0,74 | −2,0 pt | −1,6 pt |
| Inflation — variation 3 mois | 44 % | 39 % | 1,00 | 0,99 | −2,4 pt | −2,0 pt |
| Valorisation relative — variation 6 mois | 45 % | 40 % | 1,01 | 0,99 | −2,7 pt | −2,3 pt |
| Inflation — variation 6 mois | 44 % | 40 % | 0,93 | 0,86 | −3,6 pt | −3,2 pt |
| Inflation | 46 % | 41 % | 0,87 | 0,90 | −4,7 pt | −4,3 pt |
| Note globale sans règle de prudence | 39 % | 37 % | 0,99 | 0,86 | −5,3 pt | −5,0 pt |
| Croissance du PIB — variation 6 mois | 39 % | 37 % | 0,82 | 0,78 | −5,3 pt | −5,0 pt |
| Devise sur 3 mois — variation 3 mois | 44 % | 41 % | 0,84 | 0,83 | −6,3 pt | −6,0 pt |
| Indicateur avancé (OCDE) — variation 6 mois | 43 % | 38 % | 0,96 | 0,83 | −6,4 pt | −6,1 pt |
| Devise sur 3 mois — variation 6 mois | 43 % | 41 % | 0,88 | 0,86 | −6,9 pt | −6,6 pt |
| Valorisation relative — variation 3 mois | 44 % | 42 % | 1,01 | 0,99 | −7,3 pt | −6,9 pt |
| Croissance du PIB | 40 % | 36 % | 0,89 | 0,86 | −7,7 pt | −7,3 pt |
| Devise sur 3 mois | 43 % | 38 % | 0,79 | 0,78 | −9,2 pt | −8,8 pt |
| Indicateur avancé (OCDE) | 34 % | 33 % | 0,80 | 0,54 | −10,6 pt | −10,2 pt |

Gain / perte : gain moyen des actifs retenus qui battent l'indice ÷ perte moyenne de ceux qui font moins bien (au-dessus de 1, les gagnants gagnent plus que les perdants ne perdent).

### Combinaisons de signaux

Règle : actif retenu s'il est dans les meilleurs 30 % sur chaque signal combiné. Candidats (2) : Indicateur avancé (OCDE) — variation 3 mois, Momentum 12 mois. 1 paires et triplets essayés, classés sur l'apprentissage seulement ; seuil de Bonferroni pour 1 essais : t ≥ 1,64 (0 combinaison(s) le franchissent sur l'apprentissage). Les 0 meilleures sont jugées hors échantillon, avec une correction de Holm (seuil 0,05).

Aucune combinaison testable (pas assez de candidats ou d'actifs retenus).

Note globale actuelle, par horizon :

| Horizon | IC moyen | t | Meilleurs | Pires | Indice | Réussite meilleurs | Réussite pires |
|---|---|---|---|---|---|---|---|
| 1 mois | −0,016 | −1,2 | +0,49 % | +0,73 % | +0,88 % | 43 % | 53 % |
| 3 mois | −0,034 | −1,6 | +1,48 % | +2,29 % | +2,69 % | 40 % | 54 % |
| 6 mois | −0,056 | −2,1 | +2,73 % | +4,60 % | +5,50 % | 37 % | 56 % |
| 12 mois | −0,055 | −1,4 | +5,99 % | +9,30 % | +11,40 % | 30 % | 62 % |

## Chef d'orchestre (rejoué sur les pays)

Familles reconstituées : fondamentaux, valorisation, tendance, cycle ; les familles sans historique (flux, risque, géopolitique, dynamique des résultats) sont retirées et les poids renormalisés. Régime de marché (VIX) → palier Calme ou Tension pour les multiplicateurs de poids.

Horizon de référence : 6 mois · indice : ACWI · séparation apprentissage / vérification : 2018-06-30 · période 2009-12 → 2026-12, 30 actifs.

| Signal | Verdict | IC apprentissage | IC hors échantillon | Meilleurs − pires (6 m) | Meilleurs − indice (6 m) | Écart après frais, hors échantillon (/an) | Réussite des meilleurs | IC calme / tension | Années positives | Mois |
|---|---|---|---|---|---|---|---|---|---|---|
| Famille Tendance | **Alléger** | +0,002 | +0,059 (t = 1,4) | +0,34 % | −1,69 % | +0,9 % | 43 % | +0,031 / +0,025 | 53 % | 198 |
| Famille Valorisation | **Alléger** | −0,006 | +0,042 (t = 0,8) | +0,55 % | −1,43 % | +4,4 % | 40 % | +0,021 / +0,003 | 53 % | 197 |
| Famille Cycle | **Supprimer** | −0,049 | −0,054 (t = −1,1) | −0,92 % | −2,60 % | −5,4 % | 35 % | −0,038 / −0,103 | 29 % | 195 |
| Famille Fondamentaux | **Supprimer** | −0,107 | −0,139 (t = −3,7) | −4,08 % | −4,30 % | −7,2 % | 34 % | −0,137 / −0,067 | 28 % | 199 |
| Score du chef d'orchestre | **Supprimer** | −0,073 | −0,033 (t = −0,8) | −1,80 % | −3,04 % | −0,1 % | 37 % | −0,055 / −0,049 | 35 % | 198 |
| Familles équipondérées | **Supprimer** | −0,065 | −0,016 (t = −0,4) | −1,17 % | −2,71 % | +0,2 % | 38 % | −0,041 / −0,044 | 33 % | 199 |
| Score recalibré | **Supprimer** | −0,073 | −0,028 (t = −0,7) | −1,45 % | −2,76 % | +1,1 % | 38 % | −0,049 / −0,062 | 39 % | 199 |

Raisons des verdicts :
- Famille Tendance — Alléger : signal faible ou instable : peu significatif hors échantillon (t = 1,4).
- Famille Valorisation — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,006), peu significatif hors échantillon (t = 0,8).
- Famille Cycle — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,052 sur tout l'historique, −0,054 hors échantillon.
- Famille Fondamentaux — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,123 sur tout l'historique, −0,139 hors échantillon.
- Score du chef d'orchestre — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,053 sur tout l'historique, −0,033 hors échantillon.
- Familles équipondérées — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,042 sur tout l'historique, −0,016 hors échantillon.
- Score recalibré — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,051 sur tout l'historique, −0,028 hors échantillon.

### Cible et comparaison au « momentum seul »

Référence « momentum seul » (meilleurs 20 % sur 12 mois hors dernier mois, rééquilibrage mensuel, frais compris) hors échantillon : +10,7 %/an, soit −0,4 pt/an face à l'indice (+11,0 %/an) ; ses actifs retenus battent l'indice 45 % du temps à 3 mois, 43 % à 6 mois (gain / perte 0,80).

| Signal | Battent l'indice à 3 m | à 6 m | Gain / perte à 3 m | à 6 m | Panier − indice (/an, hors éch.) | Panier − momentum seul (/an, hors éch.) |
|---|---|---|---|---|---|---|
| **Score du chef d'orchestre** | 42 % | 37 % | 0,88 | 0,84 | −5,3 pt | −4,9 pt |
| **Score recalibré** | 42 % | 38 % | 0,92 | 0,86 | −4,3 pt | −3,9 pt |
| Famille Valorisation | 44 % | 40 % | 1,07 | 1,07 | +0,3 pt | +0,6 pt |
| Famille Tendance | 46 % | 43 % | 0,98 | 0,94 | +0,1 pt | +0,4 pt |
| Familles équipondérées | 42 % | 38 % | 0,93 | 0,87 | −5,3 pt | −5,0 pt |
| Famille Fondamentaux | 40 % | 34 % | 0,80 | 0,73 | −7,0 pt | −6,7 pt |
| Famille Cycle | 40 % | 35 % | 1,00 | 0,99 | −9,6 pt | −9,3 pt |

Gain / perte : gain moyen des actifs retenus qui battent l'indice ÷ perte moyenne de ceux qui font moins bien (au-dessus de 1, les gagnants gagnent plus que les perdants ne perdent).

### Règles testées

- **Seuils des verdicts** (6 mois) : Renforcer fortement −3,54 pt (414 cas, réussite 35 %) ; Renforcer −1,93 pt (1783 cas, réussite 41 %) ; Neutre −1,85 pt (2706 cas, réussite 44 %) ; Alléger +0,34 pt (657 cas, réussite 54 %) ; Éviter −0,40 pt (183 cas, réussite 52 %). Verdicts **non ordonnés** : les seuils ne séparent pas nettement les pays.
- **Conviction** (verdicts positifs) : forte : réussite 37 %, −2,54 pt (570 cas) ; moyenne : réussite 41 %, −1,95 pt (1255 cas) ; faible : réussite 41 %, −2,72 pt (372 cas).
- **Groupes concordants** (seuil actuel : 3 pour « forte », 2 pour « moyenne ») : 1 groupe(s) 42 % (266) ; 2 groupe(s) 41 % (1178) ; 3 groupe(s) 40 % (631) ; 4 groupe(s) 30 % (122).
- **Suivi de tendance** : tendances fortes saines −1,76 pt (800 cas), tendances fortes en excès −2,66 pt (527 cas), autres pays −1,57 pt (4416 cas). Les tendances fortes saines **n'ont pas mieux fini** que les autres pays sur cet horizon.
- **Concentration du trader, ancienne méthode** (cœur pays, plafond 15 % par ligne, règle d'alors : 12 lignes au plus ; hors échantillon) : 4 lignes +2,8 %/an, Sharpe 0,07, perte max −24 % ; 6 lignes +5,7 %/an, Sharpe 0,24, perte max −24 % ; 8 lignes +6,5 %/an, Sharpe 0,28, perte max −25 % ; 12 lignes +8,0 %/an, Sharpe 0,38, perte max −24 % ; 15 lignes +8,2 %/an, Sharpe 0,39, perte max −24 % ; toutes lignes +8,2 %/an, Sharpe 0,39, perte max −24 % ; pays équipondérés +7,9 %/an ; indice +11,0 %/an.

## Entreprises américaines

**Biais du survivant mesuré** : l'univers actuel, équipondéré et rejoué dans le passé, fait +5,5 pt/an par rapport à l'indice ; en ne gardant à chaque date que les sociétés valant déjà au moins 2 Md$ à cette date (univers testé, 152 sociétés en moyenne), +0,9 pt/an. Plus cet écart est grand, plus les signaux de qualité et de solidité sont faussés (les sociétés faibles d'hier encore cotées aujourd'hui sont surtout celles qui ont réussi).

Horizon de référence : 12 mois · indice : SPY · séparation apprentissage / vérification : 2018-07-31 · période 2009-12 → 2026-12, 279 actifs.

| Signal | Verdict | IC apprentissage | IC hors échantillon | Meilleurs − pires (12 m) | Meilleurs − indice (12 m) | Écart après frais, hors échantillon (/an) | Réussite des meilleurs | IC calme / tension | Années positives | Mois |
|---|---|---|---|---|---|---|---|---|---|---|
| Marge brute — variation annuelle | **Garder** | +0,036 | +0,058 (t = 2,5) | +4,99 % | +4,57 % | +4,2 % | 48 % | +0,050 / +0,035 | 69 % | 191 |
| Marge opérationnelle — variation annuelle | **Garder** | +0,014 | +0,061 (t = 2,3) | +2,27 % | +4,11 % | +1,5 % | 48 % | +0,049 / −0,014 | 69 % | 191 |
| Z-score d'Altman | **Alléger** | −0,082 | +0,003 (t = 0,1) | −4,70 % | −1,89 % | −6,1 % | 41 % | −0,024 / −0,112 | 44 % | 191 |
| Capex / amortissements | **Alléger** | −0,024 | +0,041 (t = 1,4) | +0,26 % | +1,05 % | +1,6 % | 45 % | −0,001 / +0,032 | 50 % | 191 |
| Conversion du bénéfice en cash | **Alléger** | +0,058 | −0,025 (t = −1,6) | −2,20 % | +0,18 % | −7,8 % | 47 % | +0,031 / −0,025 | 56 % | 191 |
| Couverture des intérêts | **Alléger** | −0,167 | +0,007 (t = 0,2) | −15,14 % | −4,46 % | −8,4 % | 40 % | −0,092 / −0,062 | 19 % | 191 |
| Croissance du bénéfice | **Alléger** | −0,033 | +0,013 (t = 0,6) | −1,73 % | +1,15 % | +1,9 % | 45 % | +0,002 / −0,060 | 44 % | 191 |
| Current ratio | **Alléger** | −0,067 | +0,016 (t = 0,4) | +1,52 % | +1,71 % | +2,9 % | 45 % | −0,040 / +0,017 | 38 % | 191 |
| Dette nette / EBITDA | **Alléger** | −0,059 | +0,051 (t = 1,7) | −0,28 % | +3,23 % | +2,1 % | 48 % | −0,017 / +0,027 | 50 % | 191 |
| VE/EBITDA relatif au secteur | **Alléger** | −0,079 | +0,053 (t = 1,2) | −0,65 % | −0,04 % | +3,4 % | 44 % | −0,025 / +0,027 | 44 % | 184 |
| Évolution du nombre d'actions | **Alléger** | +0,062 | +0,023 (t = 0,9) | +0,25 % | +0,57 % | −3,2 % | 45 % | +0,040 / +0,055 | 67 % | 179 |
| Rendement du FCF | **Alléger** | −0,003 | +0,004 (t = 0,1) | −3,75 % | +0,46 % | −6,0 % | 46 % | −0,012 / +0,046 | 50 % | 191 |
| F-score de Piotroski | **Alléger** | +0,025 | +0,018 (t = 0,7) | +0,13 % | +0,76 % | −1,1 % | 47 % | +0,021 / +0,024 | 69 % | 191 |
| Goodwill / actif | **Alléger** | −0,024 | +0,069 (t = 4,7) | +3,80 % | +3,14 % | +6,1 % | 47 % | +0,006 / +0,069 | 50 % | 191 |
| Intensité en R&D | **Alléger** | +0,056 | +0,005 (t = 0,1) | +11,90 % | +13,83 % | +6,7 % | 57 % | +0,058 / −0,068 | 50 % | 190 |
| Marge opérationnelle | **Alléger** | −0,036 | +0,001 (t = 0,0) | −8,34 % | −1,67 % | −5,4 % | 46 % | −0,008 / −0,059 | 44 % | 191 |
| Momentum 12 mois | **Alléger** | +0,060 | +0,006 (t = 0,2) | +3,30 % | +2,74 % | −1,2 % | 47 % | +0,060 / −0,061 | 56 % | 191 |
| PER relatif au secteur | **Alléger** | −0,067 | +0,009 (t = 0,3) | −3,42 % | −0,99 % | −1,3 % | 44 % | −0,042 / +0,008 | 38 % | 191 |
| Régularité | **Alléger** | +0,064 | −0,016 (t = −0,4) | −1,36 % | +0,14 % | −5,6 % | 47 % | +0,033 / −0,012 | 67 % | 179 |
| Rendement pour l'actionnaire | **Alléger** | +0,014 | +0,068 (t = 1,5) | +0,73 % | +1,24 % | +0,7 % | 47 % | +0,028 / +0,078 | 62 % | 191 |
| ROIC | **Alléger** | −0,089 | +0,051 (t = 1,8) | −6,04 % | −0,69 % | −1,1 % | 46 % | −0,033 / +0,009 | 44 % | 191 |
| ROIC − coût du capital | **Alléger** | −0,085 | +0,054 (t = 2,0) | −4,93 % | −0,42 % | −1,1 % | 46 % | −0,029 / +0,013 | 44 % | 191 |
| Croissance du CA — accélération | **Alléger** | +0,009 | +0,030 (t = 1,5) | +1,44 % | +2,34 % | +7,0 % | 46 % | +0,037 / −0,051 | 56 % | 191 |
| Bénéfices normalisés | **Supprimer** | −0,019 | −0,018 (t = −0,9) | −4,67 % | −0,62 % | −5,1 % | 47 % | −0,016 / −0,029 | 44 % | 191 |
| Croissance du CA | **Supprimer** | −0,016 | −0,002 (t = −0,1) | +0,11 % | +0,79 % | +3,5 % | 46 % | +0,012 / −0,094 | 38 % | 191 |
| Cycle de conversion du cash | **Supprimer** | +0,022 | −0,008 (t = −0,3) | +3,49 % | +4,09 % | −3,8 % | 47 % | +0,005 / +0,019 | 44 % | 191 |
| Marge brute | **Supprimer** | +0,027 | −0,047 (t = −1,3) | −1,58 % | +1,76 % | −3,3 % | 46 % | +0,013 / −0,083 | 50 % | 191 |
| M-score de Beneish | **Supprimer** | +0,051 | −0,054 (t = −4,4) | +0,21 % | +4,26 % | −6,8 % | 47 % | +0,001 / +0,005 | 25 % | 191 |
| Intensité en R&D — variation annuelle | **Supprimer** | +0,006 | −0,033 (t = −1,0) | −3,75 % | +3,52 % | −8,8 % | 46 % | −0,030 / +0,058 | 50 % | 191 |
| Note globale actuelle | **Alléger** | −0,042 | +0,021 (t = 0,9) | −5,17 % | −0,79 % | −4,6 % | 44 % | −0,007 / −0,036 | 44 % | 191 |
| Note globale sans règle de prudence | **Alléger** | −0,042 | +0,021 (t = 1,0) | −5,31 % | −0,92 % | −4,5 % | 44 % | −0,006 / −0,036 | 44 % | 191 |
| Note recalibrée | **Alléger** | −0,006 | +0,017 (t = 0,7) | −4,01 % | +0,03 % | −4,2 % | 46 % | +0,018 / −0,046 | 56 % | 191 |

Raisons des verdicts :
- Marge brute — variation annuelle — Garder : prédictif dans les deux moitiés (IC +0,036 puis +0,058 hors échantillon, t = 2,5), écart meilleurs − pires de +4,2 %/an après frais hors échantillon.
- Marge opérationnelle — variation annuelle — Garder : prédictif dans les deux moitiés (IC +0,014 puis +0,061 hors échantillon, t = 2,3), écart meilleurs − pires de +1,5 %/an après frais hors échantillon.
- Z-score d'Altman — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,082), IC hors échantillon faible (+0,003), écart effacé par les frais (−6,1 %/an).
- Capex / amortissements — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,024), peu significatif hors échantillon (t = 1,4).
- Conversion du bénéfice en cash — Alléger : signal faible ou instable : IC hors échantillon faible (−0,025), écart effacé par les frais (−7,8 %/an).
- Couverture des intérêts — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,167), IC hors échantillon faible (+0,007), écart effacé par les frais (−8,4 %/an).
- Croissance du bénéfice — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,033), IC hors échantillon faible (+0,013).
- Current ratio — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,067), IC hors échantillon faible (+0,016).
- Dette nette / EBITDA — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,059).
- VE/EBITDA relatif au secteur — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,079), peu significatif hors échantillon (t = 1,2).
- Évolution du nombre d'actions — Alléger : signal faible ou instable : IC hors échantillon faible (+0,023), écart effacé par les frais (−3,2 %/an).
- Rendement du FCF — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,003), IC hors échantillon faible (+0,004), écart effacé par les frais (−6,0 %/an).
- F-score de Piotroski — Alléger : signal faible ou instable : IC hors échantillon faible (+0,018), écart effacé par les frais (−1,1 %/an).
- Goodwill / actif — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,024).
- Intensité en R&D — Alléger : signal faible ou instable : IC hors échantillon faible (+0,005).
- Marge opérationnelle — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,036), IC hors échantillon faible (+0,001), écart effacé par les frais (−5,4 %/an).
- Momentum 12 mois — Alléger : signal faible ou instable : IC hors échantillon faible (+0,006), écart effacé par les frais (−1,2 %/an).
- PER relatif au secteur — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,067), IC hors échantillon faible (+0,009), écart effacé par les frais (−1,3 %/an).
- Régularité — Alléger : signal faible ou instable : IC hors échantillon faible (−0,016), écart effacé par les frais (−5,6 %/an).
- Rendement pour l'actionnaire — Alléger : signal faible ou instable : peu significatif hors échantillon (t = 1,5).
- ROIC — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,089), écart effacé par les frais (−1,1 %/an).
- ROIC − coût du capital — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,085), écart effacé par les frais (−1,1 %/an).
- Croissance du CA — accélération — Alléger : signal faible ou instable : résultats mitigés.
- Bénéfices normalisés — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,018 sur tout l'historique, −0,018 hors échantillon.
- Croissance du CA — Supprimer : aucun pouvoir prédictif : IC −0,010 sur tout l'historique, −0,002 hors échantillon.
- Cycle de conversion du cash — Supprimer : aucun pouvoir prédictif : IC +0,008 sur tout l'historique, −0,008 hors échantillon.
- Marge brute — Supprimer : aucun pouvoir prédictif : IC −0,007 sur tout l'historique, −0,047 hors échantillon.
- M-score de Beneish — Supprimer : aucun pouvoir prédictif : IC +0,002 sur tout l'historique, −0,054 hors échantillon.
- Intensité en R&D — variation annuelle — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,012 sur tout l'historique, −0,033 hors échantillon.
- Note globale actuelle — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,042), IC hors échantillon faible (+0,021), écart effacé par les frais (−4,6 %/an).
- Note globale sans règle de prudence — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,042), IC hors échantillon faible (+0,021), écart effacé par les frais (−4,5 %/an).
- Note recalibrée — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,006), IC hors échantillon faible (+0,017), écart effacé par les frais (−4,2 %/an).

### Cible et comparaison au « momentum seul »

Référence « momentum seul » (meilleurs 20 % sur 12 mois hors dernier mois, rééquilibrage mensuel, frais compris) hors échantillon : +11,3 %/an, soit −2,3 pt/an face à l'indice (+13,6 %/an) ; ses actifs retenus battent l'indice 47 % du temps à 3 mois, 46 % à 6 mois (gain / perte 1,25).

| Signal | Battent l'indice à 3 m | à 6 m | Gain / perte à 3 m | à 6 m | Panier − indice (/an, hors éch.) | Panier − momentum seul (/an, hors éch.) |
|---|---|---|---|---|---|---|
| **Note globale actuelle** | 49 % | 46 % | 1,03 | 1,08 | −1,7 pt | +0,6 pt |
| **Note recalibrée** | 49 % | 48 % | 1,03 | 1,07 | +0,1 pt | +2,5 pt |
| Intensité en R&D | 51 % | 54 % | 1,45 | 1,55 | +14,4 pt | +16,7 pt |
| Croissance du CA — accélération | 49 % | 47 % | 1,17 | 1,36 | +5,1 pt | +7,5 pt |
| Marge brute — variation annuelle | 49 % | 48 % | 1,19 | 1,38 | +3,6 pt | +5,9 pt |
| Marge opérationnelle — variation annuelle | 49 % | 47 % | 1,14 | 1,28 | +2,9 pt | +5,3 pt |
| Goodwill / actif | 49 % | 47 % | 1,14 | 1,26 | +2,4 pt | +4,7 pt |
| Dette nette / EBITDA | 50 % | 49 % | 1,12 | 1,20 | +1,8 pt | +4,2 pt |
| Croissance du bénéfice | 48 % | 46 % | 1,09 | 1,19 | +1,1 pt | +3,5 pt |
| ROIC − coût du capital | 48 % | 46 % | 1,06 | 1,16 | +0,9 pt | +3,3 pt |
| Marge brute | 49 % | 48 % | 1,17 | 1,25 | +0,9 pt | +3,3 pt |
| ROIC | 48 % | 46 % | 1,06 | 1,15 | +0,8 pt | +3,2 pt |
| Current ratio | 48 % | 46 % | 1,15 | 1,31 | +0,8 pt | +3,1 pt |
| M-score de Beneish | 50 % | 48 % | 1,15 | 1,28 | +0,7 pt | +3,0 pt |
| Capex / amortissements | 48 % | 48 % | 1,13 | 1,18 | +0,5 pt | +2,8 pt |
| Cycle de conversion du cash | 48 % | 47 % | 1,20 | 1,37 | +0,4 pt | +2,8 pt |
| Croissance du CA | 48 % | 46 % | 1,12 | 1,22 | −0,0 pt | +2,3 pt |
| VE/EBITDA relatif au secteur | 48 % | 45 % | 1,11 | 1,20 | −0,1 pt | +2,3 pt |
| Momentum 12 mois | 48 % | 47 % | 1,17 | 1,31 | −0,2 pt | +2,1 pt |
| Bénéfices normalisés | 49 % | 48 % | 0,99 | 1,04 | −0,3 pt | +2,1 pt |
| F-score de Piotroski | 50 % | 48 % | 1,02 | 1,09 | −0,3 pt | +2,0 pt |
| Rendement pour l'actionnaire | 50 % | 49 % | 1,06 | 1,12 | −0,6 pt | +1,7 pt |
| Intensité en R&D — variation annuelle | 47 % | 46 % | 1,19 | 1,26 | −0,8 pt | +1,5 pt |
| Évolution du nombre d'actions | 49 % | 47 % | 1,05 | 1,13 | −1,1 pt | +1,2 pt |
| Note globale sans règle de prudence | 48 % | 46 % | 1,03 | 1,09 | −1,6 pt | +0,7 pt |
| Rendement du FCF | 48 % | 46 % | 1,07 | 1,12 | −1,9 pt | +0,5 pt |
| Marge opérationnelle | 49 % | 47 % | 0,95 | 0,97 | −2,7 pt | −0,4 pt |
| Conversion du bénéfice en cash | 49 % | 48 % | 1,02 | 1,09 | −3,1 pt | −0,8 pt |
| Z-score d'Altman | 46 % | 44 % | 1,04 | 1,18 | −3,1 pt | −0,8 pt |
| PER relatif au secteur | 46 % | 45 % | 1,05 | 1,08 | −3,5 pt | −1,2 pt |
| Régularité | 49 % | 48 % | 1,00 | 1,02 | −3,8 pt | −1,4 pt |
| Couverture des intérêts | 46 % | 43 % | 0,99 | 1,07 | −4,7 pt | −2,4 pt |

Gain / perte : gain moyen des actifs retenus qui battent l'indice ÷ perte moyenne de ceux qui font moins bien (au-dessus de 1, les gagnants gagnent plus que les perdants ne perdent).

### Combinaisons de signaux

Règle : actif retenu s'il est dans les meilleurs 30 % sur chaque signal combiné. Candidats (8) : Régularité, Évolution du nombre d'actions, Momentum 12 mois, Conversion du bénéfice en cash, Intensité en R&D, Marge brute — variation annuelle, F-score de Piotroski, Marge opérationnelle — variation annuelle. 84 paires et triplets essayés, classés sur l'apprentissage seulement ; seuil de Bonferroni pour 84 essais : t ≥ 3,24 (0 combinaison(s) le franchissent sur l'apprentissage). Les 5 meilleures sont jugées hors échantillon, avec une correction de Holm (seuil 0,05).

| Combinaison | Verdict | t apprentissage | Panier − indice (/an, hors éch.) | Panier − momentum seul | p corrigée | Battent l'indice 3 m / 6 m | Gain / perte 3 m / 6 m | Actifs retenus |
|---|---|---|---|---|---|---|---|---|
| Régularité + Conversion du bénéfice en cash + Marge opérationnelle — variation annuelle | **Non confirmée** | 2,1 | −3,9 pt | −1,6 pt | 1,000 | 45 % / 46 % | 1,12 / 1,27 | 2,6 (85 % des mois) |
| Momentum 12 mois + Intensité en R&D | **Prometteuse (non significative)** | 2,1 | +2,0 pt | +4,3 pt | 1,000 | 45 % / 45 % | 1,39 / 1,60 | 4,9 (96 % des mois) |
| Évolution du nombre d'actions + Conversion du bénéfice en cash + Marge opérationnelle — variation annuelle | **Non confirmée** | 2,0 | −1,3 pt | +1,1 pt | 1,000 | 50 % / 48 % | 1,23 / 1,64 | 3,4 (85 % des mois) |
| Régularité + Conversion du bénéfice en cash | **Prometteuse (non significative)** | 1,8 | +0,2 pt | +2,5 pt | 1,000 | 46 % / 43 % | 1,11 / 1,23 | 13,0 (94 % des mois) |
| Conversion du bénéfice en cash + Marge brute — variation annuelle + F-score de Piotroski | **Prometteuse (non significative)** | 1,6 | +0,6 pt | +2,9 pt | 1,000 | 46 % / 46 % | 1,22 / 1,42 | 4,3 (99 % des mois) |

Note globale actuelle, par horizon :

| Horizon | IC moyen | t | Meilleurs | Pires | Indice | Réussite meilleurs | Réussite pires |
|---|---|---|---|---|---|---|---|
| 1 mois | −0,002 | −0,3 | +1,16 % | +1,50 % | +1,18 % | 49 % | 51 % |
| 3 mois | −0,006 | −0,6 | +3,42 % | +4,58 % | +3,48 % | 49 % | 51 % |
| 6 mois | −0,010 | −0,7 | +6,94 % | +9,42 % | +7,26 % | 46 % | 52 % |
| 12 mois | −0,013 | −0,6 | +14,15 % | +19,32 % | +14,94 % | 44 % | 54 % |

### Nouveaux signaux d'achat (poids 0, écran « Signaux d'achat forts »)

Poids de 0 : mesurés à part, hors combinaisons candidates, entretien des combinaisons et recalibrage (méthode du chef d'orchestre et du trader gelée jusqu'à fin février 2027).

Calendrier des résultats (Yahoo Finance) : historique lu pour 279 sociétés sur 279.

| Signal | Verdict | IC apprentissage | IC hors échantillon | Meilleurs − pires (12 m) | Meilleurs − indice (12 m) | Écart après frais, hors échantillon (/an) | Réussite des meilleurs | IC calme / tension | Années positives | Mois |
|---|---|---|---|---|---|---|---|---|---|---|
| Proximité du plus haut sur 52 semaines | **Alléger** | +0,034 | −0,013 (t = −0,3) | −3,18 % | −0,80 % | −6,1 % | 44 % | +0,048 / −0,124 | 62 % | 191 |
| Surprise sur les résultats (dernière, moins de 60 jours) | **Alléger** | +0,001 | +0,012 (t = 0,7) | +1,74 % | +2,54 % | −2,9 % | 47 % | +0,012 / −0,017 | 56 % | 191 |

- Proximité du plus haut sur 52 semaines — Alléger : signal faible ou instable : IC hors échantillon faible (−0,013), écart effacé par les frais (−6,1 %/an).
- Surprise sur les résultats (dernière, moins de 60 jours) — Alléger : signal faible ou instable : IC hors échantillon faible (+0,012), écart effacé par les frais (−2,9 %/an).

Règles testées : règles de l'écran « Signaux d'achat forts » (seuils de l'agent entreprises), seules et combinées au momentum 12-1 (meilleurs 30 %) ; panier équipondéré, mensuel, frais compris ; correction de Holm sur les essais.

| Règle | Verdict | Actifs retenus (moyenne) | Écart à l'indice hors échantillon (/an) | Écart au momentum seul (/an) | p corrigée (Holm) |
|---|---|---|---|---|---|
| Plus haut sur 52 semaines (> 90 %) | **Non confirmée** | 77,4 | −2,4 % | −0,1 % | 1,000 |
| Surprise > +5 % (moins de 60 jours) | **Non confirmée** | 48,6 | −2,1 % | +0,2 % | 1,000 |
| Plus haut sur 52 semaines (> 90 %) + Momentum 12-1 (meilleurs 30 %) | **Non confirmée** | 32,5 | −3,6 % | −1,2 % | 1,000 |
| Surprise > +5 % (moins de 60 jours) + Momentum 12-1 (meilleurs 30 %) | **Non confirmée** | 18,0 | −3,6 % | −1,2 % | 1,000 |
| Surprise > +5 % (moins de 60 jours) + Plus haut sur 52 semaines (> 90 %) + Momentum 12-1 (meilleurs 30 %) | **Non confirmée** | 12,3 | −7,1 % | −4,8 % | 1,000 |

Vente à découvert : non testable (historique gratuit du flottant indisponible), filtre d'exclusion seulement.

#### Valorisation historique (filtre de valorisation de l'écran, poids 0)

Méthode : moyenne des 60 mois précédents (36 au minimum) des PER et VE/EBITDA de fin de mois, connus à la date ; panier équipondéré, mensuel, frais compris ; correction de Holm sur les essais. Sociétés disposant d'un écart historique au moins un mois : 69 %.

| Signal | Verdict | IC apprentissage | IC hors échantillon | Meilleurs − pires (12 m) | Meilleurs − indice (12 m) | Écart après frais, hors échantillon (/an) | Réussite des meilleurs | IC calme / tension | Années positives | Mois |
|---|---|---|---|---|---|---|---|---|---|---|
| Valorisation historique (décote du PER et du VE/EBITDA sur leur moyenne de 5 ans) | **Alléger** | −0,082 | +0,030 (t = 0,8) | −0,36 % | −0,14 % | +1,6 % | 45 % | −0,049 / +0,118 | 46 % | 155 |

- Valorisation historique (décote du PER et du VE/EBITDA sur leur moyenne de 5 ans) — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,082), IC hors échantillon faible (+0,030).

| Règle | Verdict | Actifs retenus (moyenne) | Écart à l'indice hors échantillon (/an) | Écart au momentum seul (/an) | p corrigée (Holm) |
|---|---|---|---|---|---|
| PER et VE/EBITDA sous leur moyenne de 5 ans | **Non confirmée** | 61,0 | −0,2 % | +2,1 % | 1,000 |
| Valorisation attractive (sous le secteur et sous la moyenne de 5 ans) | **Non confirmée** | n. d. | +0,0 % | +2,3 % | 1,000 |
| PER et VE/EBITDA sous leur moyenne de 5 ans + Momentum 12-1 (meilleurs 30 %) | **Non confirmée** | 9,6 | −0,8 % | +1,5 % | 1,000 |
| Valorisation attractive (sous le secteur et sous la moyenne de 5 ans) + Momentum 12-1 (meilleurs 30 %) | **Non confirmée** | n. d. | +0,0 % | +2,3 % | 1,000 |
| Hors valorisation excessive (pas à la fois > 30 % au-dessus du secteur et de la moyenne de 5 ans) + Momentum 12-1 (meilleurs 30 %) | **Non confirmée** | 44,5 | −1,7 % | +0,7 % | 1,000 |

« Hors valorisation excessive + momentum » se lit face au « momentum seul » (référence) : le filtre de l'écran apporte-t-il quelque chose au momentum ?

### Règles de l'ancienne méthode du trader (satellites, retirées en novembre 2026)

- **Stops et prise de bénéfices** (10 meilleures sociétés chaque mois, gardées 12 mois ; 880 positions hors échantillon) : avec les règles +3,75 % en moyenne (pire −37 %, réussite 50 %), sans +15,78 % (pire −68 %, réussite 64 %). Les stops **coûtent** du rendement moyen ; ils réduisent la dispersion (écart-type 26 % contre 41 %) — arbitrage à juger.
- Sorties : échéance 328, stop 726, stop suiveur 583, prise de bénéfices puis échéance 273.

## Matières premières

Horizon de référence : 3 mois · indice : moyenne équipondérée de l'univers · séparation apprentissage / vérification : 2018-06-30 · période 2009-12 → 2026-12, 17 actifs.

| Signal | Verdict | IC apprentissage | IC hors échantillon | Meilleurs − pires (3 m) | Meilleurs − indice (3 m) | Écart après frais, hors échantillon (/an) | Réussite des meilleurs | IC calme / tension | Années positives | Mois |
|---|---|---|---|---|---|---|---|---|---|---|
| Niveau historique | **Garder** | +0,127 | +0,151 (t = 2,9) | +6,00 % | +3,22 % | +28,7 % | 56 % | +0,105 / +0,296 | 77 % | 153 |
| Positionnement CFTC | **Alléger** | +0,102 | −0,024 (t = −0,5) | +1,43 % | −0,09 % | −0,8 % | 46 % | +0,022 / +0,113 | 56 % | 202 |
| Positionnement CFTC — variation 6 mois | **Alléger** | −0,075 | +0,003 (t = 0,1) | −0,93 % | −0,85 % | −12,9 % | 46 % | −0,019 / −0,102 | 47 % | 196 |
| Structure de la courbe (portage) | **Supprimer** | +0,011 | −0,004 (t = −0,1) | −0,75 % | −1,64 % | −19,3 % | 44 % | +0,011 / −0,035 | 50 % | 178 |
| Tendance | **Supprimer** | −0,082 | −0,044 (t = −0,8) | −3,10 % | −0,52 % | −8,2 % | 44 % | −0,038 / −0,164 | 33 % | 202 |
| Positionnement CFTC — variation 3 mois | **Supprimer** | −0,112 | −0,029 (t = −0,8) | −2,02 % | −1,66 % | −10,7 % | 41 % | −0,061 / −0,109 | 35 % | 199 |
| Stocks EIA | **Données insuffisantes** | n. d. | n. d. (t = n. d.) | n. d. | n. d. | n. d. | n. d. | n. d. / n. d. | n. d. | 0 |
| Stocks EIA — variation 3 mois | **Données insuffisantes** | n. d. | n. d. (t = n. d.) | n. d. | n. d. | n. d. | n. d. | n. d. / n. d. | n. d. | 0 |
| Stocks EIA — variation 6 mois | **Données insuffisantes** | n. d. | n. d. (t = n. d.) | n. d. | n. d. | n. d. | n. d. | n. d. / n. d. | n. d. | 0 |
| Note globale actuelle | **Alléger** | +0,042 | +0,005 (t = 0,1) | +0,74 % | +1,50 % | +11,8 % | 47 % | +0,009 / +0,080 | 44 % | 202 |
| Note recalibrée | **Alléger** | +0,064 | +0,050 (t = 1,1) | +2,17 % | +2,38 % | +15,2 % | 52 % | +0,027 / +0,173 | 61 % | 202 |

Raisons des verdicts :
- Niveau historique — Garder : prédictif dans les deux moitiés (IC +0,127 puis +0,151 hors échantillon, t = 2,9), écart meilleurs − pires de +28,7 %/an après frais hors échantillon.
- Positionnement CFTC — Alléger : signal faible ou instable : IC hors échantillon faible (−0,024), écart effacé par les frais (−0,8 %/an).
- Positionnement CFTC — variation 6 mois — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,075), IC hors échantillon faible (+0,003), écart effacé par les frais (−12,9 %/an).
- Structure de la courbe (portage) — Supprimer : aucun pouvoir prédictif : IC +0,003 sur tout l'historique, −0,004 hors échantillon.
- Tendance — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,064 sur tout l'historique, −0,044 hors échantillon.
- Positionnement CFTC — variation 3 mois — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,071 sur tout l'historique, −0,029 hors échantillon.
- Stocks EIA — Données insuffisantes : 0 mois mesurés dont 0 hors échantillon, 3 actifs en moyenne : pas de conclusion (minimum 48 mois, 24 hors échantillon, 8 actifs).
- Stocks EIA — variation 3 mois — Données insuffisantes : 0 mois mesurés dont 0 hors échantillon, 3 actifs en moyenne : pas de conclusion (minimum 48 mois, 24 hors échantillon, 8 actifs).
- Stocks EIA — variation 6 mois — Données insuffisantes : 0 mois mesurés dont 0 hors échantillon, 3 actifs en moyenne : pas de conclusion (minimum 48 mois, 24 hors échantillon, 8 actifs).
- Note globale actuelle — Alléger : signal faible ou instable : IC hors échantillon faible (+0,005).
- Note recalibrée — Alléger : signal faible ou instable : peu significatif hors échantillon (t = 1,1).

### Cible et comparaison au « momentum seul »

Référence « momentum seul » (meilleurs 20 % sur 12 mois hors dernier mois, rééquilibrage mensuel, frais compris) hors échantillon : +0,0 %/an, soit −12,0 pt/an face à l'indice (+12,0 %/an) ; ses actifs retenus battent l'indice 44 % du temps à 3 mois, 42 % à 6 mois (gain / perte 1,28).

| Signal | Battent l'indice à 3 m | à 6 m | Gain / perte à 3 m | à 6 m | Panier − indice (/an, hors éch.) | Panier − momentum seul (/an, hors éch.) |
|---|---|---|---|---|---|---|
| **Note globale actuelle** | 47 % | 48 % | 1,50 | 1,58 | +11,3 pt | +23,3 pt |
| **Note recalibrée** | 52 % | 50 % | 1,46 | 1,57 | +12,9 pt | +24,9 pt |
| Niveau historique | 56 % | 61 % | 1,52 | 1,28 | +18,2 pt | +30,2 pt |
| Stocks EIA — variation 3 mois | n. d. | n. d. | n. d. | n. d. | +1,5 pt | +13,5 pt |
| Tendance | 44 % | 43 % | 1,18 | 1,31 | −3,0 pt | +9,1 pt |
| Stocks EIA | n. d. | n. d. | n. d. | n. d. | −3,3 pt | +8,8 pt |
| Positionnement CFTC | 46 % | 47 % | 1,08 | 0,96 | −5,3 pt | +6,7 pt |
| Positionnement CFTC — variation 6 mois | 46 % | 46 % | 1,00 | 1,01 | −8,4 pt | +3,6 pt |
| Positionnement CFTC — variation 3 mois | 41 % | 44 % | 0,95 | 1,02 | −8,8 pt | +3,3 pt |
| Stocks EIA — variation 6 mois | n. d. | n. d. | n. d. | n. d. | −12,2 pt | −0,2 pt |
| Structure de la courbe (portage) | 44 % | 41 % | 0,89 | 0,94 | −24,5 pt | −12,5 pt |

Gain / perte : gain moyen des actifs retenus qui battent l'indice ÷ perte moyenne de ceux qui font moins bien (au-dessus de 1, les gagnants gagnent plus que les perdants ne perdent).

### Combinaisons de signaux

Règle : actif retenu s'il est dans les meilleurs 30 % sur chaque signal combiné. Candidats (2) : Niveau historique, Positionnement CFTC. 1 paires et triplets essayés, classés sur l'apprentissage seulement ; seuil de Bonferroni pour 1 essais : t ≥ 1,64 (1 combinaison(s) le franchissent sur l'apprentissage). Les 1 meilleures sont jugées hors échantillon, avec une correction de Holm (seuil 0,05).

| Combinaison | Verdict | t apprentissage | Panier − indice (/an, hors éch.) | Panier − momentum seul | p corrigée | Battent l'indice 3 m / 6 m | Gain / perte 3 m / 6 m | Actifs retenus |
|---|---|---|---|---|---|---|---|---|
| Niveau historique + Positionnement CFTC | **Prometteuse (non significative)** | 2,2 | +6,0 pt | +18,0 pt | 0,161 | 50 % / 58 % | 1,45 / 1,14 | 2,5 (76 % des mois) |

Note globale actuelle, par horizon :

| Horizon | IC moyen | t | Meilleurs | Pires | Indice | Réussite meilleurs | Réussite pires |
|---|---|---|---|---|---|---|---|
| 1 mois | +0,015 | 0,7 | +1,43 % | +0,94 % | +0,63 % | 51 % | 48 % |
| 3 mois | +0,024 | 0,7 | +3,51 % | +2,77 % | +2,00 % | 47 % | 50 % |
| 6 mois | −0,005 | −0,1 | +6,96 % | +6,94 % | +4,14 % | 48 % | 48 % |
| 12 mois | −0,021 | −0,3 | +13,58 % | +12,94 % | +8,29 % | 44 % | 51 % |

## Secteurs (États-Unis)

Horizon de référence : 3 mois · indice : SPY · séparation apprentissage / vérification : 2018-08-31 · période 2009-12 → 2026-12, 11 actifs.

| Signal | Verdict | IC apprentissage | IC hors échantillon | Meilleurs − pires (3 m) | Meilleurs − indice (3 m) | Écart après frais, hors échantillon (/an) | Réussite des meilleurs | IC calme / tension | Années positives | Mois |
|---|---|---|---|---|---|---|---|---|---|---|
| Phase du cycle (rotation) | **Alléger** | −0,102 | +0,159 (t = 2,9) | +1,04 % | −0,27 % | +10,2 % | 42 % | −0,002 / +0,137 | 65 % | 198 |
| Momentum 12 mois | **Alléger** | −0,031 | +0,034 (t = 0,7) | −0,24 % | −0,46 % | +1,7 % | 46 % | +0,025 / −0,099 | 53 % | 190 |
| Note de rotation (tendance et cycle) | **Alléger** | −0,067 | +0,092 (t = 1,6) | +0,67 % | −0,39 % | +7,6 % | 44 % | +0,010 / +0,013 | 59 % | 198 |

Raisons des verdicts :
- Phase du cycle (rotation) — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,102).
- Momentum 12 mois — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,031), peu significatif hors échantillon (t = 0,7).
- Note de rotation (tendance et cycle) — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,067).

Note globale actuelle, par horizon :

| Horizon | IC moyen | t | Meilleurs | Pires | Indice | Réussite meilleurs | Réussite pires |
|---|---|---|---|---|---|---|---|
| 1 mois | +0,011 | 0,4 | +0,95 % | +0,71 % | +1,15 % | 44 % | 57 % |
| 3 mois | +0,011 | 0,2 | +3,19 % | +2,52 % | +3,58 % | 44 % | 60 % |
| 6 mois | +0,030 | 0,5 | +6,76 % | +5,97 % | +7,36 % | 42 % | 58 % |
| 12 mois | −0,046 | −0,7 | +12,38 % | +12,97 % | +14,90 % | 37 % | 55 % |

Phases reconstituées (mois) : Surchauffe 67, Reprise 51, Expansion sans inflation 44, Ralentissement inflationniste 39.

## Suivi de tendance (ETF pays, secteurs, matières)

Seuils du suivi de tendance du chef d'orchestre et de la poche « tendance » du trader (agents/backtest/tendance.py).

Période : 2010-01-31 → 2026-12-31 (204 mois), coupure apprentissage / vérification au 2018-07-31. Univers : pays 30, secteurs 11, matieres 10 ETF.

**Périodes de momentum** (IC moyen dans chaque catégorie ; écart mensuel premier − dernier tiers) :

| Définition | IC 1 mois (appr. / vérif.) | IC 3 mois (appr. / vérif.) | Écart des tiers à 1 mois, % (appr. / vérif.) |
|---|---|---|---|
| 12 mois hors dernier mois (retenue) | +0,013 / +0,009 | +0,004 / +0,030 | +0,53 / +0,06 |
| 12 mois | +0,006 / +0,013 | −0,000 / +0,013 | +0,46 / +0,21 |
| 6 mois hors dernier mois | −0,021 / +0,007 | −0,032 / +0,050 | +0,09 / +0,25 |
| 6 mois | −0,028 / +0,021 | −0,033 / +0,043 | +0,22 / +0,28 |
| 3 mois hors dernier mois | +0,010 / −0,054 | −0,017 / −0,016 | +0,01 / −0,39 |

**Filtre de tendance** (rendement à 3 mois relatif à la catégorie, premier tiers de force relative) : tendance positive +0,13 % (2512 cas), tendance négative −0,42 % (905 cas). Rendement absolu à 3 mois : +1,81 % en tendance positive, +1,88 % sinon.

**Excès** (tendances fortes ; écart de rendement relatif à 3 mois, actifs en excès − autres) :

| Critère | Seuil | Cas (appr. / vérif.) | Écart appr. % | Écart vérif. % |
|---|---|---|---|---|
| parabolique | 1.5 | 126 / 154 | +1,06 | +0,39 |
| parabolique | 2.0 | 55 / 70 | +0,76 | +2,15 |
| parabolique | 2.5 ✔ | 21 / 28 | −0,11 | −2,32 |
| parabolique | 3.0 | 8 / 15 | −4,08 | −4,49 |
| valorisation | 70 ✔ | 269 / 319 | −0,44 | −0,92 |
| valorisation | 80 | 207 / 262 | −0,36 | −1,08 |
| valorisation | 90 | 127 / 181 | −0,16 | −0,86 |
| positionnement | 80 | 80 / 89 | −0,35 | −1,80 |
| positionnement | 90 ✔ | 56 / 51 | −0,83 | −0,66 |
| positionnement | 95 | 40 / 30 | −0,13 | −2,63 |

**Poche « tendance »** (6 lignes au plus, frais 0,14 % par ordre) :

| Momentum | Variante | Rendement annuel % (appr. / vérif.) | Sharpe (appr. / vérif.) | Perte max % (appr. / vérif.) | Ordres par an |
|---|---|---|---|---|---|
| 12-1 | sans stop (sortie sur la force relative) | +1,4 / +8,1 | −0,04 / +0,37 | −32,6 / −23,9 | 24 |
| 12-1 | moyenne 200 jours | +2,2 / +5,3 | +0,02 / +0,19 | −29,0 / −24,0 | 28 |
| 12-1 | −8 % du plus haut | +3,2 / +3,6 | +0,10 / +0,12 | −20,9 / −23,7 | 44 |
| 12-1 | −12 % du plus haut | +2,7 / +4,0 | +0,05 / +0,13 | −25,6 / −23,4 | 33 |
| 12-1 | −15 % du plus haut | +2,8 / +7,4 | +0,06 / +0,35 | −24,1 / −22,4 | 28 |
| 12-1 | −20 % du plus haut | +0,9 / +8,2 | −0,07 / +0,41 | −34,5 / −20,4 | 26 |
| 12-1 | moyenne 200 jours ou −12 % | +2,5 / +5,1 | +0,04 / +0,20 | −23,6 / −19,6 | 34 |
| 12-1 | −12 %, sortie sous la médiane | +5,9 / +2,5 | +0,30 / +0,04 | −24,1 / −23,5 | 28 |
| 12-1 | −12 %, filtre des excès | +4,7 / +5,1 | +0,22 / +0,20 | −25,6 / −20,2 | 32 |
| 12-1 | −15 %, filtre des excès | +4,8 / +7,7 | +0,22 / +0,36 | −24,2 / −19,9 | 28 |
| 12-1 | sans stop, filtre des excès (retenue) | +3,7 / +9,1 | +0,12 / +0,43 | −31,5 / −23,6 | 24 |
| 6-1 | sans stop (sortie sur la force relative) | +1,5 / +5,5 | −0,03 / +0,21 | −49,8 / −27,0 | 33 |
| 6-1 | moyenne 200 jours | +2,1 / +4,9 | +0,01 / +0,17 | −42,7 / −25,1 | 36 |
| 6-1 | −8 % du plus haut | +1,8 / +2,2 | −0,02 / +0,02 | −32,0 / −29,1 | 54 |
| 6-1 | −12 % du plus haut | +1,7 / +2,6 | −0,02 / +0,04 | −42,8 / −29,6 | 42 |
| 6-1 | −15 % du plus haut | +2,6 / +3,9 | +0,05 / +0,12 | −43,7 / −25,1 | 36 |
| 6-1 | −20 % du plus haut | +1,4 / +6,6 | −0,04 / +0,28 | −49,6 / −24,4 | 34 |
| 6-1 | moyenne 200 jours ou −12 % | +2,2 / +4,7 | +0,01 / +0,17 | −42,6 / −24,0 | 42 |
| 6-1 | −12 %, sortie sous la médiane | +4,3 / +4,2 | +0,19 / +0,15 | −30,5 / −26,6 | 33 |
| 6-1 | −12 %, filtre des excès | +3,2 / +4,7 | +0,11 / +0,18 | −32,2 / −28,2 | 42 |
| 6-1 | −15 %, filtre des excès | +2,9 / +5,1 | +0,07 / +0,21 | −39,5 / −25,1 | 38 |
| 6-1 | sans stop, filtre des excès | +1,9 / +7,8 | −0,01 / +0,38 | −43,9 / −25,0 | 35 |
| — | Univers équipondéré | +4,5 / +8,8 | +0,18 / +0,46 | −25,4 / −27,4 | — |
| — | Indice mondial (ACWI) | +9,8 / +11,0 | +0,59 / +0,58 | −21,9 / −25,7 | — |

## Note actuelle contre note recalibrée

Poids réglés sur la première moitié de l'historique seulement, jugés sur la seconde. Une proposition n'est retenue que si la note recalibrée fait mieux hors échantillon (IC et écart après frais).

| Agent | Section | IC hors échantillon actuel → recalibré | Écart après frais actuel → recalibré | Retenue | Raison |
|---|---|---|---|---|---|
| pays | ponderations | −0,040 → −0,050 | −2,5 % → −1,9 % | non | pas d'amélioration hors échantillon (IC -0,040 → -0,050, écart après frais -2,5 → -1,9 %/an) : pondérations actuelles conservées |
| chef | poids → pays | −0,033 → −0,028 | −0,1 % → +1,1 % | non | hors échantillon, IC -0,033 → -0,028 et écart après frais -0,1 → +1,1 %/an |
| entreprises | ponderations | +0,021 → +0,017 | −4,6 % → −4,2 % | non | pas d'amélioration hors échantillon (IC +0,021 → +0,017, écart après frais -4,6 → -4,2 %/an) : pondérations actuelles conservées |
| matieres_premieres | familles → metaux_precieux → ponderations | +0,005 → +0,050 | +11,8 % → +15,2 % | non | hors échantillon, IC +0,005 → +0,050 et écart après frais +11,8 → +15,2 %/an ; non proposée : ces pondérations ont déjà été recalibrées par le backtest de 2026-11 (proposition appliquée), pas de nouveau réglage sur presque les mêmes données avant 6 mois |
| matieres_premieres | familles → metaux_industriels → ponderations | +0,005 → +0,050 | +11,8 % → +15,2 % | non | hors échantillon, IC +0,005 → +0,050 et écart après frais +11,8 → +15,2 %/an ; non proposée : ces pondérations ont déjà été recalibrées par le backtest de 2026-11 (proposition appliquée), pas de nouveau réglage sur presque les mêmes données avant 6 mois |
| matieres_premieres | familles → energie → ponderations | +0,005 → +0,050 | +11,8 % → +15,2 % | non | hors échantillon, IC +0,005 → +0,050 et écart après frais +11,8 → +15,2 %/an ; non proposée : ces pondérations ont déjà été recalibrées par le backtest de 2026-11 (proposition appliquée), pas de nouveau réglage sur presque les mêmes données avant 6 mois |
| matieres_premieres | familles → agricoles → ponderations | +0,005 → +0,050 | +11,8 % → +15,2 % | non | hors échantillon, IC +0,005 → +0,050 et écart après frais +11,8 → +15,2 %/an ; non proposée : ces pondérations ont déjà été recalibrées par le backtest de 2026-11 (proposition appliquée), pas de nouveau réglage sur presque les mêmes données avant 6 mois |


## Entretien de la méthode (chef d'orchestre et trader)

Combinaisons en service (agents/chef/config.json → selections) rejugées hors échantillon avec les règles de ce rapport. Garde-fous : retrait seulement après deux mois « Non confirmée » de suite ; ajout seulement si la combinaison passe le seuil corrigé des essais sur l'apprentissage et bat l'indice et le momentum seul hors échantillon, une seule par trimestre ; aucun changement si le panier proposé (union des combinaisons) ne fait pas mieux hors échantillon.

### Entreprises américaines

| Combinaison en service | Verdict | Écart à l'indice (hors échantillon) | Écart au momentum seul |
|---|---|---|---|
| M-score de Beneish + Goodwill / actif | Non confirmée | −4,8 pt/an | −2,5 pt/an |
| Goodwill / actif + Rendement du FCF | Non confirmée | −1,8 pt/an | +0,6 pt/an |
| Conversion du bénéfice en cash + Goodwill / actif + Rendement du FCF | Non confirmée | −8,8 pt/an | −6,5 pt/an |

Candidate à l'ajout : aucune (Régularité + Conversion du bénéfice en cash + Marge opérationnelle — variation annuelle : signal en variation, non calculé au quotidien par les agents, sous le seuil corrigé des essais sur l'apprentissage (t = +2,14, seuil +3,24), ne bat pas l'indice hors échantillon, ne bat pas le momentum seul hors échantillon; Momentum 12 mois + Intensité en R&D : sous le seuil corrigé des essais sur l'apprentissage (t = +2,08, seuil +3,24); Évolution du nombre d'actions + Conversion du bénéfice en cash + Marge opérationnelle — variation annuelle : signal en variation, non calculé au quotidien par les agents, sous le seuil corrigé des essais sur l'apprentissage (t = +2,05, seuil +3,24), ne bat pas l'indice hors échantillon).

### Matières premières

| Combinaison en service | Verdict | Écart à l'indice (hors échantillon) | Écart au momentum seul |
|---|---|---|---|
| Niveau historique + Positionnement CFTC | Prometteuse (non significative) | +6,0 pt/an | +18,0 pt/an |

Candidate à l'ajout : aucune (aucune combinaison retenue hors service).

**Recalibrage du mois : rien à modifier**

Non proposé :
- M-score de Beneish + Goodwill / actif « Non confirmée » ce mois-ci, pas le mois précédent : conservée (retrait seulement après deux mois de suite)
- Goodwill / actif + Rendement du FCF « Non confirmée » ce mois-ci, pas le mois précédent : conservée (retrait seulement après deux mois de suite)
- Conversion du bénéfice en cash + Goodwill / actif + Rendement du FCF « Non confirmée » ce mois-ci, pas le mois précédent : conservée (retrait seulement après deux mois de suite)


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
- Yahoo Finance (yfinance) : 451 lecture(s) réussie(s), 0 en échec
- OCDE (indicateur avancé) : 2 lecture(s) réussie(s), 0 en échec
- OCDE (inflation) : 2 lecture(s) réussie(s), 0 en échec
- BRI (taux directeurs) : 0 lecture(s) réussie(s), 1 en échec (https://stats.bis.org/api/v2/data/dataflow/BIS/WS_CBPOL/1.0/M.AE+AR+AU+BR+CA+CH+CL+CN+CO+EG+GB+ID+IN+JP+KR+MX+PL+SA+SE+SG+TH+TR+TW+US+VN+XM+ZA : HTTP 503)
- FMI (croissance du PIB) : 1 lecture(s) réussie(s), 0 en échec
- SEC (XBRL companyfacts) : 564 lecture(s) réussie(s), 0 en échec
- Yahoo Finance (calendrier des résultats) : 279 lecture(s) réussie(s), 0 en échec
- CFTC (Commitments of Traders) : 2 lecture(s) réussie(s), 0 en échec
- EIA (fichiers historiques) : 3 lecture(s) réussie(s), 0 en échec

## En bref

1. **Ce qui anticipe** (« Garder », jugé hors échantillon) : Niveau historique (matières), Marge opérationnelle — variation annuelle (entreprises), Marge brute — variation annuelle (entreprises).
2. **Combinaisons** : 86 essais, confirmées après correction des essais multiples : aucune.
3. **Ce qui n'anticipe pas** (« Supprimer ») : Croissance du PIB — variation 6 mois (pays), Indicateur avancé (OCDE) — variation 6 mois (pays), Inflation (pays), Devise sur 3 mois — variation 6 mois (pays), Marge brute (entreprises), Tendance (matières), et 12 autres.
4. **Ce qui marche à l'envers**, nettement (t ≤ −2) : Indicateur avancé (OCDE) (pays), Devise sur 3 mois (pays), M-score de Beneish (entreprises).
5. **Momentum seul** (meilleurs 20 % sur 12 mois hors dernier mois), face à l'indice hors échantillon : pays −0,4 pt/an, entreprises −2,3 pt/an, matières −12,0 pt/an.
6. **Bat le momentum seul** (après frais, hors échantillon) : Note globale actuelle entreprises (+0,6 pt/an, non significatif), Note recalibrée entreprises (+2,5 pt/an, non significatif), Note globale actuelle matières (+23,3 pt/an, non significatif), Note recalibrée matières (+24,9 pt/an, non significatif), combinaison Momentum 12 mois + Intensité en R&D (entreprises, +4,3 pt/an, non significatif).
7. **Ne bat pas le momentum seul** : Note globale actuelle pays (−4,9 pt/an, non significatif), Note recalibrée pays (−5,7 pt/an, non significatif), Score du chef d'orchestre pays (−4,9 pt/an, non significatif), Score recalibré pays (−3,9 pt/an, non significatif).
8. Bilan : sur 8 notes, 4 font mieux que le momentum seul hors échantillon : les notes apportent quelque chose au-delà de la tendance.
9. Prudence : univers actuel (biais du survivant), petits univers pour les pays et les matières, écarts souvent non significatifs.
10. **Recalibrage du mois : rien à modifier**.
