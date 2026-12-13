import pandas as pd


REQUIRED_COLUMNS = [
    "transaction_id",
    "sender_id",
    "receiver_id",
    "amount",
    "timestamp"
]


def preprocess_transactions(df):
    """
    Clean and validate financial transaction data.

    Returns:
        cleaned_df: Validated transaction records.
        report: Summary of cleaning operations.
    """

    # Preserve the original uploaded data
    df = df.copy()

    # Standardize column names
    df.columns = [str(col).strip().lower() for col in df.columns]

    # Check whether required columns exist
    missing_columns = [
        col for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    total_rows = len(df)

    # Standardize account and transaction IDs
    for col in ["transaction_id", "sender_id", "receiver_id"]:
        df[col] = df[col].astype("string").str.strip()
        df[col] = df[col].replace("", pd.NA)

    # Convert transaction amounts into numeric values
    df["amount"] = pd.to_numeric(
        df["amount"], errors="coerce"
    )

    # Convert timestamps into datetime objects
    df["timestamp"] = pd.to_datetime(
        df["timestamp"], errors="coerce"
    )

    # Remove exact duplicate records
    before_duplicates = len(df)

    df = df.drop_duplicates()

    exact_duplicates_removed = (
        before_duplicates - len(df)
    )

    # Identify transactions with missing information
    missing_data = df[
        ["transaction_id", "sender_id", "receiver_id",
         "amount", "timestamp"]
    ].isna().any(axis=1)

    # Identify invalid transaction amounts
    invalid_amounts = df["amount"] <= 0

    # Reject all records sharing a duplicated transaction ID
    duplicate_ids = df["transaction_id"].duplicated(
        keep=False
    )

    # Identify invalid records
    invalid_records = (
        missing_data |
        invalid_amounts |
        duplicate_ids
    )

    invalid_rows_removed = int(invalid_records.sum())

    # Keep only valid records
    cleaned_df = df.loc[~invalid_records].copy()

    # Sort transactions chronologically
    cleaned_df = cleaned_df.sort_values(
        by="timestamp"
    ).reset_index(drop=True)

    # Generate a cleaning report
    report = {
        "total_rows": total_rows,
        "exact_duplicates_removed": exact_duplicates_removed,
        "invalid_rows_removed": invalid_rows_removed,
        "cleaned_rows": len(cleaned_df),
        "unique_accounts": len(
            set(cleaned_df["sender_id"]) |
            set(cleaned_df["receiver_id"])
        )
    }

    return cleaned_df, report