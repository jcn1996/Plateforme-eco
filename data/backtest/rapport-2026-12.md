# Backtest des règles de notation — 2026-12

Rapport produit automatiquement par l'agent backtest (`agents/backtest/`, méthode : `agents/backtest/methode.md`). Rééquilibrage mensuel ; meilleurs 20 % contre pires 20 % et contre l'indice de référence ; coefficient d'information (IC, corrélation de rang entre le signal et la performance future) ; frais de transaction inclus dans l'écart annuel. Les verdicts se jugent hors échantillon (seconde moitié de l'historique).

**Rien n'est modifié automatiquement** : les nouvelles pondérations sont seulement proposées dans une pull request séparée.

## Synthèse

Alléger : 15 · Données insuffisantes : 3 · Garder : 1 · Supprimer : 21

## Pays

**Biais du survivant mesuré** : l'univers actuel, équipondéré et rejoué dans le passé, fait −3,6 pt/an par rapport à l'indice. Les pays suivis existent tous depuis le début : l'écart traduit surtout le poids des États-Unis dans l'indice, pas un biais du survivant ; les signaux se jugent entre pays.

Horizon de référence : 6 mois · indice : ACWI · séparation apprentissage / vérification : 2018-06-30 · période 2009-12 → 2026-12, 30 actifs.

| Signal | Verdict | IC apprentissage | IC hors échantillon | Meilleurs − pires (6 m) | Meilleurs − indice (6 m) | Écart après frais, hors échantillon (/an) | Réussite des meilleurs | IC calme / tension | Années positives | Mois |
|---|---|---|---|---|---|---|---|---|---|---|
| Momentum 12 mois | **Alléger** | +0,002 | +0,059 (t = 1,4) | +0,34 % | −1,69 % | +0,9 % | 43 % | +0,031 / +0,025 | 53 % | 198 |
| Valorisation relative | **Alléger** | −0,006 | +0,042 (t = 0,8) | +0,55 % | −1,43 % | +4,5 % | 40 % | +0,021 / +0,003 | 53 % | 197 |
| Indicateur avancé (OCDE) — variation 3 mois | **Alléger** | +0,082 | −0,054 (t = −1,3) | +0,98 % | −2,00 % | +8,2 % | 42 % | +0,030 / −0,041 | 47 % | 196 |
| Inflation — variation 3 mois | **Alléger** | −0,023 | +0,058 (t = 2,3) | +0,57 % | −1,97 % | +2,6 % | 39 % | +0,006 / +0,058 | 47 % | 196 |
| Taux réel — variation 3 mois | **Alléger** | −0,026 | +0,011 (t = 0,3) | −0,17 % | −2,30 % | −2,2 % | 39 % | −0,007 / −0,009 | 35 % | 196 |
| Inflation — variation 6 mois | **Alléger** | −0,051 | +0,030 (t = 1,1) | +0,11 % | −2,56 % | +0,6 % | 40 % | −0,030 / +0,066 | 41 % | 193 |
| Taux réel — variation 6 mois | **Alléger** | −0,030 | +0,019 (t = 0,5) | −0,49 % | −2,35 % | +1,0 % | 41 % | −0,005 / −0,007 | 41 % | 193 |
| Croissance du PIB | **Supprimer** | −0,082 | −0,040 (t = −1,0) | −2,47 % | −3,54 % | −5,4 % | 36 % | −0,096 / +0,070 | 39 % | 199 |
| Devise sur 3 mois | **Supprimer** | −0,028 | −0,066 (t = −2,3) | −2,30 % | −2,87 % | −12,5 % | 38 % | −0,037 / −0,081 | 33 % | 199 |
| Indicateur avancé (OCDE) | **Supprimer** | −0,162 | −0,159 (t = −4,4) | −5,45 % | −5,69 % | −3,6 % | 33 % | −0,192 / −0,038 | 11 % | 199 |
| Inflation | **Supprimer** | +0,038 | −0,058 (t = −1,4) | −0,50 % | −2,04 % | −3,0 % | 41 % | −0,010 / −0,001 | 50 % | 199 |
| Taux réel | **Supprimer** | −0,069 | −0,071 (t = −1,3) | −1,88 % | −2,41 % | −8,2 % | 39 % | −0,067 / −0,081 | 28 % | 199 |
| Croissance du PIB — variation 3 mois | **Supprimer** | −0,022 | −0,036 (t = −1,1) | −0,55 % | −3,59 % | +2,9 % | 36 % | −0,087 / +0,237 | 53 % | 50 |
| Devise sur 3 mois — variation 3 mois | **Supprimer** | +0,017 | −0,037 (t = −1,3) | −0,94 % | −2,37 % | −6,7 % | 41 % | +0,000 / −0,046 | 47 % | 196 |
| Valorisation relative — variation 3 mois | **Supprimer** | +0,015 | −0,009 (t = −0,3) | +0,14 % | −1,58 % | −3,3 % | 42 % | +0,002 / +0,010 | 47 % | 194 |
| Croissance du PIB — variation 6 mois | **Supprimer** | −0,040 | −0,082 (t = −1,5) | −1,43 % | −3,33 % | −1,4 % | 37 % | −0,106 / +0,116 | 47 % | 97 |
| Devise sur 3 mois — variation 6 mois | **Supprimer** | +0,032 | −0,053 (t = −1,7) | −0,92 % | −2,20 % | −10,4 % | 41 % | −0,009 / −0,015 | 59 % | 193 |
| Indicateur avancé (OCDE) — variation 6 mois | **Supprimer** | −0,004 | −0,071 (t = −1,7) | −0,85 % | −3,02 % | −3,5 % | 38 % | −0,044 / −0,010 | 47 % | 193 |
| Valorisation relative — variation 6 mois | **Supprimer** | +0,017 | −0,004 (t = −0,1) | −0,48 % | −1,85 % | +0,5 % | 40 % | −0,001 / +0,035 | 47 % | 191 |
| Note globale actuelle | **Supprimer** | −0,080 | −0,056 (t = −1,2) | −1,77 % | −2,73 % | +0,1 % | 36 % | −0,079 / −0,027 | 28 % | 199 |
| Note globale sans règle de prudence | **Supprimer** | −0,081 | −0,055 (t = −1,2) | −1,73 % | −2,69 % | −0,5 % | 36 % | −0,080 / −0,024 | 33 % | 199 |
| Note recalibrée | **Supprimer** | −0,062 | −0,059 (t = −1,3) | −1,83 % | −2,94 % | −1,2 % | 36 % | −0,072 / −0,018 | 39 % | 199 |

Raisons des verdicts :
- Momentum 12 mois — Alléger : signal faible ou instable : peu significatif hors échantillon (t = 1,4).
- Valorisation relative — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,006), peu significatif hors échantillon (t = 0,8).
- Indicateur avancé (OCDE) — variation 3 mois — Alléger : signal faible ou instable : IC hors échantillon faible (−0,054).
- Inflation — variation 3 mois — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,023).
- Taux réel — variation 3 mois — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,026), IC hors échantillon faible (+0,011), écart effacé par les frais (−2,2 %/an).
- Inflation — variation 6 mois — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,051), IC hors échantillon faible (+0,030).
- Taux réel — variation 6 mois — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,030), IC hors échantillon faible (+0,019).
- Croissance du PIB — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,062 sur tout l'historique, −0,040 hors échantillon.
- Devise sur 3 mois — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,046 sur tout l'historique, −0,066 hors échantillon.
- Indicateur avancé (OCDE) — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,161 sur tout l'historique, −0,159 hors échantillon.
- Inflation — Supprimer : aucun pouvoir prédictif : IC −0,008 sur tout l'historique, −0,058 hors échantillon.
- Taux réel — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,070 sur tout l'historique, −0,071 hors échantillon.
- Croissance du PIB — variation 3 mois — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,029 sur tout l'historique, −0,036 hors échantillon.
- Devise sur 3 mois — variation 3 mois — Supprimer : aucun pouvoir prédictif : IC −0,009 sur tout l'historique, −0,037 hors échantillon.
- Valorisation relative — variation 3 mois — Supprimer : aucun pouvoir prédictif : IC +0,003 sur tout l'historique, −0,009 hors échantillon.
- Croissance du PIB — variation 6 mois — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,061 sur tout l'historique, −0,082 hors échantillon.
- Devise sur 3 mois — variation 6 mois — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,010 sur tout l'historique, −0,053 hors échantillon.
- Indicateur avancé (OCDE) — variation 6 mois — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,037 sur tout l'historique, −0,071 hors échantillon.
- Valorisation relative — variation 6 mois — Supprimer : aucun pouvoir prédictif : IC +0,006 sur tout l'historique, −0,004 hors échantillon.
- Note globale actuelle — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,068 sur tout l'historique, −0,056 hors échantillon.
- Note globale sans règle de prudence — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,068 sur tout l'historique, −0,055 hors échantillon.
- Note recalibrée — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,061 sur tout l'historique, −0,059 hors échantillon.

