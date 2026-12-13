from pathlib import Path

import pandas as pd
import streamlit as st

from modules.preprocessing import preprocess_transactions
from modules.graph_builder import (
    build_transaction_graph,
    get_graph_statistics
)
from modules.mule_detection import detect_mule_candidates
from modules.layering_detection import detect_layered_paths
from modules.cycle_detection import detect_circular_transactions
from modules.risk_scoring import calculate_risk_scores
from modules.ml_model import detect_anomalous_accounts


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="TraceGraph | Financial Intelligence",
    page_icon="🔍",
    layout="wide"
)


# --------------------------------------------------
# CUSTOM STYLING
# --------------------------------------------------

st.markdown(
    """
    <style>
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }

    [data-testid="stMetric"] {
        background-color: rgba(128, 128, 128, 0.08);
        padding: 18px;
        border-radius: 12px;
        border: 1px solid rgba(128, 128, 128, 0.2);
    }

    .main-title {
        font-size: 2.4rem;
        font-weight: 750;
        margin-bottom: 0;
    }

    .subtitle {
        opacity: 0.7;
        margin-bottom: 25px;
    }
    </style>
    """,
    unsafe_allow_html=True
)


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.markdown(
    '<div class="main-title">🔍 TraceGraph</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'Financial Intelligence & Suspicious Transaction Network Detection'
    '</div>',
    unsafe_allow_html=True
)


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

st.sidebar.title("TRACEGRAPH")

st.sidebar.caption("Financial Intelligence Platform")

st.sidebar.divider()

page = st.sidebar.radio(
    "NAVIGATION",
    [
        "Overview",
        "Suspicious Watchlist",
        "Account Investigation",
        "Detection Results"
    ]
)

st.sidebar.divider()

st.sidebar.info(
    """
    TraceGraph identifies potentially suspicious
    financial transaction patterns using graph
    analytics and machine learning.

    Detection results are investigation leads,
    not proof of criminal activity.
    """
)


# --------------------------------------------------
# DATA UPLOAD
# --------------------------------------------------

st.subheader("Transaction Data")

uploaded_file = st.file_uploader(
    "Upload transaction CSV",
    type=["csv"],
    help=(
        "Required columns: transaction_id, sender_id, "
        "receiver_id, amount, timestamp"
    )
)

if uploaded_file is not None:

    try:
        raw_df = pd.read_csv(uploaded_file)

        dataset_source = "Uploaded dataset"

    except Exception as error:

        st.error(f"Unable to read CSV: {error}")
        st.stop()

else:

    sample_path = (
        Path(__file__).parent
        / "data"
        / "sample_transactions.csv"
    )

    if not sample_path.exists():

        st.warning(
            "Upload a transaction CSV to begin analysis."
        )

        st.stop()

    raw_df = pd.read_csv(sample_path)

    dataset_source = "Built-in synthetic demonstration dataset"


st.caption(f"Dataset source: {dataset_source}")


# --------------------------------------------------
# TRANSACTION PROCESSING PIPELINE
# --------------------------------------------------

with st.spinner("Processing transaction network..."):

    try:

        # Step 1: Preprocessing
        cleaned_df, cleaning_report = (
            preprocess_transactions(raw_df)
        )

        # Step 2: Graph construction
        transaction_graph = build_transaction_graph(
            cleaned_df
        )

        graph_stats = get_graph_statistics(
            transaction_graph
        )

        # Step 3: Money-mule detection
        mule_results = detect_mule_candidates(
            cleaned_df
        )

        # Step 4: Layered transaction detection
        layering_results = detect_layered_paths(
            cleaned_df
        )

        # Step 5: Circular transaction detection
        cycle_results = detect_circular_transactions(
            cleaned_df
        )

        # Step 6: Risk scoring
        risk_results = calculate_risk_scores(
            cleaned_df,
            mule_candidates=mule_results,
            layered_paths=layering_results,
            circular_cycles=cycle_results
        )

        # Step 7: Machine learning
        anomaly_results = detect_anomalous_accounts(
            cleaned_df,
            contamination=0.10,
            random_state=42
        )

    except Exception as error:

        st.error(
            f"Analysis failed: {error}"
        )

        st.info(
            "Check your transaction dataset and try again."
        )

        st.stop()


