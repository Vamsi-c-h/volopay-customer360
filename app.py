import streamlit as st
import pandas as pd
from groq import Groq
from dotenv import load_dotenv
import os

# -----------------------------
# Page Configuration
# -----------------------------
st.set_page_config(
    page_title="Customer 360 AI Dashboard",
    page_icon="📊",
    layout="wide"
)

# -----------------------------
# Load Environment Variables
# -----------------------------
load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    api_key = st.secrets["GROQ_API_KEY"]

client = Groq(api_key=api_key)

# -----------------------------
# Sidebar
# -----------------------------
with st.sidebar:
    st.title("📊 Customer 360")
    st.markdown("---")

    st.markdown("### Data Sources")

    st.success("✅ CRM")
    st.success("✅ Support")
    st.success("✅ Emails")
    st.success("✅ Internal Notes")
    st.success("✅ Product Usage")

    st.markdown("---")

    st.markdown("### AI Engine")
    st.info("Groq • Llama 3.3 70B")

    st.markdown("---")
    st.caption("Prototype built for the Volopay Growth Squad Assessment")

st.title("📊 Customer 360 AI Dashboard")
st.markdown(
    """
Unified customer intelligence across **CRM**, **Support**, **Emails**, **Internal Notes**, and **Product Usage**.

Helping **Sales**, **Growth**, **Customer Success**, and **Partnerships** teams understand customer context in seconds.
"""
)

# -----------------------------
# Load Data
# -----------------------------
crm = pd.read_csv("data/crm.csv")
support = pd.read_csv("data/support.csv")
emails = pd.read_csv("data/emails.csv")
slack = pd.read_csv("data/slack.csv")
usage = pd.read_csv("data/usage.csv")

# -----------------------------
# Merge Data
# -----------------------------
df = crm.merge(support, on="Customer")
df = df.merge(emails, on="Customer")
df = df.merge(slack, on="Customer")
df = df.merge(usage, on="Customer")

# -----------------------------
# Customer Selector
# -----------------------------
customer = st.selectbox(
    "Select Customer",
    df["Customer"].tolist()
)

row = df[df["Customer"] == customer].iloc[0]

st.header(f"🏢 {row['Customer']}")

# -----------------------------
# Health Score
# -----------------------------

score = 100

if row["Health"] == "Poor":
    score -= 35
elif row["Health"] == "Medium":
    score -= 20
elif row["Health"] == "Good":
    score -= 10

score -= row["Ticket_Count"] * 5

renewal = pd.to_datetime(row["Renewal_Date"])
days_left = (renewal - pd.Timestamp.today().normalize()).days

if days_left < 30:
    score -= 15

score = max(0, min(100, score))

if score >= 80:
    health_badge = "🟢 Healthy"
elif score >= 60:
    health_badge = "🟡 Monitor"
else:
    health_badge = "🔴 At Risk"

col1, col2, col3, col4, col5 = st.columns(5)

col1.metric("MRR", f"${row['MRR']:,}")
col2.metric("Health Score", f"{score}/100")
col3.metric("Status", health_badge)
col4.metric("Support Tickets", row["Ticket_Count"])
col5.metric("Owner", row["Owner"])

st.divider()

# -----------------------------
# Details
# -----------------------------
left, right = st.columns(2)

with left:
    st.subheader("📁 CRM Information")

    st.write("**Stage:**", row["Stage"])
    st.write("**Renewal Date:**", row["Renewal_Date"])

    st.subheader("Product Usage")

    st.write("**Weekly Logins:**", row["Weekly_Logins"])
    usage_percent = int(str(row["Feature_Usage"]).replace("%",""))

    st.write(f"**Feature Usage:** {usage_percent}%")

    st.progress(usage_percent)

with right:

    st.subheader("🎧 Support History")

    st.write("**Last Issue:**", row["Last_Issue"])
    st.write("**Priority:**", row["Priority"])

    if row["Priority"] == "High":
        st.error("High Priority")

    elif row["Priority"] == "Medium":
        st.warning("Medium Priority")

    elif row["Priority"] == "Low":
        st.success("Low Priority")

    st.subheader("📧 Latest Customer Email")

    st.info(row["Recent_Email"])

st.divider()

st.subheader("📝 Internal Team Notes")

st.warning(row["Internal_Note"])

st.divider()

st.subheader("🚦 Business Signals")

signals = []

renewal = pd.to_datetime(row["Renewal_Date"])
days_left = (renewal - pd.Timestamp.today().normalize()).days

if days_left < 30:
    signals.append(f"⚠️ Renewal due in {days_left} days")

if row["Ticket_Count"] >= 3:
    signals.append("⚠️ High support activity")

if row["Health"] in ["Poor", "Medium"]:
    signals.append("📉 Customer engagement needs attention")

if "Expansion" in row["Internal_Note"]:
    signals.append("💰 Upsell opportunity identified")

if "pricing" in row["Recent_Email"].lower():
    signals.append("💵 Pricing discussion expected")

for signal in signals:
    st.write(signal)

st.divider()

st.subheader("🤖 AI Customer Intelligence")

customer_context = f"""
Customer Name: {row['Customer']}
Owner: {row['Owner']}
MRR: {row['MRR']}
Stage: {row['Stage']}
Renewal Date: {row['Renewal_Date']}

Support Tickets: {row['Ticket_Count']}
Latest Support Issue: {row['Last_Issue']}
Priority: {row['Priority']}

Recent Customer Email:
{row['Recent_Email']}

Internal Note:
{row['Internal_Note']}

Weekly Logins: {row['Weekly_Logins']}
Feature Usage: {row['Feature_Usage']}
Health: {row['Health']}
"""

prompt = f"""
You are a Senior Customer Success Manager at a B2B SaaS company.

Analyze the customer profile below.

Think like an experienced Customer Success leader.

Your objective is to help Sales, Growth and Customer Success teams prepare for their next interaction.

Keep the response practical.

Avoid generic advice.

Provide exactly the following sections.

### Customer Summary
Write 2-3 concise sentences.

### Risks
Provide 3-5 bullet points.

### Opportunities
Provide 3-5 bullet points.

### Next Best Action
Recommend one clear action with a reason.

Customer Information:

{customer_context}
"""

with st.spinner("🧠 AI is analyzing customer context..."):

    response = client.chat.completions.create(
    model="llama-3.3-70b-versatile",
    messages=[
        {
            "role": "system",
            "content": "You are a senior Customer Success Manager who analyzes customer accounts and recommends business actions."
        },
        {
            "role": "user",
            "content": prompt
        }
    ],
    temperature=0.4,
)

ai_response = response.choices[0].message.content

sections = {
    "Customer Summary": "",
    "Risks": "",
    "Opportunities": "",
    "Next Best Action": ""
}

current_section = None

for line in ai_response.split("\n"):

    line = line.strip()

    if "Customer Summary" in line:
        current_section = "Customer Summary"
        continue

    elif "Risks" in line:
        current_section = "Risks"
        continue

    elif "Opportunities" in line:
        current_section = "Opportunities"
        continue

    elif "Next Best Action" in line:
        current_section = "Next Best Action"
        continue

    if current_section:
        sections[current_section] += line + "\n"

st.subheader("📋 Customer Summary")
st.success(sections["Customer Summary"].strip())

st.subheader("⚠️ Risks")
st.error(sections["Risks"].strip())

st.subheader("💡 Opportunities")
st.info(sections["Opportunities"].strip())

st.subheader("🎯 Next Best Action")
st.success(sections["Next Best Action"].strip())

st.divider()

st.caption(
    "Built using Streamlit • Pandas • Groq API • Llama 3.3 • Python"
)