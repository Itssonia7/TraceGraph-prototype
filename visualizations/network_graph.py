from pyvis.network import Network


def build_network_html(
    graph,
    risk_results=None,
    selected_account=None,
    show_amounts=False,
    max_nodes=250,
    max_edges=500,
    highlight_transaction_ids=None,
    highlighted_accounts=None
):
    """
    Generate an interactive directed financial transaction network.

    Nodes represent financial accounts.
    Edges represent individual money transfers.

    Node colors:
        HIGH       - Red
        MEDIUM     - Orange
        LOW        - Blue-gray
        Highlighted path - Purple
        Selected account - Yellow

    Highlighted transactions:
        Cyan connections indicate selected suspicious paths.
    """

    if graph is None:
        raise ValueError("A transaction graph is required.")

    if max_nodes <= 0 or max_edges <= 0:
        raise ValueError("Network limits must be positive.")

    if graph.number_of_nodes() == 0:
        return """
        <html>
        <body style="background:#0E1117;color:white;
                     text-align:center;padding:40px;">
            <h3>No transaction network available</h3>
        </body>
        </html>
        """

    if graph.number_of_nodes() > max_nodes:
        raise ValueError(
            f"Network exceeds the {max_nodes}-account visualization limit."
        )

    if graph.number_of_edges() > max_edges:
        raise ValueError(
            f"Network exceeds the {max_edges}-transaction visualization limit."
        )

    # Prepare highlighted transaction IDs and accounts.
    highlight_transaction_ids = {
        str(transaction_id)
        for transaction_id in (highlight_transaction_ids or [])
    }

    highlighted_accounts = {
        str(account)
        for account in (highlighted_accounts or [])
    }

    # Prepare account risk information.
    risk_map = {}

    if risk_results is not None and not risk_results.empty:

        required = [
            "account_id",
            "risk_score",
            "risk_level"
        ]

        missing = [
            col for col in required
            if col not in risk_results.columns
        ]

        if missing:
            raise ValueError(
                f"Missing risk columns: {missing}"
            )

        risk_map = (
            risk_results
            .set_index("account_id")
            .to_dict("index")
        )

    # Identify immediate connections of selected account.
    connected_accounts = set()

    if selected_account is not None:

        if selected_account not in graph:
            raise ValueError(
                f"Account {selected_account} does not exist."
            )

        connected_accounts.update(
            graph.predecessors(selected_account)
        )

        connected_accounts.update(
            graph.successors(selected_account)
        )

    # Create interactive network.
    network = Network(
        height="700px",
        width="100%",
        directed=True,
        bgcolor="#0E1117",
        font_color="#E5E7EB",
        cdn_resources="in_line"
    )

    # Add account nodes.
    for account in sorted(graph.nodes()):

        account = str(account)

        risk = risk_map.get(account, {})

        risk_score = float(
            risk.get("risk_score", 0) or 0
        )

        risk_level = str(
            risk.get("risk_level", "LOW")
        )

        incoming_count = graph.in_degree(account)

        outgoing_count = graph.out_degree(account)

        # Base risk colors.
        if risk_level == "HIGH":
            node_color = "#EF4444"

        elif risk_level == "MEDIUM":
            node_color = "#F59E0B"

        else:
            node_color = "#64748B"

        # Highlight selected account and connected accounts.
        if account == selected_account:

            node_color = "#FDE047"

        elif selected_account is not None:

            if account in connected_accounts:
                node_color = "#38BDF8"

            else:
                node_color = "#334155"

        # Highlight accounts belonging to selected path.
        if account in highlighted_accounts:

            if account != selected_account:
                node_color = "#A78BFA"

        node_size = min(
            40,
            16 + (incoming_count + outgoing_count) * 2
            + risk_score * 0.12
        )

        tooltip = (
            f"ACCOUNT: {account} | "
            f"RISK SCORE: {risk_score:.2f}/100 | "
            f"RISK LEVEL: {risk_level} | "
            f"INCOMING: {incoming_count} | "
            f"OUTGOING: {outgoing_count}"
        )

        network.add_node(
            account,
            label=account,
            title=tooltip,
            size=node_size,
            color=node_color,
            borderWidth=2,
            font={
                "color": "#F8FAFC",
                "size": 16
            }
        )

    # Add directed transaction edges.
    all_edges = list(
        graph.edges(keys=True, data=True)
    )

    max_amount = max(
        (
            float(data.get("amount", 0))
            for _, _, _, data in all_edges
        ),
        default=1
    )

    highlighted_edge_count = 0

    for sender, receiver, transaction_id, data in all_edges:

        sender = str(sender)
        receiver = str(receiver)

        transaction_id = str(
            data.get("transaction_id", transaction_id)
        )

        amount = float(
            data.get("amount", 0)
        )

        timestamp = data.get(
            "timestamp",
            "Unknown"
        )

        if hasattr(timestamp, "strftime"):

            timestamp = timestamp.strftime(
                "%Y-%m-%d %H:%M:%S"
            )

        # Transaction tooltip.
        tooltip = (
            f"TRANSACTION: {transaction_id} | "
            f"FROM: {sender} | "
            f"TO: {receiver} | "
            f"AMOUNT: ₹{amount:,.2f} | "
            f"TIME: {timestamp}"
        )

        edge_width = (
            1 + (amount / max_amount) * 3
            if max_amount > 0
            else 1
        )

        # Default edge color.
        edge_color = "#64748B"

        # Highlight selected suspicious transactions.
        if transaction_id in highlight_transaction_ids:

            edge_color = "#22D3EE"
            edge_width += 3
            highlighted_edge_count += 1

        # Highlight connections of selected account.
        elif (
            selected_account is not None
            and (
                sender == selected_account
                or receiver == selected_account
            )
        ):

            edge_color = "#FDE047"

        edge_label = (
            f"₹{amount:,.0f}"
            if show_amounts
            else ""
        )

        network.add_edge(
            sender,
            receiver,
            title=tooltip,
            label=edge_label,
            arrows="to",
            width=edge_width,
            color={
                "color": edge_color,
                "highlight": "#FDE047",
                "hover": "#38BDF8"
            }
        )

    # Physics and interaction settings.
    network.set_options(
        """
        {
            "nodes": {
                "shape": "dot",
                "borderWidth": 2,
                "font": {
                    "size": 16
                }
            },
            "edges": {
                "smooth": {
                    "type": "dynamic"
                },
                "arrows": {
                    "to": {
                        "enabled": true,
                        "scaleFactor": 0.7
                    }
                },
                "font": {
                    "size": 10,
                    "align": "middle"
                }
            },
            "physics": {
                "enabled": true,
                "solver": "barnesHut",
                "barnesHut": {
                    "gravitationalConstant": -5000,
                    "centralGravity": 0.3,
                    "springLength": 160,
                    "springConstant": 0.04,
                    "damping": 0.09
                },
                "stabilization": {
                    "enabled": true,
                    "iterations": 150
                }
            },
            "interaction": {
                "hover": true,
                "navigationButtons": true,
                "keyboard": true
            }
        }
        """
    )

    # Generate self-contained HTML.
    html_document = network.generate_html()

    # Apply dark background.
    dark_background_css = """
    <style>
        html, body {
            margin: 0 !important;
            padding: 0 !important;
            background-color: #0E1117 !important;
            overflow: hidden !important;
        }

        #mynetwork {
            background-color: #0E1117 !important;
            border: none !important;
        }
    </style>
    """

    html_document = html_document.replace(
        "</head>",
        dark_background_css + "</head>"
    )

    return html_document