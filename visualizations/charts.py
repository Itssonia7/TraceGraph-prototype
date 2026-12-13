import pandas as pd
import plotly.graph_objects as go

from plotly.subplots import make_subplots


# --------------------------------------------------
# TRACEGRAPH VISUAL THEME
# --------------------------------------------------

BACKGROUND = "#0E1117"
CARD_BACKGROUND = "#161B22"
TEXT_COLOR = "#E5E7EB"
GRID_COLOR = "#30363D"

RISK_COLORS = {
    "HIGH": "#EF4444",
    "MEDIUM": "#F59E0B",
    "LOW": "#3B82F6"
}


# --------------------------------------------------
# COMMON CHART CONFIGURATION
# --------------------------------------------------

def apply_chart_theme(fig, height=380):

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor=BACKGROUND,
        plot_bgcolor=BACKGROUND,
        font={
            "color": TEXT_COLOR,
            "family": "Arial"
        },
        height=height,
        margin={
            "l": 30,
            "r": 30,
            "t": 65,
            "b": 40
        },
        hoverlabel={
            "bgcolor": CARD_BACKGROUND,
            "font_color": TEXT_COLOR
        }
    )

    fig.update_xaxes(
        showgrid=True,
        gridcolor=GRID_COLOR,
        zeroline=False
    )

    fig.update_yaxes(
        showgrid=True,
        gridcolor=GRID_COLOR,
        zeroline=False
    )

    return fig


# --------------------------------------------------
# 1. RISK DISTRIBUTION CHART
# --------------------------------------------------

def create_risk_distribution_chart(risk_results):

    if risk_results is None or risk_results.empty:

        fig = go.Figure()

        fig.add_annotation(
            text="No risk data available",
            showarrow=False,
            font={"size": 18}
        )

        return apply_chart_theme(fig)

    distribution = (
        risk_results["risk_level"]
        .value_counts()
        .reindex(
            ["HIGH", "MEDIUM", "LOW"],
            fill_value=0
        )
    )

    fig = go.Figure(
        data=[
            go.Pie(
                labels=distribution.index,
                values=distribution.values,
                hole=0.65,
                marker={
                    "colors": [
                        RISK_COLORS[level]
                        for level in distribution.index
                    ],
                    "line": {
                        "color": BACKGROUND,
                        "width": 3
                    }
                },
                textinfo="label+percent",
                hovertemplate=(
                    "<b>%{label}</b><br>"
                    "Accounts: %{value}<br>"
                    "Share: %{percent}"
                    "<extra></extra>"
                )
            )
        ]
    )

    fig.update_layout(
        title="Account Risk Distribution",
        showlegend=True,
        legend={
            "orientation": "h",
            "y": -0.1
        },
        annotations=[
            {
                "text": str(len(risk_results)),
                "x": 0.5,
                "y": 0.5,
                "font": {
                    "size": 27,
                    "color": TEXT_COLOR
                },
                "showarrow": False
            }
        ]
    )

    return apply_chart_theme(fig)


# --------------------------------------------------
# 2. TOP SUSPICIOUS ACCOUNTS CHART
# --------------------------------------------------

def create_top_risk_accounts_chart(
    risk_results,
    top_n=10
):

    if risk_results is None or risk_results.empty:

        fig = go.Figure()

        fig.add_annotation(
            text="No account data available",
            showarrow=False
        )

        return apply_chart_theme(fig)

    top_accounts = (
        risk_results[
            risk_results["risk_score"] > 0
        ]
        .sort_values(
            "risk_score",
            ascending=True
        )
        .tail(top_n)
        .copy()
    )

    if top_accounts.empty:

        fig = go.Figure()

        fig.add_annotation(
            text="No suspicious accounts identified",
            showarrow=False
        )

        return apply_chart_theme(fig)

    colors = [
        RISK_COLORS.get(level, "#64748B")
        for level in top_accounts["risk_level"]
    ]

    fig = go.Figure()

    fig.add_trace(
        go.Bar(
            x=top_accounts["risk_score"],
            y=top_accounts["account_id"],
            orientation="h",
            marker={
                "color": colors,
                "line": {
                    "width": 0
                }
            },
            text=[
                f"{score:.1f}"
                for score in top_accounts["risk_score"]
            ],
            textposition="outside",
            customdata=top_accounts["risk_level"],
            hovertemplate=(
                "<b>Account:</b> %{y}<br>"
                "<b>Priority Score:</b> %{x:.2f}<br>"
                "<b>Risk Level:</b> %{customdata}"
                "<extra></extra>"
            )
        )
    )

    fig.update_layout(
        title="Top Investigation-Priority Accounts",
        xaxis_title="Priority Score",
        yaxis_title="Account",
        xaxis={
            "range": [0, 110]
        },
        showlegend=False
    )

    return apply_chart_theme(
        fig,
        height=max(380, len(top_accounts) * 42)
    )


