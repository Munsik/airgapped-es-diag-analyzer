# -*- coding: utf-8 -*-
"""Rules based on bundle files that were not read before.

mapping.json (actual index mappings), ilm_policies.json, cluster_state.json (voting exclusions),
nodes_shutdown_status.json, shard_stores.json, remote_cluster_info.json,
searchable_snapshots_cache_stats.json, the script, ingest processors and discovery sections of nodes_stats,
nodes.json plugins, ML trained model deployments, watcher, autoscaling, rollup.
"""

import collections
import datetime
import re

from ..i18n import T, N_, tr
from ..model import Finding, Severity, table
from ..settings_kb import default_for
from ..util import dicts, dig, fmt_bytes, fmt_ms, fmt_num, is_network_fs, items, num, parse_bytes, strs

MAPC, OPS, CLU, PERF, VEC = "shard", "ops", "cluster", "perf", "vector"
D_MAP = ("Mapping limit settings",
         "https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit")
D_FD = ("fielddata mapping parameter",
        "https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/text#fielddata-mapping-param")
D_ILM = ("Rollover (ILM)",
         "https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-rollover")
D_SHARDS = ("Size your shards",
            "https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards")
D_VOTE = ("Voting configuration exclusions",
          "https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-cluster-post-voting-config-exclusions")
D_SHUT = ("Add and remove Elasticsearch nodes",
          "https://www.elastic.co/docs/deploy-manage/maintenance/add-and-remove-elasticsearch-nodes")
D_KNN = ("Tune approximate kNN search",
         "https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/approximate-knn-search")


# ------------------------------------------------------------------ Mappings
def _mappings(ctx):
    for name, summ in items(ctx.mapping_summary):
        if ctx.is_system_index(name) or not isinstance(summ, dict):
            continue
        yield name, summ


def _template_owner(ctx, index):
    """Who manages the index template of a data stream backing index: "fleet:<package>", "elastic", or "-"."""
    ds = ctx.data_stream_of(index)
    tname = (ds or {}).get("template") if ds else None
    if not tname:
        return "-"
    if getattr(ctx, "_tpl_meta", None) is None:
        ctx._tpl_meta = {}
        for t in dicts((ctx.index_templates or {}).get("index_templates")):
            ctx._tpl_meta[t.get("name")] = dig(t, "index_template", "_meta") or {}
    meta = ctx._tpl_meta.get(tname) or {}
    if not isinstance(meta, dict):
        return "-"
    pkg = dig(meta, "package", "name")
    if pkg:
        return "fleet:%s" % pkg
    if str(meta.get("managed")).lower() == "true" or meta.get("managed_by"):
        return "elastic"
    return "-"


def r_mapping_limits_actual(ctx):
    """Counts fields per index from the actual mappings in mapping.json, using the official counting method (each field, object, multi-field and runtime field counts as 1).

    Field count >= total_fields.limit × mapping_fields_near_limit_pct → Warning (MAP-004; Info only if every listed index has ignore_dynamic_beyond_limit=true,
    explicitly or by default: true for logsdb indices on recent index versions).
    Indices without ignore_dynamic_beyond_limit are listed first because they are the ones that can fail indexing; the table also shows
    who manages the data stream template (Fleet package or Elastic), since integration templates usually set the ignore option.
    Searchable snapshot mounts and rolled-over indices are skipped for MAP-004 because they receive no new fields (MAP-005 and MAP-006
    still cover mounts: sorting or aggregating them loads fielddata too). Runtime fields
    count toward the limit only from 8.5 (MappingLookup in the source).
    text field with fielddata=true → Warning (MAP-005). nested field count >= nested_fields.limit × nested_fields_near_limit_pct → Warning (MAP-006). The default limit is 100 for indices created on 9.3 or later and 50 before.
    """
    near, fd_rows, nest_rows = [], [], []
    ignored = 0
    for name, m in _mappings(ctx):
        mounted = ctx.is_searchable_snapshot(name)     # read-only: no new fields can arrive (MAP-004 only)
        total, nested, fielddata = m["total"], m["nested"], m["fielddata"]
        if (0, 0, 0) < ctx.version_tuple < (8, 5, 0):
            total -= m.get("runtime", 0)
        try:
            limit = int(ctx.index_setting(name, "index.mapping.total_fields.limit") or 1000)
        except (TypeError, ValueError):
            limit = 1000
        if limit > 0 and not mounted and not ctx.rolled_over(name) and total >= limit * ctx.t["mapping_fields_near_limit_pct"] / 100.0:
            raw = ctx.index_setting(name, "index.mapping.total_fields.ignore_dynamic_beyond_limit")
            if raw is None:
                raw = default_for("index.mapping.total_fields.ignore_dynamic_beyond_limit", ctx, index=name)
            if raw is None:
                ctx.uncertain_defaults.add((name, "index.mapping.total_fields.ignore_dynamic_beyond_limit"))
            ign = str(raw).lower() == "true"
            ignored += 1 if ign else 0
            near.append([name, fmt_num(total), fmt_num(limit), "%.0f%%" % (total * 100.0 / limit), "true" if ign else "false" if raw is not None else "-",
                         _template_owner(ctx, name)])
        for f in fielddata:
            fd_rows.append([name, f])
        if not nested:
            continue
        key = "index.mapping.nested_fields.limit"
        raw = ctx.index_setting(name, key)
        try:
            nlimit = int(str(raw if raw is not None else default_for(key, ctx, index=name)))
        except (TypeError, ValueError):
            ctx.uncertain_defaults.add((name, key))
            continue
        if nlimit > 0 and nested >= nlimit * ctx.t["nested_fields_near_limit_pct"] / 100.0:
            nest_rows.append([name, nested, nlimit])
    out = []
    if near:
        near.sort(key=lambda r: (r[4] == "true", -float(r[3].rstrip("%"))))
        out.append(Finding(
            "MAP-004", MAPC, Severity.INFO if ignored == len(near) else Severity.WARNING,
            T("rules.deep.r_mapping_limits_actual.01"),
            observed=T("rules.deep.r_mapping_limits_actual.02")
                     % (ctx.t["mapping_fields_near_limit_pct"], len(near), ignored),
            impact=T("rules.deep.r_mapping_limits_actual.03"),
            recommend=T("rules.deep.r_mapping_limits_actual.04"),
            evidence=table(["index", T("rules.deep.r_mapping_limits_actual.05"), T("rules.deep.r_mapping_limits_actual.06"), T("rules.deep.r_mapping_limits_actual.07"), "ignore_dynamic_beyond_limit", "template _meta"], near[: ctx.t["top_n"]]),
            refs=[D_MAP], source="mapping.json / settings.json"))
    if fd_rows:
        out.append(Finding(
            "MAP-005", MAPC, Severity.WARNING, T("rules.deep.r_mapping_limits_actual.08"),
            observed=T("rules.deep.r_mapping_limits_actual.09") % len(fd_rows),
            impact=T("rules.deep.r_mapping_limits_actual.10"),
            recommend=T("rules.deep.r_mapping_limits_actual.11"),
            evidence=table(["index", "field"], fd_rows[: ctx.t["top_n"]]),
            refs=[D_FD], source="mapping.json"))
    if nest_rows:
        out.append(Finding(
            "MAP-006", MAPC, Severity.WARNING, T("rules.deep.r_mapping_limits_actual.12"),
            observed=T("rules.deep.r_mapping_limits_actual.13") % (len(nest_rows), ctx.t["nested_fields_near_limit_pct"]),
            impact=T("rules.deep.r_mapping_limits_actual.14"),
            recommend=T("rules.deep.r_mapping_limits_actual.15"),
            evidence=table(["index", T("rules.deep.r_mapping_limits_actual.16"), T("rules.deep.r_mapping_limits_actual.06")], nest_rows[: ctx.t["top_n"]]),
            refs=[D_MAP], source="mapping.json / settings.json"))
    return out


