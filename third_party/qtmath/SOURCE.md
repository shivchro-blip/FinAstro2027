# qtmath (vendored)

- Upstream: https://github.com/51bodila/quant-trading-math (package `qtmath`, v1.2.0)
- Commit: 19e52378e8ac499bd833d51c35bb6efbadf4315c (10 Dec 2026)
- Licence: MIT, see `LICENSE` in this folder
- Copied: `qtmath/*.py` unchanged. Not copied: docs, images, the MCP server's packaging, upstream tests
  (all 226 passed against this copy on 12 Dec 2026).
- Needs numpy and scipy (`requirements.txt`).
- Used by `tools/edge_check.py`. To update: copy a newer `qtmath/*.py` over these files, record the commit here,
  run the upstream tests once, then `python -m pytest -q tests/test_edge_check.py`.
