from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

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

from visualizations.network_graph import build_network_html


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
        background-color: rgba(128,128,128,0.08);
        padding: 18px;
        border-radius: 12px;
        border: 1px solid rgba(128,128,128,0.2);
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
        "Network Explorer",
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
        uploaded_file.seek(0)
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

    dataset_source = (
        "Built-in synthetic demonstration dataset"
    )


st.caption(f"Dataset source: {dataset_source}")


# --------------------------------------------------
# COMPLETE ANALYSIS PIPELINE
# --------------------------------------------------

with st.spinner("Processing transaction network..."):

    try:

        cleaned_df, cleaning_report = (
            preprocess_transactions(raw_df)
        )

        transaction_graph = build_transaction_graph(
            cleaned_df
        )

        graph_stats = get_graph_statistics(
            transaction_graph
        )

        mule_results = detect_mule_candidates(
            cleaned_df
        )

        layering_results = detect_layered_paths(
            cleaned_df
        )

        cycle_results = detect_circular_transactions(
            cleaned_df
        )

        risk_results = calculate_risk_scores(
            cleaned_df,
            mule_candidates=mule_results,
            layered_paths=layering_results,
            circular_cycles=cycle_results
        )

        anomaly_results = detect_anomalous_accounts(
            cleaned_df,
            contamination=0.10,
            random_state=42
        )

    except Exception as error:

        st.error(f"Analysis failed: {error}")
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


accounts = sorted(
    set(cleaned_df["sender_id"]) |
    set(cleaned_df["receiver_id"])
)


def format_list(value):

    if isinstance(value, (list, tuple, set)):

        return ", ".join(
            str(item) for item in value
        ) or "None"

    return "None"


def get_mule_network_data(df, account_id, window_minutes=30):
    """
    Identify incoming transactions followed by
    rapid outgoing transfers for a mule candidate.

    Returns:
        transaction_ids: Relevant transaction IDs.
        highlighted_accounts: Accounts in the collection
                              and redistribution network.
    """

    incoming = df[
        df["receiver_id"] == account_id
    ].sort_values("timestamp")

    outgoing = df[
        df["sender_id"] == account_id
    ].sort_values("timestamp")

    window = pd.Timedelta(minutes=window_minutes)

    transaction_ids = set()
    highlighted_accounts = {account_id}

    for _, out_txn in outgoing.iterrows():

        recent_incoming = incoming[
            (
                incoming["timestamp"]
                <= out_txn["timestamp"]
            )
            &
            (
                incoming["timestamp"]
                >= out_txn["timestamp"] - window
            )
        ]

        if recent_incoming.empty:
            continue

        # Highlight the incoming transactions.
        for _, in_txn in recent_incoming.iterrows():

            transaction_ids.add(
                str(in_txn["transaction_id"])
            )

            highlighted_accounts.add(
                str(in_txn["sender_id"])
            )

        # Highlight the rapid outgoing transaction.
        transaction_ids.add(
            str(out_txn["transaction_id"])
        )

        highlighted_accounts.add(
            str(out_txn["receiver_id"])
        )

    return (
        sorted(transaction_ids),
        sorted(highlighted_accounts)
    )


# --------------------------------------------------
# PAGE 1: OVERVIEW
# --------------------------------------------------

if page == "Overview":

    st.header("Overview Dashboard")

    st.caption(
        "A consolidated view of the analysed transaction network."
    )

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
        len(
            watchlist[
                watchlist["risk_level"] == "HIGH"
            ]
        )
        if not watchlist.empty
        else 0
    )

    col4.metric(
        "High Priority",
        high_risk_count
    )

    st.divider()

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

    st.subheader("Detection Summary")

    col1, col2, col3 = st.columns(3)

    col1.metric("Mule Candidates", len(mule_results))
    col2.metric("Layered Paths", len(layering_results))
    col3.metric("Circular Cycles", len(cycle_results))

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
            "No suspicious account candidates identified."
        )


# --------------------------------------------------
# PAGE 2: NETWORK EXPLORER
# --------------------------------------------------