def r_vector_mapping_actual(ctx):
    """Finds high-dimension float dense_vector fields in the actual index mappings that explicitly use a non-quantized type (hnsw, flat) (VEC-005, Warning).

    A missing index_options is also non-quantized for indices created before 8.14 (index version 8_505_0_00), so those fields are included.
    Fields with index: false have no HNSW graph and are skipped, as are fields without the index parameter on indices created before 8.11
    (index version 8_500_0_00), where dense_vector was not indexed by default. Below 8.12 no quantized type exists, so nothing is rated.
    This backs up the template-based rule (VEC-002) with the actual indices.
    """
    if (0, 0, 0) < ctx.version_tuple < (8, 12, 0):
        return []
    rows = []
    for name, m in _mappings(ctx):
        try:
            created = int(str(ctx.index_setting(name, "index.version.created")))
        except (TypeError, ValueError):
            created = None
        known = created is not None and 1000000 <= created < 10000000
        quant_default = known and created >= 8505000
        indexed_default = known and created >= 8500000
        for field, f in m["vectors"]:
            idx = f.get("index")
            if str(idx).lower() == "false":
                continue
            if not known and (idx is None or not dig(f, "index_options", "type")):
                ctx.uncertain_defaults.add((name, "dense_vector.index_options"))
                continue
            if idx is None and not indexed_default:
                continue
            try:
                dims = int(f.get("dims") or 0)
            except (TypeError, ValueError):
                dims = 0
            itype = str(dig(f, "index_options", "type") or "")
            if str(f.get("element_type") or "float") != "float" or dims < ctx.t["vector_dim_quantize_warn"]:
                continue
            if itype in ("hnsw", "flat") or (not itype and not quant_default):
                rows.append([name, field, dims, itype or T("rules.deep.r_vector_mapping_actual.01")])
    if not rows:
        return []
    return [Finding(
        "VEC-005", VEC, Severity.WARNING, T("rules.deep.r_vector_mapping_actual.02"),
        observed=T("rules.deep.r_vector_mapping_actual.03")
                 % (ctx.t["vector_dim_quantize_warn"], len(rows)),
        impact=T("rules.deep.r_vector_mapping_actual.04"),
        recommend=T("rules.deep.r_vector_mapping_actual.05"),
        evidence=table(["index", "field", "dims", "index_options.type"], rows[: ctx.t["top_n"]]),
        refs=[D_KNN], source="mapping.json")]


# ------------------------------------------------------------------ ILM policies
def _policy_candidate(ctx, name, policy):
    if ctx.is_system_index(name) or ctx.lookup_unmanaged(name) or ctx.dlm_managed(name):
        return False
    if dig(ctx.ilm_explain, name, "managed") is False:
        return False
    if ctx.backing_manager(name) == "Unmanaged":
        return False
    owner = ctx.ilm_policy_of(name)
    return not owner or not policy or owner == policy


def r_ilm_policies(ctx):
    """Rollover and delete configuration of the ILM policies used by user indices.

    No size condition in the rollover or no rollover for an ILM stream → Warning, Info if all matches are marked managed (ILM-004).
    max_primary_shard_size above the configured threshold → Warning (ILM-005).
    No delete phase → Info (ILM-006). External rollover or deletion cannot be inferred.
    max_primary_shard_docs above 200,000,000 → Info (ILM-007): from 8.8 rollover always runs at 200M documents per shard, so a higher
    value has no effect (official). Before 8.8 there is no such implicit condition, so ILM-007 is not raised.
    """
    implicit = ctx.version_tuple >= (8, 8, 0)
    no_size, too_big, no_delete, docs_noop = [], [], [], []
    no_rollover = False
    managed_gaps = 0
    non_ilm = {ds.get("name") for ds in dicts(ctx.data_streams)
               if isinstance(ds.get("name"), str)
               and ds.get("next_generation_managed_by") in ("Data stream lifecycle", "Unmanaged")}
    for pname, body in items(ctx.ilm_policies):
        if not isinstance(body, dict):
            continue
        ds_users = [d for d in strs(dig(body, "in_use_by", "data_streams")) if not d.startswith(".") and d not in non_ilm]
        users = [i for i in strs(dig(body, "in_use_by", "indices")) if _policy_candidate(ctx, i, pname)]
        users += ds_users
        if not users:
            continue
        managed = str(dig(body, "policy", "_meta", "managed")).lower() == "true"
        phases = dig(body, "policy", "phases", default={}) or {}
        if not isinstance(phases, dict):
            continue
        ro = dig(phases, "hot", "actions", "rollover")
        label = pname + (T("rules.deep.r_ilm_policies.01") if managed else "")
        if not isinstance(ro, dict) and ds_users:
            no_size.append([label, T("rules.deep.r_ilm_policies.23"), len(users)])
            no_rollover = True
            managed_gaps += int(managed)
        if isinstance(ro, dict):
            size = ro.get("max_primary_shard_size") or ro.get("max_size")
            if not size:
                managed_gaps += int(managed)
                no_size.append([label, ", ".join("%s=%s" % kv for kv in ro.items()), len(users)])
            else:
                b = parse_bytes(ro.get("max_primary_shard_size"))
                if b and b > ctx.t["ilm_rollover_max_shard_gb"] * 1024 ** 3:
                    too_big.append([label, str(ro.get("max_primary_shard_size")), len(users)])
            mds = num(ro, "max_primary_shard_docs", default=None)
            if implicit and mds and mds > ctx.t["ilm_implicit_max_shard_docs"]:
                docs_noop.append([label, fmt_num(mds), len(users)])
        if "delete" not in phases:
            no_delete.append([label, ", ".join(sorted(phases.keys())), len(users)])
    out = []
    if no_size:
        out.append(Finding(
            "ILM-004", OPS, Severity.INFO if managed_gaps == len(no_size) else Severity.WARNING, T("rules.deep.r_ilm_policies.02"),
            observed=T("rules.deep.r_ilm_policies.03") % len(no_size),
            impact=T("rules.deep.r_ilm_policies.04") + (T("rules.deep.r_ilm_policies.24") if no_rollover else ""),
            recommend=(T("ech.managed") if managed_gaps else "") + T("rules.deep.r_ilm_policies.05")
                      + (T("rules.deep.r_ilm_policies.25") if no_rollover else ""),
            evidence=table([T("rules.deep.r_ilm_policies.06"), T("rules.deep.r_ilm_policies.07"), T("rules.deep.r_ilm_policies.08")], no_size[: ctx.t["top_n"]]),
            refs=[D_ILM, D_SHARDS], source="commercial/ilm_policies.json / commercial/data_stream.json / commercial/ilm_explain.json / settings.json"))
    if too_big:
        out.append(Finding(
            "ILM-005", OPS, Severity.WARNING, T("rules.deep.r_ilm_policies.09"),
            observed=T("rules.deep.r_ilm_policies.10") % (ctx.t["ilm_rollover_max_shard_gb"], len(too_big)),
            impact=T("rules.deep.r_ilm_policies.11"),
            recommend=T("rules.deep.r_ilm_policies.12"),
            evidence=table([T("rules.deep.r_ilm_policies.06"), "max_primary_shard_size", T("rules.deep.r_ilm_policies.13")], too_big[: ctx.t["top_n"]]),
            refs=[D_ILM, D_SHARDS], source="commercial/ilm_policies.json / commercial/data_stream.json / commercial/ilm_explain.json / settings.json"))
    if docs_noop:
        out.append(Finding(
            "ILM-007", OPS, Severity.INFO, T("rules.deep.r_ilm_policies.19"),
            observed=T("rules.deep.r_ilm_policies.20") % (len(docs_noop), fmt_num(ctx.t["ilm_implicit_max_shard_docs"])),
            impact=T("rules.deep.r_ilm_policies.21"),
            recommend=T("rules.deep.r_ilm_policies.22"),
            evidence=table([T("rules.deep.r_ilm_policies.06"), "max_primary_shard_docs", T("rules.deep.r_ilm_policies.13")],
                           docs_noop[: ctx.t["top_n"]]),
            refs=[D_ILM, D_SHARDS], source="commercial/ilm_policies.json / commercial/data_stream.json / commercial/ilm_explain.json / settings.json"))
    if no_delete:
        out.append(Finding(
            "ILM-006", OPS, Severity.INFO, T("rules.deep.r_ilm_policies.14"),
            observed=T("rules.deep.r_ilm_policies.15") % len(no_delete),
            impact=T("rules.deep.r_ilm_policies.16"),
            recommend=T("rules.deep.r_ilm_policies.17"),
            evidence=table([T("rules.deep.r_ilm_policies.06"), T("rules.deep.r_ilm_policies.18"), T("rules.deep.r_ilm_policies.13")], no_delete[: ctx.t["top_n"]]),
            refs=[D_ILM], source="commercial/ilm_policies.json / commercial/data_stream.json / commercial/ilm_explain.json / settings.json"))
    return out


