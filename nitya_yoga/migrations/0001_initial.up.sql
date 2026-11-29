-- Nitya Yoga Research Engine, schema version 1. All timestamps are UTC (ISO 8601 text or epoch seconds).
CREATE TABLE research_projects (
  project_id INTEGER PRIMARY KEY,
  name TEXT NOT NULL UNIQUE,
  description TEXT NOT NULL DEFAULT '',
  created_utc TEXT NOT NULL
);
CREATE TABLE yoga_classifications (
  classification_version TEXT PRIMARY KEY,
  classification_hash TEXT NOT NULL,
  content_json TEXT NOT NULL,
  created_utc TEXT NOT NULL
);
CREATE TABLE research_configurations (
  configuration_id INTEGER PRIMARY KEY,
  project_id INTEGER NOT NULL REFERENCES research_projects(project_id),
  config_version TEXT NOT NULL UNIQUE,
  config_hash TEXT NOT NULL,
  classification_version TEXT NOT NULL REFERENCES yoga_classifications(classification_version),
  content_json TEXT NOT NULL,
  created_utc TEXT NOT NULL
);
CREATE TABLE market_data_sources (
  source_id INTEGER PRIMARY KEY,
  dataset TEXT NOT NULL UNIQUE,
  provider TEXT NOT NULL,
  symbol TEXT NOT NULL,
  interval TEXT NOT NULL,
  price_basis TEXT NOT NULL,
  notes TEXT NOT NULL DEFAULT '',
  created_utc TEXT NOT NULL
);
CREATE TABLE market_data_imports (
  import_id INTEGER PRIMARY KEY,
  source_id INTEGER NOT NULL REFERENCES market_data_sources(source_id),
  retrieved_utc TEXT NOT NULL,
  raw_sha256 TEXT NOT NULL,
  raw_path TEXT NOT NULL DEFAULT '',
  rows_seen INTEGER NOT NULL,
  rows_inserted INTEGER NOT NULL,
  rows_conflicting INTEGER NOT NULL,
  rows_null_dropped INTEGER NOT NULL,
  first_ts INTEGER, last_ts INTEGER
);
CREATE TABLE market_data (
  source_id INTEGER NOT NULL REFERENCES market_data_sources(source_id),
  ts_start INTEGER NOT NULL,              -- epoch seconds UTC, start of the bar (or the observation instant)
  ts_end INTEGER NOT NULL,                -- epoch seconds UTC, end of the bar (= ts_start for point observations)
  open REAL, high REAL, low REAL, close REAL NOT NULL,
  bid REAL, ask REAL,                     -- closing bid / ask when the source provides them; NULL otherwise
  volume REAL,                            -- NULL unless the source genuinely provides it
  import_id INTEGER NOT NULL REFERENCES market_data_imports(import_id),
  PRIMARY KEY (source_id, ts_start)
) WITHOUT ROWID;
CREATE TABLE market_sessions (
  session_version TEXT NOT NULL,
  session_date TEXT NOT NULL,
  open_utc TEXT NOT NULL,
  close_utc TEXT NOT NULL,
  kind TEXT NOT NULL,
  note TEXT NOT NULL DEFAULT '',
  PRIMARY KEY (session_version, open_utc)
);
CREATE TABLE astronomical_positions (
  calc_set TEXT NOT NULL,
  jd_ut REAL NOT NULL,
  utc TEXT NOT NULL,
  sun_tropical REAL NOT NULL, moon_tropical REAL NOT NULL, ayanamsa REAL NOT NULL,
  sun_sidereal REAL NOT NULL, moon_sidereal REAL NOT NULL, combined REAL NOT NULL,
  PRIMARY KEY (calc_set, jd_ut)
);
CREATE TABLE yoga_intervals (
  calc_set TEXT NOT NULL,
  calc_id TEXT NOT NULL,
  date_ny TEXT NOT NULL,
  yoga_number INTEGER NOT NULL CHECK (yoga_number BETWEEN 1 AND 27),
  yoga_name TEXT NOT NULL,
  classification TEXT NOT NULL CHECK (classification IN ('BULLISH','BEARISH','NEUTRAL')),
  start_utc TEXT NOT NULL, end_utc TEXT NOT NULL, start_ny TEXT NOT NULL, end_ny TEXT NOT NULL,
  start_jd_ut REAL NOT NULL, end_jd_ut REAL NOT NULL,
  start_combined REAL NOT NULL, end_combined REAL NOT NULL,
  sun_sidereal REAL NOT NULL, moon_sidereal REAL NOT NULL, ayanamsa REAL NOT NULL,
  ephemeris_version TEXT NOT NULL, software_version TEXT NOT NULL, config_version TEXT NOT NULL,
  classification_version TEXT NOT NULL, validation_status TEXT NOT NULL,
  PRIMARY KEY (calc_set, start_utc),
  CHECK (end_utc > start_utc)
);
CREATE INDEX yoga_intervals_end ON yoga_intervals(calc_set, end_utc);
CREATE TABLE validation_results (
  validation_id INTEGER PRIMARY KEY,
  calc_set TEXT NOT NULL,
  created_utc TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('passed','failed','partial')),
  report_json TEXT NOT NULL
);
CREATE TABLE data_quality_reports (
  report_id INTEGER PRIMARY KEY,
  source_id INTEGER NOT NULL REFERENCES market_data_sources(source_id),
  created_utc TEXT NOT NULL,
  data_sha256 TEXT NOT NULL,
  status TEXT NOT NULL,
  report_json TEXT NOT NULL
);
CREATE TABLE research_runs (
  run_id TEXT PRIMARY KEY,
  project_id INTEGER NOT NULL REFERENCES research_projects(project_id),
  configuration_id INTEGER NOT NULL REFERENCES research_configurations(configuration_id),
  source_id INTEGER REFERENCES market_data_sources(source_id),
  created_utc TEXT NOT NULL,
  finished_utc TEXT,
  status TEXT NOT NULL CHECK (status IN ('running','completed','failed','cancelled')),
  fingerprint TEXT NOT NULL,              -- hash of configuration + data + calculation set + code version
  provenance_json TEXT NOT NULL,
  results_sha256 TEXT,
  artifacts_dir TEXT,
  error TEXT
);
CREATE INDEX research_runs_fp ON research_runs(fingerprint, status);
CREATE TABLE aligned_observations (
  run_id TEXT NOT NULL REFERENCES research_runs(run_id),
  obs_id INTEGER NOT NULL,
  session TEXT NOT NULL, horizon TEXT NOT NULL, horizon_kind TEXT NOT NULL,
  interval_start_utc TEXT NOT NULL, interval_end_utc TEXT NOT NULL,
  yoga_number INTEGER NOT NULL, yoga_name TEXT NOT NULL, classification TEXT NOT NULL, direction INTEGER NOT NULL,
  eligible INTEGER NOT NULL, reason TEXT NOT NULL,
  entry_utc TEXT, entry_price REAL, entry_delay_s REAL,
  target_utc TEXT, exit_utc TEXT, exit_price REAL, exit_delay_s REAL,
  raw_return_pct REAL, log_return REAL, directional_return_pct REAL, outcome TEXT,
  mfe_pct REAL, mae_pct REAL, mfe_usd REAL, mae_usd REAL,
  split TEXT, regime_trend TEXT, regime_vol TEXT, regime_momentum TEXT, price_basis TEXT NOT NULL,
  PRIMARY KEY (run_id, obs_id)
);
CREATE INDEX aligned_observations_group ON aligned_observations(run_id, session, horizon, eligible);
CREATE TABLE backtest_results (
  run_id TEXT NOT NULL REFERENCES research_runs(run_id),
  result_key TEXT NOT NULL,
  metrics_json TEXT NOT NULL,
  PRIMARY KEY (run_id, result_key)
);
CREATE TABLE statistical_results (
  run_id TEXT NOT NULL REFERENCES research_runs(run_id),
  test_key TEXT NOT NULL,
  family TEXT NOT NULL,
  p_value REAL, p_bh REAL, p_holm REAL,
  details_json TEXT NOT NULL,
  PRIMARY KEY (run_id, test_key)
);
CREATE TABLE audit_logs (
  audit_id INTEGER PRIMARY KEY,
  ts_utc TEXT NOT NULL,
  actor TEXT NOT NULL,
  action TEXT NOT NULL,
  object_type TEXT NOT NULL,
  object_id TEXT NOT NULL,
  details_json TEXT NOT NULL DEFAULT '{}'
);
-- Completed and failed runs are immutable: no status change, no deletion, no new or changed results.
CREATE TRIGGER runs_immutable BEFORE UPDATE ON research_runs
  WHEN OLD.status IN ('completed','failed','cancelled')
  BEGIN SELECT RAISE(ABORT, 'research run is final and cannot change'); END;
