# Précédents historiques : règles fixées avant les résultats

Ces règles ont été écrites et enregistrées dans le dépôt **avant** le premier calcul (voir l'historique git). On ne les retouche pas
pour embellir un résultat ; toute modification doit être datée en bas de page. Informatif : aucun signal, aucun poids, aucun ordre.

## Données

- S&P 500 (`^GSPC`, clôtures depuis fin 1927) et Nasdaq Composite (`^IXIC`, depuis février 1971, plus long que le Nasdaq 100). Hors dividendes.
- VIX (`^VIX`, depuis 1990) ; part des actions du S&P 500 en hausse, recalculée sur les membres **actuels** (depuis 1990).
- FRED : taux directeur (`DFEDTAR` puis `DFEDTARU`, depuis 1982), taux à 10 ans et 3 mois (`GS10`, `TB3MS`, moyennes mensuelles), chômage (`UNRATE`), pétrole WTI (`WTISPLC`).

## Aucune donnée future

- Une situation commence à la clôture de la séance où tout ce qu'elle utilise est connu.
- Mois ou trimestre terminé : première séance du mois suivant. Taux et pétrole mensuels : pareil. Chômage : première séance à partir du 10 du mois suivant (après sa publication).
- Limite : le chômage est lu dans sa version révisée, un peu différente des chiffres publiés à l'époque.

## Un épisode ne compte qu'une fois

- Après un déclenchement, la situation doit d'abord se « réarmer » (condition indiquée ci-dessous).
- Deux cas d'une même situation sont séparés d'au moins 12 mois : aucune période n'est comptée deux fois, même à 12 mois.
- Calendrier : une fois par an (ou par mandat) par construction, sans autre condition.

## Les 32 situations

« Plus haut » = plus haute clôture des 12 derniers mois. Les familles 1 et 2 sont calculées sur chaque indice séparément.

1. **Chutes et rebonds**
   - −10 % puis −20 % sous le plus haut (réarmement : nouveau plus haut) ;
   - rebond de +10 % après une chute de 10 %, de +20 % après une chute de 20 %, depuis le point bas (réarmement : nouveau plus haut) ;
   - mois à −5 % ou pire ; mois à −10 % ou pire ; séance à −4 % ou pire.
2. **Séries et élans**
   - 5 mois de hausse d'affilée ; 3 mois de baisse d'affilée ; trimestre civil à +10 % ou mieux ; trimestre civil à −10 % ou pire ;
   - premier record historique depuis au moins 12 mois ;
   - passage au-dessus de la moyenne 200 jours après au moins 120 séances en dessous ; passage en dessous après au moins 120 séances au-dessus.
3. **Calendrier**
   - début janvier, mai, septembre, novembre ;
   - 1re, 2e, 3e et 4e année du mandat présidentiel américain (début janvier) ;
   - 5 premières séances de janvier en hausse ; en baisse.
4. **Peur et largeur**
   - VIX à 30 ou plus ; VIX à 40 ou plus (réarmement : sous 20) ; VIX revenu sous 20 après avoir atteint 30 ;
   - séance où au moins 90 % des actions montent.
5. **Économie**
   - première baisse du taux directeur américain depuis au moins 12 mois ;
   - taux à 10 ans sous le taux à 3 mois, pour la première fois depuis 12 mois ;
   - chômage : moyenne 3 mois au moins 0,5 point au-dessus de son plus bas des 12 mois précédents (réarmement : écart sous 0,1) ;
   - pétrole : +50 % en 12 mois ou plus (réarmement : sous +25 %).

## Mesures

- À 1, 3, 6 et 12 mois (calendrier) : nombre de cas, part de hausses, gain médian, pire cas.
- Écart : différence avec une période quelconque, c'est-à-dire tous les départs possibles depuis le début des données de la situation.
- Moins de 15 cas : « peu fiable ».
- Hasard : à 12 mois, le gain médian est comparé à 2 000 tirages d'autant de dates au hasard. Une situation « ressort » si moins de 10 % des
  tirages font aussi fort. Sur 30 situations sans aucun effet, environ 3 ressortiraient quand même : ce nombre est affiché à côté du nombre observé.
- Trajectoire sur 12 mois : médiane, zone où tombent la moitié des cas (25 à 75 %), pire cas réel (le plus mauvais à 12 mois).

## Affichage

- Une situation est « active » pendant les 3 mois (93 jours) qui suivent son déclenchement.
- 3 au maximum : les familles 1, 2, 4 et 5 avant le calendrier, puis la plus récente. Jamais choisies d'après leur résultat.

## Largeur du marché

- Part des actions du S&P 500 en hausse (dernière séance, moyenne 20 séances) et au-dessus de leur moyenne 200 jours.
- SPY (pondéré par la taille) contre RSP (même poids pour tous) à 1, 3 et 12 mois ; 11 fonds sectoriels à 1 et 3 mois.
- Biais : on n'utilise que les membres actuels de l'indice. Les sociétés sorties (rachetées, en faillite, rétrogradées) manquent, ce qui embellit le passé.

## Modifications

- 02/01/2027, au premier calcul : l'écart de 12 mois écartait à tort un 2 janvier précédé d'un 3 janvier l'année d'avant (73 débuts de janvier
  comptés au lieu de 98). L'écart ne s'applique plus au calendrier, qui revient une fois par an par construction. Aucun seuil n'a changé.