# --------------------------------------------------
# COMMON DATA
# --------------------------------------------------

if risk_results.empty:

    watchlist = pd.DataFrame()

else:

    watchlist = risk_results[
        risk_results["risk_score"] > 0
    ].copy()


def format_list(value):

    if isinstance(value, (list, tuple, set)):

        return ", ".join(
            str(item) for item in value
        ) or "None"

    return "None"


# --------------------------------------------------
# PAGE 1: OVERVIEW DASHBOARD
# --------------------------------------------------

if page == "Overview":

    st.header("Overview Dashboard")

    st.caption(
        "A consolidated view of the analysed transaction network."
    )

    # Main metrics
    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Accounts",
        graph_stats["total_accounts"]
    )

    col2.metric(
        "Total Transactions",
        graph_stats["total_transactions"]
    )

    col3.metric(
        "Flagged Accounts",
        len(watchlist)
    )

    high_risk_count = (
        len(watchlist[
            watchlist["risk_level"] == "HIGH"
        ])
        if not watchlist.empty
        else 0
    )

    col4.metric(
        "High Priority",
        high_risk_count
    )

    st.divider()

    # Financial network statistics
    st.subheader("Transaction Network Statistics")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total Money Moved",
        f"₹{graph_stats['total_money_moved']:,.2f}"
    )

    col2.metric(
        "Connected Components",
        graph_stats["connected_components"]
    )

    col3.metric(
        "Cleaned Transactions",
        cleaning_report["cleaned_rows"]
    )

    st.divider()

    # Detection summary
    st.subheader("Detection Summary")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Mule Candidates",
        len(mule_results)
    )

    col2.metric(
        "Layered Paths",
        len(layering_results)
    )

    col3.metric(
        "Circular Cycles",
        len(cycle_results)
    )

    # Risk distribution
    st.subheader("Risk Distribution")

    if not risk_results.empty:

        risk_distribution = (
            risk_results["risk_level"]
            .value_counts()
            .reindex(
                ["HIGH", "MEDIUM", "LOW"],
                fill_value=0
            )
        )

        st.bar_chart(risk_distribution)

    else:

        st.info("No accounts available for risk analysis.")

    # Top accounts
    st.subheader("Highest Investigation Priority")

    if not watchlist.empty:

        display_df = watchlist[
            [
                "account_id",
                "risk_score",
                "risk_level",
                "detected_patterns"
            ]
        ].head(10).copy()

        display_df["detected_patterns"] = (
            display_df["detected_patterns"].apply(format_list)
        )

        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.success(
            "No accounts currently meet the configured risk criteria."
        )


# --------------------------------------------------
# PAGE 2: SUSPICIOUS ACCOUNT WATCHLIST
# --------------------------------------------------

elif page == "Suspicious Watchlist":

    st.header("Suspicious Account Watchlist")

    st.caption(
        "Accounts ranked by their investigation-priority scores."
    )

    if watchlist.empty:

        st.success("No suspicious account candidates identified.")

    else:

        # Filters
        selected_level = st.selectbox(
            "Filter by risk level",
            ["ALL", "HIGH", "MEDIUM", "LOW"]
        )

        filtered = watchlist.copy()

        if selected_level != "ALL":

            filtered = filtered[
                filtered["risk_level"] == selected_level
            ]

        display_df = filtered[
            [
                "account_id",
                "risk_score",
                "risk_level",
                "incoming_transactions",
                "outgoing_transactions",
                "pass_through_ratio",
                "detected_patterns"
            ]
        ].copy()

        display_df["detected_patterns"] = (
            display_df["detected_patterns"].apply(format_list)
        )

        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            "Risk scores are heuristic investigation-priority "
            "scores, not probabilities of criminal activity."
        )


# --------------------------------------------------
# PAGE 3: ACCOUNT INVESTIGATION
# --------------------------------------------------