### Cible et comparaison au « momentum seul »

Référence « momentum seul » (meilleurs 20 % sur 12 mois hors dernier mois, rééquilibrage mensuel, frais compris) hors échantillon : +11,0 %/an, soit −0,0 pt/an face à l'indice (+11,0 %/an) ; ses actifs retenus battent l'indice 45 % du temps à 3 mois, 43 % à 6 mois (gain / perte 0,80).

| Signal | Battent l'indice à 3 m | à 6 m | Gain / perte à 3 m | à 6 m | Panier − indice (/an, hors éch.) | Panier − momentum seul (/an, hors éch.) |
|---|---|---|---|---|---|---|
| **Note globale actuelle** | 40 % | 36 % | 0,95 | 0,86 | −5,6 pt | −5,6 pt |
| **Note recalibrée** | 41 % | 36 % | 0,89 | 0,83 | −6,6 pt | −6,6 pt |
| Valorisation relative | 44 % | 40 % | 1,07 | 1,07 | +0,3 pt | +0,4 pt |
| Momentum 12 mois | 46 % | 43 % | 0,98 | 0,94 | +0,3 pt | +0,4 pt |
| Indicateur avancé (OCDE) — variation 3 mois | 45 % | 42 % | 1,00 | 0,87 | −1,0 pt | −1,0 pt |
| Croissance du PIB — variation 3 mois | 40 % | 36 % | 0,79 | 0,73 | −2,0 pt | −1,9 pt |
| Inflation — variation 3 mois | 44 % | 39 % | 1,00 | 0,99 | −2,5 pt | −2,5 pt |
| Valorisation relative — variation 6 mois | 45 % | 40 % | 1,01 | 0,98 | −2,8 pt | −2,7 pt |
| Taux réel — variation 6 mois | 44 % | 41 % | 0,97 | 0,88 | −3,0 pt | −3,0 pt |
| Inflation — variation 6 mois | 44 % | 40 % | 0,94 | 0,86 | −3,5 pt | −3,4 pt |
| Inflation | 46 % | 41 % | 0,87 | 0,90 | −4,5 pt | −4,4 pt |
| Croissance du PIB — variation 6 mois | 39 % | 37 % | 0,81 | 0,78 | −5,3 pt | −5,3 pt |
| Taux réel — variation 3 mois | 42 % | 39 % | 1,02 | 0,93 | −5,5 pt | −5,4 pt |
| Note globale sans règle de prudence | 40 % | 36 % | 0,94 | 0,87 | −5,7 pt | −5,6 pt |
| Devise sur 3 mois — variation 3 mois | 44 % | 41 % | 0,84 | 0,83 | −6,5 pt | −6,4 pt |
| Devise sur 3 mois — variation 6 mois | 44 % | 41 % | 0,88 | 0,86 | −6,8 pt | −6,7 pt |
| Taux réel | 42 % | 39 % | 0,98 | 0,92 | −7,0 pt | −6,9 pt |
| Valorisation relative — variation 3 mois | 44 % | 42 % | 1,01 | 0,99 | −7,0 pt | −6,9 pt |
| Croissance du PIB | 40 % | 36 % | 0,89 | 0,86 | −7,4 pt | −7,3 pt |
| Devise sur 3 mois | 43 % | 38 % | 0,79 | 0,78 | −8,9 pt | −8,9 pt |
| Indicateur avancé (OCDE) — variation 6 mois | 42 % | 38 % | 0,91 | 0,82 | −9,2 pt | −9,1 pt |
| Indicateur avancé (OCDE) | 34 % | 33 % | 0,80 | 0,54 | −10,8 pt | −10,8 pt |

