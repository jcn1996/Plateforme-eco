# Backtest des règles de notation — 2026-11

Rapport produit automatiquement par l'agent backtest (`agents/backtest/`, méthode : `agents/backtest/methode.md`). Rééquilibrage mensuel ; meilleurs 20 % contre pires 20 % et contre l'indice de référence ; coefficient d'information (IC, corrélation de rang entre le signal et la performance future) ; frais de transaction inclus dans l'écart annuel. Les verdicts se jugent hors échantillon (seconde moitié de l'historique).

**Rien n'est modifié automatiquement** : les nouvelles pondérations sont seulement proposées dans une pull request séparée.

## Synthèse

Alléger : 15 · Données insuffisantes : 4 · Garder : 1 · Supprimer : 20

## Pays

**Biais du survivant mesuré** : l'univers actuel, équipondéré et rejoué dans le passé, fait −3,6 pt/an par rapport à l'indice. Les pays suivis existent tous depuis le début : l'écart traduit surtout le poids des États-Unis dans l'indice, pas un biais du survivant ; les signaux se jugent entre pays.

Horizon de référence : 6 mois · indice : ACWI · séparation apprentissage / vérification : 2018-06-30 · période 2009-12 → 2026-11, 30 actifs.

| Signal | Verdict | IC apprentissage | IC hors échantillon | Meilleurs − pires (6 m) | Meilleurs − indice (6 m) | Écart après frais, hors échantillon (/an) | Réussite des meilleurs | IC calme / tension | Années positives | Mois |
|---|---|---|---|---|---|---|---|---|---|---|
| Momentum 12 mois | **Alléger** | +0,002 | +0,062 (t = 1,4) | +0,41 % | −1,65 % | +0,8 % | 43 % | +0,033 / +0,025 | 53 % | 197 |
| Valorisation relative | **Alléger** | −0,006 | +0,039 (t = 0,7) | +0,51 % | −1,45 % | +4,8 % | 40 % | +0,019 / +0,003 | 53 % | 196 |
| Indicateur avancé (OCDE) — variation 3 mois | **Alléger** | +0,082 | −0,058 (t = −1,4) | +0,96 % | −2,00 % | +8,6 % | 42 % | +0,028 / −0,041 | 47 % | 195 |
| Inflation — variation 3 mois | **Alléger** | −0,023 | +0,057 (t = 2,2) | +0,54 % | −1,98 % | +2,6 % | 39 % | +0,005 / +0,058 | 47 % | 195 |
| Taux réel — variation 3 mois | **Alléger** | −0,026 | +0,011 (t = 0,3) | −0,17 % | −2,28 % | −2,4 % | 39 % | −0,008 / −0,009 | 35 % | 195 |
| Inflation — variation 6 mois | **Alléger** | −0,051 | +0,029 (t = 1,1) | +0,08 % | −2,59 % | +0,7 % | 40 % | −0,031 / +0,066 | 41 % | 192 |
| Taux réel — variation 6 mois | **Alléger** | −0,030 | +0,019 (t = 0,5) | −0,45 % | −2,33 % | +1,2 % | 41 % | −0,005 / −0,007 | 41 % | 192 |
| Croissance du PIB | **Supprimer** | −0,082 | −0,039 (t = −1,0) | −2,52 % | −3,57 % | −5,4 % | 36 % | −0,096 / +0,070 | 39 % | 198 |
| Devise sur 3 mois | **Supprimer** | −0,028 | −0,068 (t = −2,4) | −2,35 % | −2,89 % | −12,7 % | 38 % | −0,038 / −0,081 | 28 % | 198 |
| Indicateur avancé (OCDE) | **Supprimer** | −0,162 | −0,162 (t = −4,5) | −5,49 % | −5,67 % | −3,8 % | 33 % | −0,194 / −0,038 | 11 % | 198 |
| Inflation | **Supprimer** | +0,038 | −0,061 (t = −1,4) | −0,55 % | −2,05 % | −3,1 % | 41 % | −0,012 / −0,001 | 50 % | 198 |
| Taux réel | **Supprimer** | −0,069 | −0,075 (t = −1,3) | −1,90 % | −2,41 % | −8,5 % | 38 % | −0,070 / −0,081 | 28 % | 198 |
| Devise sur 3 mois — variation 3 mois | **Supprimer** | +0,017 | −0,039 (t = −1,3) | −1,00 % | −2,40 % | −6,7 % | 41 % | −0,001 / −0,046 | 41 % | 195 |
| Valorisation relative — variation 3 mois | **Supprimer** | +0,015 | −0,009 (t = −0,3) | +0,14 % | −1,59 % | −3,1 % | 42 % | +0,001 / +0,010 | 47 % | 193 |
| Croissance du PIB — variation 6 mois | **Supprimer** | −0,040 | −0,083 (t = −1,5) | −1,44 % | −3,33 % | −1,5 % | 37 % | −0,107 / +0,116 | 47 % | 96 |
| Devise sur 3 mois — variation 6 mois | **Supprimer** | +0,032 | −0,053 (t = −1,7) | −0,90 % | −2,18 % | −10,6 % | 41 % | −0,009 / −0,015 | 59 % | 192 |
| Indicateur avancé (OCDE) — variation 6 mois | **Supprimer** | −0,004 | −0,073 (t = −1,8) | −0,82 % | −2,99 % | −3,6 % | 38 % | −0,045 / −0,010 | 47 % | 192 |
| Valorisation relative — variation 6 mois | **Supprimer** | +0,017 | −0,006 (t = −0,1) | −0,55 % | −1,86 % | +0,7 % | 40 % | −0,002 / +0,035 | 47 % | 190 |
| Croissance du PIB — variation 3 mois | **Données insuffisantes** | −0,022 | −0,036 (t = −1,1) | −0,56 % | −3,59 % | +2,9 % | 36 % | −0,089 / +0,237 | 53 % | 49 |
| Note globale actuelle | **Supprimer** | −0,080 | −0,060 (t = −1,3) | −1,83 % | −2,76 % | −0,1 % | 36 % | −0,081 / −0,027 | 28 % | 198 |
| Note globale sans règle de prudence | **Supprimer** | −0,081 | −0,058 (t = −1,3) | −1,79 % | −2,73 % | −0,7 % | 36 % | −0,082 / −0,024 | 33 % | 198 |
| Note recalibrée | **Supprimer** | −0,062 | −0,063 (t = −1,4) | −1,90 % | −2,97 % | −1,4 % | 36 % | −0,074 / −0,018 | 39 % | 198 |

Raisons des verdicts :
- Momentum 12 mois — Alléger : signal faible ou instable : peu significatif hors échantillon (t = 1,4).
- Valorisation relative — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,006), peu significatif hors échantillon (t = 0,7).
- Indicateur avancé (OCDE) — variation 3 mois — Alléger : signal faible ou instable : IC hors échantillon faible (−0,058).
- Inflation — variation 3 mois — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,023).
- Taux réel — variation 3 mois — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,026), IC hors échantillon faible (+0,011), écart effacé par les frais (−2,4 %/an).
- Inflation — variation 6 mois — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,051), IC hors échantillon faible (+0,029).
- Taux réel — variation 6 mois — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,030), IC hors échantillon faible (+0,019).
- Croissance du PIB — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,061 sur tout l'historique, −0,039 hors échantillon.
- Devise sur 3 mois — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,047 sur tout l'historique, −0,068 hors échantillon.
- Indicateur avancé (OCDE) — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,162 sur tout l'historique, −0,162 hors échantillon.
- Inflation — Supprimer : aucun pouvoir prédictif : IC −0,009 sur tout l'historique, −0,061 hors échantillon.
- Taux réel — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,072 sur tout l'historique, −0,075 hors échantillon.
- Devise sur 3 mois — variation 3 mois — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,010 sur tout l'historique, −0,039 hors échantillon.
- Valorisation relative — variation 3 mois — Supprimer : aucun pouvoir prédictif : IC +0,003 sur tout l'historique, −0,009 hors échantillon.
- Croissance du PIB — variation 6 mois — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,061 sur tout l'historique, −0,083 hors échantillon.
- Devise sur 3 mois — variation 6 mois — Supprimer : aucun pouvoir prédictif : IC −0,010 sur tout l'historique, −0,053 hors échantillon.
- Indicateur avancé (OCDE) — variation 6 mois — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,038 sur tout l'historique, −0,073 hors échantillon.
- Valorisation relative — variation 6 mois — Supprimer : aucun pouvoir prédictif : IC +0,005 sur tout l'historique, −0,006 hors échantillon.
- Croissance du PIB — variation 3 mois — Données insuffisantes : 49 mois mesurés dont 23 hors échantillon, 30 actifs en moyenne : pas de conclusion (minimum 48 mois, 24 hors échantillon, 8 actifs).
- Note globale actuelle — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,070 sur tout l'historique, −0,060 hors échantillon.
- Note globale sans règle de prudence — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,070 sur tout l'historique, −0,058 hors échantillon.
- Note recalibrée — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,062 sur tout l'historique, −0,063 hors échantillon.

