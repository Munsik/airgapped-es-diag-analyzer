# -*- coding: utf-8 -*-
"""Storage cost: data kept on the hot tier, replicas nobody searches, uneven tier usage, and how many days of
ingest the landing tier can still hold.

None of these is a fault. They show where disk is spent, with the numbers needed to decide whether that is intended.
Every threshold is a tool threshold.
"""

import collections

from ..i18n import T, N_
from ..model import Finding, Severity, table
from ..util import dicts, dig, fmt_bytes, fmt_num, ip_rejections, items, num, parse_time_ms

CAT = "cost"
DAY_MS = 86400000.0
LATER_PHASES = ("warm", "cold", "frozen", "delete")

D_TIERS = (N_("rules.cost._.01"),
           "https://www.elastic.co/docs/manage-data/lifecycle/data-tiers")
D_ILM_PHASES = (N_("rules.cost._.02"),
                "https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management/index-lifecycle")
D_DS_NAMING = (N_("rules.cost._.04"),
               "https://www.elastic.co/docs/reference/fleet/data-streams")
D_REPLICA = (N_("rules.cost._.03"),
             "https://www.elastic.co/docs/deploy-manage/distributed-architecture/clusters-nodes-shards")


def _now_ms(ctx):
    t = ctx.collection_time
    if not t:
        return None
    try:
        if t.tzinfo is None:
            import datetime
            t = t.replace(tzinfo=datetime.timezone.utc)
        return t.timestamp() * 1000.0
    except Exception:
        return None


def _phases(ctx, policy):
    body = (ctx.ilm_policies or {}).get(policy) or {}
    ph = dig(body, "policy", "phases", default={})
    return ph if isinstance(ph, dict) else {}


def _next_phase(ctx, policy):
    """First phase after hot as 'name min_age', or None."""
    ph = _phases(ctx, policy)
    for name in LATER_PHASES:
        p = ph.get(name)
        if isinstance(p, dict):
            return "%s %s" % (name, p.get("min_age") or "0ms")
    return None


def _node_tiers(ctx):
    return dict((n.name, ctx.tier_of(n)) for n in ctx.data_nodes)


def _colder(tier):
    return bool(tier) and "hot" not in tier and ("warm" in tier or "cold" in tier)


def _has_colder_tier(ctx):
    return any(_colder(t) or t == "frozen" for t in _node_tiers(ctx).values())


def _index_tiers(ctx):
    tiers = _node_tiers(ctx)
    out = collections.defaultdict(set)
    for sh in ctx.shards:
        node = sh.get("node")
        if node and tiers.get(node):
            out[sh["index"]].add(tiers[node])
    return out


def r_hot_rolled_over(ctx):
    """Rolled-over indices still in the ILM hot phase long after rollover (COST-001).

    Runs only when the cluster has a warm, cold or frozen tier to move data to. An index is listed when ILM explain shows phase hot,
    the index has rolled over and is not a write target, its age since rollover (lifecycle_date) is >= hot_rolled_days_info, and at
    least one of its shards is on a hot node. Rows are grouped by ILM policy with the next phase and its min_age, which counts from
    rollover. Info only: keeping data on hot can be intended (search speed, short retention).
    """
    if not _has_colder_tier(ctx):
        return []
    now = _now_ms(ctx)
    if not now:
        return []
    where = _index_tiers(ctx)
    writes = set(ctx.write_targets())
    groups = collections.OrderedDict()
    for name, ex in items(ctx.ilm_explain):
        if not isinstance(ex, dict) or ex.get("phase") != "hot" or name in writes:
            continue
        if ctx.is_system_index(name) or not ctx.rolled_over(name):
            continue
        if not any("hot" in (t or "") for t in where.get(name, ())):
            continue
        since = ex.get("lifecycle_date_millis")
        try:
            days = (now - float(since)) / DAY_MS
        except (TypeError, ValueError):
            continue
        if days < ctx.t["hot_rolled_days_info"]:
            continue
        pol = ex.get("policy") or "-"
        g = groups.setdefault(pol, [0, 0, 0.0])
        g[0] += 1
        g[1] += num(ctx.indices_stats, name, "total", "store", "size_in_bytes")
        g[2] = max(g[2], days)
    if not groups:
        return []
    rows = sorted(([p, g[0], fmt_bytes(g[1]), "%.0f" % g[2], _next_phase(ctx, p) or T("rules.cost.r_hot_rolled_over.05")]
                   for p, g in groups.items()), key=lambda r: -groups[r[0]][1])
    total = sum(g[1] for g in groups.values())
    count = sum(g[0] for g in groups.values())
    return [Finding(
        "COST-001", CAT, Severity.INFO, T("rules.cost.r_hot_rolled_over.01"),
        observed=T("rules.cost.r_hot_rolled_over.02") % (count, ctx.t["hot_rolled_days_info"], fmt_bytes(total), len(groups)),
        impact=T("rules.cost.r_hot_rolled_over.03"),
        recommend=T("rules.cost.r_hot_rolled_over.04"),
        evidence=table(["ILM policy", T("rules.cost.r_hot_rolled_over.06"), T("rules.cost.r_hot_rolled_over.07"),
                        T("rules.cost.r_hot_rolled_over.08"), T("rules.cost.r_hot_rolled_over.09")], rows[: ctx.t["top_n"]]),
        refs=[D_ILM_PHASES, D_TIERS], source="commercial/ilm_explain.json / commercial/ilm_policies.json / indices_stats.json")]


