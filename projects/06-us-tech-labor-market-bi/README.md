# Project 06: US Tech Labor & Sponsorship Market Intelligence

## Overview
100% public civic & economic analytics over **USCIS H-1B Employer Data Hub** aggregate statistics (zero personal job-search data):
- **Entity Resolution (`etl/build_labor_market.py`):** Token-boundary canonical mapping merging legal subsidiaries (e.g., `Amazon.com Services LLC` + `Amazon Web Services Inc.` → `Amazon`) without substring false positives.
- **Metrics:** Initial vs Continuing Approvals, Approval Rate %, Tier Benchmarks (MAANG, AI & Compute, Data & AI, Enterprise Cloud), and Median Wage distributions.
