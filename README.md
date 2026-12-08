# Credit Risk Studio

**Credit-policy simulation for a fictional Colombian consumer lender.** Compare approval rules, trace the expected losses on the customers who change decisions, and see how sensitive the answer is to underpredicted default risk.

**Key result:** the more permissive rule accepts **408 additional applicants** on the same synthetic pool. Their expected loss under the adverse scenario is **14.0% of their exposure**. That is a loss-only hurdle, not a profitability estimate.

![Terminal view: policy comparison and decision summary](docs/screens/03-Policy-comparison.png)

**Scope:** 18,900 synthetic historical credits, 2,200 separate synthetic applications, COP. Educational simulation; no client data, real-world forecasting or regulatory provisioning.

## Review it in two minutes

**English / Español:** choose **Language / Idioma** in the top bar. English opens by default; the active page, selections and staged files are retained when switching language during the session. CSV schemas remain in English for reproducibility and compatible imports. [Spanish interface preview](docs/screens/07-Comparacion-Espanol.png).

**Layout:** results come first in Portfolio, Policy comparison and Model validation. In the [Approval lab](docs/screens/02-Approval-lab.png), the scenario controls stay next to the live results on wide screens.

1. **[Portfolio](docs/screens/01-Portfolio.png):** compare historical cohorts at the same months on book. Blank cells mean that month has not been observed.
2. **[Policy comparison](docs/screens/03-Policy-comparison.png):** compare the same applicants under the same modeled stress. Open **Policy controls** to move the thresholds, then expand **Approvals that change** to inspect [who changes decision](docs/screens/04-Incremental-approvals.png), not just the net number.
3. **[Calibration](docs/screens/06-Model-validation.png):** out-of-time defaults were **20.7%** versus **18.0%** mean logistic PD. The [PD sensitivity view](docs/screens/05-PD-sensitivity.png) shows what happens if the modeled odds are higher, without fitting anything on held-out outcomes.

**Data included:** the app generates the fictional consumer portfolio and application pool at runtime using a fixed seed. No account or database download is required. [Synthetic-data design](docs/synthetic-data.md) explains what the generator assumes. [Input templates](templates/) are header-only CSVs; [review evidence](docs/evidence/) contains aggregate synthetic results, not loan-level records.

**Try different synthetic inputs:** open **Data**, choose consumer loans, cards or SME term loans, and upload the two matching CSVs. [Data panel](docs/screens/08-Data-panel.png) · [Mobile preview](docs/screens/09-Portfolio-mobile.png). Use fictional data only. Generate three optional sample pairs with `python tests/synthetic_cases.py`; the script writes to ignored local storage rather than adding raw input data to Git.


### Run locally

Python **3.12**. From the project folder on Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

On macOS/Linux, use `python3.12 -m venv .venv` and `.venv/bin/python` in the last two lines. Open **http://127.0.0.1:8501**. No database, API or account is required. `INICIAR_WINDOWS.bat` can launch an already configured environment; the lockfile is the reproducible reference.

## What the comparison shows

Policy A uses a blanket 12% PD ceiling. Policy B uses 18% generally and 12% for high debt burden. Both use the same logistic model, applicants and adverse scenario (1.60× PD odds; LGD 55% base and 65% adverse).

| Decision | A · Blanket | B · Targeted |
|---|---:|---:|
| Approvals | 973 (44.2%) | 1,381 (62.8%) |
| Approved exposure | COP 8.81bn | COP 13.22bn |
| Adverse expected loss | COP 668.6m | COP 1,287.7m |

The 408 B-only applicants have **14.6% average base PD**, **COP 4.41bn exposure** and **COP 619.1m adverse expected loss**. There are no A-only applicants under these specific settings. The symmetric decomposition attributes **COP 382.5m** to exposure and **COP 236.6m** to modeled loss per peso, with exactly the same total before rounding. See the [decision notes](docs/decisions/0001-time-and-policy.md) for why these components are descriptive.

If base default odds are hypothetically **1.25×** higher, policy B accepts **1,206** after reapplying the rule. Its adverse loss estimate is **COP 1.171bn** on that smaller book; revaluing the original 1,381 approvals instead raises it to **COP 1.544bn**. This is an illustrative sensitivity, not a fitted correction or a shift estimated from test data.

## Technical review

| Review question | Evidence |
|---|---|
| What was specified in the generator? | [Synthetic design vs. results](docs/synthetic-data.md), [data dictionary](docs/data-dictionary.md) |
| Is the out-of-time model genuinely separated? | [Model card](docs/model-card.md), [calibration diagnostics](docs/evidence/calibration-diagnostics.csv), [deciles](docs/evidence/calibration-deciles.csv) |
| Can I reproduce the decision numbers? | [Reproduction guide](docs/reproduce.md), [benchmark](docs/evidence/summary.json), [incremental approvals](docs/evidence/incremental-approvals.csv), [PD sensitivity](docs/evidence/pd-sensitivity.csv) |
| What changed in this release? | [Changelog](CHANGELOG.md) and versioned Git history |

`app.py` and `creditstudio/views/` handle the interface. `data.py` and `model.py` generate data and fit models. `policy.py`, `comparison.py` and `calibration.py` implement the estimates and checks. `python -m creditstudio.audit --output audit-output` regenerates the review tables without opening the app.

**Extensions:** cards and SME term loans have separate feature and exposure contracts and CSV templates, tested with synthetic fixtures. They are not separate validated portfolio demos or pre-trained models.

Design references: [CredLens](https://github.com/FilipePessoa30/CredLens) for separating evidence and interface; [Lending Club credit-risk demo](https://github.com/tubolyroli/lending-club-credit-risk) for communicating decisions. No code, assets or reported results were copied.

## Development and review

This is an AI-assisted portfolio implementation with iterative human review of the scope, scenarios and interface. This repository starts from the complete v2.4.1 snapshot. The development history is preserved separately. The project is for demonstration, not deployment or real lending decisions.

See [reproduction checks](docs/reproduce.md) and the [release verification guide](docs/release-checks.md).
