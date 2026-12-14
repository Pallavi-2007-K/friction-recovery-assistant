from datetime import datetime
import pandas as pd
import plotly.express as px
import streamlit as st

from src.friction_engine import score_dataset

st.set_page_config(
    page_title="AI Customer Journey Friction & Recovery Assistant",
    page_icon="🛒",
    layout="wide",
)

DATA_PATH = "data/raw_customers.csv"


@st.cache_data
def load_base_data(path: str) -> pd.DataFrame:
    return pd.read_csv(path)


def build_signal_breakdown(rec: pd.Series) -> list[dict]:
    signals = []
    retries = int(rec.get("payment_retries", 0))
    promo_failed = int(rec.get("promo_failed", 0))
    dwell = int(rec.get("dwell_time_sec", 0))
    past_returns = int(rec.get("past_returns", 0))
    cart_val = float(rec.get("cart_value", 0))
    action = str(rec.get("last_action", ""))

    signals.append({
        "Signal Source": "Journey Drop-Off Event",
        "Observed Value": f"{rec.get('journey_stage')} -> {action}",
        "Risk Impact": "Primary Trigger",
    })
    if retries > 0:
        signals.append({
            "Signal Source": "Payment Gateway Telemetry",
            "Observed Value": f"{retries} failed attempt(s)",
            "Risk Impact": f"+{min(retries * 5, 15)} pts",
        })
    if promo_failed > 0:
        signals.append({
            "Signal Source": "Promo & Coupon Engine",
            "Observed Value": f"{promo_failed} invalid/expired coupon attempt(s)",
            "Risk Impact": f"+{min(promo_failed * 4, 8)} pts",
        })
    if dwell >= 300:
        signals.append({
            "Signal Source": "Clickstream Dwell Behavioral",
            "Observed Value": f"{dwell}s high hesitation duration",
            "Risk Impact": "+5 pts" if dwell >= 400 else "Elevated",
        })
    if past_returns > 0:
        signals.append({
            "Signal Source": "Post-Purchase History",
            "Observed Value": f"{past_returns} prior return(s)",
            "Risk Impact": "Trust Sensitivity",
        })
    if cart_val >= 20000:
        signals.append({
            "Signal Source": "Cart Value Tier",
            "Observed Value": f"₹{cart_val:,.0f} (High-Value Cart)",
            "Risk Impact": "+5 pts",
        })
    signals.append({
        "Signal Source": "Voice of Customer / Chat NLP",
        "Observed Value": str(rec.get("support_chat_or_review", "N/A")),
        "Risk Impact": "Root-Cause Context",
    })
    return signals


if "recovery_log" not in st.session_state:
    st.session_state.recovery_log = []

if "custom_events" not in st.session_state:
    st.session_state.custom_events = []

st.title("AI-Powered Customer Journey Friction Detection & Recovery Assistant")
st.caption(
    "Unifies clickstream, payment logs, promo telemetry, order history, and customer feedback "
    "to diagnose drop-offs and orchestrate team-level recovery."
)

base_df = load_base_data(DATA_PATH)
if st.session_state.custom_events:
    combined_df = pd.concat([base_df, pd.DataFrame(st.session_state.custom_events)], ignore_index=True)
else:
    combined_df = base_df.copy()

scored_df = score_dataset(combined_df)

# Sidebar filters
st.sidebar.header("Control Panel & Filters")
tier_filter = st.sidebar.multiselect(
    "Risk Tier",
    options=["HIGH", "MEDIUM", "LOW"],
    default=["HIGH", "MEDIUM", "LOW"],
)
team_filter = st.sidebar.multiselect(
    "Responsible Team",
    options=sorted(scored_df["owner_team"].unique().tolist()),
    default=sorted(scored_df["owner_team"].unique().tolist()),
)

filtered_df = scored_df[
    scored_df["risk_tier"].isin(tier_filter) & scored_df["owner_team"].isin(team_filter)
].reset_index(drop=True)

# Top KPI row
triggered_ids = {item["Session ID"] for item in st.session_state.recovery_log}
active_recovered_val = sum(
    item["Est. Recovery (₹)"] for item in st.session_state.recovery_log
)

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Sessions Analyzed", len(filtered_df))
k2.metric("High-Risk Drop-Offs", int((filtered_df["risk_tier"] == "HIGH").sum()))
k3.metric("Cart Value at Risk", f"₹{filtered_df['cart_value'].sum():,.0f}")
k4.metric("Est. Recoverable Pool", f"₹{filtered_df['est_recoverable_value'].sum():,.0f}")
k5.metric("Triggered Workflows", len(triggered_ids), delta=f"₹{active_recovered_val:,.0f} queued")

st.divider()