### Cible et comparaison au « momentum seul »

Référence « momentum seul » (meilleurs 20 % sur 12 mois hors dernier mois, rééquilibrage mensuel, frais compris) hors échantillon : +10,8 %/an, soit −0,2 pt/an face à l'indice (+10,9 %/an) ; ses actifs retenus battent l'indice 45 % du temps à 3 mois, 43 % à 6 mois (gain / perte 0,80).

| Signal | Battent l'indice à 3 m | à 6 m | Gain / perte à 3 m | à 6 m | Panier − indice (/an, hors éch.) | Panier − momentum seul (/an, hors éch.) |
|---|---|---|---|---|---|---|
| **Note globale actuelle** | 40 % | 36 % | 0,94 | 0,85 | −5,7 pt | −5,5 pt |
| **Note recalibrée** | 41 % | 36 % | 0,88 | 0,82 | −6,8 pt | −6,6 pt |
| Valorisation relative | 44 % | 40 % | 1,07 | 1,06 | +0,6 pt | +0,8 pt |
| Momentum 12 mois | 46 % | 43 % | 0,98 | 0,94 | +0,2 pt | +0,4 pt |
| Indicateur avancé (OCDE) — variation 3 mois | 45 % | 42 % | 1,00 | 0,88 | −0,8 pt | −0,7 pt |
| Croissance du PIB — variation 3 mois | 40 % | 36 % | 0,79 | 0,74 | −1,9 pt | −1,7 pt |
| Inflation — variation 3 mois | 44 % | 39 % | 1,00 | 0,99 | −2,5 pt | −2,3 pt |
| Valorisation relative — variation 6 mois | 45 % | 40 % | 1,02 | 0,98 | −2,6 pt | −2,5 pt |
| Taux réel — variation 6 mois | 44 % | 41 % | 0,97 | 0,88 | −2,8 pt | −2,6 pt |
| Inflation — variation 6 mois | 44 % | 40 % | 0,93 | 0,86 | −3,4 pt | −3,2 pt |
| Inflation | 46 % | 41 % | 0,87 | 0,90 | −4,4 pt | −4,2 pt |
| Croissance du PIB — variation 6 mois | 39 % | 37 % | 0,82 | 0,79 | −5,4 pt | −5,2 pt |
| Taux réel — variation 3 mois | 42 % | 39 % | 1,03 | 0,93 | −5,5 pt | −5,3 pt |
| Note globale sans règle de prudence | 40 % | 36 % | 0,93 | 0,86 | −5,7 pt | −5,5 pt |
| Devise sur 3 mois — variation 3 mois | 44 % | 41 % | 0,84 | 0,83 | −6,5 pt | −6,3 pt |
| Valorisation relative — variation 3 mois | 44 % | 42 % | 1,01 | 0,99 | −6,9 pt | −6,7 pt |
| Devise sur 3 mois — variation 6 mois | 44 % | 41 % | 0,88 | 0,86 | −6,9 pt | −6,7 pt |
| Taux réel | 42 % | 38 % | 0,98 | 0,93 | −6,9 pt | −6,7 pt |
| Croissance du PIB | 40 % | 36 % | 0,88 | 0,85 | −7,4 pt | −7,2 pt |
| Devise sur 3 mois | 43 % | 38 % | 0,79 | 0,78 | −9,0 pt | −8,8 pt |
| Indicateur avancé (OCDE) — variation 6 mois | 42 % | 38 % | 0,91 | 0,83 | −9,1 pt | −8,9 pt |
| Indicateur avancé (OCDE) | 34 % | 33 % | 0,79 | 0,54 | −10,9 pt | −10,8 pt |

