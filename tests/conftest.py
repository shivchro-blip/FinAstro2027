"""Pytest configuration for tests/.

test_rule_layer.py and test_2027_astronomy.py are script-style harnesses (run as `python tests/<file>.py`): their check
functions take the data they inspect as arguments, which pytest would try to resolve as fixtures and report as 50
setup errors. pytest therefore does not collect them directly; tests/test_script_harnesses.py runs each one as a
script and requires every check to pass.
"""
collect_ignore = ["test_rule_layer.py", "test_2027_astronomy.py"]