Gain / perte : gain moyen des actifs retenus qui battent l'indice ÷ perte moyenne de ceux qui font moins bien (au-dessus de 1, les gagnants gagnent plus que les perdants ne perdent).

### Combinaisons de signaux

Règle : actif retenu s'il est dans les meilleurs 30 % sur chaque signal combiné. Candidats (2) : Indicateur avancé (OCDE) — variation 3 mois, Momentum 12 mois. 1 paires et triplets essayés, classés sur l'apprentissage seulement ; seuil de Bonferroni pour 1 essais : t ≥ 1,64 (0 combinaison(s) le franchissent sur l'apprentissage). Les 0 meilleures sont jugées hors échantillon, avec une correction de Holm (seuil 0,05).

Aucune combinaison testable (pas assez de candidats ou d'actifs retenus).

Note globale actuelle, par horizon :

| Horizon | IC moyen | t | Meilleurs | Pires | Indice | Réussite meilleurs | Réussite pires |
|---|---|---|---|---|---|---|---|
| 1 mois | −0,019 | −1,4 | +0,50 % | +0,67 % | +0,88 % | 43 % | 54 % |
| 3 mois | −0,043 | −2,0 | +1,51 % | +2,11 % | +2,69 % | 40 % | 54 % |
| 6 mois | −0,068 | −2,4 | +2,78 % | +4,54 % | +5,50 % | 36 % | 55 % |
| 12 mois | −0,080 | −1,9 | +5,84 % | +9,63 % | +11,40 % | 31 % | 60 % |

## Chef d'orchestre (rejoué sur les pays)

Familles reconstituées : fondamentaux, valorisation, tendance, cycle ; les familles sans historique (flux, risque, géopolitique, dynamique des résultats) sont retirées et les poids renormalisés. Régime de marché (VIX) → palier Calme ou Tension pour les multiplicateurs de poids.

Horizon de référence : 6 mois · indice : ACWI · séparation apprentissage / vérification : 2018-06-30 · période 2009-12 → 2026-12, 30 actifs.

| Signal | Verdict | IC apprentissage | IC hors échantillon | Meilleurs − pires (6 m) | Meilleurs − indice (6 m) | Écart après frais, hors échantillon (/an) | Réussite des meilleurs | IC calme / tension | Années positives | Mois |
|---|---|---|---|---|---|---|---|---|---|---|
| Famille Tendance | **Alléger** | +0,002 | +0,059 (t = 1,4) | +0,34 % | −1,69 % | +0,9 % | 43 % | +0,031 / +0,025 | 53 % | 198 |
| Famille Valorisation | **Alléger** | −0,006 | +0,042 (t = 0,8) | +0,55 % | −1,43 % | +4,5 % | 40 % | +0,021 / +0,003 | 53 % | 197 |
| Famille Cycle | **Supprimer** | −0,058 | −0,054 (t = −1,1) | −1,06 % | −2,66 % | −6,2 % | 35 % | −0,042 / −0,109 | 35 % | 195 |
| Famille Fondamentaux | **Supprimer** | −0,127 | −0,134 (t = −3,3) | −4,23 % | −4,13 % | −7,4 % | 34 % | −0,144 / −0,079 | 22 % | 199 |
| Score du chef d'orchestre | **Supprimer** | −0,083 | −0,030 (t = −0,7) | −2,02 % | −2,98 % | +0,2 % | 36 % | −0,058 / −0,056 | 35 % | 198 |
| Familles équipondérées | **Supprimer** | −0,085 | −0,010 (t = −0,2) | −1,06 % | −2,39 % | +1,4 % | 38 % | −0,046 / −0,060 | 33 % | 199 |
| Score recalibré | **Supprimer** | −0,086 | −0,025 (t = −0,6) | −1,94 % | −2,76 % | −0,4 % | 38 % | −0,054 / −0,069 | 33 % | 199 |

Raisons des verdicts :
- Famille Tendance — Alléger : signal faible ou instable : peu significatif hors échantillon (t = 1,4).
- Famille Valorisation — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,006), peu significatif hors échantillon (t = 0,8).
- Famille Cycle — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,056 sur tout l'historique, −0,054 hors échantillon.
- Famille Fondamentaux — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,130 sur tout l'historique, −0,134 hors échantillon.
- Score du chef d'orchestre — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,057 sur tout l'historique, −0,030 hors échantillon.
- Familles équipondérées — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,049 sur tout l'historique, −0,010 hors échantillon.
- Score recalibré — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,057 sur tout l'historique, −0,025 hors échantillon.

### Cible et comparaison au « momentum seul »

Référence « momentum seul » (meilleurs 20 % sur 12 mois hors dernier mois, rééquilibrage mensuel, frais compris) hors échantillon : +11,0 %/an, soit −0,0 pt/an face à l'indice (+11,0 %/an) ; ses actifs retenus battent l'indice 45 % du temps à 3 mois, 43 % à 6 mois (gain / perte 0,80).

| Signal | Battent l'indice à 3 m | à 6 m | Gain / perte à 3 m | à 6 m | Panier − indice (/an, hors éch.) | Panier − momentum seul (/an, hors éch.) |
|---|---|---|---|---|---|---|
| **Score du chef d'orchestre** | 42 % | 36 % | 0,90 | 0,87 | −4,2 pt | −4,1 pt |
| **Score recalibré** | 42 % | 38 % | 0,93 | 0,86 | −4,7 pt | −4,7 pt |
| Famille Valorisation | 44 % | 40 % | 1,07 | 1,07 | +0,3 pt | +0,4 pt |
| Famille Tendance | 46 % | 43 % | 0,98 | 0,94 | +0,3 pt | +0,4 pt |
| Familles équipondérées | 42 % | 38 % | 0,96 | 0,92 | −4,4 pt | −4,4 pt |
| Famille Fondamentaux | 39 % | 34 % | 0,84 | 0,79 | −9,6 pt | −9,6 pt |
| Famille Cycle | 40 % | 35 % | 0,99 | 0,97 | −9,8 pt | −9,7 pt |

Gain / perte : gain moyen des actifs retenus qui battent l'indice ÷ perte moyenne de ceux qui font moins bien (au-dessus de 1, les gagnants gagnent plus que les perdants ne perdent).

### Règles testées

- **Seuils des verdicts** (6 mois) : Renforcer fortement −2,81 pt (405 cas, réussite 36 %) ; Renforcer −2,30 pt (1813 cas, réussite 41 %) ; Neutre −1,63 pt (2755 cas, réussite 44 %) ; Alléger −0,23 pt (591 cas, réussite 55 %) ; Éviter +1,03 pt (179 cas, réussite 48 %). Verdicts **non ordonnés** : les seuils ne séparent pas nettement les pays.
- **Conviction** (verdicts positifs) : forte : réussite 39 %, −2,23 pt (575 cas) ; moyenne : réussite 41 %, −2,20 pt (1296 cas) ; faible : réussite 38 %, −3,38 pt (347 cas).
- **Groupes concordants** (seuil actuel : 3 pour « forte », 2 pour « moyenne ») : 1 groupe(s) 39 % (242) ; 2 groupe(s) 40 % (1231) ; 3 groupe(s) 41 % (642) ; 4 groupe(s) 32 % (103).
- **Suivi de tendance** : tendances fortes saines −1,75 pt (800 cas), tendances fortes en excès −2,64 pt (527 cas), autres pays −1,57 pt (4416 cas). Les tendances fortes saines **n'ont pas mieux fini** que les autres pays sur cet horizon.
- **Concentration du trader, ancienne méthode** (cœur pays, plafond 15 % par ligne, règle d'alors : 12 lignes au plus ; hors échantillon) : 4 lignes +4,6 %/an, Sharpe 0,23, perte max −22 % ; 6 lignes +5,1 %/an, Sharpe 0,18, perte max −33 % ; 8 lignes +5,3 %/an, Sharpe 0,18, perte max −35 % ; 12 lignes +5,5 %/an, Sharpe 0,20, perte max −34 % ; 15 lignes +5,6 %/an, Sharpe 0,21, perte max −34 % ; toutes lignes +5,7 %/an, Sharpe 0,21, perte max −34 % ; pays équipondérés +8,0 %/an ; indice +11,0 %/an.

## Entreprises

Lot non calculé (source indisponible ou erreur : voir le journal du workflow).

## Matières premières

Horizon de référence : 3 mois · indice : moyenne équipondérée de l'univers · séparation apprentissage / vérification : 2018-06-30 · période 2009-12 → 2026-12, 17 actifs.

| Signal | Verdict | IC apprentissage | IC hors échantillon | Meilleurs − pires (3 m) | Meilleurs − indice (3 m) | Écart après frais, hors échantillon (/an) | Réussite des meilleurs | IC calme / tension | Années positives | Mois |
|---|---|---|---|---|---|---|---|---|---|---|
| Niveau historique | **Garder** | +0,119 | +0,149 (t = 3,1) | +5,59 % | +3,14 % | +27,1 % | 54 % | +0,102 / +0,291 | 77 % | 153 |
| Positionnement CFTC | **Alléger** | +0,066 | −0,040 (t = −0,9) | +0,01 % | −0,55 % | −1,6 % | 46 % | −0,005 / +0,088 | 56 % | 202 |
| Positionnement CFTC — variation 6 mois | **Alléger** | −0,054 | +0,021 (t = 0,6) | −0,12 % | −0,69 % | −3,0 % | 46 % | −0,002 / −0,071 | 53 % | 196 |
| Structure de la courbe (portage) | **Supprimer** | +0,011 | −0,005 (t = −0,1) | −0,75 % | −1,73 % | −19,0 % | 44 % | +0,010 / −0,035 | 50 % | 178 |
| Tendance | **Supprimer** | −0,065 | −0,029 (t = −0,5) | −1,89 % | +0,15 % | −3,7 % | 45 % | −0,025 / −0,136 | 44 % | 202 |
| Positionnement CFTC — variation 3 mois | **Supprimer** | −0,096 | −0,016 (t = −0,4) | −1,62 % | −1,55 % | −13,2 % | 41 % | −0,050 / −0,083 | 41 % | 199 |
| Stocks EIA | **Données insuffisantes** | n. d. | n. d. (t = n. d.) | n. d. | n. d. | n. d. | n. d. | n. d. / n. d. | n. d. | 0 |
| Stocks EIA — variation 3 mois | **Données insuffisantes** | n. d. | n. d. (t = n. d.) | n. d. | n. d. | n. d. | n. d. | n. d. / n. d. | n. d. | 0 |
| Stocks EIA — variation 6 mois | **Données insuffisantes** | n. d. | n. d. (t = n. d.) | n. d. | n. d. | n. d. | n. d. | n. d. / n. d. | n. d. | 0 |
| Note globale actuelle | **Alléger** | +0,018 | +0,002 (t = 0,1) | +0,22 % | +1,57 % | +11,0 % | 48 % | −0,003 / +0,060 | 44 % | 202 |
| Note recalibrée | **Alléger** | +0,025 | +0,042 (t = 0,9) | +1,49 % | +2,51 % | +13,2 % | 52 % | +0,006 / +0,141 | 50 % | 202 |

Raisons des verdicts :
- Niveau historique — Garder : prédictif dans les deux moitiés (IC +0,119 puis +0,149 hors échantillon, t = 3,1), écart meilleurs − pires de +27,1 %/an après frais hors échantillon.
- Positionnement CFTC — Alléger : signal faible ou instable : IC hors échantillon faible (−0,040), écart effacé par les frais (−1,6 %/an).
- Positionnement CFTC — variation 6 mois — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,054), IC hors échantillon faible (+0,021), écart effacé par les frais (−3,0 %/an).
- Structure de la courbe (portage) — Supprimer : aucun pouvoir prédictif : IC +0,002 sur tout l'historique, −0,005 hors échantillon.
- Tendance — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,047 sur tout l'historique, −0,029 hors échantillon.
- Positionnement CFTC — variation 3 mois — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,056 sur tout l'historique, −0,016 hors échantillon.
- Stocks EIA — Données insuffisantes : 0 mois mesurés dont 0 hors échantillon, 3 actifs en moyenne : pas de conclusion (minimum 48 mois, 24 hors échantillon, 8 actifs).
- Stocks EIA — variation 3 mois — Données insuffisantes : 0 mois mesurés dont 0 hors échantillon, 3 actifs en moyenne : pas de conclusion (minimum 48 mois, 24 hors échantillon, 8 actifs).
- Stocks EIA — variation 6 mois — Données insuffisantes : 0 mois mesurés dont 0 hors échantillon, 3 actifs en moyenne : pas de conclusion (minimum 48 mois, 24 hors échantillon, 8 actifs).
- Note globale actuelle — Alléger : signal faible ou instable : IC hors échantillon faible (+0,002).
- Note recalibrée — Alléger : signal faible ou instable : peu significatif hors échantillon (t = 0,9).

### Cible et comparaison au « momentum seul »

Référence « momentum seul » (meilleurs 20 % sur 12 mois hors dernier mois, rééquilibrage mensuel, frais compris) hors échantillon : +8,2 %/an, soit −5,0 pt/an face à l'indice (+13,2 %/an) ; ses actifs retenus battent l'indice 46 % du temps à 3 mois, 45 % à 6 mois (gain / perte 1,39).

| Signal | Battent l'indice à 3 m | à 6 m | Gain / perte à 3 m | à 6 m | Panier − indice (/an, hors éch.) | Panier − momentum seul (/an, hors éch.) |
|---|---|---|---|---|---|---|
| **Note globale actuelle** | 48 % | 47 % | 1,43 | 1,61 | +13,2 pt | +18,1 pt |
| **Note recalibrée** | 52 % | 50 % | 1,49 | 1,65 | +15,9 pt | +20,8 pt |
| Niveau historique | 54 % | 58 % | 1,70 | 1,45 | +15,7 pt | +20,7 pt |
| Stocks EIA — variation 3 mois | n. d. | n. d. | n. d. | n. d. | +1,4 pt | +6,3 pt |
| Tendance | 45 % | 45 % | 1,26 | 1,27 | +1,3 pt | +6,2 pt |
| Stocks EIA | n. d. | n. d. | n. d. | n. d. | −3,5 pt | +1,5 pt |
| Positionnement CFTC | 46 % | 45 % | 1,05 | 1,03 | −5,2 pt | −0,3 pt |
| Positionnement CFTC — variation 6 mois | 46 % | 47 % | 1,02 | 1,15 | −6,1 pt | −1,1 pt |
| Positionnement CFTC — variation 3 mois | 41 % | 46 % | 1,00 | 1,06 | −11,3 pt | −6,3 pt |
| Stocks EIA — variation 6 mois | n. d. | n. d. | n. d. | n. d. | −13,2 pt | −8,2 pt |
| Structure de la courbe (portage) | 44 % | 39 % | 0,88 | 1,02 | −25,1 pt | −20,2 pt |

Gain / perte : gain moyen des actifs retenus qui battent l'indice ÷ perte moyenne de ceux qui font moins bien (au-dessus de 1, les gagnants gagnent plus que les perdants ne perdent).

### Combinaisons de signaux

Règle : actif retenu s'il est dans les meilleurs 30 % sur chaque signal combiné. Candidats (2) : Niveau historique, Positionnement CFTC. 1 paires et triplets essayés, classés sur l'apprentissage seulement ; seuil de Bonferroni pour 1 essais : t ≥ 1,64 (1 combinaison(s) le franchissent sur l'apprentissage). Les 1 meilleures sont jugées hors échantillon, avec une correction de Holm (seuil 0,05).

| Combinaison | Verdict | t apprentissage | Panier − indice (/an, hors éch.) | Panier − momentum seul | p corrigée | Battent l'indice 3 m / 6 m | Gain / perte 3 m / 6 m | Actifs retenus |
|---|---|---|---|---|---|---|---|---|
| Niveau historique + Positionnement CFTC | **Prometteuse (non significative)** | 1,7 | +6,3 pt | +11,3 pt | 0,111 | 49 % / 55 % | 1,51 / 1,30 | 2,6 (76 % des mois) |

Note globale actuelle, par horizon :

| Horizon | IC moyen | t | Meilleurs | Pires | Indice | Réussite meilleurs | Réussite pires |
|---|---|---|---|---|---|---|---|
| 1 mois | +0,010 | 0,5 | +1,44 % | +0,98 % | +0,66 % | 51 % | 48 % |
| 3 mois | +0,010 | 0,3 | +3,62 % | +3,40 % | +2,05 % | 48 % | 49 % |
| 6 mois | −0,017 | −0,4 | +7,22 % | +7,94 % | +4,22 % | 47 % | 48 % |
| 12 mois | −0,030 | −0,5 | +14,65 % | +14,79 % | +8,40 % | 44 % | 49 % |

## Secteurs (États-Unis)

Horizon de référence : 3 mois · indice : SPY · séparation apprentissage / vérification : 2018-08-31 · période 2009-12 → 2026-12, 11 actifs.

| Signal | Verdict | IC apprentissage | IC hors échantillon | Meilleurs − pires (3 m) | Meilleurs − indice (3 m) | Écart après frais, hors échantillon (/an) | Réussite des meilleurs | IC calme / tension | Années positives | Mois |
|---|---|---|---|---|---|---|---|---|---|---|
| Phase du cycle (rotation) | **Alléger** | −0,102 | +0,161 (t = 2,9) | +1,03 % | −0,27 % | +10,5 % | 42 % | −0,002 / +0,137 | 65 % | 198 |
| Momentum 12 mois | **Alléger** | −0,031 | +0,037 (t = 0,7) | −0,24 % | −0,45 % | +2,4 % | 46 % | +0,027 / −0,099 | 53 % | 190 |
| Note de rotation (tendance et cycle) | **Alléger** | −0,067 | +0,095 (t = 1,7) | +0,66 % | −0,39 % | +8,2 % | 44 % | +0,012 / +0,013 | 59 % | 198 |

Raisons des verdicts :
- Phase du cycle (rotation) — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,102).
- Momentum 12 mois — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,031), peu significatif hors échantillon (t = 0,7).
- Note de rotation (tendance et cycle) — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,067).

