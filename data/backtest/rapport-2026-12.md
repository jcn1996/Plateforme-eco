# Backtest des règles de notation — 2026-12

Rapport produit automatiquement par l'agent backtest (`agents/backtest/`, méthode : `agents/backtest/methode.md`). Rééquilibrage mensuel ; meilleurs 20 % contre pires 20 % et contre l'indice de référence ; coefficient d'information (IC, corrélation de rang entre le signal et la performance future) ; frais de transaction inclus dans l'écart annuel. Les verdicts se jugent hors échantillon (seconde moitié de l'historique).

**Rien n'est modifié automatiquement** : les nouvelles pondérations sont seulement proposées dans une pull request séparée.

## Synthèse

Alléger : 37 · Données insuffisantes : 3 · Garder : 3 · Supprimer : 28

## Pays

**Biais du survivant mesuré** : l'univers actuel, équipondéré et rejoué dans le passé, fait −3,5 pt/an par rapport à l'indice. Les pays suivis existent tous depuis le début : l'écart traduit surtout le poids des États-Unis dans l'indice, pas un biais du survivant ; les signaux se jugent entre pays.

Horizon de référence : 6 mois · indice : ACWI · séparation apprentissage / vérification : 2018-06-30 · période 2009-12 → 2026-12, 29 actifs.

| Signal | Verdict | IC apprentissage | IC hors échantillon | Meilleurs − pires (6 m) | Meilleurs − indice (6 m) | Écart après frais, hors échantillon (/an) | Réussite des meilleurs | IC calme / tension | Années positives | Mois |
|---|---|---|---|---|---|---|---|---|---|---|
| Momentum 12 mois | **Alléger** | −0,000 | +0,062 (t = 1,3) | +0,11 % | −1,60 % | +2,1 % | 43 % | +0,029 / +0,030 | 47 % | 198 |
| Valorisation relative | **Alléger** | −0,003 | +0,026 (t = 0,5) | +0,11 % | −1,74 % | +4,7 % | 39 % | +0,009 / +0,018 | 53 % | 197 |
| Indicateur avancé (OCDE) — variation 3 mois | **Alléger** | +0,081 | −0,055 (t = −1,3) | +1,00 % | −2,00 % | +9,4 % | 42 % | +0,029 / −0,046 | 47 % | 196 |
| Inflation — variation 3 mois | **Alléger** | −0,003 | +0,056 (t = 2,4) | +0,83 % | −1,78 % | +4,4 % | 40 % | +0,017 / +0,062 | 59 % | 196 |
| Taux réel — variation 3 mois | **Alléger** | −0,025 | +0,015 (t = 0,5) | +0,07 % | −2,10 % | −1,0 % | 39 % | −0,009 / +0,011 | 41 % | 196 |
| Inflation — variation 6 mois | **Alléger** | −0,038 | +0,022 (t = 0,9) | +0,19 % | −2,38 % | +0,3 % | 40 % | −0,024 / +0,055 | 47 % | 193 |
| Taux réel — variation 6 mois | **Alléger** | −0,022 | +0,021 (t = 0,6) | −0,50 % | −2,35 % | +0,8 % | 41 % | −0,002 / +0,008 | 47 % | 193 |
| Croissance du PIB | **Supprimer** | −0,075 | −0,037 (t = −0,9) | −2,36 % | −3,26 % | −5,2 % | 36 % | −0,093 / +0,085 | 39 % | 199 |
| Devise sur 3 mois | **Supprimer** | −0,030 | −0,072 (t = −2,6) | −2,54 % | −2,81 % | −15,7 % | 38 % | −0,042 / −0,083 | 28 % | 199 |
| Indicateur avancé (OCDE) | **Supprimer** | −0,161 | −0,151 (t = −4,2) | −5,47 % | −5,71 % | −3,4 % | 33 % | −0,188 / −0,035 | 17 % | 199 |
| Inflation | **Supprimer** | +0,056 | −0,047 (t = −1,0) | +0,15 % | −1,51 % | −4,1 % | 42 % | +0,012 / −0,016 | 61 % | 199 |
| Taux réel | **Supprimer** | −0,058 | −0,063 (t = −1,1) | −1,91 % | −2,45 % | −7,0 % | 38 % | −0,056 / −0,076 | 28 % | 199 |
| Croissance du PIB — variation 3 mois | **Supprimer** | −0,023 | −0,039 (t = −1,0) | +0,83 % | −2,85 % | +3,4 % | 37 % | −0,094 / +0,256 | 41 % | 50 |
| Devise sur 3 mois — variation 3 mois | **Supprimer** | +0,013 | −0,036 (t = −1,3) | −1,28 % | −2,60 % | −7,2 % | 40 % | −0,003 / −0,043 | 53 % | 196 |
| Valorisation relative — variation 3 mois | **Supprimer** | +0,010 | −0,006 (t = −0,2) | +0,17 % | −1,18 % | −2,8 % | 44 % | −0,001 / +0,016 | 47 % | 194 |
| Croissance du PIB — variation 6 mois | **Supprimer** | −0,030 | −0,070 (t = −1,2) | −0,06 % | −2,39 % | −0,2 % | 40 % | −0,103 / +0,156 | 41 % | 97 |
| Devise sur 3 mois — variation 6 mois | **Supprimer** | +0,027 | −0,052 (t = −1,8) | −0,78 % | −1,96 % | −11,2 % | 41 % | −0,012 / −0,012 | 47 % | 193 |
| Indicateur avancé (OCDE) — variation 6 mois | **Supprimer** | −0,004 | −0,067 (t = −1,6) | −0,75 % | −2,99 % | +0,1 % | 38 % | −0,041 / −0,010 | 53 % | 193 |
| Valorisation relative — variation 6 mois | **Supprimer** | +0,015 | −0,010 (t = −0,2) | −0,67 % | −1,69 % | +0,6 % | 41 % | −0,004 / +0,028 | 53 % | 191 |
| Note globale actuelle | **Supprimer** | −0,070 | −0,061 (t = −1,4) | −1,86 % | −2,55 % | +0,1 % | 37 % | −0,077 / −0,024 | 28 % | 199 |
| Note globale sans règle de prudence | **Supprimer** | −0,071 | −0,060 (t = −1,4) | −1,61 % | −2,41 % | +1,1 % | 38 % | −0,078 / −0,020 | 33 % | 199 |
| Note recalibrée | **Supprimer** | −0,041 | −0,060 (t = −1,3) | −1,52 % | −2,65 % | +0,3 % | 38 % | −0,059 / −0,018 | 39 % | 199 |

Raisons des verdicts :
- Momentum 12 mois — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,000), peu significatif hors échantillon (t = 1,3).
- Valorisation relative — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,003), IC hors échantillon faible (+0,026).
- Indicateur avancé (OCDE) — variation 3 mois — Alléger : signal faible ou instable : IC hors échantillon faible (−0,055).
- Inflation — variation 3 mois — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,003).
- Taux réel — variation 3 mois — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,025), IC hors échantillon faible (+0,015), écart effacé par les frais (−1,0 %/an).
- Inflation — variation 6 mois — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,038), IC hors échantillon faible (+0,022).
- Taux réel — variation 6 mois — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,022), IC hors échantillon faible (+0,021).
- Croissance du PIB — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,057 sur tout l'historique, −0,037 hors échantillon.
- Devise sur 3 mois — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,050 sur tout l'historique, −0,072 hors échantillon.
- Indicateur avancé (OCDE) — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,156 sur tout l'historique, −0,151 hors échantillon.
- Inflation — Supprimer : aucun pouvoir prédictif : IC +0,006 sur tout l'historique, −0,047 hors échantillon.
- Taux réel — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,060 sur tout l'historique, −0,063 hors échantillon.
- Croissance du PIB — variation 3 mois — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,031 sur tout l'historique, −0,039 hors échantillon.
- Devise sur 3 mois — variation 3 mois — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,011 sur tout l'historique, −0,036 hors échantillon.
- Valorisation relative — variation 3 mois — Supprimer : aucun pouvoir prédictif : IC +0,002 sur tout l'historique, −0,006 hors échantillon.
- Croissance du PIB — variation 6 mois — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,050 sur tout l'historique, −0,070 hors échantillon.
- Devise sur 3 mois — variation 6 mois — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,012 sur tout l'historique, −0,052 hors échantillon.
- Indicateur avancé (OCDE) — variation 6 mois — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,035 sur tout l'historique, −0,067 hors échantillon.
- Valorisation relative — variation 6 mois — Supprimer : aucun pouvoir prédictif : IC +0,002 sur tout l'historique, −0,010 hors échantillon.
- Note globale actuelle — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,066 sur tout l'historique, −0,061 hors échantillon.
- Note globale sans règle de prudence — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,066 sur tout l'historique, −0,060 hors échantillon.
- Note recalibrée — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,050 sur tout l'historique, −0,060 hors échantillon.