elif page == "Network Explorer":

    st.header("Transaction Network Explorer")

    st.caption(
        "Explore financial relationships and investigate suspicious "
        "transaction networks."
    )

    # Network statistics
    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Network Accounts",
        transaction_graph.number_of_nodes()
    )

    col2.metric(
        "Transaction Connections",
        transaction_graph.number_of_edges()
    )

    col3.metric(
        "Connected Components",
        graph_stats["connected_components"]
    )

    st.divider()

    # Account selection
    st.subheader("Network Controls")

    col1, col2 = st.columns(2)

    with col1:

        selected_option = st.selectbox(
            "Select account to investigate",
            ["All Accounts"] + accounts
        )

    with col2:

        show_amounts = st.checkbox(
            "Display transaction amounts on connections",
            value=False
        )

    selected_account = (
        None
        if selected_option == "All Accounts"
        else selected_option
    )

    st.divider()

    # Suspicious path selection
    st.subheader("Suspicious Network Investigation")

    highlight_mode = st.radio(
        "Choose a detection result to highlight",
        [
            "None",
            "Money-Mule Collection & Redistribution",
            "Layered Transaction Path",
            "Circular Transaction Cycle"
        ],
        horizontal=True
    )

    highlight_transaction_ids = []
    highlighted_accounts = []

    visual_selected_account = selected_account

    # ----------------------------------------------
    # MONEY-MULE NETWORK
    # ----------------------------------------------

    if highlight_mode == "Money-Mule Collection & Redistribution":

        if mule_results.empty:

            st.warning(
                "No money-mule candidates are available."
            )

        else:

            mule_accounts = sorted(
                mule_results["account_id"].unique()
            )

            selected_mule = st.selectbox(
                "Select money-mule candidate",
                mule_accounts
            )

            mule_info = mule_results[
                mule_results["account_id"] == selected_mule
            ].iloc[0]

            (
                highlight_transaction_ids,
                highlighted_accounts
            ) = get_mule_network_data(
                cleaned_df,
                selected_mule
            )

            # Make the mule account visually prominent.
            visual_selected_account = selected_mule

            st.success(
                f"Collection and redistribution network "
                f"identified for {selected_mule}."
            )

            col1, col2, col3, col4 = st.columns(4)

            col1.metric(
                "Incoming Accounts",
                mule_info["distinct_incoming_accounts"]
            )

            col2.metric(
                "Outgoing Accounts",
                mule_info["distinct_outgoing_accounts"]
            )

            col3.metric(
                "Incoming Amount",
                f"₹{mule_info['incoming_amount']:,.0f}"
            )

            col4.metric(
                "Pass-through Ratio",
                f"{mule_info['pass_through_ratio']:.1%}"
            )

            st.write(
                "**Highlighted transaction IDs:**",
                ", ".join(highlight_transaction_ids)
                if highlight_transaction_ids
                else "No rapid transaction sequence found."
            )

    # ----------------------------------------------
    # LAYERED TRANSACTION PATH
    # ----------------------------------------------

    elif highlight_mode == "Layered Transaction Path":

        if layering_results.empty:

            st.warning(
                "No layered transaction paths are available."
            )

        else:

            records = layering_results.to_dict("records")

            labels = [
                (
                    f"Path {i + 1}: "
                    f"{' → '.join(record['accounts'])} "
                    f"({record['hop_count']} transfers)"
                )
                for i, record in enumerate(records)
            ]

            selected_label = st.selectbox(
                "Select layered transaction path",
                labels
            )

            selected_path = records[
                labels.index(selected_label)
            ]

            highlight_transaction_ids = (
                selected_path["transaction_ids"]
            )

            highlighted_accounts = (
                selected_path["accounts"]
            )

            st.success(
                "Layered path selected successfully."
            )

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Number of Transfers",
                selected_path["hop_count"]
            )

            col2.metric(
                "Duration",
                f"{selected_path['duration_minutes']} min"
            )

            col3.metric(
                "Amount Retention",
                f"{selected_path['amount_retention_ratio']:.1%}"
            )

            st.write(
                "**Transaction sequence:**",
                " → ".join(selected_path["accounts"])
            )

            st.write(
                "**Transaction IDs:**",
                ", ".join(selected_path["transaction_ids"])
            )

    # ----------------------------------------------
    # CIRCULAR TRANSACTION CYCLE
    # ----------------------------------------------

    elif highlight_mode == "Circular Transaction Cycle":

        if cycle_results.empty:

            st.warning(
                "No circular transaction cycles are available."
            )

        else:

            records = cycle_results.to_dict("records")

            labels = [
                (
                    f"Cycle {i + 1}: "
                    f"{' → '.join(record['cycle'])} "
                    f"({record['hop_count']} transfers)"
                )
                for i, record in enumerate(records)
            ]

            selected_label = st.selectbox(
                "Select circular transaction cycle",
                labels
            )

            selected_cycle = records[
                labels.index(selected_label)
            ]

            highlight_transaction_ids = (
                selected_cycle["transaction_ids"]
            )

            highlighted_accounts = (
                selected_cycle["cycle"]
            )

            st.success(
                "Circular transaction cycle selected successfully."
            )

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Number of Transfers",
                selected_cycle["hop_count"]
            )

            col2.metric(
                "Cycle Duration",
                f"{selected_cycle['duration_minutes']} min"
            )

            col3.metric(
                "Amount Change",
                f"{selected_cycle['amount_change_ratio']:.1%}"
            )

            st.write(
                "**Circular sequence:**",
                " → ".join(selected_cycle["cycle"])
            )

            st.write(
                "**Transaction IDs:**",
                ", ".join(selected_cycle["transaction_ids"])
            )

    st.divider()

    # ----------------------------------------------
    # NETWORK LEGEND
    # ----------------------------------------------

    st.subheader("Network Legend")

    col1, col2, col3 = st.columns(3)

    col1.markdown("🔴 **HIGH Risk**")
    col2.markdown("🟠 **MEDIUM Risk**")
    col3.markdown("🔵 **LOW Risk**")

    col1, col2, col3 = st.columns(3)

    col1.markdown("🟡 **Selected Account**")
    col2.markdown("🟣 **Highlighted Path Account**")
    col3.markdown("🩵 **Highlighted Transaction**")

    st.divider()

    # ----------------------------------------------
    # INTERACTIVE NETWORK
    # ----------------------------------------------

    st.subheader("Interactive Transaction Network")

    try:

        network_html = build_network_html(
            graph=transaction_graph,
            risk_results=risk_results,
            selected_account=visual_selected_account,
            show_amounts=show_amounts,
            max_nodes=250,
            max_edges=500,
            highlight_transaction_ids=highlight_transaction_ids,
            highlighted_accounts=highlighted_accounts
        )

        components.html(
            network_html,
            height=720,
            scrolling=False
        )

        st.caption(
            "Drag accounts to rearrange the network. "
            "Zoom using your mouse wheel. "
            "Hover over accounts and connections to inspect details."
        )

    except Exception as error:

        st.error(
            f"Unable to generate network visualization: {error}"
        )

    # ----------------------------------------------
    # SELECTED ACCOUNT DETAILS
    # ----------------------------------------------

    if visual_selected_account is not None:

        st.divider()

        st.subheader(
            f"Account Investigation: {visual_selected_account}"
        )

        incoming = cleaned_df[
            cleaned_df["receiver_id"] == visual_selected_account
        ]

        outgoing = cleaned_df[
            cleaned_df["sender_id"] == visual_selected_account
        ]

        col1, col2 = st.columns(2)

        col1.metric(
            "Incoming Transactions",
            len(incoming)
        )

        col2.metric(
            "Outgoing Transactions",
            len(outgoing)
        )

        st.markdown("**Incoming Transfers**")

        st.dataframe(
            incoming,
            use_container_width=True,
            hide_index=True
        )

        st.markdown("**Outgoing Transfers**")

        st.dataframe(
            outgoing,
            use_container_width=True,
            hide_index=True
        )