Note globale actuelle, par horizon :

| Horizon | IC moyen | t | Meilleurs | Pires | Indice | Réussite meilleurs | Réussite pires |
|---|---|---|---|---|---|---|---|
| 1 mois | +0,012 | 0,4 | +0,96 % | +0,70 % | +1,15 % | 45 % | 56 % |
| 3 mois | +0,012 | 0,3 | +3,19 % | +2,52 % | +3,57 % | 44 % | 60 % |
| 6 mois | +0,031 | 0,5 | +6,77 % | +5,96 % | +7,36 % | 42 % | 58 % |
| 12 mois | −0,046 | −0,7 | +12,36 % | +12,96 % | +14,89 % | 37 % | 55 % |

Phases reconstituées (mois) : Surchauffe 67, Reprise 51, Expansion sans inflation 44, Ralentissement inflationniste 39.

## Note actuelle contre note recalibrée

Poids réglés sur la première moitié de l'historique seulement, jugés sur la seconde. Une proposition n'est retenue que si la note recalibrée fait mieux hors échantillon (IC et écart après frais).

| Agent | Section | IC hors échantillon actuel → recalibré | Écart après frais actuel → recalibré | Retenue | Raison |
|---|---|---|---|---|---|
| pays | ponderations | −0,056 → −0,059 | +0,1 % → −1,2 % | non | pas d'amélioration hors échantillon (IC -0,056 → -0,059, écart après frais +0,1 → -1,2 %/an) : pondérations actuelles conservées |
| chef | poids → pays | −0,030 → −0,025 | +0,2 % → −0,4 % | non | pas d'amélioration hors échantillon (IC -0,030 → -0,025, écart après frais +0,2 → -0,4 %/an) : pondérations actuelles conservées |
| matieres_premieres | familles → metaux_precieux → ponderations | +0,002 → +0,042 | +11,0 % → +13,2 % | non | hors échantillon, IC +0,002 → +0,042 et écart après frais +11,0 → +13,2 %/an ; non proposée : ces pondérations ont déjà été recalibrées par le backtest de 2026-11 (proposition appliquée), pas de nouveau réglage sur presque les mêmes données avant 6 mois |
| matieres_premieres | familles → metaux_industriels → ponderations | +0,002 → +0,042 | +11,0 % → +13,2 % | non | hors échantillon, IC +0,002 → +0,042 et écart après frais +11,0 → +13,2 %/an ; non proposée : ces pondérations ont déjà été recalibrées par le backtest de 2026-11 (proposition appliquée), pas de nouveau réglage sur presque les mêmes données avant 6 mois |
| matieres_premieres | familles → energie → ponderations | +0,002 → +0,042 | +11,0 % → +13,2 % | non | hors échantillon, IC +0,002 → +0,042 et écart après frais +11,0 → +13,2 %/an ; non proposée : ces pondérations ont déjà été recalibrées par le backtest de 2026-11 (proposition appliquée), pas de nouveau réglage sur presque les mêmes données avant 6 mois |
| matieres_premieres | familles → agricoles → ponderations | +0,002 → +0,042 | +11,0 % → +13,2 % | non | hors échantillon, IC +0,002 → +0,042 et écart après frais +11,0 → +13,2 %/an ; non proposée : ces pondérations ont déjà été recalibrées par le backtest de 2026-11 (proposition appliquée), pas de nouveau réglage sur presque les mêmes données avant 6 mois |


