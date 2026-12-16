# Rule reference (RULES.md)

> This document is generated from the source code by `tools/gen_rules_doc.py`. Do not edit it by hand.
> Thresholds are the current defaults in `esdoctor/thresholds.py`. Override them with `--thresholds`.
> Korean version: [RULES.ko.md](RULES.ko.md)

## Baseline

| Item | Value |
| --- | --- |
| Tool version | esdoctor 0.15.0 |
| Elasticsearch baseline version | 9.6 |
| Official docs checked | 2026-12 |
| Validated on real bundles | 9.4.4 (ECH, 3 nodes, single tier) / 9.5.3 (ECH, 14 nodes, hot/warm/cold/frozen), api mode / 9.6.0 (ECH, API) |
| Field-tested | Tuned for false positives and false negatives on a 9.5.3 multi-tier bundle. Compared file and field structure. Verified memory use on large bundles (cluster_state 190 MB, mapping 178 MB). |
| Validated collection modes | Real API and single-node local captures. The 9.6.0 ECH capture used API mode only. Remote and multi-node local modes remain unverified. |
| Minimum supported version | 8.0 (older versions work only for the APIs that exist in them) |

Links explain the API or behavior. Tool thresholds, priorities and severity ratings are local judgments.

VER-001 · [8.19 · setup upgrade](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/setup-upgrade.html) · [8.19 · rolling upgrades](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/rolling-upgrades.html) · [9.x · Versioning and availability](https://www.elastic.co/docs/get-started/versioning-availability) · [9.x · Upgrade Elasticsearch](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/elasticsearch)

### Version-specific rules

| Since | Applies to | Behavior |
| --- | --- | --- |
| 8.0 | SET-* | action.destructive_requires_name defaults to true |
| 8.3 | SHD-001 | The 20-shards-per-1-GB-heap guideline applies only below 8.3 |
| 8.5 | DISK-* | Disk watermark max_headroom (200/150/100 GB) applies |
| 8.8 | IDX-015 | index.translog.flush_threshold_size defaults to 10GB (512MB before) |
| 8.14 | VEC-002 | dense_vector defaults to int8_hnsw (quantized) when index_options is not set |
| 8.16 | SYS-001 | For mmap the recommended vm.max_map_count rises from 262144 to 1048576. The bootstrap minimum remains 262144. |
| 8.16 | SET-001 | cluster.routing.allocation.allow_rebalance defaults to always (indices_all_active before, or with the balanced allocator) |
| 9.0 | SET-004 | Default search queue grows from 1000 to 1000 times the calculated pool size. |
| 9.0 | IDX-013 | logsdb applies automatically to new logs-*-* data streams only |
| 9.1 | VEC-002 | float vectors with 384 or more dimensions default to bbq_hnsw |
| 9.2 | VEC-003 | index.mapping.exclude_source_vectors is enabled by default |
| 9.2 | SET-004 | Default write queue changes from 10000 to max(10000, 750 × allocated processors). |
| 9.3 | MAP-006, SET-006 | The nested field limit depends on the index creation ID. Use 100 from 9050000, 50 before. Withhold the comparison when unresolved. |
| 9.5 | SET-006, DISK-006, DISK-007, IDX-013, PERF-008, OPS-007 | Merge policy defaults change (segments_per_tier 8, floor_segment 16mb, max_merge_at_once 16). The columnar and logsdb_columnar modes default to best_compression and synthetic _source, vectordb_document sets index.store.preload itself, and monitoring plugin collection is announced for removal in 10.0 |
| 9.6 | ILM-003, ILM-010, ING-003, IDX-016, SNP-008, LOG-001, COST-004, OVS-002 | Check lookup exclusions, minimum lifecycle, ingest pipeline counts and deprecated settings. Check the PEK log message on 9.6.0 and before the 9.5.9 fix in 9.5.x. |

VER-001 limits advice when version evidence is incomplete, mixed, Serverless or outside 8.0 to 8.19 and 9.0 to 9.6. The catalog uses 8.19 examples. Reports select each 8.x minor archive or the cumulative 9.x guide.

## Evidence basis

| Basis | Meaning |
| --- | --- |
| Official | The criterion itself is stated in the official Elastic documentation |
| Reported fact | State, errors or settings reported by Elasticsearch, passed through as is (no threshold) |
| Tool threshold | No official numeric criterion exists, so the tool's own threshold decides |
| Computed | Increase, rate of increase or linear extrapolation between two bundles |

## Input file rules

Each rule declares the input files it needs (`REQUIRES` in `esdoctor/rules/__init__.py`). If a file is missing from the bundle, the rule is not run and is listed in the report under 'Not evaluated: input not collected'. This keeps 'file missing (not collected)' apart from 'setting missing (not set)'.

## Contents

- [Cluster](#cluster): 12 rules
- [Settings changes (versus defaults)](#settings-changes-versus-defaults): 5 rules
- [Nodes (JVM, OS, disk, thread pools)](#nodes-jvm-os-disk-thread-pools): 13 rules
- [Shards and indices](#shards-and-indices): 21 rules
- [Oversharding and small shards](#oversharding-and-small-shards): 3 rules
- [Official guidance baselines (settings, shards, performance, disk, vectors)](#official-guidance-baselines-settings-shards-performance-disk-vectors): 25 rules
- [Hot spots and balancing](#hot-spots-and-balancing): 7 rules
- [Storage cost](#storage-cost): 6 rules
- [Operations and security](#operations-and-security): 13 rules
- [Mappings, ILM policies, cluster coordination, detailed stats](#mappings-ilm-policies-cluster-coordination-detailed-stats): 18 rules
- [Runtime (hot threads, logs)](#runtime-hot-threads-logs): 2 rules
- [OS settings (syscalls/ in local and remote mode)](#os-settings-syscalls-in-local-and-remote-mode): 1 rule
- [Trend (--baseline comparison mode)](#trend---baseline-comparison-mode): 11 rules
- [Settings knowledge base](#settings-knowledge-base)
- [All thresholds](#all-thresholds)

## Cluster

### CLU-001: Cluster status is green

| Item | Details |
| --- | --- |
| Function | `cluster.r_cluster_status` |
| Evidence basis | Reported fact |
| Possible severities | Critical, Warning, OK |
| Required input | (cluster_health.json) |
| Source files | cluster_health.json |
| References | [8.19 · cluster health](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-health.html)<br>[8.19 · cluster allocation explain](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-allocation-explain.html)<br>[9.x · Get the cluster health status](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-cluster-health)<br>[9.x · Troubleshooting shard allocation](https://www.elastic.co/docs/troubleshoot/elasticsearch/diagnose-unassigned-shards) |

**Decision logic**

Reports cluster_health.status as is. red → Critical, yellow → Warning, green → OK.

### CLU-002, CLU-003: Unassigned shards present

| Item | Details |
| --- | --- |
| Function | `cluster.r_unassigned_reason` |
| Findings | CLU-002 Unassigned shards present / CLU-003 allocation explain result |
| Evidence basis | Reported fact |
| Possible severities | Critical, Warning, Info |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (indices.json or shards.json or cat_shards.txt) |
| Source files | allocation_explain.json / indices.json / shards.json |
| References | [8.19 · cluster allocation explain](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-allocation-explain.html)<br>[9.x · Explain the shard allocations](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-cluster-allocation-explain)<br>[9.x · Troubleshooting shard allocation](https://www.elastic.co/docs/troubleshoot/elasticsearch/diagnose-unassigned-shards) |

**Decision logic**

Counts shards with state=UNASSIGNED in the shard list, grouped by unassigned.reason. Any unassigned primary → Critical; replicas only → Warning (CLU-002). If allocation_explain.json is present, the decider result is reported too: can_allocate != yes → Warning, otherwise Info (CLU-003).

### CLU-004, CLU-004.(sub-items): All Health API indicators are green

| Item | Details |
| --- | --- |
| Function | `cluster.r_internal_health` |
| Findings | CLU-004 All Health API indicators are green / CLU-004. Health API indicator problem: %s (%s) |
| Evidence basis | Reported fact |
| Possible severities | Critical, Warning, Info, OK |
| Required input | (internal_health.json) |
| Source files | internal_health.json |
| References | [8.19 · health api](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/health-api.html)<br>[9.x · Get the cluster health](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-health-report) |

**Decision logic**

Passes through the Health API (_health_report) indicators. Any indicator red → Critical, yellow → Warning, all green → OK. unknown is not rated. A non-green disk indicator is Info when the only cause is a dedicated frozen node over flood_stage.frozen (cache only).

### CLU-005: Master pending task backlog

| Item | Details |
| --- | --- |
| Function | `cluster.r_pending_tasks` |
| Evidence basis | Tool threshold |
| Possible severities | Critical, Warning |
| Thresholds | `max_task_wait_ms_warn` = 30,000 ([Tool])<br>`pending_tasks_crit` = 100 ([Tool])<br>`pending_tasks_warn` = 10 ([Tool])<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (cluster_health.json) |
| Source files | cluster_health.json / cluster_pending_tasks.json |
| References | [8.19 · cluster pending](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-pending.html)<br>[9.x · Get the pending cluster tasks](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-cluster-pending-tasks) |

**Decision logic**

Master pending tasks. Count >= pending_tasks_crit or longest wait >= max_task_wait_ms_warn x 4 → Critical; count >= pending_tasks_warn or longest wait >= max_task_wait_ms_warn → Warning.

### CLU-006, CLU-007: No master-eligible nodes

| Item | Details |
| --- | --- |
| Function | `cluster.r_master_quorum` |
| Findings | CLU-006 No master-eligible nodes / CLU-007 No dedicated master nodes |
| Evidence basis | Official / Tool threshold |
| Possible severities | Critical, Warning |
| Thresholds | `dedicated_master_data_nodes` = 10 ([Tool] Field guideline: data node count from which dedicated masters are expected) |
| Required input | (nodes.json) |
| Source files | nodes.json |
| References | [8.19 · modules node](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/modules-node.html)<br>[8.19 · modules discovery quorums](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/modules-discovery-quorums.html)<br>[9.x · Node settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/node-settings)<br>[9.x · Quorum-based decision making](https://www.elastic.co/docs/deploy-manage/distributed-architecture/discovery-cluster-formation/modules-discovery-quorums) |

**Decision logic**

Number of master-eligible nodes (roles include master, voting_only included). 0 → Critical; 1 in a multi-node cluster → Critical,
and so is a single node that can be elected when the others are voting_only (official: a voting-only node never acts as the elected
master); 2 → Warning (losing one node loses quorum; official guidance: with 2 or fewer master-eligible nodes, all of them must stay up). An even count (4 or more) is not rated, because ES automatically leaves one node out of the voting configuration (CLU-006). No dedicated master and >= dedicated_master_data_nodes data nodes → Warning (CLU-007). The official docs only say dedicated masters make sense once a cluster has more than a handful of nodes; the node count is a field guideline.

### CLU-008, CLU-009, CLU-010: Node version mismatch

| Item | Details |
| --- | --- |
| Function | `cluster.r_version_consistency` |
| Findings | CLU-008 Node version mismatch / CLU-009 Old major version in use / CLU-010 JVM version mismatch between nodes |
| Evidence basis | Reported fact / Tool threshold |
| Possible severities | Warning |
| Thresholds | `eol_major_below` = 8 ([Tool] Majors below this trigger an old-version warning) |
| Required input | (nodes.json) |
| Source files | nodes.json / version.json |
| References | [8.19 · cluster nodes info](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-nodes-info.html)<br>[8.19 · rolling upgrades](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/rolling-upgrades.html)<br>[8.19 · setup upgrade](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/setup-upgrade.html)<br>[9.x · Get node information](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-nodes-info)<br>[9.x · Upgrade Elasticsearch](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/elasticsearch)<br>[9.x · Versioning and availability](https://www.elastic.co/docs/get-started/versioning-availability) |

**Decision logic**

More than 1 ES version across nodes → Warning (CLU-008). Major version < eol_major_below → Warning (CLU-009). More than 1 JVM version across nodes → Warning (CLU-010).

### CLU-013, CLU-014, CLU-011.(sub-items), CLU-012: Transient cluster settings in use

| Item | Details |
| --- | --- |
| Function | `cluster.r_risky_settings` |
| Findings | CLU-013 Transient cluster settings in use / CLU-014 Adaptive Replica Selection is disabled / CLU-011. Risky cluster setting: %s / CLU-012 Leftover node exclude setting |
| Evidence basis | Official / Reported fact |
| Possible severities | Warning, Info |
| Required input | (cluster_settings.json) |
| Source files | cluster_settings.json |
| References | [8.19 · cluster update settings](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-update-settings.html)<br>[8.19 · index management settings](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/index-management-settings.html)<br>[9.x · Update the cluster settings](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-cluster-put-settings)<br>[9.x · Edit Elastic Stack settings](https://www.elastic.co/docs/deploy-manage/deploy/elastic-cloud/edit-stack-settings)<br>[9.x · Index management settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/index-management-settings) |

**Decision logic**

Rates settings that differ from the default: set in persistent/transient, or else set in a node's elasticsearch.yml (the effective
value then). allocation.enable != all → Critical, rebalance.enable != all → Warning, disk.threshold_enabled=false → Critical, cluster.blocks.read_only(_allow_delete)=true → Critical, destructive_requires_name=false → Warning (CLU-011). A value in allocation.exclude._name/_ip/_host → Warning (CLU-012). Any transient setting → Info (CLU-013, no longer recommended since 7.16; on Elastic Cloud / ECE the platform's empty placeholder values are ignored). use_adaptive_replica_selection=false → Warning (CLU-014, default is true).

### CLU-015: Cluster shard limit nearly reached

| Item | Details |
| --- | --- |
| Function | `cluster.r_shard_capacity` |
| Evidence basis | Tool threshold |
| Possible severities | Critical, Warning |
| Thresholds | `max_shards_per_node_crit_pct` = 95 ([Tool] Usage against cluster.max_shards_per_node that becomes Critical)<br>`max_shards_per_node_headroom_pct_warn` = 80 ([Tool] Usage against cluster.max_shards_per_node) |
| Required input | (cluster_settings.json) and (cluster_health.json) and (nodes.json) |
| Source files | cluster_health.json / cluster_settings.json |
| References | [8.19 · misc cluster settings](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/misc-cluster-settings.html)<br>[8.19 · size your shards](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/size-your-shards.html)<br>[9.x · Miscellaneous cluster settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/miscellaneous-cluster-settings)<br>[9.x · Shard sizing guide](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards) |

**Decision logic**

Usage of the cluster shard limit (CLU-015).

Official counting: cluster.max_shards_per_node applies to non-frozen data nodes and counts the primary and replica shards of
open indices, unassigned ones included; closed indices do not count, and frozen (partially mounted) indices count against
cluster.max_shards_per_node.frozen instead. Usage = (active + unassigned - shards of partially mounted indices - shards of
closed indices) / (cluster.max_shards_per_node x non-frozen data nodes). Closed indices come from cat indices (status close).
>= max_shards_per_node_headroom_pct_warn → Warning, >= max_shards_per_node_crit_pct → Critical.

### CLU-016: Dangling indices present

| Item | Details |
| --- | --- |
| Function | `cluster.r_dangling` |
| Evidence basis | Reported fact |
| Possible severities | Warning |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (dangling_indices.json) |
| Source files | dangling_indices.json |
| References | [8.19 · dangling indices list](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/dangling-indices-list.html)<br>[9.x · Get the dangling indices](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-dangling-indices-list-dangling-indices) |

**Decision logic**

Warning if there is 1 or more dangling index.

### CLU-017: Long-running tasks

| Item | Details |
| --- | --- |
| Function | `cluster.r_long_tasks` |
| Evidence basis | Tool threshold |
| Possible severities | Warning, Info |
| Thresholds | `long_running_task_ms_high` = 3,600,000 ([Tool] 1 hour: long task becomes a Warning)<br>`long_running_task_ms_warn` = 300,000 ([Tool] 5 minutes)<br>`monitoring_task_ms_info` = 86,400,000 ([Tool] 24 hours: monitoring/internal tasks are reported only past this)<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (tasks.json) |
| Source files | tasks.json |
| References | [8.19 · tasks](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/tasks.html)<br>[9.x · Get all tasks](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-tasks-list) |

**Decision logic**

Long-running tasks grouped by action (CLU-017). Always-running persistent tasks are excluded.

Monitoring and internal tasks (cluster:monitor/*, indices:monitor/*, internal:*) are reported only past
monitoring_task_ms_info. Other tasks: longest run >= long_running_task_ms_high → Warning, >= long_running_task_ms_warn → Info.
Write-path actions (bulk, reindex, update/delete by query, forcemerge, shrink/split/clone) are marked, because a stuck
write task holds resources and blocks follow-up work. One row per action with the task count and the longest run.

### CLU-018, CLU-019: Data nodes are unevenly spread across availability zones

| Item | Details |
| --- | --- |
| Function | `cluster.r_zone_balance` |
| Findings | CLU-018 Data nodes are unevenly spread across availability zones / CLU-019 Shard allocation awareness not set |
| Evidence basis | Tool threshold |
| Possible severities | Warning |
| Required input | (nodes.json) and (cluster_settings.json) |
| Source files | cluster_settings.json / nodes.json / nodes.json |
| References | [8.19 · modules cluster](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/modules-cluster.html)<br>[9.x · Cluster-level shard allocation and routing settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) |

**Decision logic**

Rated only when the data nodes have 2 or more distinct zone attribute values (availability_zone / zone / logical_availability_zone / rack_id).
Node count per zone is compared within each data tier (tiers are often spread over a different number of zones by design):
a tier with 2 or more zones and max - min >= 2 or max >= min x 2 → Warning (CLU-018). awareness.attributes not set in cluster
settings or in any node's elasticsearch.yml → Warning (CLU-019).

### CLU-020: Shard recovery in progress

| Item | Details |
| --- | --- |
| Function | `cluster.r_recovery_inflight` |
| Evidence basis | Reported fact |
| Possible severities | Info |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (recovery.json) |
| Source files | recovery.json |
| References | [8.19 · recovery](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/recovery.html)<br>[9.x · Index recovery settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/index-recovery-settings) |

**Decision logic**

Info if recovery.json has any shard with stage != DONE.

## Settings changes (versus defaults)

### SET-001, SET-002: Cluster settings changed from the default

| Item | Details |
| --- | --- |
| Function | `settings.r_cluster_setting_changes` |
| Findings | SET-001 Cluster settings changed from the default / SET-002 Cluster settings explicitly set to the default value |
| Evidence basis | Official |
| Possible severities | Info, OK |
| Required input | (cluster_settings.json) |
| Source files | cluster_settings.json |
| References | [8.19 · cluster update settings](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-update-settings.html)<br>[9.x · Update the cluster settings](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-cluster-put-settings) |

**Decision logic**

Compares every cluster setting explicitly set in persistent / transient with the official default.

For settings whose default is registered in the official docs (settings_kb), reports 'original default / direction (↑↓) / impact of the change' (SET-001);
for unregistered settings, reports only the value as 'no description registered'. A value identical to the default is reported separately as Info (SET-002, 'same as default').
Severity is the highest risk among the change directions of the registered settings (Warning at most). Settings judged by a dedicated rule (CLU-011 and others) are listed but left out of the severity.
No changes → OK.

### SET-003: elasticsearch.yml value is overridden by the cluster settings API

| Item | Details |
| --- | --- |
| Function | `settings.r_yml_shadowed` |
| Evidence basis | Official |
| Possible severities | Info |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (cluster_settings.json) and (nodes.json) |
| Source files | nodes.json / cluster_settings.json |
| References | [8.19 · cluster update settings](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-update-settings.html)<br>[9.x · Update the cluster settings](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-cluster-put-settings) |

**Decision logic**

Checks whether a value in elasticsearch.yml (node settings) is shadowed by persistent/transient.

If the same key is set in both node settings and cluster API settings with different values, the API value applies per the official precedence
and the yml value is ignored (Info). This tells you when editing the yml has no effect.

### SET-004: Node settings changed from the default (elasticsearch.yml)

| Item | Details |
| --- | --- |
| Function | `settings.r_node_setting_changes` |
| Evidence basis | Official |
| Possible severities | Info |
| Required input | (nodes.json) |
| Source files | nodes.json |
| References | [8.19 · cluster nodes info](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-nodes-info.html)<br>[9.x · Get node information](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-nodes-info) |

**Decision logic**

Checks whether node settings (elasticsearch.yml, including static ones) with a registered official default differ from that default.

Node-specific settings (name, paths, network, security certificates, etc.) are excluded. Values are collected across nodes and reported per setting and value;
severity is the highest risk among the change directions (Warning at most, settings with a dedicated rule excluded). node.processors, thread_pool.write.size and thread_pool.search.size
are not treated as changes when they equal the value derived from the allocated CPU count. If ECH/ECE is detected, the values are treated as platform-managed and reduced to Info
(on ECK the user sets them in the Elasticsearch resource, so they are rated).
A static setting needs a yml edit and a restart on every target node.

### SET-005: Settings differ across data nodes

| Item | Details |
| --- | --- |
| Function | `settings.r_node_setting_consistency` |
| Evidence basis | Official |
| Possible severities | Warning, Info |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (nodes.json) |
| Source files | nodes.json |
| References | [8.19 · cluster nodes info](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-nodes-info.html)<br>[9.x · Get node information](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-nodes-info) |

**Decision logic**

Checks whether settings that should match across nodes (indexing buffer, caches, thread pools, search, transport, etc.) differ between nodes or are set on only some nodes.

The scope is explicitly set keys under _CONSISTENCY_PREFIX, minus node-specific settings. Data nodes are compared only with
nodes of the same data tier (all nodes if no data nodes are identified): tiers usually run on different hardware, so values
such as node.processors differ between tiers by design. A setting missing on some nodes counts as a difference. Any mismatch → Warning
(Info when ECH/ECE is detected, since the platform writes the yml).

### SET-006: Index settings changed from the default

| Item | Details |
| --- | --- |
| Function | `settings.r_index_setting_changes` |
| Evidence basis | Official |
| Possible severities | Info |
| Required input | (settings.json) |
| Source files | settings.json |
| References | [8.19 · indices get settings](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/indices-get-settings.html)<br>[9.x · Get index settings](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-indices-get-settings) |

**Decision logic**

Counts, per setting and value, the explicitly set settings of user indices that have a registered official default and differ from it.

Identity information added automatically at index creation (uuid, creation_date, version, provided_name, number_of_shards,
tier preference, etc.) has no registered default, so it is naturally excluded. System indices are excluded, and so are searchable
snapshot mounts: ES sets their write block, 0 replicas and other settings when it mounts them, and they cannot be changed. The
merge settings that data stream lifecycle writes on the indices it manages (floor_segment, merge_factor) are left out too.
Severity is the highest risk among the change directions (Warning at most, settings with a dedicated rule excluded).

## Nodes (JVM, OS, disk, thread pools)

### JVM-001: JVM memory pressure is OK

| Item | Details |
| --- | --- |
| Function | `nodes.r_heap_usage` |
| Evidence basis | Official |
| Possible severities | Critical, Warning, OK |
| Thresholds | `heap_used_pct_crit` = 85 ([Official] JVM memory pressure to act on (high JVM memory pressure guide))<br>`heap_used_pct_warn` = 75 ([Official] JVM memory pressure (old gen used / max) shown red on Elastic Cloud) |
| Required input | (nodes_stats.json) |
| Source files | nodes_stats.json |
| References | [8.19 · cluster nodes stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-nodes-stats.html)<br>[8.19 · jvm options](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/jvm-options.html)<br>[9.x · Get node statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-nodes-stats)<br>[9.x · JVM settings (heap size)](https://www.elastic.co/docs/reference/elasticsearch/jvm-settings) |

**Decision logic**

JVM memory pressure per node: old generation pool used / max (jvm.mem.pools.old), the measure the official docs use.
>= heap_used_pct_crit (85, official: act when memory pressure stays above 85%) → Critical, >= heap_used_pct_warn (75, the
level at which Elastic Cloud shows memory pressure in red) → Warning, otherwise OK. heap_used_percent at one moment also counts
young generation garbage, so it is only shown; it is used for the rating only when the old pool is not reported.

### JVM-002, JVM-003, JVM-004: Heap past the compressed oops boundary

| Item | Details |
| --- | --- |
| Function | `nodes.r_heap_sizing` |
| Findings | JVM-002 Heap past the compressed oops boundary / JVM-003 Heap too large relative to physical memory / JVM-004 Xms and Xmx differ |
| Evidence basis | Official |
| Possible severities | Warning, Info |
| Thresholds | `heap_max_bytes_crit` = 30GiB ([Official] Compressed oops boundary can be as high as about 30GB (used when the JVM flag is missing))<br>`heap_oops_safe_bytes` = 26GiB ([Official] 26GB is safe on most systems (used when the JVM flag is missing))<br>`heap_vs_ram_pct_warn` = 50 ([Official] Heap <= 50% of total memory)<br>`heap_vs_ram_tolerance_pct` = 2 ([Tool] Tolerance for rounding and adjusted_total error) |
| Required input | (nodes.json) and (nodes_stats.json) |
| Source files | nodes.json / nodes.json / nodes_stats.json |
| References | [8.19 · jvm options](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/jvm-options.html)<br>[9.x · JVM settings](https://www.elastic.co/docs/reference/elasticsearch/jvm-settings) |

**Decision logic**

Compressed oops, heap versus RAM, and Xms versus Xmx (JVM-002 to 004).

JVM-002 rests on the flag the JVM reports (nodes.json jvm.using_compressed_ordinary_object_pointers): false → Warning, true → fine
whatever the heap size. Only when the flag is missing is the heap size used: the official docs say 26GB is safe on most systems
and the boundary can be as high as about 30GB, so heap >= heap_max_bytes_crit (30GiB) → Warning and >= heap_oops_safe_bytes
(26GiB) → Info.
heap_max / os.mem.adjusted_total > heap_vs_ram_pct_warn + heap_vs_ram_tolerance_pct → Warning (JVM-003); for a node whose only
role is master the line is 60% (ES automatic heap sizing gives such nodes 60% of memory). heap_init (Xms) != heap_max (Xmx) → Warning (JVM-004).

### JVM-005: GC load is within the normal range

| Item | Details |
| --- | --- |
| Function | `nodes.r_gc` |
| Evidence basis | Tool threshold |
| Possible severities | Critical, Warning, OK |
| Thresholds | `old_gc_per_hour_crit` = 30 ([Tool] Old GC count per hour)<br>`old_gc_per_hour_warn` = 6 ([Tool] Old GC count per hour)<br>`old_gc_time_ratio_crit` = 0.05 ([Tool] Cumulative old GC time / uptime)<br>`old_gc_time_ratio_warn` = 0.02 ([Tool] Cumulative old GC time / uptime)<br>`young_gc_time_ratio_warn` = 0.05 ([Tool] Cumulative young GC time / uptime) |
| Required input | (nodes_stats.json) |
| Source files | nodes_stats.json |
| References | [8.19 · cluster nodes stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-nodes-stats.html)<br>[9.x · Get node statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-nodes-stats) |

**Decision logic**

old share = old collection_time / uptime, old GC per hour = old count / uptime (h), young share = young time / uptime. old share >= old_gc_time_ratio_crit or per-hour >= old_gc_per_hour_crit → Critical. Any of old share >= warn, per-hour >= warn, or young share >= young_gc_time_ratio_warn → Warning. Otherwise OK. Nodes up for less than an hour are listed but not rated (nothing is reported when no node has been up that long). These are cumulative values, so compare mode (DIF-006) is more accurate.

### OS-001, OS-002, OS-003, OS-004, OS-005, OS-006, OS-007: High CPU load

| Item | Details |
| --- | --- |
| Function | `nodes.r_os` |
| Findings | OS-001 High CPU load / OS-002 Swap enabled / OS-003 Container CPU throttling occurred / OS-004 High file descriptor usage / OS-005 bootstrap.memory_lock not applied / OS-006 Recently restarted nodes / OS-007 Most nodes restarted recently |
| Evidence basis | Official / Reported fact / Tool threshold |
| Possible severities | Critical, Warning, Info |
| Thresholds | `cgroup_throttle_ratio_crit` = 0.05 ([Tool] throttled / elapsed periods)<br>`cgroup_throttle_ratio_warn` = 0.01 ([Tool] throttled / elapsed periods)<br>`fd_used_pct_warn` = 70 ([Tool] Open files / maximum (official minimum limit is 65,535))<br>`load_host_cpu_pct_max` = 50 ([Tool] Container nodes below this CPU percentage are not rated on load average (it is the host's))<br>`load_per_cpu_crit` = 1.5 ([Tool] load15 / CPU cores)<br>`load_per_cpu_warn` = 1.0 ([Tool] load15 / CPU cores)<br>`restart_share_warn` = 0.5 ([Tool] Share of nodes restarted within uptime_short_hours)<br>`uptime_short_hours` = 6 ([Tool] Treats the node as recently restarted) |
| Required input | (nodes_stats.json) |
| Source files | nodes.json / nodes_stats.json |
| References | [8.19 · cluster nodes stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-nodes-stats.html)<br>[9.x · Get node statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-nodes-stats)<br>[9.x · Edit Elastic Stack settings](https://www.elastic.co/docs/deploy-manage/deploy/elastic-cloud/edit-stack-settings)<br>[9.x · Cloud performance metrics](https://www.elastic.co/docs/troubleshoot/monitoring/performance) |

**Decision logic**

load15 / available_processors >= load_per_cpu_crit → Critical, >= warn → Warning (OS-001, nodes in both ranges are listed). A container node (Elastic Cloud / ECE / ECK, or a cgroup CPU quota or memory limit) with cpu% below load_host_cpu_pct_max is not rated: inside a container the load average can be the host's, so it is listed as Info. On Linux the load average also counts processes waiting on disk, so high load with low CPU often points to storage. swap_total > 0 and mlockall is not true → Warning, Info on managed ECH/ECE hosts (OS-002). cgroup throttled / elapsed_periods >= cgroup_throttle_ratio_crit with cpu% >= load_host_cpu_pct_max at collection → Critical, otherwise >= warn → Warning (OS-003; the counters are cumulative since the container started). open_fd / max_fd >= fd_used_pct_warn → Warning (OS-004). mlockall=false and no swap → Info (OS-005). uptime < uptime_short_hours → Warning (OS-006). restart_share_warn or more of the nodes restarted within uptime_short_hours → Warning (OS-007): cumulative counters (GC, rejections, cache, latency averages) then cover only a short window.

### DISK-001, DISK-002, DISK-003, DISK-004, DISK-005: Disk flood stage exceeded

| Item | Details |
| --- | --- |
| Function | `nodes.r_disk` |
| Findings | DISK-001 Disk flood stage exceeded / DISK-002 Disk high watermark exceeded / DISK-003 Disk low watermark exceeded / DISK-004 Disk usage approaching the low watermark / DISK-005 Disk usage spread across nodes in the same tier |
| Evidence basis | Official / Tool threshold |
| Possible severities | Critical, Warning, Info, OK |
| Thresholds | `disk_imbalance_pct_warn` = 15 ([Tool] Disk usage spread between nodes (percentage points))<br>`disk_low_margin_pct` = 10 ([Tool] Percentage points left before the effective low watermark) |
| Required input | (nodes_stats.json) |
| Source files | nodes_stats.json |
| References | [8.19 · modules cluster](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/modules-cluster.html)<br>[9.x · Cluster-level shard allocation and routing settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) |

**Decision logic**

Data node usage = 1 - available / total. Against the effective watermarks (max_headroom applied, context.watermark_used_pct): at or above flood → Critical (DISK-001; dedicated frozen nodes are cache only, so above flood_stage.frozen they get a separate Info and nothing else), at or above high → Critical (DISK-002, shards are forced off the node and indexing stops once none can move away), at or above low → Warning (DISK-003), at or above low - disk_low_margin_pct → Warning (DISK-004, only when none of the first three apply). Usage spread between nodes (max - min) >= disk_imbalance_pct_warn → Warning (DISK-005). Nothing applies → OK. With several data paths, as ES does, flood and high use the path with the least available space and low uses the path with the most. With disk.threshold_enabled=false the impact says no watermark is enforced.

### TP-001, TP-002: Thread pool rejections occurred

| Item | Details |
| --- | --- |
| Function | `nodes.r_thread_pools` |
| Findings | TP-001 Thread pool rejections occurred / TP-002 Queue backlog at collection time |
| Evidence basis | Reported fact |
| Possible severities | Critical, Warning, Info, OK |
| Thresholds | `rejected_crit` = 1,000 ([Tool] Total cumulative rejections)<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (nodes_stats.json) |
| Source files | nodes_stats.json |
| References | [8.19 · modules threadpool](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/modules-threadpool.html)<br>[9.x · Thread pool settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/thread-pool-settings) |

**Decision logic**

Cumulative rejected count across all thread pools. Sum > 0 → Warning; sum >= rejected_crit and the queue > 0 on a pool that was rejecting at collection time → Critical (cumulative values alone never raise it to Critical); 0 → OK (TP-001). Queue > 0 on a main pool (write/search/get, etc.) → Info (TP-002).

### BRK-001, BRK-002: Circuit breaker trip history

| Item | Details |
| --- | --- |
| Function | `nodes.r_breakers` |
| Findings | BRK-001 Circuit breaker trip history / BRK-002 High circuit breaker usage |
| Evidence basis | Reported fact / Tool threshold |
| Possible severities | Critical, Warning |
| Thresholds | `breaker_tripped_warn` = 1 ([Tool] Breaker trip count (1 = any history))<br>`breaker_used_pct_warn` = 70 (Circuit breaker estimated size / limit (%) that counts as high usage (request, fielddata, in_flight_requests and others))<br>`heap_used_pct_crit` = 85 ([Official] JVM memory pressure to act on (high JVM memory pressure guide)) |
| Required input | (nodes_stats.json) |
| Source files | nodes_stats.json |
| References | [8.19 · circuit breaker](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/circuit-breaker.html)<br>[9.x · Circuit breaker settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings) |

**Decision logic**

breaker.tripped >= breaker_tripped_warn → Warning; Critical if usage at collection time is also at breaker_used_pct_warn (BRK-001;
the cumulative trip history alone never raises it to Critical). No trip history and estimated / limit >= breaker_used_pct_warn →
Warning (BRK-002).
With indices.breaker.total.use_real_memory (default true) the parent estimate is the real heap use, young generation garbage
included, and before it trips ES first forces a young GC (G1OverLimitStrategy in the source). Its usage at one moment is then not
rated here; old generation pressure is rated in JVM-001. Its trips (BRK-001) are still reported, and they are Critical only when
that node's JVM memory pressure is at heap_used_pct_crit or above.

### IP-001: Indexing pressure rejections

| Item | Details |
| --- | --- |
| Function | `nodes.r_indexing_pressure` |
| Evidence basis | Reported fact |
| Possible severities | Warning |
| Required input | (nodes_stats.json) |
| Source files | nodes_stats.json |
| References | [8.19 · index modules indexing pressure](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/index-modules-indexing-pressure.html)<br>[9.x · Indexing pressure settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/pressure) |

**Decision logic**

Warning if coordinating, primary or replica rejections under indexing_pressure.memory.total are > 0 (util.ip_rejections; the
other *_rejections counters are shown but do not trigger it).

A value of -1 means the node could not report the counter (mixed versions during an upgrade) and is ignored.

### FD-001, FD-002: fielddata uses a large share of the heap

| Item | Details |
| --- | --- |
| Function | `nodes.r_fielddata` |
| Findings | FD-001 fielddata uses a large share of the heap / FD-002 Top fielddata consumers |
| Evidence basis | Reported fact / Tool threshold |
| Possible severities | Warning, Info |
| Thresholds | `fielddata_heap_pct_warn` = 10 ([Tool] fielddata / heap)<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (nodes_stats.json) |
| Source files | fielddata.json / nodes_stats.json |
| References | [8.19 · modules fielddata](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/modules-fielddata.html)<br>[9.x · Field data cache settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/field-data-cache-settings) |

**Decision logic**

Node fielddata memory / heap_max >= fielddata_heap_pct_warn → Warning (FD-001). Largest field in fielddata.json above 64MB → Info (FD-002).

### ING-001: Ingest pipeline failures

| Item | Details |
| --- | --- |
| Function | `nodes.r_ingest_failures` |
| Evidence basis | Tool threshold |
| Possible severities | Warning, Info |
| Thresholds | `ingest_fail_ratio_warn` = 0.01 ([Tool] Failed / processed documents of a pipeline)<br>`ingest_failed_warn` = 1 ([Tool])<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (nodes_stats.json) |
| Source files | nodes_stats.json |
| References | [8.19 · cluster nodes stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-nodes-stats.html)<br>[9.x · Get node statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-nodes-stats) |

**Decision logic**

Ingest pipeline failures, rated by failure ratio per pipeline (ING-001).

Runs when any node has ingest.total.failed >= ingest_failed_warn. Failed and processed counts are summed per pipeline across nodes,
and the failure ratio is failed / processed. Any pipeline at or above ingest_fail_ratio_warn → Warning, otherwise Info.
Counters are cumulative since node start, and a pipeline called from another pipeline is counted in both (a nested
pipeline counts its own failure even when the caller handles it with on_failure or ignore_failure). When no pipeline has
failures (documents that failed before any pipeline ran, such as an unparsable source), the node totals failed / count are rated.

### NODE-001, NODE-003: Uneven node specs within the same tier

| Item | Details |
| --- | --- |
| Function | `nodes.r_node_heterogeneity` |
| Findings | NODE-001 Uneven node specs within the same tier / NODE-003 Node specs per tier |
| Evidence basis | Reported fact / Tool threshold |
| Possible severities | Warning, Info |
| Required input | (nodes.json) and (nodes_stats.json) |
| Source files | nodes.json / nodes.json / nodes_stats.json |
| References | [8.19 · cluster nodes info](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-nodes-info.html)<br>[9.x · Get node information](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-nodes-info) |

**Decision logic**

Different heap or CPU count within the same tier (data role combination) → Warning (NODE-001).

Different specs across tiers are normal design, so differences between tiers are not rated; only a spec table per tier is reported as Info
(NODE-003). Within a tier, shards are spread evenly, so the smaller node saturates first and sets the processing limit of that tier.

### PERF-012: Slow average flush, refresh or merge

| Item | Details |
| --- | --- |
| Function | `nodes.r_write_latency` |
| Evidence basis | Tool threshold |
| Possible severities | Warning, Info |
| Thresholds | `flush_avg_ms_info` = 800 ([Tool] Field baseline: average flush time per flush)<br>`flush_avg_ms_warn` = 1,200 ([Tool] Field baseline)<br>`merge_avg_ms_info` = 20,000 ([Tool] Field baseline: average merge time per merge)<br>`merge_avg_ms_warn` = 40,000 ([Tool] Field baseline)<br>`refresh_avg_ms_info` = 40 ([Tool] Field baseline: average refresh time per refresh)<br>`refresh_avg_ms_warn` = 70 ([Tool] Field baseline)<br>`write_latency_min_ops` = 100 ([Tool] Minimum flushes/refreshes/merges before a node average is rated)<br>`write_node_index_share_min` = 0.1 ([Tool] A node indexes if its index_total is this share of the busiest node) |
| Source files | nodes_stats.json (indices.flush / refresh / merges) |
| References | [8.19 · cluster nodes stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-nodes-stats.html)<br>[9.x · Get node statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-nodes-stats) |

**Decision logic**

Average flush, refresh and merge time per node (nodes_stats indices.flush/refresh/merges total_time / total).

Only nodes that actually index are rated: indexing rate of the node (indices.indexing.index_total per hour of uptime)
>= write_node_index_share_min of the busiest data node. The hourly rate keeps a recently restarted node comparable. Holding a data stream write index is not enough, because a low-volume stream can keep an idle write index
for months. On a node that does not index, merges come from a force merge (ILM forcemerge, the force merge that
searchable_snapshot runs in the preceding phase by default, or a manual _forcemerge) or from merges finishing after rollover.
Those merge large segments, so a long average there does not mean slow storage.
Any metric with fewer than write_latency_min_ops operations is skipped. Merge time is wall-clock time that includes the time
a merge was paused by merge I/O throttling or stopped, so throttled and stopped time are subtracted first.
Average >= *_avg_ms_warn → Warning, >= *_avg_ms_info → Info (PERF-012). These are field baselines, not official numbers,
and cumulative averages since node start. Slow flushes and merges usually point to storage that cannot keep up;
read them with IDX-005 (merge throttling) and IDX-014 (indexing throttled).

### PERF-013: Search threads busy while CPU is low

| Item | Details |
| --- | --- |
| Function | `nodes.r_search_pool_wait` |
| Evidence basis | Tool threshold |
| Possible severities | Warning, Info |
| Thresholds | `search_io_cpu_pct_max` = 50 ([Tool] Busy search pool with node CPU below this suggests threads waiting)<br>`search_pool_busy_share` = 0.8 ([Tool] Active search threads / pool size counted as busy) |
| Required input | (nodes.json) and (nodes_stats.json) |
| Source files | nodes.json / nodes_stats.json |
| References | [8.19 · cluster nodes stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-nodes-stats.html)<br>[9.x · Get node statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-nodes-stats) |

**Decision logic**

Search thread pool busy while the node CPU is low (PERF-013), from the point-in-time values at collection.

active search threads >= search_pool_busy_share of the pool size (nodes.json thread_pool.search.size) and node CPU% <
search_io_cpu_pct_max. Threads that are busy without using CPU are usually waiting, most often on storage reads (frozen shared
cache, remote storage) and sometimes on locks or other nodes. Queued searches on such a node → Warning, otherwise Info.
On frozen-only nodes, searches read from the snapshot repository by design, so a busy pool there counts only when searches
are also queued. This is a single moment, so read it with hot threads (RT-001) and the storage findings (FRZ-002, PERF-009, DISK-008).

## Shards and indices

### SHD-001: Too many shards per node (guideline for versions before 8.3)

| Item | Details |
| --- | --- |
| Function | `shards.r_shard_density` |
| Evidence basis | Official |
| Possible severities | Critical, Warning, Info, OK |
| Thresholds | `shards_per_gb_heap_crit` = 30 ([Tool] Versions before 8.3 only)<br>`shards_per_gb_heap_warn` = 20 ([Official] 20 shards per 1GB of heap (versions before 8.3 only)) |
| Required input | (indices.json or shards.json or cat_shards.txt) and (nodes.json) |
| Source files | indices.json / nodes_stats.json |
| References | [8.19 · size your shards](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/size-your-shards.html)<br>[9.x · Size your Elasticsearch shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards) |

**Decision logic**

Shard density per node.

'20 shards per 1GB of heap' is the official guideline for versions before 8.3. From 8.3 the heap overhead per shard dropped sharply
(Elastic blog), and the docs replaced the guideline during 8.3.x with the 'field mapper heap estimate (SHD-010)' and cluster.max_shards_per_node (CLU-015).
So on 8.3 or later it is not rated and only the current numbers are shown. Dedicated frozen
nodes are never rated: they hold partial mounts under their own limit (cluster.max_shards_per_node.frozen).

### SHD-006: Uneven shard count across nodes in the same tier

| Item | Details |
| --- | --- |
| Function | `shards.r_shard_balance` |
| Evidence basis | Tool threshold |
| Possible severities | Warning, Info |
| Thresholds | `shard_balance_min_diff` = 10 (Minimum difference in shard count between nodes of the same tier before the spread is reported (SHD-006)) |
| Required input | (indices.json or shards.json or cat_shards.txt) |
| Source files | indices.json / nodes.json |
| References | [8.19 · modules cluster](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/modules-cluster.html)<br>[9.x · Cluster-level shard allocation and routing settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) |

**Decision logic**

Spread in shard count between nodes within the same tier of 25% of the average or more, and at least shard_balance_min_diff
shards → Warning before 8.6, Info from 8.6.

Each tier holds different data and has a different node count, so differences in shard count between tiers are normal and are not compared.
From 8.6 the desired balance allocator also weighs write load and disk usage, and the docs say shard counts may end up uneven on purpose
to spread the node work evenly, so the spread is reported but not rated as a problem.

### IDX-010: Unhealthy data streams

| Item | Details |
| --- | --- |
| Function | `shards.r_data_stream_health` |
| Evidence basis | Reported fact |
| Possible severities | Critical, Warning |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (data_stream.json) |
| Source files | commercial/data_stream.json |
| References | [8.19 · indices get data stream](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/indices-get-data-stream.html)<br>[9.x · Get data streams](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-indices-get-data-stream) |

**Decision logic**

data stream status RED → Critical, YELLOW → Warning.

### PERF-003: Low cache hit rate with excessive evictions

| Item | Details |
| --- | --- |
| Function | `shards.r_cache_efficiency` |
| Evidence basis | Tool threshold |
| Possible severities | Warning, Info |
| Required input | (indices_stats.json) |
| Source files | indices_stats.json |
| References | [8.19 · indices stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/indices-stats.html)<br>[9.x · Get index statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-indices-stats) |

**Decision logic**

Efficiency of the query cache and the shard request cache.

Only the request cache is rated (at least 10000 lookups, hit rate < 20% and evictions > hits → Warning). Query cache evictions also count entries dropped
when segments close after merges, and misses include lookups the caching policy chose not to cache, so a low query cache hit rate
on its own is normal and only shown.

### SHD-002, SHD-003: Very large shards

| Item | Details |
| --- | --- |
| Function | `shards.r_shard_size` |
| Findings | SHD-002 Very large shards / SHD-003 Large shards |
| Evidence basis | Official / Tool threshold |
| Possible severities | Critical, Warning |
| Thresholds | `docs_rollover_overshoot_pct` = 5 ([Tool] Allowed overshoot of a rolled-over shard past 200M docs (ILM checks every poll_interval))<br>`shard_size_gb_crit` = 200 ([Tool] Upper bound based on recovery time)<br>`shard_size_gb_warn` = 50 ([Official] Shards of 10-50GB)<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (indices.json or shards.json or cat_shards.txt) |
| Source files | indices.json |
| References | [8.19 · size your shards](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/size-your-shards.html)<br>[9.x · Size your Elasticsearch shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards) |

**Decision logic**

Primary shard store >= shard_size_gb_crit → Critical (SHD-002), above shard_size_gb_warn (official upper bound 50GB) by more than
docs_rollover_overshoot_pct → Warning (SHD-003). Rollover at max_primary_shard_size 50gb (the built-in policies) is checked every
indices.lifecycle.poll_interval, so shards end a little above 50GB by design.

### SHD-004: Too many small shards

| Item | Details |
| --- | --- |
| Function | `shards.r_small_shards` |
| Evidence basis | Tool threshold |
| Possible severities | Warning |
| Thresholds | `small_shard_count_warn` = 50 ([Tool])<br>`small_shard_mb` = 1,024 ([Tool] Small shard threshold)<br>`small_shard_ratio_warn` = 0.5 ([Tool])<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (indices.json or shards.json or cat_shards.txt) |
| Source files | indices.json |
| References | [8.19 · size your shards](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/size-your-shards.html)<br>[8.19 · index modules](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/index-modules.html)<br>[9.x · Size your Elasticsearch shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards)<br>[9.x · General index settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) |

**Decision logic**

Warning if user-index primaries with store < small_shard_mb number at least small_shard_count_warn, and small primaries make up at least small_shard_ratio_warn of all primaries. System indices do not count toward the shard-count condition because users cannot tune them.
Current write indices (data streams, failure stores, rollover aliases) are small because they are still being filled, so they are
not counted as small. Unassigned primaries (no store size) are skipped. The evidence groups the small user primaries by data stream
(or by index outside data streams), with how many are searchable snapshot mounts, which cannot be shrunk or force-merged. Lookup primaries are excluded from the user count and sizing ratio. Raw counts are preserved.

### IDX-001: Indices with 0 replicas

| Item | Details |
| --- | --- |
| Function | `shards.r_replica_zero` |
| Evidence basis | Tool threshold |
| Possible severities | Warning, Info |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (settings.json) and (indices_stats.json) |
| Source files | settings.json / indices_stats.json |
| References | [8.19 · index modules](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/index-modules.html)<br>[9.x · General index settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) |

**Decision logic**

User indices with number_of_replicas=0, no auto_expand_replicas (or 0-0), and not a searchable snapshot index → Warning.

With a single data node a replica cannot be allocated anywhere, so 0 replicas is the only green setting: Info there. Include lookup mode in the availability review and show its count separately.

### IDX-002: Replica count exceeds the number of data nodes

| Item | Details |
| --- | --- |
| Function | `shards.r_replica_unassignable` |
| Evidence basis | Reported fact |
| Possible severities | Warning |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (settings.json) and (nodes.json) |
| Source files | settings.json |
| References | [8.19 · index modules](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/index-modules.html)<br>[9.x · General index settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) |

**Decision logic**

number_of_replicas > (number of data nodes - 1) → Warning (replicas stay unassigned permanently). Indices with auto_expand_replicas are excluded. The node count per tier is not checked, so the rating is conservative (it can miss cases but never raises a false alarm). Without node information nothing is rated.

### IDX-003: High deleted-document ratio

| Item | Details |
| --- | --- |
| Function | `shards.r_deleted_docs` |
| Evidence basis | Tool threshold |
| Possible severities | Warning |
| Thresholds | `deleted_docs_ratio_warn` = 0.25 ([Tool])<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (indices_stats.json) |
| Source files | indices_stats.json |
| References | [8.19 · indices stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/indices-stats.html)<br>[9.x · Get index statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-indices-stats) |

**Decision logic**

For indices with primary store >= 1GB, deleted / (docs + deleted) >= deleted_docs_ratio_warn → Warning.

### IDX-004: Too many segments per shard

| Item | Details |
| --- | --- |
| Function | `shards.r_segments` |
| Evidence basis | Tool threshold |
| Possible severities | Warning |
| Thresholds | `segments_per_shard_warn` = 50 ([Tool])<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (indices_stats.json) and (indices.json or shards.json or cat_shards.txt) |
| Source files | indices_stats.json |
| References | [8.19 · indices stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/indices-stats.html)<br>[9.x · Get index statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-indices-stats) |

**Decision logic**

Primary segments / primary shards >= segments_per_shard_warn and primary store > 100MB → Warning.

Time-based indices (context.time_based: data streams and other indices with an @timestamp field, from 8.8) use
LogByteSizeMergePolicy, which only merges adjacent segments and keeps up to merge_factor - 1 (default 32 - 1) segments on each size
level (Lucene LogMergePolicy: a level spans 0.75 in log base merge_factor above floor_segment, 1.5 below it). A 20GB shard can hold
about 150 segments by design. For those indices the line is the larger of segments_per_shard_warn and (merge_factor - 1) x levels.

### IDX-005: Merge I/O throttling observed

| Item | Details |
| --- | --- |
| Function | `shards.r_merge_throttle` |
| Evidence basis | Tool threshold |
| Possible severities | Warning, Info |
| Thresholds | `merge_throttle_ratio_warn` = 0.05 ([Tool])<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (indices_stats.json) |
| Source files | indices_stats.json |
| References | [8.19 · indices stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/indices-stats.html)<br>[9.x · Get index statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-indices-stats) |

**Decision logic**

merges.total_throttled_time / merges.total_time >= merge_throttle_ratio_warn and cumulative throttled time > 60 seconds → listed.

The throttled time is the time merges slept because the merge scheduler rate-limits merge disk writes (auto_throttle, an adaptive
rate that rises when merges back up). A high share alone usually means merges were smoothed while merge activity was low, so it is
Info. Only when the same index also had indexing throttled (indexing.throttle_time_in_millis > 0, see IDX-014) did merges fall
behind → Warning.

### PERF-001, PERF-002: Indices with a high average query-phase time per shard

| Item | Details |
| --- | --- |
| Function | `shards.r_search_latency` |
| Findings | PERF-001 Indices with a high average query-phase time per shard / PERF-002 Indices with high average indexing latency |
| Evidence basis | Tool threshold |
| Possible severities | Critical, Warning |
| Thresholds | `index_latency_ms_crit` = 200 ([Tool] Average indexing time per document)<br>`index_latency_ms_warn` = 50 ([Tool] Average indexing time per document)<br>`min_query_total_for_latency` = 100 ([Tool] Indices with too few samples are not rated)<br>`search_latency_ms_crit` = 1,000 ([Tool] Average query latency per index)<br>`search_latency_ms_warn` = 200 ([Tool] Average query latency per index)<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (indices_stats.json) |
| Source files | indices_stats.json |
| References | [8.19 · indices stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/indices-stats.html)<br>[9.x · Get index statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-indices-stats) |

**Decision logic**

For indices with query_total >= min_query_total_for_latency, average query-phase time per shard = query_time / query_total (counted once per shard, not request latency). >= search_latency_ms_crit → Critical, >= warn → Warning (PERF-001). Average indexing time per document = index_time / index_total is rated the same way with index_latency_ms_crit / warn (PERF-002). These are cumulative averages, not p99. Partially mounted (frozen) indices are not rated for search latency: they read from the snapshot repository on cache misses, so slower searches are expected there (see FRZ-001).

### IDX-006: Index/search failure counters are non-zero

| Item | Details |
| --- | --- |
| Function | `shards.r_index_failures` |
| Evidence basis | Reported fact |
| Possible severities | Warning, Info |
| Thresholds | `query_failure_pct_warn` = 1 ([Tool] Query failures / queries (%) of a user index that counts as a problem (IDX-006))<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (indices_stats.json) |
| Source files | indices_stats.json |
| References | [8.19 · indices stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/indices-stats.html)<br>[9.x · Get index statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-indices-stats) |

**Decision logic**

Indices with indexing.index_failed or search.query_failure > 0.

index_failed counts operations that failed in the engine on the primary (IndexShard / InternalIndexingStats in the source):
version conflicts and engine errors. Document parsing and mapping errors are returned before the engine runs and are not counted
here. From 8.18 the stats report index_failed_due_to_version_conflict separately; version conflicts are expected with
op_type=create retries (Elastic Agent, Fleet). The ratio uses the primaries' index_total, because index_failed is counted on the
primary only while the total index_total includes replica operations.
query_failure counts any exception in the query phase, cancelled searches included, so a handful is normal.
Before 8.18 conflicts cannot be told apart, so index_failed alone is not rated there (shown with a note).
Warning when a user index has failures other than version conflicts, or query failures of at least query_failure_pct_warn
percent of its queries (and at least 10); otherwise Info. Rows are sorted so those come first.

### MAP-001, MAP-002: Indices with a raised mapping field limit

| Item | Details |
| --- | --- |
| Function | `shards.r_mapping_limits` |
| Findings | MAP-001 Indices with a raised mapping field limit / MAP-002 Total fields in the cluster |
| Evidence basis | Tool threshold |
| Possible severities | Warning, Info |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (settings.json) |
| Source files | cluster_stats.json / settings.json |
| References | [8.19 · mapping settings limit](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/mapping-settings-limit.html)<br>[8.19 · mapping](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/mapping.html)<br>[9.x · Mapping limit settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit)<br>[9.x · Preventing mapping explosion](https://www.elastic.co/docs/manage-data/data-store/mapping) |

**Decision logic**

User index with mapping.total_fields.limit > 1000 (the default) → Warning (MAP-001), or Info if every such index has
ignore_dynamic_beyond_limit=true (when not set, the default: true for logsdb indices on recent index versions) or belongs to a
data stream of an Elastic integration package (_meta package or managed_by fleet), where the limit is product-set. Searchable
snapshot mounts are skipped (read-only). Total field count in cluster_stats > 100,000 → Info (MAP-002).

### IDX-007: Heavily indexed indices with refresh_interval explicitly set to 1s or less

| Item | Details |
| --- | --- |
| Function | `shards.r_refresh_interval` |
| Evidence basis | Official |
| Possible severities | Info |
| Thresholds | `heavy_index_docs` = 10,000,000 ([Tool] Threshold for a heavily indexed index)<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (settings.json) and (indices_stats.json) |
| Source files | settings.json / indices_stats.json |
| References | [8.19 · index modules](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/index-modules.html)<br>[9.x · General index settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) |

**Decision logic**

Refresh interval.

Indices without an explicit refresh_interval use the search idle behavior.
A shard with no search for index.search.idle.after (default 30s) skips the periodic refresh,
so 'not set' does not mean 'refresh every second'. Therefore only indices that explicitly set 1s or less are rated.

### IDX-008, IDX-011: Write block on a write target or left by flood stage

| Item | Details |
| --- | --- |
| Function | `shards.r_read_only_blocks` |
| Findings | IDX-008 Write block on a write target or left by flood stage / IDX-011 Write block on an index that is not a write target (confirm intent) |
| Evidence basis | Reported fact |
| Possible severities | Critical, Info, OK |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (settings.json) |
| Source files | settings.json / alias.json / settings.json / commercial/data_stream.json / alias.json |
| References | [8.19 · index modules blocks](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/index-modules-blocks.html)<br>[9.x · Index blocks](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-block) |

**Decision logic**

Separates write blocks on indices into 'expected blocks' and 'problem blocks'.

Expected (not rated, count shown as Info): searchable snapshot mounted indices and indices that have finished rollover
(old backing indices of a data stream, alias members that are not the write target, indexing_complete=true).
It is normal for the ILM readonly, shrink, forcemerge and searchable_snapshot phases to put a write block on an index after rollover.
Problem (Critical, IDX-008): index.blocks.read_only_allow_delete=true (usually left over from flood stage, applies to all indices),
or a write/read_only block on a current write target (data stream write index, failure store write index, alias write index or
legacy rollover alias).
Needs checking (Info, IDX-011): a write/read_only block on any other index that is not rolled over: a standalone index, a member
of an alias without a write index, or the only member of an alias with no is_write_index flag (often a read alias); it may be
intentional archiving.

### IDX-009: Indices that require a data tier that does not exist

| Item | Details |
| --- | --- |
| Function | `shards.r_tier_preference` |
| Evidence basis | Reported fact |
| Possible severities | Critical |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (settings.json) and (nodes.json) |
| Source files | settings.json / nodes.json |
| References | [8.19 · data tiers](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/data-tiers.html)<br>[9.x · Elasticsearch data tiers: hot, warm, cold, and frozen storage explained](https://www.elastic.co/docs/manage-data/lifecycle/data-tiers) |

**Decision logic**

Whether the data tier an index requires actually exists on the nodes. The generic data role counts as every tier,
frozen included (DataTier in the Elasticsearch source).

### SHD-005: Index/shard scale summary

| Item | Details |
| --- | --- |
| Function | `shards.r_index_count` |
| Evidence basis | Tool threshold |
| Possible severities | Warning, Info |
| Required input | (cluster_stats.json) |
| Source files | cluster_stats.json |
| References | [8.19 · size your shards](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/size-your-shards.html)<br>[9.x · Size your Elasticsearch shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards) |

**Decision logic**

Average size per shard (store / shards) < 200MB, shards >= 300, and total store > 50GB → Warning. Otherwise only a size summary is shown as Info.

Partially mounted (frozen) shards report a store size of 0, so they are taken out of the shard count for the average.

### SHD-016: Write-target shards concentrated on some nodes

| Item | Details |
| --- | --- |
| Function | `shards.r_write_hotspot` |
| Evidence basis | Tool threshold |
| Possible severities | Warning |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table)<br>`write_shard_skew_min` = 3 ([Tool] Minimum difference in write-target shards before it is reported)<br>`write_shard_skew_warn` = 0.5 ([Tool] (max - min) / average of write-target shards per node in a tier) |
| Source files | indices.json / commercial/data_stream.json / alias.json / indices_stats.json |
| References | [8.19 · cat shards](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cat-shards.html)<br>[9.x · Get shard information](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-cat-shards) |

**Decision logic**

Write-target shards per node within a tier (SHD-016).

Write targets are data stream write indices, alias write indices and indices indexing at collection time, limited to those with
indexing.index_total > 0 (a low-volume stream can keep an idle write index for months); replicas count because they index too. Per tier (frozen skipped, tiers with fewer than 2 nodes skipped):
(max - min) / average >= write_shard_skew_warn and max - min >= write_shard_skew_min → Warning. SHD-006 compares all shards;
this one compares only shards that take writes, which is where indexing load lands.

### IDX-014: Indexing throttled

| Item | Details |
| --- | --- |
| Function | `shards.r_indexing_throttle` |
| Evidence basis | Reported fact |
| Possible severities | Warning, Info |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Source files | indices_stats.json |
| References | [8.19 · indices stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/indices-stats.html)<br>[8.19 · index modules merge](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/index-modules-merge.html)<br>[9.x · Get index statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-indices-stats)<br>[9.x · Merge settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/merge) |

**Decision logic**

Indexing throttled (IDX-014).

Official: once merging is fully unthrottled and still behind, indexing for the shard is throttled until merges catch up. The indexing
memory controller also throttles the busiest shards when indexing buffers exceed 1.5 x indices.memory.index_buffer_size (source).
indices_stats indexing.is_throttled = true at collection time → Warning. Only cumulative indexing.throttle_time > 0 → Info.

### IDX-015: Uncommitted translog above the flush threshold

| Item | Details |
| --- | --- |
| Function | `shards.r_translog_uncommitted` |
| Evidence basis | Official |
| Possible severities | Warning |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table)<br>`translog_flush_threshold_default` = 10gb ([Official] index.translog.flush_threshold_size default (8.8+))<br>`translog_flush_threshold_legacy` = 512mb ([Official] Default before 8.8) |
| Source files | indices_stats.json / settings.json |
| References | [8.19 · index modules translog](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/index-modules-translog.html)<br>[9.x · Translog settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/translog) |

**Decision logic**

Uncommitted translog per shard copy against index.translog.flush_threshold_size (IDX-015).

Official: a flush runs once the uncommitted translog reaches flush_threshold_size (default 10GB), and uncommitted
operations are replayed on recovery (the default was 512MB before 8.8). From 8.8 ES also caps the threshold at 1% of the disk
(at least 10MB, IndexSettings.getFlushThresholdSize); the smallest disk among the nodes holding the index is used. Average
uncommitted size per assigned shard copy (index total / copies) at or above the effective threshold → Warning: flushes are not
keeping up, and recovery of those shards will replay that much.

## Oversharding and small shards

### OVS-001: Oversharding per index

| Item | Details |
| --- | --- |
| Function | `sharding.r_index_oversharding` |
| Evidence basis | Official |
| Possible severities | Warning, Info |
| Thresholds | `oversharding_excess_ratio_warn` = 0.1 ([Tool] Share of all shards)<br>`oversharding_excess_warn` = 20 ([Tool] Total number of shards that could be removed)<br>`oversharding_floor_shard_gb` = 10 ([Official] Recommended lower bound per shard, 10GB)<br>`oversharding_target_shard_gb` = 50 ([Official] Recommended upper bound per shard, 50GB (used for the recommended primary count))<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (indices_stats.json) and (indices.json or shards.json or cat_shards.txt) |
| Source files | indices_stats.json / indices.json / settings.json / indices_stats.json / settings.json |
| References | [8.19 · size your shards](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/size-your-shards.html)<br>[9.x · Size your Elasticsearch shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards) |

**Decision logic**

Oversharding per index.

Scope: user indices with primary >= 2 that are not a data stream write index or a searchable snapshot.
Fully mounted (cold) indices have an accurate size but cannot be shrunk, so only the number of oversharded ones is counted, with guidance on fixing the cause.
Rating: average size per primary shard < oversharding_floor_shard_gb (official lower bound 10GB) means oversharded.
Empty indices are left to SHD-011.
Recommended primary count = the smallest factor of the current count (shrink can only go to a factor) that keeps each shard at or
under oversharding_target_shard_gb (official upper bound 50GB). Excess shards = (current - recommended) × (1 + replica).
Excess shard total >= oversharding_excess_warn or share of all shards >= oversharding_excess_ratio_warn → Warning;
any other indices in scope → Info.

### OVS-002: Data streams with small backing shards

| Item | Details |
| --- | --- |
| Function | `sharding.r_datastream_small_rollover` |
| Evidence basis | Tool threshold |
| Possible severities | Warning, Info |
| Thresholds | `ds_min_backing_indices` = 5 ([Tool] Minimum backing index count for the data stream rating)<br>`ds_small_backing_shard_gb` = 1 ([Tool] Median backing shard size threshold)<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (data_stream.json) and (indices_stats.json) |
| Source files | commercial/data_stream.json / indices_stats.json |
| References | [8.19 · size your shards](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/size-your-shards.html)<br>[9.x · Size your Elasticsearch shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards) |

**Decision logic**

Skip the write index, partial mounts and internal streams. At least ds_min_backing_indices measured backing indices with median primary size below ds_small_backing_shard_gb give Info. ILM max_age without a size or document maximum gives Warning. Use next_generation_managed_by to identify data stream lifecycle. The actual trigger cannot be inferred from shard size.

### OVS-003: User shard size distribution

| Item | Details |
| --- | --- |
| Function | `sharding.r_shard_size_distribution` |
| Evidence basis | Tool threshold |
| Possible severities | Warning, Info |
| Thresholds | `oversharding_min_data_gb` = 100 ([Tool] Small clusters are not rated on distribution)<br>`oversharding_min_shards` = 20 ([Tool] Minimum sample size for the distribution rating)<br>`oversharding_small_share_warn` = 0.8 ([Tool] Share of shards under 10GB) |
| Required input | (indices.json or shards.json or cat_shards.txt) |
| Source files | indices.json |
| References | [8.19 · size your shards](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/size-your-shards.html)<br>[8.19 · index modules](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/index-modules.html)<br>[9.x · Size your Elasticsearch shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards)<br>[9.x · General index settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) |

**Decision logic**

Reports the size distribution of user index primary shards (<1GB / 1-10GB / 10-50GB / 50GB+) as plain facts.

If user primaries with data (at least 1 document; partially mounted indices, whose size is the cache size, and write indices
excluded; fully mounted searchable snapshots count) number oversharding_min_shards or more,
the share under 10GB is >= oversharding_small_share_warn, and the total user data is at least oversharding_min_data_gb,
it is a Warning for a 'cluster-wide oversharding trend'. If the conditions are not met, only the distribution is shown as Info. Exclude lookup mode from this size distribution.

## Official guidance baselines (settings, shards, performance, disk, vectors)

### GEN-001: Indices with a raised max_result_window

| Item | Details |
| --- | --- |
| Function | `guidance.r_large_result_sets` |
| Evidence basis | Official |
| Possible severities | Warning |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (settings.json) |
| Source files | settings.json |
| References | [8.19 · index modules](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/index-modules.html)<br>[8.19 · paginate search results](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/paginate-search-results.html)<br>[9.x · General index settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules)<br>[9.x · Paginate search results](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/paginate-search-results) |

**Decision logic**

Whether max_result_window has been raised (user indices).

### GEN-002, GEN-003: http.max_content_length raised

| Item | Details |
| --- | --- |
| Function | `guidance.r_large_documents` |
| Findings | GEN-002 http.max_content_length raised / GEN-003 Indices with a large average document size |
| Evidence basis | Official / Tool threshold |
| Possible severities | Warning, Info |
| Thresholds | `avg_doc_bytes_warn` = 1MiB ([Tool] Average document size of 1MB)<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (nodes.json) and (indices_stats.json) |
| Source files | indices_stats.json / nodes.json |
| References | [8.19 · modules network](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/modules-network.html)<br>[8.19 · general recommendations](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/general-recommendations.html)<br>[9.x · Networking settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/networking-settings)<br>[9.x · Production guidance](https://www.elastic.co/docs/deploy-manage/production-guidance) |

**Decision logic**

Whether http.max_content_length has been raised, and the average document size.

### CFG-001: cluster.name is the default

| Item | Details |
| --- | --- |
| Function | `guidance.r_cluster_name` |
| Evidence basis | Official |
| Possible severities | Warning |
| Required input | (cluster_health.json) |
| Source files | cluster_health.json |
| References | [8.19 · important settings](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/important-settings.html)<br>[9.x · Important Elasticsearch settings](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/important-settings-configuration) |

**Decision logic**

Warning if cluster.name is the default 'elasticsearch'. Info if ECH/ECE/ECK is detected.

### CFG-002, CFG-003: data/logs paths are inside the ES install directory (archive install)

| Item | Details |
| --- | --- |
| Function | `guidance.r_path_settings` |
| Findings | CFG-002 data/logs paths are inside the ES install directory (archive install) / CFG-003 Multiple path.data paths in use |
| Evidence basis | Official |
| Possible severities | Warning |
| Required input | (nodes.json) |
| Source files | nodes.json |
| References | [8.19 · important settings](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/important-settings.html)<br>[9.x · Important Elasticsearch settings](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/important-settings-configuration) |

**Decision logic**

Location of path.data/path.logs.

The concern in the official docs is archive (tar.gz/zip) installs, where an upgrade replaces $ES_HOME
and deletes the data with it. rpm/deb already default to external paths (/var/lib, /var/log), and docker
mounts a volume, so neither is affected. The install type is determined from build_type. An unset path.data means
$ES_HOME/data, and zip (Windows) paths are compared without regard to separators or case.

### CFG-004, CFG-005, CFG-006: discovery.seed_hosts is not set

| Item | Details |
| --- | --- |
| Function | `guidance.r_discovery` |
| Findings | CFG-004 discovery.seed_hosts is not set / CFG-005 cluster.initial_master_nodes is still set / CFG-006 Nodes running in development mode |
| Evidence basis | Official |
| Possible severities | Warning |
| Required input | (nodes.json) |
| Source files | nodes.json / nodes.json (transport_address) |
| References | [8.19 · important settings](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/important-settings.html)<br>[8.19 · bootstrap checks](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/bootstrap-checks.html)<br>[9.x · Important Elasticsearch settings](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/important-settings-configuration)<br>[9.x · Bootstrap checks](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/bootstrap-checks) |

**Decision logic**

Multi-node cluster without discovery.seed_hosts / seed_providers (or the 7.x discovery.zen names) → Warning (CFG-004; nodes
without settings in nodes.json are skipped). cluster.initial_master_nodes still set → Warning (CFG-005). Node in development
mode (context.dev_mode: transport bound only to loopback, or discovery.type=single-node, unless -Des.enforce.bootstrap.checks=true)
→ Warning (CFG-006). On orchestrator deployments all of these drop to Info.

### CFG-007, CFG-008, CFG-009: No OOM heap dump setting

| Item | Details |
| --- | --- |
| Function | `guidance.r_jvm_diag_settings` |
| Findings | CFG-007 No OOM heap dump setting / CFG-008 GC log file output is disabled / CFG-009 JVM fatal error log path is not set |
| Evidence basis | Official |
| Possible severities | Warning, Info |
| Required input | (nodes.json) |
| Source files | nodes.json (jvm.input_arguments) |
| References | [8.19 · important settings](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/important-settings.html)<br>[9.x · Important Elasticsearch settings](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/important-settings-configuration) |

**Decision logic**

Based on jvm.input_arguments. No HeapDumpOnOutOfMemoryError → Warning (CFG-007). No gc file logging option after the last -Xlog:disable → Warning (CFG-008). No ErrorFile → Info (CFG-009). On orchestrator deployments these drop to Info.

### SHD-007, SHD-008, SHD-013: Shard document count close to the Lucene limit

| Item | Details |
| --- | --- |
| Function | `guidance.r_docs_per_shard` |
| Findings | SHD-007 Shard document count close to the Lucene limit / SHD-008 Documents per shard above the recommended value / SHD-013 Shards that rolled over late |
| Evidence basis | Official / Tool threshold |
| Possible severities | Critical, Warning, Info |
| Thresholds | `docs_per_shard_crit` = 1,500,000,000 ([Tool] Alert when approaching the Lucene limit (2,147,483,519))<br>`docs_per_shard_warn` = 200,000,000 ([Official] Fewer than 200 million documents per shard recommended)<br>`docs_rollover_overshoot_pct` = 5 ([Tool] Allowed overshoot of a rolled-over shard past 200M docs (ILM checks every poll_interval))<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (indices.json or shards.json or cat_shards.txt) and (indices_stats.json) |
| Source files | indices.json / indices.json / commercial/ilm_explain.json |
| References | [8.19 · size your shards](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/size-your-shards.html)<br>[8.19 · ilm rollover](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/ilm-rollover.html)<br>[8.19 · ilm settings](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/ilm-settings.html)<br>[9.x · Size your Elasticsearch shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards)<br>[9.x · Rollover (ILM): max_primary_shard_docs](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-rollover)<br>[9.x · ILM settings: indices.lifecycle.poll_interval](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/index-lifecycle-management-settings) |

**Decision logic**

Document count per shard. Rated on per-shard values (cat shards), not the index average.

The Lucene limit (2,147,483,519) applies to maxDoc, which includes deleted documents. cat shards has no deleted count,
so the index deleted count divided by the number of primaries is added (shown as an estimate).
Rollover always runs once a shard reaches 200M documents, and ILM checks the condition every poll_interval (10m by default),
so a rolled-over index normally ends a little above 200M. Rolled-over indices are reported only when they exceed 200M by more
than docs_rollover_overshoot_pct (SHD-013, rollover ran late): Warning when the latest finished generation of a data stream (or an
index outside data streams) ended late, Info when only older generations did. Searchable snapshot mounts of data stream backing
indices (in a data stream, or named .ds- after the mount prefix) take no writes and are rated the same way; other mounts never
rolled over and keep SHD-008.
The write index and indices without rollover keep SHD-008. The implicit 200M rollover exists from 8.8 (ILM source), so before 8.8
rolled-over indices also keep SHD-008.

### SHD-014, SHD-015: logsdb shards above the tool's recommended range

| Item | Details |
| --- | --- |
| Function | `guidance.r_logsdb_shard_size` |
| Findings | SHD-014 logsdb shards above the tool's recommended range / SHD-015 logsdb indices rolled over below the official shard size range |
| Evidence basis | Tool threshold |
| Possible severities | Info |
| Thresholds | `ds_min_backing_indices` = 5 ([Tool] Minimum backing index count for the data stream rating)<br>`ilm_implicit_max_shard_docs` = 200,000,000 ([Official] Rollover always runs at 200M docs per shard; higher values have no effect)<br>`logsdb_rows_max` = 100 ([Tool] Maximum indices listed in the logsdb shard size table)<br>`logsdb_shard_gb_high` = 30 ([Tool] Upper end of the logsdb shard range (official upper bound is 50GB))<br>`logsdb_shard_gb_low` = 10 ([Official] Lower end of the 10-50GB shard range)<br>`shard_size_gb_warn` = 50 ([Official] Shards of 10-50GB) |
| Required input | (indices.json or shards.json or cat_shards.txt) and (settings.json or data_stream.json) |
| Source files | indices.json / settings.json / commercial/data_stream.json / indices.json / settings.json / commercial/data_stream.json / commercial/ilm_policies.json |
| References | [8.19 · size your shards](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/size-your-shards.html)<br>[8.19 · ilm rollover](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/ilm-rollover.html)<br>[8.19 · data streams](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/data-streams.html)<br>[8.19 · index modules index sorting](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/index-modules-index-sorting.html)<br>[8.19 · indices forcemerge](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/indices-forcemerge.html)<br>[9.x · Size your Elasticsearch shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards)<br>[9.x · Rollover (ILM): max_primary_shard_docs](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-rollover)<br>[9.x · Configure a logs data stream](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-configure)<br>[9.x · Index sorting settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/sorting)<br>[9.x · Force merge API](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-indices-forcemerge) |

**Decision logic**

Primary shard size of logsdb indices against the 10-30GB range (tool judgment, Info).

Basis: rollover always runs at 200M documents per shard (official), and the official docs note that space-efficient data
reaches 200M documents before 50GB. logsdb sorts by host.name and @timestamp by default (official), and index sorting
costs time at flush and merge (official). force merge to one segment needs up to 3x the shard size in free space (official),
and large shards take longer to recover (official). The 30GB upper end is not an official number: it follows an Elastic
internal discussion that 10-30GB suits logsdb and TSDB. The official 10-50GB range and SHD-003 (50GB and above) still apply.

Partially mounted (frozen) indices are skipped because their size is the cache size. Per index, the largest primary
shard is rated. logsdb_shard_gb_high <= largest primary < shard_size_gb_warn → SHD-014 (Info, listed per index), except
searchable snapshot mounts (they cannot change) and indices whose current policy already caps max_primary_shard_size at
logsdb_shard_gb_high or below. Indices ended by a max_primary_shard_size of at least logsdb_shard_gb_low are not small.
SHD-015 (Info) is rated per data stream: a data stream with ds_min_backing_indices or more finished backing indices
(rolled over or mounted) whose largest primary is below logsdb_shard_gb_low with 1 to 200M documents. Those indices were
ended by max_age or a small size condition, not by the document limit. Empty indices are left to SHD-011.
The rollover condition shown is an estimate (the most common one per data stream for SHD-015).

### IDX-013: logs-*-* data streams not in logsdb mode

| Item | Details |
| --- | --- |
| Function | `guidance.r_logsdb_adoption` |
| Evidence basis | Official |
| Possible severities | Info |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (data_stream.json) |
| Source files | commercial/data_stream.json / settings.json |
| References | [8.19 · logs data stream](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/logs-data-stream.html)<br>[8.19 · data streams](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/data-streams.html)<br>[9.x · Logs data streams](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream)<br>[9.x · Configure a logs data stream](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-configure) |

**Decision logic**

Elasticsearch 9.0+ and logs-*-* data streams whose write index is not in logsdb mode → Info (IDX-013).

Official: from 9.0, logsdb is set automatically on new logs-*-* data streams. Data streams that existed before an
upgrade from 8.x, including integration and APM streams, are not switched. Data streams set to time_series, or to the
columnar or logsdb_columnar modes added in 9.5, are skipped, and so are bundles without settings.json and data_stream.json index_mode, where the mode cannot be determined.
The switch is cluster.logsdb.enabled: it defaults to false when logs data existed before 9.0 (logsdb.prior_logs_usage),
and while it is false even new logs-*-* indices stay standard. Its value is shown when the bundle reports it. vectordb_columnar is excluded as well.

### SHD-009: Too many indices for the master node heap

| Item | Details |
| --- | --- |
| Function | `guidance.r_master_heap_per_index` |
| Evidence basis | Official |
| Possible severities | Critical, Warning |
| Thresholds | `indices_per_gb_master_heap` = 3,000 ([Official] 3000 indices per 1GB of master heap) |
| Required input | (nodes.json) and (cluster_stats.json) |
| Source files | cluster_stats.json / nodes.json |
| References | [8.19 · size your shards](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/size-your-shards.html)<br>[9.x · Size your Elasticsearch shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards) |

**Decision logic**

Based on 3000 indices per 1GB of heap on master-eligible nodes. Voting-only nodes are left out: they never act as the elected
master and the docs say they may need less heap. Over 80% of the capacity → Warning, over 100% → Critical.

### SHD-010: Mapping metadata takes too much of the heap

| Item | Details |
| --- | --- |
| Function | `guidance.r_mapping_heap_overhead` |
| Evidence basis | Tool threshold |
| Possible severities | Warning, Info, OK |
| Thresholds | `heap_baseline_bytes` = 512MiB ([Official] Extra 0.5GB margin in the field mapper estimate)<br>`mapping_heap_pct_warn` = 50 ([Tool] Estimated mapping overhead / heap) |
| Required input | (nodes_stats.json) and (cluster_stats.json) |
| Source files | cluster_stats.json / nodes_stats.json |
| References | [8.19 · size your shards](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/size-your-shards.html)<br>[9.x · Size your Elasticsearch shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards) |

**Decision logic**

Estimated heap needed per data node = cluster state mapping size (deduplicated) + node field overhead + 0.5GB (official formula).

The official check is that the estimate fits in the heap: estimate >= heap_max → Warning. Estimate / heap_max >= mapping_heap_pct_warn
(tool threshold) → Info, below → OK. Dedicated master and ML nodes are not part of the calculation.

### SHD-011: Many empty indices

| Item | Details |
| --- | --- |
| Function | `guidance.r_empty_indices` |
| Evidence basis | Tool threshold |
| Possible severities | Warning |
| Thresholds | `empty_index_count_warn` = 5 ([Tool])<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (indices_stats.json) |
| Source files | indices_stats.json |
| References | [8.19 · size your shards](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/size-your-shards.html)<br>[8.19 · index modules](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/index-modules.html)<br>[9.x · Size your Elasticsearch shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards)<br>[9.x · General index settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) |

**Decision logic**

Number of user indices with docs.count=0 >= empty_index_count_warn → Warning.

Current write targets (data stream write index, alias write index) are excluded, because they may be empty right after a rollover.
Searchable snapshot mounts are excluded too: they take no writes and are removed by ILM. Exclude lookup mode. Do not infer deletion eligibility from a zero count.

### SHD-012: total_shards_per_node not set on heavily indexed indices

| Item | Details |
| --- | --- |
| Function | `guidance.r_total_shards_per_node` |
| Evidence basis | Tool threshold |
| Possible severities | Info |
| Thresholds | `heavy_index_docs` = 10,000,000 ([Tool] Threshold for a heavily indexed index)<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (settings.json) and (indices_stats.json) |
| Source files | settings.json / indices_stats.json |
| References | [8.19 · allocation total shards](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/allocation-total-shards.html)<br>[8.19 · size your shards](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/size-your-shards.html)<br>[9.x · Total shards per node](https://www.elastic.co/docs/reference/elasticsearch/index-settings/total-shards-per-node)<br>[9.x · Size your shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards) |

**Decision logic**

Whether index.routing.allocation.total_shards_per_node is set to prevent hot spots (heavily indexed indices).

Rolled-over and searchable snapshot indices take no writes, so the setting does nothing there (for data streams it belongs in the
index template). An index with one primary is skipped: two copies of the same shard never share a node
(SameShardAllocationDecider), so the limit cannot spread it further. index_total is cumulative, so an index is listed only when it
takes writes now: recent_write_load above 1e-6 (9.1+ stats), or else a write target or indexing at collection time. The indexed
document count is taken from the primaries (the total includes replica operations).

### PERF-004: Indexing buffer per actively written shard is too small

| Item | Details |
| --- | --- |
| Function | `guidance.r_index_buffer` |
| Evidence basis | Tool threshold |
| Possible severities | Info |
| Thresholds | `index_buffer_per_shard_warn` = 32MiB ([Tool] Per write-target shard (official upper bound is 512MB)) |
| Required input | (nodes.json) and (indices.json or shards.json or cat_shards.txt) |
| Source files | nodes.json / commercial/data_stream.json / indices.json |
| References | [8.19 · indexing buffer](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/indexing-buffer.html)<br>[8.19 · tune for indexing speed](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/tune-for-indexing-speed.html)<br>[9.x · Indexing buffer settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/indexing-buffer-settings)<br>[9.x · Tune for indexing speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed) |

**Decision logic**

Indexing buffer per shard.

indices.memory.index_buffer_size (default 10% of heap) is shared by the 'recently written (active)' shards.
A shard with no writes for 5 minutes or more (indices.memory.shard_inactive_time, from the source) becomes inactive and gives its buffer back. The bundle cannot show directly which shards are active,
so only shards with real write activity are counted: where the stats report recent_write_load (9.1+, decays with a 5 minute
half-life), a shard copy that uses at least 1% of a write thread; on older versions, indices indexing at collection time.
The buffer is not split evenly: IndexingMemoryController asks the largest shards to refresh only when the total goes over the
budget, so this is a sizing hint (Info).
ES writes the two buffer fields of nodes info the other way round (total_indexing_buffer holds the bytes and
total_indexing_buffer_in_bytes the readable value), so the numeric one is used.

### PERF-005: Too many open search contexts

| Item | Details |
| --- | --- |
| Function | `guidance.r_open_contexts` |
| Evidence basis | Tool threshold |
| Possible severities | Warning |
| Thresholds | `open_contexts_warn` = 100 ([Tool]) |
| Required input | (nodes_stats.json) |
| Source files | nodes_stats.json |
| References | [8.19 · cluster nodes stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-nodes-stats.html)<br>[8.19 · tune for search speed](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/tune-for-search-speed.html)<br>[9.x · Get node statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-nodes-stats)<br>[9.x · Tune for search speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/search-speed) |

**Decision logic**

Node search.open_contexts >= open_contexts_warn → Warning.

### PERF-006: Default search timeout is not set

| Item | Details |
| --- | --- |
| Function | `guidance.r_search_timeout` |
| Evidence basis | Official |
| Possible severities | Info |
| Required input | (cluster_settings.json) |
| Source files | cluster_settings.json |
| References | [8.19 · search settings](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/search-settings.html)<br>[8.19 · tune for search speed](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/tune-for-search-speed.html)<br>[9.x · Search settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/search-settings)<br>[9.x · Tune for search speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/search-speed) |

**Decision logic**

Info if search.default_search_timeout is not set or is -1 (unlimited; 0 is an immediate timeout, not unlimited). Skipped when the bundle has no cluster settings.

### PERF-007: Indices with few replicas for their search load

| Item | Details |
| --- | --- |
| Function | `guidance.r_replica_throughput` |
| Evidence basis | Official |
| Possible severities | Info |
| Thresholds | `search_heavy_query_total` = 100,000 ([Tool] Threshold for a search-heavy index)<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (settings.json) and (indices_stats.json) and (indices.json or shards.json or cat_shards.txt) |
| Source files | settings.json / indices_stats.json |
| References | [8.19 · indices stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/indices-stats.html)<br>[8.19 · tune for search speed](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/tune-for-search-speed.html)<br>[9.x · Get index statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-indices-stats)<br>[9.x · Tune for search speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/search-speed) |

**Decision logic**

Formula recommended in the search-speed guide: replicas = max(max_failures, ceil(num_nodes/num_primaries) - 1).

num_nodes is the number of data nodes in the tier that holds the index (the tier of its primary shards), not every data node.
Searchable snapshot mounts are skipped (0 replicas by design).

### PERF-008: Indices using index.store.preload

| Item | Details |
| --- | --- |
| Function | `guidance.r_store_preload` |
| Evidence basis | Tool threshold |
| Possible severities | Warning, Info |
| Thresholds | `preload_index_count_warn` = 5 ([Tool])<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (settings.json) |
| Source files | settings.json |
| References | [8.19 · index modules store](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/index-modules-store.html)<br>[8.19 · tune for search speed](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/tune-for-search-speed.html)<br>[8.19 · knn search](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/knn-search.html)<br>[9.x · Index store settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/store)<br>[9.x · Tune for search speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/search-speed)<br>[9.x · Tune approximate kNN search](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/approximate-knn-search) |

**Decision logic**

Info if any index has index.store.preload set; Warning if the count is > preload_index_count_warn.

vectordb_document and vectordb_columnar indices get index.store.preload for their vector files automatically, so that exact value is not listed.

### PERF-009: Data path on a network filesystem

| Item | Details |
| --- | --- |
| Function | `guidance.r_remote_storage` |
| Evidence basis | Official |
| Possible severities | Warning |
| Required input | (nodes_stats.json) |
| Source files | nodes_stats.json |
| References | [8.19 · index modules store](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/index-modules-store.html)<br>[8.19 · tune for indexing speed](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/tune-for-indexing-speed.html)<br>[8.19 · tune for search speed](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/tune-for-search-speed.html)<br>[9.x · Index store settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/store)<br>[9.x · Tune for indexing speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed)<br>[9.x · Tune for search speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/search-speed) |

**Decision logic**

Warning if nodes_stats fs.data[].type is a network filesystem (util.NET_FS: nfs / cifs / smb / fuse / glusterfs / ceph / lustre /
gpfs / beegfs / 9p; local FUSE types such as fuseblk are not counted).

### DISK-006: Default codec on large indices

| Item | Details |
| --- | --- |
| Function | `guidance.r_codec` |
| Evidence basis | Tool threshold |
| Possible severities | Info |
| Thresholds | `codec_check_min_bytes` = 50GiB ([Tool])<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (settings.json) and (indices_stats.json) |
| Source files | settings.json / indices_stats.json |
| References | [8.19 · index modules](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/index-modules.html)<br>[8.19 · tune for disk usage](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/tune-for-disk-usage.html)<br>[9.x · General index settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules)<br>[9.x · Tune for disk usage](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/disk-usage) |

**Decision logic**

User indices with primary store >= codec_check_min_bytes and index.codec left at default (not set) → Info.

Index modes whose default codec is best_compression are excluded: logsdb, and the columnar and logsdb_columnar modes added in 9.5
(official logsdb docs, and IndexMode in the Elasticsearch source). standard, time_series and vectordb_document indices default to
the LZ4 codec. Searchable snapshot mounts are skipped (their settings come from the snapshot and cannot change), and so are
indices without a stored _source (synthetic or time_series, where the codec mostly affects little stored data). vectordb_columnar also defaults to best_compression.

### DISK-007: Indices with _source disabled

| Item | Details |
| --- | --- |
| Function | `guidance.r_source_mode` |
| Evidence basis | Official |
| Possible severities | Warning, Info |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (settings.json or mapping.json) |
| Source files | mapping.json / settings.json / settings.json |
| References | [8.19 · mapping source field](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/mapping-source-field.html)<br>[8.19 · tune for disk usage](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/tune-for-disk-usage.html)<br>[9.x · _source field](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-source-field)<br>[9.x · Tune for disk usage](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/disk-usage) |

**Decision logic**

_source disabled → Warning; synthetic _source → Info (DISK-007).

Disabled is found two ways: the mapping parameter "_source": {"enabled": false} in mapping.json (the documented way), and
index.mapping.source.mode=disabled in settings.json. index.mapping.source.mode=synthetic, and columnar_stored (9.5 columnar
modes), are listed as Info: the returned _source is rebuilt, not the original. stored is the default and is not listed.
When the setting is absent the index mode decides (from 8.17, IndexMode.defaultSourceMode in the source): logsdb, time_series and
the 9.5 columnar modes default to synthetic. Without a license that allows synthetic source, ES writes mode: stored into the
index settings, so an absent setting on those modes means synthetic. The older mapping form "_source": {"mode": "synthetic"} is
counted too. System indices are skipped. vectordb_columnar also defaults to synthetic.

### MAP-003: Index templates without dynamic mapping control

| Item | Details |
| --- | --- |
| Function | `guidance.r_dynamic_mapping` |
| Evidence basis | Official |
| Possible severities | Info |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (index_templates.json) |
| Source files | index_templates.json / component_templates.json |
| References | [8.19 · indices get template](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/indices-get-template.html)<br>[8.19 · tune for disk usage](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/tune-for-disk-usage.html)<br>[8.19 · size your shards](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/size-your-shards.html)<br>[9.x · Get index templates](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-indices-get-index-template)<br>[9.x · Tune for disk usage](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/disk-usage)<br>[9.x · Size your shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards) |

**Decision logic**

Checks whether dynamic mapping is controlled, based on the result merged with the components.

Templates that Elasticsearch installs and manages itself (_meta.managed: true without a Fleet package) are skipped: users do not
edit them. Templates whose patterns match no current index or data stream are skipped too, since they shape nothing yet.
A template is listed when dynamic is not set or is true and it has no dynamic_templates.

### VEC-001: Vector data usage

| Item | Details |
| --- | --- |
| Function | `guidance.r_vector_memory` |
| Evidence basis | Tool threshold |
| Possible severities | Warning, Info |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table)<br>`vector_vs_fscache_pct_warn` = 60 ([Tool] Resident vector size / (RAM - heap)) |
| Required input | (indices_stats.json) and (nodes_stats.json) |
| Source files | indices_stats.json / indices_stats.json / nodes_stats.json |
| References | [8.19 · dense vector](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/dense-vector.html)<br>[8.19 · knn search](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/knn-search.html)<br>[9.x · Dense vector field type](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/dense-vector)<br>[9.x · Tune approximate kNN search](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/approximate-knn-search) |

**Decision logic**

Per-index dense_vector off-heap (total, or primaries if total is missing). Required resident size = (veq+veb if present, otherwise vec) + vex;
for DiskBBQ (IVF) indices, cenivf + veq + veb + vex. Sum / Σ(RAM - heap of the data nodes holding shards of those indices) >= vector_vs_fscache_pct_warn → Warning,
below → Info. It is summed over those nodes and does not look at the per-node distribution. When every vector index is a system index the advice says so.

### VEC-002, VEC-003: Non-quantized index for high-dimensional float vectors

| Item | Details |
| --- | --- |
| Function | `guidance.r_vector_quantization` |
| Findings | VEC-002 Non-quantized index for high-dimensional float vectors / VEC-003 Vectors kept in _source |
| Evidence basis | Official |
| Possible severities | Warning, Info |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table)<br>`vector_dim_quantize_warn` = 384 ([Official] Quantization recommended for float vectors of 384 dimensions or more) |
| Required input | (index_templates.json) |
| Source files | index_templates.json / component_templates.json |
| References | [8.19 · dense vector](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/dense-vector.html)<br>[8.19 · knn search](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/knn-search.html)<br>[9.x · Dense vector field type](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/dense-vector)<br>[9.x · Tune approximate kNN search](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/approximate-knn-search) |

**Decision logic**

Whether high-dimension float vectors are quantized (rated after merging components).

From 8.14, a float dense_vector without index_options gets quantized HNSW by default (int8_hnsw; bbq_hnsw for 384 dimensions
or more from 9.1; bbq_disk from 9.4 when the license allows it). float and bfloat16 vectors are rated; byte and bit vectors are
not quantized and are not rated. Withhold this check if the release is uncertain.
So 'not set' is not treated as a problem on 8.14 or later; only an explicit non-quantized type (hnsw/flat) is rated (VEC-002).
Fields with index: false (or no index parameter before 8.11, when dense_vector was not indexed by default) have no HNSW and are
skipped, and VEC-002 is not rated below 8.12 where no quantized type exists.
VEC-003 (Info): from 9.2, index.mapping.exclude_source_vectors is on by default, so only templates that set it to false are listed.
Before 9.2 the setting does not exist; templates whose mappings._source.excludes does not cover the vector fields are listed,
and the text explains the trade-off of excluding them that way. Templates whose _source is disabled or synthetic (logsdb and
time_series included) are skipped: the vectors are not stored in _source there.

### VEC-004: Too many segments in vector indices

| Item | Details |
| --- | --- |
| Function | `guidance.r_vector_segments` |
| Evidence basis | Tool threshold |
| Possible severities | Warning |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table)<br>`vector_segments_per_shard_warn` = 20 ([Tool]) |
| Required input | (indices_stats.json) and (indices.json or shards.json or cat_shards.txt) |
| Source files | indices_stats.json / settings.json |
| References | [8.19 · dense vector](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/dense-vector.html)<br>[8.19 · knn search](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/knn-search.html)<br>[9.x · Dense vector field type](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/dense-vector)<br>[9.x · Tune approximate kNN search](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/approximate-knn-search) |

**Decision logic**

For indices with vector data, primary segments / primary shards >= vector_segments_per_shard_warn → Warning.

The max_merged_segment column shows the effective default when it is not set (100gb for time-based indices), and the advice to
raise it is given only when some listed index is below 10GB.

## Hot spots and balancing

### HOT-005.(sub-items): CPU saturated across the whole %s tier

| Item | Details |
| --- | --- |
| Function | `hotspot.r_tier_saturation` |
| Evidence basis | Tool threshold |
| Possible severities | Warning |
| Thresholds | `load_host_cpu_pct_max` = 50 ([Tool] Container nodes below this CPU percentage are not rated on load average (it is the host's))<br>`load_per_cpu_warn` = 1.0 ([Tool] load15 / CPU cores)<br>`tier_cpu_pct_warn` = 75 ([Tool] CPU% at which a whole tier counts as saturated) |
| Required input | (nodes_stats.json) and (nodes.json) |
| Source files | nodes_stats.json |
| References | [8.19 · cluster nodes stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-nodes-stats.html)<br>[9.x · Get node statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-nodes-stats)<br>[9.x · Troubleshooting hot spotting](https://www.elastic.co/docs/troubleshoot/elasticsearch/hotspotting) |

**Decision logic**

CPU saturation per tier. Warning if every node in a tier has load15/CPU >= load_per_cpu_warn or CPU% >= tier_cpu_pct_warn.
As in OS-001, a container node with low CPU use does not count by load alone (the load can be the host's). Nodes that count by
load alone with CPU below load_host_cpu_pct_max are named in the observed text: the load may be disk wait, not CPU.

This differs from skew between nodes (HOT-001). Even when the load is spread evenly, a tier that is at its limit needs more nodes or less load.
The cgroup CPU throttling (OS-003) and the rejections of the write, write_coordination and search thread pools (TP-001) of that tier are shown as supporting evidence.

### HOT-001: Uneven resource usage within a tier (suspected hot spotting)

| Item | Details |
| --- | --- |
| Function | `hotspot.r_resource_hotspot` |
| Evidence basis | Tool threshold |
| Possible severities | Warning, OK |
| Thresholds | `disk_imbalance_pct_warn` = 15 ([Tool] Disk usage spread between nodes (percentage points))<br>`hotspot_cpu_pct_floor` = 50 ([Tool])<br>`hotspot_cpu_pct_gap` = 40 ([Tool])<br>`hotspot_disk_pct_floor` = 50 ([Tool])<br>`hotspot_heap_pct_floor` = 70 ([Tool] Ignored if the maximum is below this)<br>`hotspot_heap_pct_gap` = 30 ([Tool] Heap spread between nodes (percentage points))<br>`node_compare_min_uptime_hours` = 24 ([Tool] Nodes up for less than this are left out of node-to-node comparisons) |
| Required input | (nodes_stats.json) |
| Source files | nodes_stats.json |
| References | [8.19 · cluster nodes stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-nodes-stats.html)<br>[9.x · Get node statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-nodes-stats)<br>[9.x · Troubleshooting hot spotting](https://www.elastic.co/docs/troubleshoot/elasticsearch/hotspotting) |

**Decision logic**

Checks whether heap, CPU and disk usage are skewed toward a few nodes within the same tier (the official hot spotting indicators).

Tiers with different roles and loads are not compared with each other. Frozen tier disk is excluded because the shared cache pre-allocates it.
Heap is compared as JVM memory pressure (old generation, as in JVM-001): heap_used_percent mostly shows where each node is in its
young GC cycle. The heap percentage is still shown in the table.
For each metric, Warning when max - min within the tier >= gap and the max is >= floor. Values are point-in-time at collection.
Nodes up for less than node_compare_min_uptime_hours are left out of the heap and CPU comparison (cold caches and
fewer active shards right after a restart make them look idle). Disk usage does not reset on restart, so they stay in that one.
The official docs look for skew that persists and for write and search queues backing up; the queues at collection are shown
as well, and one bundle cannot show whether the skew persists.

### HOT-002.(sub-items): Uneven %s workload within a tier

| Item | Details |
| --- | --- |
| Function | `hotspot.r_workload_hotspot` |
| Evidence basis | Tool threshold |
| Possible severities | Warning |
| Thresholds | `node_compare_min_uptime_hours` = 24 ([Tool] Nodes up for less than this are left out of node-to-node comparisons)<br>`workload_skew_min_per_sec` = 10 (Minimum average operations per second per node in a tier before the indexing skew is rated (DIF-009))<br>`workload_skew_ratio_warn` = 1.8 ([Tool] Busiest node / average) |
| Required input | (nodes_stats.json) |
| Source files | nodes_stats.json |
| References | [8.19 · cluster nodes stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-nodes-stats.html)<br>[9.x · Get node statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-nodes-stats)<br>[9.x · Troubleshooting hot spotting](https://www.elastic.co/docs/troubleshoot/elasticsearch/hotspotting) |

**Decision logic**

Skew in indexing/search work per node within the same tier, compared as an hourly rate (cumulative count / uptime).

Busiest node / tier average >= workload_skew_ratio_warn → Warning. Nodes up for less than node_compare_min_uptime_hours
are left out: their counters cover a short window and their caches are cold. Tiers with fewer than 2 remaining nodes,
fewer than 10000 operations in total, or an average below workload_skew_min_per_sec per node are skipped. Values include replica work.

### HOT-003, HOT-004: Shards not converged to desired balance

| Item | Details |
| --- | --- |
| Function | `hotspot.r_desired_balance` |
| Findings | HOT-003 Shards not converged to desired balance / HOT-004 Balance computation not finished |
| Evidence basis | Reported fact |
| Possible severities | Warning, Info |
| Thresholds | `undesired_shards_warn` = 1 ([Tool]) |
| Required input | (allocation.json or cat_allocation.txt) |
| Source files | allocation.json / internal_desired_balance.json / internal_desired_balance.json |
| References | [8.19 · modules cluster](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/modules-cluster.html)<br>[8.19 · size your shards](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/size-your-shards.html)<br>[9.x · Cluster-level shard allocation and routing settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings)<br>[9.x · Troubleshooting an unbalanced cluster](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unbalanced-cluster)<br>[9.x · Size your shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards) |

**Decision logic**

Desired balance not converged. Shards not in their desired location (cat allocation shards.undesired) >= undesired_shards_warn →
Warning when nothing is relocating or initializing (stuck), Info while a rebalance is moving them (HOT-003). A balance computation
still running (internal desired balance stats computation_active=true) → Info (HOT-004).

### REC-001: Recovery in progress: check the recovery bandwidth limit

| Item | Details |
| --- | --- |
| Function | `hotspot.r_recovery_settings` |
| Evidence basis | Tool threshold |
| Possible severities | Info |
| Thresholds | `recovery_rate_low_bytes` = 40MiB ([Official] indices.recovery.max_bytes_per_sec at or below the 40mb default) |
| Required input | (cluster_settings.json) |
| Source files | cluster_settings.json / recovery.json |
| References | [8.19 · recovery](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/recovery.html)<br>[9.x · Index recovery settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/index-recovery-settings) |

**Decision logic**

Recovery bandwidth limit.

The default of indices.recovery.max_bytes_per_sec (40mb) is not a problem by itself, and 0 or less means unlimited.
It is reported as a possible recovery bottleneck only while a recovery or relocation is actually running. When the value is the
default and some dedicated cold or frozen node has a memory-based default above 40mb, the observed text says so.

### TPL-001: Legacy template shadowed by composable template (presumed)

| Item | Details |
| --- | --- |
| Function | `hotspot.r_template_conflict` |
| Evidence basis | Official |
| Possible severities | Warning |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (templates.json) and (index_templates.json) |
| Source files | templates.json / index_templates.json |
| References | [8.19 · indices get template](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/indices-get-template.html)<br>[8.19 · index templates](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/index-templates.html)<br>[9.x · Get index templates](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-indices-get-index-template)<br>[9.x · Templates](https://www.elastic.co/docs/manage-data/data-store/templates) |

**Decision logic**

Whether a legacy (_template) template is hidden by a composable (_index_template) template.

If any composable template matches, the legacy template is not applied (official behavior).
Composable templates that overlap at the same priority are rejected by ES at creation, so they are not checked here.
Pattern overlap is decided by whether the two wildcard patterns can match a common name.

### CLU-021: Indices with node_left delayed allocation disabled

| Item | Details |
| --- | --- |
| Function | `hotspot.r_delayed_allocation` |
| Evidence basis | Official |
| Possible severities | Warning |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (settings.json) |
| Source files | settings.json |
| References | [8.19 · delayed allocation](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/delayed-allocation.html)<br>[9.x · Delaying allocation when a node leaves](https://www.elastic.co/docs/deploy-manage/distributed-architecture/shard-allocation-relocation-recovery/delaying-allocation-when-node-leaves) |

**Decision logic**

The delayed_timeout setting that prevents immediate re-replication when a node restarts.

## Storage cost

### COST-001: Rolled-over indices still on the hot tier

| Item | Details |
| --- | --- |
| Function | `cost.r_hot_rolled_over` |
| Evidence basis | Tool threshold |
| Possible severities | Info |
| Thresholds | `hot_rolled_days_info` = 30 ([Tool] Days since rollover for an index still in the ILM hot phase)<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (ilm_explain.json) and (indices_stats.json) and (indices.json or shards.json or cat_shards.txt) |
| Source files | commercial/ilm_explain.json / commercial/ilm_policies.json / indices_stats.json |
| References | [8.19 · data tiers](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/data-tiers.html)<br>[8.19 · ilm index lifecycle](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/ilm-index-lifecycle.html)<br>[9.x · Elasticsearch data tiers: hot, warm, cold, and frozen storage explained](https://www.elastic.co/docs/manage-data/lifecycle/data-tiers)<br>[9.x · Index lifecycle (phases)](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management/index-lifecycle) |

**Decision logic**

Rolled-over indices still in the ILM hot phase long after rollover (COST-001).

Runs only when the cluster has a warm, cold or frozen tier to move data to. An index is listed when ILM explain shows phase hot,
the index has rolled over and is not a write target, its age since rollover (lifecycle_date) is >= hot_rolled_days_info, and at
least one of its shards is on a hot node. Rows are grouped by ILM policy with the next phase and its min_age, which counts from
rollover. Info only: keeping data on hot can be intended (search speed, short retention).

### COST-002: Extra replicas on indices with no searches

| Item | Details |
| --- | --- |
| Function | `cost.r_idle_replicas` |
| Evidence basis | Tool threshold |
| Possible severities | Info |
| Thresholds | `cost_replicas_min` = 2 ([Tool] Replica count at which an index with no searches is listed)<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (settings.json) and (indices_stats.json) |
| Source files | settings.json / indices_stats.json |
| References | [8.19 · index modules](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/index-modules.html)<br>[8.19 · cluster stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-stats.html)<br>[9.x · General index settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules)<br>[9.x · Clusters, nodes and shards](https://www.elastic.co/docs/deploy-manage/distributed-architecture/clusters-nodes-shards) |

**Decision logic**

Indices with cost_replicas_min or more replicas and no searches (COST-002).

User indices (system indices, searchable snapshot mounts and indices with auto_expand_replicas excluded) with number_of_replicas >= cost_replicas_min, documents,
and indices_stats total.search.query_total of 0. When the data nodes span at least replicas + 1 availability zones, one copy per
zone is a deliberate layout and the index is not listed. The second and later replicas add disk and indexing work without
adding availability against a single node loss. Search counters reset when a shard moves or its node restarts, so 0 means
"no searches since the shards started". Info only.

### COST-003: Disk usage differs a lot between data tiers

| Item | Details |
| --- | --- |
| Function | `cost.r_tier_usage` |
| Evidence basis | Tool threshold |
| Possible severities | Info |
| Thresholds | `tier_gap_pct` = 30 ([Tool] Disk usage gap (percentage points) between hot and a colder tier)<br>`tier_hot_used_pct` = 70 ([Tool] Hot tier disk usage at which colder tiers are compared)<br>`tier_idle_used_pct` = 20 ([Tool] Colder tier disk usage below this is reported as mostly empty) |
| Required input | (nodes_stats.json) |
| Source files | nodes_stats.json |
| References | [8.19 · data tiers](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/data-tiers.html)<br>[8.19 · ilm index lifecycle](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/ilm-index-lifecycle.html)<br>[9.x · Elasticsearch data tiers: hot, warm, cold, and frozen storage explained](https://www.elastic.co/docs/manage-data/lifecycle/data-tiers)<br>[9.x · Index lifecycle (phases)](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management/index-lifecycle) |

**Decision logic**

Disk usage across data tiers (COST-003).

Frozen is shown but not compared, because its shared cache reserves the disk up front. Flags:
(1) the hot tier is at tier_hot_used_pct or more while a warm or cold tier is tier_gap_pct points or more emptier, which
usually means data moves off hot later than the hot disks allow; (2) a warm or cold tier is below tier_idle_used_pct, which
suggests it is larger than the data it holds. Needs at least two non-frozen tiers. Info only.

### COST-004: Days of ingest the landing tier can still hold

| Item | Details |
| --- | --- |
| Function | `cost.r_ingest_headroom` |
| Evidence basis | Tool threshold |
| Possible severities | Warning, Info |
| Thresholds | `disk_projection_days_warn` = 30 ([Tool])<br>`ingest_window_days` = 7 ([Tool] Days of recent indices used to estimate daily ingest volume) |
| Required input | (settings.json) and (indices_stats.json) and (nodes_stats.json) |
| Source files | settings.json / indices_stats.json / nodes_stats.json / commercial/data_stream.json / commercial/ilm_explain.json / commercial/ilm_policies.json |
| References | [8.19 · modules cluster](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/modules-cluster.html)<br>[8.19 · data tiers](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/data-tiers.html)<br>[9.x · Monitoring and retention on ECH and ECE](https://www.elastic.co/docs/deploy-manage/monitor/stack-monitoring/ece-ech-stack-monitoring)<br>[9.x · Cluster-level shard allocation and routing settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings)<br>[9.x · Elasticsearch data tiers: hot, warm, cold, and frozen storage explained](https://www.elastic.co/docs/manage-data/lifecycle/data-tiers) |

**Decision logic**

How many days of ingest the landing tier can still take before the high watermark (COST-004), from one bundle.

Daily ingest = store size (replicas included) of user indices created in the last ingest_window_days, plus the part of older write
indices that falls in the window (size x window / age) and of older indices that rolled over inside the window (the share written
between the window start and the rollover, ilm_explain lifecycle_date), divided by the window (shorter if the cluster is
younger). System indices
are left out. A searchable snapshot mount gets a new creation date
when it is mounted, so it is placed by its data instead: written from the date in its backing index name until its rollover
(ilm_explain lifecycle_date), with the size of the snapshot data (total_data_set_size) times (1 + the replicas of its data
stream's write index); only the part of that span inside the window counts. Failure store indices count under their data stream. Landing tier = tiers holding shards of write targets (frozen excluded); when
one of them is a hot tier, only the hot tiers count, because new data stream indices go to hot by default and a write target
elsewhere is usually a small index whose policy moves it without rollover.
Headroom = sum over those nodes of (bytes allowed at the high watermark - bytes used). Days = headroom / daily ingest.
This assumes nothing is moved or deleted. Days <= disk_projection_days_warn while more than half of the window's data does not drain
yet → Warning; otherwise Info. Data drains when its ILM policy has a phase after hot (rollover max_age plus that phase's min_age) or
its data stream lifecycle has a retention or frozen_after, and that delay is not longer than the age of the oldest data in the
cluster (otherwise nothing has started to leave yet, as on a young cluster with a long retention). Shrink and downsample copies are placed by the
date in their backing index name, like mounts (a downsampled copy is smaller than what was ingested, so it is a lower bound).
Write targets are the explicit ones plus indices that took writes since their shards started. Comparison mode (DIF-008)
measures real growth instead. The table includes each contributor’s share. On ECH, flag an elastic-cloud-logs policy without a delete phase only when confirmed for a contributing monitoring stream.

### COST-005: Storage by data type

| Item | Details |
| --- | --- |
| Function | `cost.r_storage_by_type` |
| Evidence basis | Reported fact |
| Possible severities | Info |
| Required input | (indices_stats.json) |
| Source files | indices_stats.json / commercial/data_stream.json / indices.json |
| References | [8.19 · data tiers](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/data-tiers.html)<br>[8.19 · data streams](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/data-streams.html)<br>[9.x · Elasticsearch data tiers: hot, warm, cold, and frozen storage explained](https://www.elastic.co/docs/manage-data/lifecycle/data-tiers)<br>[9.x · Data stream naming scheme](https://www.elastic.co/docs/reference/fleet/data-streams) |

**Decision logic**

Storage by data type and tier (COST-005), as reported.

Each index is classified by the official data stream naming scheme (<type>-<dataset>-<namespace>: logs, metrics, traces,
synthetics), as security alerts, as system, as another data stream or as another index (failure store indices count under their
data stream). Partially mounted (frozen) indices are a separate row: they report a local store of 0, and the size of their data in
the snapshot repository (total_data_set_size) is added to the observed text. The tier is where the primary shards
sit. Rows show index count, documents, primary and total store, and the share of the total store. Info only.

### COST-006: Sizing signals per tier

| Item | Details |
| --- | --- |
| Function | `cost.r_tier_sizing` |
| Evidence basis | Tool threshold |
| Possible severities | Info |
| Thresholds | `heap_used_pct_crit` = 85 ([Official] JVM memory pressure to act on (high JVM memory pressure guide))<br>`size_idle_cpu_pct` = 20 ([Tool] Tier counts as having large headroom when every node is below this CPU%)<br>`size_idle_disk_pct` = 30 ([Tool] ... and below this disk% (not used for frozen))<br>`size_idle_heap_pct` = 50 ([Tool] ... and below this heap%)<br>`size_idle_load_per_cpu` = 0.3 ([Tool] ... and below this load15 per CPU)<br>`tier_cpu_pct_warn` = 75 ([Tool] CPU% at which a whole tier counts as saturated) |
| Required input | (nodes_stats.json) |
| Source files | nodes_stats.json |
| References | [8.19 · data tiers](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/data-tiers.html)<br>[9.x · Elasticsearch data tiers: hot, warm, cold, and frozen storage explained](https://www.elastic.co/docs/manage-data/lifecycle/data-tiers) |

**Decision logic**

Sizing signals per data tier from one bundle (COST-006).

Pressure: any of every node busy (load15 per CPU >= load_per_cpu_warn or CPU >= tier_cpu_pct_warn, the HOT-005 test with its
container guard), write or
search rejections on the tier's nodes, indexing pressure rejections, a node at or above the high watermark (frozen excluded), or a
node whose JVM memory pressure (old generation, as in JVM-001) is at heap_used_pct_crit or above. Large headroom: every node of the tier has been up for at least
node_compare_min_uptime_hours and has CPU below size_idle_cpu_pct, load15 per CPU below size_idle_load_per_cpu, heap below
size_idle_heap_pct and disk below size_idle_disk_pct (disk not used for frozen), with no rejections. Anything else is
"no clear signal". A bundle is one moment, so large headroom means "worth a look with monitoring", not "shrink now". Info only.

## Operations and security

### ILM-010: Minimum lifecycle for the next generation

| Item | Details |
| --- | --- |
| Function | `ops.r_minimum_lifecycle` |
| Evidence basis | Reported fact |
| Possible severities | Info |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (data_stream.json) |
| Source files | commercial/data_stream.json |
| References | [9.x · Minimum lifecycles for time series data stream](https://www.elastic.co/docs/manage-data/lifecycle/data-stream/dlm-minimum-lifecycle) |

**Decision logic**

9.6.x (ILM-010). Report streams with minimum_lifecycle_enabled=true, no explicit lifecycle and next_generation_managed_by=Data stream lifecycle. This describes the next generation only.

### ING-003: Ingest pipeline count and creation limit

| Item | Details |
| --- | --- |
| Function | `ops.r_pipeline_limit` |
| Evidence basis | Official |
| Possible severities | Warning, Info |
| Required input | (pipelines.json) |
| Source files | pipelines.json / cluster_settings.json / cluster_settings_defaults.json / nodes.json |
| References | [9.x · Ingest settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/ingest-settings) |

**Decision logic**

9.6.x (ING-003). Pipeline count at or above the observed limit gives a Warning. Comparison against the published default alone gives Info. No byte estimates.

### IDX-016: Deprecated index.number_of_routing_shards

| Item | Details |
| --- | --- |
| Function | `ops.r_routing_deprecation` |
| Evidence basis | Reported fact |
| Possible severities | Info |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (settings.json or index_templates.json or component_templates.json or templates.json) |
| Source files | settings.json / index_templates.json / component_templates.json / templates.json |
| References | [8.19 · index modules](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/index-modules.html)<br>[9.x · Elasticsearch deprecations](https://www.elastic.co/docs/release-notes/elasticsearch/deprecations)<br>[9.x · General index settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) |

**Decision logic**

9.6.x (IDX-016). Show index.number_of_routing_shards in settings on user indices, excluding defaults and mounted snapshots. No inference about routing on an existing index. Count declarations on index, component and legacy templates separately.

### SNP-008: Deprecated S3 option disable_chunked_encoding

| Item | Details |
| --- | --- |
| Function | `ops.r_s3_deprecation` |
| Evidence basis | Reported fact |
| Possible severities | Info |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (repositories.json or nodes.json) |
| Source files | repositories.json / nodes.json |
| References | [9.x · Elasticsearch deprecations](https://www.elastic.co/docs/release-notes/elasticsearch/deprecations) |

**Decision logic**

9.6.x (SNP-008). Show explicit disable_chunked_encoding values in S3 repository settings or s3.client.<name> settings, including false.

### OPS-007: Monitoring setup needs checking

| Item | Details |
| --- | --- |
| Function | `ops.r_monitoring` |
| Evidence basis | Reported fact |
| Possible severities | Info |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (indices_stats.json) |
| Source files | indices_stats.json / indices_stats.json / cluster_settings.json |
| References | [8.19 · monitoring settings](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/monitoring-settings.html)<br>[9.x · Monitoring and retention on ECH and ECE](https://www.elastic.co/docs/deploy-manage/monitor/stack-monitoring/ece-ech-stack-monitoring)<br>[9.x · Monitoring settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/monitoring-settings) |

**Decision logic**

Whether cluster monitoring data exists (OPS-007, Info).

If this cluster holds stack monitoring data (.monitoring-* or *stack_monitoring* data streams), it is monitoring itself
(production should use a separate monitoring cluster). If there is none, the bundle cannot show whether the data goes to another cluster,
so the report asks you to confirm. Legacy internal collection (xpack.monitoring.collection.enabled=true, in cluster settings or
elasticsearch.yml) is reported as well, with a note that it has been deprecated since 7.16; from 9.5 the note adds that it is
removed in 10.0 (official deprecations).

### LIC-001: License is valid

| Item | Details |
| --- | --- |
| Function | `ops.r_license` |
| Evidence basis | Reported fact |
| Possible severities | Critical, Warning, OK |
| Thresholds | `license_expiry_days_crit` = 30 ([Tool])<br>`license_expiry_days_warn` = 90 ([Tool]) |
| Required input | (licenses.json) |
| Source files | licenses.json |
| References | [8.19 · get license](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/get-license.html)<br>[9.x · Get license information](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-license-get) |

**Decision logic**

license.status != active → Critical. A trial license (30 days at most) → Warning while it runs. Time to expiry <= license_expiry_days_crit days → Critical, <= warn days → Warning, otherwise OK. The reference time is the bundle collection time. Missing license status produces no finding.

### SNP-001, SNP-002, SNP-007, SNP-003, SNP-004, SNP-006, SNP-005: No snapshot repository configured

| Item | Details |
| --- | --- |
| Function | `ops.r_snapshots` |
| Findings | SNP-001 No snapshot repository configured / SNP-002 Failed or partial snapshots exist / SNP-007 SLM policies currently failing / SNP-003 No successful snapshot / SNP-004 Snapshots in progress / SNP-006 SLM is stopped / SNP-005 Cumulative SLM snapshot failures |
| Evidence basis | Reported fact / Tool threshold |
| Possible severities | Critical, Warning, Info, OK |
| Thresholds | `snapshot_age_hours_crit` = 168 ([Tool] 7 days)<br>`snapshot_age_hours_warn` = 36 ([Tool] Age of the latest snapshot)<br>`snapshot_failed_warn` = 1 ([Tool])<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (repositories.json or snapshot.json or slm_policies.json or slm_stats.json or slm_status.json) |
| Source files | commercial/slm_policies.json / commercial/slm_stats.json / commercial/slm_status.json / repositories.json / snapshot.json |
| References | [8.19 · snapshot restore](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/snapshot-restore.html)<br>[8.19 · slm api get policy](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/slm-api-get-policy.html)<br>[8.19 · slm api get status](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/slm-api-get-status.html)<br>[8.19 · slm api get stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/slm-api-get-stats.html)<br>[9.x · Snapshot and restore](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)<br>[9.x · Get policy information](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-slm-get-lifecycle)<br>[9.x · Get the snapshot lifecycle management status](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-slm-get-status)<br>[9.x · Get snapshot lifecycle management statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-slm-get-stats) |

**Decision logic**

No repository and no snapshot → Critical (SNP-001; skipped when repositories.json is missing or an error body). FAILED/PARTIAL snapshot present → Warning, and Critical if a later successful snapshot is known not to exist (SNP-002; snapshots listed without times stay Warning). Age of the last SUCCESS snapshot (the SLM policy's last_success time if snapshot.json has no time) >= snapshot_age_hours_crit → Critical, >= warn → Warning, otherwise OK (SNP-003; in-progress, failed and partial snapshots are excluded from the RPO calculation). No snapshot in SUCCESS state and no SLM success (snapshot states decide; a registered repository with no snapshot counts) → Critical; a SUCCESS snapshot listed without times gives no age. IN_PROGRESS present → Info (SNP-004). Cumulative SLM failures >= snapshot_failed_warn → Info (SNP-005, lifetime counter). SLM operation_mode != RUNNING while SLM policies exist → Warning (SNP-006). SLM policy whose last failure is more recent than its last success → Warning, Critical when it has failed 5 times in a row (invocations_since_last_success, the SLM health threshold) or its last success is older than snapshot_age_hours_crit (SNP-007).

### ILM-001, ILM-002, ILM-003: ILM is stopped

| Item | Details |
| --- | --- |
| Function | `ops.r_ilm` |
| Findings | ILM-001 ILM is stopped / ILM-002 Indices in ILM error state / ILM-003 Large indices without ILM |
| Evidence basis | Reported fact / Tool threshold |
| Possible severities | Critical, Warning, Info |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (ilm_explain.json or ilm_status.json) |
| Source files | commercial/ilm_explain.json / commercial/ilm_explain.json / settings.json / commercial/data_stream.json / indices_stats.json / commercial/ilm_status.json |
| References | [8.19 · ilm get status](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/ilm-get-status.html)<br>[8.19 · ilm explain lifecycle](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/ilm-explain-lifecycle.html)<br>[9.x · Get the ILM status](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-ilm-get-status)<br>[9.x · Explain the lifecycle state](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-ilm-explain-lifecycle) |

**Decision logic**

ILM operation_mode != RUNNING → Warning (ILM-001). ilm_explain with step=ERROR or a failed_step → Critical if a rollover-related step failed, otherwise (delete, shrink or migrate steps, failure to delete a write index, etc.) Warning (ILM-002). User indices without ILM (managed=false) and primary > 10GB → Info (ILM-003); indices managed by data stream lifecycle are not counted as unmanaged. A rollover-step error on an index that is no longer written (rolled over) is Warning, not Critical. From 9.6, ILM-003 excludes lookup indices.

### ML-001, ML-002: Transforms in failed state

| Item | Details |
| --- | --- |
| Function | `ops.r_ml_transform` |
| Findings | ML-001 Transforms in failed state / ML-002 ML anomaly detection jobs failed |
| Evidence basis | Reported fact |
| Possible severities | Warning |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (transform_stats.json or ml_stats.json or ml_anomaly_detectors.json) |
| Source files | commercial/ml_stats.json / commercial/transform_stats.json |
| References | [8.19 · ml get job stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/ml-get-job-stats.html)<br>[8.19 · ml get datafeed stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/ml-get-datafeed-stats.html)<br>[8.19 · get transform stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/get-transform-stats.html)<br>[9.x · Get anomaly detection job stats](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-ml-get-job-stats)<br>[9.x · Get datafeed stats](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-ml-get-datafeed-stats)<br>[9.x · Get transform stats](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-transform-get-transform-stats) |

**Decision logic**

transform state failed/aborting → Warning (ML-001). Anomaly detection job state=failed → Warning (ML-002). The job state is in
the job stats (commercial/ml_stats.json, GET _ml/anomaly_detectors/_stats); the job config file has no state.

### SEC-001: TLS certificates are not close to expiry

| Item | Details |
| --- | --- |
| Function | `ops.r_certificates` |
| Evidence basis | Tool threshold |
| Possible severities | Critical, Warning, OK |
| Thresholds | `cert_expiry_days_crit` = 30 ([Tool])<br>`cert_expiry_days_warn` = 90 ([Tool]) |
| Required input | (ssl_certs.json) |
| Source files | ssl_certs.json |
| References | [8.19 · security api ssl](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/security-api-ssl.html)<br>[9.x · Get SSL certificates](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-ssl-certificates) |

**Decision logic**

Time to certificate expiry in ssl_certs.json <= cert_expiry_days_crit days (already expired included) → Critical, <= warn days → Warning, otherwise OK.
When every certificate in the Critical range is a CA in a trust store (has_private_key=false), it is Warning: it affects only the chains it signs.
On ECH/ECE/ECK the certificates are platform-managed and the advice says so. The reference time is the bundle collection time.

### SEC-002: Security is enabled

| Item | Details |
| --- | --- |
| Function | `ops.r_security_enabled` |
| Evidence basis | Reported fact |
| Possible severities | Critical, Warning, OK |
| Required input | (xpack.json) |
| Source files | commercial/xpack.json |
| References | [8.19 · security settings](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/security-settings.html)<br>[9.x · Security settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/security-settings) |

**Decision logic**

xpack security.enabled=false → Critical, or Warning when every node binds both HTTP and transport only to loopback (nodes info
required; without it the addresses are unknown and it stays Critical). Otherwise OK.

### OPS-001: GeoIP database update issue

| Item | Details |
| --- | --- |
| Function | `ops.r_geoip` |
| Evidence basis | Reported fact |
| Possible severities | Info |
| Required input | (geoip_stats.json) |
| Source files | geoip_stats.json |
| References | [8.19 · geoip stats api](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/geoip-stats-api.html)<br>[9.x · Get GeoIP statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-ingest-geo-ip-stats) |

**Decision logic**

GeoIP expired_databases > 0, or failed_downloads > 0 with no database downloaded → Info (can be normal in an air-gapped network).

failed_downloads is cumulative. With databases present, none expired and successful downloads, a past failed download was
retried successfully, so nothing is reported. An expired database (not updated for 30 days) is no longer used by the geoip
processor, so lookups against it add no location fields.

### OPS-002: CCR replication errors

| Item | Details |
| --- | --- |
| Function | `ops.r_ccr` |
| Evidence basis | Reported fact |
| Possible severities | Warning, Info |
| Required input | (ccr_stats.json) |
| Source files | commercial/ccr_stats.json |
| References | [8.19 · ccr get stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/ccr-get-stats.html)<br>[9.x · Get cross-cluster replication stats](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-ccr-stats) |

**Decision logic**

CCR follower shards with read_exceptions (current errors) or a fatal_exception → Warning (OPS-002). failed_read/write_requests
are cumulative per follower task, so a shard with only those counters is listed at Info (a past remote restart leaves them).

## Mappings, ILM policies, cluster coordination, detailed stats

### PERF-011: High share of expensive search patterns

| Item | Details |
| --- | --- |
| Function | `deep.r_search_usage` |
| Evidence basis | Tool threshold |
| Possible severities | Warning, Info |
| Thresholds | `search_expensive_share_warn` = 10 ([Tool] Share of expensive query types in all searches (%)) |
| Required input | (cluster_stats.json) |
| Source files | cluster_stats.json (indices.search) |
| References | [8.19 · indices stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/indices-stats.html)<br>[9.x · Get index statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-indices-stats) |

**Decision logic**

Uses the cumulative usage counts per query type and search component in cluster_stats.indices.search to see how much of the search load is expensive.

Expensive types (EXPENSIVE: nested, parent-child join, script, wildcard, regexp, fuzzy, prefix, query_string,
runtime_mappings, script_fields) with a usage share >= search_expensive_share_warn (%) → Warning (PERF-011); used but with a
low share → Info. runtime_mappings counts requests that define runtime fields, used or not, so it is shown but never raises Warning. These are counts per type, not query bodies, so which query on which index cannot be determined.

### DISK-008: High disk I/O utilization

| Item | Details |
| --- | --- |
| Function | `deep.r_disk_io_utilization` |
| Evidence basis | Tool threshold |
| Possible severities | Warning, Info |
| Thresholds | `disk_io_busy_pct_warn` = 60 ([Tool] Average disk utilization since startup) |
| Required input | (nodes_stats.json) |
| Source files | nodes_stats.json (fs.io_stats) |
| References | [8.19 · cluster nodes stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-nodes-stats.html)<br>[9.x · Get node statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-nodes-stats) |

**Decision logic**

Average disk utilization of data nodes = fs.io_stats.total.io_time_in_millis / JVM uptime (collected on Linux only).

io_time is the cumulative time the devices spent handling I/O since ES started. >= disk_io_busy_pct_warn → Warning (DISK-008), otherwise Info.
With several devices the values add up and can exceed 100%, so the result is divided by the device count. This is a cumulative average, so short saturation spikes can be hidden.
Linux prints a device's io_ticks as an unsigned 32-bit millisecond counter (/proc/diskstats), so it wraps about every 49.7 days and
ES, which subtracts the value seen at node start, then reports a negative delta. When the uptime is shorter than one wrap
(2^32 ms), adding 2^32 to a negative device delta gives the real value. A result still below 0 or above 100 percent does not line up
with the JVM uptime and is shown as "cannot be determined", not rated. After one wrap or more of uptime a positive device delta
may also be that value plus 2^32, so it is "cannot be determined" too. The average divides by the devices that have a value.
On Elastic Cloud / ECE / ECK the device can be shared by other containers on the same host, so the value is the device's, not
only this node's; the text says so.

### MAP-004, MAP-005, MAP-006: Indices with field count close to the mapping limit

| Item | Details |
| --- | --- |
| Function | `deep.r_mapping_limits_actual` |
| Findings | MAP-004 Indices with field count close to the mapping limit / MAP-005 fielddata enabled on text fields / MAP-006 nested field count close to the limit |
| Evidence basis | Official / Tool threshold |
| Possible severities | Warning, Info |
| Thresholds | `mapping_fields_near_limit_pct` = 90 ([Tool] Field count against total_fields.limit)<br>`nested_fields_near_limit_pct` = 80 ([Tool] Nested field count against nested_fields.limit)<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (mapping.json) |
| Source files | mapping.json / mapping.json / settings.json |
| References | [8.19 · mapping settings limit](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/mapping-settings-limit.html)<br>[8.19 · indices get mapping](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/indices-get-mapping.html)<br>[8.19 · text](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/text.html)<br>[9.x · Mapping limit settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit)<br>[9.x · Get mapping definitions](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-indices-get-mapping)<br>[9.x · fielddata mapping parameter](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/text#fielddata-mapping-param) |

**Decision logic**

Counts fields per index from the actual mappings in mapping.json, using the official counting method (each field, object, multi-field and runtime field counts as 1).

Field count >= total_fields.limit × mapping_fields_near_limit_pct → Warning (MAP-004; Info only if every listed index has ignore_dynamic_beyond_limit=true,
explicitly or by default: true for logsdb indices on recent index versions).
Indices without ignore_dynamic_beyond_limit are listed first because they are the ones that can fail indexing; the table also shows
who manages the data stream template (Fleet package or Elastic), since integration templates usually set the ignore option.
Searchable snapshot mounts and rolled-over indices are skipped for MAP-004 because they receive no new fields (MAP-005 and MAP-006
still cover mounts: sorting or aggregating them loads fielddata too). Runtime fields
count toward the limit only from 8.5 (MappingLookup in the source).
text field with fielddata=true → Warning (MAP-005). nested field count >= nested_fields.limit × nested_fields_near_limit_pct → Warning (MAP-006). The default limit is 100 for indices created on 9.3 or later and 50 before.

### VEC-005: High-dimension float vectors in live indices are not quantized

| Item | Details |
| --- | --- |
| Function | `deep.r_vector_mapping_actual` |
| Evidence basis | Official |
| Possible severities | Warning |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table)<br>`vector_dim_quantize_warn` = 384 ([Official] Quantization recommended for float vectors of 384 dimensions or more) |
| Required input | (mapping.json) |
| Source files | mapping.json |
| References | [8.19 · dense vector](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/dense-vector.html)<br>[8.19 · knn search](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/knn-search.html)<br>[9.x · Dense vector field type](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/dense-vector)<br>[9.x · Tune approximate kNN search](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/approximate-knn-search) |

**Decision logic**

Finds high-dimension float dense_vector fields in the actual index mappings that explicitly use a non-quantized type (hnsw, flat) (VEC-005, Warning).

A missing index_options is also non-quantized for indices created before 8.14 (index version 8_505_0_00), so those fields are included.
Fields with index: false have no HNSW graph and are skipped, as are fields without the index parameter on indices created before 8.11
(index version 8_500_0_00), where dense_vector was not indexed by default. Below 8.12 no quantized type exists, so nothing is rated.
This backs up the template-based rule (VEC-002) with the actual indices.

### ILM-004, ILM-005, ILM-007, ILM-006: ILM policies without a rollover size limit

| Item | Details |
| --- | --- |
| Function | `deep.r_ilm_policies` |
| Findings | ILM-004 ILM policies without a rollover size limit / ILM-005 Rollover shard size condition above the recommended maximum / ILM-007 max_primary_shard_docs set above the built-in limit / ILM-006 ILM policies without a delete phase |
| Evidence basis | Official / Reported fact / Tool threshold |
| Possible severities | Warning, Info |
| Thresholds | `ilm_implicit_max_shard_docs` = 200,000,000 ([Official] Rollover always runs at 200M docs per shard; higher values have no effect)<br>`ilm_rollover_max_shard_gb` = 50 ([Official] Recommended upper bound for shard size at rollover)<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (ilm_policies.json) |
| Source files | commercial/ilm_policies.json / commercial/data_stream.json / commercial/ilm_explain.json / settings.json |
| References | [8.19 · ilm rollover](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/ilm-rollover.html)<br>[8.19 · size your shards](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/size-your-shards.html)<br>[9.x · Rollover](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-rollover)<br>[9.x · Size your shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards) |

**Decision logic**

Check ILM users after excluding indices managed by data stream lifecycle and lookup indices from 9.6. Count stream names only when the next manager is not explicitly DLM or Unmanaged. ILM-004 flags missing size conditions or streams without a rollover action. ILM-005 flags max_primary_shard_size above ilm_rollover_max_shard_gb. ILM-006 reports no delete phase. The bundle cannot rule out external jobs. From 8.8, ILM-007 checks max_primary_shard_docs above the implicit 200M limit. ILM-004 is Info when every match is marked managed, otherwise Warning.

### ILM-008, ILM-009: Not enough free disk for force merge

| Item | Details |
| --- | --- |
| Function | `deep.r_forcemerge` |
| Findings | ILM-008 Not enough free disk for force merge / ILM-009 Long-running force merge |
| Evidence basis | Official / Tool threshold |
| Possible severities | Warning, Info |
| Thresholds | `forcemerge_free_space_factor` = 3 ([Official] max_num_segments=1 may need free space up to 3x the shard size)<br>`forcemerge_stuck_hours` = 24 ([Tool] Time in the forcemerge action before it is reported)<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (ilm_policies.json or ilm_explain.json) and (nodes_stats.json) |
| Source files | commercial/ilm_explain.json / nodes_stats.json / commercial/ilm_policies.json / nodes_stats.json / indices.json |
| References | [8.19 · ilm forcemerge](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/ilm-forcemerge.html)<br>[8.19 · indices forcemerge](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/indices-forcemerge.html)<br>[9.x · Force merge](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-forcemerge)<br>[9.x · Force merge API](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-indices-forcemerge) |

**Decision logic**

ILM force merge to a single segment, disk headroom and progress.

Official: force merge with max_num_segments=1 may need free space up to three times the shard size, and the force_merge
thread pool has max(1, allocated processors / 8) threads per node on current versions (one on older ones; the reported size is used). Merges to one segment are forcemerge with max_num_segments=1
(run in its own phase) and searchable_snapshot with force_merge_index (default true, run in the tier of the preceding phase,
a no-op after an earlier one-segment merge). A policy in use with such a merge where a node of the tier that runs it
(hot/warm/cold; all non-frozen data nodes when the tier is not used) has less free disk
than forcemerge_free_space_factor x the largest primary shard of the indices running the policy (backing indices that now run another
policy are left out) → Warning (ILM-008).
ilm_explain entries that have been in the forcemerge action (or the forcemerge step of searchable_snapshot) for
forcemerge_stuck_hours or more at collection time → Info (ILM-009),
with the force_merge pool size and queue of the data nodes. Partially mounted indices are skipped (size is the cache size).

### CLU-022: Leftover voting config exclusions

| Item | Details |
| --- | --- |
| Function | `deep.r_voting_exclusions` |
| Evidence basis | Official |
| Possible severities | Warning |
| Required input | (cluster_state.json) |
| Source files | cluster_state.json |
| References | [8.19 · voting config exclusions](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/voting-config-exclusions.html)<br>[8.19 · modules discovery quorums](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/modules-discovery-quorums.html)<br>[9.x · Update voting configuration exclusions](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-cluster-post-voting-config-exclusions)<br>[9.x · Quorum-based decision making](https://www.elastic.co/docs/deploy-manage/distributed-architecture/discovery-cluster-formation/modules-discovery-quorums) |

**Decision logic**

voting_config_exclusions in cluster_state is not empty → Warning (CLU-022).

This is a temporary setting used when removing or replacing master-eligible nodes. If it is not cleared after the work, those nodes stay out of the vote and the quorum margin shrinks.

### SHUT-001: Node shutdown records

| Item | Details |
| --- | --- |
| Function | `deep.r_node_shutdown` |
| Evidence basis | Reported fact |
| Possible severities | Critical, Warning, Info |
| Required input | (nodes_shutdown_status.json) |
| Source files | commercial/nodes_shutdown_status.json |
| References | [8.19 · get shutdown](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/get-shutdown.html)<br>[9.x · Add and remove Elasticsearch nodes on self-managed clusters](https://www.elastic.co/docs/deploy-manage/maintenance/add-and-remove-elasticsearch-nodes) |

**Decision logic**

Shutdown records from nodes_shutdown_status. STALLED → Critical, IN_PROGRESS → Info, COMPLETE but the node is still in the cluster → Warning (SHUT-001).

A shutdown record stays until it is deleted. If it is left after the work, shard allocation to that node can stay restricted.
That applies to REMOVE, REPLACE and SIGTERM records. A RESTART record does not restrict allocation (it only delays reallocation
after the node leaves) and shows COMPLETE at once, so a completed RESTART record stays Info.

### IDX-012: Shard store exceptions (suspected corruption)

| Item | Details |
| --- | --- |
| Function | `deep.r_shard_store_errors` |
| Evidence basis | Reported fact |
| Possible severities | Critical, Warning |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (shard_stores.json) |
| Source files | shard_stores.json |
| References | [8.19 · indices shards stores](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/indices-shards-stores.html)<br>[9.x · Get index shard stores](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-indices-shard-stores) |

**Decision logic**

Shard copies with a store_exception in shard_stores (IDX-012). Corruption signs (CorruptIndexException, checksum, corrupt) →
Critical. Other store exceptions, such as a shard lock held during a close or a missing shard path, are often transient → Warning.

### OPS-003: Remote cluster connection lost

| Item | Details |
| --- | --- |
| Function | `deep.r_remote_clusters` |
| Evidence basis | Reported fact |
| Possible severities | Warning |
| Required input | (remote_cluster_info.json) |
| Source files | remote_cluster_info.json |
| References | [8.19 · cluster remote info](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-remote-info.html)<br>[9.x · Get remote cluster information](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-cluster-remote-info) |

**Decision logic**

Remote clusters with connected=false in remote_cluster_info → Warning (OPS-003).

### FRZ-001: Excessive frozen shared cache turnover

| Item | Details |
| --- | --- |
| Function | `deep.r_frozen_cache` |
| Evidence basis | Tool threshold |
| Possible severities | Warning, Info |
| Thresholds | `frozen_cache_turnover_per_day` = 1.0 (Frozen shared cache evictions per day, as a multiple of the cache region count, that counts as excessive turnover (FRZ-001)) |
| Required input | (searchable_snapshots_cache_stats.json) |
| Source files | commercial/searchable_snapshots_cache_stats.json |
| References | [8.19 · searchable snapshots api cache stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/searchable-snapshots-api-cache-stats.html)<br>[9.x · Get cache statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-searchable-snapshots-cache-stats) |

**Decision logic**

Frozen shared cache statistics (FRZ-001). Evictions are cumulative since the node started, and they also count regions freed when
a partially mounted index is deleted or moves away (ILM delete), so the count is turned into a daily rate over the node uptime.
Evictions per day above frozen_cache_turnover_per_day x the region count (the whole cache replaced at least that often) → Warning,
a sign that the cache is small compared to the searched data (tool threshold); otherwise Info when there is data.

### FRZ-002: Frozen shared cache on a network filesystem

| Item | Details |
| --- | --- |
| Function | `deep.r_frozen_network_storage` |
| Evidence basis | Tool threshold |
| Possible severities | Critical, Warning |
| Required input | (nodes_stats.json) |
| Source files | nodes_stats.json / commercial/searchable_snapshots_cache_stats.json / nodes_hot_threads.txt |
| References | [8.19 · searchable snapshots api cache stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/searchable-snapshots-api-cache-stats.html)<br>[8.19 · searchable snapshots](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/searchable-snapshots.html)<br>[9.x · Get cache statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-searchable-snapshots-cache-stats)<br>[9.x · Searchable snapshots](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots) |

**Decision logic**

Nodes with a frozen shared cache whose data path is on a network filesystem (FRZ-002).

A node has a shared cache when the cache stats show one, when it is a dedicated frozen node (which gets a shared cache by default),
or when xpack.searchable.snapshot.shared_cache.size is set. Nodes with a shared cache can only have a single data path, so the
cache file sits on the filesystem of that path. If nodes_stats fs.data[].type is nfs / cifs / smb / fuse / glusterfs / ceph / lustre /
gpfs / beegfs / 9p (local FUSE types such as fuseblk excluded) → Warning.
Searches read the cache file and cache misses write to it while searches run, unlike the segment files of other tiers, which do
not change once written (PERF-009 covers the data path of every node).
Supporting signals per node: hot threads reading a file inside the searchable snapshot cache code, and the search thread pool
queue and rejections. "Direct buffer memory" errors in the server logs → Critical.

### PERF-010: Script compilation limit triggered

| Item | Details |
| --- | --- |
| Function | `deep.r_script_limit` |
| Evidence basis | Reported fact |
| Possible severities | Warning |
| Required input | (nodes_stats.json) |
| Source files | nodes_stats.json |
| References | [8.19 · cluster nodes stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-nodes-stats.html)<br>[9.x · Get node statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-nodes-stats) |

**Decision logic**

Nodes with nodes_stats.script.compilation_limit_triggered > 0 → Warning (PERF-010).

### ING-002: Time spent per ingest processor

| Item | Details |
| --- | --- |
| Function | `deep.r_ingest_processors` |
| Evidence basis | Reported fact |
| Possible severities | Info |
| Thresholds | `top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (nodes_stats.json) |
| Source files | nodes_stats.json |
| References | [8.19 · cluster nodes stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-nodes-stats.html)<br>[9.x · Get node statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-nodes-stats) |

**Decision logic**

Sums the cumulative processing time per processor from the node ingest statistics and reports the top processors (ING-002, Info).

When hot threads (RT-001) show ingest using CPU, this is the evidence for which pipeline or processor is responsible. Older
versions report a processor with a condition as type "conditional"; its type is taken from the key instead. For async
processors (enrich, inference) the time includes waiting for the lookup or the ML node.

### CLU-024: Cluster state publication failures

| Item | Details |
| --- | --- |
| Function | `deep.r_cluster_state_publication` |
| Evidence basis | Reported fact |
| Possible severities | Warning, Info |
| Required input | (nodes_stats.json) |
| Source files | nodes_stats.json |
| References | [8.19 · cluster state](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-state.html)<br>[9.x · Cluster state](https://www.elastic.co/docs/deploy-manage/distributed-architecture/discovery-cluster-formation/cluster-state-overview) |

**Decision logic**

Cluster state publication statistics from nodes_stats.discovery.

cluster_state_update.failure present → Warning (CLU-024). If the serialized full state size (before compression) is available,
its size and the average commit time are reported as Info. Failure counts are summed across nodes. The master does the publishing, so the commit count, commit time and state size use the maximum across nodes.

### CLU-023: Plugin mismatch between nodes

| Item | Details |
| --- | --- |
| Function | `deep.r_plugin_consistency` |
| Evidence basis | Reported fact |
| Possible severities | Warning |
| Required input | (nodes.json) |
| Source files | nodes.json |
| References | [8.19 · cat plugins](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cat-plugins.html)<br>[9.x · Get plugin information](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-cat-plugins) |

**Decision logic**

Warning if the installed plugins (name and version) are not identical on every node (CLU-023). Nodes without plugin information are left out.

### ML-003: ML model deployment problem

| Item | Details |
| --- | --- |
| Function | `deep.r_ml_deployments` |
| Evidence basis | Reported fact |
| Possible severities | Warning |
| Required input | (ml_trained_models_stats.json) |
| Source files | commercial/ml_trained_models_stats.json |
| References | [8.19 · get trained models stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/get-trained-models-stats.html)<br>[9.x · Get trained models usage info](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-ml-get-trained-models-stats) |

**Decision logic**

Warning if a trained model deployment has a state other than started, or an allocation status other than fully_allocated (ML-003).

### OPS-005, OPS-004, OPS-006: Watcher stopped manually

| Item | Details |
| --- | --- |
| Function | `deep.r_watcher_autoscaling_rollup` |
| Findings | OPS-005 Watcher stopped manually / OPS-004 Autoscaling required capacity is larger than current capacity / OPS-006 rollup jobs in use (deprecated) |
| Evidence basis | Reported fact |
| Possible severities | Warning, Info |
| Required input | (watcher_stack.json or autoscaling_capacity.json or rollup_jobs.json) |
| Source files | commercial/autoscaling_capacity.json / commercial/rollup_jobs.json / commercial/watcher_stack.json |
| References | [8.19 · watcher api stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/watcher-api-stats.html)<br>[8.19 · autoscaling get autoscaling capacity](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/autoscaling-get-autoscaling-capacity.html)<br>[8.19 · rollup get job](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/rollup-get-job.html)<br>[9.x · Get Watcher statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-watcher-stats)<br>[9.x · Autoscaling](https://www.elastic.co/docs/deploy-manage/autoscaling)<br>[9.x · Get rollup job information](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-rollup-get-jobs) |

**Decision logic**

Watcher manually stopped → Warning when watches exist, otherwise Info (OPS-005; stopping Watcher clears the watch
counts in its stats, so the document count of the .watches index is used then). Autoscaling required storage or memory larger than the current one → Info (OPS-004).
Rollup jobs present → Info (OPS-006, rollup is deprecated from 8.11 and replaced by downsampling; before 8.11 the text says it will be).

## Runtime (hot threads, logs)

### RT-001: Hot threads analysis

| Item | Details |
| --- | --- |
| Function | `runtime.r_hot_threads` |
| Evidence basis | Tool threshold |
| Possible severities | Warning, Info |
| Thresholds | `hot_thread_pct_warn` = 50 ([Tool] CPU% of a single thread)<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Required input | (nodes_hot_threads.txt) |
| Source files | nodes_hot_threads.txt |
| References | [8.19 · cluster nodes hot threads](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-nodes-hot-threads.html)<br>[9.x · Get the hot threads for nodes](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-nodes-hot-threads) |

**Decision logic**

Parses nodes_hot_threads.txt and extracts the actual CPU usage per thread (cpu=, or the overall percentage if missing).

Max thread CPU >= hot_thread_pct_warn → Warning, otherwise Info. This is a single 500ms snapshot at collection time, so it is never rated Critical on its own.
The cause is classified by matching signatures against each thread's stack: context signatures (grok, painless, regexp, global ordinals, etc.) are searched over the whole stack first, then general signatures (ingest, aggregation, search, merge, etc.) starting from the top (running) frames; the first match wins.
Threads below 0.5% CPU are ignored for cause counting when any busier thread exists.

### LOG-001, LOG-000: Error patterns found in server logs

| Item | Details |
| --- | --- |
| Function | `runtime.r_logs` |
| Findings | LOG-001 Error patterns found in server logs / LOG-000 Diagnostics bundle without server logs |
| Evidence basis | Reported fact |
| Possible severities | Warning, Info, OK |
| Thresholds | `log_scan_bytes` = 8MiB ([Tool] Bytes scanned per log file (from the end))<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Source files | diagnostics.log / logs/ / manifest.json |
| References | [8.19 · logging](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/logging.html)<br>[9.x · Operational logging](https://www.elastic.co/docs/deploy-manage/monitor/logging-configuration) |

**Decision logic**

No logs/ directory → Info (LOG-000). If the bundle was collected in local/remote mode and diagnostics.log shows that the tool failed to match the target node, that failure is reported as the cause of the missing logs; otherwise the finding says the bundle has no server logs. If logs exist, scans only the last log_scan_bytes of each file, up to 40 files (gc.log* and duplicate _server.json excluded), for fixed patterns (OOM, long old GC, master not discovered, CircuitBreaking, rejected execution, watermark exceeded, node disconnected, mapping parse errors, etc.). The finding takes the highest severity among the detected patterns (LOG-001); none detected → OK. On 9.5.0 through 9.5.8 and 9.6.0, the exact text cannot wrap PEK for disk adds a Warning. No readable server log gives Info.

## OS settings (syscalls/ in local and remote mode)

### SYS-001, SYS-002, SYS-003, SYS-004: mmap is turned off (node.store.allow_mmap: false)

| Item | Details |
| --- | --- |
| Function | `syscalls.r_os_config` |
| Findings | SYS-001 mmap is turned off (node.store.allow_mmap: false) / SYS-002 Swap is present and vm.swappiness is high / SYS-003 Elasticsearch process limits are below the minimum requirement / SYS-004 dmesg could not be read |
| Evidence basis | Official / Reported fact |
| Possible severities | Critical, Warning, Info, OK |
| Required input | (syscalls/sysctl.txt or syscalls/proc-limit.txt or syscalls/dmesg.txt) |
| Source files | syscalls/dmesg.txt / syscalls/proc-limit.txt / syscalls/sysctl.txt / syscalls/sysctl.txt / nodes.json |
| References | [8.19 · vm max map count](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/vm-max-map-count.html)<br>[8.19 · setup configuration memory](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/setup-configuration-memory.html)<br>[8.19 · bootstrap checks](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/bootstrap-checks.html)<br>[8.19 · file descriptors](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/file-descriptors.html)<br>[8.19 · max number of threads](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/max-number-of-threads.html)<br>[9.x · Increase virtual memory](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/vm-max-map-count)<br>[9.x · Virtual memory on ECK](https://www.elastic.co/docs/deploy-manage/deploy/cloud-on-k8s/virtual-memory)<br>[9.x · Disable swapping](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/setup-configuration-memory)<br>[9.x · Bootstrap checks](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/bootstrap-checks)<br>[9.x · Increase the file descriptor limit](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/file-descriptors)<br>[9.x · Increase the maximum number of threads](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/max-number-of-threads) |

**Decision logic**

OS settings of the host where diagnostics ran (SYS-001 to SYS-004).

vm.max_map_count in syscalls/sysctl.txt below 262144 (the bootstrap check minimum) → Critical, below 1048576 (official recommendation in the docs from 8.16; 262144 before) → Info, at or above → OK (SYS-001). sysctl vm.swappiness > 1, swap_total > 0 and mlockall not true → Info (SYS-002). Max open files below 65535 or Max processes below 4096 (soft limit) in syscalls/proc-limit.txt → Critical (SYS-003), otherwise OK. OOM killer entry in syscalls/dmesg.txt: the line names elasticsearch (the memcg of the service or the process name) → Critical,
any other process (a plain java may be another JVM) → Warning
(SYS-004); no entry → OK. dmesg output without kernel lines (an error such as "read kernel buffer failed" without root) → Info, not OK.
When every node runs in development mode (loopback transport or single-node discovery), bootstrap checks are not enforced, so the Critical results of SYS-001 and SYS-003 drop to Warning.
When every node sets node.store.allow_mmap: false, ES skips the max map count check, so SYS-001 is Info only.

## Trend (--baseline comparison mode)

### DIF-013: Bundles from different clusters

| Item | Details |
| --- | --- |
| Function | `diff.r_cluster_identity` |
| Evidence basis | Computed |
| Possible severities | Warning |
| Source files | version.json / nodes.json |
| References | [8.19 · cluster stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-stats.html)<br>[9.x · Get cluster info](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-info) |

**Decision logic**

The two bundles come from different clusters (DIF-013, Warning): cluster_uuid differs, or, without a uuid,
the cluster name differs and fewer than half of the node names overlap. The deltas are then not a trend of one cluster.

### DIF-001: Cluster status %s

| Item | Details |
| --- | --- |
| Function | `diff.r_status_change` |
| Evidence basis | Computed |
| Possible severities | Critical, Warning, Info |
| Source files | cluster_health.json (comparison of the two bundles) |
| References | [8.19 · cluster health](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-health.html)<br>[9.x · Get the cluster health status](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-cluster-health) |

**Decision logic**

When the cluster status differs between the two bundles (DIF-001). Worse -> the severity CLU-001 gives the current status
(red critical, yellow warning); better -> info, with a separate text when it is not green yet.

### DIF-002, DIF-003: Node restart detected

| Item | Details |
| --- | --- |
| Function | `diff.r_node_restart` |
| Findings | DIF-002 Node restart detected / DIF-003 Node membership changed |
| Evidence basis | Computed |
| Possible severities | Warning, Info |
| Source files | nodes.json (comparison of the two bundles) / nodes_stats.json (comparison of the two bundles) |
| References | [8.19 · cluster nodes info](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-nodes-info.html)<br>[9.x · Get node information](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-nodes-info) |

**Decision logic**

Node with the same name restarted: its uptime went down, or grew less than the interval -> warning, info when the version changed (a rolling upgrade) (DIF-002, as OS-006 rates a recent restart). Node left -> warning, only new -> info (DIF-003).

### DIF-005, DIF-004: Thread pool rejections in progress

| Item | Details |
| --- | --- |
| Function | `diff.r_rejections_delta` |
| Findings | DIF-005 Thread pool rejections in progress / DIF-004 No increase in thread pool rejections |
| Evidence basis | Computed |
| Possible severities | Critical, Warning, Info |
| Thresholds | `rejected_crit` = 1,000 ([Tool] Total cumulative rejections)<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Source files | nodes_stats.json (comparison of the two bundles) |
| References | [8.19 · modules threadpool](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/modules-threadpool.html)<br>[9.x · Thread pool settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/thread-pool-settings) |

**Decision logic**

Per node and pool increase in rejected. Total > 0 -> warning, >= rejected_crit -> critical (DIF-005). Cumulative value is not 0 but the increase is 0 -> info (DIF-004, past history).
A node that restarted in the interval (uptime went down) or joined (started inside the interval) counts from 0: its whole current
value is the increase, over its uptime.

### DIF-006: Old GC trend

| Item | Details |
| --- | --- |
| Function | `diff.r_gc_delta` |
| Evidence basis | Computed |
| Possible severities | Warning, Info |
| Thresholds | `old_gc_per_hour_warn` = 6 ([Tool] Old GC count per hour)<br>`old_gc_time_ratio_warn` = 0.02 ([Tool] Cumulative old GC time / uptime) |
| Source files | nodes_stats.json (comparison of the two bundles) |
| References | [8.19 · cluster nodes stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-nodes-stats.html)<br>[9.x · Get node statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-nodes-stats) |

**Decision logic**

Increase in old GC. Per-hour increase >= old_gc_per_hour_warn or GC time share of the interval >= old_gc_time_ratio_warn -> warning, otherwise info.
A node that restarted (uptime went down) counts from 0 over its uptime.

### DIF-007: Circuit breakers tripping now

| Item | Details |
| --- | --- |
| Function | `diff.r_breaker_delta` |
| Evidence basis | Computed |
| Possible severities | Critical, Warning |
| Thresholds | `breaker_delta_crit` = 10 ([Tool] Breaker trips between two bundles that make DIF-007 Critical) |
| Source files | nodes_stats.json (comparison of the two bundles) |
| References | [8.19 · circuit breaker](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/circuit-breaker.html)<br>[9.x · Circuit breaker settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings) |

**Decision logic**

Increase in breaker tripped > 0 -> warning, >= breaker_delta_crit -> critical (DIF-007). A node that restarted (uptime went down)
or joined (started inside the interval) counts from 0.

### DIF-008: Projected disk saturation from growth rate

| Item | Details |
| --- | --- |
| Function | `diff.r_disk_projection` |
| Evidence basis | Computed |
| Possible severities | Critical, Warning, Info |
| Thresholds | `diff_min_hours_for_projection` = 1.0 ([Tool] No extrapolation for intervals shorter than this)<br>`disk_projection_days_warn` = 30 ([Tool]) |
| Source files | nodes_stats.json (comparison of the two bundles) |
| References | [8.19 · cluster nodes stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-nodes-stats.html)<br>[9.x · Get node statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-nodes-stats) |

**Decision logic**

Estimates when each data tier reaches the high watermark from the disk growth rate between the two bundles (DIF-008).

Within a tier, ILM moves and rebalancing put shards on whichever node has room, so over a few hours one node can grow fast
while another shrinks. The tier total is what fills up: days = sum of the bytes left before the high watermark on the tier's
nodes / sum of their growth per hour. Nodes are still listed one by one. Tier days <= 7 → Critical, <= disk_projection_days_warn
→ Warning, otherwise Info. Frozen-only nodes pre-allocate the shared cache, so they are left out. Growth is the change in used
bytes, so a resized disk does not count as growth. A tier whose node membership changed between the two bundles is listed but
not rated: shards moved between nodes, so its growth is not ingest.

### DIF-009: Throughput in the interval and distribution across nodes

| Item | Details |
| --- | --- |
| Function | `diff.r_throughput` |
| Evidence basis | Computed |
| Possible severities | Warning, Info |
| Thresholds | `workload_skew_min_per_sec` = 10 (Minimum average operations per second per node in a tier before the indexing skew is rated (DIF-009))<br>`workload_skew_ratio_warn` = 1.8 ([Tool] Busiest node / average) |
| Source files | nodes_stats.json (comparison of the two bundles) |
| References | [8.19 · cluster nodes stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-nodes-stats.html)<br>[9.x · Get node statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-nodes-stats) |

**Decision logic**

Converts the per-node increase in index_total / query_total over the interval to throughput per second (replica work included).

Only data nodes are counted. The skew is compared within each tier: busiest node / tier average >= workload_skew_ratio_warn -> warning,
otherwise info. A tier whose average is below workload_skew_min_per_sec operations per second is too quiet to rate. A node that restarted during the interval (uptime went down) has reset counters, so it is shown but left out of
the totals and the skew.

### DIF-010, DIF-011: Top index growth

| Item | Details |
| --- | --- |
| Function | `diff.r_index_growth` |
| Findings | DIF-010 Top index growth / DIF-011 Index creation and deletion |
| Evidence basis | Computed |
| Possible severities | Info |
| Thresholds | `index_growth_min_bytes` = 1GiB ([Tool])<br>`top_n` = 15 ([Tool] Maximum rows in an evidence table) |
| Source files | indices_stats.json (comparison of the two bundles) |
| References | [8.19 · indices stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/indices-stats.html)<br>[9.x · Get index statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-indices-stats) |

**Decision logic**

Increase in index primary store > index_growth_min_bytes -> info (DIF-010). User indices added or deleted -> info (DIF-011).
An index that reappears as restored-<name> or partial-<name> was mounted by ILM as a searchable snapshot: it is listed as moved,
not as one new and one deleted index.

### DIF-014: Throughput by interval (peak and off-peak)

| Item | Details |
| --- | --- |
| Function | `diff.r_interval_rates` |
| Evidence basis | Computed |
| Possible severities | Info |
| Source files | nodes_stats.json (consecutive bundles) |
| References | [8.19 · cluster nodes stats](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/cluster-nodes-stats.html)<br>[9.x · Get node statistics](https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-nodes-stats) |

**Decision logic**

Throughput per interval when three or more bundles are given (DIF-014): peak and off-peak.

The bundles are sorted by collection time and every consecutive pair is one interval. For each interval the increase in
index_total and query_total of the data nodes is turned into operations per second (replica work included). A node whose uptime
went down in the interval restarted, so it is left out of that interval. An interval between two different clusters (the
DIF-013 test), or where fewer than half of the later bundle's data nodes appear in the earlier one, is shown but not rated:
its rate would not describe this cluster. The busiest interval by indexing rate is the peak,
the quietest the off-peak, and their ratio is shown. The per data node rate at the peak is what sizing needs; it divides by the
data nodes whose counter moved in that interval (for indexing usually the hot tier), not by every data node.
Info only.

### DIF-012: Change in findings

| Item | Details |
| --- | --- |
| Function | `diff._finding_delta` |
| Evidence basis | Computed |
| Possible severities | Critical, Warning, Info |
| Source files | Comparison of findings in the two bundles |
| References | [8.19 · setup upgrade](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/setup-upgrade.html)<br>[9.x · Versioning and availability](https://www.elastic.co/docs/get-started/versioning-availability) |

**Decision logic**

Critical and Warning findings that are new, worse or resolved compared with the earlier bundle (DIF-012, always Info).

A finding whose rule did not run on the current bundle (input file missing or the rule failed, listed in skipped) is not
counted as resolved, and one whose rule did not run on the earlier bundle (base_skipped) is not counted as new.

## Settings knowledge base

Official default, kind, meaning and effect of change for each setting used by SET-001 to SET-006 (`esdoctor/settings_kb.py`).

- Precedence (official): transient > persistent > elasticsearch.yml > default
- A dynamic setting can be changed with `PUT _cluster/settings` (or the index settings API). Setting it to `null` restores the default.
- A static setting can only be changed in elasticsearch.yml on every target node and needs a restart. Static index settings can only be changed on a closed index.
- `cluster_settings_defaults` in the bundle already reflects yml values, and keys set through the API do not report a default. So the original default comes from this table (official docs for 9.6).
- ↑ is the effect of setting a value above the default, ↓ below it. A setting that is not in this table is shown in the report with its value only, marked as not documented.

| Setting | Default | Kind | Scope | Meaning | Effect of change | Risk (up/down) | Docs |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `action.auto_create_index` | true | dynamic | cluster | Whether indexing into a nonexistent index creates it automatically (patterns can be specified). | Restricting it prevents indices created by typos, but indexing fails for any ingest target that is not in the allowed patterns. If data stream or system index patterns are missing, features can stop working. | INFO | [Index management settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/index-management-settings) |
| `action.destructive_requires_name` | true | dynamic | cluster | Prevents deleting indices with wildcards or _all (default true since 8.0). | With false, a single request such as DELETE * can delete every index. | WARNING | [Index management settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/index-management-settings) |
| `bootstrap.memory_lock` | false (from the Elasticsearch source; not in the docs) | static | node | Locks the heap in RAM (prevents swapping). | With true, swapping is prevented. If the OS memlock limit is too low, the bootstrap check fails at startup. | - | [Disable swapping](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/setup-configuration-memory) |
| `cluster.blocks.read_only` | false | dynamic | cluster | Makes the whole cluster read-only. | With true, all writes and metadata changes are rejected. | WARNING | [Miscellaneous cluster settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/miscellaneous-cluster-settings) |
| `cluster.blocks.read_only_allow_delete` | false | dynamic | cluster | Makes the whole cluster read-only (deletes are still allowed). | With true, all writes except index deletion are rejected. | WARNING | [Miscellaneous cluster settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/miscellaneous-cluster-settings) |
| `cluster.indices.close.enable` | true | dynamic | cluster | Whether the close index API is allowed. | With false, indices cannot be closed (some environments block it because closed indices are hard to manage for replication and snapshots). | INFO | [Index management settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/index-management-settings) |
| `cluster.info.update.interval` | 30s | dynamic | cluster | How often disk usage is checked. | ↑ Rapid disk growth is detected later.<br>↓ The master gets slightly more load. | WARNING / INFO | [Cluster-level shard allocation and routing](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) |
| `cluster.max_shards_per_node` | 1000 | dynamic | cluster | Open shard limit per non-frozen data node (cluster limit = value x number of non-frozen data nodes). | ↑ The limit is reached later, but the costs of oversharding that the limit was holding back (heap, cluster state, master load) pile up unchecked.<br>↓ Creating new indices and rollover fail sooner. | WARNING / INFO | [Miscellaneous cluster settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/miscellaneous-cluster-settings) |
| `cluster.max_shards_per_node.frozen` | 3000 | dynamic | cluster | Shard limit per node with the data_frozen role. | ↑ Metadata load on frozen nodes increases.<br>↓ Fewer indices can be mounted. | INFO / INFO | [Miscellaneous cluster settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/miscellaneous-cluster-settings) |
| `cluster.metadata.display_name` | (none) | dynamic | cluster | User-defined cluster metadata (ECH stores the deployment name here). Not an Elasticsearch setting, so it has no default. | No effect on behavior. | - | [Miscellaneous cluster settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/miscellaneous-cluster-settings) |
| `cluster.persistent_tasks.allocation.enable` | all | dynamic | cluster | Allows persistent task allocation (ML jobs, transforms, and so on). | With none, new persistent tasks are not allocated. | WARNING | [Miscellaneous cluster settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/miscellaneous-cluster-settings) |
| `cluster.routing.allocation.allow_rebalance` | always (indices_all_active before 8.16 or with the balanced allocator) | dynamic | cluster | When rebalancing may start (default always for the desired balance allocator, indices_all_active for the legacy allocator). | A stricter condition (indices_primaries_active / indices_all_active) postpones rebalancing until recovery finishes, so the uneven distribution is resolved later. | INFO | [Cluster-level shard allocation and routing](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) |
| `cluster.routing.allocation.awareness.attributes` | (none) | dynamic | cluster | Node attributes used to place primaries and replicas in different zones (zone, rack). | When set, copies of the same shard are placed in different zones. If the zones have different numbers of nodes, some copies can stay unassigned. | INFO | [Cluster-level shard allocation and routing](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) |
| `cluster.routing.allocation.balance.disk_usage` | 2.0E-11 | dynamic | cluster | Balance weight for disk usage per node. | Changes how well disk skew is spread out. | INFO | [Cluster-level shard allocation and routing](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) |
| `cluster.routing.allocation.balance.index` | 0.55 | dynamic | cluster | Weight for spreading the shards of each index. | Changing the weight can trigger large-scale relocation. | INFO | [Cluster-level shard allocation and routing](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) |
| `cluster.routing.allocation.balance.shard` | 0.45 | dynamic | cluster | Balance weight for the total number of shards per node. | Changing the weight combination changes the desired balance calculation and can trigger large-scale relocation. | INFO | [Cluster-level shard allocation and routing](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) |
| `cluster.routing.allocation.balance.threshold` | 1.0 | dynamic | cluster | Minimum imbalance that triggers rebalancing. | ↑ Small imbalances are ignored, so fewer shards move, but the skew remains.<br>↓ Shards move for even minor differences, which causes unnecessary I/O. | INFO / INFO | [Cluster-level shard allocation and routing](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) |
| `cluster.routing.allocation.balance.write_load` | 10.0 | dynamic | cluster | Balance weight for the expected write load of data streams. | Changes how well write hot spots are spread out. | INFO | [Cluster-level shard allocation and routing](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) |
| `cluster.routing.allocation.cluster_concurrent_rebalance` | 2 | dynamic | cluster | Number of shards that can be rebalanced at the same time across the whole cluster. | ↑ Shards move faster, but network and disk I/O compete with service traffic.<br>↓ Skew is resolved more slowly. At 0, rebalancing effectively stops. | INFO / WARNING | [Cluster-level shard allocation and routing](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) |
| `cluster.routing.allocation.disk.threshold_enabled` | true | dynamic | cluster | Whether allocation decisions use the disk watermarks. | With false, shards are placed until the disk is full, and flood stage protection does not work either. | WARNING | [Cluster-level shard allocation and routing](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) |
| `cluster.routing.allocation.disk.watermark.flood_stage` | 95% | dynamic | cluster | Blocks writes (read_only_allow_delete) on indices of nodes above this usage. | ↑ The disk is more likely to fill completely before writes are blocked. From 8.5, setting it explicitly also turns off the max_headroom default (100GB).<br>↓ Writes are blocked earlier. | WARNING / INFO | [Cluster-level shard allocation and routing](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) |
| `cluster.routing.allocation.disk.watermark.high` | 90% | dynamic | cluster | Shards on nodes above this usage are moved to other nodes. | ↑ Moves start later, which raises the risk of reaching flood stage. From 8.5, setting it explicitly also turns off the max_headroom default (150GB).<br>↓ Shards move more often. | WARNING / INFO | [Cluster-level shard allocation and routing](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) |
| `cluster.routing.allocation.disk.watermark.low` | 85% | dynamic | cluster | New shards are not placed on nodes above this usage. | ↑ Disks can be filled further, but there is less room to react. From 8.5, setting it explicitly also turns off the max_headroom default (200GB).<br>↓ Shard placement is blocked even when plenty of free space remains, so shards can pile up on a few nodes. | INFO / INFO | [Cluster-level shard allocation and routing](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) |
| `cluster.routing.allocation.enable` | all | dynamic | cluster | Which shards are allowed to be allocated (all / primaries / new_primaries / none). | Anything other than all stops replica (or all) shard allocation, so recovery after a node leaves stalls and yellow/red persists. This is a temporary value for rolling restarts. Set it back to null when the work is done. | WARNING | [Cluster-level shard allocation and routing](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) |
| `cluster.routing.allocation.node_concurrent_incoming_recoveries` | 2 | dynamic | cluster | Number of concurrent incoming recoveries per node. | ↑ I/O contention on the receiving node increases.<br>↓ Recovery is slower. | INFO / INFO | [Cluster-level shard allocation and routing](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) |
| `cluster.routing.allocation.node_concurrent_outgoing_recoveries` | 2 | dynamic | cluster | Number of concurrent outgoing recoveries per node. | ↑ I/O contention increases on the sending node (usually one that is already busy).<br>↓ Recovery is slower. | INFO / INFO | [Cluster-level shard allocation and routing](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) |
| `cluster.routing.allocation.node_concurrent_recoveries` | 2 | dynamic | cluster | Sets both the incoming and the outgoing recovery limit per node (each counted separately). | ↑ Recovery after a node replacement is faster, but the node's disk and network can saturate.<br>↓ Recovery takes longer and the cluster stays yellow longer. | INFO / INFO | [Cluster-level shard allocation and routing](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) |
| `cluster.routing.allocation.node_initial_primaries_recoveries` | 4 | dynamic | cluster | Number of primaries recovered concurrently from local disk when a node restarts. | ↑ Disk load spikes right after a restart.<br>↓ Red status takes longer to clear after a full restart. | INFO / INFO | [Cluster-level shard allocation and routing](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) |
| `cluster.routing.allocation.same_shard.host` | false | dynamic | cluster | Prevents copies of the same shard from being placed on multiple nodes of the same host. | true is a safeguard needed when several nodes run on one server. With false on a single-node or single-host setup, a host failure can take out the primary and its replica together. | INFO | [Cluster-level shard allocation and routing](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) |
| `cluster.routing.allocation.total_shards_per_node` | -1 | dynamic | cluster | Upper limit on the total number of shards per node (-1 = unlimited). | ↓ Shards that hit the limit stay unassigned. After a node failure they cannot move to the remaining nodes, which can turn the cluster red. | - / WARNING | [Cluster-level shard allocation and routing](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) |
| `cluster.routing.rebalance.enable` | all | dynamic | cluster | Which shards are allowed to be rebalanced. | Rebalancing is restricted, so shards do not move to new nodes even after you add nodes, and the uneven distribution stays. | WARNING | [Cluster-level shard allocation and routing](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) |
| `cluster.routing.use_adaptive_replica_selection` | true | dynamic | cluster | Distributes search requests across copies based on response time and queue length (adaptive replica selection, ARS). | With false, requests are distributed round-robin, and a single slow node raises the p99 of all searches. | WARNING | [Search shard routing](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/search-shard-routing) |
| `data_streams.lifecycle.minimum.enabled` | true | dynamic | cluster | Minimum lifecycle for eligible time series data streams without an explicit lifecycle. | Disabling this fallback can stop automatic rollover for affected streams. Check ILM ownership first. | - | [Minimum lifecycle](https://www.elastic.co/docs/manage-data/lifecycle/data-stream/dlm-minimum-lifecycle) |
| `http.max_content_length` | 100mb | static | node | Maximum size of an HTTP request body. | ↑ Large bulk requests and documents are allowed, which raises the risk of heap spikes (the setting cannot exceed 2GB, Integer.MAX_VALUE bytes).<br>↓ Large bulk requests are rejected with 413. | WARNING / INFO | [Networking settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/networking-settings) |
| `index.auto_expand_replicas` | false | dynamic | index | Adjusts the replica count automatically to the number of data nodes. | With a wide range (max all or above 1), adding nodes adds replicas automatically, and disk and recovery load spike on a large index. | INFO | [Index modules (index settings)](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) |
| `index.blocks.read_only` | false | dynamic | index | Read-only. | With true, writes and metadata changes are rejected. | WARNING | [Index blocks](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-block) |
| `index.blocks.read_only_allow_delete` | false | dynamic | index | Read-only (deletes allowed). Set automatically at flood stage. | With true, indexing is rejected. ES releases the block automatically once the node drops below the high watermark; clear it by hand if it was set by hand. | WARNING | [Index blocks](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-block) |
| `index.blocks.write` | false | dynamic | index | Blocks writes. | With true, indexing is rejected. | WARNING | [Index blocks](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-block) |
| `index.codec` | default(LZ4) | static | index | Stored field compression. logsdb, columnar, logsdb_columnar and vectordb_columnar default to best_compression. standard and time_series use LZ4. | best_compression saves storage but adds decompression cost when fetching documents. It is a static setting, so it can only be changed on a closed index, and existing segments pick it up after a merge. | INFO | [Index modules (index settings)](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) |
| `index.highlight.max_analyzed_offset` | 1000000 | dynamic | index | Maximum number of characters analyzed for highlighting. | ↑ Highlighting large documents uses a lot of CPU and heap.<br>↓ Highlights of long documents are truncated or fail. | INFO / INFO | [Index modules (index settings)](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) |
| `index.mapping.depth.limit` | 20 | dynamic | index | Maximum object nesting depth. | ↑ Deeply nested documents are allowed.<br>↓ Indexing may be rejected. | INFO / INFO | [Mapping limit settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit) |
| `index.mapping.nested_fields.limit` | 100 (50 for indices created before 9.3) | dynamic | index | Limit on the number of nested type fields. | ↑ Nested fields create hidden documents, which are expensive to store and search.<br>↓ Mappings are rejected. | WARNING / INFO | [Mapping limit settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit) |
| `index.mapping.nested_objects.limit` | 10000 | dynamic | index | Limit on the number of nested objects per document. | ↑ A single document can expand into tens of thousands of hidden documents and take most of the heap and disk.<br>↓ Indexing is rejected. | WARNING / INFO | [Mapping limit settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit) |
| `index.mapping.total_fields.limit` | 1000 | dynamic | index | Maximum number of fields per index (guards against mapping explosion). | ↑ More fields mean more cluster state and heap usage and more master load (a sign of mapping explosion).<br>↓ Indexing fails when a new field arrives. | WARNING / INFO | [Mapping limit settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit) |
| `index.max_docvalue_fields_search` | 100 | dynamic | index | Maximum number of docvalue_fields per request. | ↑ Response generation costs more.<br>↓ Those requests are rejected. | INFO / INFO | [Index modules (index settings)](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) |
| `index.max_inner_result_window` | 100 | dynamic | index | Maximum value of from + size for inner_hits and top_hits. | ↑ Aggregation responses get larger and heap usage increases.<br>↓ Those queries are rejected. | INFO / INFO | [Index modules (index settings)](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) |
| `index.max_ngram_diff` | 1 | dynamic | index | Allowed difference between min and max for the ngram tokenizer. | ↑ The number of tokens grows sharply, which strongly affects index size and speed.<br>↓ Analyzer definitions are rejected. | INFO / INFO | [Index modules (index settings)](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) |
| `index.max_refresh_listeners` | 1000 (from the Elasticsearch source; not in the docs) | dynamic | index | Maximum number of waiters for refresh=wait_for. | ↑ Waiting requests use more heap.<br>↓ Requests over the limit force a refresh. | INFO / INFO | [Index modules (index settings)](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) |
| `index.max_regex_length` | 1000 | dynamic | index | Maximum length of a regexp query. | ↑ Complex regular expressions can take most of the CPU.<br>↓ Those queries are rejected. | INFO / INFO | [Index modules (index settings)](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) |
| `index.max_result_window` | 10000 | dynamic | index | Maximum value of from + size. | ↑ Deep paging is allowed. Each shard collects from+size hits, so heap usage grows with page depth.<br>↓ Deep page requests are rejected. | WARNING / INFO | [Index modules (index settings)](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) |
| `index.max_script_fields` | 32 | dynamic | index | Maximum number of script_fields per request. | ↑ Search CPU usage increases.<br>↓ Those requests are rejected. | INFO / INFO | [Index modules (index settings)](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) |
| `index.max_shingle_diff` | 3 | dynamic | index | Allowed difference between min and max for the shingle filter. | ↑ The number of tokens grows sharply.<br>↓ Analyzer definitions are rejected. | INFO / INFO | [Index modules (index settings)](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) |
| `index.max_terms_count` | 65536 | dynamic | index | Maximum number of terms in a terms query. | ↑ Large terms queries use a lot of CPU and heap.<br>↓ Those queries are rejected. | INFO / INFO | [Index modules (index settings)](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) |
| `index.merge.policy.floor_segment` | 16mb (2mb before 9.5) (from the Elasticsearch source; not in the docs) | dynamic | index | Segments smaller than this are treated as this size when merges are chosen. | ↑ Small segments are merged sooner; fewer segments but more merge I/O.<br>↓ Small segments pile up and search visits more segments. | INFO / INFO | [Merge settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/merge) |
| `index.merge.policy.max_merge_at_once` | 16 (10 before 9.5) (from the Elasticsearch source; not in the docs) | dynamic | index | Maximum number of segments merged in one merge (tiered merge policy; time-based indices ignore it). | ↑ Larger merges in fewer rounds; each merge does more I/O.<br>↓ More, smaller merges; segment count goes down more slowly. | INFO / INFO | [Merge settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/merge) |
| `index.merge.policy.max_merged_segment` | 5gb (100gb from 8.8 for time-based indices, whose mapping has an indexed @timestamp date field) (from the Elasticsearch source; not in the docs) | dynamic | index | Maximum size of a segment produced by a merge. | ↑ Fewer segments make search faster (kNN in particular), but each merge does more I/O.<br>↓ Segments pile up and search gets slower. | INFO / INFO | [Merge settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/merge) |
| `index.merge.policy.segments_per_tier` | 8 (10 before 9.5) (from the Elasticsearch source; not in the docs) | dynamic | index | Number of segments allowed per tier (tiered merge policy; time-based indices use a log byte size policy that ignores it). | ↑ Fewer merges, but more segments.<br>↓ Merges run more often and I/O increases. | INFO / INFO | [Merge settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/merge) |
| `index.number_of_replicas` | 1 | dynamic | index | Number of replicas per shard. | ↑ Availability and search throughput increase, but disk and indexing cost grow in proportion to the replica count.<br>↓ With 0, the failure of a single node can lose data. | INFO / WARNING | [Index modules (index settings)](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) |
| `index.queries.cache.enabled` | true | static | index | Use of the node query (filter) cache. | With false, repeated filters are recomputed every time. | INFO | [Node query cache settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/node-query-cache-settings) |
| `index.refresh_interval` | 1s (search idle applies when not set) | dynamic | index | How often new documents become visible to search. | ↑ Indexing throughput increases and merge load decreases, but documents become searchable later. -1 stops refresh.<br>↓ Segments are created more often, which increases CPU and merge load. Setting it explicitly turns off the search idle optimization. | INFO / INFO | [Index modules (index settings)](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) |
| `index.requests.cache.enable` | true | dynamic | index | Use of the shard request cache. | With false, repeated aggregations are recomputed every time. | INFO | [The shard request cache](https://www.elastic.co/docs/deploy-manage/distributed-architecture/shard-request-cache) |
| `index.routing.allocation.total_shards_per_node` | -1 | dynamic | index | Upper limit on the number of shards of this index per node (prevents hot spots). | ↓ If it is too small, shards have nowhere to go when a node fails and stay unassigned. | - / WARNING | [Total shards per node](https://www.elastic.co/docs/reference/elasticsearch/index-settings/total-shards-per-node) |
| `index.search.idle.after` | 30s | dynamic | index | How long without searches before periodic refresh is skipped. | ↑ The benefit of skipping refresh starts later.<br>↓ Search idle starts sooner, so an occasional first search has to wait for a refresh. | INFO / INFO | [Index modules (index settings)](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) |
| `index.translog.durability` | request | dynamic | index | Whether the translog is fsynced on every request (request) or periodically (async). | With async, indexing is faster, but an unclean node shutdown can lose acknowledged writes from the last sync_interval. | WARNING | [Translog settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/translog) |
| `index.translog.sync_interval` | 5s | dynamic | index | Translog fsync interval in async mode. | ↑ The window in which data can be lost in async mode gets longer.<br>↓ fsync runs more often. | INFO / INFO | [Translog settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/translog) |
| `index.unassigned.node_left.delayed_timeout` | 1m | dynamic | index | How long replica reallocation is delayed after a node leaves. | ↑ The cluster stays yellow longer while waiting for the node to come back, but unnecessary re-replication is reduced.<br>↓ Even a brief restart starts full re-replication (0 means immediately). | INFO / WARNING | [Delaying allocation when a node leaves](https://www.elastic.co/docs/deploy-manage/distributed-architecture/shard-allocation-relocation-recovery/delaying-allocation-when-node-leaves) |
| `indices.breaker.fielddata.limit` | 40% | dynamic | cluster | Limit for loading fielddata (relative to heap). | ↑ Aggregations on text fields and similar operations eat into heap and increase GC pressure.<br>↓ Aggregations are rejected sooner. | WARNING / INFO | [Circuit breaker settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings) |
| `indices.breaker.request.limit` | 60% | dynamic | cluster | Memory limit per request (for aggregations and so on). | ↑ A large aggregation can take most of the heap.<br>↓ Aggregations are rejected sooner. | WARNING / INFO | [Circuit breaker settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings) |
| `indices.breaker.total.limit` | 95% (70% when indices.breaker.total.use_real_memory is false) | dynamic | cluster | Parent breaker limit (95% when use_real_memory=true, 70% when false). | ↑ Requests are accepted until just before OOM, which raises the risk that the node dies with OutOfMemoryError.<br>↓ Even normal requests are rejected with CircuitBreakingException. | WARNING / INFO | [Circuit breaker settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings) |
| `indices.breaker.total.use_real_memory` | true | dynamic | node | The parent breaker decides based on actual heap usage (dynamic from 8.1, static before). | With false, it uses estimates (default limit 70%), which can diverge from actual heap usage. | WARNING | [Circuit breaker settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings) |
| `indices.fielddata.cache.size` | unbounded | static | node | Upper limit of the fielddata cache (unlimited by default; the effective limit is the fielddata breaker). | With a limit, evictions occur and those aggregations reload fielddata every time. | INFO | [Field data cache settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/field-data-cache-settings) |
| `indices.lifecycle.poll_interval` | 10m | dynamic | cluster | How often ILM conditions are checked. | ↑ Rollover and deletion run late, so shard sizes and disk usage grow beyond plan.<br>↓ Master load increases. Do not lower it except for testing. | INFO / WARNING | [Index lifecycle management settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/index-lifecycle-management-settings) |
| `indices.memory.index_buffer_size` | 10% | static | node | Indexing buffer (relative to heap), shared by the shards that are being written to. | ↑ Bulk indexing is more efficient, but less heap is left for search and aggregations.<br>↓ Flushes become more frequent and small segments increase. | INFO / INFO | [Indexing buffer settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/indexing-buffer-settings) |
| `indices.queries.cache.size` | 10% | static | node | Size of the node query (filter) cache (relative to heap). | ↑ More heap stays occupied, which increases GC pressure.<br>↓ The filter cache hit rate drops. | INFO / INFO | [Node query cache settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/node-query-cache-settings) |
| `indices.recovery.max_bytes_per_sec` | 40mb (dedicated cold/frozen nodes: 40mb to 250mb by total memory) | dynamic | cluster | Recovery bandwidth limit per node (dedicated cold/frozen nodes get a value calculated automatically from memory). | ↑ Recovery is faster, but recovery traffic can take I/O away from the service.<br>↓ Recovery after a node replacement or restart is slower, so the cluster stays yellow longer. | INFO / WARNING | [Index recovery settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/index-recovery-settings) |
| `indices.requests.cache.size` | 1% | static | node | Size of the shard request cache (relative to heap). | ↑ More heap stays occupied.<br>↓ The aggregation result cache helps less. | INFO / INFO | [Shard request cache settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/shard-request-cache-settings) |
| `ingest.geoip.downloader.enabled` | true | dynamic | cluster | Automatic download of the GeoIP database. | false is normal in an air-gapped environment. In that case you must distribute the database manually for the geoip processor to work. | - | [GeoIP processor](https://www.elastic.co/docs/reference/enrich-processor/geoip-processor) |
| `ingest.pipeline.max_pipeline_size` | 1mb | dynamic | cluster | Maximum serialized size of one pipeline. | Applies on creation and update. The raw request body is also checked against this limit. | - | [Ingest settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/ingest-settings) |
| `ingest.pipeline.max_pipelines` | 10000 | dynamic | cluster | Maximum number of ingest pipelines. | A lower limit restricts new pipelines. Existing pipelines continue to run. | - | [Ingest settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/ingest-settings) |
| `ingest.pipeline.max_total_metadata_size` | 25mb | dynamic | cluster | Maximum combined size of serialized pipelines. | Restricts changes that increase total size. Replacements of equal or smaller size can still pass this limit. | - | [Ingest settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/ingest-settings) |
| `logger.level` | INFO (from the Elasticsearch source; not in the docs) | static | node | Root log level read at startup (node setting). | Changing it needs a restart. To change the root level at runtime, set logger._root through the cluster settings API. | INFO | [Miscellaneous cluster settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/miscellaneous-cluster-settings) |
| `network.breaker.inflight_requests.limit` | 100% | dynamic | cluster | Size limit for in-flight requests (transport/HTTP). | ↑ Large bulk requests arriving together can spike heap.<br>↓ Large requests are rejected. | WARNING / INFO | [Circuit breaker settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings) |
| `node.processors` | Number of available processors (automatic) | static | node | Number of CPUs that ES sees (the basis for thread pool sizing). | Setting it too high creates too many threads, and too low leaves CPU unused. Use it to match the CPU limit in a container. | INFO | [Thread pool settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/thread-pool-settings) |
| `node.store.allow_mmap` | true | static | node | Use of mmap for Lucene files. | With false, files are read through NIO instead of mmap, which can reduce search performance (for environments that cannot raise vm.max_map_count). | INFO | [Store (index settings)](https://www.elastic.co/docs/reference/elasticsearch/index-settings/store) |
| `script.max_compilations_rate` | 150/5m | dynamic | cluster | Rate limit for script compilation. | Raising it hides misuse (sending a different script each time instead of using params) and increases CPU and memory load. | INFO | [Circuit breaker settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings) |
| `search.allow_expensive_queries` | true | dynamic | cluster | Whether expensive queries such as script, wildcard, regexp, and fuzzy are allowed. | With false, those queries are rejected (as a protection). Some Kibana features can be affected. | INFO | [Query DSL](https://www.elastic.co/docs/reference/query-languages/querydsl) |
| `search.default_search_timeout` | -1 | dynamic | cluster | Search timeout applied when the request has no timeout (-1 = unlimited). | A short value makes heavy queries end with partial results. With unlimited, a runaway query can hold resources indefinitely. | INFO | [The search API](https://www.elastic.co/docs/solutions/search/the-search-api) |
| `search.low_level_cancellation` | true (from the Elasticsearch source; not in the docs) | dynamic | cluster | Applies search cancellation requests quickly at segment level. | With false, a cancelled search stops late and uses resources longer. | INFO | [Search settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/search-settings) |
| `search.max_buckets` | 65536 | dynamic | cluster | Maximum number of aggregation buckets in a single response. | ↑ Large aggregations are allowed, which raises the risk of heap pressure on the coordinating node and circuit breaker trips.<br>↓ Existing dashboard aggregations can fail. | WARNING / INFO | [Search settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/search-settings) |
| `slm.retention_schedule` | 0 30 1 * * ? | dynamic | cluster | How often the SLM retention policy (deletion of old snapshots) runs. | The run time changes. If it is too infrequent, the snapshot repository grows beyond plan. | - | [Snapshot and restore settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/snapshot-restore-settings) |
| `thread_pool.search.queue_size` | Calculated automatically (9.0 and later: number of search threads x 1000; 8.x: 1000) | static | node | Queue size of the search thread pool. | ↑ Fewer rejections, but search latency and heap usage increase.<br>↓ Rejections start sooner. | WARNING / INFO | [Thread pool settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/thread-pool-settings) |
| `thread_pool.search.size` | int((cores x 3) / 2) + 1 (automatic) | static | node | Number of search threads. | Arbitrary changes cause CPU contention or lower throughput. | WARNING | [Thread pool settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/thread-pool-settings) |
| `thread_pool.write.queue_size` | 10000 (9.2+: max(10000, allocated processors x 750)) | static | node | Queue size of the write thread pool. | ↑ Fewer rejections, but requests wait longer in the queue, which adds latency and heap usage. It also hides the root cause (overload).<br>↓ Rejections (429) start sooner. | WARNING / INFO | [Thread pool settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/thread-pool-settings) |
| `thread_pool.write.size` | Number of CPU cores (automatic) | static | node | Number of write threads. | It cannot exceed allocated processors + 1 (a larger value is rejected at startup). Above the core count it only adds context switching. | WARNING | [Thread pool settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/thread-pool-settings) |
| `transport.compress` | indexing_data | static | node | What is compressed in node-to-node transport. | true compresses all transport and uses more CPU. false does not even compress indexing data, so network usage grows. | INFO | [Networking settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/networking-settings) |
| `xpack.mapping.synthetic_source_fallback_to_stored_source` | false (from the Elasticsearch source; not in the docs) | dynamic | cluster | Forces new indices that would use synthetic _source to use stored _source, regardless of license (operator setting). Without it, ES already falls back when the license does not allow synthetic _source. | true: indices that would use synthetic _source are created with stored _source. | - | [Miscellaneous cluster settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/miscellaneous-cluster-settings) |
| `xpack.ml.max_machine_memory_percent` | 30 | dynamic | cluster | Share of node memory that ML can use. | ↑ ML processes take memory away from the filesystem cache and other processes.<br>↓ ML jobs may fail to be allocated. | INFO / INFO | [Machine learning settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/machine-learning-settings) |
| `xpack.ml.max_model_memory_limit` | 0b | dynamic | cluster | Upper limit for the model_memory_limit of anomaly detection jobs and data frame analytics jobs (0 = no limit, or a limit calculated automatically when xpack.ml.use_auto_machine_memory_percent is true). | Jobs that ask for more memory than this cannot be created or updated. | - | [Machine learning settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/machine-learning-settings) |
| `xpack.ml.use_auto_machine_memory_percent` | false | dynamic | cluster | Whether ML sizes its memory from the node memory automatically (operator setting on Elastic Cloud). | true: ML memory follows the node size instead of xpack.ml.max_machine_memory_percent. | - | [Machine learning settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/machine-learning-settings) |
| `xpack.monitoring.collection.enabled` | false | dynamic | cluster | Legacy internal monitoring collection. Deprecated; the monitoring plugin is removed in 10.0. | With true, monitoring data is indexed into the cluster itself, which adds load. Use a separate cluster for production monitoring. | INFO | [Monitoring settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/monitoring-settings) |
| `cluster.routing.allocation.exclude.*` | (none) | dynamic | cluster | Moves shards off the specified nodes (by name, IP, host, or attribute). | No shards are placed on those nodes. If you do not remove the setting after maintenance, shards pile up on other nodes even though capacity is free. | WARNING | [Cluster-level shard allocation and routing](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) |
| `cluster.routing.allocation.include.*` | (none) | dynamic | cluster | Allows shard placement only on the specified nodes. | Shards are not placed on nodes that do not match, which can cause uneven distribution or unassigned shards. | WARNING | [Cluster-level shard allocation and routing](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) |
| `cluster.routing.allocation.require.*` | (none) | dynamic | cluster | Places shards only on nodes that meet all the specified conditions. | If too few nodes meet the conditions, shards stay unassigned. | WARNING | [Cluster-level shard allocation and routing](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) |
| `logger.*` | INFO (default per logger) | dynamic | cluster | Logger level. | Raising it to DEBUG/TRACE sharply increases log volume and affects disk, I/O, and performance. Set it back to null after the investigation. | INFO | [Miscellaneous cluster settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/miscellaneous-cluster-settings) |

## All thresholds

`[Official]` marks a number taken from the official documentation, `[Tool]` a value chosen by this tool. Entries without a note are tool judgments.

| Key | Default | Description |
| --- | --- | --- |
| `heap_used_pct_warn` | 75 | [Official] JVM memory pressure (old gen used / max) shown red on Elastic Cloud |
| `heap_used_pct_crit` | 85 | [Official] JVM memory pressure to act on (high JVM memory pressure guide) |
| `heap_max_bytes_crit` | 30GiB | [Official] Compressed oops boundary can be as high as about 30GB (used when the JVM flag is missing) |
| `heap_oops_safe_bytes` | 26GiB | [Official] 26GB is safe on most systems (used when the JVM flag is missing) |
| `heap_vs_ram_pct_warn` | 50 | [Official] Heap <= 50% of total memory |
| `heap_vs_ram_tolerance_pct` | 2 | [Tool] Tolerance for rounding and adjusted_total error |
| `old_gc_time_ratio_warn` | 0.02 | [Tool] Cumulative old GC time / uptime |
| `old_gc_time_ratio_crit` | 0.05 | [Tool] Cumulative old GC time / uptime |
| `young_gc_time_ratio_warn` | 0.05 | [Tool] Cumulative young GC time / uptime |
| `old_gc_per_hour_warn` | 6 | [Tool] Old GC count per hour |
| `old_gc_per_hour_crit` | 30 | [Tool] Old GC count per hour |
| `load_per_cpu_warn` | 1.0 | [Tool] load15 / CPU cores |
| `load_per_cpu_crit` | 1.5 | [Tool] load15 / CPU cores |
| `fd_used_pct_warn` | 70 | [Tool] Open files / maximum (official minimum limit is 65,535) |
| `cgroup_throttle_ratio_warn` | 0.01 | [Tool] throttled / elapsed periods |
| `cgroup_throttle_ratio_crit` | 0.05 | [Tool] throttled / elapsed periods |
| `dedicated_master_data_nodes` | 10 | [Tool] Field guideline: data node count from which dedicated masters are expected |
| `uptime_short_hours` | 6 | [Tool] Treats the node as recently restarted |
| `node_compare_min_uptime_hours` | 24 | [Tool] Nodes up for less than this are left out of node-to-node comparisons |
| `disk_watermark_low_default` | 85% | [Official] ES default (used only when no settings file is present) |
| `disk_watermark_high_default` | 90% | [Official] ES default (used only when no settings file is present) |
| `disk_watermark_flood_default` | 95% | [Official] ES default (used only when no settings file is present) |
| `disk_watermark_flood_frozen_default` | 95% | [Official] Flood stage for frozen-only nodes |
| `disk_watermark_flood_frozen_headroom_default` | 20GB | [Official] Frozen flood max_headroom |
| `disk_imbalance_pct_warn` | 15 | [Tool] Disk usage spread between nodes (percentage points) |
| `disk_low_margin_pct` | 10 | [Tool] Percentage points left before the effective low watermark |
| `rejected_crit` | 1,000 | [Tool] Total cumulative rejections |
| `frozen_cache_turnover_per_day` | 1.0 | Frozen shared cache evictions per day, as a multiple of the cache region count, that counts as excessive turnover (FRZ-001) |
| `shard_balance_min_diff` | 10 | Minimum difference in shard count between nodes of the same tier before the spread is reported (SHD-006) |
| `breaker_tripped_warn` | 1 | [Tool] Breaker trip count (1 = any history) |
| `breaker_delta_crit` | 10 | [Tool] Breaker trips between two bundles that make DIF-007 Critical |
| `breaker_used_pct_warn` | 70 | Circuit breaker estimated size / limit (%) that counts as high usage (request, fielddata, in_flight_requests and others) |
| `shards_per_gb_heap_warn` | 20 | [Official] 20 shards per 1GB of heap (versions before 8.3 only) |
| `shards_per_gb_heap_crit` | 30 | [Tool] Versions before 8.3 only |
| `max_shards_per_node_headroom_pct_warn` | 80 | [Tool] Usage against cluster.max_shards_per_node |
| `max_shards_per_node_crit_pct` | 95 | [Tool] Usage against cluster.max_shards_per_node that becomes Critical |
| `shard_size_gb_warn` | 50 | [Official] Shards of 10-50GB |
| `shard_size_gb_crit` | 200 | [Tool] Upper bound based on recovery time |
| `small_shard_mb` | 1,024 | [Tool] Small shard threshold |
| `small_shard_count_warn` | 50 | [Tool] |
| `small_shard_ratio_warn` | 0.5 | [Tool] |
| `deleted_docs_ratio_warn` | 0.25 | [Tool] |
| `segments_per_shard_warn` | 50 | [Tool] |
| `merge_throttle_ratio_warn` | 0.05 | [Tool] |
| `search_latency_ms_warn` | 200 | [Tool] Average query latency per index |
| `search_latency_ms_crit` | 1,000 | [Tool] Average query latency per index |
| `index_latency_ms_warn` | 50 | [Tool] Average indexing time per document |
| `index_latency_ms_crit` | 200 | [Tool] Average indexing time per document |
| `min_query_total_for_latency` | 100 | [Tool] Indices with too few samples are not rated |
| `fielddata_heap_pct_warn` | 10 | [Tool] fielddata / heap |
| `pending_tasks_warn` | 10 | [Tool] |
| `pending_tasks_crit` | 100 | [Tool] |
| `max_task_wait_ms_warn` | 30,000 | [Tool] |
| `long_running_task_ms_warn` | 300,000 | [Tool] 5 minutes |
| `license_expiry_days_warn` | 90 | [Tool] |
| `license_expiry_days_crit` | 30 | [Tool] |
| `cert_expiry_days_warn` | 90 | [Tool] |
| `cert_expiry_days_crit` | 30 | [Tool] |
| `snapshot_age_hours_warn` | 36 | [Tool] Age of the latest snapshot |
| `snapshot_age_hours_crit` | 168 | [Tool] 7 days |
| `snapshot_failed_warn` | 1 | [Tool] |
| `ingest_failed_warn` | 1 | [Tool] |
| `hot_thread_pct_warn` | 50 | [Tool] CPU% of a single thread |
| `log_scan_bytes` | 8MiB | [Tool] Bytes scanned per log file (from the end) |
| `docs_per_shard_warn` | 200,000,000 | [Official] Fewer than 200 million documents per shard recommended |
| `flush_avg_ms_info` | 800 | [Tool] Field baseline: average flush time per flush |
| `flush_avg_ms_warn` | 1,200 | [Tool] Field baseline |
| `refresh_avg_ms_info` | 40 | [Tool] Field baseline: average refresh time per refresh |
| `refresh_avg_ms_warn` | 70 | [Tool] Field baseline |
| `merge_avg_ms_info` | 20,000 | [Tool] Field baseline: average merge time per merge |
| `merge_avg_ms_warn` | 40,000 | [Tool] Field baseline |
| `write_latency_min_ops` | 100 | [Tool] Minimum flushes/refreshes/merges before a node average is rated |
| `load_host_cpu_pct_max` | 50 | [Tool] Container nodes below this CPU percentage are not rated on load average (it is the host's) |
| `write_node_index_share_min` | 0.1 | [Tool] A node indexes if its index_total is this share of the busiest node |
| `write_shard_skew_warn` | 0.5 | [Tool] (max - min) / average of write-target shards per node in a tier |
| `write_shard_skew_min` | 3 | [Tool] Minimum difference in write-target shards before it is reported |
| `restart_share_warn` | 0.5 | [Tool] Share of nodes restarted within uptime_short_hours |
| `long_running_task_ms_high` | 3,600,000 | [Tool] 1 hour: long task becomes a Warning |
| `monitoring_task_ms_info` | 86,400,000 | [Tool] 24 hours: monitoring/internal tasks are reported only past this |
| `translog_flush_threshold_default` | 10gb | [Official] index.translog.flush_threshold_size default (8.8+) |
| `translog_flush_threshold_legacy` | 512mb | [Official] Default before 8.8 |
| `docs_rollover_overshoot_pct` | 5 | [Tool] Allowed overshoot of a rolled-over shard past 200M docs (ILM checks every poll_interval) |
| `docs_per_shard_crit` | 1,500,000,000 | [Tool] Alert when approaching the Lucene limit (2,147,483,519) |
| `indices_per_gb_master_heap` | 3,000 | [Official] 3000 indices per 1GB of master heap |
| `mapping_heap_pct_warn` | 50 | [Tool] Estimated mapping overhead / heap |
| `heap_baseline_bytes` | 512MiB | [Official] Extra 0.5GB margin in the field mapper estimate |
| `empty_index_count_warn` | 5 | [Tool] |
| `heavy_index_docs` | 10,000,000 | [Tool] Threshold for a heavily indexed index |
| `index_buffer_per_shard_warn` | 32MiB | [Tool] Per write-target shard (official upper bound is 512MB) |
| `open_contexts_warn` | 100 | [Tool] |
| `search_heavy_query_total` | 100,000 | [Tool] Threshold for a search-heavy index |
| `preload_index_count_warn` | 5 | [Tool] |
| `codec_check_min_bytes` | 50GiB | [Tool] |
| `vector_vs_fscache_pct_warn` | 60 | [Tool] Resident vector size / (RAM - heap) |
| `vector_dim_quantize_warn` | 384 | [Official] Quantization recommended for float vectors of 384 dimensions or more |
| `vector_segments_per_shard_warn` | 20 | [Tool] |
| `avg_doc_bytes_warn` | 1MiB | [Tool] Average document size of 1MB |
| `tier_cpu_pct_warn` | 75 | [Tool] CPU% at which a whole tier counts as saturated |
| `hotspot_heap_pct_gap` | 30 | [Tool] Heap spread between nodes (percentage points) |
| `hotspot_heap_pct_floor` | 70 | [Tool] Ignored if the maximum is below this |
| `hotspot_cpu_pct_floor` | 50 | [Tool] |
| `hotspot_disk_pct_floor` | 50 | [Tool] |
| `hotspot_cpu_pct_gap` | 40 | [Tool] |
| `workload_skew_ratio_warn` | 1.8 | [Tool] Busiest node / average |
| `query_failure_pct_warn` | 1 | [Tool] Query failures / queries (%) of a user index that counts as a problem (IDX-006) |
| `workload_skew_min_per_sec` | 10 | Minimum average operations per second per node in a tier before the indexing skew is rated (DIF-009) |
| `undesired_shards_warn` | 1 | [Tool] |
| `recovery_rate_low_bytes` | 40MiB | [Official] indices.recovery.max_bytes_per_sec at or below the 40mb default |
| `oversharding_floor_shard_gb` | 10 | [Official] Recommended lower bound per shard, 10GB |
| `oversharding_target_shard_gb` | 50 | [Official] Recommended upper bound per shard, 50GB (used for the recommended primary count) |
| `oversharding_excess_warn` | 20 | [Tool] Total number of shards that could be removed |
| `oversharding_excess_ratio_warn` | 0.1 | [Tool] Share of all shards |
| `oversharding_min_shards` | 20 | [Tool] Minimum sample size for the distribution rating |
| `oversharding_small_share_warn` | 0.8 | [Tool] Share of shards under 10GB |
| `oversharding_min_data_gb` | 100 | [Tool] Small clusters are not rated on distribution |
| `ds_min_backing_indices` | 5 | [Tool] Minimum backing index count for the data stream rating |
| `ds_small_backing_shard_gb` | 1 | [Tool] Median backing shard size threshold |
| `logsdb_shard_gb_high` | 30 | [Tool] Upper end of the logsdb shard range (official upper bound is 50GB) |
| `logsdb_shard_gb_low` | 10 | [Official] Lower end of the 10-50GB shard range |
| `logsdb_rows_max` | 100 | [Tool] Maximum indices listed in the logsdb shard size table |
| `nested_fields_near_limit_pct` | 80 | [Tool] Nested field count against nested_fields.limit |
| `mapping_fields_near_limit_pct` | 90 | [Tool] Field count against total_fields.limit |
| `ilm_rollover_max_shard_gb` | 50 | [Official] Recommended upper bound for shard size at rollover |
| `ilm_implicit_max_shard_docs` | 200,000,000 | [Official] Rollover always runs at 200M docs per shard; higher values have no effect |
| `forcemerge_free_space_factor` | 3 | [Official] max_num_segments=1 may need free space up to 3x the shard size |
| `forcemerge_stuck_hours` | 24 | [Tool] Time in the forcemerge action before it is reported |
| `disk_io_busy_pct_warn` | 60 | [Tool] Average disk utilization since startup |
| `search_expensive_share_warn` | 10 | [Tool] Share of expensive query types in all searches (%) |
| `search_pool_busy_share` | 0.8 | [Tool] Active search threads / pool size counted as busy |
| `search_io_cpu_pct_max` | 50 | [Tool] Busy search pool with node CPU below this suggests threads waiting |
| `ingest_fail_ratio_warn` | 0.01 | [Tool] Failed / processed documents of a pipeline |
| `hot_rolled_days_info` | 30 | [Tool] Days since rollover for an index still in the ILM hot phase |
| `cost_replicas_min` | 2 | [Tool] Replica count at which an index with no searches is listed |
| `tier_hot_used_pct` | 70 | [Tool] Hot tier disk usage at which colder tiers are compared |
| `tier_gap_pct` | 30 | [Tool] Disk usage gap (percentage points) between hot and a colder tier |
| `tier_idle_used_pct` | 20 | [Tool] Colder tier disk usage below this is reported as mostly empty |
| `size_idle_cpu_pct` | 20 | [Tool] Tier counts as having large headroom when every node is below this CPU% |
| `size_idle_load_per_cpu` | 0.3 | [Tool] ... and below this load15 per CPU |
| `size_idle_heap_pct` | 50 | [Tool] ... and below this heap% |
| `size_idle_disk_pct` | 30 | [Tool] ... and below this disk% (not used for frozen) |
| `ingest_window_days` | 7 | [Tool] Days of recent indices used to estimate daily ingest volume |
| `diff_min_hours_for_projection` | 1.0 | [Tool] No extrapolation for intervals shorter than this |
| `disk_projection_days_warn` | 30 | [Tool] |
| `node_change_noise_pct` | 5 | [Tool] Changes smaller than this percent are shown as unchanged in the per node comparison |
| `index_growth_min_bytes` | 1GiB | [Tool] |
| `top_n` | 15 | [Tool] Maximum rows in an evidence table |
| `eol_major_below` | 8 | [Tool] Majors below this trigger an old-version warning |