def _zones(ctx):
    zs = set()
    for n in ctx.data_nodes:
        a = n.attrs or {}
        z = a.get("availability_zone") or a.get("zone") or a.get("logical_availability_zone")
        if z:
            zs.add(z)
    return len(zs)


def r_idle_replicas(ctx):
    """Indices with cost_replicas_min or more replicas and no searches (COST-002).

    User indices (system indices, searchable snapshot mounts and indices with auto_expand_replicas excluded) with number_of_replicas >= cost_replicas_min, documents,
    and indices_stats total.search.query_total of 0. When the data nodes span at least replicas + 1 availability zones, one copy per
    zone is a deliberate layout and the index is not listed. The second and later replicas add disk and indexing work without
    adding availability against a single node loss. Search counters reset when a shard moves or its node restarts, so 0 means
    "no searches since the shards started". Info only.
    """
    zones = _zones(ctx)
    rows, saved = [], 0
    for name in ctx.index_settings.keys():
        if ctx.is_system_index(name) or ctx.is_searchable_snapshot(name):
            continue
        auto = ctx.index_setting(name, "index.auto_expand_replicas")
        if auto and str(auto).lower() != "false":
            continue        # the replica count follows auto_expand_replicas, so number_of_replicas cannot be lowered by hand
        try:
            rep = int(str(ctx.index_setting(name, "index.number_of_replicas")))
        except (TypeError, ValueError):
            continue
        if rep < ctx.t["cost_replicas_min"] or (zones and zones >= rep + 1):
            continue
        st = ctx.indices_stats.get(name)
        if not isinstance(st, dict) or num(st, "primaries", "docs", "count") <= 0:
            continue
        if num(st, "total", "search", "query_total") > 0:
            continue
        pri = num(st, "primaries", "store", "size_in_bytes")
        extra = pri * (rep - 1)
        saved += extra
        rows.append([name, rep, fmt_bytes(pri), fmt_bytes(num(st, "total", "store", "size_in_bytes")), fmt_bytes(extra), extra])
    if not rows:
        return []
    rows.sort(key=lambda r: -r[5])
    return [Finding(
        "COST-002", CAT, Severity.INFO, T("rules.cost.r_idle_replicas.01"),
        observed=T("rules.cost.r_idle_replicas.02") % (len(rows), ctx.t["cost_replicas_min"], fmt_bytes(saved)),
        impact=T("rules.cost.r_idle_replicas.03"),
        recommend=T("rules.cost.r_idle_replicas.04"),
        evidence=table(["index", "replicas", T("rules.cost.r_idle_replicas.05"), T("rules.cost.r_idle_replicas.06"),
                        T("rules.cost.r_idle_replicas.07")], [r[:5] for r in rows[: ctx.t["top_n"]]]),
        refs=[D_REPLICA], source="settings.json / indices_stats.json")]


