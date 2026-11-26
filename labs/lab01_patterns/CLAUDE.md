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
- `parse_failed` : la sortie structurée est invalide ;
- tokens d'entrée, de sortie et de raisonnement, latence, coût estimé.

## Terminé quand
- [ ] Les scripts 01 à 06 tournent sur les 120 messages et écrivent leurs résultats
- [ ] Réglage de `reasoning_effort` par nœud sur 01_chain : coût et latence (Bitext trop simple pour que la précision bouge)
- [ ] Tests pytest sur la partie code (`check`, métriques) et CI GitHub Actions
- [ ] README : tableau comparatif des patterns et 3 enseignements
- [ ] Arthur sait expliquer à l'oral quand choisir chaque pattern

## Où j'en suis
Mis à jour à chaque fin de séance. Dernière séance : 26 nov. 2026 (matin).

**Fait**
- Données préparées. 00_hello validé.
- `common/llm.py` : `complete()` typé, transmet `**kwargs` au SDK (`reasoning_effort`, etc.).
- 01_chain fonctionne de bout en bout :
  - `extract()` → `check()` → `draft_reply()` (prompt par statut : `need_order_id`, `order_not_found`, `ok`) ;
  - `score()` : `intent_ok`, `order_ok`, `hallucination` (taux sur les messages sans id) ;
  - écrit `results/01_chain_<effort>_<provider>.jsonl` et un résumé JSON (config, métriques, tokens, coût, latence moyenne) ;
  - coût : `completion_tokens` inclut déjà les `reasoning_tokens`, ils sont soustraits pour ne pas les compter deux fois.
- Premier run : 10 messages, `medium` : 100 % intent et order, 0 parse failed, 2,8 s/msg, 0,0011 $.
- README du lab rédigé.

**Problèmes repérés**
- `SAMPLE_MESSAGES = DATA_MESSAGES[:10]` : les 10 sont des `cancel_order` (dataset trié par intent).
  Le 100 % ne vaut rien, et `hallucinations` vaut `null` (aucun message sans id).
- `common/llm.py` : le `except ValidationError` affiche l'erreur puis continue, et `completion` n'est
  pas défini → `UnboundLocalError`. De plus, le vrai cas réaliste est `LengthFinishReasonError`.
- Ligne `parse_failed` : ne garde pas les tokens de `extract()` (coût sous-estimé, impact quasi nul).
- `draft_reply()` et `extract()` partagent `REASONING_EFFORT`.

**Prochaine action**
Échantillon stratifié (quelques messages par intent, dont des messages sans id), relancer sur ces 10 messages et faire l'error analysis ligne à ligne.

**Ensuite**
1. Un `reasoning_effort` par nœud (`draft_reply` en `low` ou `none` : vérifier que le modèle l'accepte).
2. Vérifs déterministes de la réponse : demande d'id si `need_order_id`, id cité si commande trouvée, aucune action affirmée.
3. Remplacer `parse_failed` par un champ `error` (`refusal` / nom de l'exception) avec `try/except`.
4. Lancer sur les 120 messages.

**Questions ouvertes** : aucune
