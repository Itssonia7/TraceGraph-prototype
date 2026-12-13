import networkx as nx
import pandas as pd


VALID_RISK_LEVELS = {
    "HIGH",
    "MEDIUM",
    "LOW"
}


def filter_transaction_graph(
    graph,
    risk_results=None,
    start_date=None,
    end_date=None,
    min_amount=None,
    max_amount=None,
    selected_risk_levels=None
):
    """
    Filter a transaction network by:

    1. Transaction date range.
    2. Transaction amount range.
    3. Account risk levels.

    Returns:
        filtered_graph: A filtered copy of the original graph.
        summary: Statistics describing the filtering result.

    The original graph remains unchanged.
    """

    if graph is None:
        raise ValueError("A transaction graph is required.")

    if not graph.is_directed() or not graph.is_multigraph():
        raise ValueError(
            "Expected a directed NetworkX MultiDiGraph."
        )

    # ------------------------------------------
    # VALIDATE AMOUNT RANGE
    # ------------------------------------------

    if min_amount is not None:
        min_amount = float(min_amount)

        if min_amount < 0:
            raise ValueError(
                "Minimum transaction amount cannot be negative."
            )

    if max_amount is not None:
        max_amount = float(max_amount)

        if max_amount < 0:
            raise ValueError(
                "Maximum transaction amount cannot be negative."
            )

    if (
        min_amount is not None
        and max_amount is not None
        and min_amount > max_amount
    ):
        raise ValueError(
            "Minimum amount cannot exceed maximum amount."
        )

    # ------------------------------------------
    # VALIDATE DATE RANGE
    # ------------------------------------------

    start = (
        pd.Timestamp(start_date).date()
        if start_date is not None
        else None
    )

    end = (
        pd.Timestamp(end_date).date()
        if end_date is not None
        else None
    )

    if start is not None and end is not None and start > end:
        raise ValueError(
            "Start date cannot be after end date."
        )

    # ------------------------------------------
    # VALIDATE RISK LEVELS
    # ------------------------------------------

    if selected_risk_levels is None:

        selected_levels = VALID_RISK_LEVELS.copy()

    else:

        selected_levels = {
            str(level).strip().upper()
            for level in selected_risk_levels
        }

        invalid_levels = (
            selected_levels - VALID_RISK_LEVELS
        )

        if invalid_levels:
            raise ValueError(
                f"Invalid risk levels: {invalid_levels}"
            )

    # ------------------------------------------
    # PREPARE RISK INFORMATION
    # ------------------------------------------

    risk_map = {}

    if risk_results is not None and not risk_results.empty:

        required_columns = [
            "account_id",
            "risk_level"
        ]

        missing = [
            col for col in required_columns
            if col not in risk_results.columns
        ]

        if missing:
            raise ValueError(
                f"Missing risk columns: {missing}"
            )

        risk_map = (
            risk_results
            .set_index("account_id")["risk_level"]
            .to_dict()
        )

    # ------------------------------------------
    # CREATE A COPY OF THE ORIGINAL GRAPH
    # ------------------------------------------

    filtered_graph = graph.copy()

    original_nodes = graph.number_of_nodes()
    original_edges = graph.number_of_edges()

    # ------------------------------------------
    # APPLY TRANSACTION FILTERS
    # ------------------------------------------

    edges_to_remove = []

    for sender, receiver, key, data in (
        filtered_graph.edges(
            keys=True,
            data=True
        )
    ):

        amount = float(
            data.get("amount", 0)
        )

        timestamp = data.get("timestamp")

        keep_edge = True

        # Filter by minimum amount
        if (
            min_amount is not None
            and amount < min_amount
        ):
            keep_edge = False

        # Filter by maximum amount
        if (
            max_amount is not None
            and amount > max_amount
        ):
            keep_edge = False

        # Filter by date
        if start is not None or end is not None:

            if timestamp is None:
                raise ValueError(
                    "Transaction timestamp is missing."
                )

            transaction_date = (
                pd.Timestamp(timestamp).date()
            )

            if start is not None and transaction_date < start:
                keep_edge = False

            if end is not None and transaction_date > end:
                keep_edge = False

        if not keep_edge:

            edges_to_remove.append(
                (sender, receiver, key)
            )

    filtered_graph.remove_edges_from(
        edges_to_remove
    )

    # ------------------------------------------
    # APPLY ACCOUNT RISK FILTER
    # ------------------------------------------

    nodes_to_remove = []

    for account in filtered_graph.nodes():

        account_risk = str(
            risk_map.get(account, "LOW")
        ).upper()

        if account_risk not in selected_levels:

            nodes_to_remove.append(account)

    filtered_graph.remove_nodes_from(
        nodes_to_remove
    )

    # ------------------------------------------
    # FILTERING SUMMARY
    # ------------------------------------------

    summary = {

        "original_accounts": original_nodes,

        "original_transactions": original_edges,

        "filtered_accounts": filtered_graph.number_of_nodes(),

        "filtered_transactions": filtered_graph.number_of_edges(),

        "removed_accounts": (
            original_nodes - filtered_graph.number_of_nodes()
        ),

        "removed_transactions": (
            original_edges - filtered_graph.number_of_edges()
        ),

        "connected_components": (
            nx.number_weakly_connected_components(filtered_graph)
            if filtered_graph.number_of_nodes() > 0
            else 0
        )

    }

    return filtered_graph, summary