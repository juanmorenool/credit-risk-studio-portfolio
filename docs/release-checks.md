# Release verification

## What travels with the code

- The default consumer demo is generated in memory from seed 90426, with 18,900 simulated historical loans and 2,200 separate simulated applicants.
- The six input CSV templates contain column headers only. The seven reference evidence files contain synthetic aggregates for reviewing and reproducing the demo.
- Test scenarios generate fictional rows during the run. No private CSV, account database, credential or external input is required. Do not stage data files used for local testing, uploads or exports. Use ignored local folders when saving them.

## Alternate input cases

| Product | Seed | Historical rows | New applications | Variation tested |
| --- | ---: | ---: | ---: | --- |
| Consumer | 71013 | 5,400 | 803 | Higher debt burden and prior delinquency in part of applicant pool |
| Cards | 28519 | 4,950 | 611 | Higher utilization in the prospective pool and revolving exposure |
| SME | 49607 | 4,500 | 467 | Weaker debt-service coverage in the prospective pool |

The outcomes are fictional and used to test data contracts, calculations and exports, not to establish real-world model performance. The test suite checks probabilities, exposure, stress invariance of approvals, segment aggregation, and rejection of malformed or overlapping CSVs. The optional Chromium run also reconciles each downloaded CSV after upload and checks that an invalid card input can be corrected without restarting.

To generate the six fictional CSVs for a manual review, run `python tests/synthetic_cases.py`. The files go to the ignored `local-data/synthetic-scenarios/` directory and are never overwritten. In the app, choose the corresponding product and June 2026 as the last observed month.

## Publication checklist

1. Start with a private empty repository. Push the existing `main` and version tags, rather than uploading the ZIP as a new history.
2. Confirm the Linux and Windows workflow runs, including the comparison of regenerated evidence. Do not claim a remote pass before seeing it.
3. Confirm ownership, expected visibility and the reuse/license choice before making the repo public. A project-wide open-source license is not selected by this release. The bundled fonts retain their own notices.
4. Use the latest patch as the featured release with concise notes and a real app capture. Keep previous versions as tags; do not rewrite commits or move tags.

See [local commands and optional browser dependencies](reproduce.md).
