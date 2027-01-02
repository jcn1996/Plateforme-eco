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

Limites : matières premières = contrats à terme enchaînés (un changement de contrat peut créer un faux saut) ; une crise absente des 2
dernières années n'est pas dans la fourchette ; pays = fonds coté aux États-Unis, en dollars.