tab1, tab2, tab3, tab4 = st.tabs([
    "Friction Inspector & Recovery",
    "Cross-Team & Funnel Analytics",
    "Live Session Simulator",
    f"Recovery Execution Log ({len(st.session_state.recovery_log)})",
])

with tab1:
    if filtered_df.empty:
        st.warning("No sessions match the current sidebar filters.")
    else:
        # Batch recovery action bar
        high_risk_df = filtered_df[filtered_df["risk_tier"] == "HIGH"]
        b1, b2 = st.columns([3, 1.2])
        with b1:
            st.info(
                f"**AI Triage Summary:** {len(high_risk_df)} high-risk session(s) detected across "
                f"{filtered_df['owner_team'].nunique()} teams. Select any session below to inspect AI signal attribution."
            )
        with b2:
            if st.button("Auto-Recover All High-Risk", width="stretch"):
                added_count = 0
                for _, hr in high_risk_df.iterrows():
                    if hr["session_id"] not in triggered_ids:
                        st.session_state.recovery_log.append({
                            "Timestamp": datetime.now().strftime("%H:%M:%S"),
                            "Session ID": hr["session_id"],
                            "Product": hr["product_name"],
                            "Friction Type": hr["friction_label"],
                            "Owner Team": hr["owner_team"],
                            "Channel": "WhatsApp + In-App",
                            "Est. Recovery (₹)": round(float(hr["est_recoverable_value"]), 0),
                            "Status": "Auto-Dispatched",
                        })
                        added_count += 1
                if added_count > 0:
                    st.rerun()

        col_left, col_right = st.columns([1.15, 1.1])

        with col_left:
            st.subheader("Prioritized Customer Drop-Off Queue")
            table_cols = [
                "session_id",
                "product_name",
                "cart_value",
                "friction_label",
                "friction_score",
                "risk_tier",
            ]
            st.dataframe(filtered_df[table_cols], width="stretch", hide_index=True, height=470)

        with col_right:
            st.subheader("AI Root-Cause & Recovery Workspace")
            selected_session = st.selectbox(
                "Select Session ID to Diagnose",
                options=filtered_df["session_id"].tolist(),
            )
            rec = filtered_df[filtered_df["session_id"] == selected_session].iloc[0]

            # Journey progression visual strip
            st.markdown(
                f"**Journey Path:** `Browse` $\\rightarrow$ `Add to Cart (₹{rec['cart_value']:,.0f})` "
                f"$\\rightarrow$ `{rec['journey_stage']}` $\\rightarrow$ "
                f":red[**Drop-Off ({rec['last_action']})**]"
            )

            m1, m2, m3 = st.columns(3)
            m1.metric("Friction Risk", f"{rec['friction_score']}/100", rec["risk_tier"])
            m2.metric("Recovery Chance", f"{int(rec['recovery_probability'] * 100)}%")
            m3.metric("Est. Recovery", f"₹{rec['est_recoverable_value']:,.0f}")

            st.error(f"**Diagnosed Friction:** {rec['friction_label']}\n\n**AI Explanation:** {rec['root_cause']}")

            with st.expander("View Multi-Signal AI Evidence Breakdown", expanded=True):
                st.dataframe(
                    pd.DataFrame(build_signal_breakdown(rec)),
                    width="stretch",
                    hide_index=True,
                )

            st.warning(
                f"**Assigned Team:** {rec['owner_team']}\n\n"
                f"**Recommended Intervention:** {rec['recovery_action']}"
            )

            c_chan, c_btn = st.columns([1, 1.3])
            with c_chan:
                channel = st.selectbox(
                    "Delivery Channel",
                    ["WhatsApp Instant", "Email Nudge", "In-App Banner", "Priority Support Call"],
                    key=f"chan_{selected_session}",
                )

            draft_msg = st.text_area(
                "AI-Personalized Recovery Message (Editable)",
                value=rec["customer_message"],
                height=90,
                key=f"msg_{selected_session}",
            )

            with c_btn:
                st.write("")
                st.write("")
                if st.button("Dispatch Recovery Action", type="primary", width="stretch"):
                    st.session_state.recovery_log.append({
                        "Timestamp": datetime.now().strftime("%H:%M:%S"),
                        "Session ID": selected_session,
                        "Product": rec["product_name"],
                        "Friction Type": rec["friction_label"],
                        "Owner Team": rec["owner_team"],
                        "Channel": channel,
                        "Est. Recovery (₹)": round(float(rec["est_recoverable_value"]), 0),
                        "Status": "Dispatched",
                    })
                    st.rerun()

            if selected_session in triggered_ids:
                st.success(f"Recovery workflow active for `{selected_session}`! Check Tab 4 for execution log.")

            with st.expander("Internal Team SOP / Fix Recommendation"):
                st.write(rec["internal_playbook"])