Gain / perte : gain moyen des actifs retenus qui battent l'indice ÷ perte moyenne de ceux qui font moins bien (au-dessus de 1, les gagnants gagnent plus que les perdants ne perdent).

### Combinaisons de signaux

Règle : actif retenu s'il est dans les meilleurs 30 % sur chaque signal combiné. Candidats (2) : Indicateur avancé (OCDE) — variation 3 mois, Momentum 12 mois. 1 paires et triplets essayés, classés sur l'apprentissage seulement ; seuil de Bonferroni pour 1 essais : t ≥ 1,64 (0 combinaison(s) le franchissent sur l'apprentissage). Les 0 meilleures sont jugées hors échantillon, avec une correction de Holm (seuil 0,05).

Aucune combinaison testable (pas assez de candidats ou d'actifs retenus).

Note globale actuelle, par horizon :

| Horizon | IC moyen | t | Meilleurs | Pires | Indice | Réussite meilleurs | Réussite pires |
|---|---|---|---|---|---|---|---|
| 1 mois | −0,019 | −1,4 | +0,49 % | +0,68 % | +0,88 % | 43 % | 54 % |
| 3 mois | −0,043 | −2,1 | +1,52 % | +2,17 % | +2,72 % | 40 % | 54 % |
| 6 mois | −0,070 | −2,5 | +2,78 % | +4,61 % | +5,54 % | 36 % | 55 % |
| 12 mois | −0,082 | −2,0 | +5,83 % | +9,72 % | +11,41 % | 31 % | 60 % |

## Chef d'orchestre (rejoué sur les pays)

Familles reconstituées : fondamentaux, valorisation, tendance, cycle ; les familles sans historique (flux, risque, géopolitique, dynamique des résultats) sont retirées et les poids renormalisés. Régime de marché (VIX) → palier Calme ou Tension pour les multiplicateurs de poids.

Horizon de référence : 6 mois · indice : ACWI · séparation apprentissage / vérification : 2018-06-30 · période 2009-12 → 2026-11, 30 actifs.

| Signal | Verdict | IC apprentissage | IC hors échantillon | Meilleurs − pires (6 m) | Meilleurs − indice (6 m) | Écart après frais, hors échantillon (/an) | Réussite des meilleurs | IC calme / tension | Années positives | Mois |
|---|---|---|---|---|---|---|---|---|---|---|
| Famille Tendance | **Alléger** | +0,002 | +0,062 (t = 1,4) | +0,41 % | −1,65 % | +0,8 % | 43 % | +0,033 / +0,025 | 53 % | 197 |
| Famille Valorisation | **Alléger** | −0,006 | +0,039 (t = 0,7) | +0,51 % | −1,45 % | +4,8 % | 40 % | +0,019 / +0,003 | 53 % | 196 |
| Famille Cycle | **Supprimer** | −0,058 | −0,056 (t = −1,1) | −1,08 % | −2,68 % | −6,3 % | 35 % | −0,043 / −0,109 | 35 % | 194 |
| Famille Fondamentaux | **Supprimer** | −0,127 | −0,137 (t = −3,4) | −4,33 % | −4,17 % | −7,7 % | 34 % | −0,146 / −0,079 | 22 % | 198 |
| Score du chef d'orchestre | **Supprimer** | −0,083 | −0,031 (t = −0,7) | −2,04 % | −3,00 % | +0,1 % | 36 % | −0,059 / −0,056 | 35 % | 197 |
| Familles équipondérées | **Supprimer** | −0,085 | −0,012 (t = −0,3) | −1,10 % | −2,42 % | +1,3 % | 38 % | −0,047 / −0,060 | 33 % | 198 |
| Score recalibré | **Supprimer** | −0,086 | −0,027 (t = −0,6) | −1,98 % | −2,80 % | −0,6 % | 38 % | −0,055 / −0,069 | 33 % | 198 |

Raisons des verdicts :
- Famille Tendance — Alléger : signal faible ou instable : peu significatif hors échantillon (t = 1,4).
- Famille Valorisation — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,006), peu significatif hors échantillon (t = 0,7).
- Famille Cycle — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,057 sur tout l'historique, −0,056 hors échantillon.
- Famille Fondamentaux — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,132 sur tout l'historique, −0,137 hors échantillon.
- Score du chef d'orchestre — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,058 sur tout l'historique, −0,031 hors échantillon.
- Familles équipondérées — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,050 sur tout l'historique, −0,012 hors échantillon.
- Score recalibré — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,058 sur tout l'historique, −0,027 hors échantillon.

### Cible et comparaison au « momentum seul »

Référence « momentum seul » (meilleurs 20 % sur 12 mois hors dernier mois, rééquilibrage mensuel, frais compris) hors échantillon : +10,8 %/an, soit −0,2 pt/an face à l'indice (+10,9 %/an) ; ses actifs retenus battent l'indice 45 % du temps à 3 mois, 43 % à 6 mois (gain / perte 0,80).

| Signal | Battent l'indice à 3 m | à 6 m | Gain / perte à 3 m | à 6 m | Panier − indice (/an, hors éch.) | Panier − momentum seul (/an, hors éch.) |
|---|---|---|---|---|---|---|
| **Score du chef d'orchestre** | 42 % | 36 % | 0,89 | 0,87 | −4,2 pt | −4,0 pt |
| **Score recalibré** | 42 % | 38 % | 0,92 | 0,86 | −4,8 pt | −4,6 pt |
| Famille Valorisation | 44 % | 40 % | 1,07 | 1,06 | +0,6 pt | +0,8 pt |
| Famille Tendance | 46 % | 43 % | 0,98 | 0,94 | +0,2 pt | +0,4 pt |
| Familles équipondérées | 42 % | 38 % | 0,96 | 0,92 | −4,5 pt | −4,3 pt |
| Famille Fondamentaux | 39 % | 34 % | 0,84 | 0,78 | −9,8 pt | −9,6 pt |
| Famille Cycle | 39 % | 35 % | 0,99 | 0,98 | −9,8 pt | −9,6 pt |

Gain / perte : gain moyen des actifs retenus qui battent l'indice ÷ perte moyenne de ceux qui font moins bien (au-dessus de 1, les gagnants gagnent plus que les perdants ne perdent).

### Règles testées

- **Seuils des verdicts** (6 mois) : Renforcer fortement −2,83 pt (400 cas, réussite 36 %) ; Renforcer −2,31 pt (1804 cas, réussite 41 %) ; Neutre −1,62 pt (2743 cas, réussite 44 %) ; Alléger −0,23 pt (589 cas, réussite 55 %) ; Éviter +1,15 pt (177 cas, réussite 48 %). Verdicts **non ordonnés** : les seuils ne séparent pas nettement les pays.
- **Conviction** (verdicts positifs) : forte : réussite 39 %, −2,26 pt (569 cas) ; moyenne : réussite 41 %, −2,22 pt (1290 cas) ; faible : réussite 39 %, −3,31 pt (345 cas).
- **Groupes concordants** (seuil actuel : 3 pour « forte », 2 pour « moyenne ») : 1 groupe(s) 39 % (241) ; 2 groupe(s) 40 % (1224) ; 3 groupe(s) 41 % (637) ; 4 groupe(s) 31 % (102).
- **Suivi de tendance** : tendances fortes saines −1,76 pt (794 cas), tendances fortes en excès −2,58 pt (524 cas), autres pays −1,58 pt (4395 cas). Les tendances fortes saines **n'ont pas mieux fini** que les autres pays sur cet horizon.
- **Concentration du trader, ancienne méthode** (cœur pays, plafond 15 % par ligne, règle d'alors : 12 lignes au plus ; hors échantillon) : 4 lignes +4,6 %/an, Sharpe 0,22, perte max −22 % ; 6 lignes +4,9 %/an, Sharpe 0,17, perte max −33 % ; 8 lignes +5,1 %/an, Sharpe 0,17, perte max −35 % ; 12 lignes +5,3 %/an, Sharpe 0,19, perte max −34 % ; 15 lignes +5,5 %/an, Sharpe 0,19, perte max −34 % ; toutes lignes +5,5 %/an, Sharpe 0,20, perte max −34 % ; pays équipondérés +7,9 %/an ; indice +10,9 %/an.

## Entreprises

Lot non calculé (source indisponible ou erreur : voir le journal du workflow).

## Matières premières

Horizon de référence : 3 mois · indice : moyenne équipondérée de l'univers · séparation apprentissage / vérification : 2018-06-30 · période 2009-12 → 2026-11, 17 actifs.

| Signal | Verdict | IC apprentissage | IC hors échantillon | Meilleurs − pires (3 m) | Meilleurs − indice (3 m) | Écart après frais, hors échantillon (/an) | Réussite des meilleurs | IC calme / tension | Années positives | Mois |
|---|---|---|---|---|---|---|---|---|---|---|
| Niveau historique | **Garder** | +0,119 | +0,145 (t = 3,0) | +5,48 % | +3,10 % | +27,1 % | 54 % | +0,098 / +0,291 | 77 % | 152 |
| Positionnement CFTC | **Alléger** | +0,066 | −0,039 (t = −0,9) | +0,02 % | −0,52 % | −2,1 % | 46 % | −0,004 / +0,088 | 56 % | 201 |
| Positionnement CFTC — variation 6 mois | **Alléger** | −0,054 | +0,018 (t = 0,5) | −0,21 % | −0,73 % | −2,2 % | 46 % | −0,004 / −0,071 | 53 % | 195 |
| Structure de la courbe (portage) | **Supprimer** | +0,011 | −0,001 (t = −0,0) | −0,70 % | −1,73 % | −19,6 % | 44 % | +0,013 / −0,035 | 50 % | 177 |
| Tendance | **Supprimer** | −0,065 | −0,032 (t = −0,6) | −1,94 % | +0,12 % | −3,0 % | 45 % | −0,027 / −0,136 | 44 % | 201 |
| Positionnement CFTC — variation 3 mois | **Supprimer** | −0,096 | −0,021 (t = −0,6) | −1,68 % | −1,57 % | −12,3 % | 41 % | −0,053 / −0,083 | 41 % | 198 |
| Stocks EIA | **Données insuffisantes** | n. d. | n. d. (t = n. d.) | n. d. | n. d. | n. d. | n. d. | n. d. / n. d. | n. d. | 0 |
| Stocks EIA — variation 3 mois | **Données insuffisantes** | n. d. | n. d. (t = n. d.) | n. d. | n. d. | n. d. | n. d. | n. d. / n. d. | n. d. | 0 |
| Stocks EIA — variation 6 mois | **Données insuffisantes** | n. d. | n. d. (t = n. d.) | n. d. | n. d. | n. d. | n. d. | n. d. / n. d. | n. d. | 0 |
| Note globale actuelle | **Alléger** | +0,018 | +0,000 (t = 0,0) | +0,15 % | +1,53 % | +10,7 % | 48 % | −0,004 / +0,060 | 44 % | 201 |
| Note recalibrée | **Alléger** | +0,025 | +0,039 (t = 0,9) | +1,47 % | +2,53 % | +12,5 % | 52 % | +0,004 / +0,141 | 50 % | 201 |

Raisons des verdicts :
- Niveau historique — Garder : prédictif dans les deux moitiés (IC +0,119 puis +0,145 hors échantillon, t = 3,0), écart meilleurs − pires de +27,1 %/an après frais hors échantillon.
- Positionnement CFTC — Alléger : signal faible ou instable : IC hors échantillon faible (−0,039), écart effacé par les frais (−2,1 %/an).
- Positionnement CFTC — variation 6 mois — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,054), IC hors échantillon faible (+0,018), écart effacé par les frais (−2,2 %/an).
- Structure de la courbe (portage) — Supprimer : aucun pouvoir prédictif : IC +0,004 sur tout l'historique, −0,001 hors échantillon.
- Tendance — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,049 sur tout l'historique, −0,032 hors échantillon.
- Positionnement CFTC — variation 3 mois — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,059 sur tout l'historique, −0,021 hors échantillon.
- Stocks EIA — Données insuffisantes : 0 mois mesurés dont 0 hors échantillon, 3 actifs en moyenne : pas de conclusion (minimum 48 mois, 24 hors échantillon, 8 actifs).
- Stocks EIA — variation 3 mois — Données insuffisantes : 0 mois mesurés dont 0 hors échantillon, 3 actifs en moyenne : pas de conclusion (minimum 48 mois, 24 hors échantillon, 8 actifs).
- Stocks EIA — variation 6 mois — Données insuffisantes : 0 mois mesurés dont 0 hors échantillon, 3 actifs en moyenne : pas de conclusion (minimum 48 mois, 24 hors échantillon, 8 actifs).
- Note globale actuelle — Alléger : signal faible ou instable : IC hors échantillon faible (+0,000).
- Note recalibrée — Alléger : signal faible ou instable : peu significatif hors échantillon (t = 0,9).

### Cible et comparaison au « momentum seul »

Référence « momentum seul » (meilleurs 20 % sur 12 mois hors dernier mois, rééquilibrage mensuel, frais compris) hors échantillon : +8,0 %/an, soit −5,0 pt/an face à l'indice (+13,0 %/an) ; ses actifs retenus battent l'indice 46 % du temps à 3 mois, 45 % à 6 mois (gain / perte 1,39).

| Signal | Battent l'indice à 3 m | à 6 m | Gain / perte à 3 m | à 6 m | Panier − indice (/an, hors éch.) | Panier − momentum seul (/an, hors éch.) |
|---|---|---|---|---|---|---|
| **Note globale actuelle** | 48 % | 47 % | 1,43 | 1,61 | +13,1 pt | +18,1 pt |
| **Note recalibrée** | 52 % | 49 % | 1,50 | 1,65 | +15,3 pt | +20,3 pt |
| Niveau historique | 54 % | 58 % | 1,70 | 1,44 | +15,4 pt | +20,4 pt |
| Tendance | 45 % | 46 % | 1,26 | 1,27 | +1,7 pt | +6,7 pt |
| Stocks EIA — variation 3 mois | n. d. | n. d. | n. d. | n. d. | +1,4 pt | +6,4 pt |
| Stocks EIA | n. d. | n. d. | n. d. | n. d. | −3,8 pt | +1,2 pt |
| Positionnement CFTC — variation 6 mois | 46 % | 47 % | 1,02 | 1,14 | −5,6 pt | −0,7 pt |
| Positionnement CFTC | 46 % | 45 % | 1,05 | 1,04 | −5,7 pt | −0,7 pt |
| Positionnement CFTC — variation 3 mois | 41 % | 46 % | 1,00 | 1,07 | −10,8 pt | −5,8 pt |
| Stocks EIA — variation 6 mois | n. d. | n. d. | n. d. | n. d. | −13,2 pt | −8,2 pt |
| Structure de la courbe (portage) | 44 % | 38 % | 0,89 | 1,02 | −25,1 pt | −20,2 pt |

Gain / perte : gain moyen des actifs retenus qui battent l'indice ÷ perte moyenne de ceux qui font moins bien (au-dessus de 1, les gagnants gagnent plus que les perdants ne perdent).

### Combinaisons de signaux

Règle : actif retenu s'il est dans les meilleurs 30 % sur chaque signal combiné. Candidats (2) : Niveau historique, Positionnement CFTC. 1 paires et triplets essayés, classés sur l'apprentissage seulement ; seuil de Bonferroni pour 1 essais : t ≥ 1,64 (1 combinaison(s) le franchissent sur l'apprentissage). Les 1 meilleures sont jugées hors échantillon, avec une correction de Holm (seuil 0,05).

| Combinaison | Verdict | t apprentissage | Panier − indice (/an, hors éch.) | Panier − momentum seul | p corrigée | Battent l'indice 3 m / 6 m | Gain / perte 3 m / 6 m | Actifs retenus |
|---|---|---|---|---|---|---|---|---|
| Niveau historique + Positionnement CFTC | **Prometteuse (non significative)** | 1,7 | +6,0 pt | +11,0 pt | 0,121 | 48 % / 54 % | 1,50 / 1,31 | 2,6 (76 % des mois) |

Note globale actuelle, par horizon :

| Horizon | IC moyen | t | Meilleurs | Pires | Indice | Réussite meilleurs | Réussite pires |
|---|---|---|---|---|---|---|---|
| 1 mois | +0,008 | 0,4 | +1,43 % | +0,98 % | +0,65 % | 51 % | 48 % |
| 3 mois | +0,009 | 0,3 | +3,62 % | +3,47 % | +2,09 % | 48 % | 48 % |
| 6 mois | −0,020 | −0,5 | +7,14 % | +8,03 % | +4,21 % | 47 % | 47 % |
| 12 mois | −0,033 | −0,5 | +14,54 % | +14,53 % | +8,37 % | 44 % | 49 % |

## Secteurs (États-Unis)

Horizon de référence : 3 mois · indice : SPY · séparation apprentissage / vérification : 2018-08-31 · période 2009-12 → 2026-11, 10 actifs.

| Signal | Verdict | IC apprentissage | IC hors échantillon | Meilleurs − pires (3 m) | Meilleurs − indice (3 m) | Écart après frais, hors échantillon (/an) | Réussite des meilleurs | IC calme / tension | Années positives | Mois |
|---|---|---|---|---|---|---|---|---|---|---|
| Phase du cycle (rotation) | **Alléger** | −0,104 | +0,163 (t = 2,9) | +1,11 % | −0,28 % | +10,6 % | 42 % | −0,001 / +0,133 | 65 % | 197 |
| Momentum 12 mois | **Alléger** | −0,031 | +0,012 (t = 0,3) | −0,52 % | −0,71 % | +1,7 % | 42 % | +0,022 / −0,144 | 53 % | 189 |
| Note de rotation (tendance et cycle) | **Alléger** | −0,069 | +0,096 (t = 1,9) | +0,85 % | −0,35 % | +11,9 % | 43 % | +0,016 / −0,008 | 65 % | 197 |

Raisons des verdicts :
- Phase du cycle (rotation) — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,104).
- Momentum 12 mois — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,031), IC hors échantillon faible (+0,012).
- Note de rotation (tendance et cycle) — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,069).

