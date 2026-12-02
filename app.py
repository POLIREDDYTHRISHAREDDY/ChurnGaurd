
import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="ChurnGuard | Ziro FDE",
    page_icon="🛡️",
    layout="wide"
)

REQUIRED = [
    "customer_id", "company", "weekly_logins_previous",
    "weekly_logins_current", "unresolved_bugs",
    "billing_overdue_days", "csat", "renewal_days",
    "csm_name", "csm_email"
]

SAMPLE = pd.DataFrame([
    ["C-1001", "Northstar Health", 42, 12, 5, 18, 2.1, 12, "Aarav", "aarav@example.com"],
    ["C-1002", "BluePeak Finance", 30, 27, 0, 0, 4.6, 95, "Meera", "meera@example.com"],
    ["C-1003", "UrbanCart", 25, 15, 2, 0, 3.4, 35, "Rohan", "rohan@example.com"],
    ["C-1004", "CloudNest", 50, 48, 1, 7, 4.0, 8, "Isha", "isha@example.com"],
    ["C-1005", "Vertex Logistics", 18, 4, 4, 32, 1.8, 20, "Kabir", "kabir@example.com"],
    ["C-1006", "GreenGrid Energy", 36, 31, 0, 0, 4.8, 180, "Anaya", "anaya@example.com"],
], columns=REQUIRED)


# -------------------------------
# DATA VALIDATION
# -------------------------------

def validate_data(df):
    missing = [c for c in REQUIRED if c not in df.columns]

    if missing:
        return False, "Missing required columns: " + ", ".join(missing)

    if df.empty:
        return False, "The uploaded dataset has no customer rows."

    numeric = [
        "weekly_logins_previous",
        "weekly_logins_current",
        "unresolved_bugs",
        "billing_overdue_days",
        "csat",
        "renewal_days"
    ]

    for col in numeric:
        df[col] = pd.to_numeric(df[col], errors="coerce")

        if df[col].isna().any():
            return False, f"Invalid numeric values in {col}."

        if (df[col] < 0).any():
            return False, f"Negative values are not valid in {col}."

    if (df["csat"] > 5).any():
        return False, "CSAT must be between 0 and 5."

    if df["company"].isna().any() or df["customer_id"].isna().any():
        return False, "Customer ID and company cannot be blank."

    return True, "Data validation passed."


# -------------------------------
# CUSTOMER HEALTH SCORING
# -------------------------------

def score_customer(row, bugs_override=None):

    bugs = int(
        row["unresolved_bugs"]
        if bugs_override is None
        else bugs_override
    )

    prev = float(row["weekly_logins_previous"])
    curr = float(row["weekly_logins_current"])

    drop = 0 if prev <= 0 else max(0, (prev - curr) / prev)

    usage_score = max(0, 30 * (1 - min(drop, 1)))

    bug_score = max(0, 25 - min(bugs, 5) * 5)

    billing_score = (
        20 if row["billing_overdue_days"] == 0
        else max(0, 20 - min(row["billing_overdue_days"], 20))
    )

    csat_score = max(
        0, min(15, float(row["csat"]) / 5 * 15)
    )

    renewal_score = (
        10 if row["renewal_days"] > 30
        else max(0, float(row["renewal_days"]) / 30 * 10)
    )

    total = round(
        usage_score + bug_score + billing_score
        + csat_score + renewal_score
    )

    risk = (
        "Low" if total >= 70
        else "Medium" if total >= 40
        else "Critical"
    )

    return {
        "health_score": total,
        "risk": risk,
        "usage_drop_pct": round(drop * 100, 1),
        "usage_points": round(usage_score, 1),
        "bug_points": round(bug_score, 1),
        "billing_points": round(billing_score, 1),
        "csat_points": round(csat_score, 1),
        "renewal_points": round(renewal_score, 1)
    }


# -------------------------------
# ROOT CAUSE DIAGNOSIS
# -------------------------------