def _tier_usage(ctx):
    out = collections.OrderedDict()
    for tier, nodes in ctx.data_tiers().items():
        tot = sum(n.fs_total or 0 for n in nodes)
        avail = sum(n.fs_avail or 0 for n in nodes)
        out[tier] = (len(nodes), tot, tot - avail, ((tot - avail) * 100.0 / tot) if tot else None)
    return out


def r_tier_usage(ctx):
    """Disk usage across data tiers (COST-003).

    Frozen is shown but not compared, because its shared cache reserves the disk up front. Flags:
    (1) the hot tier is at tier_hot_used_pct or more while a warm or cold tier is tier_gap_pct points or more emptier, which
    usually means data moves off hot later than the hot disks allow; (2) a warm or cold tier is below tier_idle_used_pct, which
    suggests it is larger than the data it holds. Needs at least two non-frozen tiers. Info only.
    """
    use = _tier_usage(ctx)
    cmp_tiers = [t for t in use if t != "frozen"]
    if len(cmp_tiers) < 2:
        return []
    hot = [t for t in cmp_tiers if "hot" in t]
    cold = [t for t in cmp_tiers if _colder(t)]
    flags = []
    for h in hot:
        hp = use[h][3]
        if hp is None or hp < ctx.t["tier_hot_used_pct"]:
            continue
        for c in cold:
            cp = use[c][3]
            if cp is not None and hp - cp >= ctx.t["tier_gap_pct"]:
                flags.append(T("rules.cost.r_tier_usage.02") % (h, hp, c, cp))
    for c in cold:
        cp = use[c][3]
        if cp is not None and cp < ctx.t["tier_idle_used_pct"]:
            flags.append(T("rules.cost.r_tier_usage.03") % (c, cp, fmt_bytes(use[c][1] - use[c][2])))
    if not flags:
        return []
    rows = [[t, u[0], fmt_bytes(u[1]), fmt_bytes(u[2]), ("%.1f%%" % u[3]) if u[3] is not None else "-"]
            for t, u in use.items()]
    return [Finding(
        "COST-003", CAT, Severity.INFO, T("rules.cost.r_tier_usage.01"),
        observed=" / ".join(flags),
        impact=T("rules.cost.r_tier_usage.04"),
        recommend=T("rules.cost.r_tier_usage.05"),
        evidence=table(["tier", T("rules.cost.r_tier_usage.06"), T("rules.cost.r_tier_usage.07"),
                        T("rules.cost.r_tier_usage.08"), "disk%"], rows),
        refs=[D_TIERS, D_ILM_PHASES], source="nodes_stats.json")]


def _drain_after_ms(ctx, name):
    """Time from creation after which the index's data leaves the landing tier (moved or deleted), or None if never.

    ILM: rollover max_age (0 when the rollover has no age condition) plus the min_age of the first phase after hot (min_age counts
    from the rollover). Data stream lifecycle: the shorter of the retention and frozen_after."""
    pol = ctx.ilm_policy_of(name)
    if not pol:
        if ctx.dlm_managed(name):
            ds = ctx.stream_of(name) or {}
            lc = ((ds.get("failure_store") or {}).get("lifecycle") if name.startswith(".fs-") else ds.get("lifecycle")) or {}
            if not isinstance(lc, dict):
                return None
            retention = lc.get("effective_retention", lc.get("data_retention"))
            vals = [parse_time_ms(v) for v in (retention, lc.get("frozen_after"))]
            vals = [v for v in vals if v is not None and v >= 0]
            return min(vals) if vals else None
        return None
    ph = _phases(ctx, pol)
    ro = dig(ph, "hot", "actions", "rollover") or {}
    base = parse_time_ms(ro.get("max_age")) or 0 if isinstance(ro, dict) else 0
    for p in LATER_PHASES:
        if isinstance(ph.get(p), dict):
            return base + (parse_time_ms(ph[p].get("min_age") or "0ms") or 0)
    return None


