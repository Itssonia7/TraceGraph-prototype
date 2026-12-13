import pandas as pd


REQUIRED_COLUMNS = [
    "transaction_id",
    "sender_id",
    "receiver_id",
    "amount",
    "timestamp"
]


def detect_accounts_from_paths(paths, account_column):

    account_details = {}

    if paths is None or paths.empty:
        return account_details

    if account_column not in paths.columns:
        raise ValueError(
            f"Missing column: {account_column}"
        )

    for _, row in paths.iterrows():

        accounts = row[account_column]

        if not isinstance(accounts, (list, tuple, set)):
            continue

        for account in set(accounts):

            account_details.setdefault(account, []).append(row)

    return account_details


def calculate_risk_scores(
    df,
    mule_candidates=None,
    layered_paths=None,
    circular_cycles=None,
    rapid_window_minutes=30
):
    """
    Calculate explainable investigation-priority scores
    for financial accounts.

    Risk scores are heuristic prioritization scores,
    NOT probabilities of criminal activity.

    Signal weights:
        Mule-like activity:       30 points
        Layered transactions:     25 points
        Circular transactions:   25 points
        Rapid fund movement:      20 points

    Maximum score: 100
    """

    # Validate transaction data
    missing = [
        col for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing transaction columns: {missing}"
        )

    if rapid_window_minutes <= 0:
        raise ValueError(
            "Rapid movement window must be positive."
        )

    if df.empty:
        return pd.DataFrame()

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

    # Prepare detection outputs
    mule_accounts = {}

    if mule_candidates is not None and not mule_candidates.empty:

        if "account_id" not in mule_candidates.columns:
            raise ValueError(
                "Mule detection results must contain account_id."
            )

        mule_accounts = (
            mule_candidates
            .drop_duplicates("account_id")
            .set_index("account_id")
            .to_dict("index")
        )

    layered_accounts = detect_accounts_from_paths(
        layered_paths,
        "accounts"
    )

    circular_accounts = detect_accounts_from_paths(
        circular_cycles,
        "cycle"
    )

    # Identify all accounts
    accounts = sorted(
        set(transactions["sender_id"]) |
        set(transactions["receiver_id"])
    )

    risk_results = []

    rapid_window = pd.Timedelta(
        minutes=rapid_window_minutes
    )

    # Calculate account-level features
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

        total_incoming = incoming["amount"].sum()
        total_outgoing = outgoing["amount"].sum()

        # Calculate the proportion of incoming funds
        # represented by outgoing transactions.
        pass_through_ratio = (
            min(total_outgoing, total_incoming)
            / total_incoming
            if total_incoming > 0
            else 0
        )

        # Detect rapid outgoing transfers
        rapid_outgoing_count = 0
        rapid_delays = []

        for _, outgoing_txn in outgoing.iterrows():

            recent_incoming = incoming[
                (
                    incoming["timestamp"]
                    <= outgoing_txn["timestamp"]
                )
                &
                (
                    incoming["timestamp"]
                    >= outgoing_txn["timestamp"] - rapid_window
                )
            ]

            if not recent_incoming.empty:

                rapid_outgoing_count += 1

                latest_incoming = (
                    recent_incoming["timestamp"].max()
                )

                delay = (
                    outgoing_txn["timestamp"]
                    - latest_incoming
                ).total_seconds() / 60

                rapid_delays.append(delay)

        rapid_fraction = (
            rapid_outgoing_count / outgoing_count
            if outgoing_count > 0
            else 0
        )

        average_rapid_delay = (
            sum(rapid_delays) / len(rapid_delays)
            if rapid_delays
            else None
        )

        # ---------------------------------
        # SIGNAL 1: MONEY-MULE CANDIDATE
        # ---------------------------------

        mule_score = (
            30 if account in mule_accounts else 0
        )

        # ---------------------------------
        # SIGNAL 2: LAYERED TRANSACTIONS
        # ---------------------------------

        layer_matches = layered_accounts.get(
            account, []
        )

        layering_score = (
            25 if layer_matches else 0
        )

        # ---------------------------------
        # SIGNAL 3: CIRCULAR TRANSACTIONS
        # ---------------------------------

        cycle_matches = circular_accounts.get(
            account, []
        )

        cycle_score = (
            25 if cycle_matches else 0
        )

        # ---------------------------------
        # SIGNAL 4: RAPID FUND MOVEMENT
        # ---------------------------------

        rapid_score = round(
            20 * min(1, rapid_fraction)
            * min(1, pass_through_ratio),
            2
        )

        # ---------------------------------
        # TOTAL INVESTIGATION PRIORITY
        # ---------------------------------

        total_score = round(
            mule_score
            + layering_score
            + cycle_score
            + rapid_score,
            2
        )

        total_score = min(100, total_score)

        # Assign risk levels
        if total_score >= 70:
            risk_level = "HIGH"

        elif total_score >= 40:
            risk_level = "MEDIUM"

        else:
            risk_level = "LOW"

        # ---------------------------------
        # GENERATE EXPLAINABLE EVIDENCE
        # ---------------------------------

        evidence = []
        detected_patterns = []

        if account in mule_accounts:

            mule_info = mule_accounts[account]

            detected_patterns.append(
                "Money-mule candidate"
            )

            evidence.append(
                "Collection and redistribution behaviour detected: "
                f"{mule_info.get('distinct_incoming_accounts', 0)} "
                "distinct incoming accounts and "
                f"{mule_info.get('distinct_outgoing_accounts', 0)} "
                "distinct outgoing accounts."
            )

        if layer_matches:

            detected_patterns.append(
                "Layered transactions"
            )

            for path in layer_matches[:3]:

                evidence.append(
                    "Account participates in a layered path: "
                    f"{' → '.join(path['accounts'])}."
                )

        if cycle_matches:

            detected_patterns.append(
                "Circular transactions"
            )

            for cycle in cycle_matches[:3]:

                evidence.append(
                    "Account participates in a circular path: "
                    f"{' → '.join(cycle['cycle'])}."
                )

        if rapid_score > 0:

            detected_patterns.append(
                "Rapid fund movement"
            )

            evidence.append(
                f"{rapid_outgoing_count} of {outgoing_count} "
                "outgoing transactions occurred within "
                f"{rapid_window_minutes} minutes of an incoming "
                "transaction. Pass-through ratio: "
                f"{pass_through_ratio:.1%}."
            )

        if not evidence:

            evidence.append(
                "No configured suspicious transaction patterns detected."
            )

        risk_results.append({

            "account_id": account,

            "risk_score": total_score,

            "risk_level": risk_level,

            "mule_signal_score": mule_score,

            "layering_signal_score": layering_score,

            "cycle_signal_score": cycle_score,

            "rapid_movement_score": rapid_score,

            "incoming_transactions": incoming_count,

            "outgoing_transactions": outgoing_count,

            "distinct_incoming_accounts": distinct_incoming,

            "distinct_outgoing_accounts": distinct_outgoing,

            "incoming_amount": round(total_incoming, 2),

            "outgoing_amount": round(total_outgoing, 2),

            "pass_through_ratio": round(
                pass_through_ratio, 3
            ),

            "rapid_outgoing_count": rapid_outgoing_count,

            "average_rapid_delay_minutes": (
                round(average_rapid_delay, 2)
                if average_rapid_delay is not None
                else None
            ),

            "detected_patterns": detected_patterns,

            "evidence": evidence

        })

    # Create account-level risk report
    results = pd.DataFrame(risk_results)

    results = results.sort_values(
        by=["risk_score", "account_id"],
        ascending=[False, True]
    ).reset_index(drop=True)

    return results