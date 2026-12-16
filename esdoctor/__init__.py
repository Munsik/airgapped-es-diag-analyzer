"""
esdoctor - Elastic support-diagnostics offline analyzer.

Analyzes Elasticsearch support-diagnostics bundles in air-gapped environments.
Uses only the Python 3.8+ standard library and makes no outbound network calls.
"""
from .i18n import N_

__version__ = "0.15.0"

# ---------------------------------------------------------------------------
# Baseline for findings
#   - ES_BASELINE      : Elasticsearch docs version the rule logic, defaults and recommendations were checked against
#   - DOCS_CHECKED     : when the official docs were checked
#   - VALIDATED_BUNDLE : description of the real diagnostics bundles used for validation (catalog key)
#   - SUPPORTED_MIN    : lowest version where the rules work as intended (below it only some rules run)
# Analyzing a version newer than the baseline raises VER-001 (defaults and behavior may have changed).
# ---------------------------------------------------------------------------
ES_BASELINE = (9, 6)
DOCS_CHECKED = "2026-12"
VALIDATED_BUNDLE = N_("pkg.validated_bundle")
FIELD_TESTED = N_("pkg.field_tested")
SUPPORTED_MIN = (8, 0)
VALIDATED_MODES = N_("pkg.validated_modes")

# Points where findings differ by version (RULES.md lists the same gates)
VERSION_GATES = [
    ((8, 0), "SET-*", N_("pkg.gate.set")),
    ((8, 3), "SHD-001", N_("pkg.gate.shd001")),
    ((8, 5), "DISK-*", N_("pkg.gate.disk")),
    ((8, 8), "IDX-015", N_("pkg.gate.idx015")),
    ((8, 14), "VEC-002", N_("pkg.gate.vec002a")),
    ((8, 16), "SYS-001", N_("pkg.gate.mmap")),
    ((8, 16), "SET-001", N_("pkg.gate.rebalance")),
    ((9, 0), "SET-004", N_("pkg.gate.searchq")),
    ((9, 0), "IDX-013", N_("pkg.gate.idx013")),
    ((9, 1), "VEC-002", N_("pkg.gate.vec002b")),
    ((9, 2), "VEC-003", N_("pkg.gate.vec003")),
    ((9, 2), "SET-004", N_("pkg.gate.writeq")),
    ((9, 3), "MAP-006, SET-006", N_("pkg.gate.nested")),
    ((9, 5), "SET-006, DISK-006, DISK-007, IDX-013, PERF-008, OPS-007", N_("pkg.gate.es95")),
    ((9, 6), "ILM-003, ILM-010, ING-003, IDX-016, SNP-008, LOG-001, COST-004, OVS-002", N_("pkg.gate.es96")),
]