# --------------------------------------------------
# PAGE 3: SUSPICIOUS WATCHLIST
# --------------------------------------------------

elif page == "Suspicious Watchlist":

    st.header("Suspicious Account Watchlist")

    st.caption(
        "Accounts ranked by investigation-priority scores."
    )

    if watchlist.empty:

        st.success(
            "No suspicious account candidates identified."
        )

    else:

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
# PAGE 4: ACCOUNT INVESTIGATION
# --------------------------------------------------

elif page == "Account Investigation":

    st.header("Account Investigation")

    st.caption(
        "Inspect account activity, detection results and supporting evidence."
    )

    if not accounts:

        st.info(
            "No accounts available for investigation."
        )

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

            st.subheader("Detected Patterns")

            if account["detected_patterns"]:

                for pattern in account["detected_patterns"]:
                    st.warning(pattern)

            else:

                st.success(
                    "No configured suspicious patterns detected."
                )

            st.subheader("Evidence and Explanation")

            for evidence in account["evidence"]:
                st.write(f"• {evidence}")

            st.divider()

            st.subheader("Incoming Transactions")

            incoming = cleaned_df[
                cleaned_df["receiver_id"] == selected_account
            ]

            st.dataframe(
                incoming,
                use_container_width=True,
                hide_index=True
            )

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
# PAGE 5: DETECTION RESULTS
# --------------------------------------------------

elif page == "Detection Results":

    st.header("Detection Results")

    st.caption(
        "Detailed outputs from individual detection engines."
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