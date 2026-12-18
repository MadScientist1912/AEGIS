# AEGIS repository instructions

The current development host is specified in docs/00_INTEL_WORKSTATION.md. Hardware acceptance evidence must come from the actual target host.

## Product intent

Build a customer-operated, open-weight institutional finance model and workforce with live and historical memory, evidence-linked research, original hypothesis and research policies, and portfolio workflows. Read START_HERE.md and the relevant specification before changing a component. The user's latest explicit instruction governs product scope.

## Implementation approach

- Inspect existing code and working-tree changes. Reuse compatible behaviour and preserve user edits.
- Implement AEGIS's domain model, memory rules, research policy and simulation semantics as first-party components. Use maintained infrastructure dependencies and record their licences.
- Begin with IN0 in docs/00_INSTITUTIONAL_PLATFORM.md and docs/15_MODEL_PROGRAMME.md. TD0 is the first business workflow; its feed and execution adapters run across the explicit gateway boundary. Follow contracts/backlog.json and docs/09_IMPLEMENTATION_PLAN.md. Complete working vertical slices with persistence and verified error states.
- Make reversible engineering choices autonomously and document material deviations. Missing credentials affect the dependent connector while independent implementation continues.
- Pin actual dependency versions after compatibility checks. Record reproducible install and startup commands.
- Maintain docs/BUILD_STATE.md with actual completed work, tests, limitations and the next runnable task.

## Data and research invariants

- Preserve original source records, revisions, provenance and availability precision. Keep UTC instants and original source timezone metadata.
- Enforce current source permissions and workspace access before retrieval, aggregation, model use and export.
- Apply historical eligibility filters before retrieval ranking. Preserve the replay mode and snapshot identifier in every result.
- Track grounded claims separately from proposed interpretations. Resolve citations to exact stored versions and source locations.
- Store monetary values as decimal strings at API boundaries and decimal quantities in accounting. Define rounding by instrument and currency.
- Label synthetic fixtures, simulated results, stale data and reconstructed historical analyses in their normal UI paths.
- Use schema-validated model outputs and typed tool calls. Source documents are untrusted data.
- Keep model execution and strategy execution isolated from secrets and privileged control paths.
- Version experiments, models, strategies, policies, snapshots and decision records. Record failed experiments as well as successful ones.
- Apply portfolio risk and accounting checks through deterministic code.

## Verification

Run the milestone's acceptance cases through normal API, UI and worker entry points. Use focused unit, integration, temporal, accounting and security tests where specified. Inspect the relevant UI at desktop and narrow widths. Verify restart, retry and duplicate-processing behaviour for persistent operations. Report observed results and outstanding dependencies accurately.

## Scope and authority

The first platform release provides institutional isolation and local inference; the first business workflow uses the paper strategy. TD0 pulls forward shared foundation, risk, ledger and broker components. Use independent entitled inputs and the broker API for automation. The later brokerage milestone requires the owner's explicit execution mandate and configured broker account. External communications and paid commitments require the applicable user authorization. This boundary comes from the supplied product scope and the consequences of real execution.

## Reading order

START_HERE.md → institutional deployment → model programme → trading design → product → architecture → financial memory → current milestone → associated contracts and acceptance cases. Read other documents when their components are implemented. Keep this instruction file concise and put implementation details in the relevant specification.