def r_ingest_headroom(ctx):
    """How many days of ingest the landing tier can still take before the high watermark (COST-004), from one bundle.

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
    measures real growth instead.
    """
    now = _now_ms(ctx)
    if not now:
        return []
    import re
    import datetime as _dt
    win = ctx.t["ingest_window_days"] * DAY_MS
    writes = set(i for i in ctx.explicit_write_targets() if i)
    writes.update(i for i, st in ctx.indices_stats.items() if num(st, "primaries", "indexing", "index_total") > 0
                  and not ctx.index_setting(i, "index.resize.source.name")
                  and not ctx.index_setting(i, "index.downsample.source.name"))     # copies are written once, not ingest
    created, mounts = {}, []
    for name in ctx.index_settings.keys():
        if ctx.is_system_index(name):
            continue
        copy = ctx.index_setting(name, "index.resize.source.name") or ctx.index_setting(name, "index.downsample.source.name")
        if ctx.is_searchable_snapshot(name) or copy:
            m = re.search(r"\.ds-(.+)-(\d{4})\.(\d{2})\.(\d{2})-\d{6}$", name)
            if m:
                try:
                    start = (_dt.datetime(int(m.group(2)), int(m.group(3)), int(m.group(4)), tzinfo=_dt.timezone.utc)
                             - _dt.datetime(1970, 1, 1, tzinfo=_dt.timezone.utc)).total_seconds() * 1000.0
                except ValueError:
                    continue
                end = num((ctx.ilm_explain or {}).get(name) or {}, "lifecycle_date_millis", default=None)
                mounts.append((name, start, end if end and end >= start else None))
            continue        # shrink / downsample copies get a new creation date but hold old data: placed by their name date
        try:
            created[name] = float(str(ctx.index_setting(name, "index.creation_date")))
        except (TypeError, ValueError):
            continue
    if not created:
        return []
    span = min(win, now - min(created.values()))
    if span < DAY_MS:
        return []
    window_bytes, contrib, parts = 0.0, collections.Counter(), []
    originals = set(created)
    for name, start, end in mounts:
        ds = ctx.data_stream_of(name)
        orig = re.sub(r"^(partial-)?(restored-)?", "", name)
        src = ctx.index_setting(name, "index.resize.source.name") or ctx.index_setting(name, "index.downsample.source.name")
        if orig in originals or (src and src in originals) or not isinstance(ds, dict):
            continue        # the original index is still there and already counted
        lo, hi = now - span, min(end or start, now)
        if hi < lo or start > now:
            continue        # outside the window (or dated after the collection)
        if src and not ctx.is_searchable_snapshot(name):
            data = num(ctx.indices_stats, name, "primaries", "store", "size_in_bytes")     # shrink / downsample copy
        else:
            data = num(ctx.indices_stats, name, "primaries", "store", "total_data_set_size_in_bytes") \
                or num(ctx.indices_stats, name, "primaries", "store", "size_in_bytes")
        if not data:
            continue
        w = (dicts(ds.get("indices")) or [{}])[-1].get("index_name")
        try:
            rep = int(ctx.index_setting(w, "index.number_of_replicas") or 0)
        except (TypeError, ValueError):
            rep = 0
        size = data * (1 + rep)
        part = size if hi - start <= 0 or start >= lo else size * (hi - lo) / float(hi - start)
        window_bytes += part
        contrib[str(ds.get("name"))] += part
        parts.append((part, _drain_after_ms(ctx, name)))
    for name, c in created.items():
        size = num(ctx.indices_stats, name, "total", "store", "size_in_bytes")
        age = now - c
        if age <= 0 or not size:
            continue
        if age <= span:
            part = size
        elif name in writes:
            part = size * span / age
        else:
            # rolled over inside the window: the part written between the window start and the rollover counts
            end = num((ctx.ilm_explain or {}).get(name) or {}, "lifecycle_date_millis", default=None)
            lo = now - span
            if not end or end <= lo or end <= c:
                continue
            part = size * (min(end, now) - lo) / float(end - c)
        window_bytes += part
        ds = ctx.stream_of(name)
        key = str(ds.get("name") or name) if isinstance(ds, dict) else name
        contrib[key] += part
        parts.append((part, _drain_after_ms(ctx, name)))
    if window_bytes <= 0:
        return []
    daily = window_bytes / (span / DAY_MS)
    tiers = _node_tiers(ctx)
    landing = set()
    for sh in ctx.shards:
        if sh.get("index") in writes and sh.get("node") and tiers.get(sh["node"]) and tiers[sh["node"]] != "frozen":
            landing.add(tiers[sh["node"]])
    if any("hot" in x for x in landing):
        landing = set(x for x in landing if "hot" in x)
    if not landing:
        landing = set(t for t in tiers.values() if t and ("hot" in t or t in ("content", "data(generic)")))
    head, nodes = 0.0, 0
    for n in ctx.data_nodes:
        if tiers.get(n.name) not in landing or not n.fs_total:
            continue
        high = ctx.watermark_used_pct("high", n.fs_total) or 90.0
        used = n.fs_total - (n.fs_avail or 0)
        head += max(0.0, high / 100.0 * n.fs_total - used)
        nodes += 1
    if not nodes:
        return []
    days = head / daily if daily else None
    # Data drains when its policy moves or deletes it and the cluster already holds data older than that delay: then data leaves
    # about as fast as it arrives. A delay longer than the age of the oldest data (a young cluster with a long retention) has not
    # started to drain anything yet.
    oldest = now - min(list(created.values()) + [s for _n, s, _e in mounts])
    stays = sum(p for p, d in parts if d is None or d > oldest)
    stay_share = stays / window_bytes
    warn = days is not None and days <= ctx.t["disk_projection_days_warn"] and stay_share > 0.5
    top = [[k, fmt_bytes(v / (span / DAY_MS)) + "/d", "%.1f%%" % (100 * v / window_bytes)]
           for k, v in contrib.most_common(10)]
    # Require both a stream and actual ILM ownership, not a name match alone.
    cloud = set()
    if ctx.deployment == "ECH":
        phases = _phases(ctx, "elastic-cloud-logs")
        if phases and "delete" not in phases:
            for name in created:
                ds = ctx.stream_of(name) or {}
                stream = ds.get("name")
                if (isinstance(stream, str) and stream.startswith("elastic-cloud-logs-")
                        and stream in contrib and ctx.ilm_policy_of(name) == "elastic-cloud-logs"):
                    cloud.add(stream)
    extra = T("ech.retention") if cloud else ""
    finding = Finding(
        "COST-004", CAT, Severity.WARNING if warn else Severity.INFO, T("rules.cost.r_ingest_headroom.01"),
        observed=T("rules.cost.r_ingest_headroom.02") % (
            fmt_bytes(daily), span / DAY_MS, ", ".join(sorted(landing)), nodes, fmt_bytes(head),
            days if days is not None else 0, stay_share * 100) + extra,
        impact=T("rules.cost.r_ingest_headroom.03"),
        recommend=(T("ech.retain") if cloud else "") + T("rules.cost.r_ingest_headroom.04"),
        evidence=table([T("rules.cost.r_ingest_headroom.05"), T("rules.cost.r_ingest_headroom.06"), T("ech.share")], top),
        refs=[D_TIERS], source="settings.json / indices_stats.json / nodes_stats.json / commercial/data_stream.json / commercial/ilm_explain.json / commercial/ilm_policies.json")
    # Do not chart an incomplete capacity denominator as measured free space.
    if (all(n.fs_total and n.fs_avail is not None and ctx.watermark_used_pct("high", n.fs_total)
            for n in ctx.data_nodes if tiers.get(n.name) in landing) and days is not None):
        name, part = contrib.most_common(1)[0]
        finding.chart = dict(rate=daily, days=days, head=head, window=span / DAY_MS,
                             name=name, share=part / window_bytes, tiers=sorted(landing))
    return [finding]