with tab2:
    if filtered_df.empty:
        st.info("Select at least one filter in the sidebar to view charts.")
    else:
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Drop-Off Volume by Friction Category")
            counts_df = (
                filtered_df.groupby("friction_label", as_index=False)
                .size()
                .rename(columns={"size": "sessions"})
                .sort_values("sessions", ascending=True)
            )
            fig_bar = px.bar(
                counts_df,
                x="sessions",
                y="friction_label",
                orientation="h",
                text="sessions",
                color="sessions",
                color_continuous_scale="Blues",
            )
            fig_bar.update_layout(yaxis_title="", xaxis_title="Sessions", showlegend=False, coloraxis_showscale=False)
            st.plotly_chart(fig_bar, width="stretch")

        with c2:
            st.subheader("Revenue at Risk by Responsible Team")
            team_df = (
                filtered_df.groupby("owner_team", as_index=False)["cart_value"]
                .sum()
                .sort_values("cart_value", ascending=False)
            )
            fig_pie = px.pie(team_df, values="cart_value", names="owner_team", hole=0.45)
            st.plotly_chart(fig_pie, width="stretch")

        st.subheader("Recoverable Value vs. Risk Score Matrix")
        fig_scatter = px.scatter(
            filtered_df,
            x="friction_score",
            y="cart_value",
            size="est_recoverable_value",
            color="risk_tier",
            hover_data=["session_id", "product_name", "friction_label", "owner_team"],
            labels={"friction_score": "AI Friction Score", "cart_value": "Cart Value (₹)"},
        )
        st.plotly_chart(fig_scatter, width="stretch")

with tab3:
    st.subheader("Live Customer Event Ingestion & AI Scoring")
    st.write("Test any new customer journey event in real time to see AI classification, root cause, and recovery action.")
    with st.form("sim_form"):
        f1, f2, f3 = st.columns(3)
        with f1:
            sim_id = st.text_input("Session ID", value="SESS_LIVE_01")
            sim_prod = st.text_input("Product Name", value="Sony Bravia 55in 4K TV")
            sim_cat = st.text_input("Category", value="Electronics")
            sim_val = st.number_input("Cart Value (₹)", min_value=50.0, value=54990.0, step=100.0)
        with f2:
            sim_stage = st.selectbox(
                "Journey Stage",
                ["Product_Page", "Cart_Promo", "Delivery_Check", "Policy_Check", "Cart_Review", "Checkout"],
            )
            sim_action = st.selectbox(
                "Last Action",
                [
                    "Payment_Failed",
                    "Product_Page_Loop",
                    "Checked_Delivery_Date",
                    "Shipping_Fee_Exit",
                    "Promo_Code_Error",
                    "Price_Comparison_Tabs",
                    "Return_Policy_Check",
                    "Post_Purchase_Complaint",
                ],
            )
            sim_retries = st.number_input("Payment Retries", min_value=0, max_value=10, value=2)
            sim_dwell = st.number_input("Dwell Time (sec)", min_value=0, max_value=3600, value=210)
        with f3:
            sim_promo_att = st.number_input("Promo Attempts", min_value=0, max_value=10, value=0)
            sim_promo_fail = st.number_input("Promo Failed", min_value=0, max_value=10, value=0)
            sim_returns = st.number_input("Past Returns", min_value=0, max_value=20, value=0)
            sim_chat = st.text_input("Chat / Review Signal", value="UPI payment timed out twice at bank screen")

        submitted = st.form_submit_button("Ingest & Score Session", type="primary")
        if submitted:
            new_record = {
                "session_id": sim_id,
                "product_name": sim_prod,
                "category": sim_cat,
                "cart_value": sim_val,
                "journey_stage": sim_stage,
                "last_action": sim_action,
                "payment_retries": sim_retries,
                "dwell_time_sec": sim_dwell,
                "promo_attempts": sim_promo_att,
                "promo_failed": sim_promo_fail,
                "past_returns": sim_returns,
                "support_chat_or_review": sim_chat,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
            st.session_state.custom_events.append(new_record)
            st.success(f"Session `{sim_id}` ingested and scored! Open Tab 1 to view its AI diagnosis.")

with tab4:
    st.subheader("Live Recovery Workflow Audit Trail")
    if not st.session_state.recovery_log:
        st.info("No recovery workflows dispatched yet. Trigger actions from Tab 1 to populate this live log.")
    else:
        log_df = pd.DataFrame(st.session_state.recovery_log)
        st.dataframe(log_df, width="stretch", hide_index=True)
        if st.button("Clear Execution Log"):
            st.session_state.recovery_log = []
            st.rerun()