# ◈ TraceGraph

### Financial Intelligence & Suspicious Transaction Network Detection

TraceGraph is an AI-powered financial transaction analysis platform that combines **graph analytics, network analysis and machine learning** to identify potentially suspicious financial transaction patterns.

It transforms raw transaction records into interactive financial networks, helping investigators explore account relationships, detect unusual fund movements and understand suspicious transaction behaviour through explainable risk scoring and visual evidence.

> **Project Status:** Prototype — Under Active Development

---

## Overview

Financial transaction networks can contain complex patterns that are difficult to identify through traditional tabular analysis.

TraceGraph approaches this problem by modelling financial transactions as a directed graph, where accounts represent nodes and financial transfers represent directed edges.

It analyses these networks to identify patterns such as:

- Money-mule-like collection and redistribution.
- Layered financial transactions.
- Circular fund transfers.
- Rapid movement of funds.
- Unusual account behaviour using machine learning.

The platform provides an interactive dashboard for exploring transaction networks, investigating suspicious accounts and examining the evidence behind detection results.

---

## Key Features

### 1. Transaction Data Processing

- Upload transaction datasets in CSV format.
- Validate transaction records.
- Remove exact duplicate transactions.
- Identify and remove invalid records.
- Sort transactions chronologically.
- Generate transaction-cleaning reports.

### 2. Transaction Network Construction

- Construct directed transaction graphs using NetworkX.
- Represent financial accounts as graph nodes.
- Represent transactions as directed edges.
- Preserve transaction information such as amount and timestamp.
- Analyse connected components and network statistics.

### 3. Money-Mule Detection

Identifies accounts exhibiting potential collection and redistribution behaviour.

The detection engine analyses:

- Incoming transaction patterns.
- Outgoing transaction patterns.
- Distinct incoming and outgoing accounts.
- Incoming and outgoing amounts.
- Pass-through ratios.
- Rapid fund movement.

### 4. Layered Transaction Detection

Identifies potential multi-hop transaction chains.

The detection engine examines:

- Transaction sequences.
- Intermediate accounts.
- Number of transfers.
- Transaction duration.
- Starting and ending amounts.
- Amount retention ratios.

### 5. Circular Transaction Detection

Identifies potential circular fund-transfer patterns.

The engine analyses:

- Circular account relationships.
- Transaction sequences.
- Number of transfers.
- Cycle duration.
- Starting and closing amounts.
- Amount-change ratios.

### 6. Explainable Risk Scoring

TraceGraph calculates account-level investigation-priority scores using signals from its detection engines.

The dashboard provides:

- Account risk scores.
- HIGH, MEDIUM and LOW risk classifications.
- Detected suspicious patterns.
- Supporting evidence.
- Account-level investigation summaries.

Risk scores are heuristic investigation-priority scores, not probabilities of criminal activity.

### 7. Machine Learning Anomaly Detection

Uses the **Isolation Forest** algorithm from Scikit-learn to identify unusual account behaviour.

The module produces:

- Anomaly scores.
- Anomaly classifications.
- Account rankings.
- Transaction activity features.

Anomaly classifications represent unusual behaviour and do not establish fraudulent activity.

### 8. Interactive Network Explorer

Explore transaction relationships through an interactive network visualization.

Features include:

- Interactive account nodes and transaction edges.
- Account selection and investigation.
- Node dragging and network navigation.
- Zoom and pan controls.
- Transaction details on hover.
- Highlighting of suspicious accounts.
- Highlighting of detected transaction paths and cycles.

### 9. Network Filtering

Filter the displayed transaction network using:

- Transaction date range.
- Minimum and maximum transaction amounts.
- Account risk levels.

The dashboard also provides updated network statistics after filtering.

### 10. Analytics Dashboard

Interactive Plotly visualizations provide:

- Account risk distribution.
- Top investigation-priority accounts.
- Transaction activity timeline.
- Transaction volume over time.
- Total money movement over time.

---

## Technology Stack

| Category                          | Technologies   |
| --------------------------------- | -------------- |
| Programming Language              | Python         |
| Dashboard                         | Streamlit      |
| Data Processing                   | Pandas         |
| Graph Analytics                   | NetworkX       |
| Machine Learning                  | Scikit-learn   |
| Statistical Visualization         | Plotly         |
| Interactive Network Visualization | PyVis          |
| Testing                           | Pytest         |
| Version Control                   | Git and GitHub |

---

## System Architecture

TraceGraph follows a modular architecture that separates transaction processing, graph construction, detection algorithms, risk analysis and visualization.

```text
                 TRACEGRAPH
                     |
                     v
             Streamlit Dashboard
                     |
                     v
              Transaction CSV
                     |
                     v
          Transaction Preprocessing
                     |
                     v
           Transaction Graph Builder
                     |
                     v
          +----------+----------+
          |          |          |
          v          v          v
       Money      Layering   Circular
       Mule       Detection  Detection
       Detection
          |          |          |
          +----------+----------+
                     |
                     v
              Risk Scoring
                     |
                     v
             Isolation Forest
                     |
                     v
           Investigation Results
                     |
                     v
          Interactive Visualizations
                     |
          +----------+----------+
          |          |          |
          v          v          v
       Dashboard  Watchlist   Network
       Analytics  & Account   Explorer
                  Investigation
```

