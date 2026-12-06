import streamlit as st


def apply_custom_styles():
    """App ke liye custom CSS, center alignment, colors aur smooth animations apply karta hai."""
    st.markdown(
        """
        <style>
        @keyframes fadeSlideIn {
            0% { opacity: 0; transform: translateY(10px); }
            100% { opacity: 1; transform: translateY(0); }
        }
        .block-container {
            animation: fadeSlideIn 0.45s ease-out;
            padding-top: 2rem;
            padding-bottom: 3rem;
        }
        .welcome-banner {
            background: linear-gradient(135deg, #4f46e5 0%, #06b6d4 55%, #10b981 100%);
            color: #ffffff;
            padding: 1.6rem 1.5rem;
            border-radius: 18px;
            text-align: center;
            box-shadow: 0 10px 25px rgba(79, 70, 229, 0.22);
            margin-bottom: 1.4rem;
            animation: fadeSlideIn 0.5s ease-out;
        }
        .welcome-banner.login-hero h1 {
            margin: 0;
            font-size: 2.5rem;
            font-weight: 900;
            letter-spacing: 1px;
            line-height: 1.2;
            color: #ffffff;
        }
        .welcome-banner.page-hero h1 {
            margin: 0;
            font-size: 1.8rem;
            font-weight: 800;
            letter-spacing: 0.4px;
            line-height: 1.25;
            color: #ffffff;
        }
        .welcome-banner p {
            margin: 0.55rem 0 0 0;
            font-size: 0.98rem;
            opacity: 0.96;
            color: #f8fafc;
        }
        h1, h2, h3, .stCaption {
            text-align: center;
        }
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0f172a 0%, #1e293b 100%);
        }
        [data-testid="stSidebar"] h1,
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3,
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] .stMarkdown p {
            color: #f8fafc !important;
        }
        [data-testid="stSidebar"] input,
        [data-testid="stSidebar"] [data-baseweb="select"] > div {
            background-color: #ffffff !important;
            color: #0f172a !important;
            border-radius: 10px !important;
        }
        [data-testid="stSidebar"] [data-baseweb="select"] span {
            color: #0f172a !important;
        }
        [data-testid="stSidebar"] .stButton > button {
            width: 100%;
            border-radius: 12px;
            border: 1px solid rgba(255, 255, 255, 0.16);
            background: rgba(255, 255, 255, 0.08);
            color: #ffffff !important;
            font-weight: 600;
            padding: 0.58rem 0.9rem;
            margin-bottom: 0.35rem;
            transition: transform 0.2s ease, background 0.25s ease, box-shadow 0.25s ease;
        }
        [data-testid="stSidebar"] .stButton > button:hover {
            transform: translateX(5px);
            background: linear-gradient(90deg, #6366f1 0%, #06b6d4 100%);
            border-color: transparent;
            box-shadow: 0 6px 16px rgba(6, 182, 212, 0.3);
        }
        .stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {
            background: linear-gradient(90deg, #4f46e5 0%, #0ea5e9 100%);
            color: #ffffff;
            border: none;
            border-radius: 12px;
            font-weight: 600;
            padding: 0.6rem 1.2rem;
            transition: transform 0.2s ease, box-shadow 0.25s ease;
        }
        .stButton > button[kind="primary"]:hover, .stFormSubmitButton > button[kind="primary"]:hover {
            transform: translateY(-2px) scale(1.01);
            box-shadow: 0 8px 20px rgba(14, 165, 233, 0.35);
        }
        [data-testid="stMetric"] {
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 14px;
            padding: 0.8rem;
            text-align: center;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_top_banner(title_text: str, subtitle_text: str | None = None, is_login: bool = False):
    """Top gradient banner render karta hai."""
    hero_class = "login-hero" if is_login else "page-hero"
    subtitle_html = f"<p>{subtitle_text}</p>" if subtitle_text else ""
    st.markdown(
        f"""
        <div class="welcome-banner {hero_class}">
            <h1>{title_text}</h1>
            {subtitle_html}
        </div>
        """,
        unsafe_allow_html=True,
    )