### Cible et comparaison au « momentum seul »

Référence « momentum seul » (meilleurs 20 % sur 12 mois hors dernier mois, rééquilibrage mensuel, frais compris) hors échantillon : +11,7 %/an, soit +0,9 pt/an face à l'indice (+10,8 %/an) ; ses actifs retenus battent l'indice 45 % du temps à 3 mois, 44 % à 6 mois (gain / perte 0,79).

| Signal | Battent l'indice à 3 m | à 6 m | Gain / perte à 3 m | à 6 m | Panier − indice (/an, hors éch.) | Panier − momentum seul (/an, hors éch.) |
|---|---|---|---|---|---|---|
| **Note globale actuelle** | 40 % | 37 % | 0,95 | 0,87 | −4,5 pt | −5,4 pt |
| **Note recalibrée** | 42 % | 38 % | 0,92 | 0,82 | −4,9 pt | −5,9 pt |
| Momentum 12 mois | 46 % | 43 % | 0,98 | 0,94 | +1,8 pt | +0,9 pt |
| Valorisation relative | 42 % | 39 % | 1,08 | 1,03 | +0,4 pt | −0,5 pt |
| Indicateur avancé (OCDE) — variation 3 mois | 45 % | 42 % | 1,04 | 0,88 | −1,1 pt | −2,0 pt |
| Croissance du PIB — variation 3 mois | 42 % | 37 % | 0,79 | 0,80 | −1,4 pt | −2,3 pt |
| Valorisation relative — variation 6 mois | 44 % | 41 % | 1,00 | 1,01 | −2,5 pt | −3,4 pt |
| Inflation — variation 3 mois | 44 % | 40 % | 1,02 | 0,99 | −2,8 pt | −3,7 pt |
| Taux réel — variation 6 mois | 44 % | 41 % | 0,99 | 0,89 | −3,3 pt | −4,2 pt |
| Inflation — variation 6 mois | 45 % | 40 % | 0,95 | 0,88 | −3,8 pt | −4,8 pt |
| Note globale sans règle de prudence | 40 % | 38 % | 0,97 | 0,89 | −3,9 pt | −4,8 pt |
| Inflation | 46 % | 42 % | 0,92 | 0,95 | −4,4 pt | −5,3 pt |
| Taux réel — variation 3 mois | 43 % | 39 % | 1,02 | 0,96 | −4,4 pt | −5,4 pt |
| Croissance du PIB — variation 6 mois | 42 % | 40 % | 0,83 | 0,86 | −4,9 pt | −5,8 pt |
| Taux réel | 41 % | 38 % | 0,94 | 0,89 | −5,5 pt | −6,4 pt |
| Indicateur avancé (OCDE) — variation 6 mois | 43 % | 38 % | 0,96 | 0,83 | −6,2 pt | −7,2 pt |
| Devise sur 3 mois — variation 3 mois | 43 % | 40 % | 0,82 | 0,80 | −6,5 pt | −7,5 pt |
| Devise sur 3 mois — variation 6 mois | 44 % | 41 % | 0,89 | 0,90 | −6,8 pt | −7,8 pt |
| Valorisation relative — variation 3 mois | 44 % | 44 % | 1,02 | 1,00 | −6,9 pt | −7,8 pt |
| Croissance du PIB | 40 % | 36 % | 0,94 | 0,92 | −6,9 pt | −7,8 pt |
| Devise sur 3 mois | 43 % | 38 % | 0,77 | 0,76 | −10,4 pt | −11,3 pt |
| Indicateur avancé (OCDE) | 34 % | 33 % | 0,80 | 0,54 | −10,5 pt | −11,4 pt |

Gain / perte : gain moyen des actifs retenus qui battent l'indice ÷ perte moyenne de ceux qui font moins bien (au-dessus de 1, les gagnants gagnent plus que les perdants ne perdent).

### Combinaisons de signaux

Règle : actif retenu s'il est dans les meilleurs 30 % sur chaque signal combiné. Candidats (1) : Indicateur avancé (OCDE) — variation 3 mois. 0 paires et triplets essayés, classés sur l'apprentissage seulement ; seuil de Bonferroni pour 0 essais : t ≥ n. d. (0 combinaison(s) le franchissent sur l'apprentissage). Les 0 meilleures sont jugées hors échantillon, avec une correction de Holm (seuil 0,05).

Aucune combinaison testable (pas assez de candidats ou d'actifs retenus).

Note globale actuelle, par horizon :

| Horizon | IC moyen | t | Meilleurs | Pires | Indice | Réussite meilleurs | Réussite pires |
|---|---|---|---|---|---|---|---|
| 1 mois | −0,017 | −1,2 | +0,55 % | +0,72 % | +0,87 % | 44 % | 54 % |
| 3 mois | −0,043 | −2,0 | +1,52 % | +2,23 % | +2,68 % | 40 % | 54 % |
| 6 mois | −0,066 | −2,4 | +2,94 % | +4,80 % | +5,49 % | 37 % | 54 % |
| 12 mois | −0,075 | −1,8 | +6,29 % | +9,95 % | +11,38 % | 32 % | 60 % |

## Chef d'orchestre (rejoué sur les pays)

Familles reconstituées : fondamentaux, valorisation, tendance, cycle ; les familles sans historique (flux, risque, géopolitique, dynamique des résultats) sont retirées et les poids renormalisés. Régime de marché (VIX) → palier Calme ou Tension pour les multiplicateurs de poids.

Horizon de référence : 6 mois · indice : ACWI · séparation apprentissage / vérification : 2018-06-30 · période 2009-12 → 2026-12, 29 actifs.

| Signal | Verdict | IC apprentissage | IC hors échantillon | Meilleurs − pires (6 m) | Meilleurs − indice (6 m) | Écart après frais, hors échantillon (/an) | Réussite des meilleurs | IC calme / tension | Années positives | Mois |
|---|---|---|---|---|---|---|---|---|---|---|
| Famille Tendance | **Alléger** | −0,000 | +0,062 (t = 1,3) | +0,11 % | −1,60 % | +2,1 % | 43 % | +0,029 / +0,030 | 47 % | 198 |
| Famille Valorisation | **Alléger** | −0,003 | +0,026 (t = 0,5) | +0,11 % | −1,74 % | +4,7 % | 39 % | +0,009 / +0,018 | 53 % | 197 |
| Famille Cycle | **Supprimer** | −0,049 | −0,053 (t = −1,1) | −0,91 % | −2,60 % | −5,3 % | 35 % | −0,038 / −0,103 | 29 % | 195 |
| Famille Fondamentaux | **Supprimer** | −0,117 | −0,122 (t = −2,8) | −4,22 % | −4,15 % | −6,9 % | 34 % | −0,129 / −0,082 | 28 % | 199 |
| Score du chef d'orchestre | **Supprimer** | −0,079 | −0,030 (t = −0,7) | −2,01 % | −2,89 % | −0,8 % | 36 % | −0,057 / −0,047 | 35 % | 198 |
| Familles équipondérées | **Supprimer** | −0,077 | −0,015 (t = −0,3) | −1,12 % | −2,51 % | +3,0 % | 38 % | −0,047 / −0,046 | 28 % | 199 |
| Score recalibré | **Supprimer** | −0,083 | −0,026 (t = −0,6) | −2,06 % | −2,83 % | +0,5 % | 36 % | −0,054 / −0,060 | 33 % | 199 |

Raisons des verdicts :
- Famille Tendance — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,000), peu significatif hors échantillon (t = 1,3).
- Famille Valorisation — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,003), IC hors échantillon faible (+0,026).
- Famille Cycle — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,051 sur tout l'historique, −0,053 hors échantillon.
- Famille Fondamentaux — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,120 sur tout l'historique, −0,122 hors échantillon.
- Score du chef d'orchestre — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,055 sur tout l'historique, −0,030 hors échantillon.
- Familles équipondérées — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,047 sur tout l'historique, −0,015 hors échantillon.
- Score recalibré — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,055 sur tout l'historique, −0,026 hors échantillon.

### Cible et comparaison au « momentum seul »