DS_TYPES = ("logs", "metrics", "traces", "synthetics")
SEC_ALERTS = (".internal.alerts-security", ".alerts-security", ".siem-signals")


def _data_type(ctx, name):
    """Data type key of an index: a data stream type from the official naming scheme <type>-<dataset>-<namespace>,
    security alerts, partial mount, system, other data stream, or other index."""
    if ctx.is_partial_mount(name):
        return "partial"
    plain = name
    for prefix in ("restored-", "partial-"):
        if plain.startswith(prefix):
            plain = plain[len(prefix):]
    if any(plain.startswith(p) or plain.startswith(".ds-" + p) for p in SEC_ALERTS):
        return "alerts"
    ds = ctx.stream_of(name)
    ds_name = str(ds.get("name") or "") if isinstance(ds, dict) else ""
    if not ds_name and plain.startswith(".ds-"):
        ds_name = plain[4:].rsplit("-", 2)[0]
    if ctx.is_system_index(name):
        return "system"
    if ds_name:
        t = ds_name.split("-", 1)[0]
        return t if t in DS_TYPES and ds_name.count("-") >= 2 else "other_ds"
    return "other"


def r_storage_by_type(ctx):
    """Storage by data type and tier (COST-005), as reported.

    Each index is classified by the official data stream naming scheme (<type>-<dataset>-<namespace>: logs, metrics, traces,
    synthetics), as security alerts, as system, as another data stream or as another index (failure store indices count under their
    data stream). Partially mounted (frozen) indices are a separate row: they report a local store of 0, and the size of their data in
    the snapshot repository (total_data_set_size) is added to the observed text. The tier is where the primary shards
    sit. Rows show index count, documents, primary and total store, and the share of the total store. Info only.
    """
    tiers = _node_tiers(ctx)
    prim_tier = {}
    for sh in ctx.shards:
        if (sh.get("prirep") or "").lower() == "p" and sh.get("node"):
            prim_tier.setdefault(sh["index"], tiers.get(sh["node"]) or "-")
    agg = collections.OrderedDict()
    total = 0
    snap = 0
    for name, st in items(ctx.indices_stats):
        if not isinstance(st, dict):
            continue
        if ctx.is_partial_mount(name):
            snap += num(st, "primaries", "store", "total_data_set_size_in_bytes")
        key = (_data_type(ctx, name), prim_tier.get(name, "-"))
        a = agg.setdefault(key, [0, 0, 0, 0])
        a[0] += 1
        a[1] += num(st, "primaries", "docs", "count")
        a[2] += num(st, "primaries", "store", "size_in_bytes")
        a[3] += num(st, "total", "store", "size_in_bytes")
        total += num(st, "total", "store", "size_in_bytes")
    if not agg or not total:
        return []
    rows = sorted(agg.items(), key=lambda kv: -kv[1][3])
    by_type = collections.Counter()
    for (typ, _t), a in rows:
        by_type[typ] += a[3]
    top = ", ".join("%s %.0f%%" % (T("rules.cost.type." + k), v * 100.0 / total) for k, v in by_type.most_common(4))
    return [Finding(
        "COST-005", CAT, Severity.INFO, T("rules.cost.r_storage_by_type.01"),
        observed=T("rules.cost.r_storage_by_type.02") % (fmt_bytes(total), top)
                 + ((T("rules.cost.r_storage_by_type.10") % fmt_bytes(snap)) if snap else ""),
        impact=T("rules.cost.r_storage_by_type.03"),
        recommend=T("rules.cost.r_storage_by_type.04"),
        evidence=table([T("rules.cost.r_storage_by_type.05"), "tier", T("rules.cost.r_storage_by_type.06"), "docs",
                        T("rules.cost.r_storage_by_type.07"), T("rules.cost.r_storage_by_type.08"),
                        T("rules.cost.r_storage_by_type.09")],
                       [[T("rules.cost.type." + typ), tier, a[0], fmt_num(a[1]), fmt_bytes(a[2]), fmt_bytes(a[3]),
                         "%.1f%%" % (a[3] * 100.0 / total)] for (typ, tier), a in rows]),
        refs=[D_DS_NAMING, D_TIERS], source="indices_stats.json / commercial/data_stream.json / indices.json")]


