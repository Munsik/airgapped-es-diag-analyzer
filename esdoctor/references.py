"""Offline reference index. 7.17 and 8.x paths checked in elastic/built-docs at
1dc2ecdce06ce70357f1f1d5ca9a9dc3837d38e2, html/en/elasticsearch/reference/{7.17,8.0..8.19}.
9.x guides are cumulative. @ denotes a v9 operation and $ a settings KB topic.
"""
from .settings_kb import DOCS

ROOT = "https://www.elastic.co/docs/"
TOPICS = {}
ARCHIVE = {}


def _register(slug, path, title, ids):
    if path.startswith("$"):
        url = DOCS[path[1:]][1]
    elif path.startswith("@"):
        url = ROOT + "api/elasticsearch/v9/operation/operation-" + path[1:]
    else:
        url = ROOT + path
    ARCHIVE[url] = slug
    for key in ids.split():
        TOPICS.setdefault(key, []).append((title, url))


_register("-", "release-notes/elasticsearch/known-issues", "Elasticsearch known issues", "")
_register("-", "deploy-manage/monitor/stack-monitoring/ece-ech-stack-monitoring",
          "Monitoring and retention on ECH and ECE", "COST-004 OPS-007")
_register("-", "troubleshoot/monitoring/performance", "Cloud performance metrics", "OS-003")
_register("-", "deploy-manage/deploy/elastic-cloud/edit-stack-settings",
          "Edit Elastic Stack settings", "OS-002 CLU-011")
_register("cluster-health", "@cluster-health", "Get the cluster health status",
          "CLU-001 DIF-001")
_register("cluster-allocation-explain", "@cluster-allocation-explain", "Explain the shard allocations",
          "CLU-002 CLU-003")
_register("cluster-health", "@health-report", "Get the cluster health",
          "CLU-004")
_register("cluster-pending", "@cluster-pending-tasks", "Get the pending cluster tasks",
          "CLU-005")
_register("modules-node", "reference/elasticsearch/configuration-reference/node-settings", "Node settings",
          "CLU-006 CLU-007")
_register("cluster-nodes-info", "@nodes-info", "Get node information",
          "CLU-008 CLU-010 NODE-001 NODE-003 SET-004 SET-005 DIF-002 DIF-003")
_register("setup-upgrade", "get-started/versioning-availability", "Versioning and availability",
          "VER-001 CLU-009 DIF-012")
_register("cluster-update-settings", "$put", "Update the cluster settings",
          "CLU-011 CLU-012 CLU-013 CLU-014 SET-001 SET-002 SET-003")
_register("modules-cluster", "$misc", "Miscellaneous cluster settings",
          "CLU-015")
_register("dangling-indices-list", "@dangling-indices-list-dangling-indices", "Get the dangling indices",
          "CLU-016")
_register("tasks", "@tasks-list", "Get all tasks",
          "CLU-017")
_register("modules-cluster", "$alloc", "Cluster-level shard allocation and routing settings",
          "COST-004 CLU-018 CLU-019 DISK-001 DISK-002 DISK-003 DISK-004 DISK-005 HOT-003 HOT-004 SHD-006")
_register("recovery", "$recovery", "Index recovery settings",
          "CLU-020 REC-001")
_register("delayed-allocation", "$delayed", "Delaying allocation when a node leaves",
          "CLU-021")
_register("voting-config-exclusions", "@cluster-post-voting-config-exclusions", "Update voting configuration exclusions",
          "CLU-022")
_register("cat-plugins", "@cat-plugins", "Get plugin information",
          "CLU-023")
_register("cluster-state", "deploy-manage/distributed-architecture/discovery-cluster-formation/cluster-state-overview", "Cluster state",
          "CLU-024")
_register("cluster-nodes-stats", "@nodes-stats", "Get node statistics",
          "JVM-001 JVM-005 OS-001 OS-002 OS-003 OS-004 OS-005 OS-006 OS-007 ING-001 ING-002 PERF-005 PERF-010 PERF-012 PERF-013 HOT-001 HOT-002 HOT-005 DISK-008 DIF-006 DIF-008 DIF-009 DIF-014")
_register("jvm-options", "reference/elasticsearch/jvm-settings", "JVM settings",
          "JVM-002 JVM-003 JVM-004")
