# Labo maths, base : règles

« Probabilité, pas prévision. » Informatif : aucun signal, aucune note, aucune sélection, aucun ordre. Aucune IA.

Cours quotidiens Yahoo Finance sur 10 ans au plus, ajustés des dividendes et divisions, séances terminées seulement. Chaque mesure
n'utilise que le passé. Historique trop court ou cours irréguliers (multipliés ou divisés par plus de 3 en une séance) : mesure absente.

- **Tendance** : gain à 3, 6 et 12 mois, divisé par la variation habituelle de l'actif sur la même durée (volatilité des 250 dernières
  séances). En dessous de 0,5 : sans tendance nette ; au-delà de 1 : mouvement plus grand que d'habitude.
- **Volatilité** : variation des 20 dernières séances, ramenée à un an ; rang parmi ses valeurs des 5 dernières années.
- **Excès** : écart à la moyenne 200 jours et baisse depuis le plus haut, chacun avec son rang dans l'historique disponible (10 ans au plus).
- **Fourchette à 1 mois (21 séances)** : 1 000 mois fictifs composés de morceaux de 5 séances tirés dans les 2 dernières années (504
  séances) de l'actif. Pas de loi normale : les vraies chutes et les vrais bonds sont repris tels quels. La moyenne est remise à zéro :
  la fourchette ne suppose ni hausse ni baisse. Zones où tombent 50 % et 90 % des tirages.
- **Réussite passée** : la même fourchette est recalculée à des dates passées, tous les 21 séances, avec les seules données connues
  alors. On affiche combien de fois le cours y est vraiment tombé. Moins de 30 essais : peu fiable. Cible : 50 et 90 fois sur 100.

## Page « Labo maths »

- **Jauges** de S&P 500, Nasdaq 100, or, pétrole et Bitcoin (Bitcoin : jours de semaine seulement, pour compter 252 séances par an comme les autres).
  Tendance (force à 6 mois) : calme sous 0,5, tendue au-delà de 1,5. Volatilité (rang) : calme sous 33, tendue au-delà de 80.
  Excès (rang de l'écart à la moyenne 200 jours) : calme de 20 à 80, tendu dans les 5 % extrêmes.
- **Phrase** : « tendus » si plus de la moitié des actifs mesurés ont une volatilité ou un excès tendu ; « calmes » si aucun ne l'est et que plus
  de la moitié ont une volatilité calme ; sinon « normaux ». Moins de 3 mesures de 5 jours au plus : pas de phrase.
- **Actifs les plus tendus** : écart à la moyenne 200 jours dans les 5 % extrêmes de leur historique, classés par écart divisé par la volatilité d'un an.
  Mesure de 10 jours au plus et fourchette fiable exigées.

## Modèles avancés (5 grands actifs)

Chaque prévision est rejouée dans le passé à partir de 3 ans de cours, avec les seules données connues alors. Un modèle n'est affiché que si son
erreur est nettement plus basse que celle de la méthode simple (test de Diebold et Mariano, t > 1,28, moyenne des actifs à chaque date).
Sinon il est masqué, et la page le dit.

- **GARCH(1,1)** : variance des 21 séances suivantes, réglages refaits tous les 6 mois. Il doit battre deux méthodes simples : la volatilité
  récente (lissage 0,94) et la moyenne de tout le passé. Erreur : QLIKE, mois sans recouvrement.
- **Régimes de Hamilton** : 2 états (calme, agité), réglages refaits tous les ans, probabilité filtrée seulement. Mêmes adversaires que GARCH.
- **Expected Shortfall 95 %** à une séance : historique des 504 dernières séances, ou même historique remis à l'échelle de GARCH s'il fait mieux
  (erreur de Patton, Ziegel et Chen, chaque séance).
- **Kelly** : un quart de Kelly, entre 0 et 100 %, comparé à une part fixe égale à sa moyenne (gain composé). Taux sans risque : bons du Trésor à 3 mois.
- **Black-Scholes** : fonds SPY, QQQ, GLD, USO, IBIT, échéance de 20 à 45 jours, option la plus proche du prix à terme (tiré du couple
  achat-vente). Prix : milieu achat-vente si l'écart est d'au plus 20 %, sinon dernier échange de la dernière séance. C'est un prix de marché, pas une prévision.
- **Sharpe dégonflé** : meilleur des portefeuilles du backtest (60 mois au moins). Essais comptés comme indépendants (sévère) ; asymétrie et queues
  supposées normales, faute de détail dans le backtest.

## Détecteur d'écarts

Un modèle simple dit une chose, le marché une autre. L'écart est classé parmi tous ses écarts passés (depuis 2004 au plus, 5 ans au moins), avec ce qui
était connu à chaque date. Inhabituel : parmi les 5 % les plus hauts ou les plus bas. Deux alertes au plus, les plus extrêmes.

- **Options** : VIX (S&P 500) et VXN (Nasdaq 100) contre la volatilité prévue à un mois (GARCH s'il est retenu, sinon volatilité récente). Écart en
  rapport. Vert : bon marché ; orange : chères ; gris : normal.
- **Indice contre moyenne de ses actions** : SPY moins RSP (chaque action compte autant), sur 3 mois.
- **Actions contre crédit** : S&P 500 sur 3 mois, moins ce qu'indiquent les obligations risquées (HYG moins IEF).
- **Or contre taux réels et dollar** : or sur 3 mois, moins ce qu'indiquent le taux réel à 10 ans (FRED, DFII10) et l'indice dollar.
- **Cours contre bénéfices** : S&P 500 sur un an, moins les bénéfices après impôts des entreprises américaines (FRED, CP), supposés connus 90 jours
  après la fin du trimestre. Ce sont les chiffres révisés d'aujourd'hui, pas ceux publiés à l'époque.
- Relations (crédit, or) : moindres carrés sur 3 ans, terminés un trimestre avant la date jugée.
- **Ce qui a suivi** : écarts semblables espacés d'au moins un trimestre ; fréquence comparée à l'habitude. Moins de 5 cas : pas de chiffre.
- **Non fiable** : donnée absente, de plus de 7 jours (bénéfices : 230 jours), historique trop court, ou au moins deux des six géants américains qui
  publient dans les 7 jours (options et bénéfices).

Limites : matières premières = contrats à terme enchaînés (un changement de contrat peut créer un faux saut) ; une crise absente des 2
dernières années n'est pas dans la fourchette ; pays = fonds coté aux États-Unis, en dollars.
