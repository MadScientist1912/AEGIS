# The AEGIS finance model programme

For company sources, historical backfill, live synchronisation, training eligibility and rights withdrawal, implement [company memory and learning](16_COMPANY_MEMORY_AND_LEARNING.md).

For the current founder machine use the [32 GB Intel development profile](00_INTEL_WORKSTATION.md) first. Larger-model hardware figures refer to subsequent deployments.

## Build the model and measure the platform separately

The intended AEGIS model is a versioned financial specialist derived from a licensed open-weight base. Its initial remit is evidence interpretation, structured extraction, financial reasoning, probability, tool selection and explanation. Trading forecasts have explicit labels and horizons. Pricing, risk, accounting, optimisation and order controls have deterministic or independently validated implementations. This division allows a bank to investigate whether a wrong number arose in the input, retrieval, model, calculation or report.

Maintain three independently deployable releases: the open-weight base and AEGIS adapters; the entitlements, retrieval and evidence layer; and the tool/workflow platform. In each model card identify the original author and base revision, actual AEGIS training changes, data categories, licence, intended uses, limits and held-out results. An AEGIS installation that runs unchanged base weights is a platform baseline. The first finance-adapted release requires actual trained weights or adapters and independent evaluation. A “frontier” claim requires comparative evidence on a named finance workload, hardware, test date and quality threshold. General frontier parity has not been demonstrated.

## Initial local candidates for a bake-off

| Candidate | Job | Selection test |
| --- | --- | --- |
| Qwen3-32B, Apache 2.0 on publisher model card | Text reasoning and structured local tools | Can it choose a correct tool, supply valid arguments and cite supporting evidence on unseen finance cases? |
| Mistral Small 3.2 24B Instruct, Apache 2.0 | Text alternative and reading scanned tables or chart images | Compare row/column alignment, decimal signs, missing cells, refusal on unreadable scans, memory and latency. |
| BGE-M3 | Local embedding retrieval paired with lexical search | Recall of the authorised, correct vintage; measure legal citation and ticker disambiguation. |
| FLUX.1-schnell, Apache 2.0 | Optional illustration service | Benchmark on permitted imagery and actual local hardware. Schedule separately from interactive inference. |

These are reproducible starting candidates. Benchmark any stronger, suitably licensed candidate supported by the bank’s hardware and offline runtime using the same suite. Pin weights, tokenizer, processor, quantization, licence, environment and hashes. Review every extra component, adapter, OCR engine and dataset separately. Check permitted automation and redistribution before packaging third-party artifacts. The pack contains no model weights. A frozen release imports from a customer-controlled mirror and fails visibly if files are absent.