Référence « momentum seul » (meilleurs 20 % sur 12 mois hors dernier mois, rééquilibrage mensuel, frais compris) hors échantillon : +11,7 %/an, soit +0,9 pt/an face à l'indice (+10,8 %/an) ; ses actifs retenus battent l'indice 45 % du temps à 3 mois, 44 % à 6 mois (gain / perte 0,79).

| Signal | Battent l'indice à 3 m | à 6 m | Gain / perte à 3 m | à 6 m | Panier − indice (/an, hors éch.) | Panier − momentum seul (/an, hors éch.) |
|---|---|---|---|---|---|---|
| **Score du chef d'orchestre** | 42 % | 36 % | 0,90 | 0,87 | −5,0 pt | −6,0 pt |
| **Score recalibré** | 41 % | 36 % | 0,93 | 0,87 | −4,1 pt | −5,0 pt |
| Famille Tendance | 46 % | 43 % | 0,98 | 0,94 | +1,8 pt | +0,9 pt |
| Famille Valorisation | 42 % | 39 % | 1,08 | 1,03 | +0,4 pt | −0,5 pt |
| Familles équipondérées | 42 % | 38 % | 0,96 | 0,88 | −2,5 pt | −3,4 pt |
| Famille Fondamentaux | 39 % | 34 % | 0,85 | 0,77 | −8,1 pt | −9,0 pt |
| Famille Cycle | 40 % | 35 % | 1,00 | 0,98 | −9,7 pt | −10,6 pt |

Gain / perte : gain moyen des actifs retenus qui battent l'indice ÷ perte moyenne de ceux qui font moins bien (au-dessus de 1, les gagnants gagnent plus que les perdants ne perdent).

### Règles testées

- **Seuils des verdicts** (6 mois) : Renforcer fortement −3,13 pt (396 cas, réussite 36 %) ; Renforcer −2,11 pt (1748 cas, réussite 41 %) ; Neutre −1,63 pt (2644 cas, réussite 44 %) ; Alléger −0,04 pt (590 cas, réussite 55 %) ; Éviter +0,66 pt (168 cas, réussite 48 %). Verdicts **non ordonnés** : les seuils ne séparent pas nettement les pays.
- **Conviction** (verdicts positifs) : forte : réussite 39 %, −2,25 pt (578 cas) ; moyenne : réussite 40 %, −1,99 pt (1224 cas) ; faible : réussite 38 %, −3,48 pt (342 cas).
- **Groupes concordants** (seuil actuel : 3 pour « forte », 2 pour « moyenne ») : 1 groupe(s) 38 % (236) ; 2 groupe(s) 40 % (1155) ; 3 groupe(s) 40 % (642) ; 4 groupe(s) 34 % (111).
- **Suivi de tendance** : tendances fortes saines −1,64 pt (797 cas), tendances fortes en excès −2,52 pt (501 cas), autres pays −1,55 pt (4248 cas). Les tendances fortes saines **n'ont pas mieux fini** que les autres pays sur cet horizon.
- **Concentration du trader, ancienne méthode** (cœur pays, plafond 15 % par ligne, règle d'alors : 12 lignes au plus ; hors échantillon) : 4 lignes +4,7 %/an, Sharpe 0,24, perte max −22 % ; 6 lignes +5,3 %/an, Sharpe 0,21, perte max −31 % ; 8 lignes +5,5 %/an, Sharpe 0,21, perte max −32 % ; 12 lignes +6,1 %/an, Sharpe 0,25, perte max −32 % ; 15 lignes +6,2 %/an, Sharpe 0,25, perte max −32 % ; toutes lignes +6,2 %/an, Sharpe 0,25, perte max −32 % ; pays équipondérés +7,7 %/an ; indice +10,8 %/an.

## Entreprises américaines

**Biais du survivant mesuré** : l'univers actuel, équipondéré et rejoué dans le passé, fait +8,8 pt/an par rapport à l'indice ; en ne gardant à chaque date que les sociétés valant déjà au moins 2 Md$ à cette date (univers testé, 154 sociétés en moyenne), +0,9 pt/an. Plus cet écart est grand, plus les signaux de qualité et de solidité sont faussés (les sociétés faibles d'hier encore cotées aujourd'hui sont surtout celles qui ont réussi).

Horizon de référence : 12 mois · indice : SPY · séparation apprentissage / vérification : 2018-07-31 · période 2009-12 → 2026-12, 279 actifs.

| Signal | Verdict | IC apprentissage | IC hors échantillon | Meilleurs − pires (12 m) | Meilleurs − indice (12 m) | Écart après frais, hors échantillon (/an) | Réussite des meilleurs | IC calme / tension | Années positives | Mois |
|---|---|---|---|---|---|---|---|---|---|---|
| Évolution du nombre d'actions | **Garder** | +0,074 | +0,056 (t = 2,6) | +3,72 % | +3,46 % | +4,1 % | 48 % | +0,053 / +0,118 | 73 % | 179 |
| Rendement pour l'actionnaire | **Garder** | +0,075 | +0,073 (t = 3,1) | +2,51 % | +2,27 % | +1,1 % | 50 % | +0,078 / +0,061 | 81 % | 191 |
| Z-score d'Altman | **Alléger** | +0,038 | −0,014 (t = −0,2) | +0,36 % | +1,09 % | −1,9 % | 43 % | +0,010 / +0,027 | 50 % | 191 |
| Bénéfices normalisés | **Alléger** | −0,016 | +0,015 (t = 0,8) | −1,91 % | +0,92 % | −3,4 % | 48 % | −0,003 / +0,002 | 50 % | 191 |
| Capex / amortissements | **Alléger** | +0,003 | +0,006 (t = 0,4) | +0,89 % | −0,73 % | −1,0 % | 43 % | +0,006 / −0,000 | 50 % | 191 |
| Conversion du bénéfice en cash | **Alléger** | +0,057 | +0,018 (t = 0,6) | +2,62 % | +1,67 % | +2,8 % | 48 % | +0,039 / +0,037 | 56 % | 191 |
| Couverture des intérêts | **Alléger** | −0,004 | +0,029 (t = 0,9) | −4,19 % | +0,56 % | −1,2 % | 46 % | +0,007 / +0,028 | 50 % | 191 |
| VE/EBITDA relatif au secteur | **Alléger** | −0,007 | +0,021 (t = 0,5) | +1,15 % | +2,96 % | +1,0 % | 45 % | −0,001 / +0,034 | 44 % | 190 |
| Rendement du FCF | **Alléger** | −0,006 | +0,050 (t = 1,9) | +1,86 % | +1,53 % | +3,8 % | 46 % | +0,007 / +0,071 | 50 % | 191 |
| Goodwill / actif | **Alléger** | +0,009 | +0,012 (t = 0,7) | +2,81 % | +2,81 % | +3,5 % | 46 % | +0,017 / −0,013 | 56 % | 191 |
| Intensité en R&D | **Alléger** | −0,060 | +0,130 (t = 4,9) | +8,25 % | +4,33 % | +14,9 % | 45 % | +0,028 / +0,037 | 62 % | 188 |
| Marge brute | **Alléger** | +0,068 | −0,024 (t = −0,6) | −1,67 % | +0,86 % | −1,1 % | 46 % | +0,056 / −0,092 | 69 % | 191 |
| Marge opérationnelle | **Alléger** | +0,021 | +0,002 (t = 0,1) | −4,50 % | −0,26 % | −3,9 % | 44 % | +0,031 / −0,058 | 56 % | 191 |
| Momentum 12 mois | **Alléger** | +0,034 | +0,014 (t = 0,4) | +3,91 % | +4,22 % | +1,2 % | 47 % | +0,037 / −0,024 | 56 % | 191 |
| M-score de Beneish | **Alléger** | +0,066 | +0,016 (t = 0,9) | +6,26 % | +6,41 % | −1,2 % | 48 % | +0,025 / +0,108 | 69 % | 191 |
| PER relatif au secteur | **Alléger** | −0,025 | +0,026 (t = 1,0) | −1,55 % | +0,93 % | −1,1 % | 46 % | −0,000 / −0,005 | 50 % | 191 |
| Régularité | **Alléger** | +0,068 | +0,010 (t = 0,3) | +1,04 % | +1,64 % | −2,3 % | 48 % | +0,041 / +0,029 | 47 % | 179 |
| ROIC | **Alléger** | +0,027 | +0,013 (t = 0,4) | −0,37 % | +0,02 % | +0,4 % | 45 % | +0,025 / +0,004 | 56 % | 191 |
| ROIC − coût du capital | **Alléger** | +0,032 | +0,019 (t = 0,6) | −0,65 % | +0,50 % | +1,2 % | 45 % | +0,032 / +0,005 | 62 % | 191 |
| Intensité en R&D — variation annuelle | **Alléger** | +0,091 | −0,028 (t = −1,8) | +0,98 % | +5,86 % | −7,4 % | 49 % | +0,022 / +0,086 | 56 % | 191 |
| Marge brute — variation annuelle | **Alléger** | −0,035 | +0,014 (t = 0,9) | +0,64 % | +2,37 % | +3,1 % | 46 % | +0,001 / −0,061 | 38 % | 191 |
| Marge opérationnelle — variation annuelle | **Alléger** | −0,036 | +0,024 (t = 1,1) | −2,15 % | +0,31 % | +1,2 % | 44 % | +0,004 / −0,053 | 44 % | 191 |
| Croissance du bénéfice | **Supprimer** | −0,027 | −0,004 (t = −0,2) | −0,66 % | +2,04 % | +3,8 % | 44 % | −0,008 / −0,047 | 44 % | 191 |
| Croissance du CA | **Supprimer** | −0,037 | −0,032 (t = −1,5) | −5,14 % | −2,24 % | −2,5 % | 42 % | −0,024 / −0,075 | 38 % | 191 |
| Current ratio | **Supprimer** | +0,002 | −0,041 (t = −1,1) | +2,01 % | +1,00 % | −4,4 % | 42 % | −0,042 / +0,070 | 50 % | 191 |
| Cycle de conversion du cash | **Supprimer** | +0,022 | −0,054 (t = −1,7) | −3,23 % | +2,36 % | −2,4 % | 44 % | −0,023 / +0,025 | 38 % | 191 |
| Dette nette / EBITDA | **Supprimer** | +0,004 | −0,035 (t = −1,1) | +0,34 % | +1,42 % | −2,1 % | 46 % | −0,031 / +0,050 | 44 % | 191 |
| F-score de Piotroski | **Supprimer** | −0,008 | −0,018 (t = −1,1) | −2,11 % | +0,19 % | −3,5 % | 45 % | −0,001 / −0,059 | 44 % | 191 |
| Croissance du CA — accélération | **Supprimer** | −0,068 | −0,024 (t = −1,3) | −2,43 % | +0,09 % | +3,9 % | 43 % | −0,027 / −0,124 | 31 % | 191 |
| Note globale actuelle | **Alléger** | +0,037 | +0,011 (t = 0,4) | −1,96 % | −0,05 % | −1,4 % | 44 % | +0,027 / +0,015 | 62 % | 191 |
| Note globale sans règle de prudence | **Alléger** | +0,037 | +0,011 (t = 0,4) | −1,80 % | +0,09 % | −1,3 % | 44 % | +0,028 / +0,016 | 62 % | 191 |
| Note recalibrée | **Alléger** | +0,056 | +0,016 (t = 0,5) | −0,37 % | +0,85 % | −0,5 % | 45 % | +0,044 / +0,014 | 62 % | 191 |

Raisons des verdicts :
- Évolution du nombre d'actions — Garder : prédictif dans les deux moitiés (IC +0,074 puis +0,056 hors échantillon, t = 2,6), écart meilleurs − pires de +4,1 %/an après frais hors échantillon.
- Rendement pour l'actionnaire — Garder : prédictif dans les deux moitiés (IC +0,075 puis +0,073 hors échantillon, t = 3,1), écart meilleurs − pires de +1,1 %/an après frais hors échantillon.
- Z-score d'Altman — Alléger : signal faible ou instable : IC hors échantillon faible (−0,014), écart effacé par les frais (−1,9 %/an).
- Bénéfices normalisés — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,016), IC hors échantillon faible (+0,015), écart effacé par les frais (−3,4 %/an).
- Capex / amortissements — Alléger : signal faible ou instable : IC hors échantillon faible (+0,006), écart effacé par les frais (−1,0 %/an).
- Conversion du bénéfice en cash — Alléger : signal faible ou instable : IC hors échantillon faible (+0,018).
- Couverture des intérêts — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,004), IC hors échantillon faible (+0,029), écart effacé par les frais (−1,2 %/an).
- VE/EBITDA relatif au secteur — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,007), IC hors échantillon faible (+0,021).
- Rendement du FCF — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,006).
- Goodwill / actif — Alléger : signal faible ou instable : IC hors échantillon faible (+0,012).
- Intensité en R&D — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,060).
- Marge brute — Alléger : signal faible ou instable : IC hors échantillon faible (−0,024), écart effacé par les frais (−1,1 %/an).
- Marge opérationnelle — Alléger : signal faible ou instable : IC hors échantillon faible (+0,002), écart effacé par les frais (−3,9 %/an).
- Momentum 12 mois — Alléger : signal faible ou instable : IC hors échantillon faible (+0,014).
- M-score de Beneish — Alléger : signal faible ou instable : IC hors échantillon faible (+0,016), écart effacé par les frais (−1,2 %/an).
- PER relatif au secteur — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,025), IC hors échantillon faible (+0,026), écart effacé par les frais (−1,1 %/an).
- Régularité — Alléger : signal faible ou instable : IC hors échantillon faible (+0,010), écart effacé par les frais (−2,3 %/an).
- ROIC — Alléger : signal faible ou instable : IC hors échantillon faible (+0,013).
- ROIC − coût du capital — Alléger : signal faible ou instable : IC hors échantillon faible (+0,019).
- Intensité en R&D — variation annuelle — Alléger : signal faible ou instable : IC hors échantillon faible (−0,028), écart effacé par les frais (−7,4 %/an).
- Marge brute — variation annuelle — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,035), IC hors échantillon faible (+0,014).
- Marge opérationnelle — variation annuelle — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,036), IC hors échantillon faible (+0,024).
- Croissance du bénéfice — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,016 sur tout l'historique, −0,004 hors échantillon.
- Croissance du CA — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,035 sur tout l'historique, −0,032 hors échantillon.
- Current ratio — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,018 sur tout l'historique, −0,041 hors échantillon.
- Cycle de conversion du cash — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,013 sur tout l'historique, −0,054 hors échantillon.
- Dette nette / EBITDA — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,014 sur tout l'historique, −0,035 hors échantillon.
- F-score de Piotroski — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,013 sur tout l'historique, −0,018 hors échantillon.
- Croissance du CA — accélération — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,047 sur tout l'historique, −0,024 hors échantillon.
- Note globale actuelle — Alléger : signal faible ou instable : IC hors échantillon faible (+0,011), écart effacé par les frais (−1,4 %/an).
- Note globale sans règle de prudence — Alléger : signal faible ou instable : IC hors échantillon faible (+0,011), écart effacé par les frais (−1,3 %/an).
- Note recalibrée — Alléger : signal faible ou instable : IC hors échantillon faible (+0,016), écart effacé par les frais (−0,5 %/an).