_register("modules-threadpool", "$tp", "Thread pool settings",
          "TP-001 TP-002 DIF-004 DIF-005")
_register("circuit-breaker", "$breaker", "Circuit breaker settings",
          "BRK-001 BRK-002 DIF-007")
_register("index-modules-indexing-pressure", "reference/elasticsearch/index-settings/pressure", "Indexing pressure settings",
          "IP-001")
_register("modules-fielddata", "$fdcache", "Field data cache settings",
          "FD-001 FD-002")
_register("important-settings", "deploy-manage/deploy/self-managed/important-settings-configuration", "Important Elasticsearch settings",
          "CFG-001 CFG-002 CFG-003 CFG-004 CFG-005 CFG-006 CFG-007 CFG-008 CFG-009")
_register("size-your-shards", "$shards", "Size your Elasticsearch shards",
          "SHD-001 SHD-002 SHD-003 SHD-004 SHD-005 SHD-007 SHD-008 SHD-009 SHD-010 SHD-011 SHD-013 SHD-014 SHD-015 OVS-001 OVS-002 OVS-003")
_register("allocation-total-shards", "$total_shards", "Total shards per node",
          "SHD-012")
_register("cat-shards", "@cat-shards", "Get shard information",
          "SHD-016")
_register("index-modules", "$index", "General index settings",
          "IDX-001 IDX-002 IDX-007 GEN-001 COST-002 DISK-006 SHD-004 SHD-011 OVS-003")
_register("indices-stats", "@indices-stats", "Get index statistics",
          "IDX-003 IDX-004 IDX-005 IDX-006 IDX-014 PERF-001 PERF-002 PERF-003 PERF-007 PERF-011 DIF-010 DIF-011")
_register("index-modules-blocks", "$blocks", "Index blocks",
          "IDX-008 IDX-011")
_register("data-tiers", "manage-data/lifecycle/data-tiers", "Elasticsearch data tiers: hot, warm, cold, and frozen storage explained",
          "IDX-009 COST-001 COST-003 COST-004 COST-005 COST-006")
_register("indices-get-data-stream", "@indices-get-data-stream", "Get data streams",
          "IDX-010")
_register("indices-shards-stores", "@indices-shard-stores", "Get index shard stores",
          "IDX-012")
_register("indices-get-data-stream", "manage-data/data-store/data-streams/logs-data-stream", "Logs data streams",
          "IDX-013")
_register("index-modules-translog", "$translog", "Translog settings",
          "IDX-015")
_register("-", "release-notes/elasticsearch/deprecations", "Elasticsearch deprecations",
          "IDX-016 SNP-008")
_register("mapping-settings-limit", "$maplimit", "Mapping limit settings",
          "MAP-001 MAP-002 MAP-004 MAP-006")
_register("indices-get-mapping", "@indices-get-mapping", "Get mapping definitions",
          "MAP-005")
_register("indices-get-template", "@indices-get-index-template", "Get index templates",
          "MAP-003 TPL-001")
_register("indexing-buffer", "$buffer", "Indexing buffer settings",
          "PERF-004")
_register("search-settings", "$search", "Search settings",
          "PERF-006")
_register("index-modules-store", "$store", "Index store settings",
          "PERF-008 PERF-009")
_register("mapping-source-field", "reference/elasticsearch/mapping-reference/mapping-source-field", "_source field",
          "DISK-007")
_register("modules-network", "$net", "Networking settings",
          "GEN-002 GEN-003")
_register("dense-vector", "reference/elasticsearch/mapping-reference/dense-vector", "Dense vector field type",
          "VEC-001 VEC-002 VEC-003 VEC-004 VEC-005")
_register("get-license", "@license-get", "Get license information",
          "LIC-001")
_register("snapshot-restore", "deploy-manage/tools/snapshot-and-restore", "Snapshot and restore",
          "SNP-001 SNP-002 SNP-003 SNP-004 SNP-005 SNP-006 SNP-007")
_register("ilm-get-status", "@ilm-get-status", "Get the ILM status",
          "ILM-001")
_register("ilm-explain-lifecycle", "@ilm-explain-lifecycle", "Explain the lifecycle state",
          "ILM-002 ILM-003")
