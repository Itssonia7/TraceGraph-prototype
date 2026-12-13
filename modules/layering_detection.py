import pandas as pd


REQUIRED_COLUMNS = [
    "transaction_id",
    "sender_id",
    "receiver_id",
    "amount",
    "timestamp"
]

OUTPUT_COLUMNS = [
    "start_account",
    "end_account",
    "accounts",
    "transaction_ids",
    "hop_count",
    "duration_minutes",
    "starting_amount",
    "ending_amount",
    "amount_retention_ratio",
    "detected_pattern"
]


def detect_layered_paths(
    df,
    min_hops=3,
    max_hops=5,
    max_gap_minutes=30,
    min_amount_retention=0.5,
    max_paths=1000
):
    """
    Detect potentially layered transaction paths.

    Identifies sequential money transfers between
    multiple accounts within configurable time windows.

    Removes overlapping paths that are entirely
    contained within longer detected paths.
    """

    # Validate required columns
    missing = [
        col for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing required columns: {missing}"
        )

    # Validate configuration
    if min_hops < 2 or max_hops < min_hops:
        raise ValueError("Invalid hop limits.")

    if max_gap_minutes <= 0:
        raise ValueError("Time window must be positive.")

    if not 0 < min_amount_retention <= 1:
        raise ValueError(
            "Amount retention must be between 0 and 1."
        )

    if max_paths <= 0:
        raise ValueError("max_paths must be positive.")

    if df.empty:
        return pd.DataFrame(columns=OUTPUT_COLUMNS)

    # Prepare transaction data
    transactions = df[REQUIRED_COLUMNS].copy()

    transactions["timestamp"] = pd.to_datetime(
        transactions["timestamp"],
        errors="coerce"
    )

    transactions["amount"] = pd.to_numeric(
        transactions["amount"],
        errors="coerce"
    )

    if transactions.isna().any().any():
        raise ValueError(
            "Transaction data contains missing or invalid values."
        )

    if (transactions["amount"] <= 0).any():
        raise ValueError(
            "Transaction amounts must be positive."
        )

    if transactions["transaction_id"].duplicated().any():
        raise ValueError(
            "Duplicate transaction IDs found."
        )

    transactions = transactions.sort_values(
        "timestamp"
    ).reset_index(drop=True)

    # Create an index of outgoing transactions
    outgoing = {}

    for row in transactions.to_dict("records"):

        account = row["sender_id"]

        outgoing.setdefault(account, []).append(row)

    # Sort transactions for every account
    for account in outgoing:

        outgoing[account].sort(
            key=lambda txn: txn["timestamp"]
        )

    detected_paths = []

    def explore_path(path, visited_accounts):

        if len(detected_paths) >= max_paths:
            return

        last_transaction = path[-1]

        current_account = last_transaction["receiver_id"]

        extensions = []

        # Find possible next transactions
        for next_txn in outgoing.get(current_account, []):

            next_account = next_txn["receiver_id"]

            # Prevent circular paths
            if next_account in visited_accounts:
                continue

            # Calculate time between transfers
            time_gap = (
                next_txn["timestamp"]
                - last_transaction["timestamp"]
            )

            gap_minutes = time_gap.total_seconds() / 60

            if not 0 < gap_minutes <= max_gap_minutes:
                continue

            # Check amount retention
            amount_ratio = (
                next_txn["amount"]
                / last_transaction["amount"]
            )

            if amount_ratio < min_amount_retention:
                continue

            extensions.append(next_txn)

        # Record a completed or maximum-length path
        if len(path) >= min_hops and (
            not extensions or len(path) >= max_hops
        ):

            first_transaction = path[0]

            starting_amount = first_transaction["amount"]
            ending_amount = last_transaction["amount"]

            duration = (
                last_transaction["timestamp"]
                - first_transaction["timestamp"]
            ).total_seconds() / 60

            accounts = [
                first_transaction["sender_id"]
            ] + [
                txn["receiver_id"]
                for txn in path
            ]

            detected_paths.append({
                "start_account": accounts[0],
                "end_account": accounts[-1],
                "accounts": accounts,
                "transaction_ids": [
                    txn["transaction_id"]
                    for txn in path
                ],
                "hop_count": len(path),
                "duration_minutes": round(duration, 2),
                "starting_amount": starting_amount,
                "ending_amount": ending_amount,
                "amount_retention_ratio": round(
                    ending_amount / starting_amount,
                    3
                ),
                "detected_pattern": (
                    "Potential layered transaction path"
                )
            })

            return

        # Explore subsequent transfers
        for next_txn in extensions:

            explore_path(
                path + [next_txn],
                visited_accounts | {
                    next_txn["receiver_id"]
                }
            )

            if len(detected_paths) >= max_paths:
                return

    # Start path exploration from every transaction
    for transaction in transactions.to_dict("records"):

        if len(detected_paths) >= max_paths:
            break

        explore_path(
            [transaction],
            {
                transaction["sender_id"],
                transaction["receiver_id"]
            }
        )

    # Remove duplicate transaction sequences
    unique_paths = {}

    for path in detected_paths:

        transaction_ids = tuple(
            path["transaction_ids"]
        )

        unique_paths[transaction_ids] = path

    detected_paths = list(unique_paths.values())

    # Remove shorter paths completely contained
    # inside longer detected paths.
    maximal_paths = []

    for candidate in detected_paths:

        candidate_ids = candidate["transaction_ids"]

        is_subpath = False

        for other in detected_paths:

            other_ids = other["transaction_ids"]

            if len(other_ids) <= len(candidate_ids):
                continue

            for i in range(
                len(other_ids) - len(candidate_ids) + 1
            ):

                if (
                    other_ids[i:i + len(candidate_ids)]
                    == candidate_ids
                ):
                    is_subpath = True
                    break

            if is_subpath:
                break

        if not is_subpath:
            maximal_paths.append(candidate)

    # Return final detection results
    return pd.DataFrame(
        maximal_paths,
        columns=OUTPUT_COLUMNS
    )