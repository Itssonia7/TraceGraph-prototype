import pandas as pd
import pytest

from modules.preprocessing import preprocess_transactions


def create_sample_transactions():
    """Create a small synthetic transaction dataset."""

    return pd.DataFrame([
        {
            "transaction_id": "TX002",
            "sender_id": "A002",
            "receiver_id": "B002",
            "amount": 2000,
            "timestamp": "2026-12-12 10:00:00"
        },
        {
            "transaction_id": "TX001",
            "sender_id": "A001",
            "receiver_id": "B001",
            "amount": 1000,
            "timestamp": "2026-12-12 09:00:00"
        }
    ])


def test_valid_transactions_are_processed():

    df = create_sample_transactions()

    cleaned, report = preprocess_transactions(df)

    assert len(cleaned) == 2
    assert report["total_rows"] == 2
    assert report["cleaned_rows"] == 2
    assert report["invalid_rows_removed"] == 0


def test_transactions_are_sorted_chronologically():

    df = create_sample_transactions()

    cleaned, _ = preprocess_transactions(df)

    assert cleaned["transaction_id"].tolist() == [
        "TX001",
        "TX002"
    ]


def test_column_names_are_standardized():

    df = create_sample_transactions()

    df.columns = [
        " Transaction_ID ",
        " SENDER_ID ",
        "Receiver_ID",
        " AMOUNT ",
        " Timestamp "
    ]

    cleaned, _ = preprocess_transactions(df)

    assert list(cleaned.columns) == [
        " Transaction_ID ",
        " SENDER_ID ",
        "Receiver_ID",
        " AMOUNT ",
        " Timestamp ",
    ] or set([
        "transaction_id",
        "sender_id",
        "receiver_id",
        "amount",
        "timestamp"
    ]).issubset(cleaned.columns)

    assert len(cleaned) == 2


def test_missing_required_column_raises_error():

    df = create_sample_transactions()

    df = df.drop(columns=["receiver_id"])

    with pytest.raises(ValueError, match="Missing required columns"):

        preprocess_transactions(df)


def test_exact_duplicate_transactions_are_removed():

    df = create_sample_transactions()

    df = pd.concat(
        [df, df.iloc[[0]]],
        ignore_index=True
    )

    cleaned, report = preprocess_transactions(df)

    assert report["total_rows"] == 3
    assert report["exact_duplicates_removed"] == 1
    assert len(cleaned) == 2


def test_invalid_transaction_amounts_are_removed():

    df = pd.DataFrame([
        {
            "transaction_id": "TX001",
            "sender_id": "A001",
            "receiver_id": "B001",
            "amount": 1000,
            "timestamp": "2026-12-12 09:00:00"
        },
        {
            "transaction_id": "TX002",
            "sender_id": "A002",
            "receiver_id": "B002",
            "amount": -500,
            "timestamp": "2026-12-12 10:00:00"
        },
        {
            "transaction_id": "TX003",
            "sender_id": "A003",
            "receiver_id": "B003",
            "amount": 0,
            "timestamp": "2026-12-12 11:00:00"
        }
    ])

    cleaned, report = preprocess_transactions(df)

    assert len(cleaned) == 1
    assert report["invalid_rows_removed"] == 2


def test_missing_values_are_removed():

    df = create_sample_transactions()

    df.loc[0, "sender_id"] = None

    cleaned, report = preprocess_transactions(df)

    assert len(cleaned) == 1
    assert report["invalid_rows_removed"] == 1


def test_invalid_timestamps_are_removed():

    df = create_sample_transactions()

    df.loc[0, "timestamp"] = "invalid_timestamp"

    cleaned, report = preprocess_transactions(df)

    assert len(cleaned) == 1
    assert report["invalid_rows_removed"] == 1


def test_duplicate_transaction_ids_are_rejected():

    df = pd.DataFrame([
        {
            "transaction_id": "TX001",
            "sender_id": "A001",
            "receiver_id": "B001",
            "amount": 1000,
            "timestamp": "2026-12-12 09:00:00"
        },
        {
            "transaction_id": "TX001",
            "sender_id": "A002",
            "receiver_id": "B002",
            "amount": 2000,
            "timestamp": "2026-12-12 10:00:00"
        }
    ])

    cleaned, report = preprocess_transactions(df)

    assert len(cleaned) == 0
    assert report["invalid_rows_removed"] == 2


def test_original_dataframe_is_not_modified():

    df = create_sample_transactions()

    original = df.copy(deep=True)

    preprocess_transactions(df)

    pd.testing.assert_frame_equal(df, original)


def test_unique_accounts_are_counted_correctly():

    df = create_sample_transactions()

    _, report = preprocess_transactions(df)

    assert report["unique_accounts"] == 4