Note globale actuelle, par horizon :

| Horizon | IC moyen | t | Meilleurs | Pires | Indice | Réussite meilleurs | Réussite pires |
|---|---|---|---|---|---|---|---|
| 1 mois | +0,012 | 0,4 | +1,04 % | +0,63 % | +1,15 % | 45 % | 58 % |
| 3 mois | +0,011 | 0,2 | +3,26 % | +2,41 % | +3,61 % | 43 % | 60 % |
| 6 mois | +0,020 | 0,3 | +6,57 % | +5,68 % | +7,40 % | 40 % | 59 % |
| 12 mois | −0,053 | −0,9 | +12,32 % | +12,55 % | +14,92 % | 35 % | 56 % |

Phases reconstituées (mois) : Surchauffe 66, Reprise 51, Expansion sans inflation 44, Ralentissement inflationniste 39.

## Note actuelle contre note recalibrée

Poids réglés sur la première moitié de l'historique seulement, jugés sur la seconde. Une proposition n'est retenue que si la note recalibrée fait mieux hors échantillon (IC et écart après frais).

| Agent | Section | IC hors échantillon actuel → recalibré | Écart après frais actuel → recalibré | Retenue | Raison |
|---|---|---|---|---|---|
| pays | ponderations | −0,060 → −0,063 | −0,1 % → −1,4 % | non | pas d'amélioration hors échantillon (IC -0,060 → -0,063, écart après frais -0,1 → -1,4 %/an) : pondérations actuelles conservées |
| chef | poids → pays | −0,031 → −0,027 | +0,1 % → −0,6 % | non | pas d'amélioration hors échantillon (IC -0,031 → -0,027, écart après frais +0,1 → -0,6 %/an) : pondérations actuelles conservées |
| matieres_premieres | familles → metaux_precieux → ponderations | +0,000 → +0,039 | +10,7 % → +12,5 % | non | hors échantillon, IC +0,000 → +0,039 et écart après frais +10,7 → +12,5 %/an ; non proposée : ces pondérations ont déjà été recalibrées par le backtest de 2026-11 (proposition appliquée), pas de nouveau réglage sur presque les mêmes données avant 6 mois |
| matieres_premieres | familles → metaux_industriels → ponderations | +0,000 → +0,039 | +10,7 % → +12,5 % | non | hors échantillon, IC +0,000 → +0,039 et écart après frais +10,7 → +12,5 %/an ; non proposée : ces pondérations ont déjà été recalibrées par le backtest de 2026-11 (proposition appliquée), pas de nouveau réglage sur presque les mêmes données avant 6 mois |
| matieres_premieres | familles → energie → ponderations | +0,000 → +0,039 | +10,7 % → +12,5 % | non | hors échantillon, IC +0,000 → +0,039 et écart après frais +10,7 → +12,5 %/an ; non proposée : ces pondérations ont déjà été recalibrées par le backtest de 2026-11 (proposition appliquée), pas de nouveau réglage sur presque les mêmes données avant 6 mois |
| matieres_premieres | familles → agricoles → ponderations | +0,000 → +0,039 | +10,7 % → +12,5 % | non | hors échantillon, IC +0,000 → +0,039 et écart après frais +10,7 → +12,5 %/an ; non proposée : ces pondérations ont déjà été recalibrées par le backtest de 2026-11 (proposition appliquée), pas de nouveau réglage sur presque les mêmes données avant 6 mois |


