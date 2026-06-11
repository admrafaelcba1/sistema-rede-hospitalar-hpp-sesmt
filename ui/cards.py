import streamlit as st

def metric_card(label, value, note=""):
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
            <div class="metric-note">{note}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

def alert(text, level="warning"):
    klass = "alert-box" if level != "ok" else "ok-box"
    st.markdown(f"<div class='{klass}'>{text}</div>", unsafe_allow_html=True)

def badge(text, tone="blue"):
    klass = {
        "red": "badge badge-red",
        "yellow": "badge badge-yellow",
        "green": "badge badge-green",
    }.get(tone, "badge")
    return f"<span class='{klass}'>{text}</span>"
