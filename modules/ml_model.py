import pandas as pd

from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import RobustScaler


REQUIRED_COLUMNS = [
    "transaction_id",
    "sender_id",
    "receiver_id",
    "amount",
    "timestamp"
]


FEATURE_COLUMNS = [
    "incoming_count",
    "outgoing_count",
    "distinct_incoming_accounts",
    "distinct_outgoing_accounts",
    "incoming_amount",
    "outgoing_amount",
    "average_incoming_amount",
    "average_outgoing_amount",
    "incoming_amount_std",
    "outgoing_amount_std",
    "pass_through_ratio",
    "rapid_outgoing_count",
    "rapid_outgoing_fraction",
    "average_rapid_delay_minutes",
    "activity_duration_hours",
    "total_amount_moved"
]


def extract_account_features(
    df,
    rapid_window_minutes=30
):
    """
    Extract numerical transaction behaviour features
    for every account.

    These features become the input to Isolation Forest.
    """

    missing = [
        col for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing required columns: {missing}"
        )

    if rapid_window_minutes <= 0:
        raise ValueError(
            "Rapid movement window must be positive."
        )

    if df.empty:
        return pd.DataFrame(
            columns=["account_id"] + FEATURE_COLUMNS
        )

    transactions = df[REQUIRED_COLUMNS].copy()

    # Clean identifiers
    for col in [
        "transaction_id",
        "sender_id",
        "receiver_id"
    ]:
        transactions[col] = (
            transactions[col]
            .astype("string")
            .str.strip()
        )

    # Convert amounts and timestamps
    transactions["amount"] = pd.to_numeric(
        transactions["amount"],
        errors="coerce"
    )

    transactions["timestamp"] = pd.to_datetime(
        transactions["timestamp"],
        errors="coerce",
        utc=True
    )

    # Validate transaction records
    if transactions.isna().any().any():
        raise ValueError(
            "Invalid or missing transaction data."
        )

    if (
        transactions["transaction_id"].eq("").any()
        or transactions["sender_id"].eq("").any()
        or transactions["receiver_id"].eq("").any()
    ):
        raise ValueError(
            "Transaction and account IDs cannot be empty."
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
    )

    accounts = sorted(
        set(transactions["sender_id"]) |
        set(transactions["receiver_id"])
    )

    rapid_window = pd.Timedelta(
        minutes=rapid_window_minutes
    )

    feature_records = []

    # Calculate features for every account
    for account in accounts:

        incoming = transactions[
            transactions["receiver_id"] == account
        ].sort_values("timestamp")

        outgoing = transactions[
            transactions["sender_id"] == account
        ].sort_values("timestamp")

        incoming_count = len(incoming)

        outgoing_count = len(outgoing)

        distinct_incoming = (
            incoming["sender_id"].nunique()
        )

        distinct_outgoing = (
            outgoing["receiver_id"].nunique()
        )

        incoming_total = incoming["amount"].sum()

        outgoing_total = outgoing["amount"].sum()

        average_incoming = (
            incoming["amount"].mean()
            if incoming_count > 0
            else 0
        )

        average_outgoing = (
            outgoing["amount"].mean()
            if outgoing_count > 0
            else 0
        )

        incoming_std = (
            incoming["amount"].std()
            if incoming_count > 1
            else 0
        )

        outgoing_std = (
            outgoing["amount"].std()
            if outgoing_count > 1
            else 0
        )

        # Proportion of incoming funds represented
        # by outgoing transfers.
        pass_through_ratio = (
            min(incoming_total, outgoing_total)
            / incoming_total
            if incoming_total > 0
            else 0
        )

        # Detect rapid outgoing transactions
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
            else 0
        )

        # Calculate account activity duration
        account_timestamps = pd.concat([
            incoming["timestamp"],
            outgoing["timestamp"]
        ])

        activity_duration = 0

        if len(account_timestamps) > 1:

            activity_duration = (
                account_timestamps.max()
                - account_timestamps.min()
            ).total_seconds() / 3600

        feature_records.append({

            "account_id": account,

            "incoming_count": incoming_count,

            "outgoing_count": outgoing_count,

            "distinct_incoming_accounts": distinct_incoming,

            "distinct_outgoing_accounts": distinct_outgoing,

            "incoming_amount": incoming_total,

            "outgoing_amount": outgoing_total,

            "average_incoming_amount": average_incoming,

            "average_outgoing_amount": average_outgoing,

            "incoming_amount_std": incoming_std,

            "outgoing_amount_std": outgoing_std,

            "pass_through_ratio": pass_through_ratio,

            "rapid_outgoing_count": rapid_outgoing_count,

            "rapid_outgoing_fraction": rapid_fraction,

            "average_rapid_delay_minutes": average_rapid_delay,

            "activity_duration_hours": activity_duration,

            "total_amount_moved": (
                incoming_total + outgoing_total
            )
        })

    return pd.DataFrame(feature_records)


def detect_anomalous_accounts(
    df,
    contamination=0.10,
    rapid_window_minutes=30,
    n_estimators=200,
    random_state=42
):
    """
    Detect unusual account behaviour using Isolation Forest.

    Returns account-level features, anomaly scores,
    anomaly classifications and ranking.

    An anomaly is not necessarily fraudulent.
    """

    if not 0 < contamination <= 0.5:
        raise ValueError(
            "Contamination must be between 0 and 0.5."
        )

    if n_estimators < 1:
        raise ValueError(
            "n_estimators must be positive."
        )

    # Extract account-level features
    features = extract_account_features(
        df,
        rapid_window_minutes=rapid_window_minutes
    )

    if features.empty:
        return pd.DataFrame(
            columns=[
                "account_id",
                *FEATURE_COLUMNS,
                "anomaly_score",
                "anomaly_status",
                "is_anomaly",
                "anomaly_rank"
            ]
        )

    if len(features) < 3:
        raise ValueError(
            "At least three accounts are required "
            "for this anomaly detection experiment."
        )

    # Prepare numerical feature matrix
    X = features[FEATURE_COLUMNS].copy()

    X = X.astype(float)

    # Handle any numerical inconsistencies
    X = X.fillna(0)

    # Scale features robustly
    scaler = RobustScaler()

    X_scaled = scaler.fit_transform(X)

    # Create Isolation Forest model
    model = IsolationForest(
        n_estimators=n_estimators,
        contamination=contamination,
        random_state=random_state
    )

    # Train and predict
    predictions = model.fit_predict(X_scaled)

    # Higher anomaly score = more unusual
    anomaly_scores = -model.decision_function(
        X_scaled
    )

    # Attach model results
    features["anomaly_score"] = anomaly_scores

    features["anomaly_status"] = [
        "ANOMALY" if prediction == -1 else "NORMAL"
        for prediction in predictions
    ]

    features["is_anomaly"] = [
        prediction == -1
        for prediction in predictions
    ]

    # Rank accounts by anomaly score
    features = features.sort_values(
        by="anomaly_score",
        ascending=False
    ).reset_index(drop=True)

    features["anomaly_rank"] = (
        features.index + 1
    )

    return features