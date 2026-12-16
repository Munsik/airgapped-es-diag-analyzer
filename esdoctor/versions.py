"""Resolve stable Elasticsearch releases. The root API identifies one responding node."""
import re

from . import ES_BASELINE, SUPPORTED_MIN
from .util import dig


def release(value):
    if isinstance(value, str) and re.fullmatch(r"(?:0|[1-9]\d{0,2})(?:\.(?:0|[1-9]\d{0,2})){2}", value, re.ASCII):
        return tuple(map(int, value.split(".")))
    return (0, 0, 0)


def supported(v):
    return SUPPORTED_MIN <= v[:2] <= (8, 19) or (9, 0) <= v[:2] <= ES_BASELINE


class Versions:
    def __init__(self, doc, manifest, nodes, failed=False):
        endpoint = dig(doc, "version", "number")
        product = dig(manifest, "Product Version", "version")
        declared = [x for x in (endpoint, product) if x is not None]
        values = [n.version for n in nodes]
        known = sorted({x for x in values if release(x)[0]})
        self.source = ("version.json" if endpoint is not None else "manifest" if product is not None
                       else "nodes.json" if known else "-")
        candidate = declared[0] if declared else known[0] if len(known) == 1 else None
        self.endpoint = endpoint if release(endpoint)[0] else None
        self.product = product if release(product)[0] else None
        self.number = release(candidate)
        self.display = candidate if self.number[0] else "-"
        self.nodes = known
        self.missing = sum(not release(v)[0] for v in values)
        self.count = len(nodes)
        parsed = {release(x) for x in declared + values}
        serverless = any(dig(doc, "version", k) == "serverless" for k in ("build_flavor", "build_type"))
        if serverless:
            self.status = "serverless"
        elif not parsed or (0, 0, 0) in parsed or failed:
            self.status = "incomplete"
        elif not all(map(supported, parsed)):
            self.status = "outside"
        elif len(parsed) > 1:
            self.status = "mixed"
        else:
            self.status = "matched"
        self.matched = self.status == "matched"
        self.pek_window = self.matched and ((9, 5, 0) <= self.number < (9, 5, 9) or self.number == (9, 6, 0))
        self.minors = sorted({v[:2] for v in parsed if supported(v)}) if self.status in ("matched", "mixed") else []
        # Older releases remain observation-only. 7.17 still has a verified
        # archive, so use it for those observations even outside rule coverage.
        if self.status == "outside" and {v[:2] for v in parsed} == {(7, 17)}:
            self.minors = [(7, 17)]
        self.has96 = any(v[:2] == (9, 6) for v in parsed)
        self.observed = sorted({x for x in declared + values if release(x)[0]})

    def as_dict(self):
        return dict(status=self.status, source=self.source, endpoint=self.endpoint, manifest=self.product,
                    observed=self.observed, node_versions=self.nodes,
                    node_count=self.count, missing_node_versions=self.missing,
                    matched_release=self.display if self.matched else None)


# These rules describe recorded states and counters. Under uncertain versions the
# engine removes action text and hides positive verdicts. No default is assumed.
OBSERVATIONS = frozenset("""
r_cluster_status r_unassigned_reason r_version_consistency r_pending_tasks
r_thread_pools r_breakers r_indexing_pressure r_ingest_failures r_logs
r_index_failures r_shard_store_errors r_ml_transform r_remote_clusters r_ccr
r_dangling r_plugin_consistency r_geoip
""".split())
