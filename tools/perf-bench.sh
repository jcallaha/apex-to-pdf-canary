#!/bin/sh
# One benchmark session against the dev org, for running at different times of day (by hand, cron or launchd).
# Raw timings go to ~/topdfcanary-perf (or $TOPDFCANARY_PERF_DIR); nothing in the repository changes.
# Afterwards: .venv/bin/python scripts/topdfcanary.py perf-summary, review perf/SUMMARY.md, commit it.
set -e
cd "$(dirname "$0")/.."
exec .venv/bin/python scripts/topdfcanary.py bench --target-org "${TARGET_ORG:-topdfcanary}" --samples "${SAMPLES:-10}" "$@"
