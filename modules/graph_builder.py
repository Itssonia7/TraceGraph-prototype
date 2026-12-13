import networkx as nx
import pandas as pd


REQUIRED_COLUMNS = [
    "transaction_id",
    "sender_id",
    "receiver_id",
    "amount",
    "timestamp"
]


def build_transaction_graph(df):

    # Validate required columns
    missing_columns = [
        col for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing columns: {missing_columns}"
        )

    if df[REQUIRED_COLUMNS].isna().any().any():
        raise ValueError("Transaction data contains missing values.")

    if df["transaction_id"].duplicated().any():
        raise ValueError("Duplicate transaction IDs found.")

    # Create a directed graph that supports multiple edges
    graph = nx.MultiDiGraph()

    # Process every transaction
    for row in df.itertuples(index=False):

        transaction_id = str(row.transaction_id)
        sender = str(row.sender_id)
        receiver = str(row.receiver_id)

        amount = float(row.amount)
        timestamp = pd.Timestamp(row.timestamp)

        # Add sender and receiver as accounts
        graph.add_node(sender, account_id=sender)
        graph.add_node(receiver, account_id=receiver)

        # Add money transfer as a directed edge
        graph.add_edge(
            sender,
            receiver,
            key=transaction_id,
            transaction_id=transaction_id,
            amount=amount,
            timestamp=timestamp
        )

    return graph


def get_graph_statistics(graph):

    total_accounts = graph.number_of_nodes()
    total_transactions = graph.number_of_edges()

    total_money_moved = sum(
        data["amount"]
        for _, _, _, data in graph.edges(
            keys=True,
            data=True
        )
    )

    connected_components = (
        nx.number_weakly_connected_components(graph)
        if total_accounts > 0
        else 0
    )

    return {
        "total_accounts": total_accounts,
        "total_transactions": total_transactions,
        "total_money_moved": total_money_moved,
        "connected_components": connected_components
    }