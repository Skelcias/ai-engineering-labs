# Lab 01 — Workflow patterns

## Objectif
Coder à la main les patterns de l'article d'Anthropic « Building Effective Agents » sur un seul cas :
le support client d'une boutique en ligne.
Chaque pattern est mesuré contre une vérité terrain, pour savoir expliquer en entretien lequel choisir et pourquoi.

## Compétences visées
06.1 prompt engineering · 06.2 sorties structurées · 07.1 workflows · 07.2 agent · 08.2 jeu d'éval ·
08.3 métriques · 10.5 coût et latence · 02.4 tests

## Données
- `data/messages.json` : 120 messages clients issus du dataset Bitext, 6 intents. Chaque ligne contient :
  - `intent` : l'intention attendue ;
  - `instruction` : le message du client ;
  - `expected` : la vérité terrain. `order_id` pour 39 lignes, `refund_amount` pour 3, vide pour les autres.
- `data/carts.json` : liste de 208 paniers DummyJSON qui servent de « commandes ».
  Champs : `id`, `userId`, `discountedTotal`, `products[{title, quantity, discountedTotal}]`.
  Tous les `order_id` attendus existent dans les paniers.
- Préparation : `scripts/prepare_messages.py` et `scripts/fetch_carts.py`.

## Étapes (`src/`)
| Fichier | Pattern | Statut |
|---|---|---|
| 00_hello.py | test de la sortie structurée | ✅ |
| 01_chain.py | chaînage LLM → code → LLM | 🚧 |
| 02_router.py | routage | ⏳ |
| 06_agent.py | agent (boucle avec outils) | ⏳ |
| 03 à 05 | parallélisation, orchestrateur-workers, évaluateur-optimiseur | ⏳ |

Ordre : 01 → 02 → 06 → 03 à 05. Ensuite : tests et CI, puis README, puis oral.

## Contraintes
- Le LLM extrait et rédige ; le code décide. Vérifier qu'une commande existe, c'est du code, pas du prompt.
- `order_id` : uniquement s'il est écrit dans le message, sinon `null`. Un id inventé compte comme une hallucination.
- Toujours tester sur 10 messages avant de lancer les 120.
- Chaque script écrit `results/<script>.jsonl` (une ligne par message) et un résumé chiffré.
- Mêmes métriques pour tous les patterns, pour pouvoir les comparer.

## Métriques
Par message, puis agrégées sur l'ensemble :
- `intent_ok` : l'intent prédit est l'intent attendu ;
- `order_ok` : l'`order_id` prédit est celui attendu (`None` prédit pour `None` attendu compte juste) ;
- `hallucination` : `None` attendu mais un id prédit ;
- `error` : `None`, `"refusal"` ou nom de l'exception du SDK ;
- tokens d'entrée, de sortie et de raisonnement, latence, coût estimé.

## Terminé quand
- [ ] Les scripts 01 à 06 tournent sur les 120 messages et écrivent leurs résultats
- [x] Réglage de `reasoning_effort` par nœud sur 01_chain : `low` sur la réponse ne change presque rien (tâche trop simple)
- [ ] Tests pytest sur la partie code (`check`, métriques) et CI GitHub Actions
- [ ] README : tableau comparatif des patterns et 3 enseignements
- [ ] Arthur sait expliquer à l'oral quand choisir chaque pattern

## Où j'en suis
Mis à jour à chaque fin de séance. Dernière séance : 30 nov. 2026.

**Fait**
- 01_chain fonctionne de bout en bout : `extract()` → `check()` → `draft_reply()`, scoring, JSONL + résumé JSON.
- Jeu de test : 5 messages par intent (30) + `data/edge_cases.json` (7 cas écrits à la main :
  `cancel_order` sans id, id inexistant `1511`, `track_order` sans id, 4 distracteurs numériques).
- Erreurs : `try/except openai.OpenAIError` dans `run_chain()`, champ `error`. `complete()` laisse remonter les exceptions.
- `EXTRACT_REASONING_EFFORT="medium"`, `REPLY_REASONING_EFFORT="low"`, les deux dans le nom de fichier et le résumé.
- Run 37 messages : 100 % intent et order, 0 % hallucination (distracteurs compris), 0 erreur,
  p50 2,7 s, p95 3,5 s, 0,0033 $. `low` sur la réponse : 26 vs 28 tokens de raisonnement/msg, gain négligeable.
- Error analysis faite sur le run 33 et le run 37.

**Décisions**
- `check_reply` (assertions regex sur la réponse) abandonné : faible valeur. Remplacé plus tard par un LLM-as-judge
  (sert aussi d'évaluateur au pattern 05).

**Problèmes repérés**
- `draft_reply()` : `Order: none` dans le contexte pousse le LLM à demander un id en `ok` (1 `complaint` sur 5),
  malgré l'interdiction dans le prompt.
- Une réponse en français à un message anglais (« reclamation »).

**À documenter dans le README** : propagation d'erreur dans la chaîne (mauvais intent → mauvais statut) ·
`refund_amount` non évalué · pas de suivi de livraison dans les paniers · 1 erreur sur 33 = bruit
(le message « compensations » raté puis réussi à config égale) · latence très variable d'un run à l'autre.

**Prochaine action**
Corriger `Order:` dans `draft_reply()` (ne rien envoyer quand aucune commande n'est nécessaire).

**Ensuite**
1. Module d'éval partagé (dataset, `score`, agrégation, écriture des résultats).
2. pytest sur `check`, `score`, agrégation (sans appel API), puis CI GitHub Actions.
3. Run sur les 120 messages (240 appels), README : résultats et limites.

**Questions ouvertes** : aucune