# ------------------------------------------------------------------ Cluster coordination, node shutdown, stores
def r_voting_exclusions(ctx):
    """voting_config_exclusions in cluster_state is not empty → Warning (CLU-022).

    This is a temporary setting used when removing or replacing master-eligible nodes. If it is not cleared after the work, those nodes stay out of the vote and the quorum margin shrinks.
    """
    ex = dicts(dig(ctx.cluster_state, "metadata", "cluster_coordination", "voting_config_exclusions"))
    if not ex:
        return []
    return [Finding(
        "CLU-022", CLU, Severity.WARNING, T("rules.deep.r_voting_exclusions.01"),
        observed=T("rules.deep.r_voting_exclusions.02") % (len(ex), ", ".join(str(x.get("node_name") or x.get("node_id")) for x in ex)),
        impact=T("rules.deep.r_voting_exclusions.03"),
        recommend=T("rules.deep.r_voting_exclusions.04"),
        evidence=table(["node_id", "node_name"], [[x.get("node_id"), x.get("node_name")] for x in ex]),
        refs=[D_VOTE], source="cluster_state.json")]


def r_node_shutdown(ctx):
    """Shutdown records from nodes_shutdown_status. STALLED → Critical, IN_PROGRESS → Info, COMPLETE but the node is still in the cluster → Warning (SHUT-001).

    A shutdown record stays until it is deleted. If it is left after the work, shard allocation to that node can stay restricted.
    That applies to REMOVE, REPLACE and SIGTERM records. A RESTART record does not restrict allocation (it only delays reallocation
    after the node leaves) and shows COMPLETE at once, so a completed RESTART record stays Info.
    """
    recs = dicts(ctx.shutdown_status.get("nodes"))
    if not recs:
        return []
    present = set(n.id for n in ctx.nodes)
    rows, sev = [], Severity.INFO
    for r in recs:
        st = str(r.get("status") or "").upper()
        shard = str(dig(r, "shard_migration", "status") or "")
        rows.append([r.get("node_id"), r.get("type"), st, shard, str(dig(r, "shard_migration", "explanation") or "")[:120]])
        if st == "STALLED":
            sev = Severity.CRITICAL
        elif st == "COMPLETE" and r.get("node_id") in present and sev != Severity.CRITICAL \
                and str(r.get("type") or "").upper() != "RESTART":
            sev = Severity.WARNING
    return [Finding(
        "SHUT-001", CLU, sev, T("rules.deep.r_node_shutdown.01"),
        observed=T("rules.deep.r_node_shutdown.02") % (len(recs), ", ".join(sorted(set(r[2] for r in rows)))),
        impact=T("rules.deep.r_node_shutdown.03"),
        recommend=T("rules.deep.r_node_shutdown.04"),
        evidence=table(["node_id", "type", "status", "shard_migration", "explanation"], rows),
        refs=[D_SHUT], source="commercial/nodes_shutdown_status.json")]


def r_shard_store_errors(ctx):
    """Shard copies with a store_exception in shard_stores (IDX-012). Corruption signs (CorruptIndexException, checksum, corrupt) →
    Critical. Other store exceptions, such as a shard lock held during a close or a missing shard path, are often transient → Warning."""
    rows, corrupt = [], False
    for index, body in items(ctx.shard_stores.get("indices")):
        for sid, sh in items(dig(body, "shards")):
            for st in dicts(dig(sh, "stores")):
                exc = st.get("store_exception")
                if exc:
                    text = str(exc)
                    corrupt = corrupt or bool(re.search(r"corrupt|checksum", text, re.I))
                    rows.append([index, sid, st.get("allocation"),
                                 str(dig(exc, "reason") or exc)[:160]])
    if not rows:
        return []
    return [Finding(
        "IDX-012", MAPC, Severity.CRITICAL if corrupt else Severity.WARNING,
        T("rules.deep.r_shard_store_errors.01") if corrupt else T("rules.deep.r_shard_store_errors.05"),
        observed=T("rules.deep.r_shard_store_errors.02") % len(rows),
        impact=T("rules.deep.r_shard_store_errors.03") if corrupt else T("rules.deep.r_shard_store_errors.06"),
        recommend=T("rules.deep.r_shard_store_errors.04"),
        evidence=table(["index", "shard", "allocation", "exception"], rows[: ctx.t["top_n"]]),
        source="shard_stores.json")]


def r_remote_clusters(ctx):
    """Remote clusters with connected=false in remote_cluster_info → Warning (OPS-003)."""
    rows = [[name, str(body.get("connected")), body.get("mode"), num(body, "num_nodes_connected"),
             str(body.get("skip_unavailable")) if body.get("skip_unavailable") is not None else "-"]
            for name, body in items(ctx.remote_clusters) if isinstance(body, dict) and body.get("connected") is False]
    if not rows:
        return []
    return [Finding(
        "OPS-003", OPS, Severity.WARNING, T("rules.deep.r_remote_clusters.01"),
        observed=T("rules.deep.r_remote_clusters.02") % len(rows),
        impact=T("rules.deep.r_remote_clusters.03"),
        recommend=T("rules.deep.r_remote_clusters.04"),
        evidence=table(["remote", "connected", "mode", T("rules.deep.r_remote_clusters.05"), "skip_unavailable"], rows),
        source="remote_cluster_info.json")]


