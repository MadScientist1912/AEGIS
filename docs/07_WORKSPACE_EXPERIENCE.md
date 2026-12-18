# AEGIS workspace experience

## Interaction model

The application opens on a user's watchlist, active investigations, portfolio state and recent material changes. A persistent command field accepts questions and tasks. Each task opens an investigation with evidence, results, assumptions and progress. Saved investigations continue across sessions and can be monitored on a schedule.

Use one shared selection context for workspace, entities, portfolio, query mode and as-of time. Keep the historical mode visible while it is active. Navigating between graph, document, chart and portfolio retains the same context or explicitly requests a context change.

## Required screens

| Screen | Core controls and information | Completion evidence |
| --- | --- | --- |
| Overview | Watchlist, source coverage, significant changes and active jobs | Change opens its evidence-linked investigation |
| Search | Unified entity/document/fact search and time controls | Exact fact resolves to its source version |
| Instrument | Prices, filings, facts, event timeline and identity history | Chart point opens source and adjustment metadata |
| Memory | Record versions, receipt/publication times and dependency links | Revision comparison preserves the earlier value |
| Investigation | Conversation, typed claims, calculations, assumptions and sources | Citation opens exact evidence span |
| Relationships | Temporal graph, predicate filters and path evidence | Edge selection reveals source and verification state |
| Events | Timeline and map with public events and affected entities | Geographic uncertainty and source delay are visible |
| Research | Hypotheses, competing explanations, experiments and outcomes | Reproduce action resolves to frozen run manifest |
| Portfolio | Cash, positions, exposures, NAV and proposed decisions | Risk rejection explains the failing limit and inputs |
| Sources | Setup, rights, cadence, coverage, gaps and repair jobs | Reconnect/backfill action updates source state |
| Settings | Mandate, model providers, budgets, users and export preferences | Changes are versioned and audited |

## Evidence interaction

Clicking a citation opens a side panel containing the exact stored source version, locator, publication time, receipt time, relevant excerpt and original URL where available. A revised or retracted source displays its relationship to the cited version. Users can inspect a frozen result and separately request a current rerun.

Numeric answers include units, currency, fiscal period and calculation details. Graph edges show observed or inferred status and verification state. Qualitative uncertainty and empirically calibrated probabilities use distinct labels. Source coverage appears near conclusions when incomplete coverage affects interpretation.

## Proactive behaviour

Users define monitored questions, entity universes, schedules, materiality rules and research budgets. A monitor reuses existing evidence, evaluates changes and creates an in-app update when its configured criteria are met. Batch related updates, deduplicate repeated reports and provide snooze/pause controls. External email or messaging delivery is a later configured integration with user-selected recipients.

Examples include changes to a company's guidance, contradiction of a saved thesis, approaching scheduled releases, deterioration in a portfolio risk measure and gaps in a required feed. A research job reports its current stage, resources used and cancellation option.

## Design direction

Use a restrained professional workspace with a neutral dark theme, an accessible light theme and Persian-blue accents. This is a proposed design default. Use Inter for interface text and IBM Plex Mono for tabular numbers and identifiers. Dense tables support column resizing, keyboard navigation, sorting and contextual detail panels.

Colour reinforces text labels and icons. Charts include units, source, update time, timezone and any adjustment method. Use accessible contrast, focus states and chart alternatives such as a data table. Avoid decorative badges and ornamental metrics that add no decision value.

Desktop layouts use a compact navigation rail, main workspace and optional evidence panel. Narrow layouts stack panels and provide scrollable financial tables with persistent row labels. Voice arrives in M8 with a visible transcript, interrupt control and explicit confirmation behaviour for configured consequential commands.

## State design

Every screen implements loading, empty, partial, stale, failed and permission-limited states. Empty data explains whether the cause is absent coverage, an active filter, unconfigured access or a provider failure. Synthetic fixture content is visibly labelled at workspace and record level.

Stream research progress through real job events. A completed state appears only after persisted output passes verification. Reconnecting the client resumes the job event stream from its last event ID. A duplicate submit returns the original job.

## Interaction tests

Exercise search to citation, source correction to affected investigation, historical-mode navigation, keyboard-only operation, job cancellation, reconnect recovery and portfolio rejection. Inspect the same flows at desktop and narrow widths. Persist filters and saved workspace state without retaining sensitive source content in browser logs.
