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

## 2. Why RDS is likely 65% (hypotheses from the code, not yet confirmed)

1. **I/O and capacity from constant full scans.** The batch fan-out runs unbounded multi-table sweeps across all tenants every cycle (doc 01). Most reports run on production MySQL (doc 06). Glue reads every row of every tenant database on each ETL run. On Aurora Standard each I/O is billed, and instances are sized for these peaks.
2. **Replicas, regions and proxy:** separate read and write endpoints in code; multi-region topology spec (`docs/specs/0009`); RDS Proxy (`0004`) is billed by the vCPU of the instances behind it.
3. **Storage growth:** 77 revision tables, `api_logs` in MySQL, gateway text appended to transaction rows, no hot/cold split, backups.
4. **Non-production environments** (development, staging, demo) may be on the same bill.

## 3. Data needed (from someone with Vrio billing access)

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

## 4. Target cost (estimate, likely off by a fair margin)

For the same workload on the target architecture (docs 02–08):
- One shared Aurora Serverless v2 cluster at ~6 ACU average + a small reader, at ~$0.12 per ACU-hour (I/O-Optimized priced higher): **~$800–1,100/month**, with only hot data kept in it.
- Lambda + API Gateway, EventBridge/SQS, logs, lake + serverless query engine, WAF/CloudFront, provisioned concurrency for checkout functions.
- **~$2–4K/month in total, against ~$21K today: an estimated 80–90% reduction.** The largest cuts are RDS and Firebolt.

The estimate is replaced by a bottom-up unit-cost model (each flow broken into AWS operations × verified rates + fixed baseline + third-party fees, with data growth over 36 months) once the data in §3 arrives, and then by load-test measurements of the checkout path.

## 5. Cost rules for the design

- No cost that grows with **tenant count**: shared cluster, row-level security, no per-tenant cron fan-out or per-tenant copies.
- No cost that grows with **history size** on the request path: hot window in Postgres; older ledger and events in Iceberg.
- No idle capacity except where it buys checkout latency (provisioned concurrency on checkout functions only).
- No Step Functions Standard in synchronous paths; long waits are scheduled timers, not running workflows.
- Logs: structured, sampled at debug level, 30 days hot.
- Track **cost per thousand transactions** and **GB per tenant per month** as product metrics from day one.