elif page == "Account Investigation":

    st.header("Account Investigation")

    st.caption(
        "Inspect account activity, detection results and supporting evidence."
    )

    accounts = sorted(
        set(cleaned_df["sender_id"]) |
        set(cleaned_df["receiver_id"])
    )

    if not accounts:

        st.info("No accounts available for investigation.")

    else:

        selected_account = st.selectbox(
            "Select account",
            accounts
        )

        account_risk = risk_results[
            risk_results["account_id"] == selected_account
        ]

        if not account_risk.empty:

            account = account_risk.iloc[0]

            # Account overview
            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Investigation Priority",
                f"{account['risk_score']}/100"
            )

            col2.metric(
                "Risk Level",
                account["risk_level"]
            )

            col3.metric(
                "Pass-through Ratio",
                f"{account['pass_through_ratio']:.1%}"
            )

            st.divider()

            # Account activity
            st.subheader("Account Activity")

            col1, col2 = st.columns(2)

            col1.metric(
                "Incoming Transactions",
                account["incoming_transactions"]
            )

            col2.metric(
                "Outgoing Transactions",
                account["outgoing_transactions"]
            )

            st.divider()

            # Detected patterns
            st.subheader("Detected Patterns")

            patterns = account["detected_patterns"]

            if patterns:

                for pattern in patterns:

                    st.warning(pattern)

            else:

                st.success(
                    "No configured suspicious patterns detected."
                )

            # Evidence
            st.subheader("Evidence and Explanation")

            for evidence in account["evidence"]:

                st.write(f"• {evidence}")

            st.divider()

            # Incoming transactions
            st.subheader("Incoming Transactions")

            incoming = cleaned_df[
                cleaned_df["receiver_id"] == selected_account
            ]

            st.dataframe(
                incoming,
                use_container_width=True,
                hide_index=True
            )

            # Outgoing transactions
            st.subheader("Outgoing Transactions")

            outgoing = cleaned_df[
                cleaned_df["sender_id"] == selected_account
            ]

            st.dataframe(
                outgoing,
                use_container_width=True,
                hide_index=True
            )


# --------------------------------------------------
# PAGE 4: DETECTION RESULTS
# --------------------------------------------------

elif page == "Detection Results":

    st.header("Detection Results")

    st.caption(
        "Detailed output from individual detection engines."
    )

    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "Money Mule",
            "Layering",
            "Circular Transfers",
            "Machine Learning"
        ]
    )

    with tab1:

        st.subheader("Money-Mule Candidates")

        if mule_results.empty:

            st.info("No mule candidates detected.")

        else:

            st.dataframe(
                mule_results,
                use_container_width=True,
                hide_index=True
            )

    with tab2:

        st.subheader("Layered Transaction Paths")

        if layering_results.empty:

            st.info("No layered paths detected.")

        else:

            st.dataframe(
                layering_results,
                use_container_width=True,
                hide_index=True
            )

    with tab3:

        st.subheader("Circular Transaction Cycles")

        if cycle_results.empty:

            st.info("No circular transactions detected.")

        else:

            st.dataframe(
                cycle_results,
                use_container_width=True,
                hide_index=True
            )

    with tab4:

        st.subheader("Isolation Forest Results")

        if anomaly_results.empty:

            st.info("No anomaly results available.")

        else:

            anomaly_count = int(
                anomaly_results["is_anomaly"].sum()
            )

            st.metric(
                "Accounts classified as anomalies",
                anomaly_count
            )

            st.dataframe(
                anomaly_results[
                    [
                        "account_id",
                        "anomaly_score",
                        "anomaly_status",
                        "anomaly_rank",
                        "incoming_count",
                        "outgoing_count",
                        "pass_through_ratio"
                    ]
                ],
                use_container_width=True,
                hide_index=True
            )

            st.caption(
                "Anomaly classifications represent unusual behaviour, "
                "not confirmed fraud."
            )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.sidebar.divider()

st.sidebar.caption(
    "TraceGraph Prototype | Under Development"
)

st.sidebar.caption(
    "Powered by Python, NetworkX, Scikit-learn and Streamlit"
)