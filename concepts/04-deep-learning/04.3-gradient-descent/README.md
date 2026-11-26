# 04.3 · Descente de gradient

## Objectif
Comprendre la descente de gradient sur le cas le plus simple : une fonction
à une variable, f(x) = (x − 3)², dont le minimum est connu (x = 3).

## Ce que fait ex01_gd_1d.py
- Part de x₀ = 10 et fait 20 pas : x ← x − η · f'(x), avec f'(x) = 2(x − 3)
- Teste 4 learning rates η : 0.1, 0.5, 1.0, 1.1
- Trace la parabole et la trajectoire pour chaque η, dans `graphs/gd_1d.png`

## Choix
- **1D d'abord** : le gradient se réduit à la dérivée, on voit tout sur un graphe.
- **Fonction quadratique** : à chaque pas, l'écart au minimum est multiplié
  par un facteur fixe :
  x − 3 ← (1 − 2η)(x − 3).
  Le comportement se prédit donc à l'avance.

## Ce que j'ai observé
| η   | facteur 1 − 2η | x après 20 pas | comportement |
|-----|----------------|----------------|--------------|
| 0.1 | 0.8            | 3.08           | converge lentement, sans dépasser |
| 0.5 | 0              | 3.0            | atteint le minimum en 1 pas |
| 1.0 | −1             | 10.0           | oscille entre 10 et −4, ne bouge jamais |
| 1.1 | −1.2           | 271.4          | diverge, chaque pas aggrave l'écart |

- η trop petit : lent. η trop grand : on saute par-dessus le minimum.
- Condition de convergence ici : |1 − 2η| < 1, soit 0 < η < 1.

## Vérifications
- Dérivée calculée à la main : (u²)' = 2u' · u, donne 2(x − 3)
- x final cohérent avec le facteur (1 − 2η)²⁰ appliqué à l'écart initial de 7

## Notions couvertes
Descente de gradient, dérivée, learning rate, convergence, oscillation,
divergence.
