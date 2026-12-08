# Reproduce a review

Use Python 3.12 and the lockfile from the project root. See the [quick start](../README.md#run-locally) for platform-specific paths.

```bash
python -m pip install -r requirements-lock.txt
python -m pip check
python -m unittest discover -s tests -p "test_*.py" -v
python -m creditstudio.audit --output audit-output
python scripts/check_evidence.py
```

The checker compares the JSON and six generated CSVs in `audit-output/` with the [versioned evidence](evidence/). The file set, structure, row order, labels and integer counts must match. Only serialized decimal values have a tolerance: up to one COP for currency amounts, one unit of the last decimal place for non-monetary CSV values, and 1e-7 for other JSON decimals. Monetary evidence is in COP, not millions. A mismatch fails the command instead of replacing the checked-in baseline.

Tests cover horizon/censoring, temporal embargo, product-specific EAD, input rejection, stress without re-selection, approval monotonicity, loss reconciliation, and the Streamlit pages. The optional [browser smoke test](../tests/smoke_browser.py) requires Playwright and a Chromium executable (see its `CHROMIUM_PATH` and `CREDIT_STUDIO_URL` settings); it checks navigation, charts, widget changes, downloads, and alternate product CSV import.

[GitHub Actions configuration](../.github/workflows/checks.yml) is prepared for Linux and Windows post-publish. It has not run on GitHub. The automated tests and browser smoke test were run locally in a Linux cloud environment; that does not claim Windows execution or a live production deployment.

To verify the bilingual UI in a running server, run `python tests/smoke_language.py` with Playwright, a Chromium executable in `CHROMIUM_PATH` and the URL in `CREDIT_STUDIO_URL`. The browser switches languages after a non-default model and threshold, verifies byte-for-byte CSV parity, and verifies that staged product data remain loaded. Imported user-specified segment values, CSV schema identifiers, and engine error details are not machine-translated.

Optional additional browser coverage: `python tests/smoke_new_data.py` uploads three newly generated synthetic datasets and reconciles the downloaded loan-level CSV against the engine. See [release checks](release-checks.md).