CREATE TRIGGER runs_no_delete BEFORE DELETE ON research_runs
  BEGIN SELECT RAISE(ABORT, 'research runs are never deleted'); END;
CREATE TRIGGER obs_only_running BEFORE INSERT ON aligned_observations
  WHEN (SELECT status FROM research_runs WHERE run_id = NEW.run_id) IS NOT 'running'
  BEGIN SELECT RAISE(ABORT, 'observations can be added only to a running run'); END;
CREATE TRIGGER obs_no_update BEFORE UPDATE ON aligned_observations
  BEGIN SELECT RAISE(ABORT, 'observations are immutable'); END;
CREATE TRIGGER obs_no_delete BEFORE DELETE ON aligned_observations
  BEGIN SELECT RAISE(ABORT, 'observations are immutable'); END;
CREATE TRIGGER results_only_running BEFORE INSERT ON backtest_results
  WHEN (SELECT status FROM research_runs WHERE run_id = NEW.run_id) IS NOT 'running'
  BEGIN SELECT RAISE(ABORT, 'results can be added only to a running run'); END;
CREATE TRIGGER results_no_update BEFORE UPDATE ON backtest_results
  BEGIN SELECT RAISE(ABORT, 'results are immutable'); END;
CREATE TRIGGER stats_only_running BEFORE INSERT ON statistical_results
  WHEN (SELECT status FROM research_runs WHERE run_id = NEW.run_id) IS NOT 'running'
  BEGIN SELECT RAISE(ABORT, 'statistics can be added only to a running run'); END;
CREATE TRIGGER stats_no_update BEFORE UPDATE ON statistical_results
  BEGIN SELECT RAISE(ABORT, 'statistics are immutable'); END;
CREATE TRIGGER audit_append_only BEFORE UPDATE ON audit_logs
  BEGIN SELECT RAISE(ABORT, 'audit log is append-only'); END;
CREATE TRIGGER audit_no_delete BEFORE DELETE ON audit_logs
  BEGIN SELECT RAISE(ABORT, 'audit log is append-only'); END;
