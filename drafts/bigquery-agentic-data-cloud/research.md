## Topic
BigQuery is no longer a data warehouse — Google Cloud Next 2026 revealed an agentic data cloud that makes the warehouse vs lakehouse debate obsolete

## Key Findings
- Google launched 6 new AI agents built into BigQuery at Cloud Next 2026, including a Data Engineering Agent (GA) that builds and troubleshoots pipelines from natural language prompts [Source: Google Cloud Blog, https://cloud.google.com/blog/products/data-analytics/unveiling-new-bigquery-capabilities-for-the-agentic-era]
- Managed Iceberg tables now GA (formerly BigLake) — automatic table management, multi-table transactions, CDC, and enhanced vectorization, all inside BigQuery [Source: Google Cloud Blog, https://cloud.google.com/blog/products/data-analytics/the-future-of-data-lakehouse-for-the-agentic-era]
- Lakehouse catalog federation enables zero-copy sharing and discovery across AWS Glue, Databricks, Snowflake, and SAP — from inside BigQuery [Source: BigQuery agentic era blog]
- BigQuery Graph (preview) lets you map entities, relationships, and business logic directly in the platform for multi-hop AI agent reasoning [Source: Google Cloud Blog]
- BigQuery Measures embeds programmatic business logic directly into the SQL engine — reusable, governed calculations that every agent and analyst sees consistently [Source: Google Cloud Blog]
- Gemini Enterprise Agent Platform (formerly Vertex AI) now integrates directly with BigQuery AI for end-to-end model training, evaluation, and deployment inside the warehouse [Source: https://cloud.google.com/products/gemini-enterprise-agent-platform]
- Google claims migration from Snowflake/Databricks now takes 9 months on average, down from multiyear; SmarterX cut costs in half migrating from Snowflake [Source: https://cloud.google.com/blog/products/data-analytics/smarterx-migrating-to-bigquery-from-snowflake-cut-costs-in-half]
- Back Market migrated from both Snowflake AND Databricks to BigQuery — consolidating two vendors into one [Source: https://cloud.google.com/blog/topics/customers/back-market-migrates-from-snowflake-and-databricks-to-bigquery]
- Cross-cloud lakehouse (preview) — Iceberg REST Catalog enables agents to access data across AWS, Azure, and GCP with zero data movement [Source: Google Cloud Blog]

## Sources
| Title | URL | Date | Type |
|-------|-----|------|------|
| BigQuery Agentic Era Capabilities | https://cloud.google.com/blog/products/data-analytics/unveiling-new-bigquery-capabilities-for-the-agentic-era | Apr 2026 | official_blog |
| Future of Data Lakehouse | https://cloud.google.com/blog/products/data-analytics/the-future-of-data-lakehouse-for-the-agentic-era | Apr 2026 | official_blog |
| Google Cloud Next 2026 Wrap Up | https://cloud.google.com/blog/topics/google-cloud-next/google-cloud-next-2026-wrap-up | Apr 2026 | official_blog |
| Gemini Enterprise Agent Platform | https://cloud.google.com/products/gemini-enterprise-agent-platform | Apr 2026 | official_product |
| SmarterX Cost Cut Case Study | https://cloud.google.com/blog/products/data-analytics/smarterx-migrating-to-bigquery-from-snowflake-cut-costs-in-half | Apr 2026 | case_study |
| Back Market Migration | https://cloud.google.com/blog/topics/customers/back-market-migrates-from-snowflake-and-databricks-to-bigquery | Apr 2026 | case_study |
| Google Cloud Next 2026 Themes | https://www.constellationr.com/insights/news/google-cloud-next-2026-look-big-themes | Apr 2026 | analyst |
| BigQuery Migration Services | https://cloud.google.com/blog/products/data-analytics/bigquery-migration-services-innovations | Apr 2026 | official_blog |

## Angle Recommendation
Google stopped competing in the data warehouse race — and started building the category above it. While Snowflake and Databricks fight over storage formats and compute engines, Google embedded AI agents, graph reasoning, governed business logic, and cross-cloud federation directly into BigQuery. The practitioner angle: most data teams haven't noticed this shift yet, and those still treating BigQuery as "just a warehouse" are using it wrong.

## Data Points
- 6 new native AI agents in BigQuery (Data Engineering Agent now GA)
- Managed Iceberg tables GA with multi-table transactions and CDC
- 9 months average migration time from Snowflake/Databricks (Google claim)
- SmarterX: costs cut in half migrating from Snowflake
- Back Market: consolidated Snowflake + Databricks into BigQuery (two vendors → one)
- Zero-copy federation across AWS Glue, Databricks, Snowflake, SAP — from BigQuery
- Iceberg REST Catalog: cross-cloud lakehouse spanning AWS, Azure, GCP

## Quotes / Key Claims
- Google: "Migration journeys are no longer multiyear — nine months on average"
- Google positioning BigQuery as "AI data platform" not "data warehouse" on product page
- Lakehouse catalog federation: "zero-copy sharing of data seamlessly across AWS Glue, Databricks, Snowflake, and SAP"

## Draft Hook Suggestion
"Google just stopped competing in the data warehouse market. BigQuery is now something else entirely — and most data teams haven't caught up yet."
