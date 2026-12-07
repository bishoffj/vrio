# Vrio CRM — Cost Baseline and Target Cost Model

Recorded 2026-12-02 from JB's screenshot of the Vrio AWS Cost Explorer (November 2026). Vault costs are excluded: they belong to the vault team.

## 1. Baseline: November 2026

| Service                         | Cost (USD)  | Share of AWS | Fate in the rebuild                                                    |
|---------------------------------|-------------|--------------|------------------------------------------------------------------------|
| Relational Database Service     | 10,942.77   | 65%          | Replaced by one shared Aurora Serverless v2 cluster with hot data only |
| EC2-Instances                   | 1,211.34    | 7%           | Gone (Lambda)                                                          |
| EC2-Other                       | 913.57      | 5%           | Mostly gone (typically NAT, EBS, data transfer; VPC endpoints instead of NAT) |
| Tax (on the AWS bill)           | 760.67      | 5%           | Scales with the total                                                  |
| CloudWatch                      | 648.55      | 4%           | Reduced by log levels and a 30-day retention → S3                      |
| Trend Micro Cloud One           | 456.67      | 3%           | Gone with the servers (serverless controls instead)                     |
| ElastiCache                     | 404.64      | 2%           | Probably not needed                                                    |
| Key Management Service          | 335.79      | 2%           | Reduced: card encryption and per-tenant card keys move to the vault    |
| CIS Hardened Image (Linux 2023) | 207.59      | 1%           | Gone (per-hour marketplace AMI fee)                                    |
| Others                          | 945.63      | 6%           | Unknown until broken down                                               |
| **AWS total**                   | **16,827.22** |            |                                                                        |
| Firebolt (outside AWS, approx.) | ~4,500      |              | Replaced by Iceberg on S3 + serverless query engine (doc 06)           |
| **Total**                       | **~21,300** |              |                                                                        |

JB's volume statement: **at most ~30 million transactions a month**, with years of history. *Which unit "transaction" means (charge attempts, API calls, or rows written) is still to confirm.*

At ≤30M a month that's **at least ~$0.71 per thousand transactions**. For comparison, a well-built serverless checkout path costs roughly $0.06–0.08 of AWS per thousand checkouts, excluding the database (estimate from list prices, 2026-12-02).

## 2. Why RDS is 65% (measured 2026-12-07; replaces the earlier hypotheses)

Measured read-only on the Sublytics account (`_diag/process-cost.md`, doc 16 "Measured"):
- **By usage type (November):** servers 56%, I/O 20%, backup 15%, storage 8%, proxy 1% (§3a).
- **I/O is 86% writes.** The top writers are two integration syncs: the marketing sync (cohort to email list, every 5 minutes for some merchants; deletes and re-adds the same customers and logs each one) and the catalog sync (rewrites offers and steps; one lookup reads about 870K rows per call, probably a missing index).
- **Load by statement (one week):** list totals on screens and API 11.5%, repeated lookups 8.8%, revision writes 6.8%, generic loaders 6.7%, offer lists 6.3%, marketing 6.2%, connection sync 5.8%, notice dispatch 4.0%, shipping 3.3%, event push 2.5%, renewals 0.3%; 29% not attributed. Batch jobs are about a quarter of load; request paths most of the rest.
- **Jobs:** EventBridge to SNS to `/trigger/sns`, then one call per merchant (107): about 1.12 million job page loads a day. Several jobs run on disabled rules' schedules from an unknown second scheduler.
- **Hypothesis 1 (sweeps drive I/O) was wrong.** The sweeps are real (about 6.7B rows examined a week on godzilla) but are served from memory: they cost CPU and push server sizing (peaks 92–99% against averages 6–38%), not billed I/O.
- **Not measured:** exact call and row counts (Performance Insights sampled them heavily); whether `performance_schema` is on.

## 3. Data needed (from someone with Vrio billing access)

**Status 2026-12-07:** items 1, 3 and 4 answered by read-only AWS access (§2, §3a); item 2 (by linked account) is moot, since the Sublytics account bill matches §1 exactly. Still open: 5 (monthly volumes) and 6 (Firebolt and Glue detail).

JB has no Vrio AWS access from his machine; attempts on 2026-12-02 hit his personal account (`068561047102`) and returned nothing relevant.

1. Cost Explorer, November 2026: **Service = RDS, grouped by Usage type** (instance hours, storage, I/O, backup, proxy, cross-region transfer).
2. Cost Explorer, November 2026, **grouped by Linked account**, and by environment tag if one exists.
3. RDS cluster and instance list per region: engine, instance class or ACU range, readers, global database.
4. Database storage size per cluster, and the size of the largest tables (`transactions`, `api_logs`, revision tables).
5. Monthly volumes: checkouts, renewals, API calls, report queries, active subscriptions, number of tenants.
6. Firebolt invoice detail (engine hours vs storage); Glue cost.

## 3a. Measured 2026-12-07 (read-only AWS access, Sublytics account 520103767978)

The §1 total matches the account bill exactly ($16,827.23), so the baseline is the old CRM's own account.

RDS by usage type, November 2026 ($10,942.77):

