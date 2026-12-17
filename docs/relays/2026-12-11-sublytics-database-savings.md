# Sublytics production databases: savings available now

**For:** Vrio infrastructure team · **From:** JB (prepared with Claude) · **Date:** 2026-12-11
**Account:** Sublytics production, 520103767978, us-east-2 · **How measured:** read-only, through the Claude audit role (Cost Explorer, RDS configuration, CloudWatch, Performance Insights). No database queries, no changes made.

These apply to the current system and are independent of the billing rebuild. Savings are estimates, and each says what to check first.

---

## 1. What the databases cost (November 2026)

RDS was **$10,943** of the account's $16,827.

| Item | Cost | Measured |
|---|---|---|
| Instances (12, all on-demand) | 6,088 | 4× db.r5.2xlarge, 5× db.r5.xlarge, 1× db.r8g.xlarge, 1× db.r5.large, 1× db.t4g.medium |
| Aurora I/O | 2,161 | 10.8 billion I/Os (Aurora Standard storage, I/O billed per request) |
| Aurora backup | 1,669 | 79,465 GB-month; retention 35 days on all 7 clusters; no manual snapshots |
| Aurora storage | 874 | 8,743 GB-month |
| RDS Proxy | 151 | |

Engine: Aurora MySQL 8.0 (`8.0.mysql_aurora.3.10.3`) on all 7 clusters. **No reserved instances exist.**

## 2. Load per instance (last 7 to 14 days)

| Cluster | Instance | Role | Class | Statements/s (top 25) | CPU avg / max (14 days) | Connections avg / max |
|---|---|---|---|---|---|---|
| godzilla | godzilla-03 | writer | r5.2xlarge | 123.2 | 31% / 81% | 12 / 74 |
| godzilla | godzilla-02 | reader | r5.xlarge | 0.1 | 20% / 95% | 13 / 41 |
| kong | kong-03 | writer | r5.2xlarge | 71.5 | 17% / 87% | 8 / 403 |
| kong | kong-04 | reader | r8g.xlarge | 0.3 | 9% / 42% | 1 / 14 |
| master | master-02 | writer | r5.2xlarge | 0.2 | 12% / 76% | 22 / 87 |
| master | master-03 | reader | r5.xlarge | 12.2 | 9% / 69% | 10 / 89 |
| mothra | mothra-02 | writer | r5.2xlarge | 0.7 | 15% / 64% | 11 / 64 |
| mothra | mothra-05 | reader | r5.xlarge | 0.2 | 22% / 100% | 11 / 44 |
| rodan | rodan-02 | writer | r5.xlarge | 2.8 | 35% / 98% | 8 / 50 |
| rodan | rodan-03 | reader | r5.xlarge | 0.8 | 29% / 97% | 6 / 32 |
| ghidorah | ghidorah-03 | writer | t4g.medium | 0.1 | 22% / 88% | 1.5 / 77 |
| gigan | gigan-01 | writer | r5.large | 0.0 | 6% / 14% | 0.2 / 7 |

How to read it: godzilla and kong carry most statements. Master, mothra and rodan run few statements but heavy ones (CPU peaks near 100%), so they are not idle and are not candidates for removal on this evidence. Gigan is close to idle. Performance Insights returns only the top 25 statements per instance, so statement counts are a floor.

## 3. What drives the writes

From Performance Insights on the writers, at the 7-day rate, per month:

| Statement | Rows a month (millions) |
|---|---|
| insert `connections_marketing_actions_customers` | 84 |
| insert `discounts_offers` | 44 |
| insert `connections_marketing_lists_customers` | 42 |
| delete `connections_marketing_lists_customers` | 42 |
| update `customers` | 35 |
| update `offers_cycle` | 28 |
| update `offers` | 23 |
| insert `offers_revision`, `offers_cycle_revision` | 14 |

These come from two syncs that recompute and rewrite unchanged data on a schedule: the marketing-list sync and the catalog and discount sync. Billing activity itself (charges, shipments) is a small fraction of database writes.

## 4. Savings, in order of effort

| # | Lever | Estimated saving a month | Effort and risk | Check first |
|---|---|---|---|---|
| 1 | **Reserved instances (1 year, no upfront) for the steady base:** the godzilla and kong writers and any instance kept through 2027 | about $1,500–2,000 (roughly 30% off the instances covered) | Low; a commitment for one year | Which instances will run all of 2027; the billing rebuild will not retire them within a year |
| 2 | **Backup retention 35 → 14 days** (or the shortest your policy allows) | about $700–1,000 | Low; reversible going forward | Vrio's backup and PCI evidence policy; any restore point older than 14 days you rely on |
| 3 | **Remove or merge gigan** (r5.large, 6% average CPU, under one connection on average) | about $200–250 | Low | Which tenant databases it holds and what still reads them |
| 4 | **Downsize the kong reader** (r8g.xlarge at 9% average, 42% peak) to r8g.large, or remove it if nothing reads from it | about $200–400 | Low | Whether the application or reports send reads to it |
| 5 | **Move remaining r5 instances to Graviton (r6g or r8g)** at the same size | about 5–10% of those instances | Low to medium; a restart each | Engine version support (3.10 supports both) |
| 6 | **Stop the two syncs rewriting unchanged rows** (send changes only) | most of the $2,161 I/O, part of the backup, and headroom to downsize godzilla and kong; perhaps $1,500–3,000 in total | Medium; an application change in SBL | Which consumers read those tables and how fresh they need them |

**Not recommended now:** Aurora I/O-Optimized (I/O is 20% of the RDS bill, below the roughly 25% where it pays; if lever 6 is done, I/O falls further). Consolidating master, mothra or rodan (they are busy at peak).

**Order we would suggest:** 2 and 3 this week (small, reversible); 1 once you have decided which instances run through 2027; 4 and 5 in the next maintenance window; 6 as an application change, because it also reduces load and backup size.

## 5. How to verify

- Cost: Cost Explorer, November 2026, service Relational Database Service, grouped by usage type.
- Retention and snapshots: `DescribeDBClusters` (BackupRetentionPeriod) and `DescribeDBClusterSnapshots` (manual: none).
- Load: CloudWatch `CPUUtilization` and `DatabaseConnections` per instance, daily, 14 days; Performance Insights top SQL per instance, 7 days.
- Reservations: `DescribeReservedDBInstances` in us-east-2 (none).

Estimates use on-demand prices from the November bill and typical reserved-instance discounts; confirm with the AWS pricing calculator before buying reservations.
