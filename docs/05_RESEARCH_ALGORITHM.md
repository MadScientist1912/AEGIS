# AEGIS research and decision algorithm

## Research objective

Develop an algorithm that chooses which evidence to investigate and which portfolio action to propose using a shared, time-aware financial state. The proposed contribution is the coupling of evidence value, competing explanations, portfolio consequences and feedback from matured outcomes. This is a testable research programme. Its novelty and economic advantage require evidence.

TradingAgents already investigates specialist financial agent collaboration. RD-Agent automates quantitative research and model/factor development. TIEM combines temporal evidence retrieval with experience memory. Compare AEGIS against relevant implementations and published methods before making an originality claim. [TradingAgents](https://arxiv.org/abs/2412.20138) [RD-Agent](https://arxiv.org/abs/2505.15155) [TIEM](https://arxiv.org/abs/2608.13024)

## State representation

At decision time t define a state containing an eligible evidence snapshot E, temporal relationship graph G, hypothesis beliefs b, portfolio p, user mandate m, model version v, source coverage c and remaining research budget r. Every transition creates a new version with its triggering evidence IDs.

A hypothesis contains a target universe, economic explanation, alternative explanations, observable predictions, forecast horizon, invalidation conditions and assumptions. A proposed causal link needs an identification argument and evidence, and can remain a scenario assumption when that evidence is insufficient.

Mutually exclusive, collectively exhaustive alternatives form a hypothesis family with probabilities summing to one and an explicit unknown/other state. Overlapping narratives use separate event probabilities and a dependence model. Arbitrary agent opinions must not be normalized into mutually exclusive probabilities.

## Baseline implementation

Use a small set of interpretable forecast models and predeclared hypothesis templates. Language models can extract evidence and propose hypotheses through typed outputs. Numerical model services produce predictive distributions, diagnostics and calibrated probabilities. Start with simple historical-frequency, regularized regression and volatility baselines appropriate to the chosen dataset.

Estimate evidence likelihoods from training data or explicit synthetic likelihood tables in tests. Each estimate records its data window, sample count, uncertainty and calibration method. When likelihood estimation is unsupported, retain the hypothesis as qualitative and abstain from numerical probability updates.

For an eligible evidence event z, a valid mutually exclusive family can update using Bayes' rule.

```text
posterior[h] = likelihood(z | h, context) * prior[h]
posterior = normalize(posterior over the declared family)
```

Correlated reports from one underlying event form one evidence group. A copied article does not provide another independent likelihood update. Maintain source-origin links and tests for repeated/syndicated evidence.

## Portfolio utility

Define feasible actions A from the mandate, current positions and instrument mechanics. Include maintaining current positions and moving permitted capital to cash. The objective is expected portfolio change over a declared horizon, reduced by estimated trading costs and a selected downside-risk penalty.

```text
V(b, p, t) = max over feasible a of U(a | b, p, t)
U = expected NAV change in base-currency units
    - estimated fees and execution costs
    - lambda * expected shortfall loss
```

Compute expected shortfall over the scenario distribution at a configured confidence level. Use the same currency units for all terms and record lambda. Hard exposure, cash, permission and risk constraints remain outside the learned objective. Optimize a small discrete candidate-action set initially so results are auditable. Evaluate a continuous constrained optimiser after the baseline works.

## Evidence-selection policy

An investigation q has a possible observation distribution, expected duration, monetary/compute cost, affected hypotheses and available source route. The policy estimates the improvement in the best feasible decision after receiving its evidence.

```text
evidence_value(q) = E_z[V(updated_beliefs(z), projected_portfolio, t + delay(q))]
                    - V(projected_beliefs_without_q, projected_portfolio, t + delay(q))
                    - research_cost(q)
                    - separately_modelled_opportunity_cost(q)
```

Both terms use comparable market-state and time assumptions. If delay cost is already included in the projected state, set the separate opportunity-cost term to zero. Convert compute charges to the objective's currency units. A cost-free query may still be unhelpful when its answer would leave the optimal action unchanged.

Use predictive distributions of possible answers to estimate evidence value. A model that invents future query answers without a validated observation model cannot support an empirical evidence-value claim. In that case use a documented heuristic baseline and label the score as heuristic.

Choose the highest positive conservative evidence-value estimate that fits remaining budgets. Otherwise propose the current best feasible action or maintain the portfolio. The conservative estimate subtracts an uncertainty allowance learned or calibrated on validation data. The stop rule, allowance and horizon are versioned policy parameters.

## Numerical fixture

Use a synthetic two-state example for a deterministic unit test. Good and bad outcomes each have prior probability 0.5. A one-unit position returns +100 or -100 basis points of a fixed test NAV. Cash returns zero. Trading costs are 2 basis points. Set the test's downside penalty to zero and query delay to zero.

A binary signal is correct with probability 0.8. After a positive signal, the expected position return after trading costs is 58 basis points. After a negative signal, cash is optimal. The expected optimized utility after the signal is 29 basis points. Before querying, cash is optimal with utility zero. With a query cost of 10 basis points, evidence value is 19. With a cost of 30, evidence value is -1 and the policy stops researching.

This fixture checks arithmetic and action selection. It is synthetic and provides no market-performance evidence.

## Decision loop pseudocode

```text
load a permitted snapshot at the decision time
resolve mandate, portfolio and available budget
construct typed evidence groups and competing hypotheses
obtain validated forecast distributions or a labelled heuristic baseline
evaluate feasible portfolio actions
construct bounded candidate investigations
estimate each investigation's incremental decision value and uncertainty
if a positive eligible investigation fits the budget
    persist its proposal, evidence references and budget reservation
    run the typed investigation tool
    validate and persist the returned evidence
    update the research state and repeat within the job budget
else
    persist the best candidate action and its evidence
    request deterministic policy evaluation
    submit an approved paper action through the simulator
persist the decision record and later attach matured outcomes
```

The worker controls maximum iterations, elapsed time, token budget, external requests and cost. The algorithm persists at each safe step and resumes without duplicating a query charge or order.

## Experimental extension

After the baseline is measured, train a policy to estimate the effect of individual investigations on downstream decision utility. Inputs include uncertainty, evidence origin, disagreement among validated models, portfolio exposure, query type, estimated delay and source history. Outputs include expected utility improvement, uncertainty and a recommended investigation.

An experimental relationship model can estimate how evidence changes related hypotheses across assets. Train on temporally valid observations and evaluate against a model using only direct evidence. Store predicted impact separately from observed relationships.

The empirical contribution must isolate whether joint evidence allocation improves results over separate retrieval and portfolio optimization. Test equal information access and equal compute budgets. Compare each learned component with a simple reference policy and perform component-removal experiments.

## Learning from outcomes

At forecast creation freeze the predicted event, target variable, horizon, probability/distribution and scoring rule. Attach the outcome only when its availability time has passed. Use proper scoring rules such as Brier score for binary events and log score or appropriate distributional scores for predictive distributions. Keep calculation conventions fixed.

Evaluate portfolio outcomes after costs with uncertainty intervals. A profitable trade can accompany a poor forecast, and an accurate forecast can accompany poor sizing. Record forecast quality, allocation, execution and risk outcomes as separate fields.

Training datasets include failed and abandoned experiments with their selection history. Decisions observed under an existing policy have selection bias. Log action and query propensities when using randomized exploration in paper research. Evaluate off-policy estimators only where their assumptions and support are satisfied. Future market outcomes alone cannot reveal the true counterfactual execution cost of every unchosen action.

## Research validity

Fix train, validation and test windows before inspecting final test performance. Purge overlapping outcome windows and use an embargo where temporal dependence requires it. Register trial counts and multiple-testing treatment. A tested holdout becomes part of research history and cannot serve indefinitely as fresh evidence.

Document model training provenance and evaluate contamination from language-model pretraining on historical events. Use prospective paper observation as a separate test. Measure calibration drift, source drift, forecast degradation and concentration. Model retraining creates candidates. Promotion requires the recorded evaluation policy and reviewer authority defined for the workspace.

## IP evidence record

Maintain dated design notes, source-code history, experimental configurations, related-work comparisons and component-removal results. Describe the specific mechanism, its measurable effect and the closest known methods. Original implementation, research novelty and any legal protection are distinct claims requiring their own supporting evidence. Obtain qualified IP advice before making a patentability claim or choosing a disclosure strategy.