def r_frozen_cache(ctx):
    """Frozen shared cache statistics (FRZ-001). Evictions are cumulative since the node started, and they also count regions freed when
    a partially mounted index is deleted or moves away (ILM delete), so the count is turned into a daily rate over the node uptime.
    Evictions per day above frozen_cache_turnover_per_day x the region count (the whole cache replaced at least that often) → Warning,
    a sign that the cache is small compared to the searched data (tool threshold); otherwise Info when there is data.
    """
    rows, hot, rated = [], 0, 0
    for nid, body in items(ctx.frozen_cache.get("nodes")):
        sc = dig(body, "shared_cache", default={}) or {}
        regions = num(sc, "num_regions")
        if not regions:
            continue
        ev = num(sc, "evictions")
        node = next((n for n in ctx.nodes if n.id == nid), None)
        name = node.name if node else nid
        days = (node.uptime_ms / 86400000.0) if (node and node.uptime_ms) else None
        per_day = ev / max(days, 1.0 / 24) if days else None
        rows.append([name, fmt_bytes(num(sc, "size_in_bytes")), fmt_num(regions), fmt_num(num(sc, "reads")),
                     fmt_bytes(num(sc, "bytes_read_in_bytes")), fmt_num(ev), fmt_num(int(per_day)) if per_day is not None else "-"])
        rated += 1 if per_day is not None else 0
        if per_day is not None and per_day > regions * ctx.t["frozen_cache_turnover_per_day"]:
            hot += 1
    if not rows:
        return []
    return [Finding(
        "FRZ-001", OPS, Severity.WARNING if hot else Severity.INFO,
        T("rules.deep.r_frozen_cache.01") if hot else T("rules.deep.r_frozen_cache.02"),
        observed=(T("rules.deep.r_frozen_cache.03") % hot) if hot else
                 T("rules.deep.r_frozen_cache.04") % len(rows),
        impact=T("rules.deep.r_frozen_cache.05") if hot else (T("rules.deep.r_frozen_cache.10") if rated
                                                              else T("rules.deep.r_frozen_cache.11")),
        recommend=T("rules.deep.r_frozen_cache.06") if hot else "",
        evidence=table(["node", T("rules.deep.r_frozen_cache.07"), "region", "reads", T("rules.deep.r_frozen_cache.08"), "evictions",
                        T("rules.deep.r_frozen_cache.09")], rows),
        source="commercial/searchable_snapshots_cache_stats.json")]


D_SNAP = ("Searchable snapshots",
          "https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots")
# Stack frames of a thread reading a file, and of the searchable snapshot / blob cache code that owns the shared cache file
_FILE_READ = ("FileChannelImpl.read", "FileDispatcherImpl.pread", "FileDispatcherImpl.read", "IOUtil.read", "NIOFSDirectory")
_CACHE_CODE = ("blobcache", "searchablesnapshots", "SharedBytes", "FrozenIndexInput")


def _has_shared_cache(ctx, n, cache_sizes):
    if cache_sizes.get(n.name):
        return True
    if ctx.is_frozen_only(n):
        return True
    v = n.setting("xpack.searchable.snapshot.shared_cache.size")
    return v is not None and str(v).strip().lower() not in ("0", "0b", "0%", "")


def _cache_file_reads(ctx):
    """node name -> number of hot threads reading a file inside the searchable snapshot cache code."""
    from .runtime import parse_hot_threads
    out = collections.Counter()
    if not ctx.hot_threads_text.strip():
        return out
    for node, _pct, _tname, _d, stack in parse_hot_threads(ctx.hot_threads_text):
        if any(any(sig in fr for sig in _FILE_READ) for fr in stack) and \
                any(any(sig in fr for sig in _CACHE_CODE) for fr in stack):
            out[node] += 1
    return out


def _direct_buffer_oom(ctx, names):
    """Log events with 'Direct buffer memory' in the server logs (local/remote mode only) that belong to one of the given nodes
    (several lines of the same event count once).

    The node is taken from the log event the line belongs to: the line itself, or the nearest event header above it (a plain log line
    starts with "[20..", the timestamp; a stack trace line does not), up to 200 lines back. JSON log lines carry the node name in
    "elasticsearch.node.name" (or "node.name")."""
    from .runtime import _es_log_files
    events = set()
    for rel in _es_log_files(ctx.b.log_files())[:40]:
        lines = (ctx.b.read_log(rel, ctx.t["log_scan_bytes"]) or "").splitlines()
        for i, ln in enumerate(lines):
            if "Direct buffer memory" not in ln:
                continue
            head, at = ln, i
            if not (ln.startswith("[20") or ln.lstrip().startswith("{")):
                for j in range(i - 1, max(-1, i - 200), -1):
                    if lines[j].startswith("[20") or lines[j].lstrip().startswith("{"):
                        head, at = lines[j] + " " + ln, j
                        break
            if any(("[%s]" % nm) in head or ('"elasticsearch.node.name":"%s"' % nm) in head.replace(" ", "")
                   or ('"node.name":"%s"' % nm) in head.replace(" ", "") for nm in names):
                events.add((rel, at))      # one event (its header line) can carry the message and its "Caused by" line
    return len(events)


def r_frozen_network_storage(ctx):
    """Nodes with a frozen shared cache whose data path is on a network filesystem (FRZ-002).

    A node has a shared cache when the cache stats show one, when it is a dedicated frozen node (which gets a shared cache by default),
    or when xpack.searchable.snapshot.shared_cache.size is set. Nodes with a shared cache can only have a single data path, so the
    cache file sits on the filesystem of that path. If nodes_stats fs.data[].type is nfs / cifs / smb / fuse / glusterfs / ceph / lustre /
    gpfs / beegfs / 9p (local FUSE types such as fuseblk excluded) → Warning.
    Searches read the cache file and cache misses write to it while searches run, unlike the segment files of other tiers, which do
    not change once written (PERF-009 covers the data path of every node).
    Supporting signals per node: hot threads reading a file inside the searchable snapshot cache code, and the search thread pool
    queue and rejections. "Direct buffer memory" errors in the server logs → Critical.
    """
    sizes = {}
    for nid, body in items(ctx.frozen_cache.get("nodes")):
        name = next((n.name for n in ctx.nodes if n.id == nid), nid)
        sizes[name] = num(body, "shared_cache", "size_in_bytes")
    reads = None
    rows, names = [], []
    for n in ctx.data_nodes:
        if not _has_shared_cache(ctx, n, sizes):
            continue
        for d in dig(n.stats, "fs", "data", default=[]) or []:
            if not is_network_fs((d or {}).get("type")):
                continue
            if reads is None:
                reads = _cache_file_reads(ctx)
            sp = dig(n.stats, "thread_pool", "search", default={}) or {}
            names.append(n.name)
            rows.append([n.name, d.get("mount") or d.get("path") or "-", d.get("type"),
                         fmt_bytes(sizes[n.name]) if sizes.get(n.name) else "-",
                         fmt_num(reads.get(n.name, 0)) if ctx.hot_threads_text.strip() else "-",
                         fmt_num(num(sp, "queue")), fmt_num(num(sp, "rejected"))])
            break
    if not rows:
        return []
    oom = _direct_buffer_oom(ctx, names) if ctx.has_logs else 0
    sev = Severity.CRITICAL if oom else Severity.WARNING
    obs = T("rules.deep.r_frozen_network_storage.02") % (len(rows), ", ".join(names))
    if oom:
        obs += T("rules.deep.r_frozen_network_storage.03") % oom
    return [Finding(
        "FRZ-002", PERF, sev, T("rules.deep.r_frozen_network_storage.01"),
        observed=obs,
        impact=T("rules.deep.r_frozen_network_storage.04"),
        recommend=T("rules.deep.r_frozen_network_storage.05"),
        evidence=table(["node", "mount", "type", T("rules.deep.r_frozen_network_storage.06"),
                        T("rules.deep.r_frozen_network_storage.07"), "search queue", "search rejected"], rows),
        affected=names, refs=[D_SNAP], source="nodes_stats.json / commercial/searchable_snapshots_cache_stats.json / nodes_hot_threads.txt")]


