# 04.2 · Fonction coût

## Objectif
Mesurer à quel point la sortie du réseau est loin de la bonne réponse,
avec un seul nombre : le coût.

## Ce que fait ex01_cost.py
- Reprend le MLP 784 → 16 → 16 → 10 de 04.1, réécrit de façon générique :
  `init_params` renvoie une liste de couples (W, b), `forward(x, params)`
  boucle sur les couches.
- Sortie passée dans une softmax : 10 probabilités positives qui somment à 1.
- Cible `y_true` en one-hot : `[0, 0, 1, 0, …]` pour un 2.
- Coût = SSE (Sum of Squared Errors) : Σ (y_pred − y_true)²

## Choix
- **Softmax** : softmax(z_i) = e^{z_i} / Σ e^{z_j}. L'exponentielle rend tout
  positif, la division normalise à 1.
- **On soustrait max(z) avant l'exponentielle** : le résultat est identique,
  mais e^z ne peut plus déborder (vers e^710, NumPy renvoie `inf`, puis `nan`).
- **`axis=0`, `keepdims=True`** : une colonne = une image, donc max et somme
  sur les 10 classes de chaque image. Prêt pour les batchs (784, batch).
- **SSE plutôt que MSE** : le plus simple pour comprendre. La MSE divise
  par n, ce qui rend le coût indépendant de la taille du batch.

## Ce que j'ai observé
- Réseau non entraîné, entrée `linspace`, cible = 2 : coût ≈ 1.02.
- Avec softmax + one-hot, la SSE est bornée entre 0 et 2. Le pire cas est
  une proba de 1 sur une mauvaise classe : 1² + 1² = 2.

## Vérifications
- Formes des W et des b, total des paramètres = 13 002
- Sortie (10, 1), positive, somme = 1
- Coût scalaire, compris entre 0 et 2
- `cost(y_true, y_true) == 0` : une prédiction parfaite donne un coût nul

## Pour la suite
Avec softmax, on utilise plutôt la cross-entropy : −Σ y_true · log(y_pred).
Avec la SSE, le gradient s'écrase quand le réseau se trompe avec assurance ;
avec la cross-entropy, il se simplifie en y_pred − y_true. À voir avec la
backprop.

## Notions couvertes
Fonction coût, SSE, MSE, one-hot, softmax, stabilité numérique,
broadcasting, cross-entropy (aperçu).