## Entretien de la méthode (chef d'orchestre et trader)

Combinaisons en service (agents/chef/config.json → selections) rejugées hors échantillon avec les règles de ce rapport. Garde-fous : retrait seulement après deux mois « Non confirmée » de suite ; ajout seulement si la combinaison passe le seuil corrigé des essais sur l'apprentissage et bat l'indice et le momentum seul hors échantillon, une seule par trimestre ; aucun changement si le panier proposé (union des combinaisons) ne fait pas mieux hors échantillon.

### Matières premières

| Combinaison en service | Verdict | Écart à l'indice (hors échantillon) | Écart au momentum seul |
|---|---|---|---|
| Niveau historique + Positionnement CFTC | Prometteuse (non significative) | +6,0 pt/an | +11,0 pt/an |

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
- Yahoo Finance (yfinance) : 118 lecture(s) réussie(s), 1 en échec (XLC : 'XLC')
- OCDE (indicateur avancé) : 2 lecture(s) réussie(s), 0 en échec
- OCDE (inflation) : 2 lecture(s) réussie(s), 0 en échec
- BRI (taux directeurs) : 1 lecture(s) réussie(s), 0 en échec
- FMI (croissance du PIB) : 1 lecture(s) réussie(s), 0 en échec
- CFTC (Commitments of Traders) : 1 lecture(s) réussie(s), 0 en échec
- EIA (fichiers historiques) : 3 lecture(s) réussie(s), 0 en échec

