# BRINC Florida Fire Intelligence

Live dashboard: https://shahanrealty-cyber.github.io/medassist-prospect-intelligence/

## Research engine
- Workflow: `.github/workflows/florida-fire-research.yml`
- Scanner: `research/scan_florida_fire.py`
- 67-county registry: `data/florida-jurisdictions.json`
- Published feed: `data/research-findings.json`
- Schedule: weekly Monday, 13:00 UTC. Local clock time shifts with daylight saving.
- Manual first run: GitHub repository → Actions → Florida Fire DFR Research → Run workflow.

The scanner runs statewide queries plus four county-specific query patterns for each of Florida's 67 counties, targeting county fire rescue, municipal fire departments, fire districts, public meetings, budgets, grants and procurement. It retrieves linked PDF records and extracts text with pypdf, retaining source URLs, evidence excerpts, detected dates, vendor and funding mentions, and PDF page references.

## Qualification rules
- Fire departments, fire-rescue departments, fire districts and fire-service agencies only.
- Police-only and sheriff-only programs are excluded.
- Joint initiatives are candidates only when fire participation is explicit.
- Generic UAS capability is not proof of DFR.
- DFR mentions are marked urgent for human review, not automatically labeled funded, purchased or operational.

## Coverage limitations
This is broad county-by-county discovery, not a guarantee of exhaustive retrieval. Search-engine indexing is incomplete; some local portals block automated retrieval, use dynamic JavaScript, require CAPTCHA, or publish scanned/image-only PDFs. Scanned PDFs need OCR, and municipal/fire-district portal inventories require ongoing validation. The scanner reports what it can retrieve; it must not imply a jurisdiction is clear merely because search returned no result. Direct portal integrations, OCR, and source-health monitoring are the next coverage upgrades.

## Dashboard data
The automated research feed is repository-backed and shared through GitHub Pages. Manual account edits remain browser-local in localStorage; export JSON backups regularly. Do not place confidential customer data, personal information, credentials or non-public company information in this public repository.