### Cible et comparaison au « momentum seul »

Référence « momentum seul » (meilleurs 20 % sur 12 mois hors dernier mois, rééquilibrage mensuel, frais compris) hors échantillon : +14,0 %/an, soit +0,7 pt/an face à l'indice (+13,3 %/an) ; ses actifs retenus battent l'indice 48 % du temps à 3 mois, 48 % à 6 mois (gain / perte 1,27).

| Signal | Battent l'indice à 3 m | à 6 m | Gain / perte à 3 m | à 6 m | Panier − indice (/an, hors éch.) | Panier − momentum seul (/an, hors éch.) |
|---|---|---|---|---|---|---|
| **Note globale actuelle** | 48 % | 46 % | 1,08 | 1,10 | −1,8 pt | −2,5 pt |
| **Note recalibrée** | 48 % | 48 % | 1,07 | 1,10 | −1,7 pt | −2,4 pt |
| Intensité en R&D | 49 % | 48 % | 1,20 | 1,28 | +2,9 pt | +2,2 pt |
| Croissance du bénéfice | 48 % | 46 % | 1,13 | 1,21 | +2,8 pt | +2,0 pt |
| Croissance du CA — accélération | 47 % | 44 % | 1,15 | 1,24 | +2,0 pt | +1,3 pt |
| Évolution du nombre d'actions | 51 % | 49 % | 1,09 | 1,18 | +1,2 pt | +0,5 pt |
| Momentum 12 mois | 49 % | 48 % | 1,16 | 1,31 | +1,0 pt | +0,2 pt |
| Cycle de conversion du cash | 48 % | 46 % | 1,18 | 1,21 | +1,0 pt | +0,2 pt |
| Rendement du FCF | 48 % | 47 % | 1,13 | 1,16 | +0,6 pt | −0,1 pt |
| Goodwill / actif | 49 % | 48 % | 1,16 | 1,25 | +0,6 pt | −0,2 pt |
| M-score de Beneish | 51 % | 50 % | 1,15 | 1,25 | +0,5 pt | −0,2 pt |
| Marge brute — variation annuelle | 48 % | 48 % | 1,15 | 1,22 | +0,5 pt | −0,2 pt |
| Conversion du bénéfice en cash | 50 % | 48 % | 1,06 | 1,12 | +0,3 pt | −0,4 pt |
| Rendement pour l'actionnaire | 51 % | 50 % | 1,04 | 1,05 | +0,1 pt | −0,6 pt |
| Marge opérationnelle — variation annuelle | 47 % | 44 % | 1,09 | 1,17 | −0,7 pt | −1,4 pt |
| Couverture des intérêts | 47 % | 47 % | 1,14 | 1,15 | −0,7 pt | −1,4 pt |
| Bénéfices normalisés | 48 % | 48 % | 1,03 | 1,08 | −1,0 pt | −1,7 pt |
| Dette nette / EBITDA | 48 % | 47 % | 1,10 | 1,15 | −1,0 pt | −1,8 pt |
| VE/EBITDA relatif au secteur | 48 % | 46 % | 1,18 | 1,22 | −1,2 pt | −2,0 pt |
| Marge brute | 49 % | 47 % | 1,09 | 1,12 | −1,3 pt | −2,0 pt |
| Note globale sans règle de prudence | 48 % | 47 % | 1,07 | 1,09 | −1,5 pt | −2,2 pt |
| PER relatif au secteur | 48 % | 47 % | 1,10 | 1,17 | −1,7 pt | −2,4 pt |
| Régularité | 49 % | 48 % | 1,05 | 1,07 | −1,9 pt | −2,6 pt |
| ROIC − coût du capital | 49 % | 47 % | 1,06 | 1,10 | −2,1 pt | −2,8 pt |
| ROIC | 48 % | 47 % | 1,05 | 1,09 | −2,5 pt | −3,2 pt |
| Intensité en R&D — variation annuelle | 49 % | 49 % | 1,09 | 1,17 | −2,7 pt | −3,4 pt |
| Croissance du CA | 45 % | 44 % | 1,10 | 1,12 | −2,8 pt | −3,5 pt |
| Z-score d'Altman | 47 % | 44 % | 1,09 | 1,19 | −2,9 pt | −3,6 pt |
| Marge opérationnelle | 48 % | 47 % | 1,02 | 1,03 | −3,4 pt | −4,1 pt |
| Capex / amortissements | 48 % | 46 % | 1,04 | 1,08 | −3,7 pt | −4,5 pt |
| Current ratio | 47 % | 45 % | 1,09 | 1,17 | −4,2 pt | −5,0 pt |
| F-score de Piotroski | 48 % | 47 % | 1,04 | 1,08 | −4,7 pt | −5,4 pt |

