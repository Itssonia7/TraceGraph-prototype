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
    "cycle",
    "transaction_ids",
    "hop_count",
    "duration_minutes",
    "starting_amount",
    "closing_amount",
    "total_transaction_amount",
    "amount_change_ratio",
    "detected_pattern"
]


def detect_circular_transactions(
    df,
    min_hops=3,
    max_hops=6,
    max_gap_minutes=30,
    max_cycle_duration_minutes=120,
    max_cycles=1000
):
    """
    Detect directed circular transaction patterns.

    A cycle occurs when money moves through multiple
    accounts and eventually returns to its starting account.

    Each account can appear only once in a cycle,
    except for the starting account at the end.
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
        raise ValueError("Maximum time gap must be positive.")

    if max_cycle_duration_minutes <= 0:
        raise ValueError(
            "Maximum cycle duration must be positive."
        )

    if max_cycles <= 0:
        raise ValueError("max_cycles must be positive.")

    if df.empty:
        return pd.DataFrame(columns=OUTPUT_COLUMNS)

    # Prepare transaction records
    transactions = df[REQUIRED_COLUMNS].copy()

    transactions["transaction_id"] = (
        transactions["transaction_id"].astype(str).str.strip()
    )

    transactions["sender_id"] = (
        transactions["sender_id"].astype(str).str.strip()
    )

    transactions["receiver_id"] = (
        transactions["receiver_id"].astype(str).str.strip()
    )

    transactions["amount"] = pd.to_numeric(
        transactions["amount"],
        errors="coerce"
    )

    transactions["timestamp"] = pd.to_datetime(
        transactions["timestamp"],
        errors="coerce"
    )

    # Validate records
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

    if (
        transactions["sender_id"].eq("").any()
        or transactions["receiver_id"].eq("").any()
        or transactions["transaction_id"].eq("").any()
    ):
        raise ValueError("Account and transaction IDs cannot be empty.")

    # Build an outgoing transaction index
    outgoing = {}

    for row in transactions.to_dict("records"):

        account = row["sender_id"]

        outgoing.setdefault(account, []).append(row)

    # Sort transactions chronologically
    for account in outgoing:

        outgoing[account].sort(
            key=lambda txn: txn["timestamp"]
        )

    accounts = sorted(
        set(transactions["sender_id"]) |
        set(transactions["receiver_id"])
    )

    detected_cycles = []
    seen_cycles = set()

    def explore_cycle(
        start_account,
        current_account,
        path,
        visited_accounts
    ):

        if len(detected_cycles) >= max_cycles:
            return

        if len(path) >= max_hops:
            return

        last_transaction = path[-1]

        # Examine outgoing transactions
        for next_txn in outgoing.get(current_account, []):

            next_account = next_txn["receiver_id"]

            # Transfers must occur chronologically
            time_gap = (
                next_txn["timestamp"]
                - last_transaction["timestamp"]
            )

            gap_minutes = time_gap.total_seconds() / 60

            if not 0 < gap_minutes <= max_gap_minutes:
                continue

            first_timestamp = path[0]["timestamp"]

            total_duration = (
                next_txn["timestamp"] - first_timestamp
            ).total_seconds() / 60

            if total_duration > max_cycle_duration_minutes:
                continue

            # Check whether the transaction returns
            # money to the original account.
            if next_account == start_account:

                complete_path = path + [next_txn]

                hop_count = len(complete_path)

                if not min_hops <= hop_count <= max_hops:
                    continue

                transaction_ids = tuple(
                    txn["transaction_id"]
                    for txn in complete_path
                )

                if transaction_ids in seen_cycles:
                    continue

                seen_cycles.add(transaction_ids)

                accounts_in_cycle = [
                    start_account
                ] + [
                    txn["receiver_id"]
                    for txn in complete_path
                ]

                starting_amount = complete_path[0]["amount"]
                closing_amount = complete_path[-1]["amount"]

                amount_change_ratio = (
                    closing_amount / starting_amount
                )

                detected_cycles.append({
                    "start_account": start_account,
                    "cycle": accounts_in_cycle,
                    "transaction_ids": list(transaction_ids),
                    "hop_count": hop_count,
                    "duration_minutes": round(
                        total_duration, 2
                    ),
                    "starting_amount": starting_amount,
                    "closing_amount": closing_amount,
                    "total_transaction_amount": sum(
                        txn["amount"]
                        for txn in complete_path
                    ),
                    "amount_change_ratio": round(
                        amount_change_ratio, 3
                    ),
                    "detected_pattern": (
                        "Potential circular transaction"
                    )
                })

                if len(detected_cycles) >= max_cycles:
                    return

                continue

            # Prevent revisiting accounts
            if next_account in visited_accounts:
                continue

            # Canonical ordering prevents duplicate
            # rotations of the same directed cycle.
            if next_account < start_account:
                continue

            # Explore the next account
            explore_cycle(
                start_account,
                next_account,
                path + [next_txn],
                visited_accounts | {next_account}
            )

            if len(detected_cycles) >= max_cycles:
                return

    # Start exploring from every account
    for start_account in accounts:

        for transaction in outgoing.get(start_account, []):

            next_account = transaction["receiver_id"]

            if next_account == start_account:
                continue

            # Only start from the smallest account
            # in a potential cycle.
            if next_account < start_account:
                continue

            explore_cycle(
                start_account,
                next_account,
                [transaction],
                {
                    start_account,
                    next_account
                }
            )

            if len(detected_cycles) >= max_cycles:
                break

        if len(detected_cycles) >= max_cycles:
            break

    return pd.DataFrame(
        detected_cycles,
        columns=OUTPUT_COLUMNS
    )