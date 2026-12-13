import pandas as pd


def detect_mule_candidates(
    df,
    rapid_window_minutes=30,
    min_incoming_accounts=3,
    min_outgoing_transactions=2,
    min_pass_through_ratio=0.5
):
    required_columns = [
        "transaction_id",
        "sender_id",
        "receiver_id",
        "amount",
        "timestamp"
    ]

    missing = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing:
        raise ValueError(f"Missing columns: {missing}")

    if df.empty:
        return pd.DataFrame()

    transactions = df.copy()

    transactions["timestamp"] = pd.to_datetime(
        transactions["timestamp"],
        errors="raise"
    )

    transactions["amount"] = pd.to_numeric(
        transactions["amount"],
        errors="raise"
    )

    accounts = sorted(
        set(transactions["sender_id"]) |
        set(transactions["receiver_id"])
    )

    candidates = []

    for account in accounts:

        incoming = transactions[
            transactions["receiver_id"] == account
        ].sort_values("timestamp")

        outgoing = transactions[
            transactions["sender_id"] == account
        ].sort_values("timestamp")

        incoming_count = len(incoming)
        outgoing_count = len(outgoing)

        distinct_incoming = incoming["sender_id"].nunique()
        distinct_outgoing = outgoing["receiver_id"].nunique()

        incoming_amount = incoming["amount"].sum()
        outgoing_amount = outgoing["amount"].sum()

        # Calculate how much incoming money is
        # subsequently transferred out.
        pass_through_ratio = (
            min(outgoing_amount, incoming_amount)
            / incoming_amount
            if incoming_amount > 0
            else 0
        )

        # Identify outgoing transactions that happen
        # shortly after receiving money.
        rapid_outgoing_count = 0
        rapid_delays = []

        window = pd.Timedelta(
            minutes=rapid_window_minutes
        )

        for _, out_txn in outgoing.iterrows():

            recent_incoming = incoming[
                (incoming["timestamp"] <= out_txn["timestamp"]) &
                (incoming["timestamp"] >= out_txn["timestamp"] - window)
            ]

            if not recent_incoming.empty:

                rapid_outgoing_count += 1

                latest_incoming = recent_incoming["timestamp"].max()

                delay = (
                    out_txn["timestamp"] - latest_incoming
                ).total_seconds() / 60

                rapid_delays.append(delay)

        average_rapid_delay = (
            sum(rapid_delays) / len(rapid_delays)
            if rapid_delays
            else None
        )

        # Apply collection and redistribution conditions.
        collection_pattern = (
            distinct_incoming >= min_incoming_accounts
        )

        distribution_pattern = (
            outgoing_count >= min_outgoing_transactions
            and distinct_outgoing >= 2
        )

        rapid_movement_pattern = (
            rapid_outgoing_count >= 1
            and pass_through_ratio >= min_pass_through_ratio
        )

        if (
            collection_pattern
            and distribution_pattern
            and rapid_movement_pattern
        ):

            candidates.append({
                "account_id": account,
                "incoming_transactions": incoming_count,
                "outgoing_transactions": outgoing_count,
                "distinct_incoming_accounts": distinct_incoming,
                "distinct_outgoing_accounts": distinct_outgoing,
                "incoming_amount": incoming_amount,
                "outgoing_amount": outgoing_amount,
                "pass_through_ratio": round(
                    pass_through_ratio, 3
                ),
                "rapid_outgoing_count": rapid_outgoing_count,
                "average_rapid_delay_minutes": round(
                    average_rapid_delay, 2
                ),
                "detected_pattern": (
                    "Collection + Redistribution + Rapid Movement"
                )
            })

    return pd.DataFrame(candidates)