Gain / perte : gain moyen des actifs retenus qui battent l'indice ÷ perte moyenne de ceux qui font moins bien (au-dessus de 1, les gagnants gagnent plus que les perdants ne perdent).

### Combinaisons de signaux

Règle : actif retenu s'il est dans les meilleurs 30 % sur chaque signal combiné. Candidats (8) : Intensité en R&D — variation annuelle, Rendement pour l'actionnaire, Évolution du nombre d'actions, Marge brute, Régularité, M-score de Beneish, Conversion du bénéfice en cash, Z-score d'Altman. 84 paires et triplets essayés, classés sur l'apprentissage seulement ; seuil de Bonferroni pour 84 essais : t ≥ 3,24 (0 combinaison(s) le franchissent sur l'apprentissage). Les 5 meilleures sont jugées hors échantillon, avec une correction de Holm (seuil 0,05).

| Combinaison | Verdict | t apprentissage | Panier − indice (/an, hors éch.) | Panier − momentum seul | p corrigée | Battent l'indice 3 m / 6 m | Gain / perte 3 m / 6 m | Actifs retenus |
|---|---|---|---|---|---|---|---|---|
| Marge brute + Régularité + Conversion du bénéfice en cash | **Non confirmée** | 3,2 | −2,2 pt | −2,9 pt | 1,000 | 43 % / 39 % | 1,03 / 1,00 | 3,9 (92 % des mois) |
| Marge brute + Conversion du bénéfice en cash + Z-score d'Altman | **Non confirmée** | 3,1 | −2,4 pt | −3,1 pt | 1,000 | 49 % / 47 % | 1,11 / 1,08 | 3,4 (99 % des mois) |
| Rendement pour l'actionnaire + Évolution du nombre d'actions | **Prometteuse (non significative)** | 3,1 | +0,8 pt | +0,1 pt | 1,000 | 49 % / 47 % | 1,07 / 1,09 | 23,8 (95 % des mois) |
| Conversion du bénéfice en cash + Z-score d'Altman | **Prometteuse (non significative)** | 2,9 | +3,9 pt | +3,1 pt | 0,961 | 47 % / 44 % | 1,15 / 1,24 | 6,2 (100 % des mois) |
| Intensité en R&D — variation annuelle + Marge brute + Régularité | **Prometteuse (non significative)** | 2,6 | +0,7 pt | −0,1 pt | 1,000 | 45 % / 43 % | 0,99 / 1,00 | 3,2 (87 % des mois) |

Note globale actuelle, par horizon :

| Horizon | IC moyen | t | Meilleurs | Pires | Indice | Réussite meilleurs | Réussite pires |
|---|---|---|---|---|---|---|---|
| 1 mois | +0,006 | 0,8 | +1,22 % | +1,23 % | +1,17 % | 49 % | 51 % |
| 3 mois | +0,007 | 0,5 | +3,50 % | +3,75 % | +3,47 % | 48 % | 52 % |
| 6 mois | +0,016 | 1,0 | +7,21 % | +7,73 % | +7,25 % | 46 % | 54 % |
| 12 mois | +0,025 | 1,3 | +14,87 % | +16,83 % | +14,93 % | 44 % | 56 % |

### Règles de l'ancienne méthode du trader (satellites, retirées en novembre 2026)

- **Stops et prise de bénéfices** (10 meilleures sociétés chaque mois, gardées 12 mois ; 880 positions hors échantillon) : avec les règles +3,76 % en moyenne (pire −32 %, réussite 53 %), sans +14,38 % (pire −70 %, réussite 63 %). Les stops **coûtent** du rendement moyen ; ils réduisent la dispersion (écart-type 26 % contre 42 %) — arbitrage à juger.
- Sorties : stop suiveur 558, stop 668, prise de bénéfices puis échéance 281, échéance 400.

## Matières premières

Horizon de référence : 3 mois · indice : moyenne équipondérée de l'univers · séparation apprentissage / vérification : 2018-06-30 · période 2009-12 → 2026-12, 17 actifs.

| Signal | Verdict | IC apprentissage | IC hors échantillon | Meilleurs − pires (3 m) | Meilleurs − indice (3 m) | Écart après frais, hors échantillon (/an) | Réussite des meilleurs | IC calme / tension | Années positives | Mois |
|---|---|---|---|---|---|---|---|---|---|---|
| Niveau historique | **Garder** | +0,119 | +0,149 (t = 3,1) | +5,62 % | +3,16 % | +26,8 % | 54 % | +0,101 / +0,291 | 77 % | 153 |
| Positionnement CFTC | **Alléger** | +0,066 | −0,039 (t = −0,9) | +0,05 % | −0,53 % | −2,4 % | 46 % | −0,004 / +0,088 | 56 % | 202 |
| Positionnement CFTC — variation 6 mois | **Alléger** | −0,054 | +0,021 (t = 0,6) | −0,12 % | −0,67 % | −2,8 % | 46 % | −0,003 / −0,071 | 53 % | 196 |
| Structure de la courbe (portage) | **Supprimer** | +0,011 | −0,004 (t = −0,1) | −0,77 % | −1,75 % | −19,7 % | 44 % | +0,011 / −0,035 | 50 % | 178 |
| Tendance | **Supprimer** | −0,065 | −0,032 (t = −0,6) | −1,96 % | +0,11 % | −4,2 % | 45 % | −0,027 / −0,136 | 44 % | 202 |
| Positionnement CFTC — variation 3 mois | **Supprimer** | −0,096 | −0,018 (t = −0,5) | −1,64 % | −1,55 % | −12,9 % | 41 % | −0,051 / −0,083 | 41 % | 199 |
| Stocks EIA | **Données insuffisantes** | n. d. | n. d. (t = n. d.) | n. d. | n. d. | n. d. | n. d. | n. d. / n. d. | n. d. | 0 |
| Stocks EIA — variation 3 mois | **Données insuffisantes** | n. d. | n. d. (t = n. d.) | n. d. | n. d. | n. d. | n. d. | n. d. / n. d. | n. d. | 0 |
| Stocks EIA — variation 6 mois | **Données insuffisantes** | n. d. | n. d. (t = n. d.) | n. d. | n. d. | n. d. | n. d. | n. d. / n. d. | n. d. | 0 |
| Note globale actuelle | **Alléger** | +0,018 | +0,002 (t = 0,0) | +0,19 % | +1,53 % | +10,6 % | 48 % | −0,003 / +0,060 | 44 % | 202 |
| Note recalibrée | **Alléger** | +0,025 | +0,042 (t = 0,9) | +1,50 % | +2,51 % | +12,7 % | 52 % | +0,006 / +0,141 | 50 % | 202 |