## Entretien de la méthode (chef d'orchestre et trader)

Combinaisons en service (agents/chef/config.json → selections) rejugées hors échantillon avec les règles de ce rapport. Garde-fous : retrait seulement après deux mois « Non confirmée » de suite ; ajout seulement si la combinaison passe le seuil corrigé des essais sur l'apprentissage et bat l'indice et le momentum seul hors échantillon, une seule par trimestre ; aucun changement si le panier proposé (union des combinaisons) ne fait pas mieux hors échantillon.

### Matières premières

| Combinaison en service | Verdict | Écart à l'indice (hors échantillon) | Écart au momentum seul |
|---|---|---|---|
| Niveau historique + Positionnement CFTC | Prometteuse (non significative) | +6,3 pt/an | +11,3 pt/an |

Candidate à l'ajout : aucune (aucune combinaison retenue hors service).

**Recalibrage du mois : rien à modifier**

Non proposé :
- entreprises : combinaisons non évaluées ce mois-ci (lot non calculé)


## Non testables (faute d'historique)

- **Géopolitique** (géopolitique / chef d'orchestre) : pas d'historique gratuit et daté des événements tels qu'ils étaient connus (le score est construit à partir de dépêches et d'une lecture par Gemini).
- **Flux des ETF pays et sectoriels** (pays / chef d'orchestre) : pas d'historique gratuit du nombre de parts en circulation : l'agent l'accumule depuis sa mise en service (quelques mois seulement).
- **Guidance et révisions des estimations** (entreprises (dynamique des résultats)) : historique des estimations des analystes payant ; guidance extraite des 8-K par Gemini, non reproductible à l'identique sur 15 ans.
- **Textes rédigés par Gemini** (tous) : textes, sans valeur numérique à tester.
- **Activité réelle (données alternatives)** (données alternatives) : séries (Google Trends, satellites, trafic) sans historique homogène gratuit sur 10 ans.
- **Achats d'initiés (formulaires 4)** (initiés) : testable en principe (EDGAR depuis 2003), mais des centaines de milliers de formulaires à lire : non retenu pour tenir dans le temps de calcul d'un job GitHub ; option à ajouter en lot séparé.
- **Risque pays, contradicteur** (risque) : objections et paliers construits à partir de sources sans historique (actualité, écarts de crédit souverains payants) ; seul le régime calme / tension est reconstitué (VIX).
- **Hystérésis des verdicts** (chef d'orchestre) : règle quotidienne (3 jours de confirmation) : sans objet en rééquilibrage mensuel.

## Biais et limites

- **Biais du survivant** : l'univers est la liste actuelle (pays suivis, sociétés de l'agent entreprises). Les sociétés disparues, rachetées ou sorties de l'indice manquent, ce qui embellit surtout les signaux de qualité et de solidité (Z-score, F-score) et la performance absolue des paniers.
- **Sur-ajustement** : les poids recalibrés sont réglés sur la seule première moitié et retenus seulement s'ils font mieux sur la seconde ; le retrait vers les poids actuels limite les écarts. Un IC de 0,02 à 0,05 est habituel pour un signal utile ; au-delà de 0,10, se méfier d'une erreur de données.
- **Petits échantillons** : moins de 48 mois mesurés ou de 24 mois hors échantillon → « Données insuffisantes », sans conclusion. Les rendements à 6 et 12 mois se chevauchent d'un mois sur l'autre : la statistique t est corrigée (Newey-West).
- **Données révisées** : FMI, OCDE (inflation, indicateur avancé) publient des séries révisées, sans les millésimes d'origine ; un retard de publication est appliqué, mais une révision ultérieure peut subsister. Les comptes SEC sont, eux, datés par leur dépôt.
- **Approximations** : valorisation des pays par le rendement du dividende de l'ETF (le PER historique n'est pas gratuit), structure de la courbe par le portage des ETF à contrats, paliers de risque par le VIX.

