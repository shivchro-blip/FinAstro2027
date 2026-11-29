-- Rollback of schema version 1: drops every Nitya Yoga table (the parent project has no tables here).
DROP TRIGGER IF EXISTS audit_no_delete; DROP TRIGGER IF EXISTS audit_append_only;
DROP TRIGGER IF EXISTS stats_no_update; DROP TRIGGER IF EXISTS stats_only_running;
DROP TRIGGER IF EXISTS results_no_update; DROP TRIGGER IF EXISTS results_only_running;
DROP TRIGGER IF EXISTS obs_no_delete; DROP TRIGGER IF EXISTS obs_no_update; DROP TRIGGER IF EXISTS obs_only_running;
DROP TRIGGER IF EXISTS runs_no_delete; DROP TRIGGER IF EXISTS runs_immutable;
DROP TABLE IF EXISTS audit_logs; DROP TABLE IF EXISTS statistical_results; DROP TABLE IF EXISTS backtest_results;
DROP TABLE IF EXISTS aligned_observations; DROP TABLE IF EXISTS research_runs; DROP TABLE IF EXISTS data_quality_reports;
DROP TABLE IF EXISTS validation_results; DROP TABLE IF EXISTS yoga_intervals; DROP TABLE IF EXISTS astronomical_positions;
DROP TABLE IF EXISTS market_sessions; DROP TABLE IF EXISTS market_data; DROP TABLE IF EXISTS market_data_imports;
DROP TABLE IF EXISTS market_data_sources; DROP TABLE IF EXISTS research_configurations; DROP TABLE IF EXISTS yoga_classifications;
DROP TABLE IF EXISTS research_projects;