Raisons des verdicts :
- Niveau historique — Garder : prédictif dans les deux moitiés (IC +0,119 puis +0,149 hors échantillon, t = 3,1), écart meilleurs − pires de +26,8 %/an après frais hors échantillon.
- Positionnement CFTC — Alléger : signal faible ou instable : IC hors échantillon faible (−0,039), écart effacé par les frais (−2,4 %/an).
- Positionnement CFTC — variation 6 mois — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,054), IC hors échantillon faible (+0,021), écart effacé par les frais (−2,8 %/an).
- Structure de la courbe (portage) — Supprimer : aucun pouvoir prédictif : IC +0,003 sur tout l'historique, −0,004 hors échantillon.
- Tendance — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,049 sur tout l'historique, −0,032 hors échantillon.
- Positionnement CFTC — variation 3 mois — Supprimer : aucun pouvoir prédictif (de sens contraire) : IC −0,057 sur tout l'historique, −0,018 hors échantillon.
- Stocks EIA — Données insuffisantes : 0 mois mesurés dont 0 hors échantillon, 3 actifs en moyenne : pas de conclusion (minimum 48 mois, 24 hors échantillon, 8 actifs).
- Stocks EIA — variation 3 mois — Données insuffisantes : 0 mois mesurés dont 0 hors échantillon, 3 actifs en moyenne : pas de conclusion (minimum 48 mois, 24 hors échantillon, 8 actifs).
- Stocks EIA — variation 6 mois — Données insuffisantes : 0 mois mesurés dont 0 hors échantillon, 3 actifs en moyenne : pas de conclusion (minimum 48 mois, 24 hors échantillon, 8 actifs).
- Note globale actuelle — Alléger : signal faible ou instable : IC hors échantillon faible (+0,002).
- Note recalibrée — Alléger : signal faible ou instable : peu significatif hors échantillon (t = 0,9).

### Cible et comparaison au « momentum seul »

Référence « momentum seul » (meilleurs 20 % sur 12 mois hors dernier mois, rééquilibrage mensuel, frais compris) hors échantillon : +6,8 %/an, soit −6,0 pt/an face à l'indice (+12,8 %/an) ; ses actifs retenus battent l'indice 46 % du temps à 3 mois, 45 % à 6 mois (gain / perte 1,39).

| Signal | Battent l'indice à 3 m | à 6 m | Gain / perte à 3 m | à 6 m | Panier − indice (/an, hors éch.) | Panier − momentum seul (/an, hors éch.) |
|---|---|---|---|---|---|---|
| **Note globale actuelle** | 48 % | 47 % | 1,43 | 1,61 | +12,7 pt | +18,7 pt |
| **Note recalibrée** | 52 % | 50 % | 1,50 | 1,65 | +15,3 pt | +21,2 pt |
| Niveau historique | 54 % | 58 % | 1,70 | 1,45 | +15,2 pt | +21,2 pt |
| Stocks EIA — variation 3 mois | n. d. | n. d. | n. d. | n. d. | +0,8 pt | +6,8 pt |
| Tendance | 45 % | 45 % | 1,26 | 1,27 | +0,4 pt | +6,3 pt |
| Stocks EIA | n. d. | n. d. | n. d. | n. d. | −4,0 pt | +2,0 pt |
| Positionnement CFTC | 46 % | 45 % | 1,04 | 1,04 | −5,6 pt | +0,4 pt |
| Positionnement CFTC — variation 6 mois | 46 % | 47 % | 1,03 | 1,15 | −6,0 pt | −0,1 pt |
| Positionnement CFTC — variation 3 mois | 41 % | 46 % | 1,00 | 1,07 | −11,2 pt | −5,3 pt |
| Stocks EIA — variation 6 mois | n. d. | n. d. | n. d. | n. d. | −12,5 pt | −6,6 pt |
| Structure de la courbe (portage) | 44 % | 39 % | 0,89 | 1,02 | −25,4 pt | −19,4 pt |

Gain / perte : gain moyen des actifs retenus qui battent l'indice ÷ perte moyenne de ceux qui font moins bien (au-dessus de 1, les gagnants gagnent plus que les perdants ne perdent).

### Combinaisons de signaux

Règle : actif retenu s'il est dans les meilleurs 30 % sur chaque signal combiné. Candidats (2) : Niveau historique, Positionnement CFTC. 1 paires et triplets essayés, classés sur l'apprentissage seulement ; seuil de Bonferroni pour 1 essais : t ≥ 1,64 (1 combinaison(s) le franchissent sur l'apprentissage). Les 1 meilleures sont jugées hors échantillon, avec une correction de Holm (seuil 0,05).

| Combinaison | Verdict | t apprentissage | Panier − indice (/an, hors éch.) | Panier − momentum seul | p corrigée | Battent l'indice 3 m / 6 m | Gain / perte 3 m / 6 m | Actifs retenus |
|---|---|---|---|---|---|---|---|---|
| Niveau historique + Positionnement CFTC | **Prometteuse (non significative)** | 1,7 | +6,5 pt | +12,4 pt | 0,107 | 49 % / 55 % | 1,51 / 1,31 | 2,6 (76 % des mois) |

Note globale actuelle, par horizon :

| Horizon | IC moyen | t | Meilleurs | Pires | Indice | Réussite meilleurs | Réussite pires |
|---|---|---|---|---|---|---|---|
| 1 mois | +0,008 | 0,4 | +1,42 % | +0,96 % | +0,65 % | 51 % | 49 % |
| 3 mois | +0,010 | 0,3 | +3,56 % | +3,37 % | +2,04 % | 48 % | 49 % |
| 6 mois | −0,017 | −0,4 | +7,20 % | +7,93 % | +4,20 % | 47 % | 48 % |
| 12 mois | −0,030 | −0,5 | +14,64 % | +14,69 % | +8,38 % | 44 % | 49 % |

## Secteurs (États-Unis)

Horizon de référence : 3 mois · indice : SPY · séparation apprentissage / vérification : 2018-08-31 · période 2009-12 → 2026-12, 10 actifs.

| Signal | Verdict | IC apprentissage | IC hors échantillon | Meilleurs − pires (3 m) | Meilleurs − indice (3 m) | Écart après frais, hors échantillon (/an) | Réussite des meilleurs | IC calme / tension | Années positives | Mois |
|---|---|---|---|---|---|---|---|---|---|---|
| Phase du cycle (rotation) | **Alléger** | −0,104 | +0,154 (t = 2,7) | +1,04 % | −0,27 % | +10,0 % | 42 % | −0,005 / +0,133 | 65 % | 198 |
| Momentum 12 mois | **Alléger** | −0,031 | +0,005 (t = 0,1) | −0,60 % | −0,72 % | +1,4 % | 42 % | +0,017 / −0,144 | 47 % | 190 |
| Note de rotation (tendance et cycle) | **Alléger** | −0,069 | +0,085 (t = 1,6) | +0,76 % | −0,37 % | +11,6 % | 43 % | +0,010 / −0,008 | 65 % | 198 |

Raisons des verdicts :
- Phase du cycle (rotation) — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,104).
- Momentum 12 mois — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,031), IC hors échantillon faible (+0,005).
- Note de rotation (tendance et cycle) — Alléger : signal faible ou instable : IC négatif ou nul en apprentissage (−0,069).

Note globale actuelle, par horizon :

