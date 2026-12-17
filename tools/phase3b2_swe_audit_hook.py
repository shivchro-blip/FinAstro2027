"""Audit hook: count swisseph.calc_ut results whose returned backend is not the Swiss files."""
import atexit, json, os, sys
try:
    import swisseph as _swe
except Exception:
    _swe = None
if _swe is not None:
    _orig = _swe.calc_ut
    _stats = {"calls": 0, "silent_fallback": 0, "explicit_moshier": 0, "first": None}
    def calc_ut(jd, body, flags=_swe.FLG_SWIEPH | _swe.FLG_SPEED, *a, **k):
        r = _orig(jd, body, flags, *a, **k)
        _stats["calls"] += 1
        ret = r[1]
        if flags & _swe.FLG_MOSEPH:
            _stats["explicit_moshier"] += 1
        elif not ret & _swe.FLG_SWIEPH:
            _stats["silent_fallback"] += 1
            if _stats["first"] is None:
                _stats["first"] = dict(jd=jd, body=body, requested=flags, returned=ret)
        return r
    _swe.calc_ut = calc_ut
    @atexit.register
    def _dump():
        out = os.environ.get("SWE_AUDIT_LOG")
        if out and _stats["calls"]:
            with open(out, "a") as f:
                f.write(json.dumps(dict(argv=sys.argv, **_stats)) + "\n")