# ------------------------------------------------------------------ Node stats details
def r_script_limit(ctx):
    """Nodes with nodes_stats.script.compilation_limit_triggered > 0 → Warning (PERF-010)."""
    rows = [[n.name, fmt_num(num(n.stats, "script", "compilation_limit_triggered")),
             fmt_num(num(n.stats, "script", "compilations")), fmt_num(num(n.stats, "script", "cache_evictions"))]
            for n in ctx.nodes if num(n.stats, "script", "compilation_limit_triggered") > 0]
    if not rows:
        return []
    return [Finding(
        "PERF-010", PERF, Severity.WARNING, T("rules.deep.r_script_limit.01"),
        observed=T("rules.deep.r_script_limit.02") % len(rows),
        impact=T("rules.deep.r_script_limit.03"),
        recommend=T("rules.deep.r_script_limit.04"),
        evidence=table(["node", T("rules.deep.r_script_limit.05"), T("rules.deep.r_script_limit.06"), T("rules.deep.r_script_limit.07")], rows),
        source="nodes_stats.json")]


def r_ingest_processors(ctx):
    """Sums the cumulative processing time per processor from the node ingest statistics and reports the top processors (ING-002, Info).

    When hot threads (RT-001) show ingest using CPU, this is the evidence for which pipeline or processor is responsible. Older
    versions report a processor with a condition as type "conditional"; its type is taken from the key instead. For async
    processors (enrich, inference) the time includes waiting for the lookup or the ML node.
    """
    agg = collections.Counter()
    cnt = collections.Counter()
    for n in ctx.nodes:
        for pname, p in items(dig(n.stats, "ingest", "pipelines")):
            for proc in dicts(p.get("processors") if isinstance(p, dict) else None):
                for key, body in items(proc):
                    ptype = (body or {}).get("type") if isinstance(body, dict) else None
                    if ptype == "conditional":
                        ptype = str(key).split(":")[0]     # 8.0-era stats report a processor with "if" as type conditional
                    if ptype == "pipeline" or str(key).split(":")[0] == "pipeline":
                        continue            # nested pipeline calls are skipped to avoid double counting (8.x reports a
                                            # conditional pipeline processor as type "conditional" with key "pipeline:<name>")
                    agg[(pname, key, ptype)] += num(body, "stats", "time_in_millis")
                    cnt[(pname, key, ptype)] += num(body, "stats", "count")
    total = sum(agg.values())
    if not total:
        return []
    top = agg.most_common(ctx.t["top_n"])
    rows = [[p, k, t, fmt_ms(ms), "%.0f%%" % (ms * 100.0 / total), fmt_num(cnt[(p, k, t)]),
             ("%.3fms" % (ms / float(cnt[(p, k, t)]))) if cnt[(p, k, t)] else "-"] for (p, k, t), ms in top]
    by_type = collections.Counter()
    for (p, k, t), ms in agg.items():
        by_type[t] += ms
    t0, ms0 = by_type.most_common(1)[0]
    return [Finding(
        "ING-002", PERF, Severity.INFO, T("rules.deep.r_ingest_processors.01"),
        observed=T("rules.deep.r_ingest_processors.02") % (fmt_ms(total), t0, ms0 * 100.0 / total),
        impact=T("rules.deep.r_ingest_processors.03"),
        recommend=T("rules.deep.r_ingest_processors.04"),
        evidence=table(["pipeline", "processor", "type", T("rules.deep.r_ingest_processors.05"), T("rules.deep.r_ingest_processors.06"), T("rules.deep.r_ingest_processors.07"), T("rules.deep.r_ingest_processors.08")], rows),
        source="nodes_stats.json")]


def r_cluster_state_publication(ctx):
    """Cluster state publication statistics from nodes_stats.discovery.

    cluster_state_update.failure present → Warning (CLU-024). If the serialized full state size (before compression) is available,
    its size and the average commit time are reported as Info. Failure counts are summed across nodes. The master does the publishing, so the commit count, commit time and state size use the maximum across nodes.
    """
    fails, size, commits, commit_ms = 0, 0, 0, 0
    for n in ctx.nodes:
        cu = dig(n.stats, "discovery", "cluster_state_update", default={}) or {}
        fails += num(cu, "failure", "count")
        if num(cu, "success", "count") > commits:     # take count and time from the same node (the one with the most commits)
            commits = num(cu, "success", "count")
            commit_ms = num(cu, "success", "commit_time_millis")
        fs = dig(n.stats, "discovery", "serialized_cluster_states", "full_states", default={}) or {}
        c = num(fs, "count")
        if c:
            size = max(size, num(fs, "uncompressed_size_in_bytes") / float(c))
    if not (fails or size or commits):
        return []
    avg_commit = (commit_ms / float(commits)) if commits else None
    ev = table([T("rules.deep.r_cluster_state_publication.01"), T("rules.deep.r_cluster_state_publication.02")], [[T("rules.deep.r_cluster_state_publication.03"), fmt_num(fails)], [T("rules.deep.r_cluster_state_publication.04"), fmt_num(commits)],
                                [T("rules.deep.r_cluster_state_publication.05"), ("%.1fms" % avg_commit) if avg_commit is not None else "-"],
                                [T("rules.deep.r_cluster_state_publication.06"), fmt_bytes(size) if size else "-"]])
    return [Finding(
        "CLU-024", CLU, Severity.WARNING if fails else Severity.INFO,
        T("rules.deep.r_cluster_state_publication.07") if fails else T("rules.deep.r_cluster_state_publication.08"),
        observed=(T("rules.deep.r_cluster_state_publication.09") % fmt_num(fails)) if fails else
                 ", ".join(x for x in ((T("rules.deep.r_cluster_state_publication.10") % avg_commit) if avg_commit is not None else "",
                                       (T("rules.deep.r_cluster_state_publication.11") % fmt_bytes(size)) if size else "") if x) + ".",
        impact=T("rules.deep.r_cluster_state_publication.12"),
        recommend=T("rules.deep.r_cluster_state_publication.13"),
        evidence=ev, source="nodes_stats.json")]