| Horizon | IC moyen | t | Meilleurs | Pires | Indice | Réussite meilleurs | Réussite pires |
|---|---|---|---|---|---|---|---|
| 1 mois | +0,009 | 0,3 | +1,02 % | +0,62 % | +1,14 % | 45 % | 58 % |
| 3 mois | +0,006 | 0,1 | +3,20 % | +2,44 % | +3,57 % | 43 % | 60 % |
| 6 mois | +0,021 | 0,3 | +6,55 % | +5,67 % | +7,35 % | 40 % | 59 % |
| 12 mois | −0,051 | −0,8 | +12,37 % | +12,55 % | +14,88 % | 36 % | 56 % |

Phases reconstituées (mois) : Surchauffe 67, Reprise 51, Expansion sans inflation 44, Ralentissement inflationniste 39.

## Suivi de tendance (ETF pays, secteurs, matières)

Seuils du suivi de tendance du chef d'orchestre et de la poche « tendance » du trader (agents/backtest/tendance.py).

Période : 2010-01-31 → 2026-12-31 (204 mois), coupure apprentissage / vérification au 2018-07-31. Univers : pays 30, secteurs 11, matieres 10 ETF.

**Périodes de momentum** (IC moyen dans chaque catégorie ; écart mensuel premier − dernier tiers) :

| Définition | IC 1 mois (appr. / vérif.) | IC 3 mois (appr. / vérif.) | Écart des tiers à 1 mois, % (appr. / vérif.) |
|---|---|---|---|
| 12 mois hors dernier mois (retenue) | +0,013 / +0,006 | +0,004 / +0,030 | +0,53 / +0,05 |
| 12 mois | +0,006 / +0,011 | −0,000 / +0,013 | +0,46 / +0,21 |
| 6 mois hors dernier mois | −0,021 / +0,004 | −0,032 / +0,050 | +0,09 / +0,24 |
| 6 mois | −0,028 / +0,020 | −0,033 / +0,043 | +0,22 / +0,27 |
| 3 mois hors dernier mois | +0,010 / −0,057 | −0,017 / −0,016 | +0,01 / −0,40 |

**Filtre de tendance** (rendement à 3 mois relatif à la catégorie, premier tiers de force relative) : tendance positive +0,13 % (2512 cas), tendance négative −0,42 % (905 cas). Rendement absolu à 3 mois : +1,80 % en tendance positive, +1,87 % sinon.

**Excès** (tendances fortes ; écart de rendement relatif à 3 mois, actifs en excès − autres) :

| Critère | Seuil | Cas (appr. / vérif.) | Écart appr. % | Écart vérif. % |
|---|---|---|---|---|
| parabolique | 1.5 | 126 / 154 | +1,06 | +0,38 |
| parabolique | 2.0 | 55 / 70 | +0,76 | +2,15 |
| parabolique | 2.5 ✔ | 21 / 28 | −0,11 | −2,32 |
| parabolique | 3.0 | 8 / 15 | −4,08 | −4,49 |
| valorisation | 70 ✔ | 269 / 319 | −0,44 | −0,89 |
| valorisation | 80 | 207 / 262 | −0,36 | −1,04 |
| valorisation | 90 | 127 / 181 | −0,16 | −0,83 |
| positionnement | 80 | 80 / 89 | −0,35 | −1,80 |
| positionnement | 90 ✔ | 56 / 51 | −0,83 | −0,68 |
| positionnement | 95 | 40 / 30 | −0,13 | −2,63 |

**Poche « tendance »** (6 lignes au plus, frais 0,14 % par ordre) :

| Momentum | Variante | Rendement annuel % (appr. / vérif.) | Sharpe (appr. / vérif.) | Perte max % (appr. / vérif.) | Ordres par an |
|---|---|---|---|---|---|
| 12-1 | sans stop (sortie sur la force relative) | +1,4 / +7,8 | −0,04 / +0,35 | −32,6 / −24,1 | 24 |
| 12-1 | moyenne 200 jours | +2,2 / +5,2 | +0,02 / +0,19 | −29,0 / −24,0 | 28 |
| 12-1 | −8 % du plus haut | +3,2 / +3,6 | +0,10 / +0,11 | −20,9 / −23,7 | 44 |
| 12-1 | −12 % du plus haut | +2,7 / +3,9 | +0,05 / +0,12 | −25,6 / −23,4 | 33 |
| 12-1 | −15 % du plus haut | +2,8 / +7,2 | +0,06 / +0,34 | −24,1 / −23,4 | 28 |
| 12-1 | −20 % du plus haut | +0,9 / +8,0 | −0,07 / +0,39 | −34,5 / −21,8 | 26 |
| 12-1 | moyenne 200 jours ou −12 % | +2,5 / +5,0 | +0,04 / +0,19 | −23,6 / −19,9 | 34 |
| 12-1 | −12 %, sortie sous la médiane | +5,9 / +2,3 | +0,30 / +0,02 | −24,1 / −23,5 | 28 |
| 12-1 | −12 %, filtre des excès | +4,7 / +4,9 | +0,22 / +0,19 | −25,6 / −20,2 | 32 |
| 12-1 | −15 %, filtre des excès (retenue) | +4,8 / +7,5 | +0,22 / +0,35 | −24,2 / −19,9 | 28 |
| 12-1 | sans stop, filtre des excès | +3,7 / +8,9 | +0,12 / +0,42 | −31,5 / −23,6 | 24 |
| 6-1 | sans stop (sortie sur la force relative) | +1,5 / +5,3 | −0,03 / +0,19 | −49,8 / −27,0 | 33 |
| 6-1 | moyenne 200 jours | +2,1 / +4,9 | +0,01 / +0,17 | −42,7 / −25,3 | 36 |
| 6-1 | −8 % du plus haut | +1,8 / +2,1 | −0,02 / +0,01 | −32,0 / −29,1 | 54 |
| 6-1 | −12 % du plus haut | +1,7 / +2,3 | −0,02 / +0,02 | −42,8 / −29,6 | 42 |
| 6-1 | −15 % du plus haut | +2,6 / +3,7 | +0,05 / +0,11 | −43,7 / −25,1 | 36 |
| 6-1 | −20 % du plus haut | +1,4 / +6,4 | −0,04 / +0,27 | −49,6 / −24,4 | 34 |
| 6-1 | moyenne 200 jours ou −12 % | +2,2 / +4,6 | +0,01 / +0,17 | −42,6 / −24,0 | 42 |
| 6-1 | −12 %, sortie sous la médiane | +4,3 / +4,0 | +0,19 / +0,13 | −30,5 / −26,6 | 33 |
| 6-1 | −12 %, filtre des excès | +3,2 / +4,5 | +0,11 / +0,17 | −32,2 / −28,2 | 42 |
| 6-1 | −15 %, filtre des excès | +2,9 / +4,9 | +0,07 / +0,20 | −39,5 / −25,1 | 38 |
| 6-1 | sans stop, filtre des excès | +1,9 / +7,5 | −0,01 / +0,36 | −43,9 / −25,0 | 35 |
| — | Univers équipondéré | +4,5 / +8,6 | +0,18 / +0,44 | −25,4 / −27,4 | — |
| — | Indice mondial (ACWI) | +9,8 / +10,8 | +0,59 / +0,56 | −21,9 / −25,7 | — |

## Note actuelle contre note recalibrée

Poids réglés sur la première moitié de l'historique seulement, jugés sur la seconde. Une proposition n'est retenue que si la note recalibrée fait mieux hors échantillon (IC et écart après frais).

