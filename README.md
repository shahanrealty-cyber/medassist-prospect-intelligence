# BRINC Florida Fire Intelligence

Florida fire-service prospecting dashboard and weekly public-web research pipeline.

## Live dashboard
https://shahanrealty-cyber.github.io/medassist-prospect-intelligence/

## Automated research engine
- GitHub Actions workflow: `.github/workflows/florida-fire-research.yml`
- Scanner: `research/scan_florida_fire.py`
- Published feed: `data/research-findings.json`
- Schedule: Mondays at 13:00 UTC (08:00 Eastern during standard time; 09:00 during daylight time).
- Manual run: repository **Actions** tab → **Florida Fire DFR Research** → **Run workflow**.

The scanner searches the public web for Florida fire-service DFR, drone and UAS discussions, budgets, grants and procurement references. It retains the result title, snippet, direct result URL, search query, scan timestamp and review classification. New feed records are committed to the repository and displayed in the dashboard automatically after GitHub Pages republishes.

## Evidence and qualification rules
- Fire departments, fire-rescue departments, fire districts and fire-service agencies only.
- Police-only and sheriff-only programs are excluded.
- Joint police/fire programs qualify only when fire participation is explicit in the result.
- An ordinary UAS/drone capability is not proof of DFR.
- Search-result snippets are discovery leads, not primary-source verification. Open the linked record, capture the exact agenda item or document passage, meeting/publication date, funding and decision status before qualifying an opportunity.
- DFR keyword matches are marked for urgent human review, not automatically declared operational or funded.
- This search is not exhaustive coverage of every city, county, fire district or procurement portal. Portal-specific connectors and primary-document parsing remain future enhancements.

## Local account data
The original account editor remains local-first and stores manual edits in browser localStorage. Use its JSON export/import for backups and transfer between browsers. The automated research feed is repository-backed and shared through GitHub Pages; it is separate from locally edited account records.

## Public repository warning
This repository and dashboard are public. Do not add confidential customer information, personal data, credentials, internal BRINC material or non-public sales notes.