_register("ilm-rollover", "reference/elasticsearch/index-lifecycle-actions/ilm-rollover", "Rollover",
          "ILM-004 ILM-005 ILM-006 ILM-007")
_register("ilm-forcemerge", "reference/elasticsearch/index-lifecycle-actions/ilm-forcemerge", "Force merge",
          "ILM-008 ILM-009")
_register("-", "$minimum", "Minimum lifecycles for time series data stream",
          "ILM-010")
_register("-", "$ingest", "Ingest settings",
          "ING-003")
_register("ml-get-job-stats", "@ml-get-job-stats", "Get anomaly detection job stats",
          "ML-001")
_register("get-transform-stats", "@transform-get-transform-stats", "Get transform stats",
          "ML-002")
_register("get-trained-models-stats", "@ml-get-trained-models-stats", "Get trained models usage info",
          "ML-003")
_register("security-api-ssl", "@ssl-certificates", "Get SSL certificates",
          "SEC-001")
_register("security-settings", "reference/elasticsearch/configuration-reference/security-settings", "Security settings",
          "SEC-002")
_register("geoip-stats-api", "@ingest-geo-ip-stats", "Get GeoIP statistics",
          "OPS-001")
_register("ccr-get-stats", "@ccr-stats", "Get cross-cluster replication stats",
          "OPS-002")
_register("cluster-remote-info", "@cluster-remote-info", "Get remote cluster information",
          "OPS-003")
_register("autoscaling-get-autoscaling-capacity", "deploy-manage/autoscaling", "Autoscaling",
          "OPS-004")
_register("watcher-api-stats", "@watcher-stats", "Get Watcher statistics",
          "OPS-005")
_register("rollup-get-job", "@rollup-get-jobs", "Get rollup job information",
          "OPS-006")
_register("monitoring-settings", "$monitoring", "Monitoring settings",
          "OPS-007")
_register("cluster-nodes-hot-threads", "@nodes-hot-threads", "Get the hot threads for nodes",
          "RT-001")
_register("logging", "deploy-manage/monitor/logging-configuration", "Operational logging",
          "LOG-000 LOG-001")
_register("vm-max-map-count", "deploy-manage/deploy/self-managed/vm-max-map-count", "Increase virtual memory",
          "SYS-001")
_register("setup-configuration-memory", "$memory", "Disable swapping",
          "SYS-002 SYS-004")
_register("bootstrap-checks", "deploy-manage/deploy/self-managed/bootstrap-checks", "Bootstrap checks",
          "SYS-003")
_register("indices-get-settings", "@indices-get-settings", "Get index settings",
          "SET-006")
_register("get-shutdown", "deploy-manage/maintenance/add-and-remove-elasticsearch-nodes", "Add and remove Elasticsearch nodes on self-managed clusters",
          "SHUT-001")
_register("searchable-snapshots-api-cache-stats", "@searchable-snapshots-cache-stats", "Get cache statistics",
          "FRZ-001 FRZ-002")
_register("cluster-stats", "@info", "Get cluster info",
          "DIF-013")
_register("settings", "$stack", "Elastic Stack settings",
          "")
_register("query-cache", "$qcache", "Node query cache settings",
          "")
_register("index-management-settings", "$idxmgmt", "Index management settings",
          "CLU-011")
_register("search-shard-routing", "$ars", "Search shard routing",
          "")
_register("query-dsl", "$querydsl", "Query DSL reference",
          "")
_register("search-search", "$searchapi", "The _search API",
          "")
_register("ilm-settings", "$ilm", "Index lifecycle management settings",
          "")
_register("geoip-processor", "$geoip", "GeoIP processor",
          "")
_register("snapshot-settings", "$snapshot", "Snapshot and restore settings",
          "")
_register("ml-settings", "$ml", "Machine learning settings",
          "")
_register("shard-request-cache", "$reqcache_node", "Shard request cache settings",
          "")
_register("shard-request-cache", "$reqcache", "The shard request cache",
          "")
_register("index-modules-merge", "$merge", "Merge settings",
          "")
_register("rolling-upgrades", "deploy-manage/upgrade/deployment-or-cluster/elasticsearch", "Upgrade Elasticsearch",
          "CLU-008 VER-001")