def diagnose(row, score):

    causes = []

    if row["billing_overdue_days"] >= 7:
        causes.append((
            "Billing friction",
            f"Invoice is {int(row['billing_overdue_days'])} days overdue."
        ))

    if row["unresolved_bugs"] >= 3:
        causes.append((
            "Unresolved product issues",
            f"{int(row['unresolved_bugs'])} bugs remain unresolved."
        ))

    if score["usage_drop_pct"] >= 40:
        causes.append((
            "Declining product engagement",
            f"Weekly logins fell by {score['usage_drop_pct']}%."
        ))

    if row["csat"] <= 2.5:
        causes.append((
            "Poor customer experience",
            f"CSAT is {row['csat']}/5."
        ))

    if row["renewal_days"] <= 14:
        causes.append((
            "Upcoming renewal",
            f"Contract renews in {int(row['renewal_days'])} days."
        ))

    if not causes:
        causes.append((
            "No strong warning signal",
            "Current customer signals look stable."
        ))

    return causes


# -------------------------------
# RETENTION PLAYBOOK
# -------------------------------

def retention_plan(row, score, causes):

    critical = score["risk"] == "Critical"
    actions = []

    if score["risk"] != "Low":
        actions.append(
            f"Create an urgent CSM follow-up task and assign it to {row['csm_name']}."
        )

    if row["unresolved_bugs"] > 0:
        actions.append(
            f"Escalate {int(row['unresolved_bugs'])} unresolved support bugs."
        )

    if row["billing_overdue_days"] > 0:
        actions.append(
            "Ask Finance to confirm invoice status and resolve billing blockers."
        )

    if row["renewal_days"] <= 30:
        actions.append(
            "Schedule an executive review before the renewal date."
        )

    if score["usage_drop_pct"] >= 30:
        actions.append(
            "Offer a guided re-onboarding session."
        )

    if row["csat"] <= 3:
        actions.append(
            "Contact the customer and agree on a recovery plan."
        )

    if not actions:
        actions.append(
            "Continue regular customer-success check-ins."
        )

    subject = f"Let's improve your experience with {row['company']}"

    body = (
        f"Hi {row['company']} team,\n\n"
        "We noticed a few signals that suggest your team may not "
        "be getting the full value from our platform.\n\n"
        "We would appreciate the chance to understand your concerns "
        "and agree on practical next steps.\n\n"
        "Could we arrange a short check-in?\n\n"
        "Thank you,\nCustomer Success Team"
    )

    task = {
        "title": f"{'URGENT: ' if critical else ''}Churn-risk follow-up — {row['company']}",
        "assignee": row["csm_name"],
        "priority": "Urgent" if critical else (
            "High" if score["risk"] == "Medium" else "Normal"
        ),
        "description": (
            "Review account health, contact customer, "
            "coordinate action owners and record next steps."
        )
    }

    return actions, subject, body, task


# -------------------------------
# MEETING BRIEF GENERATOR
# -------------------------------

def money_safe_brief(row, score, causes, actions):

    brief = f"""CUSTOMER SUCCESS MEETING BRIEF

Account: {row['company']} ({row['customer_id']})
CSM: {row['csm_name']}

Health Score: {score['health_score']}/100
Risk Level: {score['risk']}

CUSTOMER HEALTH SIGNALS

Weekly logins:
{int(row['weekly_logins_previous'])} previously → {int(row['weekly_logins_current'])} currently

Login drop: {score['usage_drop_pct']}%
Unresolved bugs: {int(row['unresolved_bugs'])}
Billing overdue: {int(row['billing_overdue_days'])} days
CSAT: {row['csat']}/5
Renewal: {int(row['renewal_days'])} days

KEY CUSTOMER FRUSTRATIONS

"""

    for name, detail in causes:
        brief += f"• {name}: {detail}\n"

    brief += "\nRECOMMENDED DISCUSSION POINTS\n\n"

    for action in actions:
        brief += f"• {action}\n"

    brief += """
MEETING OBJECTIVE

Confirm the root cause, assign action owners
and agree on a follow-up date.
"""

    return brief


# -------------------------------
# SIDEBAR AND DATA UPLOAD
# -------------------------------