def r_tier_sizing(ctx):
    """Sizing signals per data tier from one bundle (COST-006).

    Pressure: any of every node busy (load15 per CPU >= load_per_cpu_warn or CPU >= tier_cpu_pct_warn, the HOT-005 test with its
    container guard), write or
    search rejections on the tier's nodes, indexing pressure rejections, a node at or above the high watermark (frozen excluded), or a
    node whose JVM memory pressure (old generation, as in JVM-001) is at heap_used_pct_crit or above. Large headroom: every node of the tier has been up for at least
    node_compare_min_uptime_hours and has CPU below size_idle_cpu_pct, load15 per CPU below size_idle_load_per_cpu, heap below
    size_idle_heap_pct and disk below size_idle_disk_pct (disk not used for frozen), with no rejections. Anything else is
    "no clear signal". A bundle is one moment, so large headroom means "worth a look with monitoring", not "shrink now". Info only.
    """
    rows, flags = [], []
    for tier, nodes in ctx.data_tiers().items():
        rej = ipr = 0
        hot_disk = []
        for n in nodes:
            for pool in ("write", "write_coordination", "search"):
                rej += num(n.stats, "thread_pool", pool, "rejected")
            ipr += ip_rejections(n.stats)
            if tier != "frozen" and n.disk_path_total and n.disk_used_pct is not None:
                high = ctx.watermark_used_pct("high", n.disk_path_total) or 90.0
                if n.disk_used_pct >= high:
                    hot_disk.append(n.name)
        cpu = [n.cpu_pct for n in nodes if n.cpu_pct is not None]
        load = [n.load15 / n.processors for n in nodes if n.load15 is not None and n.processors]
        heap = [n.memory_pressure_pct for n in nodes if n.memory_pressure_pct is not None]
        mem_high = [n.name for n in nodes if n.memory_pressure_pct is not None
                    and n.memory_pressure_pct >= ctx.t["heap_used_pct_crit"]]
        disk = [n.disk_used_pct for n in nodes if n.disk_used_pct is not None] if tier != "frozen" else []
        busy = [ctx.load_high(n)
                or (n.cpu_pct is not None and n.cpu_pct >= ctx.t["tier_cpu_pct_warn"]) for n in nodes]
        reasons = []
        if nodes and all(busy):
            reasons.append(T("rules.cost.r_tier_sizing.10"))
        if rej:
            reasons.append(T("rules.cost.r_tier_sizing.11") % fmt_num(rej))
        if ipr:
            reasons.append(T("rules.cost.r_tier_sizing.12") % fmt_num(ipr))
        if hot_disk:
            reasons.append(T("rules.cost.r_tier_sizing.13") % len(hot_disk))
        if mem_high:
            reasons.append(T("rules.cost.r_tier_sizing.17") % len(mem_high))
        settled = all(not ctx.recently_restarted(n) for n in nodes)
        idle = (settled and not reasons and cpu and load and heap
                and max(cpu) < ctx.t["size_idle_cpu_pct"] and max(load) < ctx.t["size_idle_load_per_cpu"]
                and max(heap) < ctx.t["size_idle_heap_pct"]
                and (tier == "frozen" or (disk and max(disk) < ctx.t["size_idle_disk_pct"])))
        if reasons:
            verdict = T("rules.cost.r_tier_sizing.14")
            flags.append("%s: %s" % (tier, ", ".join(reasons)))
        elif idle:
            verdict = T("rules.cost.r_tier_sizing.15")
            flags.append("%s: %s" % (tier, verdict))
        else:
            verdict = T("rules.cost.r_tier_sizing.16")
        rows.append([tier, len(nodes),
                     ("%.0f%% / %.0f%%" % (max(cpu), sum(cpu) / len(cpu))) if cpu else "-",
                     ("%.2f" % max(load)) if load else "-",
                     ("%.0f%%" % max(heap)) if heap else "-",
                     ("%.0f%%" % max(disk)) if disk else "-",
                     fmt_num(rej), verdict, "; ".join(reasons) or "-"])
    if not rows:
        return []
    return [Finding(
        "COST-006", CAT, Severity.INFO, T("rules.cost.r_tier_sizing.01"),
        observed=" / ".join(flags) if flags else T("rules.cost.r_tier_sizing.02"),
        impact=T("rules.cost.r_tier_sizing.03"),
        recommend=T("rules.cost.r_tier_sizing.04"),
        evidence=table(["tier", T("rules.cost.r_tier_sizing.05"), T("rules.cost.r_tier_sizing.06"), "load15/cpu max",
                        T("rules.cost.r_tier_sizing.18"), "disk% max", T("rules.cost.r_tier_sizing.07"), T("rules.cost.r_tier_sizing.08"),
                        T("rules.cost.r_tier_sizing.09")], rows),
        refs=[D_TIERS], source="nodes_stats.json")]


RULES = [r_hot_rolled_over, r_idle_replicas, r_tier_usage, r_ingest_headroom, r_storage_by_type, r_tier_sizing]
