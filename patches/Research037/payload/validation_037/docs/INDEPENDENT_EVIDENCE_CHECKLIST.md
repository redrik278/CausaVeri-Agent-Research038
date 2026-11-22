# Independent evidence intake (not automatically satisfied)

## External visual data

The existing `causaveri034.external` evaluator accepts an independent, real-image folder. Use **genuinely new camera photographs** (not MiniGrid-generated images) with independently prepared human annotations, a manifest CSV, image hashes, and permissions. The previous evaluator expects fields: `image,front_type,source_id,split`, with `split=heldout` for each test image. Choose tasks where `front_type` labels make sense; unconstrained natural images are not directly interchangeable with MiniGrid doors, and label ontologies need careful auditing.

**DO NOT** mark source IDs alone as proof of independence. A third party should check collection dates, provenance, annotation policy, and licensing before any external-generalization claim. The evaluator can record prediction accuracy but cannot certify those facts automatically.

## Independent mechanism families

The 037 new procedural families are intentionally held out from the earlier learner's training records. Their **definitions were still written inside the project**. A genuinely independent benchmark would require a separately designed, versioned set of intervention mechanisms and evaluation rules from another investigator or an already published benchmark, with no tuning on the held-out test. Provide definitions, seeds, code commit, and observer-independent success verifier. Retain all failure records.

## Fair strong published neural benchmark

The existing upstream PPO checkpoint was evaluated on a different observation interface (partial symbolic versus known public map/start for the mechanism planner), with an unequal training budget. Thus its low returns **cannot demonstrate causal-agent superiority**. For a fair comparison, agree *before training* on the same action/observation definitions, layout knowledge, total training environment interactions, model-selection budget, number of training seeds, held-out task seeds, episode cap, reward function, and success-verifier identity. Cite the actual upstream source revision and include checkpoint hashes. Never label `causaveri036.models.NeuralHistory42` a faithful published PPO replication.

## Formal causal structure

Controlled effects in our manually implemented physical gate filter do not recover an unknown structural causal model. For a defensible identification claim, state the variables and interventions, exogenous-confounder assumptions, identifiability conditions, and falsifiable held-out predictions in advance. Show interventions that distinguish competing models and include identifiability counterexamples and sensitivity analyses.

The current package does not supply independent test definitions, real camera images, or new observation-matched published PPO weights. **These are research inputs, not tasks that can be completed by a ZIP alone.**