with st.sidebar:

    st.header("Customer data")

    uploaded = st.file_uploader(
        "Upload customer CSV",
        type=["csv"]
    )

    st.caption(
        "Use the sample dataset first, or upload a CSV "
        "with the required columns."
    )

    if uploaded:
        try:
            raw = pd.read_csv(uploaded)
        except Exception as e:
            st.error(f"Could not read CSV: {e}")
            st.stop()
    else:
        raw = SAMPLE.copy()

    valid, message = validate_data(raw.copy())

    st.caption(message)

    if not valid:
        st.error("Fix the CSV to continue.")
        st.stop()

    df = raw.copy()

    for col in [
        "weekly_logins_previous",
        "weekly_logins_current",
        "unresolved_bugs",
        "billing_overdue_days",
        "renewal_days"
    ]:
        df[col] = df[col].astype(int)


# -------------------------------
# MAIN DASHBOARD
# -------------------------------

st.title("🛡️ ChurnGuard")

st.caption(
    "SaaS Churn Early Warning Agent · Ziro FDE @ Campus Round 3"
)

st.markdown(
    "Identify at-risk SaaS accounts, understand warning signals "
    "and prepare a customer-retention playbook."
)


# Calculate customer scores

results = []

for _, r in df.iterrows():

    s = score_customer(r)

    results.append({
        "customer_id": r["customer_id"],
        "company": r["company"],
        "health_score": s["health_score"],
        "risk": s["risk"],
        "usage_drop_pct": s["usage_drop_pct"]
    })

summary = pd.DataFrame(results)


# Dashboard metrics

critical_count = int((summary.risk == "Critical").sum())
medium_count = int((summary.risk == "Medium").sum())
low_count = int((summary.risk == "Low").sum())

c1, c2, c3, c4 = st.columns(4)

c1.metric("Customers monitored", len(df))
c2.metric("Critical risk", critical_count)
c3.metric("Medium risk", medium_count)
c4.metric("Low risk", low_count)


# Risk overview

st.subheader("Account risk overview")

st.dataframe(
    summary.sort_values("health_score"),
    use_container_width=True,
    hide_index=True
)

csv_out = summary.to_csv(index=False).encode("utf-8")

st.download_button(
    "Download risk scorecard CSV",
    csv_out,
    "churn_risk_scorecard.csv",
    "text/csv",
    key="risk_csv_download"
)


# -------------------------------
# INVESTIGATE AN ACCOUNT
# -------------------------------

st.divider()

st.subheader("Investigate an account")

selected_id = st.selectbox(
    "Choose customer",
    df["customer_id"].astype(str).tolist()
)

row = df[
    df["customer_id"].astype(str) == selected_id
].iloc[0]

score = score_customer(row)

causes = diagnose(row, score)

actions, subject, body, task = retention_plan(
    row, score, causes
)


# Account metrics

a, b, c = st.columns(3)

a.metric("Health score", f"{score['health_score']}/100")
b.metric("Risk level", score["risk"])
c.metric("Weekly login drop", f"{score['usage_drop_pct']}%")


# Score breakdown

st.markdown("#### Health score breakdown")

breakdown = pd.DataFrame({
    "Signal": [
        "Product usage",
        "Open bugs",
        "Billing",
        "CSAT",
        "Renewal"
    ],
    "Points earned": [
        score["usage_points"],
        score["bug_points"],
        score["billing_points"],
        score["csat_points"],
        score["renewal_points"]
    ],
    "Maximum points": [30, 25, 20, 15, 10]
})

st.dataframe(
    breakdown,
    use_container_width=True,
    hide_index=True
)


# Root cause

st.markdown("#### Root-cause diagnosis")

for name, detail in causes:
    st.write(f"**{name}:** {detail}")


# Retention actions

st.markdown("#### Retention playbook")

for i, action in enumerate(actions, 1):
    st.write(f"{i}. {action}")


# Email draft

with st.expander("Personalized customer email draft"):

    st.write("**Subject:** " + subject)

    st.text_area(
        "Email body",
        body,
        height=190,
        key="customer_email"
    )

    st.caption("Draft only — no email is sent automatically.")


# CSM task