| Part | Cost | Detail |
|---|---|---|
| Server hours | ~$6,087 | 12 always-on servers on 7 Aurora MySQL 8.0 clusters (ghidorah, gigan, godzilla, kong, master, mothra, rodan); mostly r5. No reserved servers. |
| I/O | $2,161 | 10.8 billion operations a month, about 4,200 a second around the clock |
| Backup | $1,669 | 35-day retention on all 7 clusters; 79,465 GB-months |
| Storage | $874 | 8,743 GB-months |
| RDS Proxy | $151 | |

Load shape: 14-day average CPU is 6–35% per server, with peaks of 64–100%. Over the three days to 2026-12-07, rodan averaged over 50% CPU in 4 of 72 hours, mothra in 9, and godzilla and kong in none. Rodan's peaks fall around 14:00–19:00 UTC and mothra's around 19:00–03:00 UTC. The servers are sized for short peaks.

Not measured: which SQL makes the load. Performance Insights needs `kms:Decrypt`, which the role denies by design. Hypothesis 1 in §2 (sweeps) is therefore consistent with the load shape but not proven.

Vrio Production (309036586226), November 2026, $8,290.69, already runs serverless: DynamoDB $2,080, Lambda $390, API Gateway $292.

### Options for Vrio before the rebuild (estimates; Vrio decides; nothing changed)

1. Reserve the servers for 1 year and move r5 to Graviton: ~$2,000–2,500 a month. Size each server to its peaks first.
2. Shorten backup retention from 35 days to 7–14: ~$800–1,200 a month. Check PCI and contract retention rules first.
3. Aurora I/O-Optimized: rejected. Higher server (~30%) and storage prices would cost ~$750 a month more than the $2,161 of I/O they remove.

Options 1 and 2 together come to about $3,000 a month (~18% of the account).

## 4. Target cost against Vrio's improved baseline (estimate, could be off by a fair margin; 2026-12-07)

Vrio's database team asked that the rebuild be compared with their plan, not today's bill, and that Serverless v2 not be assumed (an ACU is about $0.12 an hour for about 2 GB of memory; for a steady workload provisioned with reservations is cheaper). Both accepted. Correction to their note: Database Savings Plans (December 2025) do cover Aurora Serverless v2, up to 35% off; this does not change their conclusion for today's steady workload.

| USD a month, before tax | Today | Vrio's plan | Plus fixes in the old code | Rebuild |
|---|---|---|---|---|
| Database | 10,900 | 8,200–8,700 | 6,800–7,300 | 1,300–2,000 |
| Analytics (Firebolt) | ~4,500 | ~4,500 | ~4,500 | 300–800 |
| Servers and upkeep (EC2, EC2-other, Trend Micro, CIS images, ElastiCache) | 3,200 | ~2,800 | ~2,800 | 300–700 |
| CloudWatch, KMS, other AWS | 1,900 | 1,900 | 1,900 | 600–1,200 |
| **Total** | **20,600** | **17,400–17,900** | **16,000–16,500** | **2,500–4,700** |

- **Vrio's plan:** 1-year reservations (~30% off server hours), r5 to r8g (~5%, measured rates $0.58 vs $0.55 an hour at xlarge), one size down on Master, Mothra and Kong, the November storage clean-up (12.4 TB to 7.2 TB; storage now ~$720), a savings plan on EC2. Backup retention unchanged (policy).
- **Fixes in the old code:** the marketing-list churn and the catalog-sync rewrites and index; roughly half the I/O bill and some backup.
- **Rebuild database:** one shared database, recent data only; writer and reader on current-generation servers with a Savings Plan (~$400–600); I/O after removing the measured patterns (~$400–700); storage and backup of recent data (~$400–700). Provisioned or serverless is chosen from measured load in the Phase 0 tests, not assumed.
- **Why the gap survives Vrio's improvements:** a database per merchant on 7 clusters, the per-merchant job fan-out, revision tables, list and lookup patterns built into the screens and API, and servers with their agents and images cannot be removed by resizing or local fixes.
- **Replaced** the 2026-12-02 estimate (~$2–4K target against ~$21K today, Serverless v2 at 6 ACU, 80–90% reduction): it compared against today's bill and assumed Serverless pricing.

The estimate is replaced by a bottom-up unit-cost model (each flow broken into AWS operations × verified rates + fixed baseline + third-party fees, with data growth over 36 months) and then by load-test measurements of the checkout path.

## 5. Cost rules for the design

- **Work follows change (principle 9):** every process does work in proportion to what changed; its requirements test that nothing runs when nothing changed (doc 16).

- No cost that grows with **tenant count**: shared cluster, row-level security, no per-tenant cron fan-out or per-tenant copies.
- No cost that grows with **history size** on the request path: hot window in Postgres; older ledger and events in Iceberg.
- No idle capacity except where it buys checkout latency (provisioned concurrency on checkout functions only).
- No Step Functions Standard in synchronous paths; long waits are scheduled timers, not running workflows.
- Logs: structured, sampled at debug level, 30 days hot.
- Track **cost per thousand transactions** and **GB per tenant per month** as product metrics from day one.