---

## Project Structure

```text
TraceGraph-prototype/
│
├── app.py
│
├── data/
│   └── sample_transactions.csv
│
├── docs/
│
├── modules/
│   ├── __init__.py
│   ├── preprocessing.py
│   ├── graph_builder.py
│   ├── mule_detection.py
│   ├── layering_detection.py
│   ├── cycle_detection.py
│   ├── risk_scoring.py
│   └── ml_model.py
│
├── visualizations/
│   ├── charts.py
│   ├── network_filters.py
│   ├── network_graph.py
│   └── theme.py
│
├── tests/
│   └── test_preprocessing.py
│
├── .gitignore
├── README.md
└── requirements.txt
```

---

## Getting Started

### Prerequisites

Make sure you have the following installed:

- Python 3.12
- Git
- pip

### 1. Clone the repository

```bash
git clone https://github.com/Itssonia7/TraceGraph-prototype.git
```

### 2. Navigate to the project directory

```bash
cd TraceGraph-prototype
```

### 3. Create a virtual environment

```bash
python3.12 -m venv venv
```

### 4. Activate the environment

**Ubuntu / Linux / macOS:**

```bash
source venv/bin/activate
```

**Windows:**

```bash
venv\Scripts\activate
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Run the application

```bash
streamlit run app.py
```

The application should open in your browser at:

```text
http://localhost:8501
```

---

## Dataset Format

TraceGraph accepts CSV transaction datasets with the following required columns:

| Column           | Description                     | Example             |
| ---------------- | ------------------------------- | ------------------- |
| `transaction_id` | Unique transaction identifier   | TX001               |
| `sender_id`      | Account initiating the transfer | A001                |
| `receiver_id`    | Account receiving the transfer  | B001                |
| `amount`         | Transaction amount              | 1200                |
| `timestamp`      | Date and time of transaction    | 2026-12-12 09:00:00 |

### Example Dataset

```csv
transaction_id,sender_id,receiver_id,amount,timestamp
TX001,A001,B001,1200,2026-12-12 09:00:00
TX002,A002,B002,850,2026-12-12 09:03:00
TX003,A003,B003,2200,2026-12-12 09:08:00
TX004,B001,C001,300,2026-12-12 10:00:00
```

A synthetic demonstration dataset is included in:

```text
data/sample_transactions.csv
```

You can use this dataset to explore the application's features without uploading your own data.

---

## Testing

TraceGraph uses Pytest for automated testing.

Run the preprocessing test suite:

```bash
python -m pytest tests/test_preprocessing.py -v
```

Run all available tests:

```bash
python -m pytest -v
```

The current preprocessing test suite covers:

- Valid transaction processing.
- Chronological sorting.
- Column-name handling.
- Missing required columns.
- Duplicate transaction removal.
- Invalid transaction amounts.
- Missing values.
- Invalid timestamps.
- Duplicate transaction identifiers.
- Preservation of the original input DataFrame.
- Unique account counting.

---

## Deployment

TraceGraph is designed to be deployable through **Streamlit Community Cloud**.

Deployment configuration:

| Setting        | Value                            |
| -------------- | -------------------------------- |
| Repository     | `Itssonia7/TraceGraph-prototype` |
| Branch         | `main`                           |
| Main file      | `app.py`                         |
| Python version | 3.12                             |
| Dependencies   | `requirements.txt`               |

The application uses its included synthetic dataset by default and also supports user-uploaded CSV transaction data.

---

## Current Implementation Status

| Component                          | Status      |
| ---------------------------------- | ----------- |
| Transaction preprocessing          | Implemented |
| Transaction graph construction     | Implemented |
| Money-mule detection               | Implemented |
| Layered transaction detection      | Implemented |
| Circular transaction detection     | Implemented |
| Explainable risk scoring           | Implemented |
| Isolation Forest anomaly detection | Implemented |
| Interactive Streamlit dashboard    | Implemented |
| Account investigation              | Implemented |
| Suspicious account watchlist       | Implemented |
| Interactive network visualization  | Implemented |
| Suspicious path highlighting       | Implemented |
| Date, amount and risk filtering    | Implemented |
| Plotly analytics dashboard         | Implemented |
| Preprocessing test suite           | Implemented |
| Public cloud deployment            | In progress |

---

## Future Enhancements

Potential directions for further development include:

- Larger and more diverse financial transaction datasets.
- Additional graph-based suspicious-pattern detection.
- Improved anomaly detection and feature engineering.
- More advanced network investigation capabilities.
- Expanded automated testing.
- Performance optimization for larger transaction networks.
- Enhanced investigation reports and export functionality.
- Production-oriented deployment and security improvements.

---

## Important Disclaimer

TraceGraph is an experimental financial transaction analysis prototype.

Its detection algorithms identify potentially suspicious patterns and unusual behaviour to support further investigation.

**Detection results are not proof of fraud, money laundering or other criminal activity.**

The application should not be used as an autonomous financial decision-making system or as a substitute for professional investigation.

Use synthetic or appropriately anonymized data for demonstrations. Do not upload confidential banking information or personally identifiable financial records to the publicly deployed prototype.

---

_TraceGraph — Turning financial transaction networks into actionable investigative insights._
