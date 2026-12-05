# Layers

> Team default. Where the project already follows a different convention, follow the project and point out the difference.

## What each layer holds
- **Bronze**: data as received, append-only, with ingestion metadata (`_ingested_at`, `_source_file` or offset). No business logic, no filtering, so history can be replayed.
- **Silver**: cleaned, typed, deduplicated and conformed entities, each with a declared grain and key.
- **Gold**: business facts, dimensions and data products for consumers, each with an owner team and a freshness SLA.

## Who reads what
- Silver reads bronze or silver. Gold reads silver or gold, never bronze.
- Dashboards, reports, exports and other teams read gold only.
- Each source system is ingested once into bronze; everyone else reuses that copy.

## Metrics
- A governed metric (revenue, active customers...) is defined once, in gold or the semantic layer, and reused. A second definition with the same name is a defect, not a variant.

## Changes
- Changing the grain, key or meaning of a gold table is a breaking change: announce it to consumers before it reaches PROD.
- A new gold table comes with its owner, SLA, grain and tests in the same change.