_register("modules-discovery-quorums", "deploy-manage/distributed-architecture/discovery-cluster-formation/modules-discovery-quorums", "Quorum-based decision making",
          "CLU-006 CLU-007 CLU-022")
_register("slm-api-get-stats", "@slm-get-stats", "Get snapshot lifecycle management statistics",
          "SNP-005")
_register("slm-api-get-status", "@slm-get-status", "Get the snapshot lifecycle management status",
          "SNP-006")
_register("slm-api-get-policy", "@slm-get-lifecycle", "Get policy information",
          "SNP-007")
_register("file-descriptors", "deploy-manage/deploy/self-managed/file-descriptors", "Increase the file descriptor limit",
          "SYS-003")
_register("max-number-of-threads", "deploy-manage/deploy/self-managed/max-number-of-threads", "Increase the maximum number of threads",
          "SYS-003")
_register("ml-get-datafeed-stats", "@ml-get-datafeed-stats", "Get datafeed stats",
          "ML-001")
_register("vm-max-map-count", "deploy-manage/deploy/cloud-on-k8s/virtual-memory", "Virtual memory on ECK",
          "SYS-001")


# Preserve rule-specific reading in the matching pre-9 guide as well.
ARCHIVE.update({ROOT + path: slug for path, slug in {
    "reference/elasticsearch/rest-apis/paginate-search-results": "paginate-search-results",
    "deploy-manage/production-guidance/optimize-performance/search-speed": "tune-for-search-speed",
    "troubleshoot/elasticsearch/diagnose-unassigned-shards": "cluster-allocation-explain",
    "reference/elasticsearch/index-settings/sorting": "index-modules-index-sorting",
    "manage-data/data-store/templates": "index-templates",
    "troubleshoot/elasticsearch/troubleshooting-unbalanced-cluster": "modules-cluster",
    "api/elasticsearch/v9/operation/operation-indices-forcemerge": "indices-forcemerge",
    "manage-data/data-store/mapping": "mapping",
    "troubleshoot/elasticsearch/hotspotting": "cluster-nodes-stats",
    "reference/fleet/data-streams": "data-streams",
    "deploy-manage/tools/snapshot-and-restore/searchable-snapshots": "searchable-snapshots",
    "manage-data/lifecycle/index-lifecycle-management/index-lifecycle": "ilm-index-lifecycle",
    "deploy-manage/production-guidance/optimize-performance/approximate-knn-search": "knn-search",
    "reference/elasticsearch/mapping-reference/text#fielddata-mapping-param": "text",
    "deploy-manage/production-guidance/optimize-performance/indexing-speed": "tune-for-indexing-speed",
    "manage-data/data-store/data-streams/logs-data-stream-configure": "data-streams",
    "deploy-manage/distributed-architecture/clusters-nodes-shards": "cluster-stats",
    "deploy-manage/production-guidance": "general-recommendations",
    "deploy-manage/production-guidance/optimize-performance/disk-usage": "tune-for-disk-usage",
}.items()})


def references(ids, minors, extra=()):
    """One entry per URL. Never interpolate untrusted input into a link."""
    urls = {}
    entries = [item for fid in ids for item in TOPICS[fid.split(".")[0]]] + list(extra)
    if not minors:
        entries = TOPICS["VER-001"][:1] + entries
    for major, minor in minors or [(9, None)]:
        for title, url in entries:
            if major in (7, 8):
                slug = ARCHIVE.get(url)
                if not slug or slug == "-":
                    continue
                if major == 7 and slug == "knn-search":
                    slug = "dense-vector"
                if major == 8 and slug == "modules-cluster" and url == DOCS["misc"][1] and minor >= 5:
                    slug = "misc-cluster-settings"
                if major == 8 and url.endswith("operation-health-report") and minor >= 3:
                    slug = "health-api"
                if major == 8 and url.endswith("/logs-data-stream") and minor >= 15:
                    slug = "logs-data-stream"
                url = "https://www.elastic.co/guide/en/elasticsearch/reference/%d.%d/%s.html" % (major, minor, slug)
                title = "%d.%d · %s" % (major, minor, slug.replace("-", " "))
            elif url in ARCHIVE:
                title = "9.x · " + title
            else:
                continue
            urls.setdefault(url, title)
    return [(title, url) for url, title in urls.items()]