with st.expander("CSM task and executive review"):

    st.write(f"**Task:** {task['title']}")
    st.write(f"**Assignee:** {task['assignee']}")
    st.write(f"**Priority:** {task['priority']}")

    st.write(task["description"])

    if row["renewal_days"] <= 30:

        st.info(
            "Executive review recommended before renewal. "
            "This is a recommendation, not a real calendar booking."
        )

    else:

        st.write(
            "No immediate executive review trigger "
            "based on the 30-day renewal rule."
        )


# -------------------------------
# RETENTION SCENARIO SIMULATOR
# ONLY ONE INSTANCE
# -------------------------------

st.divider()

st.subheader("Retention Scenario Simulator")

st.caption(
    "Explore how resolving open support bugs "
    "could improve customer health."
)

with st.container(border=True):

    st.markdown("### What happens if we resolve customer issues?")

    bug_count = int(row["unresolved_bugs"])

    if bug_count > 0:

        fixed_bugs = st.slider(
            "Number of open bugs resolved",
            min_value=0,
            max_value=bug_count,
            value=0,
            key="retention_bug_slider"
        )

    else:

        fixed_bugs = 0

        st.success(
            "This customer has no unresolved bugs."
        )

    future_score = score_customer(
        row,
        bugs_override=bug_count - fixed_bugs
    )

    delta = (
        future_score["health_score"]
        - score["health_score"]
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Current Health",
        f"{score['health_score']}/100"
    )

    col2.metric(
        "Projected Health",
        f"{future_score['health_score']}/100",
        delta=f"{delta:+d} points"
    )

    col3.metric(
        "Bugs Resolved",
        f"{fixed_bugs}/{bug_count}"
    )

    st.progress(
        future_score["health_score"] / 100
    )

    st.write(
        f"Projected Risk Level: **{future_score['risk']}**"
    )

    st.caption(
        "This is a rule-based estimate, not a guarantee "
        "that the customer will renew."
    )


# -------------------------------
# CUSTOMER SUCCESS MEETING BRIEF
# ONLY ONE INSTANCE
# -------------------------------

st.divider()

st.subheader("Customer Success Meeting Brief")

st.caption(
    "A structured briefing to help Customer Success Managers "
    "prepare for customer meetings."
)

brief = money_safe_brief(
    row,
    score,
    causes,
    actions
)

with st.container(border=True):

    col1, col2 = st.columns([3, 1])

    with col1:

        st.markdown(f"### {row['company']}")

        st.caption(
            f"Customer ID: {row['customer_id']} | "
            f"CSM: {row['csm_name']}"
        )

    with col2:

        st.metric(
            "Health Score",
            f"{score['health_score']}/100"
        )

    st.divider()

    st.markdown("#### Customer Health Signals")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Login Drop",
        f"{score['usage_drop_pct']}%"
    )

    c2.metric(
        "Open Bugs",
        int(row["unresolved_bugs"])
    )

    c3.metric(
        "CSAT",
        f"{row['csat']}/5"
    )

    c4.metric(
        "Renewal",
        f"{int(row['renewal_days'])} days"
    )

    st.divider()

    st.markdown("#### Key Customer Frustrations")

    for name, detail in causes:

        st.markdown(
            f"- **{name}:** {detail}"
        )

    st.divider()

    st.markdown("#### Recommended Discussion Points")

    for action in actions:

        st.markdown(f"- {action}")

    st.info(
        "Meeting objective: Confirm the root cause, "
        "assign action owners and agree on a follow-up date."
    )


# Meeting brief download

st.download_button(
    "Download Meeting Brief",
    brief,
    f"{selected_id}_meeting_brief.txt",
    "text/plain",
    type="primary",
    key="meeting_brief_download"
)


# -------------------------------
# SAFETY AND LIMITATIONS
# -------------------------------

st.divider()

st.subheader("Safety and limitations")

st.info(
    "ChurnGuard uses transparent heuristic rules on mock or "
    "uploaded data. Its risk category is an early-warning indicator, "
    "not a statistically trained churn probability. It does not send "
    "emails, create real CRM tasks or book meetings. Invalid or "
    "incomplete data is rejected rather than silently guessed."
)

st.caption(
    "Demo data is fictional. Replace it with authorized customer data only."
)