## En bref

1. **Ce qui anticipe** (« Garder », jugé hors échantillon) : Niveau historique (matières).
2. **Combinaisons** : 2 essais, confirmées après correction des essais multiples : aucune.
3. **Ce qui n'anticipe pas** (« Supprimer ») : Croissance du PIB — variation 6 mois (pays), Taux réel (pays), Indicateur avancé (OCDE) — variation 6 mois (pays), Inflation (pays), Note globale sans règle de prudence (pays), Devise sur 3 mois — variation 6 mois (pays), et 7 autres.
4. **Ce qui marche à l'envers**, nettement (t ≤ −2) : Indicateur avancé (OCDE) (pays), Devise sur 3 mois (pays).
5. **Momentum seul** (meilleurs 20 % sur 12 mois hors dernier mois), face à l'indice hors échantillon : pays −0,2 pt/an, matières −5,0 pt/an.
6. **Bat le momentum seul** (après frais, hors échantillon) : Note globale actuelle matières (+18,1 pt/an, non significatif), Note recalibrée matières (+20,3 pt/an, non significatif), combinaison Niveau historique + Positionnement CFTC (matières, +11,0 pt/an, non significatif).
7. **Ne bat pas le momentum seul** : Note globale actuelle pays (−5,5 pt/an, non significatif), Note recalibrée pays (−6,6 pt/an, non significatif), Score du chef d'orchestre pays (−4,0 pt/an, non significatif), Score recalibré pays (−4,6 pt/an, non significatif).
8. Bilan : sur 6 notes, 2 font mieux que le momentum seul hors échantillon : la règle sans analyse reste la référence à battre.
9. Prudence : univers actuel (biais du survivant), petits univers pour les pays et les matières, écarts souvent non significatifs.
10. **Recalibrage du mois : rien à modifier**.