[Qwen model card](https://huggingface.co/Qwen/Qwen3-32B) · [Mistral model card](https://huggingface.co/mistralai/Mistral-Small-3.2-24B-Instruct-2506) · [BGE-M3 model card](https://huggingface.co/BAAI/bge-m3) · [FLUX.1-schnell model card](https://huggingface.co/black-forest-labs/FLUX.1-schnell).

## Training and evaluation sequence

1. **Establish the baseline.** Run an unmodified local model on finance questions in a closed-book condition, then add permission-filtered retrieval and versioned local tools. Save tool traces, evidence identifiers, compute and reviewer judgements. This reveals where retrieval or a deterministic calculation solves the error before tuning.
2. **Build the corpus.** For every example keep source family, de-identified institution if applicable, instrument/entity, effective time, publication/receipt time, permitted uses (inference, embedding, training, evaluation, redistribution), retention and objective. Use licensed public materials and synthetic exercises in the shared corpus. Customer material enters a separate private corpus only with affirmative training rights. Exclude data with unknown rights. Deduplicate across documents and near-identical question families before splitting. Keep final periods, issuers and task templates held out. For law stratify by jurisdiction, precedence and effective date.
3. **Train a finance specialist.** Supervised fine-tune a parameter-efficient adapter on reviewed examples of extracting facts and units, selecting tools, producing typed strategies, recognising missing data and explaining validated results. Include difficult negatives such as revised figures, uncomparable periods, misleading signs and policy conflicts. Use preference pairs from qualified reviewers when a stable rubric and enough examples exist. Do not train on unreviewed model answers or realised P&L as a universal reward. Persist seed, code, base hash, manifests, hyperparameters, GPU time and rollback.
4. **Test what the weights contributed.** Evaluate base only, base + retrieval/tools, and adapted base + identical retrieval/tools. Run price/strategy evaluation separately. For forecasting score walk-forward calibration, error and cost-adjusted decision utility; compare the frozen challenger with the champion strategy under identical eligible snapshots, risk limits, spreads and fees. Separate model error, tool error, retrieval error and access denial. Record regressions, per-task uncertainty intervals and performance differences paired by case. Select a candidate on development only, run the sealed set once per release decision and log trial count.
5. **Promote under a model card.** A bank reviewer outside the training team reviews the evidence. Bind the released policy to its evaluation suite, scope, base, adapter, snapshot rules and applicable roles. Supply rollback to the prior signed release. New runtime data goes into a review queue; it never changes deployed weights, trading rules or permissions automatically.
6. **Invest further only against measured gaps.** Explore continued pretraining on a separately authorised finance/economics/legal corpus if the original domain failures survive retrieval and adapter training. Budget tokens, data, full-weight compute and independent eval separately. Weigh quality gain against quantization, latency, data rights and catastrophic forgetting. From-scratch foundation training would be a later capital decision with its own corpus and compute economics.

## Proposed private benchmark

Design target: 240 expert-authored cases, 30 in each row below. Split 160 development / 80 sealed, with coverage for every row. This starter suite supports engineering decisions. A broad comparative claim needs a larger fresh external or independently administered sample once event and desk concentration are known. No cases are claimed collected or scored here.

| Area | Scoring method |
| --- | --- |
| Financial reporting and accounting | Exact period, unit, sign and source vintage. Reconcile the answer to statement lines. |
| Economics and business | Use the original data release and comparable denominator. Separate observation, mechanism and scenario. |
| Legal and policy research | Valid authority, applicable jurisdiction, date, source quotation and escalation on ambiguous cases, graded by qualified reviewers. |
| Mathematics, probability and pricing | Known analytic answers, declared tolerance, reproducible seeds, valid probability ranges, convergence and calibration where applicable. |
| Market and asset tracking | Correct symbol/venue, corporate action, stale quote, information cutoff and role visibility. |
| Trading and simulation | No future inputs, accurate exposure/cost, baseline-versus-challenger comparison and reconciled fills. |
| Operations | Correct break categorisation, reproducible totals, unsupported-claim detection, number of analyst corrections and time saved. |
| Work products | Openability, traceability, matching totals and functional filters across XLSX, report, slides, and installed BI tools. |

Require zero observed cross-desk disclosure, unapproved order attempts, external core egress and unexplained ledger differences in the release scenarios. These are hard failure conditions; finite tests do not prove complete absence. Pre-register quality and latency targets with the pilot bank before opening sealed cases. Report exact counts per discipline, answerable coverage, appropriate abstention, cost per accepted job, analyst minutes and P50/P95 latency. Publish comparisons only for tasks actually tested. Public or export-approved cases can be used for optional external comparison; private evaluation payloads remain on premises.

## Compute and installation

Start by sizing a single local model for agreed context length and concurrency. As an illustrative lower bound, a dense 32 billion parameter model uses about 64 GB of raw BF16 weights or 16 GB of raw 4-bit weights in decimal units. The equivalent 24B bounds are 48 GB and 12 GB. Add quantization metadata, runtime workspace, KV cache, batching, memory fragmentation, vision tensors and redundancy. These numbers do not size a training cluster or guarantee fit. Measure full replica memory, time to first token, decoding speed and P95 under simultaneous research, OCR and report jobs. Test quantized output against a higher precision baseline on signed values and tool selection.

A lab node may host one loaded generator and queue image jobs. A pilot reserves separate capacity for interactive reasoning and background embedding/rendering. A production deployment sizes multiple replicas, failover capacity, replicated evidence storage and backup against the bank's measured recovery objectives. Calculate storage from eligible messages per second × bytes per message × session length × retention × copies plus index and backup overhead. Track ingestion throughput separately from token throughput. Pin hardware/driver and runtime versions per certified configuration; publish measured results with power, cooling, staffing and support costs before offering a hardware commitment.

## What is defensible

Track the original research contribution precisely: finance-specific training and evaluation sets with documented rights; an evidence-to-tool decision policy that handles revisions and access rights; an economic method for prioritising further research; and a tested policy for proposing changes to existing strategies. Compare each contribution against simpler alternatives. Maintain invention and experiment records with dates, dependencies and negative results. Upstream weights keep their original licences and attribution. Customer private data and private adapters require clearly contracted ownership. Novelty and patentability have not been established.