## Sources

- FRED (CSV public) : 5 lecture(s) réussie(s), 0 en échec
- Yahoo Finance (yfinance) : 119 lecture(s) réussie(s), 0 en échec
- OCDE (indicateur avancé) : 2 lecture(s) réussie(s), 0 en échec
- OCDE (inflation) : 2 lecture(s) réussie(s), 0 en échec
- BRI (taux directeurs) : 1 lecture(s) réussie(s), 0 en échec
- FMI (croissance du PIB) : 1 lecture(s) réussie(s), 0 en échec
- CFTC (Commitments of Traders) : 1 lecture(s) réussie(s), 0 en échec
- EIA (fichiers historiques) : 3 lecture(s) réussie(s), 0 en échec

## En bref

1. **Ce qui anticipe** (« Garder », jugé hors échantillon) : Niveau historique (matières).
2. **Combinaisons** : 2 essais, confirmées après correction des essais multiples : aucune.
3. **Ce qui n'anticipe pas** (« Supprimer ») : Croissance du PIB — variation 6 mois (pays), Taux réel (pays), Indicateur avancé (OCDE) — variation 6 mois (pays), Inflation (pays), Note globale sans règle de prudence (pays), Devise sur 3 mois — variation 6 mois (pays), et 8 autres.
4. **Ce qui marche à l'envers**, nettement (t ≤ −2) : Indicateur avancé (OCDE) (pays), Devise sur 3 mois (pays).
5. **Momentum seul** (meilleurs 20 % sur 12 mois hors dernier mois), face à l'indice hors échantillon : pays −0,0 pt/an, matières −5,0 pt/an.
6. **Bat le momentum seul** (après frais, hors échantillon) : Note globale actuelle matières (+18,1 pt/an, non significatif), Note recalibrée matières (+20,8 pt/an, non significatif), combinaison Niveau historique + Positionnement CFTC (matières, +11,3 pt/an, non significatif).
7. **Ne bat pas le momentum seul** : Note globale actuelle pays (−5,6 pt/an, non significatif), Note recalibrée pays (−6,6 pt/an, non significatif), Score du chef d'orchestre pays (−4,1 pt/an, non significatif), Score recalibré pays (−4,7 pt/an, non significatif).
8. Bilan : sur 6 notes, 2 font mieux que le momentum seul hors échantillon : la règle sans analyse reste la référence à battre.
9. Prudence : univers actuel (biais du survivant), petits univers pour les pays et les matières, écarts souvent non significatifs.
10. **Recalibrage du mois : rien à modifier**.