| Agent | Section | IC hors échantillon actuel → recalibré | Écart après frais actuel → recalibré | Retenue | Raison |
|---|---|---|---|---|---|
| pays | ponderations | −0,061 → −0,060 | +0,1 % → +0,3 % | oui | hors échantillon, IC -0,061 → -0,060 et écart après frais +0,1 → +0,3 %/an |
| chef | poids → pays | −0,030 → −0,026 | −0,8 % → +0,5 % | non | hors échantillon, IC -0,030 → -0,026 et écart après frais -0,8 → +0,5 %/an |
| entreprises | ponderations | +0,011 → +0,016 | −1,4 % → −0,5 % | oui | hors échantillon, IC +0,011 → +0,016 et écart après frais -1,4 → -0,5 %/an |
| matieres_premieres | familles → metaux_precieux → ponderations | +0,002 → +0,042 | +10,6 % → +12,7 % | non | hors échantillon, IC +0,002 → +0,042 et écart après frais +10,6 → +12,7 %/an ; non proposée : ces pondérations ont déjà été recalibrées par le backtest de 2026-11 (proposition appliquée), pas de nouveau réglage sur presque les mêmes données avant 6 mois |
| matieres_premieres | familles → metaux_industriels → ponderations | +0,002 → +0,042 | +10,6 % → +12,7 % | non | hors échantillon, IC +0,002 → +0,042 et écart après frais +10,6 → +12,7 %/an ; non proposée : ces pondérations ont déjà été recalibrées par le backtest de 2026-11 (proposition appliquée), pas de nouveau réglage sur presque les mêmes données avant 6 mois |
| matieres_premieres | familles → energie → ponderations | +0,002 → +0,042 | +10,6 % → +12,7 % | non | hors échantillon, IC +0,002 → +0,042 et écart après frais +10,6 → +12,7 %/an ; non proposée : ces pondérations ont déjà été recalibrées par le backtest de 2026-11 (proposition appliquée), pas de nouveau réglage sur presque les mêmes données avant 6 mois |
| matieres_premieres | familles → agricoles → ponderations | +0,002 → +0,042 | +10,6 % → +12,7 % | non | hors échantillon, IC +0,002 → +0,042 et écart après frais +10,6 → +12,7 %/an ; non proposée : ces pondérations ont déjà été recalibrées par le backtest de 2026-11 (proposition appliquée), pas de nouveau réglage sur presque les mêmes données avant 6 mois |

- `agents/pays/config.json` (ponderations) : croissance_pib 0.2 → 0.164, indicateur_avance 0.15 → 0.123, inflation 0.2 → 0.344, taux_reel 0.15 → 0.123, valorisation 0.15 → 0.123, momentum 0.15 → 0.123
- `agents/entreprises/config.json` (ponderations) : croissance_ca 0.07 → 0.049, croissance_benefice 0.06 → 0.042, conversion_cash 0.05 → 0.077, dette_ebitda 0.05 → 0.038, couverture_interets 0.03 → 0.021, roic 0.06 → 0.065, per_secteur 0.06 → 0.042, ev_ebitda_secteur 0.04 → 0.028, momentum_12m 0.06 → 0.07, fscore 0.06 → 0.042, fcf_yield 0.05 → 0.035, benefices_normalises 0.03 → 0.021, roic_wacc 0.05 → 0.058, regularite 0.04 → 0.066, rendement_actionnaire 0.03 → 0.053, altman_z 0.04 → 0.049, mscore 0.02 → 0.032, goodwill_actif 0.02 → 0.017, current_ratio 0.02 → 0.014, marge_brute 0.03 → 0.05, capex_amortissements 0.01 → 0.007, intensite_rd 0.01 → 0.007, evolution_actions 0.01 → 0.017

## Entretien de la méthode (chef d'orchestre et trader)

Combinaisons en service (agents/chef/config.json → selections) rejugées hors échantillon avec les règles de ce rapport. Garde-fous : retrait seulement après deux mois « Non confirmée » de suite ; ajout seulement si la combinaison passe le seuil corrigé des essais sur l'apprentissage et bat l'indice et le momentum seul hors échantillon, une seule par trimestre ; aucun changement si le panier proposé (union des combinaisons) ne fait pas mieux hors échantillon.

### Entreprises américaines

| Combinaison en service | Verdict | Écart à l'indice (hors échantillon) | Écart au momentum seul |
|---|---|---|---|
| M-score de Beneish + Goodwill / actif | Non confirmée | −2,4 pt/an | −3,1 pt/an |
| Goodwill / actif + Rendement du FCF | Prometteuse (non significative) | +6,6 pt/an | +5,9 pt/an |
| Conversion du bénéfice en cash + Goodwill / actif + Rendement du FCF | Prometteuse (non significative) | +3,1 pt/an | +2,4 pt/an |

Candidate à l'ajout : aucune (Marge brute + Régularité + Conversion du bénéfice en cash : sous le seuil corrigé des essais sur l'apprentissage (t = +3,16, seuil +3,24), ne bat pas l'indice hors échantillon, ne bat pas le momentum seul hors échantillon; Marge brute + Conversion du bénéfice en cash + Z-score d'Altman : sous le seuil corrigé des essais sur l'apprentissage (t = +3,15, seuil +3,24), ne bat pas l'indice hors échantillon, ne bat pas le momentum seul hors échantillon; Rendement pour l'actionnaire + Évolution du nombre d'actions : sous le seuil corrigé des essais sur l'apprentissage (t = +3,12, seuil +3,24)).

### Matières premières

| Combinaison en service | Verdict | Écart à l'indice (hors échantillon) | Écart au momentum seul |
|---|---|---|---|
| Niveau historique + Positionnement CFTC | Prometteuse (non significative) | +6,5 pt/an | +12,4 pt/an |

Candidate à l'ajout : aucune (aucune combinaison retenue hors service).

**Recalibrage du mois à valider : nouvelles pondérations (agent pays, agent entreprises)**
- pondérations : agents/pays/config.json → ponderations — hors échantillon, IC -0,061 → -0,060 et écart après frais +0,1 → +0,3 %/an
- pondérations : agents/entreprises/config.json → ponderations — hors échantillon, IC +0,011 → +0,016 et écart après frais -1,4 → -0,5 %/an

Non proposé :
- M-score de Beneish + Goodwill / actif « Non confirmée » ce mois-ci, pas le mois précédent : conservée (retrait seulement après deux mois de suite)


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

- FRED (CSV public) : 6 lecture(s) réussie(s), 0 en échec
- Yahoo Finance (yfinance) : 449 lecture(s) réussie(s), 2 en échec (COLO : 'COLO')
- OCDE (indicateur avancé) : 2 lecture(s) réussie(s), 0 en échec
- OCDE (inflation) : 2 lecture(s) réussie(s), 0 en échec
- BRI (taux directeurs) : 1 lecture(s) réussie(s), 0 en échec
- FMI (croissance du PIB) : 1 lecture(s) réussie(s), 0 en échec
- SEC (XBRL companyfacts) : 560 lecture(s) réussie(s), 0 en échec
- CFTC (Commitments of Traders) : 2 lecture(s) réussie(s), 0 en échec
- EIA (fichiers historiques) : 3 lecture(s) réussie(s), 0 en échec

## En bref

1. **Ce qui anticipe** (« Garder », jugé hors échantillon) : Niveau historique (matières), Rendement pour l'actionnaire (entreprises), Évolution du nombre d'actions (entreprises).
2. **Combinaisons** : 85 essais, confirmées après correction des essais multiples : aucune.
3. **Ce qui n'anticipe pas** (« Supprimer ») : Croissance du PIB — variation 6 mois (pays), Indicateur avancé (OCDE) — variation 6 mois (pays), Taux réel (pays), Note globale sans règle de prudence (pays), Cycle de conversion du cash (entreprises), Devise sur 3 mois — variation 6 mois (pays), et 15 autres.
4. **Ce qui marche à l'envers**, nettement (t ≤ −2) : Indicateur avancé (OCDE) (pays), Devise sur 3 mois (pays).
5. **Momentum seul** (meilleurs 20 % sur 12 mois hors dernier mois), face à l'indice hors échantillon : pays +0,9 pt/an, entreprises +0,7 pt/an, matières −6,0 pt/an.
6. **Bat le momentum seul** (après frais, hors échantillon) : Note globale actuelle matières (+18,7 pt/an, non significatif), Note recalibrée matières (+21,2 pt/an, non significatif), combinaison Rendement pour l'actionnaire + Évolution du nombre d'actions (entreprises, +0,1 pt/an, non significatif), combinaison Conversion du bénéfice en cash + Z-score d'Altman (entreprises, +3,1 pt/an, non significatif), combinaison Niveau historique + Positionnement CFTC (matières, +12,4 pt/an, non significatif).
7. **Ne bat pas le momentum seul** : Note globale actuelle pays (−5,4 pt/an, non significatif), Note recalibrée pays (−5,9 pt/an, non significatif), Score du chef d'orchestre pays (−6,0 pt/an, non significatif), Score recalibré pays (−5,0 pt/an, non significatif), Note globale actuelle entreprises (−2,5 pt/an, non significatif).
8. Bilan : sur 8 notes, 2 font mieux que le momentum seul hors échantillon : la règle sans analyse reste la référence à battre.
9. Prudence : univers actuel (biais du survivant), petits univers pour les pays et les matières, écarts souvent non significatifs.
10. **Recalibrage du mois à valider : nouvelles pondérations (agent pays, agent entreprises)** (pull request à valider ; rien n'est appliqué sans elle).
