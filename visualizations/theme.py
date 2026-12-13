import streamlit as st


# --------------------------------------------------
# TRACEGRAPH DESIGN SYSTEM
# --------------------------------------------------

COLORS = {
    "background": "#0B1120",
    "surface": "#111827",
    "surface_light": "#1E293B",
    "border": "#263449",
    "primary": "#38BDF8",
    "secondary": "#818CF8",
    "text": "#F1F5F9",
    "muted": "#94A3B8",
    "high": "#EF4444",
    "medium": "#F59E0B",
    "low": "#3B82F6",
    "success": "#10B981"
}


# --------------------------------------------------
# GLOBAL APPLICATION THEME
# --------------------------------------------------

def apply_tracegraph_theme():

    """
    Apply consistent styling across the TraceGraph
    Streamlit application.
    """

    st.markdown(
        f"""
        <style>

        /* ==========================================
           GLOBAL DESIGN
        ========================================== */

        :root {{

            --tg-background: {COLORS["background"]};
            --tg-surface: {COLORS["surface"]};
            --tg-surface-light: {COLORS["surface_light"]};
            --tg-border: {COLORS["border"]};
            --tg-primary: {COLORS["primary"]};
            --tg-secondary: {COLORS["secondary"]};
            --tg-text: {COLORS["text"]};
            --tg-muted: {COLORS["muted"]};

        }}

        .stApp {{

            background:
                radial-gradient(
                    ellipse at top right,
                    #172554 0%,
                    transparent 40%
                ),
                var(--tg-background);

            color: var(--tg-text);

        }}

        html, body, [class*="css"] {{

            font-family:
                Inter,
                -apple-system,
                BlinkMacSystemFont,
                "Segoe UI",
                sans-serif;

        }}


        /* ==========================================
           MAIN CONTENT
        ========================================== */

        .main .block-container {{

            max-width: 1550px;

            padding-top: 2rem;
            padding-bottom: 3rem;
            padding-left: 3rem;
            padding-right: 3rem;

        }}

        h1, h2, h3, h4 {{

            color: var(--tg-text) !important;

            font-weight: 650 !important;

            letter-spacing: -0.4px;

        }}

        p, label {{

            color: var(--tg-text);

        }}


        /* ==========================================
           SIDEBAR
        ========================================== */

        section[data-testid="stSidebar"] {{

            background: #0F172A;

            border-right: 1px solid var(--tg-border);

        }}

        section[data-testid="stSidebar"] h1 {{

            font-size: 1.4rem;

            font-weight: 750;

            color: var(--tg-primary) !important;

        }}

        section[data-testid="stSidebar"] p {{

            color: var(--tg-muted);

        }}


        /* ==========================================
           METRIC CARDS
        ========================================== */

        [data-testid="stMetric"] {{

            background: linear-gradient(
                145deg,
                #172235,
                #111827
            );

            border: 1px solid var(--tg-border);

            border-radius: 14px;

            padding: 20px 22px;

            transition:
                border-color 0.2s ease,
                transform 0.2s ease;

        }}

        [data-testid="stMetric"]:hover {{

            border-color: var(--tg-primary);

            transform: translateY(-2px);

        }}

        [data-testid="stMetricLabel"] {{

            color: var(--tg-muted) !important;

            font-size: 0.85rem !important;

        }}

        [data-testid="stMetricValue"] {{

            color: var(--tg-text) !important;

            font-weight: 700 !important;

        }}


        /* ==========================================
           BUTTONS
        ========================================== */

        .stButton > button {{

            background: linear-gradient(
                135deg,
                #0284C7,
                #4F46E5
            );

            color: white;

            border: none;

            border-radius: 9px;

            padding: 0.55rem 1.2rem;

            font-weight: 600;

            transition: all 0.2s ease;

        }}

        .stButton > button:hover {{

            border: none;

            transform: translateY(-2px);

            box-shadow:
                0 5px 18px rgba(56, 189, 248, 0.2);

        }}


        /* ==========================================
           INPUT FIELDS
        ========================================== */

        [data-baseweb="select"] > div,
        [data-baseweb="input"] > div,
        [data-baseweb="textarea"] > div {{

            background-color: var(--tg-surface);

            border-color: var(--tg-border);

            border-radius: 9px;

        }}

        [data-baseweb="select"]:focus-within,
        [data-baseweb="input"]:focus-within {{

            border-color: var(--tg-primary);

        }}


        /* ==========================================
           FILE UPLOADER
        ========================================== */

        [data-testid="stFileUploader"] {{

            background: var(--tg-surface);

            border: 1px dashed #475569;

            border-radius: 13px;

            padding: 12px;

        }}


        /* ==========================================
           DATA TABLES
        ========================================== */

        [data-testid="stDataFrame"] {{

            border: 1px solid var(--tg-border);

            border-radius: 12px;

            overflow: hidden;

        }}


        /* ==========================================
           TABS
        ========================================== */

        button[data-baseweb="tab"] {{

            font-weight: 600;

            color: var(--tg-muted);

        }}

        button[data-baseweb="tab"][aria-selected="true"] {{

            color: var(--tg-primary);

        }}


        /* ==========================================
           ALERTS
        ========================================== */

        [data-testid="stAlert"] {{

            border-radius: 11px;

            border: 1px solid var(--tg-border);

        }}


        /* ==========================================
           DIVIDERS
        ========================================== */

        hr {{

            border-color: var(--tg-border);

            opacity: 0.8;

        }}


        /* ==========================================
           PLOTLY CONTAINERS
        ========================================== */

        [data-testid="stPlotlyChart"] {{

            background: var(--tg-surface);

            border: 1px solid var(--tg-border);

            border-radius: 14px;

            padding: 8px;

        }}


        /* ==========================================
           SCROLLBAR
        ========================================== */

        ::-webkit-scrollbar {{

            width: 8px;
            height: 8px;

        }}

        ::-webkit-scrollbar-track {{

            background: var(--tg-background);

        }}

        ::-webkit-scrollbar-thumb {{

            background: #334155;

            border-radius: 10px;

        }}

        ::-webkit-scrollbar-thumb:hover {{

            background: #475569;

        }}


        /* ==========================================
           APPLICATION HEADER
        ========================================== */

        .tracegraph-brand {{

            font-size: 2.5rem;

            font-weight: 800;

            letter-spacing: -1.2px;

            background: linear-gradient(
                90deg,
                #38BDF8,
                #818CF8
            );

            -webkit-background-clip: text;

            -webkit-text-fill-color: transparent;

            margin-bottom: 0;

        }}

        .tracegraph-subtitle {{

            color: var(--tg-muted);

            font-size: 0.95rem;

            margin-top: 4px;

            margin-bottom: 25px;

        }}


        /* ==========================================
           SECTION LABELS
        ========================================== */

        .section-label {{

            color: var(--tg-primary);

            font-size: 0.75rem;

            font-weight: 750;

            letter-spacing: 1.5px;

            text-transform: uppercase;

            margin-bottom: 12px;

        }}


        /* ==========================================
           RESPONSIVE LAYOUT
        ========================================== */

        @media (max-width: 768px) {{

            .main .block-container {{

                padding-left: 1rem;
                padding-right: 1rem;

            }}

            .tracegraph-brand {{

                font-size: 2rem;

            }}

        }}

        </style>
        """,
        unsafe_allow_html=True
    )