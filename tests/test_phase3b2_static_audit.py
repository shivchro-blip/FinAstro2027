"""Verify completeness of static inventory, not astronomical correctness."""
import csv
from tools import phase3b2_static_audit as A
from finastro.pdfref import catalogue


def test_catalogue_trace_each_rule_once(tmp_path):
    assert A.main is not None
    rows=[A.describe_rule(r) for r in catalogue.RULES]
    assert len(rows)==len({x["id"] for x in rows})
    assert all(x["audit_status"] for x in rows)
    assert all(x["source_refs"] for x in rows)


def test_direct_swiss_scan_is_deterministic():
    a=A.direct_calls()
    assert a==A.direct_calls()
    assert all(x["line"]>0 or x["call"]=="PARSE_ERROR" for x in a)