# --------------------------------------------------
# 3. TRANSACTION TIMELINE CHART
# --------------------------------------------------

def create_transaction_timeline_chart(df):

    """
    Display hourly transaction volume and total
    money movement using separate Y-axes.

    The money-moved axis explicitly starts at zero.
    """

    required_columns = [
        "timestamp",
        "amount"
    ]

    if df is None or df.empty:

        fig = go.Figure()

        fig.add_annotation(
            text="No transaction data available",
            showarrow=False
        )

        return apply_chart_theme(fig)

    missing = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing:

        raise ValueError(
            f"Missing timeline columns: {missing}"
        )

    transactions = df.copy()

    transactions["timestamp"] = pd.to_datetime(
        transactions["timestamp"],
        errors="coerce"
    )

    transactions["amount"] = pd.to_numeric(
        transactions["amount"],
        errors="coerce"
    )

    transactions = transactions.dropna(
        subset=["timestamp", "amount"]
    )

    if transactions.empty:

        fig = go.Figure()

        fig.add_annotation(
            text="No valid timestamp data available",
            showarrow=False
        )

        return apply_chart_theme(fig)

    # ------------------------------------------
    # HOURLY AGGREGATION
    # ------------------------------------------

    timeline = (
        transactions
        .set_index("timestamp")
        .resample("h")
        .agg(
            transaction_count=("amount", "count"),
            total_amount=("amount", "sum")
        )
        .reset_index()
    )

    # Calculate a positive upper bound.
    # This prevents Plotly from introducing
    # negative ticks on the money-moved axis.

    maximum_amount = float(
        timeline["total_amount"].max()
    )

    upper_bound = max(
        maximum_amount * 1.10,
        1.0
    )

    # ------------------------------------------
    # CREATE COMBINED CHART
    # ------------------------------------------

    fig = make_subplots(
        specs=[
            [
                {
                    "secondary_y": True
                }
            ]
        ]
    )

    # Transaction volume
    fig.add_trace(
        go.Bar(
            x=timeline["timestamp"],
            y=timeline["transaction_count"],
            name="Transaction Count",
            marker_color="#3B82F6",
            opacity=0.85,
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Transactions: %{y}"
                "<extra></extra>"
            )
        ),
        secondary_y=False
    )

    # Total money moved
    fig.add_trace(
        go.Scatter(
            x=timeline["timestamp"],
            y=timeline["total_amount"],
            name="Money Moved",
            mode="lines+markers",
            line={
                "color": "#F59E0B",
                "width": 3
            },
            marker={
                "size": 7
            },
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Amount: ₹%{y:,.2f}"
                "<extra></extra>"
            )
        ),
        secondary_y=True
    )

    # ------------------------------------------
    # LAYOUT
    # ------------------------------------------

    fig.update_layout(
        title="Transaction Activity Timeline",
        hovermode="x unified",
        legend={
            "orientation": "h",
            "y": 1.12
        }
    )

    fig.update_yaxes(
        title_text="Number of Transactions",
        rangemode="tozero",
        secondary_y=False
    )

    # IMPORTANT:
    # Explicitly set the secondary Y-axis range
    # to begin at zero.

    fig.update_yaxes(
        title_text="Total Money Moved (₹)",
        range=[0, upper_bound],
        secondary_y=True
    )

    return apply_chart_theme(fig)


# --------------------------------------------------
# 4. CHART COLLECTION
# --------------------------------------------------

def create_dashboard_charts(
    risk_results,
    transactions
):

    return {

        "risk_distribution": (
            create_risk_distribution_chart(
                risk_results
            )
        ),

        "top_accounts": (
            create_top_risk_accounts_chart(
                risk_results
            )
        ),

        "transaction_timeline": (
            create_transaction_timeline_chart(
                transactions
            )
        )

    }