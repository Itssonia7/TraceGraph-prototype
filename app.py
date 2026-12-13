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
from visualizations.network_filters import filter_transaction_graph
from visualizations.charts import create_dashboard_charts
from visualizations.theme import apply_tracegraph_theme


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="TraceGraph | Financial Intelligence",
    page_icon="🔍",
    layout="wide"
)

# Apply global design system
apply_tracegraph_theme()


# ==================================================
# APPLICATION HEADER
# ==================================================

st.markdown(
    '<div class="tracegraph-brand">◈ TRACEGRAPH</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="tracegraph-subtitle">'
    'Financial Intelligence & Suspicious Transaction Network Detection'
    '</div>',
    unsafe_allow_html=True
)


# ==================================================
# SIDEBAR NAVIGATION
# ==================================================

st.sidebar.markdown(
    """
    <div style="padding:12px 0 20px 0;">
        <div style="
            font-size:1.55rem;
            font-weight:800;
            letter-spacing:1px;
            color:#38BDF8;
        ">
            ◈ TRACEGRAPH
        </div>
        <div style="
            font-size:0.8rem;
            color:#94A3B8;
            margin-top:5px;
        ">
            Financial Intelligence Platform
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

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

st.sidebar.markdown("### About TraceGraph")

st.sidebar.info(
    """
    TraceGraph identifies potentially suspicious
    financial transaction patterns using graph
    analytics and machine learning.

    Detection results are investigation leads,
    not proof of criminal activity.
    """
)

st.sidebar.divider()

st.sidebar.caption(
    "Powered by Python · NetworkX · Scikit-learn · Streamlit"
)

st.sidebar.caption(
    "TraceGraph Prototype | Under Development"
)


# ==================================================
# DATA UPLOAD
# ==================================================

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

st.divider()


# ==================================================
# COMPLETE ANALYSIS PIPELINE
# ==================================================

with st.spinner("Analysing transaction network..."):

    try:

        # 1. Transaction preprocessing
        cleaned_df, cleaning_report = (
            preprocess_transactions(raw_df)
        )

        # 2. Graph construction
        transaction_graph = build_transaction_graph(
            cleaned_df
        )

        graph_stats = get_graph_statistics(
            transaction_graph
        )

        # 3. Money-mule detection
        mule_results = detect_mule_candidates(
            cleaned_df
        )

        # 4. Layering detection
        layering_results = detect_layered_paths(
            cleaned_df
        )

        # 5. Circular transaction detection
        cycle_results = detect_circular_transactions(
            cleaned_df
        )

        # 6. Explainable risk scoring
        risk_results = calculate_risk_scores(
            cleaned_df,
            mule_candidates=mule_results,
            layered_paths=layering_results,
            circular_cycles=cycle_results
        )

        # 7. Isolation Forest
        anomaly_results = detect_anomalous_accounts(
            cleaned_df,
            contamination=0.10,
            random_state=42
        )

    except Exception as error:

        st.error(f"Analysis failed: {error}")
        st.stop()


# ==================================================
# COMMON DATA
# ==================================================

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


# ==================================================
# MONEY-MULE NETWORK HELPER
# ==================================================

def get_mule_network_data(
    df,
    account_id,
    window_minutes=30
):

    incoming = df[
        df["receiver_id"] == account_id
    ].sort_values("timestamp")

    outgoing = df[
        df["sender_id"] == account_id
    ].sort_values("timestamp")

    window = pd.Timedelta(
        minutes=window_minutes
    )

    transaction_ids = set()

    highlighted_accounts = {
        str(account_id)
    }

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

        for _, in_txn in recent_incoming.iterrows():

            transaction_ids.add(
                str(in_txn["transaction_id"])
            )

            highlighted_accounts.add(
                str(in_txn["sender_id"])
            )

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


# ==================================================
# PAGE 1: OVERVIEW DASHBOARD
# ==================================================

if page == "Overview":

    st.header("Overview Dashboard")

    st.caption(
        "A consolidated view of financial activity, "
        "suspicious patterns and investigation priorities."
    )

    # ----------------------------------------------
    # NETWORK OVERVIEW
    # ----------------------------------------------

    st.markdown(
        '<div class="section-label">NETWORK OVERVIEW</div>',
        unsafe_allow_html=True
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

    # ----------------------------------------------
    # FINANCIAL ACTIVITY
    # ----------------------------------------------

    st.markdown(
        '<div class="section-label">FINANCIAL ACTIVITY</div>',
        unsafe_allow_html=True
    )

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

    # ----------------------------------------------
    # DETECTION INTELLIGENCE
    # ----------------------------------------------

    st.markdown(
        '<div class="section-label">DETECTION INTELLIGENCE</div>',
        unsafe_allow_html=True
    )

    col1, col2, col3, col4 = st.columns(4)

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

    anomaly_count = (
        int(anomaly_results["is_anomaly"].sum())
        if not anomaly_results.empty
        else 0
    )

    col4.metric(
        "ML Anomalies",
        anomaly_count
    )

    st.divider()

    # ----------------------------------------------
    # ANALYTICS AND INSIGHTS
    # ----------------------------------------------

    st.markdown(
        '<div class="section-label">ANALYTICS & INSIGHTS</div>',
        unsafe_allow_html=True
    )

    charts = create_dashboard_charts(
        risk_results,
        cleaned_df
    )

    col1, col2 = st.columns(2)

    with col1:

        st.plotly_chart(
            charts["risk_distribution"],
            use_container_width=True,
            key="overview_risk_distribution"
        )

    with col2:

        st.plotly_chart(
            charts["top_accounts"],
            use_container_width=True,
            key="overview_top_accounts"
        )

    st.plotly_chart(
        charts["transaction_timeline"],
        use_container_width=True,
        key="overview_transaction_timeline"
    )

    st.divider()

    # ----------------------------------------------
    # INVESTIGATION PRIORITIES
    # ----------------------------------------------

    st.markdown(
        '<div class="section-label">INVESTIGATION PRIORITIES</div>',
        unsafe_allow_html=True
    )

    st.subheader("Highest Investigation-Priority Accounts")

    if not watchlist.empty:

        display_df = watchlist[
            [
                "account_id",
                "risk_score",
                "risk_level",
                "incoming_transactions",
                "outgoing_transactions",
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

    st.caption(
        "Risk scores are heuristic investigation-priority scores, "
        "not probabilities of criminal activity."
    )


# ==================================================
# PAGE 2: NETWORK EXPLORER
# ==================================================

elif page == "Network Explorer":

    st.header("Transaction Network Explorer")

    st.caption(
        "Explore financial relationships and investigate suspicious "
        "transaction networks."
    )

    # ----------------------------------------------
    # NETWORK FILTERS
    # ----------------------------------------------

    st.subheader("Network Filters")

    transaction_dates = pd.to_datetime(
        cleaned_df["timestamp"]
    ).dt.date

    min_date = transaction_dates.min()
    max_date = transaction_dates.max()

    min_transaction_amount = float(
        cleaned_df["amount"].min()
    )

    max_transaction_amount = float(
        cleaned_df["amount"].max()
    )

    col1, col2 = st.columns(2)

    with col1:

        start_date = st.date_input(
            "Start date",
            value=min_date,
            min_value=min_date,
            max_value=max_date
        )

    with col2:

        end_date = st.date_input(
            "End date",
            value=max_date,
            min_value=min_date,
            max_value=max_date
        )

    st.markdown("**Transaction Amount Range (₹)**")

    if min_transaction_amount < max_transaction_amount:

        amount_step = max(
            (
                max_transaction_amount
                - min_transaction_amount
            ) / 100,
            0.01
        )

        amount_range = st.slider(
            "Select minimum and maximum transaction amounts",
            min_value=min_transaction_amount,
            max_value=max_transaction_amount,
            value=(
                min_transaction_amount,
                max_transaction_amount
            ),
            step=amount_step,
            format="₹%.2f"
        )

        filter_min_amount = amount_range[0]
        filter_max_amount = amount_range[1]

    else:

        st.info(
            "All transactions have the same amount."
        )

        filter_min_amount = min_transaction_amount
        filter_max_amount = max_transaction_amount

    st.markdown("**Account Risk Levels**")

    selected_risk_levels = st.multiselect(
        "Select risk levels to display",
        ["HIGH", "MEDIUM", "LOW"],
        default=["HIGH", "MEDIUM", "LOW"]
    )

    # ----------------------------------------------
    # APPLY FILTERS
    # ----------------------------------------------

    try:

        filtered_graph, filter_summary = (
            filter_transaction_graph(
                graph=transaction_graph,
                risk_results=risk_results,
                start_date=start_date,
                end_date=end_date,
                min_amount=filter_min_amount,
                max_amount=filter_max_amount,
                selected_risk_levels=selected_risk_levels
            )
        )

    except ValueError as error:

        st.error(f"Invalid filters: {error}")
        st.stop()

    st.divider()

    # ----------------------------------------------
    # FILTER SUMMARY
    # ----------------------------------------------

    st.subheader("Filtered Network Statistics")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Accounts",
        filter_summary["filtered_accounts"]
    )

    col2.metric(
        "Transactions",
        filter_summary["filtered_transactions"]
    )

    col3.metric(
        "Removed Transactions",
        filter_summary["removed_transactions"]
    )

    col4.metric(
        "Connected Components",
        filter_summary["connected_components"]
    )

    st.caption(
        "Filtering changes the displayed network only. "
        "Detection results and risk scores use the complete cleaned dataset."
    )

    # ----------------------------------------------
    # FILTERED TRANSACTION DATA
    # ----------------------------------------------

    visible_transaction_ids = {
        str(data.get("transaction_id", key))
        for _, _, key, data in filtered_graph.edges(
            keys=True,
            data=True
        )
    }

    visible_df = cleaned_df[
        cleaned_df["transaction_id"].astype(str).isin(
            visible_transaction_ids
        )
    ].copy()

    filtered_accounts = sorted(
        str(account)
        for account in filtered_graph.nodes()
    )

    st.divider()

    # ----------------------------------------------
    # NETWORK CONTROLS
    # ----------------------------------------------

    st.subheader("Network Controls")

    col1, col2 = st.columns(2)

    with col1:

        selected_option = st.selectbox(
            "Select account to investigate",
            ["All Accounts"] + filtered_accounts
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

    # ----------------------------------------------
    # SUSPICIOUS NETWORK INVESTIGATION
    # ----------------------------------------------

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
    # MONEY-MULE INVESTIGATION
    # ----------------------------------------------

    if highlight_mode == "Money-Mule Collection & Redistribution":

        if mule_results.empty:

            st.warning(
                "No money-mule candidates available."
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

            if selected_mule in filtered_graph:

                visual_selected_account = selected_mule

            else:

                visual_selected_account = None

                st.warning(
                    "The selected mule account is hidden by current filters. "
                    "Adjust the filters to display it."
                )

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
    # LAYERED PATH INVESTIGATION
    # ----------------------------------------------

    elif highlight_mode == "Layered Transaction Path":

        if layering_results.empty:

            st.warning(
                "No layered transaction paths available."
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
                "Transfers",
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
    # CIRCULAR CYCLE INVESTIGATION
    # ----------------------------------------------

    elif highlight_mode == "Circular Transaction Cycle":

        if cycle_results.empty:

            st.warning(
                "No circular transaction cycles available."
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
                "Transfers",
                selected_cycle["hop_count"]
            )

            col2.metric(
                "Duration",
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

    if filtered_graph.number_of_nodes() == 0:

        st.warning(
            "No accounts match the selected filters."
        )

    else:

        try:

            network_html = build_network_html(
                graph=filtered_graph,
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

        incoming = visible_df[
            visible_df["receiver_id"] == visual_selected_account
        ]

        outgoing = visible_df[
            visible_df["sender_id"] == visual_selected_account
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


# ==================================================
# PAGE 3: SUSPICIOUS WATCHLIST
# ==================================================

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


# ==================================================
# PAGE 4: ACCOUNT INVESTIGATION
# ==================================================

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

            incoming = cleaned_df[
                cleaned_df["receiver_id"] == selected_account
            ]

            outgoing = cleaned_df[
                cleaned_df["sender_id"] == selected_account
            ]

            st.subheader("Incoming Transactions")

            st.dataframe(
                incoming,
                use_container_width=True,
                hide_index=True
            )

            st.subheader("Outgoing Transactions")

            st.dataframe(
                outgoing,
                use_container_width=True,
                hide_index=True
            )


# ==================================================
# PAGE 5: DETECTION RESULTS
# ==================================================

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