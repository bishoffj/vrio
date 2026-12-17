# Cost measurements, 2026-12-11 (Sublytics production, read only)

**Source:** AWS Sublytics Production connector, account 520103767978, role Vrio-Claude-AIAgent-LegacyAccount-AuditRole (identity checked first). Cost Explorer (2 calls), RDS describe calls, Performance Insights on each cluster's writer for 2026-12-04 20:00 to 2026-12-11 20:00 UTC. Read only; no database queries.

## 1. November 2026 bill

AWS total **$16,827.23** (matches doc 09). RDS **$10,942.77**:

| RDS usage type | Cost | Quantity |
|---|---|---|
| Instances db.r5.2xlarge | 3,340.80 | 2,880 h (4 instances) |
| Instances db.r5.xlarge | 2,088.00 | 3,600 h (5 instances) |
| Instances db.r8g.xlarge | 397.44 | 720 h |
| Instances db.r5.large | 208.80 | 720 h |
| Instances db.t4g.medium | 52.56 | 720 h |
| Aurora I/O | 2,160.94 | 10.8 billion I/Os |
| Aurora backup | 1,668.76 | 79,465 GB-month |
| Aurora storage | 874.26 | 8,743 GB-month |
| RDS Proxy | 151.20 | 10,080 vCPU-h |

Other lines: EC2 compute 1,211.34; EC2-other 913.57; tax 760.67; CloudWatch 648.55; Trend Micro 456.67; ElastiCache 404.64; KMS 335.79; hardened images 273.42 (three images); CloudTrail 168.05; S3 157.09; WAF 139.97; load balancing 124.39; Systems Manager 86.79; VPC 79.25; Config 56.12; OpenSearch 48.42; others under $10.

## 2. Databases

- **Engine: Aurora MySQL 8.0 (`8.0.mysql_aurora.3.10.3`), Aurora Standard storage (I/O billed per request).** Answers doc 20 §14.1 item 7 (engine).
- 7 clusters, 12 instances: ghidorah (1: t4g.medium), gigan (1: r5.large), godzilla (2: r5.2xlarge writer, r5.xlarge), kong (2: r5.2xlarge writer, r8g.xlarge), master (2: r5.2xlarge writer, r5.xlarge), mothra (2: r5.2xlarge writer, r5.xlarge), rodan (2: r5.xlarge writer, r5.xlarge).
- **Load is concentrated.** Statement calls per second on each writer (sum of the top 25 statements by load, 7 days): godzilla 123.2, kong 71.5, rodan 2.8, mothra 0.7, master 0.2, ghidorah 0.1, gigan 0.0.
- **Backup is 9× storage** (79,465 GB-month against 8,743 GB-month); Aurora includes backup up to the cluster's storage size, so most of the $1,669 is retention beyond that or manual snapshots.
- **I/O is 20% of RDS** ($2,161), under the point where Aurora I/O-Optimized pays (about 25%).

## 3. Writes (from Performance Insights, monthly at the 7-day rate)

| Statement | Millions a month |
|---|---|
| insert `connections_marketing_actions_customers` | 84.0 |
| insert `discounts_offers` | 44.3 |
| insert `connections_marketing_lists_customers` | 42.0 |
| delete `connections_marketing_lists_customers` | 41.9 |
| update `customers` | 35.0 |
| update `offers_cycle` | 28.2 |
| update `offers` | 22.9 |
| insert `offers_revision` | 7.8 |
| insert `offers_cycle_revision` | 6.2 |
| update `shipments` | 0.47 |
| update `transactions` | 0.16 |

## 4. Limits of these reads

- **Performance Insights returns only the top 25 statements by load per instance; there is no paging.** Statements with little load, such as inserts into `transactions`, appear only where they rank in the top 25. The transaction figures above are floors, not counts. **Charge volume cannot be measured this way**; it still needs Vrio (doc 20 §14.1 item 1), or a count Vrio runs on the database.
- Only writers were read. Readers (godzilla-02, kong-04, master-03, mothra-05, rodan-03) may carry read traffic not seen here, so "near idle" applies to the writers only.
- Calls per second are averages over 7 days; peaks are not shown.

## 5. Correction and follow-up (same day)

A second read the same afternoon (readers, CloudWatch CPU and connections over 14 days, snapshots, reservations) changed the picture in §2:
- **Master, mothra and rodan are not idle:** few statements but heavy ones; CPU averages 9–35% with peaks of 64–100% on writers and readers. Consolidating them is not supported by the evidence. My first estimate (\$2,000–3,000 from consolidation) was wrong.
- **Gigan is close to idle** (6% average CPU, 14% peak, under one connection on average).
- **Backups:** retention is 35 days on all 7 clusters and there are no manual snapshots, so the backup cost is retention of high-churn data, not old snapshots.
- **No reserved instances exist;** all instances are on-demand.

The levers, with what to check first, are in `docs/relays/2026-12-11-sublytics-database-savings.md` (written for Vrio's infrastructure team).
