# EnemyMechanics v0.113.0.1

This catalog describes the **population of possible combat entries** for 53 single-player A0 encounters. Each record contains 128 independently seeded, ordered spawn samples and a local table of move graphs deduplicated by complete graph contents. Joined enemy rows retain position, HP, block, powers, initial node, resolved opening node, register and graph variant. Counts from the sample estimate the joint opening law. The largest binomial standard error for an event frequency is 0.0442. Unobserved openings may have positive probability.

From the CORE repository root:

```python
from engine.EnemyMechanics.catalog import mechanism, read_catalog
from engine.EnemyMechanics.encoder import encode

rules = mechanism("KNOWLEDGE_DEMON_BOSS")
features = encode(read_catalog()["entries"]["KNOWLEDGE_DEMON_BOSS"])
```

The Rust exporter reads the compiled `MonsterAi` state tables from a separate spawn-only process. No combat action or terminal label is needed. Edge endpoints, move intents, static random branch weights, cooldowns, repetition filters and ordered conditional alternatives retain their original meaning. Static random weights must be filtered and normalized against legal history before any use as transition probabilities. Unknown predicates carry their Rust scope (global, owner, counter). The counter threshold in Knowledge Demon's curse branch is separately annotated. Dynamic table edits, runtime power interactions and additional effects inside arbitrary callbacks can be missing. A named move with telegraphed intent supplies only its visible template.

`template` attaches audited callback components and an explicit coverage tag. `POWER` uses trigger, target and effect roles; the amount comes from each sampled power instance. Linked Reattach requires a living sibling with the matching power, Skittish uses an unblocked card hit and a per-turn latch, and the sampled initial block includes first-round grants. Plating's tensor describes its recurring block grant; timing exceptions and stack decay are outside that tensor. The Ovicopter summon annotation describes up to three available egg slots. The sample stores the initial roster. Future summons and revivals are move/power effects, with incomplete coverage of the spawned creatures' subsequent graphs.

The numeric encoding follows directed graph endpoints for three hops, records neighbor envelopes and destination features weighted by edge attributes, then pools over nodes, ordered enemy slots and joint spawn samples. Conditional edge priority and successor envelopes are structural descriptors. Their values are not sampled probabilities. A fixed seeded projection reduces the vector to 67 coordinates; the training model learns its embedding and deck interaction. Enemy, encounter and node names are used only for resolution or audited semantic annotations. They never become numeric identity embeddings in the mechanism-only arm. The exporter, structured catalog and numeric encoder may be used separately.

[Experiment, version pins and validation](../../docs/m1-core-d1.1-enemy-encoding.md) · [Frozen catalog](../../experiments/m1-core-d11/evidence/catalog.gz)
