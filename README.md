
# ChurnGuard — SaaS Churn Early Warning Agent

A transparent, rule-based customer-success agent built for the Ziro FDE @ Campus Round 3 assignment.

## Features
- Aggregates weekly logins, unresolved bugs, billing delays, CSAT and renewal dates.
- Computes a 0–100 account health score and Low / Medium / Critical risk category.
- Diagnoses likely friction points using explicit causal-rule heuristics.
- Produces a retention playbook, personalized email draft and structured CSM task.
- Extra credit: bug-resolution what-if simulation and CSM meeting briefing.
- CSV upload, scorecard export, meeting brief download and fail-safe validation.

## Run locally
1. Install Python 3.10 or newer.
2. Open this folder in VS Code.
3. Create and activate a virtual environment (optional but recommended).
4. Install dependencies:
   `pip install -r requirements.txt`
5. Start the app:
   `streamlit run app.py`

## CSV format
Required columns:
`customer_id, company, weekly_logins_previous, weekly_logins_current, unresolved_bugs, billing_overdue_days, csat, renewal_days, csm_name, csm_email`

CSAT must be between 0 and 5. Numeric fields must be non-negative. Invalid or missing required data is rejected.

## Scoring logic
The health score is built from five components:
- Product usage: 30 points. Points decrease with login decline.
- Unresolved bugs: 25 points. Five points are deducted per open bug, up to five bugs.
- Billing: 20 points. Points decrease with overdue days, up to 20.
- CSAT: 15 points, scaled from 0–5.
- Renewal timing: 10 points, scaled down when renewal is within 30 days.

Risk categories:
- Low: 70–100
- Medium: 40–69
- Critical: 0–39

These are transparent heuristic thresholds, not a trained statistical churn probability.

## Causal-rule heuristics
The agent flags:
- Billing friction when an invoice is at least 7 days overdue.
- Product issues when at least 3 bugs are unresolved.
- Engagement decline when weekly logins fall by at least 40%.
- Poor customer experience when CSAT is 2.5 or below.
- Upcoming renewal when renewal is within 14 days.

Multiple causes can be shown for one account. These are diagnostic hypotheses based on supplied signals, not proof of causation.

## Retention actions
The agent recommends escalation of bugs, billing follow-up, executive review for renewals within 30 days, re-onboarding for significant usage decline, and customer outreach for low CSAT. It drafts an email and CSM task but does not send emails, create real CRM tasks or book meetings.

## Safe failure case
If a CSV is missing required columns, contains blank customer IDs/company names, invalid numeric values, negative values, or CSAT above 5, the app stops and displays a validation error. It does not invent missing customer signals or silently fill values.

## How tested
Test the built-in six-customer dataset, including:
- Critical-risk accounts with falling logins, unresolved bugs, overdue billing and low CSAT.
- Healthy accounts with stable usage, no bugs and good CSAT.
- Medium-risk accounts with mixed signals.
Then upload a CSV with a missing column or invalid CSAT to confirm safe rejection.

## Limitations
- Uses mock/sample data unless an authorized CSV is uploaded.
- Rule-based scoring is not a calibrated churn probability.
- Actions are recommendations/drafts only; no external systems are contacted.