def r_plugin_consistency(ctx):
    """Warning if the installed plugins (name and version) are not identical on every node (CLU-023). Nodes without plugin information are left out."""
    sigs = {}
    for n in ctx.nodes:
        if "plugins" not in (n.info or {}):
            continue        # node not in nodes.json: its plugins are unknown
        plugs = sorted("%s:%s" % (p.get("name"), p.get("version")) for p in dicts(n.info.get("plugins")))
        sigs[n.name] = plugs
    if len(sigs) < 2 or len(set(tuple(v) for v in sigs.values())) <= 1:
        return []
    allp = sorted(set(p for v in sigs.values() for p in v))
    rows = [[p, ", ".join(nm for nm, v in sigs.items() if p not in v)] for p in allp
            if any(p not in v for v in sigs.values())]
    return [Finding(
        "CLU-023", CLU, Severity.WARNING, T("rules.deep.r_plugin_consistency.01"),
        observed=T("rules.deep.r_plugin_consistency.02") % len(rows),
        impact=T("rules.deep.r_plugin_consistency.03"),
        recommend=T("rules.deep.r_plugin_consistency.04"),
        evidence=table([T("rules.deep.r_plugin_consistency.05"), T("rules.deep.r_plugin_consistency.06")], rows), source="nodes.json")]


# ------------------------------------------------------------------ ML, watcher, autoscaling, rollup
def r_ml_deployments(ctx):
    """Warning if a trained model deployment has a state other than started, or an allocation status other than fully_allocated (ML-003)."""
    rows, any_adaptive = [], False
    for m in dicts(ctx.ml_trained_stats.get("trained_model_stats")):
        dep = m.get("deployment_stats")
        if not isinstance(dep, dict):
            continue
        st = str(dep.get("state") or "")
        alloc = str(dig(dep, "allocation_status", "state") or "")
        adaptive = str(dig(dep, "adaptive_allocations", "enabled")).lower() == "true"
        if st.lower() != "started" or (alloc and alloc.lower() != "fully_allocated"):
            rows.append([m.get("model_id"), dep.get("deployment_id"), st, alloc + (" (adaptive)" if adaptive else ""),
                         str(dep.get("reason") or "")[:120]])
            any_adaptive = any_adaptive or adaptive
    if not rows:
        return []
    return [Finding(
        "ML-003", OPS, Severity.WARNING, T("rules.deep.r_ml_deployments.01"),
        observed=T("rules.deep.r_ml_deployments.02") % len(rows),
        impact=T("rules.deep.r_ml_deployments.03"),
        recommend=T("rules.deep.r_ml_deployments.04") + (T("rules.deep.r_ml_deployments.05") if any_adaptive else ""),
        evidence=table(["model", "deployment", "state", "allocation", "reason"], rows),
        source="commercial/ml_trained_models_stats.json")]


def r_watcher_autoscaling_rollup(ctx):
    """Watcher manually stopped → Warning when watches exist, otherwise Info (OPS-005; stopping Watcher clears the watch
    counts in its stats, so the document count of the .watches index is used then). Autoscaling required storage or memory larger than the current one → Info (OPS-004).
    Rollup jobs present → Info (OPS-006, rollup is deprecated from 8.11 and replaced by downsampling; before 8.11 the text says it will be).
    """
    out = []
    ws = ctx.watcher_stack
    watches = sum(num(s, "watch_count") for s in dicts(ws.get("stats")))
    if not watches:
        # stopping Watcher clears the per-node counts: the .watches index still holds the watch definitions
        watches = sum(num(st, "primaries", "docs", "count") for nm, st in ctx.indices_stats.items()
                      if str(nm) == ".watches" or str(nm).startswith(".watches-"))
    # Stopping Watcher clears the per-node watch counts, so a stopped Watcher normally reports 0 watches: rate it on the flag.
    if ws.get("manually_stopped") is True:
        out.append(Finding(
            "OPS-005", OPS, Severity.WARNING if watches else Severity.INFO, T("rules.deep.r_watcher_autoscaling_rollup.01"),
            observed=(T("rules.deep.r_watcher_autoscaling_rollup.02") % watches) if watches
            else T("rules.deep.r_watcher_autoscaling_rollup.19"),
            impact=T("rules.deep.r_watcher_autoscaling_rollup.03"), recommend=T("rules.deep.r_watcher_autoscaling_rollup.04"),
            source="commercial/watcher_stack.json"))
    rows = []
    for pname, p in items(ctx.autoscaling.get("policies")):
        rs, rm = num(p, "required_capacity", "total", "storage"), num(p, "required_capacity", "total", "memory")
        cs, cm = num(p, "current_capacity", "total", "storage"), num(p, "current_capacity", "total", "memory")
        if not isinstance(p.get("current_capacity"), dict):
            continue        # null current capacity: ES could not compute it accurately
        # storage and memory are compared separately; a tier with no node yet has a current capacity of 0
        if (rs > cs) or (rm > cm):
            rows.append([pname, fmt_bytes(num(p, "current_capacity", "total", "storage")),
                         fmt_bytes(num(p, "required_capacity", "total", "storage")),
                         fmt_bytes(num(p, "current_capacity", "total", "memory")),
                         fmt_bytes(num(p, "required_capacity", "total", "memory"))])
    if rows:
        out.append(Finding(
            "OPS-004", OPS, Severity.INFO, T("rules.deep.r_watcher_autoscaling_rollup.05"),
            observed=T("rules.deep.r_watcher_autoscaling_rollup.06") % len(rows),
            impact=T("rules.deep.r_watcher_autoscaling_rollup.07"),
            recommend=T("rules.deep.r_watcher_autoscaling_rollup.08"),
            evidence=table([T("rules.deep.r_watcher_autoscaling_rollup.09"), T("rules.deep.r_watcher_autoscaling_rollup.10"), T("rules.deep.r_watcher_autoscaling_rollup.11"), T("rules.deep.r_watcher_autoscaling_rollup.12"), T("rules.deep.r_watcher_autoscaling_rollup.13")], rows),
            source="commercial/autoscaling_capacity.json"))
    jobs = dicts(ctx.rollup_jobs.get("jobs"))
    if jobs:
        dep = ctx.version_tuple >= (8, 11, 0)
        out.append(Finding(
            "OPS-006", OPS, Severity.INFO,
            T("rules.deep.r_watcher_autoscaling_rollup.14") if dep else T("rules.deep.r_watcher_autoscaling_rollup.20"),
            observed=T("rules.deep.r_watcher_autoscaling_rollup.15") % len(jobs),
            impact=T("rules.deep.r_watcher_autoscaling_rollup.16") if dep else T("rules.deep.r_watcher_autoscaling_rollup.21"),
            recommend=T("rules.deep.r_watcher_autoscaling_rollup.17"),
            evidence=table(["job", T("rules.deep.r_watcher_autoscaling_rollup.18")], [[dig(j, "config", "id"), dig(j, "status", "job_state")] for j in jobs]),
            source="commercial/rollup_jobs.json"))
    return out


def r_disk_io_utilization(ctx):
    """Average disk utilization of data nodes = fs.io_stats.total.io_time_in_millis / JVM uptime (collected on Linux only).

    io_time is the cumulative time the devices spent handling I/O since ES started. >= disk_io_busy_pct_warn → Warning (DISK-008), otherwise Info.
    With several devices the values add up and can exceed 100%, so the result is divided by the device count. This is a cumulative average, so short saturation spikes can be hidden.
    Linux prints a device's io_ticks as an unsigned 32-bit millisecond counter (/proc/diskstats), so it wraps about every 49.7 days and
    ES, which subtracts the value seen at node start, then reports a negative delta. When the uptime is shorter than one wrap
    (2^32 ms), adding 2^32 to a negative device delta gives the real value. A result still below 0 or above 100 percent does not line up
    with the JVM uptime and is shown as "cannot be determined", not rated. After one wrap or more of uptime a positive device delta
    may also be that value plus 2^32, so it is "cannot be determined" too. The average divides by the devices that have a value.
    On Elastic Cloud / ECE / ECK the device can be shared by other containers on the same host, so the value is the device's, not
    only this node's; the text says so.
    """
    rows, busy = [], []
    wrap = 2 ** 32
    for n in ctx.data_nodes:
        io = dig(n.stats, "fs", "io_stats", default={}) or {}
        up = n.uptime_ms or 0
        devices = dicts(io.get("devices"))
        devs = max(1, len(devices))
        ambiguous = False
        if devices and all(d.get("io_time_in_millis") is not None for d in devices):
            t, used = 0, 0
            for d in devices:
                v = num(d, "io_time_in_millis")
                if v == -1:
                    continue           # ES reports -1 for a device without a value at node start (left out of its own total)
                if v < 0 and 0 < up < wrap and 0 <= v + wrap <= up:
                    v += wrap          # 32-bit io_ticks wrapped once since the node started
                if up >= wrap and v >= 0 and v + wrap <= up:
                    ambiguous = True   # after 49.7 days a positive delta may also be that value plus 2^32
                t += v
                used += 1
            devs = max(1, used)
        else:
            t = num(io, "total", "io_time_in_millis")
            if t < 0 and devs == 1 and 0 < up < wrap and 0 <= t + wrap <= up:
                t += wrap
            if devs == 1 and up >= wrap and t >= 0 and t + wrap <= up:
                ambiguous = True
        if not t or not up:
            continue
        util = t / float(up) / devs * 100.0
        valid = 0 <= util <= 100 and not ambiguous
        rows.append([n.name, ctx.tier_of(n) or "-", ("%.1f%%" % util) if valid else T("rules.deep.r_disk_io_utilization.11"),
                     fmt_num(num(io, "total", "read_operations")), fmt_num(num(io, "total", "write_operations")), devs])
        if valid and util >= ctx.t["disk_io_busy_pct_warn"]:
            busy.append(n.name)
    if not rows:
        return []
    return [Finding(
        "DISK-008", "node", Severity.WARNING if busy else Severity.INFO,
        T("rules.deep.r_disk_io_utilization.01") if busy else T("rules.deep.r_disk_io_utilization.02"),
        observed=(T("rules.deep.r_disk_io_utilization.03") % (ctx.t["disk_io_busy_pct_warn"], ", ".join(busy))) if busy
                 else T("rules.deep.r_disk_io_utilization.04") % len(rows),
        impact=T("rules.deep.r_disk_io_utilization.05") + (T("rules.deep.r_disk_io_utilization.12") if ctx.orchestrated else ""),
        recommend=T("rules.deep.r_disk_io_utilization.06"),
        evidence=table(["node", "tier", T("rules.deep.r_disk_io_utilization.07"), T("rules.deep.r_disk_io_utilization.08"), T("rules.deep.r_disk_io_utilization.09"), T("rules.deep.r_disk_io_utilization.10")], rows),
        affected=busy, source="nodes_stats.json (fs.io_stats)")]


# Query types and search components that the official docs call expensive
#   - Tune for search speed: nested can be several times slower, parent-child (has_child/has_parent) hundreds of times; avoid scripts
#   - Types blocked by search.allow_expensive_queries: script, fuzzy, regexp, prefix, wildcard, join queries, etc.
EXPENSIVE = [
    ("nested", "query", N_("rules.deep._.01")),
    ("has_child", "query", N_("rules.deep._.02")),
    ("has_parent", "query", N_("rules.deep._.02")),
    ("script", "query", N_("rules.deep._.03")), ("script_score", "query", N_("rules.deep._.04")),
    ("wildcard", "query", N_("rules.deep._.05")), ("regexp", "query", N_("rules.deep._.06")),
    ("fuzzy", "query", N_("rules.deep._.07")), ("prefix", "query", N_("rules.deep._.08")),
    ("query_string", "query", N_("rules.deep._.09")),
    ("runtime_mappings", "section", N_("rules.deep._.10")),
    ("script_fields", "section", N_("rules.deep._.11")),
]


def r_search_usage(ctx):
    """Uses the cumulative usage counts per query type and search component in cluster_stats.indices.search to see how much of the search load is expensive.

    Expensive types (EXPENSIVE: nested, parent-child join, script, wildcard, regexp, fuzzy, prefix, query_string,
    runtime_mappings, script_fields) with a usage share >= search_expensive_share_warn (%) → Warning (PERF-011); used but with a
    low share → Info. runtime_mappings counts requests that define runtime fields, used or not, so it is shown but never raises Warning. These are counts per type, not query bodies, so which query on which index cannot be determined.
    """
    su = dig(ctx.cluster_stats, "indices", "search", default={}) or {}
    total = num(su, "total")
    if not total:
        return []
    q, sec = su.get("queries") or {}, su.get("sections") or {}
    rows, heavy = [], []
    for key, kind, desc in EXPENSIVE:
        cnt = num(q if kind == "query" else sec, key)
        if not cnt:
            continue
        share = cnt * 100.0 / total
        rows.append([key, T("rules.deep.r_search_usage.01") if kind == "query" else T("rules.deep.r_search_usage.02"), fmt_num(cnt), "%.2f%%" % share, tr(desc), cnt])
        if share >= ctx.t["search_expensive_share_warn"] and key != "runtime_mappings":
            heavy.append("%s %.1f%%" % (key, share))     # runtime_mappings alone is not rated: defining a runtime field is not using it
    if not rows:
        return []
    rows.sort(key=lambda r: -r[5])
    rows = [r[:5] for r in rows]
    top = sorted(((k, v) for k, v in items(q)), key=lambda kv: -num(kv[1]))[:8]
    return [Finding(
        "PERF-011", PERF, Severity.WARNING if heavy else Severity.INFO,
        T("rules.deep.r_search_usage.03") if heavy else T("rules.deep.r_search_usage.04"),
        observed=(T("rules.deep.r_search_usage.05") % (fmt_num(total), ctx.t["search_expensive_share_warn"], ", ".join(heavy)))
                 if heavy else T("rules.deep.r_search_usage.06") % (fmt_num(total), len(rows)),
        impact=T("rules.deep.r_search_usage.07") % ", ".join("%s %s" % (k, fmt_num(num(v))) for k, v in top),
        recommend=T("rules.deep.r_search_usage.08"),
        evidence=table([T("rules.deep.r_search_usage.09"), T("rules.deep.r_search_usage.10"), T("rules.deep.r_search_usage.11"), T("rules.deep.r_search_usage.12"), T("rules.deep.r_search_usage.13")], rows),
        refs=[("Tune for search speed",
               "https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/search-speed")],
        source="cluster_stats.json (indices.search)")]



# ------------------------------------------------------------------ force merge
D_FORCEMERGE = ("Force merge API",
                "https://www.elastic.co/docs/api/elasticsearch/v9/operation/operation-indices-forcemerge")
D_ILM_FM = ("Force merge (ILM)",
            "https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-forcemerge")
_PHASE_TIER = {"hot": "hot", "warm": "warm", "cold": "cold"}


def _policy_indices(ctx, body, pname=None):
    """Indices that run the policy: in_use_by.indices plus the backing indices of in_use_by.data_streams whose own policy is this
    one (a backing index can run another policy after a template change); without a known policy the data stream rule decides."""
    names = [i for i in strs(dig(body, "in_use_by", "indices")) if _policy_candidate(ctx, i, pname)]
    for ds_name in strs(dig(body, "in_use_by", "data_streams")):
        if ds_name.startswith("."):
            continue
        for ds in dicts(ctx.data_streams):
            if ds.get("name") == ds_name:
                for i in dicts(ds.get("indices")):
                    ix = i.get("index_name")
                    if not ix:
                        continue
                    if _policy_candidate(ctx, ix, pname):
                        names.append(ix)
    return set(names)


def _merge_points(phases):
    """(phase whose tier runs the merge, label) for every merge down to one segment in an ILM policy.

    forcemerge with max_num_segments=1 runs in its own phase. searchable_snapshot with force_merge_index (default true)
    merges to one segment in the tier of the preceding phase, and is a no-op if the index was already merged to one segment.
    """
    out, merged, prev = [], False, None
    if not isinstance(phases, dict):
        return out
    for phase in ("hot", "warm", "cold", "frozen"):
        body = phases.get(phase)
        if not isinstance(body, dict):
            continue
        acts = body.get("actions")
        if not isinstance(acts, dict):
            continue
        fm = acts.get("forcemerge")
        if isinstance(fm, dict) and str(fm.get("max_num_segments")) == "1":
            out.append((phase, "%s: forcemerge" % phase))
            merged = True
        ss = acts.get("searchable_snapshot")
        if isinstance(ss, dict) and str(ss.get("force_merge_index", True)).lower() != "false" and not merged:
            run = prev or phase
            out.append((run, "%s: searchable_snapshot (%s)" % (run, phase)))
            merged = True
        prev = phase
    return out


def _fm_pool(n):
    """force_merge pool size of a node: the reported size, else max(1, allocated processors / 8) (official default)."""
    size = num(n.info, "thread_pool", "force_merge", "max", default=None) or \
        num(n.info, "thread_pool", "force_merge", "size", default=None)
    if size:
        return int(size)
    proc = num(n.info, "os", "allocated_processors", default=None) or n.processors
    return max(1, int(proc // 8)) if proc else None


def r_forcemerge(ctx):
    """ILM force merge to a single segment, disk headroom and progress.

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
    """
    biggest = collections.Counter()
    for s in ctx.shards:
        if (s.get("prirep") or "").lower() == "p" and not ctx.is_partial_mount(s.get("index")):
            b = parse_bytes(s.get("store")) or 0
            if b > biggest[s.get("index")]:
                biggest[s.get("index")] = b
    tiers = ctx.data_tiers()
    hot_like = [n for n in ctx.data_nodes if not ctx.is_frozen_only(n)]
    factor = ctx.t["forcemerge_free_space_factor"]
    rows = []
    for pname, body in items(ctx.ilm_policies):
        if not isinstance(body, dict):
            continue
        users = _policy_indices(ctx, body, pname)
        if not users:
            continue
        largest = max([biggest.get(i, 0) for i in users] or [0])
        if not largest:
            continue
        for run_phase, label in _merge_points(dig(body, "policy", "phases", default={}) or {}):
            tier = _PHASE_TIER.get(run_phase)
            nodes = tiers.get(tier)
            if not nodes and tier:
                # a tier label can combine roles (for example "content+warm"): match on the data_<tier> role instead
                nodes = [n for n in ctx.data_nodes if ("data_" + tier) in n.roles] or None
                if nodes:
                    tiers = dict(tiers, **{tier: nodes})
            nodes = nodes or hot_like
            cand = [(n.fs_avail, n.name) for n in nodes or [] if n.fs_avail is not None]
            if not cand:
                continue
            avail, nname = min(cand)
            if avail < factor * largest:
                rows.append([pname, label, tier if tier in tiers else T("rules.deep.r_forcemerge.01"),
                             fmt_bytes(largest), fmt_bytes(factor * largest), nname, fmt_bytes(avail)])
    out = []
    if rows:
        out.append(Finding(
            "ILM-008", OPS, Severity.WARNING, T("rules.deep.r_forcemerge.02"),
            observed=T("rules.deep.r_forcemerge.03") % (len(rows), factor),
            impact=T("rules.deep.r_forcemerge.04"),
            recommend=T("rules.deep.r_forcemerge.05"),
            evidence=table([T("rules.deep.r_ilm_policies.06"), T("rules.deep.r_forcemerge.15"), "tier",
                            T("rules.deep.r_forcemerge.06"), T("rules.deep.r_forcemerge.07"),
                            T("rules.deep.r_forcemerge.08"), T("rules.deep.r_forcemerge.09")], rows[: ctx.t["top_n"]]),
            refs=[D_FORCEMERGE, D_ILM_FM], source="commercial/ilm_policies.json / nodes_stats.json / indices.json"))

    now = ctx.collection_time
    stuck = []
    if now is not None:
        if now.tzinfo is None:
            now = now.replace(tzinfo=datetime.timezone.utc)
        now_ms = now.timestamp() * 1000
        limit_ms = ctx.t["forcemerge_stuck_hours"] * 3600000
        for name, ex in items(ctx.ilm_explain):
            if not isinstance(ex, dict) or ctx.is_system_index(name):
                continue
            if ex.get("action") == "forcemerge":
                since = num(ex, "action_time_millis", default=None) or num(ex, "step_time_millis", default=None)
            elif ex.get("action") == "searchable_snapshot" and ex.get("step") == "forcemerge":
                since = num(ex, "step_time_millis", default=None)
            else:
                continue
            if since and now_ms - since >= limit_ms:
                stuck.append([name, ex.get("phase") or "-", ex.get("step") or "-", fmt_ms(now_ms - since),
                              ex.get("policy") or "-", fmt_bytes(biggest.get(name)) if biggest.get(name) else "-"])
    if stuck:
        stuck.sort(key=lambda r: r[0])
        pools = [(n, _fm_pool(n)) for n in ctx.data_nodes if not ctx.is_frozen_only(n)]
        single = len([1 for n, sz in pools if sz == 1])
        queue = sum(int(num(n.stats, "thread_pool", "force_merge", "queue", default=0) or 0) for n, _ in pools)
        active = sum(int(num(n.stats, "thread_pool", "force_merge", "active", default=0) or 0) for n, _ in pools)
        out.append(Finding(
            "ILM-009", OPS, Severity.INFO, T("rules.deep.r_forcemerge.10"),
            observed=T("rules.deep.r_forcemerge.11") % (len(stuck), ctx.t["forcemerge_stuck_hours"], single, len(pools), active, queue),
            impact=T("rules.deep.r_forcemerge.12"),
            recommend=T("rules.deep.r_forcemerge.13"),
            evidence=table(["index", "phase", "step", T("rules.deep.r_forcemerge.14"), "ILM policy",
                            T("rules.deep.r_forcemerge.06")], stuck[: ctx.t["top_n"]]),
            affected=[r[0] for r in stuck], refs=[D_FORCEMERGE, D_ILM_FM],
            source="commercial/ilm_explain.json / nodes_stats.json"))
    return out

RULES = [r_search_usage, r_disk_io_utilization, r_mapping_limits_actual, r_vector_mapping_actual, r_ilm_policies, r_forcemerge, r_voting_exclusions,
         r_node_shutdown, r_shard_store_errors, r_remote_clusters, r_frozen_cache, r_frozen_network_storage, r_script_limit,
         r_ingest_processors, r_cluster_state_publication, r_plugin_consistency, r_ml_deployments,
         r_watcher_autoscaling_rollup]
