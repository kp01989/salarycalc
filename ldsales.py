import gc
import os
import tempfile
import io
import hmac
import html
import json
import re
import csv
import base64
import requests
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

@st.cache_resource
def _build_page_icon():
    """Generate a sleek executive Sales Analytics favicon (rising gradient bars + glowing growth arrow)."""
    try:
        from PIL import Image, ImageDraw, ImageFilter
        s = 192
        yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
        nx, ny = xx / s, yy / s

        r = np.full((s, s), 8.0, dtype=np.float32)
        g = np.full((s, s), 14.0, dtype=np.float32)
        b = np.full((s, s), 27.0, dtype=np.float32)

        d_em = np.sqrt((nx - 0.84) ** 2 + (ny - 0.16) ** 2)
        glow_em = np.clip(1.0 - d_em / 0.85, 0.0, 1.0) ** 2.1
        r += glow_em * 10.0
        g += glow_em * 124.0
        b += glow_em * 82.0

        d_bl = np.sqrt((nx - 0.16) ** 2 + (ny - 0.86) ** 2)
        glow_bl = np.clip(1.0 - d_bl / 0.88, 0.0, 1.0) ** 2.0
        r += glow_bl * 16.0
        g += glow_bl * 56.0
        b += glow_bl * 145.0

        sheen = np.clip(1.0 - ny / 0.38, 0.0, 1.0) ** 2.3 * 16.0
        r = np.clip(r + sheen, 0, 255).astype(np.uint8)
        g = np.clip(g + sheen, 0, 255).astype(np.uint8)
        b = np.clip(b + sheen, 0, 255).astype(np.uint8)
        a = np.full((s, s), 255, dtype=np.uint8)
        bg = Image.fromarray(np.dstack([r, g, b, a]), mode="RGBA")

        img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        pad = max(2, int(round(s * 0.03)))
        rad = int(round(s * 0.23))
        mask = Image.new("L", (s, s), 0)
        ImageDraw.Draw(mask).rounded_rectangle([pad, pad, s - pad - 1, s - pad - 1], radius=rad, fill=255)
        img.paste(bg, (0, 0), mask)

        grid_layer = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        gd = ImageDraw.Draw(grid_layer)
        for frac in (0.34, 0.57, 0.80):
            y_ln = int(round(s * frac))
            gd.line([(int(s * 0.14), y_ln), (int(s * 0.86), y_ln)], fill=(255, 255, 255, 16), width=max(1, s // 128))
        img = Image.alpha_composite(img, grid_layer)

        base_y = int(s * 0.82)
        bw = int(s * 0.145)
        br = max(3, int(s * 0.036))
        bar_specs = [
            (int(s * 0.18), int(s * 0.64), (56, 189, 248), (2, 132, 199)),
            (int(s * 0.425), int(s * 0.52), (96, 165, 250), (37, 99, 235)),
            (int(s * 0.67), int(s * 0.39), (74, 222, 128), (21, 128, 61)),
        ]
        for bx, by_top, c_top, c_bot in bar_specs:
            bh = max(1, base_y - by_top)
            grad_y = np.linspace(0.0, 1.0, bh, dtype=np.float32)[:, None]
            bar_r = np.broadcast_to((c_top[0] + (c_bot[0] - c_top[0]) * grad_y).astype(np.uint8), (bh, bw))
            bar_g = np.broadcast_to((c_top[1] + (c_bot[1] - c_top[1]) * grad_y).astype(np.uint8), (bh, bw))
            bar_b = np.broadcast_to((c_top[2] + (c_bot[2] - c_top[2]) * grad_y).astype(np.uint8), (bh, bw))
            bar_a = np.full((bh, bw), 248, dtype=np.uint8)
            bar_img = Image.fromarray(np.dstack([bar_r, bar_g, bar_b, bar_a]), mode="RGBA")

            b_mask = Image.new("L", (bw, bh), 0)
            ImageDraw.Draw(b_mask).rounded_rectangle([0, 0, bw - 1, bh - 1], radius=br, fill=255)
            bar_layer = Image.new("RGBA", (s, s), (0, 0, 0, 0))
            bar_layer.paste(bar_img, (bx, by_top), b_mask)
            img = Image.alpha_composite(img, bar_layer)

        p1 = (int(s * 0.19), int(s * 0.50))
        p2 = (int(s * 0.41), int(s * 0.35))
        p3 = (int(s * 0.56), int(s * 0.41))
        p4 = (int(s * 0.79), int(s * 0.20))

        glow_line = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        ImageDraw.Draw(glow_line).line([p1, p2, p3, p4], fill=(74, 222, 128, 130), width=max(5, int(s * 0.068)), joint="curve")
        glow_line = glow_line.filter(ImageFilter.GaussianBlur(radius=max(2, s // 42)))
        img = Image.alpha_composite(img, glow_line)

        line_layer = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        ld = ImageDraw.Draw(line_layer)
        lw = max(4, int(s * 0.042))
        ld.line([p1, p2, p3, p4], fill=(248, 250, 252, 255), width=lw, joint="curve")
        cr = lw // 2
        for pt in (p1, p2, p3):
            ld.ellipse([pt[0] - cr, pt[1] - cr, pt[0] + cr, pt[1] + cr], fill=(248, 250, 252, 255))

        vx, vy = float(p4[0] - p3[0]), float(p4[1] - p3[1])
        vlen = max((vx * vx + vy * vy) ** 0.5, 1.0)
        ux, uy = vx / vlen, vy / vlen
        px_p, py_p = -uy, ux
        tip_len, wing_w = s * 0.13, s * 0.075
        tip = (p4[0] + ux * (s * 0.035), p4[1] + uy * (s * 0.035))
        base_c = (tip[0] - ux * tip_len, tip[1] - uy * tip_len)
        w1 = (base_c[0] + px_p * wing_w, base_c[1] + py_p * wing_w)
        w2 = (base_c[0] - px_p * wing_w, base_c[1] - py_p * wing_w)
        ld.polygon([tip, w1, w2], fill=(74, 222, 128, 255))

        nr = max(3, int(s * 0.032))
        ld.ellipse([p1[0] - nr, p1[1] - nr, p1[0] + nr, p1[1] + nr], fill=(56, 189, 248, 255), outline=(255, 255, 255, 255), width=max(2, s // 90))
        ld.ellipse([p2[0] - nr, p2[1] - nr, p2[0] + nr, p2[1] + nr], fill=(37, 99, 235, 255), outline=(255, 255, 255, 255), width=max(2, s // 90))

        bpad = pad + max(1, s // 128)
        ld.rounded_rectangle([bpad, bpad, s - bpad - 1, s - bpad - 1], radius=max(4, rad - 2), outline=(255, 255, 255, 62), width=max(2, s // 85))

        img = Image.alpha_composite(img, line_layer)
        return img.resize((64, 64), Image.Resampling.LANCZOS)
    except Exception:
        return ":material/analytics:"


st.set_page_config(page_title="Sales Analytics & Reports", page_icon=_build_page_icon(), layout="wide", initial_sidebar_state="expanded")

_fragment = getattr(st, "fragment", lambda fn: fn)


def _rerun_fragment():
    try:
        st.rerun(scope="fragment")
    except TypeError:
        st.rerun()

# --- Light & Dark Theme Adaptive Styling ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Didact+Gothic&family=Questrial&display=swap');
    :root {
        --cg-font: "Century Gothic", "CenturyGothic", "AppleGothic", "Didact Gothic", "Questrial", sans-serif;
    }
    html, body, .stApp,
    .stApp p, .stApp span, .stApp div, .stApp label,
    .stApp input, .stApp textarea, .stApp select, .stApp button,
    .stApp li, .stApp td, .stApp th, .stApp a,
    .stApp h1, .stApp h2, .stApp h3, .stApp h4,
    section[data-testid="stSidebar"] * {
        font-family: var(--cg-font) !important;
    }
    /* Preserve Streamlit Material icon fonts so sidebar & expander icons render properly */
    [data-testid="stIconMaterial"],
    .material-symbols-rounded,
    .material-symbols-outlined,
    .material-icons,
    span[translate="no"] {
        font-family: "Material Symbols Rounded", "Material Icons" !important;
    }
    .stTabs [data-baseweb="tab"] [data-testid="stIconMaterial"],
    div[data-testid="stButton"] [data-testid="stIconMaterial"],
    div[data-testid="stDownloadButton"] [data-testid="stIconMaterial"],
    div[data-testid="stFormSubmitButton"] [data-testid="stIconMaterial"],
    div[data-testid="stCheckbox"] [data-testid="stIconMaterial"] {
        font-size: 1.2em !important;
        line-height: 1 !important;
    }
    .stTabs [data-baseweb="tab"] [data-testid="stIconMaterial"] {
        font-size: 1.26em !important;
    }
    html, body, .stApp,
    section[data-testid="stSidebar"],
    .stApp p, .stApp label, .stApp input, .stApp textarea,
    .stApp button, .stApp li,
    div[data-testid="stWidgetLabel"] p,
    div[data-baseweb="select"] *,
    div[data-baseweb="input"] input,
    div[data-testid="stMarkdownContainer"] p,
    div[data-testid="stAlert"] p {
        font-size: 10pt !important;
    }
    #MainMenu,
    footer {
        display: none !important;
        visibility: hidden !important;
    }
    .block-container,
    div[data-testid="stMainBlockContainer"] {
        max-width: 100% !important;
        padding-top: 2.25rem !important;
        padding-left: 2rem !important;
        padding-right: 2rem !important;
    }
    .header-wrap {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        gap: 7px;
        margin: 0 0 1.05rem 0;
        padding: 2px 0;
        width: 100%;
    }
    .header-title-row {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 13px;
    }
    .app-logo {
        flex-shrink: 0;
        filter: drop-shadow(0 3px 8px rgba(22, 163, 74, 0.28));
    }
    .main-title {
        font-size: clamp(1.55rem, 2.1vw, 2.0rem) !important;
        font-weight: 800;
        letter-spacing: -0.02em;
        color: var(--text-color);
        line-height: 1.15;
    }
    .title-period-badge {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        gap: 7px;
        padding: 4px 14px;
        border-radius: 999px;
        background: rgba(22, 163, 74, 0.13);
        border: 1px solid rgba(34, 197, 94, 0.40);
        color: var(--text-color);
        font-size: 9.5pt !important;
        font-weight: 700;
        letter-spacing: 0.02em;
        white-space: nowrap;
        line-height: 1.25;
        box-shadow: 0 1px 4px rgba(0, 0, 0, 0.10);
    }
    .title-period-badge svg {
        width: 14px;
        height: 14px;
        flex-shrink: 0;
    }
    h1, h2, h3, h4,
    div[data-testid="stHeadingWithActionElements"],
    div[data-testid="stHeadingWithActionElements"] h1,
    div[data-testid="stHeadingWithActionElements"] h2,
    div[data-testid="stHeadingWithActionElements"] h3 {
        text-align: center !important;
        justify-content: center !important;
        width: 100%;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 10px;
        justify-content: center;
        background-color: var(--secondary-background-color);
        border: 1px solid rgba(128, 128, 128, 0.24);
        border-radius: 14px;
        padding: 6px 10px;
        width: fit-content;
        margin: 0 auto 1rem auto;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
    }
    .stTabs [data-baseweb="tab"] {
        justify-content: center;
        align-items: center;
        padding: 8px 18px !important;
        border-radius: 9px 9px 0 0 !important;
        font-size: 10pt !important;
        font-weight: 600 !important;
        transition: all 0.2s ease;
    }
    .stTabs [data-baseweb="tab"]:hover {
        background-color: rgba(22, 163, 74, 0.08) !important;
        color: #16a34a !important;
    }
    .stTabs [data-baseweb="tab-highlight"] {
        background-color: #16a34a !important;
    }
    .stTabs [aria-selected="true"] {
        background-color: rgba(22, 163, 74, 0.12) !important;
        border-bottom: 3px solid #16a34a !important;
        color: #16a34a !important;
        font-weight: 700 !important;
    }
    .kpi-grid-wrap {
        width: 100%;
        container-type: inline-size;
    }
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(8, minmax(0, 1fr));
        gap: 8px;
        width: 100%;
        margin: 8px 0 6px 0;
    }
    @container (max-width: 1120px) {
        .kpi-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); }
    }
    @container (max-width: 580px) {
        .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
    @media (max-width: 1180px) {
        .kpi-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); }
    }
    @media (max-width: 600px) {
        .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
    .kpi-card {
        background-color: var(--secondary-background-color);
        border: 1px solid rgba(128, 128, 128, 0.28);
        border-radius: 11px;
        overflow: hidden;
        min-height: 108px;
        min-width: 0;
        display: flex;
        flex-direction: column;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
    }
    .kpi-header {
        background-color: rgba(128, 128, 128, 0.12);
        border-bottom: 1px solid rgba(128, 128, 128, 0.22);
        padding: 8px 6px;
        font-size: clamp(8.8pt, 0.78cqw, 10.6pt) !important;
        font-weight: 700;
        color: var(--text-color);
        opacity: 0.94;
        white-space: nowrap;
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 6px;
        text-align: center;
    }
    .kpi-hdr-ico {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 22px;
        height: 22px;
        border-radius: 6px;
        background: rgba(148, 163, 184, 0.12);
        border: 1px solid rgba(148, 163, 184, 0.22);
        flex-shrink: 0;
    }
    .kpi-hdr-ico svg {
        width: 14px;
        height: 14px;
        display: block;
    }
    .sec-hdr {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 9px;
        margin: 0.25rem 0 0.75rem 0;
        font-size: 13pt !important;
        font-weight: 700 !important;
        color: var(--text-color);
        line-height: 1.25;
    }
    .sec-hdr.banner-box {
        width: 100%;
        box-sizing: border-box;
        margin: 0.35rem 0 0.7rem 0;
        padding: 11px 18px;
        border-radius: 12px;
        background: linear-gradient(90deg, rgba(22, 163, 74, 0.18) 0%, rgba(128, 128, 128, 0.14) 50%, rgba(59, 130, 246, 0.18) 100%);
        border: 1px solid rgba(148, 163, 184, 0.32);
        border-bottom: 2.5px solid #16a34a;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.12);
    }
    .sec-hdr.left {
        justify-content: flex-start;
    }
    /* Hide sidebar scrollbar & tighten vertical rhythm so all filters fit cleanly */
    section[data-testid="stSidebar"],
    section[data-testid="stSidebar"] > div,
    section[data-testid="stSidebar"] [data-testid="stSidebarContent"],
    section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
        scrollbar-width: none !important;
        -ms-overflow-style: none !important;
    }
    section[data-testid="stSidebar"]::-webkit-scrollbar,
    section[data-testid="stSidebar"] > div::-webkit-scrollbar,
    section[data-testid="stSidebar"] [data-testid="stSidebarContent"]::-webkit-scrollbar,
    section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"]::-webkit-scrollbar {
        display: none !important;
        width: 0 !important;
        height: 0 !important;
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
        padding-top: 1.1rem !important;
        padding-bottom: 1.15rem !important;
    }
    section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
        gap: 0.85rem !important;
    }
    section[data-testid="stSidebar"] hr {
        margin: 0.85rem 0 !important;
    }
    .sb-sec-hdr {
        display: flex;
        align-items: center;
        justify-content: flex-start;
        gap: 8px;
        margin: 0.1rem 0 0.35rem 0;
        font-size: 11.5pt !important;
        font-weight: 700 !important;
        color: var(--text-color);
        line-height: 1.25;
    }
    .sec-hdr-ico {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 28px;
        height: 28px;
        border-radius: 8px;
        background: rgba(148, 163, 184, 0.12);
        border: 1px solid rgba(148, 163, 184, 0.24);
        flex-shrink: 0;
    }
    .sec-hdr-ico svg {
        width: 16px;
        height: 16px;
        display: block;
    }
    .slicer-banner {
        display: inline-flex;
        align-items: center;
        flex-wrap: wrap;
        gap: 7px;
        padding: 5px 12px;
        margin: 0 0 8px 0;
        border-radius: 8px;
        background: rgba(22, 163, 74, 0.10);
        border: 1px solid rgba(34, 197, 94, 0.28);
        font-size: 9.5pt !important;
        font-weight: 600;
        color: var(--text-color);
    }
    .slicer-banner svg {
        width: 14px;
        height: 14px;
        flex-shrink: 0;
    }
    .kpi-body {
        flex: 1;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        padding: 9px 5px;
        gap: 4px;
    }
    .kpi-value-wrap {
        display: flex;
        flex-wrap: wrap;
        align-items: baseline;
        justify-content: center;
        column-gap: 4px;
        row-gap: 2px;
        text-align: center;
    }
    .kpi-value {
        font-size: clamp(9.6pt, 1.02cqw, 14pt) !important;
        font-weight: 700;
        color: var(--text-color);
        white-space: nowrap;
        line-height: 1.2;
        text-align: center;
    }
    .kpi-delta-pos {
        color: #16a34a;
        font-size: clamp(7.2pt, 0.58cqw, 8.4pt) !important;
        font-weight: 700;
        white-space: nowrap;
    }
    .kpi-delta-neg {
        color: #dc2626;
        font-size: clamp(7.2pt, 0.58cqw, 8.4pt) !important;
        font-weight: 700;
        white-space: nowrap;
    }
    .kpi-val-pos {
        color: #16a34a !important;
    }
    .kpi-val-neg {
        color: #dc2626 !important;
    }
    .kpi-sub {
        font-size: clamp(7.2pt, 0.58cqw, 8.2pt) !important;
        font-weight: 600;
        color: var(--text-color);
        opacity: 0.66;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        max-width: 100%;
        text-align: center;
        line-height: 1.2;
    }
    .kpi-sub-pos {
        color: #16a34a !important;
        opacity: 1 !important;
        font-weight: 700 !important;
    }
    .kpi-sub-neg {
        color: #dc2626 !important;
        opacity: 1 !important;
        font-weight: 700 !important;
    }
    @container (max-width: 1120px) {
        .kpi-value { font-size: clamp(11pt, 1.7cqw, 13.5pt) !important; }
        .kpi-header { font-size: clamp(9.4pt, 1.25cqw, 10.6pt) !important; }
    }
    iframe[srcdoc][height="0"] {
        display: none !important;
    }
    div.element-container:has(.trend-radio-anchor),
    div[data-testid="stElementContainer"]:has(.trend-radio-anchor) {
        display: none !important;
        margin: 0 !important;
        padding: 0 !important;
    }
    .st-key-dash_trend_metric,
    .st-key-dash_chart_metric,
    div.element-container:has(div[role="radiogroup"][aria-label="Trend Metric:"]),
    div[data-testid="stElementContainer"]:has(div[role="radiogroup"][aria-label="Trend Metric:"]),
    div.element-container:has(div[role="radiogroup"][aria-label="View Breakdown Charts By:"]),
    div[data-testid="stElementContainer"]:has(div[role="radiogroup"][aria-label="View Breakdown Charts By:"]),
    div.element-container:has(.trend-radio-anchor) + div.element-container,
    div[data-testid="stElementContainer"]:has(.trend-radio-anchor) + div[data-testid="stElementContainer"] {
        width: 100% !important;
        max-width: 100% !important;
        display: flex !important;
        justify-content: flex-end !important;
        align-self: flex-end !important;
        margin-left: auto !important;
    }
    .st-key-dash_trend_metric div[data-testid="stRadio"],
    .st-key-dash_chart_metric div[data-testid="stRadio"],
    div[data-testid="stRadio"]:has(div[role="radiogroup"][aria-label="Trend Metric:"]),
    div[data-testid="stRadio"]:has(div[role="radiogroup"][aria-label="View Breakdown Charts By:"]),
    div.element-container:has(.trend-radio-anchor) + div.element-container div[data-testid="stRadio"],
    div[data-testid="stElementContainer"]:has(.trend-radio-anchor) + div[data-testid="stElementContainer"] div[data-testid="stRadio"] {
        display: inline-flex !important;
        flex-direction: row !important;
        align-items: center !important;
        justify-content: flex-end !important;
        gap: 12px !important;
        flex-wrap: nowrap !important;
        width: fit-content !important;
        margin-left: auto !important;
    }
    .st-key-dash_trend_metric div[data-testid="stRadio"] > label[data-testid="stWidgetLabel"],
    .st-key-dash_chart_metric div[data-testid="stRadio"] > label[data-testid="stWidgetLabel"],
    div[data-testid="stRadio"]:has(div[role="radiogroup"][aria-label="Trend Metric:"]) > label[data-testid="stWidgetLabel"],
    div[data-testid="stRadio"]:has(div[role="radiogroup"][aria-label="View Breakdown Charts By:"]) > label[data-testid="stWidgetLabel"],
    div.element-container:has(.trend-radio-anchor) + div.element-container div[data-testid="stRadio"] > label[data-testid="stWidgetLabel"],
    div[data-testid="stElementContainer"]:has(.trend-radio-anchor) + div[data-testid="stElementContainer"] div[data-testid="stRadio"] > label[data-testid="stWidgetLabel"] {
        margin-bottom: 0 !important;
        padding-bottom: 0 !important;
        min-height: auto !important;
        width: auto !important;
        white-space: nowrap !important;
        flex-shrink: 0 !important;
        display: inline-flex !important;
        align-items: center !important;
    }
    .st-key-dash_trend_metric div[data-testid="stRadio"] > label[data-testid="stWidgetLabel"] p,
    .st-key-dash_chart_metric div[data-testid="stRadio"] > label[data-testid="stWidgetLabel"] p,
    div[data-testid="stRadio"]:has(div[role="radiogroup"][aria-label="Trend Metric:"]) > label[data-testid="stWidgetLabel"] p,
    div[data-testid="stRadio"]:has(div[role="radiogroup"][aria-label="View Breakdown Charts By:"]) > label[data-testid="stWidgetLabel"] p,
    div.element-container:has(.trend-radio-anchor) + div.element-container div[data-testid="stRadio"] > label[data-testid="stWidgetLabel"] p,
    div[data-testid="stElementContainer"]:has(.trend-radio-anchor) + div[data-testid="stElementContainer"] div[data-testid="stRadio"] > label[data-testid="stWidgetLabel"] p {
        font-weight: 700 !important;
        font-size: 10pt !important;
        margin: 0 !important;
    }
    .st-key-dash_trend_metric div[role="radiogroup"],
    .st-key-dash_chart_metric div[role="radiogroup"],
    div[role="radiogroup"][aria-label="Trend Metric:"],
    div[role="radiogroup"][aria-label="View Breakdown Charts By:"],
    div.element-container:has(.trend-radio-anchor) + div.element-container div[role="radiogroup"],
    div[data-testid="stElementContainer"]:has(.trend-radio-anchor) + div[data-testid="stElementContainer"] div[role="radiogroup"] {
        flex-wrap: nowrap !important;
        align-items: center !important;
        gap: 12px !important;
        width: auto !important;
    }
    @media (max-width: 640px) {
        .st-key-dash_trend_metric,
        .st-key-dash_chart_metric,
        div[data-testid="stElementContainer"]:has(div[role="radiogroup"][aria-label="Trend Metric:"]),
        div[data-testid="stElementContainer"]:has(div[role="radiogroup"][aria-label="View Breakdown Charts By:"]) {
            justify-content: flex-start !important;
        }
        .st-key-dash_trend_metric div[data-testid="stRadio"],
        .st-key-dash_chart_metric div[data-testid="stRadio"],
        div[data-testid="stElementContainer"]:has(.trend-radio-anchor) + div[data-testid="stElementContainer"] div[data-testid="stRadio"],
        .st-key-dash_trend_metric div[role="radiogroup"],
        .st-key-dash_chart_metric div[role="radiogroup"],
        div[data-testid="stElementContainer"]:has(.trend-radio-anchor) + div[data-testid="stElementContainer"] div[role="radiogroup"] {
            flex-wrap: wrap !important;
            justify-content: flex-start !important;
            margin-left: 0 !important;
        }
    }
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.st-key-tab2_dim_pills),
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.st-key-tab2_dim_radio) {
        background-color: var(--secondary-background-color) !important;
        border: 1px solid rgba(148, 163, 184, 0.28) !important;
        border-radius: 12px !important;
        padding: 10px 14px 12px 14px !important;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.08) !important;
        margin-bottom: 6px !important;
    }
    div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"].st-key-tab2_dim_pills),
    div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"].st-key-tab2_dim_radio) {
        background-color: var(--secondary-background-color) !important;
        border: 1px solid rgba(148, 163, 184, 0.28) !important;
        border-radius: 12px !important;
        padding: 10px 14px 12px 14px !important;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.08) !important;
        margin-bottom: 6px !important;
    }
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.st-key-tab2_dim_pills) div[data-testid="stVerticalBlock"],
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.st-key-tab2_dim_radio) div[data-testid="stVerticalBlock"] {
        background: transparent !important;
        border: none !important;
        border-radius: 0 !important;
        padding: 0 !important;
        box-shadow: none !important;
        margin-bottom: 0 !important;
    }
    .st-key-dash_trend_drill_pills,
    .st-key-dash_trend_drill_radio {
        width: 100% !important;
        box-sizing: border-box !important;
        display: flex !important;
        justify-content: flex-start !important;
        align-items: center !important;
        padding: 10px 14px 2px 14px !important;
        margin: 0 !important;
    }
    .st-key-dash_trend_drill_pills div[data-testid="stButtonGroup"] {
        gap: 6px !important;
    }
    .st-key-dash_trend_drill_pills button {
        padding: 3px 13px !important;
        min-height: 28px !important;
    }
    .st-key-dash_trend_drill_pills + div[data-testid="stElementContainer"] div[data-testid="stPlotlyChart"],
    .st-key-dash_trend_drill_radio + div[data-testid="stElementContainer"] div[data-testid="stPlotlyChart"] {
        padding-top: 2px !important;
    }
    .st-key-tab2_dim_pills label[data-testid="stWidgetLabel"] p,
    .st-key-tab2_dim_radio label[data-testid="stWidgetLabel"] p {
        font-weight: 700 !important;
    }
    .st-key-tab2_dim_pills button,
    div[data-testid="stButtonGroup"] button,
    div[data-testid="stPills"] button {
        padding: 4px 12px !important;
        min-height: 30px !important;
        border-radius: 7px !important;
        border: 1px solid rgba(148, 163, 184, 0.34) !important;
        background-color: rgba(148, 163, 184, 0.11) !important;
        color: var(--text-color) !important;
        font-size: 10pt !important;
        font-weight: 600 !important;
        transition: background-color 0.08s ease, border-color 0.08s ease, color 0.08s ease !important;
    }
    .st-key-tab2_dim_pills button:hover,
    div[data-testid="stButtonGroup"] button:hover,
    div[data-testid="stPills"] button:hover {
        border-color: #16a34a !important;
        background-color: rgba(22, 163, 74, 0.16) !important;
    }
    .st-key-tab2_dim_pills button[kind="pillsActive"],
    .st-key-tab2_dim_pills button[data-testid="stBaseButton-pillsActive"],
    .st-key-tab2_dim_pills button[aria-checked="true"],
    .st-key-tab2_dim_pills button[aria-pressed="true"],
    div[data-testid="stButtonGroup"] button[kind="pillsActive"],
    div[data-testid="stButtonGroup"] button[data-testid="stBaseButton-pillsActive"],
    div[data-testid="stButtonGroup"] button[aria-checked="true"],
    div[data-testid="stButtonGroup"] button[aria-pressed="true"],
    div[data-testid="stPills"] button[kind="pillsActive"],
    div[data-testid="stPills"] button[data-testid="stBaseButton-pillsActive"] {
        background-color: #16a34a !important;
        border-color: #22c55e !important;
        color: #ffffff !important;
        font-weight: 700 !important;
        box-shadow: 0 1px 5px rgba(22, 163, 74, 0.32) !important;
    }
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.chart-card-hdr) {
        background-color: var(--secondary-background-color) !important;
        border: 1px solid rgba(128, 128, 128, 0.28) !important;
        border-radius: 12px !important;
        padding: 0 !important;
        overflow: hidden !important;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.10) !important;
        margin-bottom: 10px !important;
    }
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.chart-card-hdr) > div,
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.chart-card-hdr) > div > div[data-testid="stVerticalBlock"] {
        padding: 0 !important;
        margin: 0 !important;
        gap: 0 !important;
    }
    div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] .chart-card-hdr) {
        background-color: var(--secondary-background-color) !important;
        border: 1px solid rgba(128, 128, 128, 0.28) !important;
        border-radius: 12px !important;
        padding: 0 !important;
        gap: 0 !important;
        overflow: hidden !important;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.10) !important;
        margin-bottom: 10px !important;
    }
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.chart-card-hdr) div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] .chart-card-hdr) {
        background: transparent !important;
        border: none !important;
        border-radius: 0 !important;
        padding: 0 !important;
        gap: 0 !important;
        box-shadow: none !important;
        margin-bottom: 0 !important;
    }
    div.element-container:has(.chart-card-hdr),
    div[data-testid="stElementContainer"]:has(.chart-card-hdr),
    div[data-testid="stMarkdown"]:has(.chart-card-hdr),
    div[data-testid="stMarkdownContainer"]:has(.chart-card-hdr) {
        width: 100% !important;
        margin: 0 !important;
        padding: 0 !important;
    }
    .chart-card-hdr {
        width: 100% !important;
        box-sizing: border-box !important;
        margin: 0 !important;
        background: linear-gradient(90deg, rgba(22, 163, 74, 0.16) 0%, rgba(128, 128, 128, 0.14) 50%, rgba(59, 130, 246, 0.16) 100%);
        border: none !important;
        border-bottom: 2px solid #16a34a !important;
        border-radius: 0 !important;
        padding: 11px 16px !important;
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 9px;
        text-align: center;
        font-size: 13pt !important;
        font-weight: 700 !important;
        color: var(--text-color);
        letter-spacing: 0.015em;
        line-height: 1.25;
    }
    .chart-card-hdr-ico {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 32px;
        height: 32px;
        border-radius: 9px;
        background: rgba(148, 163, 184, 0.12);
        border: 1px solid rgba(148, 163, 184, 0.26);
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.12);
        flex-shrink: 0;
    }
    .chart-card-hdr-ico svg {
        width: 19px;
        height: 19px;
        display: block;
    }
    .chart-card-hdr-txt {
        font-size: 13pt !important;
        font-weight: 700 !important;
        color: var(--text-color);
    }
    div[data-testid="stPlotlyChart"] {
        background: transparent !important;
        border: none !important;
        border-radius: 0 0 12px 12px !important;
        padding: 8px 12px 6px 12px !important;
        margin-bottom: 0 !important;
    }
    div[data-testid="stPlotlyChart"] .js-plotly-plot,
    div[data-testid="stPlotlyChart"] .plot-container,
    div[data-testid="stPlotlyChart"] .svg-container,
    div[data-testid="stPlotlyChart"] .main-svg {
        background: transparent !important;
        border-radius: 10px !important;
    }
    .js-plotly-plot .xtick text,
    .js-plotly-plot .ytick text,
    .js-plotly-plot .xtitle,
    .js-plotly-plot .ytitle,
    .js-plotly-plot .gtitle,
    .js-plotly-plot .cbtick text,
    .js-plotly-plot .cbtitle {
        font-weight: 700 !important;
        font-family: var(--cg-font) !important;
    }
</style>
""", unsafe_allow_html=True)

# --- GitHub DB Config ---
try:
    _gh = st.secrets.get("github", {})
    GH_TOKEN = str(_gh.get("token") or st.secrets.get("GITHUB_TOKEN", "")).strip()
    GH_REPO = str(_gh.get("repo") or st.secrets.get("GITHUB_REPO", "")).strip().replace("https://github.com/", "").removesuffix(".git").strip("/")
    GH_BRANCH = str(_gh.get("branch") or st.secrets.get("GITHUB_BRANCH", "main")).strip()
except Exception:
    GH_TOKEN, GH_REPO, GH_BRANCH = "", "", "main"

# --- Admin Password Config (via Streamlit Secrets) ---
try:
    _admin_sec = st.secrets.get("admin", {})
    ADMIN_PASSWORD = str(
        st.secrets.get("ADMIN_PASSWORD")
        or _admin_sec.get("password")
        or st.secrets.get("ADMIN_URL_KEY")
        or _admin_sec.get("key", "")
    ).strip()
except Exception:
    ADMIN_PASSWORD = ""

DATA_PATH = "sales_data.parquet"
LOG_PATH = "upload_log.json"

TEMPLATE_COLS = [
    "Month", "Inv No", "Inv Date", "Lab Report Date", "Report No", "Upload Date",
    "Age (In Days)", "Customer Name", "Customer Country", "Billing Customer Name",
    "Billing Customer Country", "Sales Person", "Internal Office", "Stone No",
    "Lab", "Shape", "Cts", "Color", "Clarity", "Cut", "Polish", "Symm",
    "Fluorescence Intensity", "Measurement", "Table Inclusion", "Side Inclusion",
    "Tinge", "Milky", "Live Rap", "Cost Disc %", "Cost $/Cts", "Cost Amount$",
    "Web Disc %", "Web $/Cts", "Web Amount$", "Category", "Category Disc %",
    "Category $/Cts", "Category Amount$", "Blind Amount$", "Volume Amount$",
    "Promo Amount$", "Export Amount$", "Add Disc Amount$", "Tariff Amount$",
    "Term Amount$", "Aadat Name", "Aadat Amount$", "Broker Name", "Broker Amount$",
    "D.C Paid", "Other Charges Amount$", "Other Addless Amount$", "Shipping Charge",
    "Final Net Amount$", "Invoice Disc %", "Invoice $/Cts", "Invoice Amount$",
    "Rap Diff %", "On Amount Diff %", "P/L Amount$", "Stock Group", "Size Group",
    "Credit Terms", "Line of Business", "Stone Origin", "Source", "Ex. Rate",
    "Sales Type", "Handler", "Pcs", "Handlers Type", "Cut_G", "Size", "Shape Type"
]

KEEP_COLS = ["Year"] + TEMPLATE_COLS

DATE_COLS = ["Inv Date", "Lab Report Date", "Upload Date"]

ID_STR_COLS = ["Inv No", "Report No", "Stone No", "Credit Terms"]

READ_COLS = [
    "Year", "Month", "Inv Date", "Age (In Days)", "Customer Name", "Customer Country",
    "Sales Person", "Shape", "Shape Type", "Cts", "Pcs", "Color", "Clarity", "Size Group",
    "Cost Amount$", "Invoice Amount$", "P/L Amount$", "Sales Type", "Source", "Broker Name", "Handler",
    "Line of Business", "Credit Terms", "Stone Origin", "Stock Group",
    "Fluorescence Intensity", "Cut_G", "Tinge", "Milky", "Table Inclusion", "Side Inclusion"
]

CAT_DIMS = [
    "Year", "Handler", "Month", "Size Group", "Shape", "Shape Type", "Color", "Clarity",
    "Customer Country", "Sales Person", "Broker", "Customer Name", "Sales Type", "Source",
    "Line of Business", "Credit Terms", "Stone Origin", "Stock Group",
    "Fluo", "Cut Group", "Tinge", "Milky", "Table Inc", "Side Inc",
    "Age Bucket"
]

DIM_SRC_MAP = {
    "Broker": "Broker Name",
    "Fluo": "Fluorescence Intensity",
    "Cut Group": "Cut_G",
    "Table Inc": "Table Inclusion",
    "Side Inc": "Side Inclusion",
}

NUM_COLS = [
    "Age (In Days)", "Cts", "Live Rap",
    "Cost Disc %", "Cost $/Cts", "Cost Amount$",
    "Web Disc %", "Web $/Cts", "Web Amount$",
    "Category Disc %", "Category $/Cts", "Category Amount$",
    "Blind Amount$", "Volume Amount$", "Promo Amount$", "Export Amount$",
    "Add Disc Amount$", "Tariff Amount$", "Term Amount$",
    "Aadat Amount$", "Broker Amount$",
    "Other Charges Amount$", "Other Addless Amount$", "Shipping Charge",
    "Final Net Amount$", "Invoice Disc %", "Invoice $/Cts", "Invoice Amount$",
    "Rap Diff %", "On Amount Diff %", "P/L Amount$",
    "Ex. Rate", "Pcs"
]

AGE_BINS = [-999999, 30, 60, 90, 180, 365, 999999]
AGE_LABELS = ["0-30 Days", "31-60 Days", "61-90 Days", "91-180 Days", "181-365 Days", "365+ Days"]

MONTH_ORDERS = {
    "Oct–Sep": [10, 11, 12, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    "Apr–Mar": [4, 5, 6, 7, 8, 9, 10, 11, 12, 1, 2, 3],
    "Jan–Dec": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12],
}
MONTH_NAMES = {
    1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "May", 6: "Jun",
    7: "Jul", 8: "Aug", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dec"
}
MONTH_ABBR_TO_NUM = {v.lower(): k for k, v in MONTH_NAMES.items()}

COLOR_RANK = {c: i for i, c in enumerate(["D", "E", "F", "G", "H", "I", "J", "K", "L", "M", "N", "O", "P", "Q", "R", "S", "T", "U", "V", "W", "X", "Y", "Z", "Fancy Color"])}
CLARITY_RANK = {c: i for i, c in enumerate(["FL", "IF", "VVS1", "VVS2", "VS1", "VS2", "SI1", "SI2", "I1", "I2", "I3"])}


UI_ICON_SPECS = {
    "gem": (
        "#38bdf8",
        '<path d="M6 3h12l4 6-10 13L2 9Z"/><path d="M11 3 8 9l4 13 4-13-3-6"/><path d="M2 9h20"/>',
    ),
    "scale": (
        "#a78bfa",
        '<path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="M7 21h10"/><path d="M12 3v18"/><path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/>',
    ),
    "tag": (
        "#f59e0b",
        '<path d="M12.586 2.586A2 2 0 0 0 11.172 2H4a2 2 0 0 0-2 2v7.172a2 2 0 0 0 .586 1.414l8.704 8.704a2.426 2.426 0 0 0 3.42 0l6.58-6.58a2.426 2.426 0 0 0 0-3.42z"/><circle cx="7.5" cy="7.5" r="1.25" fill="currentColor" stroke="none"/>',
    ),
    "dollar": (
        "#22c55e",
        '<circle cx="12" cy="12" r="9.5"/><path d="M15.25 9.25c-.38-1.1-1.5-1.85-3.25-1.85-1.9 0-3.1.9-3.1 2.15 0 1.4 1.3 1.9 3.2 2.3 2 .4 3.25.95 3.25 2.4 0 1.4-1.3 2.25-3.35 2.25-1.85 0-3.1-.75-3.5-1.9"/><path d="M12 5.75v12.5"/>',
    ),
    "trend_up": (
        "#22c55e",
        '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/>',
    ),
    "trend_down": (
        "#ef4444",
        '<polyline points="22 17 13.5 8.5 8.5 13.5 2 7"/><polyline points="16 17 22 17 22 11"/>',
    ),
    "clock": (
        "#60a5fa",
        '<circle cx="12" cy="12" r="9.5"/><polyline points="12 6.8 12 12 15.6 13.8"/>',
    ),
    "bars": (
        "#38bdf8",
        '<rect x="3" y="12" width="4.5" height="9" rx="1.2"/><rect x="9.75" y="7" width="4.5" height="14" rx="1.2"/><rect x="16.5" y="3" width="4.5" height="18" rx="1.2"/>',
    ),
    "globe": (
        "#22c55e",
        '<circle cx="12" cy="12" r="9.5"/><path d="M2.5 12h19"/><path d="M12 2.5a14.5 14.5 0 0 1 0 19 14.5 14.5 0 0 1 0-19"/>',
    ),
    "trophy": (
        "#f59e0b",
        '<path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6"/><path d="M18 9h1.5a2.5 2.5 0 0 0 0-5H18"/><path d="M4 22h16"/><path d="M10 14.66V17c0 .55-.47.98-.97 1.21C7.85 18.75 7 20.24 7 22"/><path d="M14 14.66V17c0 .55.47.98.97 1.21C16.15 18.75 17 20.24 17 22"/><path d="M18 2H6v7a6 6 0 0 0 12 0V2Z"/>',
    ),
    "donut": (
        "#a78bfa",
        '<path d="M21.21 15.89A10 10 0 1 1 8 2.83"/><path d="M22 12A10 10 0 0 0 12 2v10z"/>',
    ),
    "calendar": (
        "#38bdf8",
        '<rect x="3" y="4" width="18" height="18" rx="2.5"/><path d="M16 2v4"/><path d="M8 2v4"/><path d="M3 10h18"/>',
    ),
    "sliders": (
        "#22c55e",
        '<line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/><line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/><line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/><line x1="2" y1="14" x2="6" y2="14"/><line x1="10" y1="8" x2="14" y2="8"/><line x1="18" y1="16" x2="22" y2="16"/>',
    ),
    "filter": (
        "#22c55e",
        '<polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3"/>',
    ),
    "shield_lock": (
        "#22c55e",
        '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><rect x="9" y="11" width="6" height="5" rx="1"/><path d="M10 11V9a2 2 0 1 1 4 0v2"/>',
    ),
    "cloud_db": (
        "#38bdf8",
        '<path d="M4 14.899A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.5 8.242"/><path d="M12 12v9"/><path d="m16 16-4-4-4 4"/>',
    ),
    "history": (
        "#a78bfa",
        '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l4 2"/>',
    ),
    "daily_sale": (
        "#2dd4bf",
        '<rect x="3" y="4" width="18" height="17" rx="2.5"/><path d="M16 2v4"/><path d="M8 2v4"/><path d="M3 10h18"/><path d="M12 13.2v5.1"/><path d="M13.6 14.3c-.3-.5-.9-.8-1.6-.8-.9 0-1.5.4-1.5 1s.6.9 1.6 1.1c1 .2 1.6.5 1.6 1.2 0 .6-.7 1.1-1.7 1.1-.8 0-1.5-.3-1.7-.9"/>',
    ),
    "mom_up": (
        "#22c55e",
        '<line x1="19" y1="5" x2="5" y2="19"/><circle cx="6.5" cy="6.5" r="2.5"/><circle cx="17.5" cy="17.5" r="2.5"/>',
    ),
    "mom_down": (
        "#ef4444",
        '<line x1="19" y1="5" x2="5" y2="19"/><circle cx="6.5" cy="6.5" r="2.5"/><circle cx="17.5" cy="17.5" r="2.5"/>',
    ),
}


def get_svg_icon(name, size=18, color=None):
    """Return a crisp, modern Lucide-style inline SVG icon."""
    spec = UI_ICON_SPECS.get(name)
    if not spec:
        return ""
    default_color, inner = spec
    stroke_c = color or default_color
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="{stroke_c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
        f'aria-hidden="true">{inner}</svg>'
    )


def render_section_heading(title_text, icon="", align="center", sidebar=False, banner=False):
    """Render a clean modern section heading paired with a vector SVG icon badge."""
    ico_svg = get_svg_icon(icon, size=16) if icon else ""
    ico_html = f'<span class="sec-hdr-ico">{ico_svg}</span>' if ico_svg else ""
    safe_title = html.escape(str(title_text))
    if sidebar:
        st.sidebar.markdown(
            f'<div class="sb-sec-hdr">{ico_html}<span>{safe_title}</span></div>',
            unsafe_allow_html=True,
        )
    else:
        cls = "sec-hdr banner-box" if banner else ("sec-hdr left" if align == "left" else "sec-hdr")
        st.markdown(
            f'<div class="{cls}">{ico_html}<span>{safe_title}</span></div>',
            unsafe_allow_html=True,
        )


def render_kpi_row(cards):
    """Render all KPI cards in one aligned CSS Grid with crisp SVG icons, optional delta, subtext, and hover tooltip."""
    parts = ['<div class="kpi-grid-wrap"><div class="kpi-grid">']
    for card in cards:
        title = html.escape(str(card["title"]))
        icon_key = card.get("icon", "")
        ico_svg = get_svg_icon(icon_key, size=14) if icon_key else ""
        ico_html = f'<span class="kpi-hdr-ico">{ico_svg}</span>' if ico_svg else ""
        value = html.escape(str(card["value"]))
        val_cls = "kpi-value"
        if card.get("value_cls"):
            val_cls += f' {card["value_cls"]}'
        delta = card.get("delta")
        is_pos = card.get("is_positive", True)
        delta_html = ""
        if delta is not None:
            cls = "kpi-delta-pos" if is_pos else "kpi-delta-neg"
            delta_html = f'<span class="{cls}">({html.escape(str(delta))})</span>'
        sub = card.get("sub")
        sub_cls = "kpi-sub" + (f' {card["sub_cls"]}' if card.get("sub_cls") else "")
        sub_html = f'<div class="{sub_cls}">{html.escape(str(sub))}</div>' if sub else ""
        tooltip = card.get("tooltip")
        tip_attr = f' title="{html.escape(str(tooltip), quote=True)}"' if tooltip else ""
        parts.append(
            f'<div class="kpi-card"{tip_attr}>'
            f'<div class="kpi-header">{ico_html}<span>{title}</span></div>'
            f'<div class="kpi-body">'
            f'<div class="kpi-value-wrap">'
            f'<span class="{val_cls}">{value}</span>'
            f'{delta_html}'
            f'</div>{sub_html}</div></div>'
        )
    parts.append("</div></div>")
    st.markdown("".join(parts), unsafe_allow_html=True)


def render_chart_card(fig, title_text, icon="", top_controls_fn=None):
    """Render a Plotly chart inside a rounded card with a styled bordered & tinted header bar."""
    ico_svg = get_svg_icon(icon, size=19) if icon in UI_ICON_SPECS else ""
    ico_html = f'<span class="chart-card-hdr-ico">{ico_svg}</span>' if ico_svg else ""
    safe_title = html.escape(str(title_text))
    with st.container(border=True):
        st.markdown(
            f'<div class="chart-card-hdr">{ico_html}<span class="chart-card-hdr-txt">{safe_title}</span></div>',
            unsafe_allow_html=True,
        )
        if top_controls_fn is not None:
            top_controls_fn()
        st.plotly_chart(fig, use_container_width=True, theme="streamlit")


_DRAG_SLICER_COMPONENT_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Didact+Gothic&family=Questrial&display=swap" />
<style>
  :root {
    --bg: #0e1117;
    --sec-bg: #161b22;
    --txt: #fafafa;
    --muted: rgba(250, 250, 250, 0.58);
    --border: rgba(148, 163, 184, 0.28);
    --pill-bg: rgba(148, 163, 184, 0.11);
    --pill-brd: rgba(148, 163, 184, 0.34);
    --input-bg: rgba(15, 23, 42, 0.55);
    --font: "Century Gothic", "CenturyGothic", "AppleGothic", "Didact Gothic", "Questrial", sans-serif;
  }
  * {
    box-sizing: border-box;
  }
  html, body {
    margin: 0;
    padding: 0;
    background: transparent;
    color: var(--txt);
    font-family: var(--font);
    overflow: hidden;
    -webkit-user-select: none;
    user-select: none;
  }
  .slicer-card {
    background: var(--sec-bg);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 12px 14px 13px 14px;
    display: flex;
    flex-direction: column;
    gap: 11px;
  }
  .row-1 {
    display: grid;
    grid-template-columns: minmax(150px, 1.15fr) minmax(240px, 2.55fr) minmax(170px, 1.3fr) 38px;
    gap: 12px;
    align-items: start;
  }
  .row-2 {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
    align-items: start;
  }
  .row-3 {
    display: block;
    width: 100%;
  }
  @media (max-width: 900px) {
    .row-1 {
      grid-template-columns: 1fr 1fr;
    }
    .row-2 {
      grid-template-columns: 1fr;
    }
  }
  @media (max-width: 560px) {
    .row-1 {
      grid-template-columns: 1fr;
    }
  }
  .slicer-box {
    min-width: 0;
  }
  .slicer-hdr {
    display: flex;
    align-items: center;
    justify-content: flex-start;
    gap: 8px;
    margin-bottom: 6px;
    min-height: 20px;
  }
  .slicer-hdr.sp-hdr {
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 6px;
  }
  .sp-hdr-left {
    display: inline-flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 7px;
  }
  .sp-search-wrap {
    position: relative;
    display: none;
    align-items: center;
  }
  .sp-search-wrap.visible {
    display: inline-flex;
  }
  .sp-search-ico {
    position: absolute;
    left: 7px;
    pointer-events: none;
    color: var(--muted);
    display: inline-flex;
    align-items: center;
  }
  .sp-search-ico svg {
    width: 12px;
    height: 12px;
    display: block;
  }
  .sp-search-input {
    width: 180px;
    height: 24px;
    padding: 2px 22px 2px 24px;
    border-radius: 6px;
    border: 1px solid var(--pill-brd);
    background: var(--input-bg);
    color: var(--txt);
    font-family: var(--font);
    font-size: 8.6pt;
    font-weight: 600;
    outline: none;
    -webkit-user-select: text;
    user-select: text;
  }
  .sp-search-input:focus {
    border-color: #16a34a;
    box-shadow: 0 0 0 2px rgba(22, 163, 74, 0.22);
  }
  .sp-search-input::placeholder {
    color: var(--muted);
    font-weight: 500;
  }
  .sp-search-clear {
    position: absolute;
    right: 4px;
    appearance: none;
    -webkit-appearance: none;
    display: none;
    align-items: center;
    justify-content: center;
    width: 15px;
    height: 15px;
    padding: 0;
    border: none;
    border-radius: 999px;
    background: rgba(148, 163, 184, 0.24);
    color: var(--txt);
    font-size: 8pt;
    line-height: 1;
    cursor: pointer;
  }
  .sp-search-clear.visible {
    display: inline-flex;
  }
  .sp-search-clear:hover {
    background: rgba(239, 68, 68, 0.30);
    color: #ef4444;
  }
  .slicer-lbl {
    font-size: 10pt;
    font-weight: 700;
    color: var(--txt);
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 5px;
    letter-spacing: 0.01em;
  }
  .sl-ico {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }
  .sl-ico svg {
    width: 15px;
    height: 15px;
    display: block;
  }
  .ds-hint {
    font-size: 8.5pt;
    font-weight: 500;
    color: var(--muted);
  }
  .ds-count {
    display: inline-block;
    background: rgba(22, 163, 74, 0.20);
    color: #22c55e;
    border: 1px solid rgba(34, 197, 94, 0.42);
    border-radius: 999px;
    padding: 0 6px;
    font-size: 8.5pt;
    font-weight: 700;
    line-height: 1.35;
  }
  .ds-clear-chip {
    appearance: none;
    -webkit-appearance: none;
    display: inline-flex;
    align-items: center;
    gap: 3px;
    background: rgba(220, 38, 38, 0.14);
    color: #ef4444;
    border: 1px solid rgba(239, 68, 68, 0.36);
    border-radius: 999px;
    padding: 1px 8px;
    font-size: 8.5pt;
    font-weight: 700;
    cursor: pointer;
    line-height: 1.35;
    white-space: nowrap;
  }
  .ds-clear-chip:hover {
    background: rgba(220, 38, 38, 0.25);
  }
  .ds-pill-grid {
    display: flex;
    flex-wrap: wrap;
    gap: 5px;
    touch-action: none;
  }
  .ds-pill-grid.sp-grid {
    max-height: 102px;
    overflow-y: auto;
    padding-right: 2px;
    scrollbar-width: thin;
    scrollbar-color: rgba(148, 163, 184, 0.35) transparent;
  }
  .ds-pill-grid.sp-grid::-webkit-scrollbar {
    width: 5px;
  }
  .ds-pill-grid.sp-grid::-webkit-scrollbar-thumb {
    background: rgba(148, 163, 184, 0.35);
    border-radius: 999px;
  }
  .sp-empty-msg {
    font-size: 8.8pt;
    color: var(--muted);
    padding: 4px 2px;
  }
  .ds-pill {
    appearance: none;
    -webkit-appearance: none;
    padding: 4px 10px;
    min-height: 28px;
    border-radius: 7px;
    border: 1px solid var(--pill-brd);
    background: var(--pill-bg);
    color: var(--txt);
    font-family: var(--font);
    font-size: 10pt;
    font-weight: 600;
    line-height: 1.15;
    cursor: pointer;
    user-select: none;
    -webkit-user-select: none;
    touch-action: none;
    transition: background-color 0.06s ease, border-color 0.06s ease, color 0.06s ease;
  }
  .ds-pill:hover {
    border-color: #16a34a;
    background: rgba(22, 163, 74, 0.16);
  }
  .ds-pill.active {
    background: #16a34a !important;
    border-color: #22c55e !important;
    color: #ffffff !important;
    font-weight: 700;
    box-shadow: 0 1px 5px rgba(22, 163, 74, 0.32);
  }
  .size-inputs {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 6px;
  }
  .size-input {
    width: 100%;
    height: 30px;
    padding: 4px 8px;
    border-radius: 7px;
    border: 1px solid var(--pill-brd);
    background: var(--input-bg);
    color: var(--txt);
    font-family: var(--font);
    font-size: 10pt;
    font-weight: 600;
    outline: none;
    -webkit-user-select: text;
    user-select: text;
  }
  .size-input:focus {
    border-color: #16a34a;
    box-shadow: 0 0 0 2px rgba(22, 163, 74, 0.22);
  }
  .size-input::placeholder {
    color: var(--muted);
    font-weight: 500;
  }
  .reset-wrap {
    display: flex;
    flex-direction: column;
    align-items: stretch;
  }
  .reset-btn {
    appearance: none;
    -webkit-appearance: none;
    height: 30px;
    width: 100%;
    border-radius: 7px;
    border: 1px solid var(--pill-brd);
    background: var(--pill-bg);
    color: var(--txt);
    font-size: 11pt;
    font-weight: 700;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    transition: background-color 0.1s ease, border-color 0.1s ease;
  }
  .reset-btn:hover {
    border-color: #ef4444;
    background: rgba(239, 68, 68, 0.16);
    color: #ef4444;
  }
</style>
</head>
<body>
<div class="slicer-card" id="slicerCard">
  <div class="row-1">
    <div class="slicer-box" id="box-year"></div>
    <div class="slicer-box" id="box-shape"></div>
    <div class="slicer-box">
      <div class="slicer-hdr">
        <div class="slicer-lbl"><span class="sl-ico"><svg viewBox="0 0 24 24" fill="none" stroke="#fbbf24" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="M7 21h10"/><path d="M12 3v18"/><path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/></svg></span>Size (Cts) <span class="ds-hint" id="sizeHint"></span></div>
      </div>
      <div class="size-inputs">
        <input type="number" step="0.01" min="0" class="size-input" id="minSize" placeholder="Min" />
        <input type="number" step="0.01" min="0" class="size-input" id="maxSize" placeholder="Max" />
      </div>
    </div>
    <div class="reset-wrap">
      <div class="slicer-hdr"><div class="slicer-lbl">&nbsp;</div></div>
      <button type="button" class="reset-btn" id="resetBtn" title="Reset Year, Shape, Size, Color, Clarity &amp; Sales Person slicers"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/></svg></button>
    </div>
  </div>
  <div class="row-2">
    <div class="slicer-box" id="box-color"></div>
    <div class="slicer-box" id="box-clarity"></div>
  </div>
  <div class="row-3">
    <div class="slicer-box" id="box-sales_person">
      <div class="slicer-hdr sp-hdr">
        <div class="sp-hdr-left">
          <div class="slicer-lbl">
            <span class="sl-ico"><svg viewBox="0 0 24 24" fill="none" stroke="#f59e0b" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg></span>
            Sales Person
            <span id="spCountSlot"></span>
            <span class="ds-hint">(Click / Drag)</span>
          </div>
          <span id="spClearSlot"></span>
        </div>
        <span class="sp-search-wrap" id="spSearchWrap">
          <span class="sp-search-ico"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg></span>
          <input type="text" class="sp-search-input" id="spSearchInput" placeholder="Search Sales Person..." autocomplete="off" />
          <button type="button" class="sp-search-clear" id="spSearchClear" title="Clear search">&#10005;</button>
        </span>
      </div>
      <div class="ds-pill-grid sp-grid" id="spPillGrid" data-slicer="sales_person"></div>
    </div>
  </div>
</div>

<script>
(function() {
  function sendToStreamlit(type, data) {
    window.parent.postMessage(
      Object.assign({ isStreamlitMessage: true, type: type }, data || {}),
      "*"
    );
  }

  const cardEl = document.getElementById("slicerCard");
  const minInput = document.getElementById("minSize");
  const maxInput = document.getElementById("maxSize");
  const sizeHint = document.getElementById("sizeHint");
  const resetBtn = document.getElementById("resetBtn");
  const spCountSlot = document.getElementById("spCountSlot");
  const spClearSlot = document.getElementById("spClearSlot");
  const spSearchWrap = document.getElementById("spSearchWrap");
  const spSearchInput = document.getElementById("spSearchInput");
  const spSearchClear = document.getElementById("spSearchClear");
  const spPillGrid = document.getElementById("spPillGrid");

  const SL_SVGS = {
    year: '<span class="sl-ico"><svg viewBox="0 0 24 24" fill="none" stroke="#38bdf8" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="18" rx="2.5"/><path d="M16 2v4"/><path d="M8 2v4"/><path d="M3 10h18"/></svg></span>',
    shape: '<span class="sl-ico"><svg viewBox="0 0 24 24" fill="none" stroke="#a78bfa" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 3h12l4 6-10 13L2 9Z"/><path d="M11 3 8 9l4 13 4-13-3-6"/><path d="M2 9h20"/></svg></span>',
    color: '<span class="sl-ico"><svg viewBox="0 0 24 24" fill="none" stroke="#f472b6" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="13.5" cy="6.5" r="0.9" fill="#f472b6"/><circle cx="17.5" cy="10.5" r="0.9" fill="#f472b6"/><circle cx="8.5" cy="7.5" r="0.9" fill="#f472b6"/><circle cx="6.5" cy="12.5" r="0.9" fill="#f472b6"/><path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10c.926 0 1.648-.746 1.648-1.688 0-.437-.18-.835-.437-1.125-.29-.289-.438-.652-.438-1.125a1.64 1.64 0 0 1 1.668-1.668h1.996c3.051 0 5.555-2.503 5.555-5.554C21.965 6.012 17.461 2 12 2z"/></svg></span>',
    clarity: '<span class="sl-ico"><svg viewBox="0 0 24 24" fill="none" stroke="#2dd4bf" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m12 3-1.912 5.813a2 2 0 0 1-1.275 1.275L3 12l5.813 1.912a2 2 0 0 1 1.275 1.275L12 21l1.912-5.813a2 2 0 0 1 1.275-1.275L21 12l-5.813-1.912a2 2 0 0 1-1.275-1.275L12 3Z"/><path d="M5 3v4"/><path d="M19 17v4"/><path d="M3 5h4"/><path d="M17 19h4"/></svg></span>'
  };
  const SLICER_META = [
    { key: "year", boxId: "box-year", label: "Year", optKey: "year_opts" },
    { key: "shape", boxId: "box-shape", label: "Shape", optKey: "shape_opts" },
    { key: "color", boxId: "box-color", label: "Color", optKey: "color_opts" },
    { key: "clarity", boxId: "box-clarity", label: "Clarity", optKey: "clarity_opts" }
  ];

  let optionsMap = { year: [], shape: [], color: [], clarity: [], sales_person: [] };
  let state = { year: [], shape: [], color: [], clarity: [], sales_person: [], min_size: null, max_size: null };
  let spSearchQuery = "";
  let lastSentJson = "";
  let drag = null;
  let sizeTimer = null;

  let lastGoodHeight = 205;
  function updateHeight() {
    if (!cardEl) return;
    const rectH = Math.ceil(cardEl.getBoundingClientRect().height || 0);
    const scrollH = Math.ceil(cardEl.scrollHeight || 0);
    const offsetH = Math.ceil(cardEl.offsetHeight || 0);
    const h = Math.max(rectH, scrollH, offsetH);
    if (h > 20) {
      lastGoodHeight = h + 6;
    }
    sendToStreamlit("streamlit:setFrameHeight", { height: lastGoodHeight });
  }

  function applyTheme(theme) {
    if (!theme) return;
    const root = document.documentElement;
    const isLight = theme.base === "light";
    if (theme.backgroundColor) root.style.setProperty("--bg", theme.backgroundColor);
    if (theme.secondaryBackgroundColor) root.style.setProperty("--sec-bg", theme.secondaryBackgroundColor);
    if (theme.textColor) root.style.setProperty("--txt", theme.textColor);
    root.style.setProperty("--font", '"Century Gothic", "CenturyGothic", "AppleGothic", "Didact Gothic", "Questrial", sans-serif');
    if (isLight) {
      root.style.setProperty("--muted", "rgba(15, 23, 42, 0.56)");
      root.style.setProperty("--border", "rgba(15, 23, 42, 0.16)");
      root.style.setProperty("--pill-bg", "rgba(15, 23, 42, 0.05)");
      root.style.setProperty("--pill-brd", "rgba(15, 23, 42, 0.22)");
      root.style.setProperty("--input-bg", "#ffffff");
    } else {
      root.style.setProperty("--muted", "rgba(248, 250, 252, 0.56)");
      root.style.setProperty("--border", "rgba(148, 163, 184, 0.28)");
      root.style.setProperty("--pill-bg", "rgba(148, 163, 184, 0.11)");
      root.style.setProperty("--pill-brd", "rgba(148, 163, 184, 0.34)");
      root.style.setProperty("--input-bg", "rgba(15, 23, 42, 0.55)");
    }
  }

  function escapeHtml(s) {
    return String(s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function parseNum(str) {
    if (str === null || str === undefined) return null;
    const t = String(str).trim();
    if (t === "") return null;
    const n = Number(t);
    return Number.isFinite(n) && n >= 0 ? n : null;
  }

  const CLEAR_X_SVG = '<svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18"/><path d="m6 6 12 12"/></svg>';

  function renderOneSlicer(meta) {
    const box = document.getElementById(meta.boxId);
    if (!box) return;
    const opts = optionsMap[meta.key] || [];
    const selSet = new Set(state[meta.key] || []);
    const cntHtml = selSet.size > 0 ? '<span class="ds-count">' + selSet.size + "</span>" : "";
    const clrHtml = selSet.size > 0
      ? '<button type="button" class="ds-clear-chip" data-clear="' + meta.key + '">Clear ' + CLEAR_X_SVG + '</button>'
      : "";

    let html =
      '<div class="slicer-hdr">' +
      '<div class="slicer-lbl">' + (SL_SVGS[meta.key] || "") + meta.label + cntHtml + '<span class="ds-hint">(Click / Drag)</span></div>' +
      clrHtml +
      "</div>" +
      '<div class="ds-pill-grid" data-slicer="' + meta.key + '">';

    for (let i = 0; i < opts.length; i++) {
      const val = String(opts[i]);
      const cls = selSet.has(val) ? "ds-pill active" : "ds-pill";
      html += '<button type="button" class="' + cls + '" data-idx="' + i + '" data-val="' + escapeHtml(val) + '" draggable="false">' + escapeHtml(val) + "</button>";
    }
    html += "</div>";
    box.innerHTML = html;
  }

  function renderSalesPersonSlicer() {
    const opts = optionsMap.sales_person || [];
    const selSet = new Set(state.sales_person || []);

    if (spCountSlot) {
      spCountSlot.innerHTML = selSet.size > 0 ? '<span class="ds-count">' + selSet.size + "</span>" : "";
    }
    if (spClearSlot) {
      spClearSlot.innerHTML = selSet.size > 0
        ? '<button type="button" class="ds-clear-chip" data-clear="sales_person">Clear ' + CLEAR_X_SVG + "</button>"
        : "";
    }
    if (spSearchWrap) {
      spSearchWrap.classList.toggle("visible", opts.length > 8);
    }
    if (spSearchClear) {
      spSearchClear.classList.toggle("visible", Boolean((spSearchQuery || "").length > 0));
    }

    const q = (spSearchQuery || "").trim().toLowerCase();
    const parts = [];
    for (let i = 0; i < opts.length; i++) {
      const val = String(opts[i]);
      if (q && val.toLowerCase().indexOf(q) < 0) continue;
      const cls = selSet.has(val) ? "ds-pill active" : "ds-pill";
      parts.push('<button type="button" class="' + cls + '" data-idx="' + i + '" data-val="' + escapeHtml(val) + '" draggable="false">' + escapeHtml(val) + "</button>");
    }
    if (parts.length === 0) {
      spPillGrid.innerHTML = '<span class="sp-empty-msg">No matching Sales Person</span>';
    } else {
      spPillGrid.innerHTML = parts.join("");
    }
  }

  function renderByKey(key) {
    if (key === "sales_person") {
      renderSalesPersonSlicer();
      return;
    }
    const meta = SLICER_META.find(function(m) { return m.key === key; });
    if (meta) renderOneSlicer(meta);
  }

  function renderAll() {
    for (let i = 0; i < SLICER_META.length; i++) {
      renderOneSlicer(SLICER_META[i]);
    }
    renderSalesPersonSlicer();
    if (document.activeElement !== minInput) {
      minInput.value = state.min_size !== null && state.min_size !== undefined ? String(state.min_size) : "";
    }
    if (document.activeElement !== maxInput) {
      maxInput.value = state.max_size !== null && state.max_size !== undefined ? String(state.max_size) : "";
    }
    updateHeight();
  }

  function commitState() {
    const payload = {
      year: state.year.slice(),
      shape: state.shape.slice(),
      color: state.color.slice(),
      clarity: state.clarity.slice(),
      sales_person: state.sales_person.slice(),
      min_size: state.min_size,
      max_size: state.max_size
    };
    const serialized = JSON.stringify(payload);
    if (serialized === lastSentJson) return;
    lastSentJson = serialized;
    sendToStreamlit("streamlit:setComponentValue", {
      value: payload,
      dataType: "json"
    });
  }

  function findPillAtPoint(grid, pills, clientX, clientY) {
    const el = document.elementFromPoint(clientX, clientY);
    const direct = el && el.closest ? el.closest(".ds-pill") : null;
    if (direct && direct.closest(".ds-pill-grid") === grid) return direct;

    const gRect = grid.getBoundingClientRect();
    if (clientX < gRect.left - 8 || clientX > gRect.right + 8 || clientY < gRect.top - 8 || clientY > gRect.bottom + 8) {
      return null;
    }
    let bestPill = null;
    let bestDist = Infinity;
    for (let i = 0; i < pills.length; i++) {
      const r = pills[i].getBoundingClientRect();
      const dx = clientX < r.left ? r.left - clientX : (clientX > r.right ? clientX - r.right : 0);
      const dy = clientY < r.top ? r.top - clientY : (clientY > r.bottom ? clientY - r.bottom : 0);
      const dist = dx * dx + dy * dy * 4;
      if (dist < bestDist) {
        bestDist = dist;
        bestPill = pills[i];
      }
    }
    return bestDist <= 400 ? bestPill : null;
  }

  document.addEventListener("pointerdown", function(e) {
    if (e.button !== undefined && e.button !== 0) return;

    const clearBtn = e.target && e.target.closest ? e.target.closest(".ds-clear-chip") : null;
    if (clearBtn) {
      e.preventDefault();
      const key = clearBtn.getAttribute("data-clear");
      if (key && state[key]) {
        state[key] = [];
        renderByKey(key);
        updateHeight();
        commitState();
      }
      return;
    }

    const pill = e.target && e.target.closest ? e.target.closest(".ds-pill") : null;
    if (!pill) return;
    const grid = pill.closest(".ds-pill-grid");
    if (!grid) return;
    const key = grid.getAttribute("data-slicer");
    if (!key) return;

    e.preventDefault();
    const pills = Array.from(grid.querySelectorAll(".ds-pill"));
    const startIdx = pills.indexOf(pill);
    if (startIdx < 0) return;

    const initialStates = pills.map(function(b) { return b.classList.contains("active"); });
    const targetActive = !initialStates[startIdx];

    drag = {
      key: key,
      grid: grid,
      pills: pills,
      startIdx: startIdx,
      initialStates: initialStates,
      targetActive: targetActive
    };
    pill.classList.toggle("active", targetActive);
  });

  document.addEventListener("pointermove", function(e) {
    if (!drag) return;
    const pill = findPillAtPoint(drag.grid, drag.pills, e.clientX, e.clientY);
    if (!pill) return;
    const currIdx = drag.pills.indexOf(pill);
    if (currIdx < 0) return;

    const lo = Math.min(drag.startIdx, currIdx);
    const hi = Math.max(drag.startIdx, currIdx);
    for (let i = 0; i < drag.pills.length; i++) {
      const active = (i >= lo && i <= hi) ? drag.targetActive : drag.initialStates[i];
      drag.pills[i].classList.toggle("active", active);
    }
  });

  function finishDrag() {
    if (!drag) return;
    const activeDrag = drag;
    drag = null;

    const nextSet = new Set(state[activeDrag.key] || []);
    for (let i = 0; i < activeDrag.pills.length; i++) {
      const val = activeDrag.pills[i].getAttribute("data-val");
      if (activeDrag.pills[i].classList.contains("active")) {
        nextSet.add(val);
      } else {
        nextSet.delete(val);
      }
    }
    const opts = optionsMap[activeDrag.key] || [];
    state[activeDrag.key] = opts.map(String).filter(function(v) { return nextSet.has(v); });
    renderByKey(activeDrag.key);
    updateHeight();
    commitState();
  }

  window.addEventListener("pointerup", finishDrag);
  window.addEventListener("pointercancel", finishDrag);

  if (spSearchInput) {
    spSearchInput.addEventListener("input", function() {
      spSearchQuery = spSearchInput.value || "";
      renderSalesPersonSlicer();
      updateHeight();
    });
  }
  if (spSearchClear) {
    spSearchClear.addEventListener("click", function(e) {
      e.preventDefault();
      spSearchQuery = "";
      if (spSearchInput) spSearchInput.value = "";
      renderSalesPersonSlicer();
      updateHeight();
    });
  }

  function syncSizeInputs(immediate) {
    state.min_size = parseNum(minInput.value);
    state.max_size = parseNum(maxInput.value);
    if (sizeTimer) {
      clearTimeout(sizeTimer);
      sizeTimer = null;
    }
    if (immediate) {
      commitState();
    } else {
      sizeTimer = setTimeout(function() {
        sizeTimer = null;
        commitState();
      }, 650);
    }
  }

  minInput.addEventListener("input", function() { syncSizeInputs(false); });
  maxInput.addEventListener("input", function() { syncSizeInputs(false); });
  minInput.addEventListener("change", function() { syncSizeInputs(true); });
  maxInput.addEventListener("change", function() { syncSizeInputs(true); });
  minInput.addEventListener("keydown", function(e) {
    if (e.key === "Enter") { syncSizeInputs(true); minInput.blur(); }
  });
  maxInput.addEventListener("keydown", function(e) {
    if (e.key === "Enter") { syncSizeInputs(true); maxInput.blur(); }
  });

  resetBtn.addEventListener("click", function() {
    if (sizeTimer) {
      clearTimeout(sizeTimer);
      sizeTimer = null;
    }
    spSearchQuery = "";
    if (spSearchInput) spSearchInput.value = "";
    state = { year: [], shape: [], color: [], clarity: [], sales_person: [], min_size: null, max_size: null };
    minInput.value = "";
    maxInput.value = "";
    renderAll();
    commitState();
  });

  window.addEventListener("message", function(event) {
    const data = event.data;
    if (!data || data.type !== "streamlit:render") return;
    if (data.theme) applyTheme(data.theme);

    const args = data.args || {};
    optionsMap = {
      year: Array.isArray(args.year_opts) ? args.year_opts : [],
      shape: Array.isArray(args.shape_opts) ? args.shape_opts : [],
      color: Array.isArray(args.color_opts) ? args.color_opts : [],
      clarity: Array.isArray(args.clarity_opts) ? args.clarity_opts : [],
      sales_person: Array.isArray(args.sp_opts) ? args.sp_opts : []
    };

    if (typeof args.min_cts === "number" && typeof args.max_cts === "number") {
      sizeHint.textContent = "(" + args.min_cts.toFixed(2) + " – " + args.max_cts.toFixed(2) + ")";
    }

    if (drag) return;

    if (args.selected && typeof args.selected === "object") {
      state = {
        year: Array.isArray(args.selected.year) ? args.selected.year.slice() : [],
        shape: Array.isArray(args.selected.shape) ? args.selected.shape.slice() : [],
        color: Array.isArray(args.selected.color) ? args.selected.color.slice() : [],
        clarity: Array.isArray(args.selected.clarity) ? args.selected.clarity.slice() : [],
        sales_person: Array.isArray(args.selected.sales_person) ? args.selected.sales_person.slice() : [],
        min_size: args.selected.min_size !== undefined ? args.selected.min_size : null,
        max_size: args.selected.max_size !== undefined ? args.selected.max_size : null
      };
      lastSentJson = JSON.stringify(state);
    }

    renderAll();
  });

  if (typeof ResizeObserver !== "undefined" && cardEl) {
    const ro = new ResizeObserver(function() { updateHeight(); });
    ro.observe(cardEl);
  }
  window.addEventListener("resize", updateHeight);

  sendToStreamlit("streamlit:componentReady", { apiVersion: 1 });
  updateHeight();
  requestAnimationFrame(updateHeight);
  setTimeout(updateHeight, 120);
  setTimeout(updateHeight, 350);
})();
</script>
</body>
</html>
"""

_SLICER_COMP_DIR = os.path.join(tempfile.gettempdir(), "sar_drag_slicer_v9")


def _ensure_drag_slicer_files():
    os.makedirs(_SLICER_COMP_DIR, exist_ok=True)
    html_path = os.path.join(_SLICER_COMP_DIR, "index.html")
    need_write = True
    if os.path.exists(html_path):
        try:
            with open(html_path, "r", encoding="utf-8") as _f:
                if _f.read() == _DRAG_SLICER_COMPONENT_HTML:
                    need_write = False
        except Exception:
            need_write = True
    if need_write:
        with open(html_path, "w", encoding="utf-8") as _f:
            _f.write(_DRAG_SLICER_COMPONENT_HTML)


@st.cache_resource
def _get_drag_slicer_component():
    _ensure_drag_slicer_files()
    return components.declare_component("sar_drag_slicer_v9", path=_SLICER_COMP_DIR)


def render_top_drag_slicers(year_opts, shape_opts, color_opts, clarity_opts, sp_opts, min_cts, max_cts):
    """Render native bidirectional Click & Drag-to-Select slicers for Year, Shape, Size (Min-Max), Color, Clarity & Sales Person."""
    comp = _get_drag_slicer_component()
    default_state = {
        "year": [],
        "shape": [],
        "color": [],
        "clarity": [],
        "sales_person": [],
        "min_size": None,
        "max_size": None,
    }
    prev_state = st.session_state.get("top_drag_slicers")
    if not isinstance(prev_state, dict):
        prev_state = default_state
    else:
        prev_state = {**default_state, **prev_state}

    res = comp(
        year_opts=year_opts,
        shape_opts=shape_opts,
        color_opts=color_opts,
        clarity_opts=clarity_opts,
        sp_opts=sp_opts,
        min_cts=float(min_cts),
        max_cts=float(max_cts),
        selected=prev_state,
        default=default_state,
        key="top_drag_slicers",
    )
    return res if isinstance(res, dict) else default_state


_SORTABLE_TABLE_COMPONENT_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Didact+Gothic&family=Questrial&display=swap" />
<style>
  :root {
    --bg: #0e1117;
    --sec-bg: #161b22;
    --hdr-bg: #131720;
    --tot-bg: #222936;
    --dim-bg: #1d2534;
    --dim-hover: #253045;
    --dim-brd: rgba(148, 163, 184, 0.34);
    --row-hover: rgba(148, 163, 184, 0.09);
    --sel-row-bg: #162922;
    --sel-dim-bg: #153226;
    --sel-brd: rgba(34, 197, 94, 0.55);
    --child-bg: rgba(15, 23, 42, 0.42);
    --child-dim-bg: #161d2b;
    --child-hover: rgba(34, 197, 94, 0.08);
    --tree-line: rgba(34, 197, 94, 0.48);
    --toolbar-bg: #131924;
    --input-bg: rgba(15, 23, 42, 0.72);
    --badge-bg: rgba(148, 163, 184, 0.16);
    --badge-txt: rgba(248, 250, 252, 0.78);
    --txt: #fafafa;
    --muted: rgba(250, 250, 250, 0.50);
    --border: rgba(148, 163, 184, 0.24);
    --cell-brd: rgba(148, 163, 184, 0.14);
    --tot-brd: rgba(148, 163, 184, 0.42);
    --accent: #22c55e;
    --pos: #16a34a;
    --neg: #ef4444;
    --thead-h: 38px;
    --row-h: 34px;
    --font: "Century Gothic", "CenturyGothic", "AppleGothic", "Didact Gothic", "Questrial", sans-serif;
  }
  * {
    box-sizing: border-box;
  }
  html, body {
    margin: 0;
    padding: 0;
    background: transparent;
    color: var(--txt);
    font-family: var(--font);
    overflow: hidden;
  }
  body.protected, body.protected * {
    -webkit-user-select: none !important;
    -moz-user-select: none !important;
    -ms-user-select: none !important;
    user-select: none !important;
    -webkit-touch-callout: none !important;
    -webkit-user-drag: none !important;
  }
  body.protected input.tree-search-input {
    -webkit-user-select: text !important;
    -moz-user-select: text !important;
    -ms-user-select: text !important;
    user-select: text !important;
  }
  body.is-dragging, body.is-dragging * {
    cursor: grabbing !important;
    -webkit-user-select: none !important;
    user-select: none !important;
  }
  .tbl-shell {
    width: 100%;
    border: 1px solid var(--border);
    border-radius: 10px;
    background: var(--sec-bg);
    overflow: hidden;
  }
  .tree-toolbar {
    display: none;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 8px;
    padding: 7px 12px;
    background: var(--toolbar-bg);
    border-bottom: 1px solid var(--border);
    font-size: 9.2pt;
  }
  .tree-toolbar.visible {
    display: flex;
  }
  .tree-tb-left {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
  }
  .tree-hier-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 2px 10px;
    border-radius: 999px;
    background: rgba(22, 163, 74, 0.14);
    border: 1px solid rgba(34, 197, 94, 0.38);
    color: var(--txt);
    font-size: 9pt;
    font-weight: 700;
  }
  .tree-hier-pill svg {
    width: 13px;
    height: 13px;
    color: var(--accent);
    flex-shrink: 0;
  }
  .tree-meta-txt {
    font-size: 8.6pt;
    color: var(--muted);
    font-weight: 600;
  }
  .tree-sel-chip {
    display: none;
    align-items: center;
    gap: 6px;
    max-width: 290px;
    padding: 2px 8px 2px 9px;
    border-radius: 999px;
    background: rgba(22, 163, 74, 0.20);
    border: 1px solid rgba(34, 197, 94, 0.55);
    color: var(--txt);
    font-size: 8.4pt;
    font-weight: 700;
  }
  .tree-sel-chip.visible {
    display: inline-flex;
  }
  .tree-sel-name {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    cursor: pointer;
  }
  .tree-sel-name:hover {
    color: var(--accent);
  }
  .tree-sel-clear {
    appearance: none;
    -webkit-appearance: none;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 15px;
    height: 15px;
    padding: 0;
    border-radius: 999px;
    border: none;
    background: rgba(239, 68, 68, 0.22);
    color: #f87171;
    cursor: pointer;
    flex-shrink: 0;
  }
  .tree-sel-clear:hover {
    background: rgba(239, 68, 68, 0.38);
    color: #ffffff;
  }
  .tree-reset-child-btn {
    appearance: none;
    -webkit-appearance: none;
    display: none;
    align-items: center;
    gap: 4px;
    padding: 2px 9px;
    border-radius: 999px;
    border: 1px solid rgba(245, 158, 11, 0.55);
    background: rgba(245, 158, 11, 0.16);
    color: #f59e0b;
    font-family: var(--font);
    font-size: 8.2pt;
    font-weight: 700;
    line-height: 1.35;
    cursor: pointer;
    white-space: nowrap;
  }
  .tree-reset-child-btn.visible {
    display: inline-flex;
  }
  .tree-reset-child-btn:hover {
    background: rgba(245, 158, 11, 0.30);
  }
  .tree-tb-right {
    display: inline-flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px;
  }
  .tree-search-wrap {
    position: relative;
    display: inline-flex;
    align-items: center;
  }
  .tree-search-ico {
    position: absolute;
    left: 8px;
    pointer-events: none;
    color: var(--muted);
    display: inline-flex;
    align-items: center;
  }
  .tree-search-ico svg {
    width: 12px;
    height: 12px;
    display: block;
  }
  .tree-search-input {
    width: 190px;
    height: 26px;
    padding: 2px 24px 2px 26px;
    border-radius: 6px;
    border: 1px solid var(--dim-brd);
    background: var(--input-bg);
    color: var(--txt);
    font-family: var(--font);
    font-size: 8.6pt;
    font-weight: 600;
    outline: none;
  }
  .tree-search-input:focus {
    border-color: var(--accent);
    box-shadow: 0 0 0 2px rgba(34, 197, 94, 0.20);
  }
  .tree-search-input::placeholder {
    color: var(--muted);
    font-weight: 500;
  }
  .tree-search-clear {
    position: absolute;
    right: 5px;
    appearance: none;
    -webkit-appearance: none;
    display: none;
    align-items: center;
    justify-content: center;
    width: 16px;
    height: 16px;
    padding: 0;
    border: none;
    border-radius: 999px;
    background: rgba(148, 163, 184, 0.24);
    color: var(--txt);
    cursor: pointer;
  }
  .tree-search-clear.visible {
    display: inline-flex;
  }
  .tree-search-clear:hover {
    background: rgba(239, 68, 68, 0.30);
    color: #ef4444;
  }
  .tree-act-btn {
    appearance: none;
    -webkit-appearance: none;
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 3px 10px;
    border-radius: 6px;
    border: 1px solid var(--dim-brd);
    background: var(--dim-bg);
    color: var(--txt);
    font-family: var(--font);
    font-size: 8.5pt;
    font-weight: 700;
    cursor: pointer;
    line-height: 1.3;
    white-space: nowrap;
  }
  .tree-act-btn:hover {
    border-color: var(--accent);
    background: rgba(22, 163, 74, 0.16);
    color: var(--accent);
  }
  .tree-act-btn svg {
    width: 12px;
    height: 12px;
    display: block;
  }
  .tbl-wrap {
    width: 100%;
    overflow: auto;
    background: var(--sec-bg);
    position: relative;
    will-change: scroll-position;
  }
  table.stbl {
    width: 100%;
    border-collapse: separate;
    border-spacing: 0;
    font-family: var(--font);
    font-size: 10pt;
    font-weight: 400;
    line-height: 1.35;
    color: var(--txt);
    font-variant-numeric: tabular-nums;
    -webkit-font-smoothing: antialiased;
  }
  table.stbl.tree-fixed {
    table-layout: fixed;
    min-width: 1120px;
  }
  table.stbl thead th {
    position: sticky;
    top: 0;
    z-index: 10;
    background: var(--hdr-bg);
    color: var(--txt);
    font-weight: 700;
    text-align: center !important;
    padding: 9px 10px;
    border-bottom: 2px solid var(--border);
    border-right: 1px solid var(--cell-brd);
    white-space: nowrap;
    cursor: pointer;
    user-select: none;
    -webkit-user-select: none;
  }
  table.stbl thead th:first-child {
    left: 0;
    z-index: 12;
    border-right: 1.5px solid var(--dim-brd);
  }
  table.stbl thead th:last-child,
  table.stbl tbody td:last-child,
  table.stbl tfoot td:last-child {
    border-right: none;
  }
  table.stbl thead th:hover {
    background: var(--tot-bg);
  }
  table.stbl thead th.sorted {
    color: var(--accent);
  }
  .th-inner {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 5px;
    width: 100%;
  }
  .sort-ico {
    display: inline-flex;
    align-items: center;
    opacity: 0.45;
    font-size: 9pt;
    line-height: 1;
  }
  table.stbl thead th:hover .sort-ico {
    opacity: 0.80;
  }
  table.stbl thead th.sorted .sort-ico {
    opacity: 1;
    color: var(--accent);
  }
  .reset-ord-btn {
    appearance: none;
    -webkit-appearance: none;
    display: inline-flex;
    align-items: center;
    gap: 3px;
    margin-left: 6px;
    padding: 2px 8px;
    border-radius: 999px;
    border: 1px solid rgba(34, 197, 94, 0.55);
    background: rgba(22, 163, 74, 0.18);
    color: var(--accent);
    font-family: var(--font);
    font-size: 8pt;
    font-weight: 700;
    line-height: 1.3;
    cursor: pointer;
    white-space: nowrap;
  }
  .reset-ord-btn:hover {
    background: rgba(22, 163, 74, 0.32);
  }
  table.stbl tbody tr:not(.v-spacer) {
    height: var(--row-h);
  }
  table.stbl tbody tr.v-spacer td {
    padding: 0 !important;
    border: none !important;
    background: transparent !important;
    pointer-events: none;
  }
  table.stbl tbody td {
    padding: 0 11px;
    height: var(--row-h);
    border-bottom: 1px solid var(--cell-brd);
    border-right: 1px solid var(--cell-brd);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  table.stbl tbody td:first-child {
    position: sticky;
    left: 0;
    z-index: 2;
    font-weight: 700;
    background: var(--dim-bg);
    border-right: 1.5px solid var(--dim-brd);
    cursor: grab;
    touch-action: none;
    user-select: none;
    -webkit-user-select: none;
  }
  table.stbl tbody td:first-child:active {
    cursor: grabbing;
  }
  table.stbl tbody tr.tree-parent td {
    font-weight: 600;
  }
  table.stbl tbody tr.tree-parent td:first-child {
    font-weight: 700;
    cursor: pointer;
  }
  table.stbl tbody tr.tree-parent.is-open td:first-child {
    box-shadow: inset 3px 0 0 0 var(--accent);
  }
  table.stbl tbody tr.tree-parent.is-selected td {
    background: var(--sel-row-bg) !important;
    border-bottom: 1.5px solid var(--sel-brd);
    font-weight: 700;
  }
  table.stbl tbody tr.tree-parent.is-selected td:first-child {
    background: var(--sel-dim-bg) !important;
    box-shadow: inset 3.5px 0 0 0 var(--accent);
  }
  table.stbl tbody tr.tree-parent.is-selected.is-open td {
    position: sticky;
    top: var(--thead-h);
    z-index: 5;
  }
  table.stbl tbody tr.tree-parent.is-selected.is-open td:first-child {
    position: sticky;
    left: 0;
    top: var(--thead-h);
    z-index: 7;
  }
  table.stbl tbody tr.tree-child td {
    background: var(--child-bg);
    font-size: 9.5pt;
    font-weight: 400;
  }
  table.stbl tbody tr.tree-child td:first-child {
    background: var(--child-dim-bg);
    padding-left: 26px;
    font-weight: 600;
    cursor: grab;
    touch-action: none;
    user-select: none;
    -webkit-user-select: none;
    box-shadow: inset 3px 0 0 0 var(--tree-line);
  }
  table.stbl tbody tr.tree-child td:first-child:active {
    cursor: grabbing;
  }
  table.stbl tbody tr.tree-child:hover td {
    background: var(--child-hover);
  }
  table.stbl tbody tr.tree-child:hover td:first-child {
    background: var(--dim-bg);
  }
  .dim-wrap {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    width: 100%;
    min-width: 0;
  }
  .dim-txt {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    min-width: 0;
  }
  .tree-toggle-btn {
    appearance: none;
    -webkit-appearance: none;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 20px;
    height: 20px;
    padding: 0;
    border-radius: 5px;
    border: 1px solid rgba(148, 163, 184, 0.30);
    background: rgba(148, 163, 184, 0.10);
    color: var(--txt);
    cursor: pointer;
    flex-shrink: 0;
    font-size: 9.5pt;
    line-height: 1;
  }
  .tree-toggle-btn:hover {
    border-color: var(--accent);
    background: rgba(22, 163, 74, 0.20);
    color: var(--accent);
  }
  .tree-toggle-btn.open {
    border-color: rgba(34, 197, 94, 0.55);
    background: rgba(22, 163, 74, 0.18);
    color: var(--accent);
  }
  .chev {
    display: inline-block;
    transition: transform 0.1s ease;
    transform-origin: center;
  }
  .tree-toggle-btn.open .chev {
    transform: rotate(90deg);
  }
  .tree-cnt-badge {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    margin-left: 2px;
    padding: 0 6px;
    min-width: 20px;
    height: 17px;
    border-radius: 999px;
    background: var(--badge-bg);
    color: var(--badge-txt);
    font-size: 7.8pt;
    font-weight: 700;
    line-height: 1;
    flex-shrink: 0;
  }
  .child-branch {
    display: inline-flex;
    align-items: center;
    color: var(--accent);
    opacity: 0.72;
    font-size: 9pt;
    margin-right: 1px;
    flex-shrink: 0;
  }
  .drag-grip {
    display: inline-flex;
    align-items: center;
    color: var(--muted);
    opacity: 0.52;
    font-size: 9.5pt;
    letter-spacing: -2.5px;
    padding-right: 2px;
    line-height: 1;
    flex-shrink: 0;
    cursor: grab;
  }
  table.stbl tbody tr:hover .drag-grip {
    opacity: 1;
    color: var(--accent);
  }
  table.stbl tbody tr:not(.tree-child):not(.is-selected):not(.v-spacer):hover td {
    background: var(--row-hover);
  }
  table.stbl tbody tr:not(.tree-child):not(.is-selected):not(.v-spacer):hover td:first-child {
    background: var(--dim-hover);
  }
  table.stbl tbody tr.row-dragging td {
    opacity: 0.38;
  }
  table.stbl tbody tr.drop-above td {
    box-shadow: inset 0 2.5px 0 0 var(--accent);
  }
  table.stbl tbody tr.drop-below td {
    box-shadow: inset 0 -2.5px 0 0 var(--accent);
  }
  table.stbl tfoot td {
    position: sticky;
    bottom: 0;
    z-index: 9;
    background: var(--tot-bg);
    font-weight: 700;
    padding: 8px 11px;
    border-top: 2px solid var(--tot-brd);
    border-right: 1px solid var(--cell-brd);
    white-space: nowrap;
  }
  table.stbl tfoot td:first-child {
    left: 0;
    z-index: 11;
    font-weight: 700;
    border-right: 1.5px solid var(--dim-brd);
  }
  .drag-ghost {
    position: fixed;
    z-index: 9999;
    pointer-events: none;
    display: none;
    padding: 5px 12px;
    border-radius: 7px;
    background: var(--dim-hover);
    color: var(--txt);
    border: 1.5px solid var(--accent);
    box-shadow: 0 6px 18px rgba(0, 0, 0, 0.35);
    font-family: var(--font);
    font-size: 9.5pt;
    font-weight: 700;
    white-space: nowrap;
    transform: translate(12px, -50%);
  }
  .al-center {
    text-align: center;
  }
  .al-left {
    text-align: left;
  }
  .al-right {
    text-align: right;
  }
  .v-pos {
    color: var(--pos) !important;
    font-weight: 600;
  }
  .v-neg {
    color: var(--neg) !important;
    font-weight: 600;
  }
  table.stbl tfoot td.v-pos,
  table.stbl tfoot td.v-neg {
    font-weight: 700;
  }
</style>
</head>
<body>
<div class="tbl-shell" id="tblShell">
  <div class="tree-toolbar" id="treeToolbar">
    <div class="tree-tb-left">
      <span class="tree-hier-pill" id="treeHierPill"></span>
      <span class="tree-meta-txt" id="treeMetaTxt"></span>
      <span class="tree-sel-chip" id="treeSelChip">
        <span class="tree-sel-name" id="treeSelName" title="Click to jump to selected customer"></span>
        <button type="button" class="tree-sel-clear" id="btnClearSel" title="Unpin selected customer">&#10005;</button>
      </span>
      <button type="button" class="tree-reset-child-btn" id="btnResetChildOrder" title="Reset manual child row sort order to default"></button>
    </div>
    <div class="tree-tb-right">
      <span class="tree-search-wrap">
        <span class="tree-search-ico"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg></span>
        <input type="text" class="tree-search-input" id="treeSearchInput" placeholder="Search Customer..." autocomplete="off" />
        <button type="button" class="tree-search-clear" id="btnClearSearch" title="Clear search">&#10005;</button>
      </span>
      <button type="button" class="tree-act-btn" id="btnExpandAll" title="Expand all visible rows">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="m7 10 5 5 5-5"/><path d="m7 5 5 5 5-5"/></svg>
        Expand All
      </button>
      <button type="button" class="tree-act-btn" id="btnCollapseAll" title="Collapse all rows">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="m17 14-5-5-5 5"/><path d="m17 19-5-5-5 5"/></svg>
        Collapse All
      </button>
    </div>
  </div>
  <div class="tbl-wrap" id="tblWrap">
    <table class="stbl" id="stbl">
      <colgroup id="tblColgroup"></colgroup>
      <thead id="tblHead"></thead>
      <tbody id="tblBody"></tbody>
      <tfoot id="tblFoot"></tfoot>
    </table>
  </div>
</div>
<div class="drag-ghost" id="dragGhost"></div>

<script>
(function() {
  function sendToStreamlit(type, data) {
    window.parent.postMessage(
      Object.assign({ isStreamlitMessage: true, type: type }, data || {}),
      "*"
    );
  }

  const ROW_H = 34;
  const OVERSCAN = 16;

  const toolbarEl = document.getElementById("treeToolbar");
  const hierPillEl = document.getElementById("treeHierPill");
  const metaTxtEl = document.getElementById("treeMetaTxt");
  const selChipEl = document.getElementById("treeSelChip");
  const selNameEl = document.getElementById("treeSelName");
  const btnClearSel = document.getElementById("btnClearSel");
  const btnResetChildOrder = document.getElementById("btnResetChildOrder");
  const searchInput = document.getElementById("treeSearchInput");
  const btnClearSearch = document.getElementById("btnClearSearch");
  const btnExpandAll = document.getElementById("btnExpandAll");
  const btnCollapseAll = document.getElementById("btnCollapseAll");
  const wrapEl = document.getElementById("tblWrap");
  const tblEl = document.getElementById("stbl");
  const colgroupEl = document.getElementById("tblColgroup");
  const headEl = document.getElementById("tblHead");
  const bodyEl = document.getElementById("tblBody");
  const footEl = document.getElementById("tblFoot");
  const ghostEl = document.getElementById("dragGhost");

  // Fast pre-compiled US number formatters (used ONLY for the ~50 visible DOM rows!)
  const NF_INT = new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 });
  const NF_DEC2 = new Intl.NumberFormat("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

  function fmtInt(v) { return NF_INT.format(Math.round(v)); }
  function fmtDec(v) { return NF_DEC2.format(v); }
  function fmtUsd(v) { return v < 0 ? ("-$" + NF_DEC2.format(-v)) : ("$" + NF_DEC2.format(v)); }
  function fmtPct(v) { return (v >= 0 ? "+" : "-") + NF_DEC2.format(Math.abs(v)) + "%"; }

  let columns = [];
  let origRows = [];
  let treeData = null;       // Parsed compact columnar object
  let lastTreeJson = null;
  let visibleParentOrder = []; // Indices into treeData (0..P-1) after search + sort/customOrder
  let flatItems = [];          // Virtualized flat rows for instant O(1) window render
  let selFlatIdx = -1;
  let isTreeMode = false;
  let treeParentLbl = "Customer Name";
  let treeChildLbl = "";
  let prevChildLbl = null;
  let totalRow = null;
  let maxHeight = 430;
  let isProtected = false;
  let tableId = "";
  let prevTableId = null;
  let sortState = { colIdx: -1, dir: 0 };
  let customOrder = null;      // Manual order for parent rows (or flat rows)
  let childCustomOrder = null; // Manual order for child rows of current treeChildLbl
  let expandedKeys = new Set();
  let selectedKey = null;
  let searchQuery = "";
  let lastSentJson = "";
  let lastFrameH = 0;
  let dragCtx = null;
  let scrollRaf = 0;
  let lastWinStart = -1;
  let lastWinEnd = -1;
  let lastWinClone = false;

  function escapeHtml(s) {
    return String(s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function rowKey(row) {
    return row && row[0] && row[0].t !== undefined && row[0].t !== null ? String(row[0].t) : "";
  }

  function orderStorageKey(tid) {
    return "sar_pivot_order_" + String(tid || "");
  }

  function childOrderStorageKey(tid, cLbl) {
    return "sar_child_order_" + String(tid || "") + "_" + String(cLbl || "");
  }

  function treeStateStorageKey(tid) {
    return "sar_tree_state_" + String(tid || "");
  }

  function loadStoredOrder(tid) {
    try {
      const raw = window.localStorage.getItem(orderStorageKey(tid));
      if (!raw) return null;
      const parsed = JSON.parse(raw);
      return Array.isArray(parsed) && parsed.length > 0 ? parsed : null;
    } catch (e) {
      return null;
    }
  }

  function saveStoredOrder(tid, orderArr) {
    try {
      if (Array.isArray(orderArr) && orderArr.length > 0) {
        window.localStorage.setItem(orderStorageKey(tid), JSON.stringify(orderArr));
      } else {
        window.localStorage.removeItem(orderStorageKey(tid));
      }
    } catch (e) {}
  }

  function loadStoredChildOrder(tid, cLbl) {
    if (!cLbl) return null;
    try {
      const raw = window.localStorage.getItem(childOrderStorageKey(tid, cLbl));
      if (!raw) return null;
      const parsed = JSON.parse(raw);
      return Array.isArray(parsed) && parsed.length > 0 ? parsed.map(String) : null;
    } catch (e) {
      return null;
    }
  }

  function saveStoredChildOrder(tid, cLbl, orderArr) {
    if (!cLbl) return;
    try {
      if (Array.isArray(orderArr) && orderArr.length > 0) {
        window.localStorage.setItem(childOrderStorageKey(tid, cLbl), JSON.stringify(orderArr));
      } else {
        window.localStorage.removeItem(childOrderStorageKey(tid, cLbl));
      }
    } catch (e) {}
  }

  function loadStoredTreeState(tid) {
    try {
      const raw = window.localStorage.getItem(treeStateStorageKey(tid));
      if (!raw) return { expanded: [], selected: null };
      const parsed = JSON.parse(raw);
      return {
        expanded: Array.isArray(parsed.expanded) ? parsed.expanded.map(String) : [],
        selected: parsed.selected ? String(parsed.selected) : null
      };
    } catch (e) {
      return { expanded: [], selected: null };
    }
  }

  function saveStoredTreeState() {
    if (!isTreeMode || !tableId) return;
    try {
      const arr = Array.from(expandedKeys);
      if (arr.length === 0 && !selectedKey) {
        window.localStorage.removeItem(treeStateStorageKey(tableId));
      } else {
        window.localStorage.setItem(
          treeStateStorageKey(tableId),
          JSON.stringify({ expanded: arr, selected: selectedKey })
        );
      }
    } catch (e) {}
  }

  function emitOrderToStreamlit(parentOrderArr, childOrderArr) {
    const payload = {
      table_id: tableId,
      order: Array.isArray(parentOrderArr) ? parentOrderArr.slice() : []
    };
    if (isTreeMode) {
      payload.child_dim = treeChildLbl;
      payload.child_order = Array.isArray(childOrderArr) ? childOrderArr.slice() : [];
    }
    const s = JSON.stringify(payload);
    if (s === lastSentJson) return;
    lastSentJson = s;
    sendToStreamlit("streamlit:setComponentValue", {
      value: payload,
      dataType: "json"
    });
  }

  function applyTheme(theme) {
    if (!theme) return;
    const root = document.documentElement;
    const isLight = theme.base === "light";
    if (theme.backgroundColor) root.style.setProperty("--bg", theme.backgroundColor);
    if (theme.secondaryBackgroundColor) root.style.setProperty("--sec-bg", theme.secondaryBackgroundColor);
    if (theme.textColor) root.style.setProperty("--txt", theme.textColor);
    root.style.setProperty("--font", '"Century Gothic", "CenturyGothic", "AppleGothic", "Didact Gothic", "Questrial", sans-serif');
    if (isLight) {
      root.style.setProperty("--sec-bg", "#ffffff");
      root.style.setProperty("--hdr-bg", "#f1f5f9");
      root.style.setProperty("--tot-bg", "#e2e8f0");
      root.style.setProperty("--dim-bg", "#eef2f7");
      root.style.setProperty("--dim-hover", "#e2e8f0");
      root.style.setProperty("--dim-brd", "rgba(15, 23, 42, 0.20)");
      root.style.setProperty("--row-hover", "rgba(15, 23, 42, 0.04)");
      root.style.setProperty("--sel-row-bg", "#ecfdf5");
      root.style.setProperty("--sel-dim-bg", "#d1fae5");
      root.style.setProperty("--sel-brd", "rgba(22, 163, 74, 0.45)");
      root.style.setProperty("--child-bg", "#f8fafc");
      root.style.setProperty("--child-dim-bg", "#f4f7fb");
      root.style.setProperty("--child-hover", "rgba(22, 163, 74, 0.07)");
      root.style.setProperty("--tree-line", "rgba(22, 163, 74, 0.45)");
      root.style.setProperty("--toolbar-bg", "#f8fafc");
      root.style.setProperty("--input-bg", "#ffffff");
      root.style.setProperty("--badge-bg", "rgba(15, 23, 42, 0.08)");
      root.style.setProperty("--badge-txt", "rgba(15, 23, 42, 0.72)");
      root.style.setProperty("--muted", "rgba(15, 23, 42, 0.50)");
      root.style.setProperty("--border", "rgba(15, 23, 42, 0.16)");
      root.style.setProperty("--cell-brd", "rgba(15, 23, 42, 0.08)");
      root.style.setProperty("--tot-brd", "rgba(15, 23, 42, 0.28)");
      root.style.setProperty("--accent", "#16a34a");
      root.style.setProperty("--pos", "#15803d");
      root.style.setProperty("--neg", "#dc2626");
    } else {
      root.style.setProperty("--sec-bg", theme.secondaryBackgroundColor || "#161b22");
      root.style.setProperty("--hdr-bg", theme.backgroundColor || "#0e1117");
      root.style.setProperty("--tot-bg", "#232a36");
      root.style.setProperty("--dim-bg", "#1d2534");
      root.style.setProperty("--dim-hover", "#263247");
      root.style.setProperty("--dim-brd", "rgba(148, 163, 184, 0.34)");
      root.style.setProperty("--row-hover", "rgba(148, 163, 184, 0.09)");
      root.style.setProperty("--sel-row-bg", "#162922");
      root.style.setProperty("--sel-dim-bg", "#153226");
      root.style.setProperty("--sel-brd", "rgba(34, 197, 94, 0.55)");
      root.style.setProperty("--child-bg", "rgba(15, 23, 42, 0.45)");
      root.style.setProperty("--child-dim-bg", "#151c29");
      root.style.setProperty("--child-hover", "rgba(34, 197, 94, 0.09)");
      root.style.setProperty("--tree-line", "rgba(34, 197, 94, 0.52)");
      root.style.setProperty("--toolbar-bg", "#131924");
      root.style.setProperty("--input-bg", "rgba(15, 23, 42, 0.72)");
      root.style.setProperty("--badge-bg", "rgba(148, 163, 184, 0.17)");
      root.style.setProperty("--badge-txt", "rgba(248, 250, 252, 0.80)");
      root.style.setProperty("--muted", "rgba(250, 250, 250, 0.50)");
      root.style.setProperty("--border", "rgba(148, 163, 184, 0.26)");
      root.style.setProperty("--cell-brd", "rgba(148, 163, 184, 0.13)");
      root.style.setProperty("--tot-brd", "rgba(148, 163, 184, 0.42)");
      root.style.setProperty("--accent", "#22c55e");
      root.style.setProperty("--pos", "#22c55e");
      root.style.setProperty("--neg", "#f87171");
    }
  }

  function syncTheadHeight() {
    if (!headEl) return 38;
    const h = Math.ceil(headEl.getBoundingClientRect().height || 0);
    if (h > 10) {
      document.documentElement.style.setProperty("--thead-h", h + "px");
      return h;
    }
    return 38;
  }

  function updateHeight() {
    if (!wrapEl) return;
    const theadH = syncTheadHeight();
    const tbH = (isTreeMode && toolbarEl) ? Math.ceil(toolbarEl.getBoundingClientRect().height || 0) : 0;
    const wrapMax = Math.max(120, maxHeight - tbH);
    wrapEl.style.maxHeight = wrapMax + "px";

    let naturalTblH;
    if (isTreeMode) {
      const footH = (footEl && footEl.rows && footEl.rows.length) ? 38 : 0;
      naturalTblH = theadH + flatItems.length * ROW_H + footH + 4;
    } else {
      naturalTblH = tblEl ? Math.ceil(tblEl.getBoundingClientRect().height) + 2 : 120;
    }
    const h = Math.min(maxHeight + 4, Math.max(76, tbH + naturalTblH + 4));
    if (Math.abs(h - lastFrameH) >= 1) {
      lastFrameH = h;
      sendToStreamlit("streamlit:setFrameHeight", { height: h });
    }
  }

  // --- Columnar Tree Helpers (O(1) metric access, ZERO object bloat!) ---
  function getParentMetric(td, pi, ci) {
    if (ci === 0) return td.p_lbl[pi];
    if (ci === 1) return td.p_pcs[pi];
    if (ci === 2) return td.p_cts[pi];
    if (ci === 3) return td.p_cost[pi];
    if (ci === 4) return td.p_sold[pi];
    if (ci === 5) return td.p_pl[pi];
    if (ci === 6) return td.p_age[pi];
    if (ci === 7) {
      const ct = td.p_cts[pi];
      return ct > 0 ? td.p_sold[pi] / ct : 0;
    }
    if (ci === 8) {
      const co = td.p_cost[pi];
      return co > 0 ? (td.p_pl[pi] / co) * 100 : 0;
    }
    return 0;
  }

  function getChildMetric(td, k, ci) {
    if (ci === 0) return td.c_lbl[td.c_id[k]];
    if (ci === 1) return td.c_pcs[k];
    if (ci === 2) return td.c_cts[k];
    if (ci === 3) return td.c_cost[k];
    if (ci === 4) return td.c_sold[k];
    if (ci === 5) return td.c_pl[k];
    if (ci === 6) return td.c_age[k];
    if (ci === 7) {
      const ct = td.c_cts[k];
      return ct > 0 ? td.c_sold[k] / ct : 0;
    }
    if (ci === 8) {
      const co = td.c_cost[k];
      return co > 0 ? (td.c_pl[k] / co) * 100 : 0;
    }
    return 0;
  }

  function rebuildTreeModel() {
    if (!isTreeMode || !treeData) {
      visibleParentOrder = [];
      flatItems = [];
      selFlatIdx = -1;
      return;
    }
    const td = treeData;
    const nP = td.p_lbl.length;
    const q = (searchQuery || "").trim().toLowerCase();

    const pIdxs = [];
    for (let i = 0; i < nP; i++) {
      if (!q || td.p_lbl[i].toLowerCase().indexOf(q) >= 0) {
        pIdxs.push(i);
      }
    }

    const hasSort = sortState.colIdx >= 0 && sortState.dir !== 0 && sortState.colIdx < columns.length;
    if (hasSort) {
      const ci = sortState.colIdx;
      const dir = sortState.dir;
      const isNum = ci > 0;
      pIdxs.sort(function(a, b) {
        let cmp = 0;
        if (isNum) {
          const na = getParentMetric(td, a, ci);
          const nb = getParentMetric(td, b, ci);
          cmp = na < nb ? -1 : (na > nb ? 1 : 0);
        } else {
          cmp = td.p_lbl[a].localeCompare(td.p_lbl[b], undefined, { numeric: true, sensitivity: "base" });
        }
        return cmp !== 0 ? cmp * dir : (a - b);
      });
    } else if (Array.isArray(customOrder) && customOrder.length > 0) {
      const rankMap = new Map();
      for (let i = 0; i < customOrder.length; i++) {
        if (!rankMap.has(customOrder[i])) rankMap.set(customOrder[i], i);
      }
      pIdxs.sort(function(a, b) {
        const ra = rankMap.has(td.p_lbl[a]) ? rankMap.get(td.p_lbl[a]) : 1000000 + a;
        const rb = rankMap.has(td.p_lbl[b]) ? rankMap.get(td.p_lbl[b]) : 1000000 + b;
        return ra - rb;
      });
    }

    visibleParentOrder = pIdxs;

    // Precompute O(1) child manual order rank map for current dimension
    let childRankMap = null;
    if (!hasSort && Array.isArray(childCustomOrder) && childCustomOrder.length > 0) {
      childRankMap = new Map();
      for (let i = 0; i < childCustomOrder.length; i++) {
        if (!childRankMap.has(childCustomOrder[i])) childRankMap.set(childCustomOrder[i], i);
      }
    }

    // Build flat display items (only expanded parents contribute child items)
    const items = [];
    let foundSelIdx = -1;
    const off = td.ch_off;

    for (let r = 0; r < pIdxs.length; r++) {
      const pi = pIdxs[r];
      const key = td.p_lbl[pi];
      const isOpen = expandedKeys.has(key);
      const isSel = (selectedKey === key);
      const chStart = off[pi];
      const chEnd = off[pi + 1];
      const chLen = chEnd - chStart;

      if (isSel) foundSelIdx = items.length;
      items.push({ t: 0, pi: pi, r: r, key: key, open: isOpen, sel: isSel, chLen: chLen });

      if (isOpen && chLen > 0) {
        if (hasSort && chLen > 1) {
          const ci = sortState.colIdx;
          const dir = sortState.dir;
          const isNum = ci > 0;
          const cIdxs = new Array(chLen);
          for (let j = 0; j < chLen; j++) cIdxs[j] = chStart + j;
          cIdxs.sort(function(a, b) {
            let cmp = 0;
            if (isNum) {
              const na = getChildMetric(td, a, ci);
              const nb = getChildMetric(td, b, ci);
              cmp = na < nb ? -1 : (na > nb ? 1 : 0);
            } else {
              cmp = td.c_lbl[td.c_id[a]].localeCompare(td.c_lbl[td.c_id[b]], undefined, { numeric: true, sensitivity: "base" });
            }
            return cmp !== 0 ? cmp * dir : (a - b);
          });
          for (let j = 0; j < chLen; j++) {
            items.push({ t: 1, k: cIdxs[j], ci: j, pKey: key, chLen: chLen, last: j === chLen - 1 });
          }
        } else if (childRankMap && chLen > 1) {
          const cIdxs = new Array(chLen);
          for (let j = 0; j < chLen; j++) cIdxs[j] = chStart + j;
          cIdxs.sort(function(a, b) {
            const la = td.c_lbl[td.c_id[a]];
            const lb = td.c_lbl[td.c_id[b]];
            const ra = childRankMap.has(la) ? childRankMap.get(la) : 1000000 + a;
            const rb = childRankMap.has(lb) ? childRankMap.get(lb) : 1000000 + b;
            return ra - rb;
          });
          for (let j = 0; j < chLen; j++) {
            items.push({ t: 1, k: cIdxs[j], ci: j, pKey: key, chLen: chLen, last: j === chLen - 1 });
          }
        } else {
          for (let k = chStart; k < chEnd; k++) {
            items.push({ t: 1, k: k, ci: k - chStart, pKey: key, chLen: chLen, last: k === chEnd - 1 });
          }
        }
      }
    }

    flatItems = items;
    selFlatIdx = foundSelIdx;
    lastWinStart = -1;
    lastWinEnd = -1;
  }

  // Exact O(1) mathematical anchor capture/restore (ZERO layout reflow!)
  function findFlatIndexByKey(k) {
    if (!k) return -1;
    for (let i = 0; i < flatItems.length; i++) {
      if (flatItems[i].t === 0 && flatItems[i].key === k) return i;
    }
    return -1;
  }

  function captureVirtualAnchor(anchorKey) {
    if (!isTreeMode || !anchorKey || !wrapEl) return null;
    const idx = findFlatIndexByKey(anchorKey);
    if (idx < 0) return { key: anchorKey, found: false, viewOffset: 0 };
    const viewOffset = idx * ROW_H - wrapEl.scrollTop;
    const viewH = Math.max(120, wrapEl.clientHeight || (maxHeight - 90));
    return { key: anchorKey, found: true, viewOffset: viewOffset, viewH: viewH };
  }

  function restoreVirtualAnchor(anchor, scrollIfHidden) {
    if (!isTreeMode || !anchor || !anchor.key || !wrapEl) return;
    const newIdx = findFlatIndexByKey(anchor.key);
    if (newIdx < 0) return;
    const newY = newIdx * ROW_H;
    if (anchor.found && anchor.viewOffset >= -ROW_H && anchor.viewOffset <= anchor.viewH - ROW_H) {
      wrapEl.scrollTop = Math.max(0, Math.round(newY - anchor.viewOffset));
    } else if (scrollIfHidden) {
      wrapEl.scrollTop = Math.max(0, newY);
    }
  }

  function scrollSelectedToTop() {
    if (!isTreeMode || !selectedKey || !wrapEl) return;
    const idx = findFlatIndexByKey(selectedKey);
    if (idx < 0) return;
    wrapEl.scrollTop = Math.max(0, idx * ROW_H);
    renderVirtualWindow(true);
  }

  function renderColgroup() {
    if (!colgroupEl) return;
    if (!isTreeMode) {
      tblEl.classList.remove("tree-fixed");
      colgroupEl.innerHTML = "";
      return;
    }
    tblEl.classList.add("tree-fixed");
    const numWidths = ["84px", "96px", "134px", "134px", "124px", "88px", "108px", "88px"];
    let html = '<col style="width:auto;min-width:280px;" />';
    for (let i = 1; i < columns.length; i++) {
      const w = numWidths[i - 1] || "110px";
      html += '<col style="width:' + w + ';" />';
    }
    colgroupEl.innerHTML = html;
  }

  function renderToolbar() {
    if (!toolbarEl) return;
    toolbarEl.classList.toggle("visible", isTreeMode);
    if (!isTreeMode || !treeData) return;
    const totalParents = treeData.p_lbl.length;
    const shownParents = visibleParentOrder.length;
    hierPillEl.innerHTML =
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">' +
      '<path d="M3 6h6"/><path d="M6 6v12h4"/><path d="M6 12h4"/><rect x="10" y="9" width="11" height="6" rx="1.5"/><rect x="10" y="16" width="11" height="5" rx="1.5"/></svg>' +
      '<span>' + escapeHtml(treeParentLbl) + " &#8250; " + escapeHtml(treeChildLbl) + "</span>";

    if ((searchQuery || "").trim()) {
      metaTxtEl.textContent = shownParents + " / " + totalParents + " matching";
    } else {
      metaTxtEl.textContent = totalParents + " " + treeParentLbl + (totalParents === 1 ? "" : "s");
    }

    if (searchInput) searchInput.placeholder = "Search " + treeParentLbl + "...";
    if (btnClearSearch) btnClearSearch.classList.toggle("visible", Boolean((searchQuery || "").length > 0));
    if (selChipEl && selNameEl) {
      if (selectedKey) {
        selNameEl.textContent = "Pinned: " + selectedKey;
        selChipEl.classList.add("visible");
      } else {
        selChipEl.classList.remove("visible");
      }
    }
    if (btnResetChildOrder) {
      const hasChildManual = Array.isArray(childCustomOrder) && childCustomOrder.length > 0 && sortState.dir === 0;
      btnResetChildOrder.classList.toggle("visible", hasChildManual);
      if (hasChildManual) {
        btnResetChildOrder.innerHTML = "&#8634; Reset " + escapeHtml(treeChildLbl) + " Order";
      }
    }
  }

  function renderHeader() {
    const hasManual = Array.isArray(customOrder) && customOrder.length > 0 && sortState.dir === 0;
    const parts = ["<tr>"];
    for (let i = 0; i < columns.length; i++) {
      const col = columns[i];
      const isSorted = sortState.colIdx === i && sortState.dir !== 0;
      const ico = isSorted ? (sortState.dir === -1 ? "&#8595;" : "&#8593;") : "&#8597;";
      const cls = "al-center" + (isSorted ? " sorted" : "");
      const resetHtml = (i === 0 && hasManual)
        ? '<button type="button" class="reset-ord-btn" id="btnResetOrder" title="Reset manual row order to default">&#8634; Reset</button>'
        : "";
      parts.push(
        '<th class="' + cls + '" data-col="' + i + '" title="Click to sort (Drag first column rows to reorder manually)">' +
        '<span class="th-inner">' + escapeHtml(col.name) + '<span class="sort-ico">' + ico + "</span>" + resetHtml + "</span></th>"
      );
    }
    parts.push("</tr>");
    headEl.innerHTML = parts.join("");
  }

  function buildParentRowHtml(it) {
    const td = treeData;
    const pi = it.pi;
    const pcs = td.p_pcs[pi];
    const cts = td.p_cts[pi];
    const cost = td.p_cost[pi];
    const sold = td.p_sold[pi];
    const pl = td.p_pl[pi];
    const age = td.p_age[pi];
    const avgCt = cts > 0 ? sold / cts : 0;
    const plPct = cost > 0 ? (pl / cost) * 100 : 0;
    const plCls = pl > 0 ? " v-pos" : (pl < 0 ? " v-neg" : "");
    const pctCls = plPct > 0 ? " v-pos" : (plPct < 0 ? " v-neg" : "");
    const safeKey = escapeHtml(it.key);
    const trCls = "tree-parent" + (it.open ? " is-open" : "") + (it.sel ? " is-selected" : "");
    const btnCls = "tree-toggle-btn" + (it.open ? " open" : "");

    return (
      '<tr class="' + trCls + '" data-row-idx="' + it.r + '" data-row-key="' + safeKey + '">' +
      '<td class="al-left" data-drag-cell="1" title="' + safeKey + ' (Click to expand · Drag to reorder)">' +
      '<span class="dim-wrap"><span class="drag-grip" aria-hidden="true">&#8942;&#8942;</span>' +
      '<button type="button" class="' + btnCls + '" data-toggle-key="' + safeKey + '" aria-expanded="' + (it.open ? "true" : "false") + '"><span class="chev">&#9656;</span></button>' +
      '<span class="dim-txt">' + safeKey + '</span><span class="tree-cnt-badge">' + it.chLen + "</span></span></td>" +
      '<td class="al-right">' + fmtInt(pcs) + "</td>" +
      '<td class="al-right">' + fmtDec(cts) + "</td>" +
      '<td class="al-right">' + fmtUsd(cost) + "</td>" +
      '<td class="al-right">' + fmtUsd(sold) + "</td>" +
      '<td class="al-right' + plCls + '">' + fmtUsd(pl) + "</td>" +
      '<td class="al-right">' + fmtInt(age) + "</td>" +
      '<td class="al-right">' + fmtUsd(avgCt) + "</td>" +
      '<td class="al-right' + pctCls + '">' + fmtPct(plPct) + "</td></tr>"
    );
  }

  function buildChildRowHtml(it) {
    const td = treeData;
    const k = it.k;
    const rawLbl = td.c_lbl[td.c_id[k]];
    const lbl = escapeHtml(rawLbl);
    const safeParent = escapeHtml(it.pKey);
    const pcs = td.c_pcs[k];
    const cts = td.c_cts[k];
    const cost = td.c_cost[k];
    const sold = td.c_sold[k];
    const pl = td.c_pl[k];
    const age = td.c_age[k];
    const avgCt = cts > 0 ? sold / cts : 0;
    const plPct = cost > 0 ? (pl / cost) * 100 : 0;
    const plCls = pl > 0 ? " v-pos" : (pl < 0 ? " v-neg" : "");
    const pctCls = plPct > 0 ? " v-pos" : (plPct < 0 ? " v-neg" : "");
    const branchChar = it.last ? "&#9492;" : "&#9500;";

    return (
      '<tr class="tree-child" data-parent-key="' + safeParent + '" data-child-idx="' + it.ci + '" data-child-key="' + lbl + '">' +
      '<td class="al-left" data-child-drag="1" title="' + lbl + ' (Drag up or down to sort ' + escapeHtml(treeChildLbl) + ' manually)">' +
      '<span class="dim-wrap"><span class="child-branch">' + branchChar + '</span><span class="drag-grip" aria-hidden="true">&#8942;&#8942;</span><span class="dim-txt">' + lbl + "</span></span></td>" +
      '<td class="al-right">' + fmtInt(pcs) + "</td>" +
      '<td class="al-right">' + fmtDec(cts) + "</td>" +
      '<td class="al-right">' + fmtUsd(cost) + "</td>" +
      '<td class="al-right">' + fmtUsd(sold) + "</td>" +
      '<td class="al-right' + plCls + '">' + fmtUsd(pl) + "</td>" +
      '<td class="al-right">' + fmtInt(age) + "</td>" +
      '<td class="al-right">' + fmtUsd(avgCt) + "</td>" +
      '<td class="al-right' + pctCls + '">' + fmtPct(plPct) + "</td></tr>"
    );
  }

  function renderVirtualWindow(force) {
    if (!isTreeMode || !treeData) return;
    const total = flatItems.length;
    if (total === 0) {
      bodyEl.innerHTML = "";
      lastWinStart = 0;
      lastWinEnd = 0;
      return;
    }

    const scrollTop = wrapEl ? wrapEl.scrollTop : 0;
    const viewH = Math.max(160, (wrapEl && wrapEl.clientHeight) ? wrapEl.clientHeight : (maxHeight - 80));
    const startIdx = Math.max(0, Math.floor(scrollTop / ROW_H) - OVERSCAN);
    const endIdx = Math.min(total, Math.ceil((scrollTop + viewH) / ROW_H) + OVERSCAN);

    const needStickyClone = (
      selFlatIdx >= 0 &&
      selFlatIdx < startIdx &&
      flatItems[selFlatIdx] &&
      flatItems[selFlatIdx].open
    );

    if (!force && startIdx === lastWinStart && endIdx === lastWinEnd && needStickyClone === lastWinClone) {
      return;
    }
    lastWinStart = startIdx;
    lastWinEnd = endIdx;
    lastWinClone = needStickyClone;

    const colSpan = columns.length || 9;
    const parts = [];

    let topH = startIdx * ROW_H;
    if (needStickyClone) {
      parts.push(buildParentRowHtml(flatItems[selFlatIdx]));
      topH = Math.max(0, topH - ROW_H);
    }
    if (topH > 0) {
      parts.push('<tr class="v-spacer"><td colspan="' + colSpan + '" style="height:' + topH + 'px;"></td></tr>');
    }

    for (let i = startIdx; i < endIdx; i++) {
      const it = flatItems[i];
      parts.push(it.t === 0 ? buildParentRowHtml(it) : buildChildRowHtml(it));
    }

    const botH = Math.max(0, (total - endIdx) * ROW_H);
    if (botH > 0) {
      parts.push('<tr class="v-spacer"><td colspan="' + colSpan + '" style="height:' + botH + 'px;"></td></tr>');
    }

    bodyEl.innerHTML = parts.join("");
  }

  // --- Flat Table Rendering (Age Bucket & YoY Variance) ---
  function compareCells(ca, cb, isNum, dir) {
    const va = ca ? ca.v : null;
    const vb = cb ? cb.v : null;
    let cmp = 0;
    if (isNum) {
      const na = (va === null || va === undefined || va === "") ? -Infinity : Number(va);
      const nb = (vb === null || vb === undefined || vb === "") ? -Infinity : Number(vb);
      if (na < nb) cmp = -1;
      else if (na > nb) cmp = 1;
    } else {
      const sa = String(va !== null && va !== undefined ? va : "").toLowerCase();
      const sb = String(vb !== null && vb !== undefined ? vb : "").toLowerCase();
      cmp = sa.localeCompare(sb, undefined, { numeric: true, sensitivity: "base" });
    }
    return cmp * dir;
  }

  function getDisplayedFlatRows() {
    if (sortState.colIdx >= 0 && sortState.dir !== 0 && sortState.colIdx < columns.length) {
      const ci = sortState.colIdx;
      const dir = sortState.dir;
      const isNum = Boolean(columns[ci] && columns[ci].numeric);
      const indexed = origRows.map(function(row, idx) { return { row: row, idx: idx }; });
      indexed.sort(function(a, b) {
        const cmp = compareCells(a.row[ci], b.row[ci], isNum, dir);
        return cmp !== 0 ? cmp : (a.idx - b.idx);
      });
      return indexed.map(function(item) { return item.row; });
    }
    if (Array.isArray(customOrder) && customOrder.length > 0) {
      const rankMap = new Map();
      for (let i = 0; i < customOrder.length; i++) {
        if (!rankMap.has(customOrder[i])) rankMap.set(customOrder[i], i);
      }
      const indexed = origRows.map(function(row, idx) { return { row: row, idx: idx, k: rowKey(row) }; });
      indexed.sort(function(a, b) {
        const ra = rankMap.has(a.k) ? rankMap.get(a.k) : 1000000 + a.idx;
        const rb = rankMap.has(b.k) ? rankMap.get(b.k) : 1000000 + b.idx;
        return ra - rb;
      });
      return indexed.map(function(item) { return item.row; });
    }
    return origRows;
  }

  function metricCellHtml(col, cell) {
    const al = col.align === "left" ? "al-left" : "al-right";
    let plCls = "";
    if (col.is_pl && cell && typeof cell.v === "number" && Number.isFinite(cell.v)) {
      if (cell.v > 0) plCls = " v-pos";
      else if (cell.v < 0) plCls = " v-neg";
    }
    const txt = cell && cell.t !== undefined && cell.t !== null ? cell.t : "";
    return '<td class="' + al + plCls + '">' + escapeHtml(txt) + "</td>";
  }

  function renderFlatBody() {
    const rowsToShow = getDisplayedFlatRows();
    const parts = [];
    for (let r = 0; r < rowsToShow.length; r++) {
      const row = rowsToShow[r];
      parts.push('<tr data-row-idx="' + r + '" data-row-key="' + escapeHtml(rowKey(row)) + '">');
      for (let c = 0; c < columns.length; c++) {
        if (c === 0) {
          const txt = row[0] && row[0].t !== undefined && row[0].t !== null ? row[0].t : "";
          parts.push(
            '<td class="al-left" data-drag-cell="1" title="Drag up or down to adjust row position">' +
            '<span class="dim-wrap"><span class="drag-grip" aria-hidden="true">&#8942;&#8942;</span><span class="dim-txt">' + escapeHtml(txt) + "</span></span></td>"
          );
        } else {
          parts.push(metricCellHtml(columns[c], row[c]));
        }
      }
      parts.push("</tr>");
    }
    bodyEl.innerHTML = parts.join("");
  }

  function renderFooter() {
    if (isTreeMode && treeData && Array.isArray(treeData.tot) && treeData.tot.length >= 6) {
      const t = treeData.tot;
      const pcs = t[0], cts = t[1], cost = t[2], sold = t[3], pl = t[4], age = t[5];
      const avgCt = cts > 0 ? sold / cts : 0;
      const plPct = cost > 0 ? (pl / cost) * 100 : 0;
      const plCls = pl > 0 ? " v-pos" : (pl < 0 ? " v-neg" : "");
      const pctCls = plPct > 0 ? " v-pos" : (plPct < 0 ? " v-neg" : "");
      footEl.innerHTML =
        '<tr><td class="al-left">GRAND TOTAL</td>' +
        '<td class="al-right">' + fmtInt(pcs) + "</td>" +
        '<td class="al-right">' + fmtDec(cts) + "</td>" +
        '<td class="al-right">' + fmtUsd(cost) + "</td>" +
        '<td class="al-right">' + fmtUsd(sold) + "</td>" +
        '<td class="al-right' + plCls + '">' + fmtUsd(pl) + "</td>" +
        '<td class="al-right">' + fmtInt(age) + "</td>" +
        '<td class="al-right">' + fmtUsd(avgCt) + "</td>" +
        '<td class="al-right' + pctCls + '">' + fmtPct(plPct) + "</td></tr>";
      return;
    }
    if (!totalRow || !totalRow.length) {
      footEl.innerHTML = "";
      return;
    }
    const parts = ["<tr>"];
    for (let c = 0; c < columns.length; c++) {
      parts.push(metricCellHtml(columns[c], totalRow[c]));
    }
    parts.push("</tr>");
    footEl.innerHTML = parts.join("");
  }

  function renderAll(anchor, scrollIfHidden) {
    renderColgroup();
    renderHeader();
    renderFooter();
    if (isTreeMode) {
      rebuildTreeModel();
      renderToolbar();
      updateHeight();
      if (anchor) restoreVirtualAnchor(anchor, Boolean(scrollIfHidden));
      renderVirtualWindow(true);
    } else {
      renderToolbar();
      renderFlatBody();
      updateHeight();
    }
  }

  function toggleParentKey(k) {
    if (!isTreeMode || !k) return;
    const anchor = captureVirtualAnchor(k);
    if (expandedKeys.has(k)) {
      expandedKeys.delete(k);
      if (selectedKey === k) {
        const rem = Array.from(expandedKeys);
        selectedKey = rem.length > 0 ? rem[rem.length - 1] : null;
      }
    } else {
      expandedKeys.add(k);
      selectedKey = k;
    }
    saveStoredTreeState();
    rebuildTreeModel();
    renderToolbar();
    updateHeight();
    restoreVirtualAnchor(anchor, false);
    renderVirtualWindow(true);
  }

  // Smooth rAF-throttled virtual scroll
  wrapEl.addEventListener("scroll", function() {
    if (!isTreeMode) return;
    if (scrollRaf) return;
    scrollRaf = requestAnimationFrame(function() {
      scrollRaf = 0;
      renderVirtualWindow(false);
    });
  }, { passive: true });

  if (selNameEl) {
    selNameEl.addEventListener("click", function() {
      scrollSelectedToTop();
    });
  }

  if (btnClearSel) {
    btnClearSel.addEventListener("click", function(e) {
      e.preventDefault();
      if (!selectedKey) return;
      const oldSel = selectedKey;
      const anchor = captureVirtualAnchor(oldSel);
      expandedKeys.delete(oldSel);
      selectedKey = null;
      saveStoredTreeState();
      rebuildTreeModel();
      renderToolbar();
      updateHeight();
      restoreVirtualAnchor(anchor, false);
      renderVirtualWindow(true);
    });
  }

  if (btnResetChildOrder) {
    btnResetChildOrder.addEventListener("click", function(e) {
      e.preventDefault();
      if (!isTreeMode) return;
      const anchor = captureVirtualAnchor(selectedKey);
      childCustomOrder = null;
      saveStoredChildOrder(tableId, treeChildLbl, null);
      rebuildTreeModel();
      renderToolbar();
      updateHeight();
      restoreVirtualAnchor(anchor, false);
      renderVirtualWindow(true);
      emitOrderToStreamlit(customOrder || [], []);
    });
  }

  if (searchInput) {
    searchInput.addEventListener("input", function() {
      const anchor = captureVirtualAnchor(selectedKey);
      searchQuery = searchInput.value || "";
      rebuildTreeModel();
      renderToolbar();
      updateHeight();
      restoreVirtualAnchor(anchor, !searchQuery.trim());
      if (searchQuery.trim()) wrapEl.scrollTop = 0;
      renderVirtualWindow(true);
    });
  }

  if (btnClearSearch) {
    btnClearSearch.addEventListener("click", function(e) {
      e.preventDefault();
      searchQuery = "";
      if (searchInput) searchInput.value = "";
      const anchor = captureVirtualAnchor(selectedKey);
      rebuildTreeModel();
      renderToolbar();
      updateHeight();
      restoreVirtualAnchor(anchor, true);
      renderVirtualWindow(true);
    });
  }

  if (btnExpandAll) {
    btnExpandAll.addEventListener("click", function(e) {
      e.preventDefault();
      if (!isTreeMode || !treeData) return;
      const anchor = captureVirtualAnchor(selectedKey);
      for (let i = 0; i < visibleParentOrder.length; i++) {
        expandedKeys.add(treeData.p_lbl[visibleParentOrder[i]]);
      }
      saveStoredTreeState();
      rebuildTreeModel();
      renderToolbar();
      updateHeight();
      restoreVirtualAnchor(anchor, false);
      renderVirtualWindow(true);
    });
  }

  if (btnCollapseAll) {
    btnCollapseAll.addEventListener("click", function(e) {
      e.preventDefault();
      if (!isTreeMode) return;
      const anchor = captureVirtualAnchor(selectedKey);
      expandedKeys.clear();
      selectedKey = null;
      saveStoredTreeState();
      rebuildTreeModel();
      renderToolbar();
      updateHeight();
      restoreVirtualAnchor(anchor, false);
      renderVirtualWindow(true);
    });
  }

  headEl.addEventListener("click", function(e) {
    const resetBtn = e.target && e.target.closest ? e.target.closest("#btnResetOrder") : null;
    if (resetBtn) {
      e.preventDefault();
      e.stopPropagation();
      const anchor = captureVirtualAnchor(selectedKey);
      customOrder = null;
      sortState = { colIdx: -1, dir: 0 };
      saveStoredOrder(tableId, null);
      renderHeader();
      if (isTreeMode) {
        rebuildTreeModel();
        renderToolbar();
        updateHeight();
        restoreVirtualAnchor(anchor, false);
        renderVirtualWindow(true);
        emitOrderToStreamlit([], childCustomOrder || []);
      } else {
        renderFlatBody();
        emitOrderToStreamlit([], []);
      }
      return;
    }

    const th = e.target && e.target.closest ? e.target.closest("th[data-col]") : null;
    if (!th) return;
    const ci = Number(th.getAttribute("data-col"));
    if (!Number.isInteger(ci) || ci < 0 || ci >= columns.length) return;
    const isNum = Boolean(columns[ci] && columns[ci].numeric);
    const anchor = captureVirtualAnchor(selectedKey);

    if (sortState.colIdx !== ci) {
      sortState = { colIdx: ci, dir: isNum ? -1 : 1 };
    } else if (isNum) {
      if (sortState.dir === -1) sortState.dir = 1;
      else if (sortState.dir === 1) sortState = { colIdx: -1, dir: 0 };
      else sortState.dir = -1;
    } else {
      if (sortState.dir === 1) sortState.dir = -1;
      else if (sortState.dir === -1) sortState = { colIdx: -1, dir: 0 };
      else sortState.dir = 1;
    }

    renderHeader();
    if (isTreeMode) {
      rebuildTreeModel();
      renderToolbar();
      updateHeight();
      restoreVirtualAnchor(anchor, false);
      renderVirtualWindow(true);
      const curKeys = visibleParentOrder.map(function(pi) { return treeData.p_lbl[pi]; });
      emitOrderToStreamlit(sortState.dir === 0 && !customOrder ? [] : curKeys, childCustomOrder || []);
    } else {
      renderFlatBody();
      const curKeys = getDisplayedFlatRows().map(rowKey);
      emitOrderToStreamlit(sortState.dir === 0 && !customOrder ? [] : curKeys, []);
    }
  });

  // --- Pointer-Based Smooth Manual Row Drag & Drop (Parents + Children) & Tree Click Toggle ---
  function clearDropHighlights() {
    const trs = bodyEl.querySelectorAll("tr");
    for (let i = 0; i < trs.length; i++) {
      trs[i].classList.remove("drop-above", "drop-below", "row-dragging");
    }
  }

  bodyEl.addEventListener("pointerdown", function(e) {
    if (e.button !== undefined && e.button !== 0) return;

    const toggleBtn = e.target && e.target.closest ? e.target.closest(".tree-toggle-btn") : null;
    if (toggleBtn && isTreeMode) {
      e.preventDefault();
      e.stopPropagation();
      toggleParentKey(toggleBtn.getAttribute("data-toggle-key"));
      return;
    }

    // Check child row interaction (manual drag on col 0, or click anywhere on child to select parent)
    const childTr = e.target && e.target.closest ? e.target.closest("tr.tree-child[data-parent-key]") : null;
    if (childTr && isTreeMode) {
      const pKey = childTr.getAttribute("data-parent-key") || "";
      const cDragTd = e.target && e.target.closest ? e.target.closest('td[data-child-drag="1"]') : null;
      if (cDragTd) {
        const fromIdx = Number(childTr.getAttribute("data-child-idx"));
        const cKey = childTr.getAttribute("data-child-key") || "";
        // Count siblings of this parent
        let sibCount = 0;
        for (let i = 0; i < flatItems.length; i++) {
          if (flatItems[i].t === 1 && flatItems[i].pKey === pKey) sibCount++;
        }
        if (sibCount >= 2 && Number.isInteger(fromIdx) && fromIdx >= 0) {
          e.preventDefault();
          dragCtx = {
            mode: "child",
            parentKey: pKey,
            fromIdx: fromIdx,
            fromTr: childTr,
            label: cKey,
            startX: e.clientX,
            startY: e.clientY,
            active: false,
            targetIdx: fromIdx,
            placeAfter: false
          };
          return;
        }
      }
      if (pKey && selectedKey !== pKey) {
        selectedKey = pKey;
        saveStoredTreeState();
        rebuildTreeModel();
        renderToolbar();
        renderVirtualWindow(true);
      }
      return;
    }

    const parentTrAny = e.target && e.target.closest ? e.target.closest("tr.tree-parent[data-row-key]") : null;
    const dimTd = e.target && e.target.closest ? e.target.closest('td[data-drag-cell="1"]') : null;
    if (!dimTd) {
      if (parentTrAny && isTreeMode) {
        const pKey = parentTrAny.getAttribute("data-row-key");
        if (pKey) toggleParentKey(pKey);
      }
      return;
    }

    const tr = dimTd.closest("tr[data-row-idx]");
    if (!tr) return;

    const fromIdx = Number(tr.getAttribute("data-row-idx"));
    if (!Number.isInteger(fromIdx) || fromIdx < 0) return;
    const rowKeyVal = tr.getAttribute("data-row-key") || "";
    const totalParents = isTreeMode ? visibleParentOrder.length : origRows.length;

    if (totalParents < 2) {
      if (isTreeMode) {
        e.preventDefault();
        toggleParentKey(rowKeyVal);
      }
      return;
    }

    e.preventDefault();
    dragCtx = {
      mode: "parent",
      fromIdx: fromIdx,
      fromTr: tr,
      label: rowKeyVal,
      startX: e.clientX,
      startY: e.clientY,
      active: false,
      targetIdx: fromIdx,
      placeAfter: false
    };
  });

  window.addEventListener("pointermove", function(e) {
    if (!dragCtx) return;

    if (!dragCtx.active) {
      const dist = Math.abs(e.clientY - dragCtx.startY) + Math.abs(e.clientX - dragCtx.startX);
      if (dist < 5) return;
      dragCtx.active = true;
      document.body.classList.add("is-dragging");
      dragCtx.fromTr.classList.add("row-dragging");
      ghostEl.textContent = "⋮⋮ " + dragCtx.label;
      ghostEl.style.display = "block";
    }

    ghostEl.style.left = e.clientX + "px";
    ghostEl.style.top = e.clientY + "px";

    if (wrapEl) {
      const wr = wrapEl.getBoundingClientRect();
      if (e.clientY < wr.top + 42) wrapEl.scrollTop -= 16;
      else if (e.clientY > wr.bottom - 42) wrapEl.scrollTop += 16;
    }

    let trs;
    let idxAttr;
    if (dragCtx.mode === "child") {
      const allCh = bodyEl.querySelectorAll("tr.tree-child[data-child-idx]");
      trs = [];
      for (let i = 0; i < allCh.length; i++) {
        if (allCh[i].getAttribute("data-parent-key") === dragCtx.parentKey) {
          trs.push(allCh[i]);
        }
      }
      idxAttr = "data-child-idx";
    } else {
      trs = Array.from(bodyEl.querySelectorAll("tr[data-row-idx]"));
      idxAttr = "data-row-idx";
    }

    let bestTr = null;
    let bestPlaceAfter = false;

    for (let i = 0; i < trs.length; i++) {
      const r = trs[i].getBoundingClientRect();
      if (e.clientY >= r.top && e.clientY <= r.bottom) {
        bestTr = trs[i];
        bestPlaceAfter = e.clientY > (r.top + r.height / 2);
        break;
      }
    }
    if (!bestTr && trs.length > 0) {
      let bestDist = Infinity;
      for (let i = 0; i < trs.length; i++) {
        const r = trs[i].getBoundingClientRect();
        const mid = r.top + r.height / 2;
        const d = Math.abs(e.clientY - mid);
        if (d < bestDist) {
          bestDist = d;
          bestTr = trs[i];
          bestPlaceAfter = e.clientY > mid;
        }
      }
    }

    for (let i = 0; i < trs.length; i++) {
      trs[i].classList.remove("drop-above", "drop-below");
    }

    if (bestTr) {
      const tIdx = Number(bestTr.getAttribute(idxAttr));
      dragCtx.targetIdx = tIdx;
      dragCtx.placeAfter = bestPlaceAfter;
      if (tIdx !== dragCtx.fromIdx) {
        bestTr.classList.add(bestPlaceAfter ? "drop-below" : "drop-above");
      }
    }
  });

  function finishRowDrag() {
    if (!dragCtx) return;
    const ctx = dragCtx;
    dragCtx = null;

    document.body.classList.remove("is-dragging");
    ghostEl.style.display = "none";
    clearDropHighlights();

    // --- CHILD ROW DRAG FINISH ---
    if (ctx.mode === "child") {
      if (!ctx.active) {
        if (ctx.parentKey && selectedKey !== ctx.parentKey) {
          selectedKey = ctx.parentKey;
          saveStoredTreeState();
          rebuildTreeModel();
          renderToolbar();
          renderVirtualWindow(true);
        }
        return;
      }

      const sibKeys = [];
      for (let i = 0; i < flatItems.length; i++) {
        if (flatItems[i].t === 1 && flatItems[i].pKey === ctx.parentKey) {
          sibKeys.push(treeData.c_lbl[treeData.c_id[flatItems[i].k]]);
        }
      }
      if (ctx.fromIdx < 0 || ctx.fromIdx >= sibKeys.length) return;
      if (ctx.targetIdx < 0 || ctx.targetIdx >= sibKeys.length) return;

      let insertIdx = ctx.placeAfter ? ctx.targetIdx + 1 : ctx.targetIdx;
      if (insertIdx > ctx.fromIdx) insertIdx -= 1;
      if (insertIdx === ctx.fromIdx) return;

      const movedKey = sibKeys[ctx.fromIdx];
      const targetKey = sibKeys[ctx.targetIdx];

      // Merge into global dimension childCustomOrder while preserving unseen keys from other customers
      const merged = [];
      const seen = new Set();
      if (Array.isArray(childCustomOrder)) {
        for (let i = 0; i < childCustomOrder.length; i++) {
          const k = String(childCustomOrder[i]);
          if (!seen.has(k)) { seen.add(k); merged.push(k); }
        }
      }
      for (let i = 0; i < sibKeys.length; i++) {
        const k = String(sibKeys[i]);
        if (!seen.has(k)) { seen.add(k); merged.push(k); }
      }

      const mPos = merged.indexOf(movedKey);
      if (mPos >= 0) merged.splice(mPos, 1);
      const tPos = merged.indexOf(targetKey);
      if (tPos >= 0) {
        merged.splice(ctx.placeAfter ? tPos + 1 : tPos, 0, movedKey);
      } else {
        merged.push(movedKey);
      }

      const anchor = captureVirtualAnchor(selectedKey || ctx.parentKey);
      childCustomOrder = merged;
      sortState = { colIdx: -1, dir: 0 };
      saveStoredChildOrder(tableId, treeChildLbl, merged);

      renderHeader();
      rebuildTreeModel();
      renderToolbar();
      updateHeight();
      restoreVirtualAnchor(anchor, false);
      renderVirtualWindow(true);
      emitOrderToStreamlit(customOrder || [], merged);
      return;
    }

    // --- PARENT / FLAT ROW DRAG FINISH ---
    if (!ctx.active) {
      if (isTreeMode) toggleParentKey(ctx.label);
      return;
    }

    const keys = isTreeMode
      ? visibleParentOrder.map(function(pi) { return treeData.p_lbl[pi]; })
      : getDisplayedFlatRows().map(rowKey);

    if (ctx.fromIdx < 0 || ctx.fromIdx >= keys.length) return;
    if (ctx.targetIdx < 0 || ctx.targetIdx >= keys.length) return;

    let insertIdx = ctx.placeAfter ? ctx.targetIdx + 1 : ctx.targetIdx;
    if (insertIdx > ctx.fromIdx) insertIdx -= 1;
    if (insertIdx === ctx.fromIdx) return;

    const moved = keys.splice(ctx.fromIdx, 1)[0];
    keys.splice(insertIdx, 0, moved);

    customOrder = keys;
    sortState = { colIdx: -1, dir: 0 };
    saveStoredOrder(tableId, keys);

    renderHeader();
    if (isTreeMode) {
      rebuildTreeModel();
      renderToolbar();
      updateHeight();
      renderVirtualWindow(true);
      emitOrderToStreamlit(keys, childCustomOrder || []);
    } else {
      renderFlatBody();
      emitOrderToStreamlit(keys, []);
    }
  }

  window.addEventListener("pointerup", finishRowDrag);
  window.addEventListener("pointercancel", finishRowDrag);

  function isEditableEl(el) {
    if (!el) return false;
    const tag = (el.tagName || "").toUpperCase();
    return tag === "INPUT" || tag === "TEXTAREA" || el.isContentEditable;
  }

  function blockIfProtected(e) {
    if (isProtected && !isEditableEl(e.target)) {
      e.preventDefault();
      return false;
    }
  }
  document.addEventListener("contextmenu", blockIfProtected, true);
  document.addEventListener("copy", blockIfProtected, true);
  document.addEventListener("cut", blockIfProtected, true);
  document.addEventListener("dragstart", blockIfProtected, true);
  document.addEventListener("selectstart", blockIfProtected, true);

  if (typeof ResizeObserver !== "undefined" && headEl) {
    const roHead = new ResizeObserver(function() { syncTheadHeight(); });
    roHead.observe(headEl);
  }
  if (document.fonts && document.fonts.ready) {
    document.fonts.ready.then(function() { syncTheadHeight(); });
  }

  window.addEventListener("message", function(event) {
    const data = event.data;
    if (!data || data.type !== "streamlit:render") return;
    if (data.theme) applyTheme(data.theme);

    const args = data.args || {};
    const nextTableId = String(args.table_id || "");
    const nextChildLbl = String(args.child_label || "");
    const isFreshMount = (nextTableId !== prevTableId);
    const isChildDimChanged = (nextChildLbl !== prevChildLbl);
    const prevAnchor = (!isFreshMount && isTreeMode) ? captureVirtualAnchor(selectedKey) : null;

    columns = Array.isArray(args.columns) ? args.columns : [];
    isTreeMode = Boolean(args.tree_mode);
    treeParentLbl = String(args.parent_label || "Customer Name");
    treeChildLbl = nextChildLbl;
    origRows = Array.isArray(args.rows) ? args.rows : [];
    totalRow = Array.isArray(args.total_row) ? args.total_row : null;
    maxHeight = typeof args.max_height === "number" ? args.max_height : 430;
    isProtected = Boolean(args.protected);
    document.body.classList.toggle("protected", isProtected);

    if (isTreeMode) {
      const tj = typeof args.tree_json === "string" ? args.tree_json : "";
      if (tj !== lastTreeJson) {
        lastTreeJson = tj;
        try {
          treeData = tj ? JSON.parse(tj) : null;
        } catch (err) {
          treeData = null;
        }
      }
    }

    if (isFreshMount) {
      prevTableId = nextTableId;
      tableId = nextTableId;
      sortState = { colIdx: -1, dir: 0 };
      const pyOrder = Array.isArray(args.saved_order) && args.saved_order.length > 0 ? args.saved_order : null;
      customOrder = pyOrder || loadStoredOrder(tableId);

      if (isTreeMode) {
        const stored = loadStoredTreeState(tableId);
        expandedKeys = new Set(stored.expanded);
        selectedKey = stored.selected;
      }
    }

    if (isTreeMode && (isFreshMount || isChildDimChanged)) {
      prevChildLbl = treeChildLbl;
      const pyChildOrd = Array.isArray(args.saved_child_order) && args.saved_child_order.length > 0 ? args.saved_child_order : null;
      childCustomOrder = pyChildOrd || loadStoredChildOrder(tableId, treeChildLbl);
      lastSentJson = JSON.stringify({
        table_id: tableId,
        order: customOrder || [],
        child_dim: treeChildLbl,
        child_order: childCustomOrder || []
      });
    } else if (isFreshMount) {
      lastSentJson = JSON.stringify({ table_id: tableId, order: customOrder || [] });
    }

    if (isTreeMode && treeData && Array.isArray(treeData.p_lbl)) {
      const validKeys = new Set(treeData.p_lbl);
      const kept = new Set();
      expandedKeys.forEach(function(k) {
        if (validKeys.has(k)) kept.add(k);
      });
      if (selectedKey && !validKeys.has(selectedKey)) {
        selectedKey = null;
      }
      if (selectedKey && !kept.has(selectedKey)) {
        kept.add(selectedKey);
      }
      if (treeData.p_lbl.length === 1) {
        kept.add(treeData.p_lbl[0]);
        selectedKey = treeData.p_lbl[0];
      }
      expandedKeys = kept;
      saveStoredTreeState();
    }

    if (!dragCtx) {
      const anchorToUse = prevAnchor || (selectedKey ? { key: selectedKey, found: false, viewOffset: 0 } : null);
      renderAll(anchorToUse, isFreshMount);
      requestAnimationFrame(function() {
        syncTheadHeight();
        updateHeight();
        if (isTreeMode) renderVirtualWindow(false);
      });
    }
  });

  window.addEventListener("resize", function() {
    syncTheadHeight();
    updateHeight();
    if (isTreeMode) renderVirtualWindow(true);
  });

  sendToStreamlit("streamlit:componentReady", { apiVersion: 1 });
  setTimeout(updateHeight, 100);
})();
</script>
</body>
</html>
"""

_SORTABLE_TBL_COMP_DIR = os.path.join(tempfile.gettempdir(), "sar_sortable_table_v10")


def _ensure_sortable_table_files():
    os.makedirs(_SORTABLE_TBL_COMP_DIR, exist_ok=True)
    html_path = os.path.join(_SORTABLE_TBL_COMP_DIR, "index.html")
    need_write = True
    if os.path.exists(html_path):
        try:
            with open(html_path, "r", encoding="utf-8") as _f:
                if _f.read() == _SORTABLE_TABLE_COMPONENT_HTML:
                    need_write = False
        except Exception:
            need_write = True
    if need_write:
        with open(html_path, "w", encoding="utf-8") as _f:
            _f.write(_SORTABLE_TABLE_COMPONENT_HTML)


@st.cache_resource
def _get_sortable_table_component():
    _ensure_sortable_table_files()
    return components.declare_component("sar_sortable_table_v10", path=_SORTABLE_TBL_COMP_DIR)


def apply_custom_row_order(df, order_list):
    """Reorder DataFrame rows to match manual drag/sort order while keeping GRAND TOTAL pinned at bottom."""
    if df is None or df.empty or not order_list:
        return df
    first_col = df.columns[0]
    is_tot = df[first_col].astype(str) == "GRAND TOTAL"
    body = df[~is_tot].copy()
    tot = df[is_tot].copy()
    if body.empty:
        return df

    rank_map = {str(v): i for i, v in enumerate(order_list)}
    body["_ord_rank"] = [
        rank_map.get(str(v), 1_000_000 + idx)
        for idx, v in enumerate(body[first_col])
    ]
    body = body.sort_values("_ord_rank", kind="mergesort").drop(columns=["_ord_rank"])
    return pd.concat([body, tot], ignore_index=True)


def _serialize_row_cells(row_vals, is_num_col, fmts):
    ser = []
    for ci, val in enumerate(row_vals):
        if val is None or (isinstance(val, float) and np.isnan(val)):
            ser.append({"t": "", "v": ""})
        elif is_num_col[ci]:
            fv = float(val)
            fmt = fmts[ci]
            ser.append({"t": fmt.format(fv) if fmt else str(fv), "v": fv})
        else:
            sv = str(val)
            ser.append({"t": sv, "v": sv})
    return ser


def render_sortable_summary_table(df, fmt_dict, pl_cols=None, max_height=430, protected=False, key="tbl", table_id="tbl"):
    """Render a Pivot-like sortable & manually row-draggable flat table with GRAND TOTAL pinned in <tfoot>."""
    comp = _get_sortable_table_component()
    pl_set = set(pl_cols or [])
    cols = list(df.columns)
    is_num_col = [bool(pd.api.types.is_numeric_dtype(df[col])) for col in cols]
    fmts = [fmt_dict.get(col) for col in cols]

    col_meta = [
        {"name": str(col), "align": "left" if ci == 0 else "right", "numeric": is_num_col[ci], "is_pl": col in pl_set}
        for ci, col in enumerate(cols)
    ]

    body_rows = []
    total_row = None
    if cols and not df.empty:
        col_lists = [df[c].tolist() for c in cols]
        for row_vals in zip(*col_lists):
            ser = _serialize_row_cells(row_vals, is_num_col, fmts)
            if str(row_vals[0]) == "GRAND TOTAL":
                total_row = ser
            else:
                body_rows.append(ser)

    order_store = st.session_state.setdefault("_pivot_row_orders", {})
    saved_order = order_store.get(str(table_id), [])

    res = comp(
        columns=col_meta,
        tree_mode=False,
        rows=body_rows,
        total_row=total_row,
        max_height=int(max_height),
        protected=bool(protected),
        table_id=str(table_id),
        saved_order=saved_order,
        default=None,
        key=key,
    )

    if isinstance(res, dict) and str(res.get("table_id", "")) == str(table_id):
        new_ord = res.get("order")
        if isinstance(new_ord, list):
            if new_ord:
                order_store[str(table_id)] = new_ord
            else:
                order_store.pop(str(table_id), None)

    active_order = order_store.get(str(table_id), [])
    return apply_custom_row_order(df, active_order)


def render_tree_summary_table_fast(
    tree_json_str,
    parent_col,
    child_col,
    max_height=540,
    protected=False,
    key="tree_tbl",
    table_id="tree_customer_name",
):
    """Render virtualized 2-level Tree Pivot Table with manual drag-sort for BOTH parents and children."""
    comp = _get_sortable_table_component()
    col_meta = [
        {"name": f"{parent_col} › {child_col}", "align": "left", "numeric": False, "is_pl": False},
        {"name": "Pcs", "align": "right", "numeric": True, "is_pl": False},
        {"name": "Cts", "align": "right", "numeric": True, "is_pl": False},
        {"name": "Cost", "align": "right", "numeric": True, "is_pl": False},
        {"name": "Sold Amount", "align": "right", "numeric": True, "is_pl": False},
        {"name": "PL", "align": "right", "numeric": True, "is_pl": True},
        {"name": "Avg_Age", "align": "right", "numeric": True, "is_pl": False},
        {"name": "Avg $/Ct", "align": "right", "numeric": True, "is_pl": False},
        {"name": "P/L %", "align": "right", "numeric": True, "is_pl": True},
    ]

    order_store = st.session_state.setdefault("_pivot_row_orders", {})
    child_order_store = st.session_state.setdefault("_pivot_child_orders", {})
    saved_order = order_store.get(str(table_id), [])
    child_store_key = f"{table_id}::{child_col}"
    saved_child_order = child_order_store.get(child_store_key, [])

    res = comp(
        columns=col_meta,
        tree_mode=True,
        parent_label=str(parent_col),
        child_label=str(child_col),
        tree_json=tree_json_str,
        max_height=int(max_height),
        protected=bool(protected),
        table_id=str(table_id),
        saved_order=saved_order,
        saved_child_order=saved_child_order,
        default=None,
        key=key,
    )

    if isinstance(res, dict) and str(res.get("table_id", "")) == str(table_id):
        new_ord = res.get("order")
        if isinstance(new_ord, list):
            if new_ord:
                order_store[str(table_id)] = new_ord
            else:
                order_store.pop(str(table_id), None)
        res_cdim = str(res.get("child_dim", ""))
        new_cord = res.get("child_order")
        if res_cdim and isinstance(new_cord, list):
            c_key = f"{table_id}::{res_cdim}"
            if new_cord:
                child_order_store[c_key] = new_cord
            else:
                child_order_store.pop(c_key, None)

    return order_store.get(str(table_id), []), child_order_store.get(child_store_key, [])


@st.cache_resource
def _gh_session():
    return requests.Session()


def gh_headers(raw=False):
    return {
        "Authorization": f"Bearer {GH_TOKEN}",
        "Accept": "application/vnd.github.raw" if raw else "application/vnd.github+json",
    }


def gh_fetch_raw_direct(path):
    """Fast 1-hop raw download from GitHub via pooled HTTP keep-alive session."""
    if not (GH_TOKEN and GH_REPO):
        return None
    url = f"https://api.github.com/repos/{GH_REPO}/contents/{path}?ref={GH_BRANCH}"
    r = _gh_session().get(url, headers=gh_headers(raw=True), timeout=60)
    return r.content if r.status_code == 200 else None


def gh_get_sha(path):
    """Fetch file SHA via directory listing (only used when writing/updating files)."""
    if not (GH_TOKEN and GH_REPO):
        return None
    parent = path.rsplit("/", 1)[0] if "/" in path else ""
    url = f"https://api.github.com/repos/{GH_REPO}/contents/{parent}?ref={GH_BRANCH}"
    r = _gh_session().get(url, headers=gh_headers(), timeout=30)
    if r.status_code == 200 and isinstance(r.json(), list):
        for item in r.json():
            if item.get("path") == path:
                return item.get("sha")
    return None


def gh_put_file(path, content_bytes, message, sha=None):
    url = f"https://api.github.com/repos/{GH_REPO}/contents/{path}"
    fresh_sha = gh_get_sha(path) or sha
    payload = {
        "message": message,
        "content": base64.b64encode(content_bytes).decode("utf-8"),
        "branch": GH_BRANCH,
    }
    if fresh_sha:
        payload["sha"] = fresh_sha
    r = _gh_session().put(url, headers=gh_headers(), json=payload, timeout=90)
    if r.status_code not in (200, 201):
        try:
            err_msg = r.json().get("message", r.text)
        except Exception:
            err_msg = r.text
        return False, f"GitHub API Error ({r.status_code}): {err_msg}"
    return True, "OK"


def normalize_year_series(df):
    """Clean Year column; fallback to Month suffix or Inv Date year only if missing."""
    if "Year" in df.columns:
        s = df["Year"].astype(str).str.strip().str.replace(r"\.0$", "", regex=True)
        missing = df["Year"].isna() | s.str.lower().isin(["", "nan", "none", "unknown", "-"])
    else:
        s = pd.Series("", index=df.index, dtype="object")
        missing = pd.Series(True, index=df.index)

    if missing.any():
        if "Month" in df.columns:
            m_yr = df.loc[missing, "Month"].astype(str).str.extract(r"'(\d{4}(?:-\d{2})?)", expand=False)
            s.loc[missing] = m_yr.fillna("")
            missing = s == ""
        if missing.any() and "Inv Date" in df.columns:
            dt_yr = pd.to_datetime(df.loc[missing, "Inv Date"], errors="coerce").dt.year
            s.loc[missing] = dt_yr.apply(lambda x: str(int(x)) if pd.notna(x) else "-")

    return s.replace("", "-")


_BLANK_TOKENS = {"", "-", "--", "---", "na", "n/a", "null", "none", "nan", "unknown"}


def _normalize_blank_to_dash(series):
    s = series.fillna("-").astype(str).str.replace("\ufeff", "", regex=False).str.strip()
    # Treat known blank placeholders AND pure-punctuation/symbol tokens (e.g. `, ', ., –, —) as "-"
    mask = s.str.lower().isin(_BLANK_TOKENS) | s.str.fullmatch(r"[\W_]+", na=True)
    if mask.any():
        s = s.mask(mask, "-")
    return s


def _clean_int_str(series):
    s = series.fillna("-").astype(str).str.replace("\ufeff", "", regex=False).str.strip()
    s = s.str.replace(r"^(-?\d+)\.0+$", r"\1", regex=True)
    return _normalize_blank_to_dash(s)


def _pick_broker_col(cols):
    """Prioritize 'Broker Name' over 'Broker' / aliases and never match numeric 'Brokerage' or 'Broker ID'."""
    norm_to_orig = {}
    for c in cols:
        nk = re.sub(r"[^a-z0-9]+", "", str(c).replace("\ufeff", "").strip().lower())
        if nk not in norm_to_orig:
            norm_to_orig[nk] = c
    for key in ("brokername", "broker", "brokers", "broker1name", "primarybroker", "brokerparty", "partybroker", "broker1"):
        if key in norm_to_orig:
            return norm_to_orig[key]
    return None


_NO_TINGE_TOKENS = {
    "", "-", "--", "---", "no", "none", "no tinge", "notinge", "no-tinge", "no_tinge",
    "n", "nt", "n/a", "na", "nil", "null", "nan", "unknown", "0", "non", "no ting", "white", "normal"
}
_TABLE_INC_KEEP = {"TB01": "TB01", "TB1": "TB1", "TB2": "TB2", "TB3": "TB3"}
_SIDE_INC_KEEP = {
    "SB01": "SB01", "SB1": "SB1", "SB2": "SB2", "SB3": "SB3",
    "TB01": "TB01", "TB1": "TB1", "TB2": "TB2", "TB3": "TB3",
}


def _bucket_tinge(series):
    s = series.fillna("").astype(str).str.replace("\ufeff", "", regex=False).str.strip().str.lower()
    is_no = s.isin(_NO_TINGE_TOKENS) | s.str.startswith("no ")
    return pd.Series(np.where(is_no, "No Tinge", "Tinge"), index=series.index, dtype="object")


def _bucket_inclusion(series, keep_map):
    s_key = (
        series.fillna("")
        .astype(str)
        .str.replace("\ufeff", "", regex=False)
        .str.strip()
        .str.upper()
        .str.replace(r"[\s\-_]+", "", regex=True)
    )
    return s_key.map(keep_map).fillna("No Inclusion")


def _encode_col(series):
    s = _normalize_blank_to_dash(series)
    cat = pd.Categorical(s)
    return cat.codes.astype(np.int16), cat.categories.tolist()


@st.cache_resource(ttl=86400, show_spinner="Loading Sales DB...")
def load_columnar_store(_schema_ver=6):
    """
    Stores up to 10 Lakh+ rows in ~70 MB RAM as compact NumPy arrays (int16 codes + float arrays).
    Enables ~50 ms vectorized filtering and np.bincount aggregations with minimal memory usage.
    """
    raw = gh_fetch_raw_direct(DATA_PATH)
    if raw is None:
        return None

    buf = io.BytesIO(raw)
    schema_names = None
    try:
        import pyarrow.parquet as pq
        schema_names = list(pq.read_schema(buf).names)
    except Exception:
        schema_names = None

    buf.seek(0)
    if schema_names is not None:
        schema_set = set(schema_names)
        broker_src = _pick_broker_col(schema_names)
        cols_to_read = []
        for c in READ_COLS:
            if c in ("Broker", "Broker Name"):
                if broker_src and broker_src not in cols_to_read:
                    cols_to_read.append(broker_src)
            elif c in schema_set and c not in cols_to_read:
                cols_to_read.append(c)
        df = pd.read_parquet(buf, columns=cols_to_read) if cols_to_read else pd.read_parquet(buf)
        if broker_src and broker_src != "Broker" and broker_src in df.columns:
            if "Broker" in df.columns:
                df = df.drop(columns=["Broker"])
            df = df.rename(columns={broker_src: "Broker"})
        has_year_col = "Year" in schema_set
        has_broker_col = broker_src is not None
        db_col_count = len(schema_names)
        saved_cols_set = set(schema_names)
    else:
        df = pd.read_parquet(buf)
        db_col_count = len(df.columns)
        saved_cols_set = set(df.columns)
        broker_src = _pick_broker_col(df.columns)
        if broker_src and broker_src != "Broker" and broker_src in df.columns:
            if "Broker" in df.columns:
                df = df.drop(columns=["Broker"])
            df = df.rename(columns={broker_src: "Broker"})
        has_year_col = "Year" in df.columns
        has_broker_col = broker_src is not None

    del raw, buf
    gc.collect()

    n_rows = len(df)
    if n_rows == 0:
        return {
            "n": 0, "has_year_col": has_year_col, "has_broker_col": has_broker_col,
            "db_col_count": db_col_count, "saved_cols_set": saved_cols_set,
        }

    internal_read_cols = [("Broker" if c == "Broker Name" else c) for c in READ_COLS]
    for col in internal_read_cols:
        if col not in df.columns:
            if col == "Pcs":
                df[col] = 1.0
            elif col in ("Cts", "Age (In Days)", "Cost Amount$", "Invoice Amount$", "P/L Amount$"):
                df[col] = 0.0
            elif col == "Inv Date":
                df[col] = pd.NaT
            elif col == "Year":
                df[col] = np.nan
            else:
                df[col] = "-"

    # Map & bucket derived Report Dimensions
    df["Credit Terms"] = _clean_int_str(df["Credit Terms"])
    df["Fluo"] = df["Fluorescence Intensity"]
    df["Cut Group"] = df["Cut_G"]
    df["Tinge"] = _bucket_tinge(df["Tinge"])
    df["Table Inc"] = _bucket_inclusion(df["Table Inclusion"], _TABLE_INC_KEEP)
    df["Side Inc"] = _bucket_inclusion(df["Side Inclusion"], _SIDE_INC_KEEP)

    dt = pd.to_datetime(df["Inv Date"], errors="coerce")
    valid_dt = dt.dropna()
    min_d = valid_dt.min().date() if not valid_dt.empty else None
    max_d = valid_dt.max().date() if not valid_dt.empty else None

    date_int = np.full(n_rows, -2147483648, dtype=np.int32)
    valid_mask = dt.notna().to_numpy()
    date_int[valid_mask] = dt.loc[valid_mask].values.astype("datetime64[D]").astype(np.int32)

    m_num = dt.dt.month
    c_yr = dt.dt.year
    if m_num.isna().any():
        m_num = m_num.fillna(df["Month"].astype(str).str[:3].str.lower().map(MONTH_ABBR_TO_NUM))
    if c_yr.isna().any():
        ext_yr = df["Month"].astype(str).str.extract(r"(20\d{2}|'\d{2})", expand=False).str.replace("'", "20", regex=False)
        c_yr = c_yr.fillna(pd.to_numeric(ext_yr, errors="coerce"))
    m_arr = m_num.fillna(-1).to_numpy(dtype=np.int8)
    yr_arr = c_yr.fillna(-1).to_numpy(dtype=np.int16)
    w_arr = ((dt.dt.day - 1) // 7 + 1).fillna(-1).to_numpy(dtype=np.int8)

    df["Year"] = normalize_year_series(df)

    age_num = pd.to_numeric(df["Age (In Days)"], errors="coerce")
    age_sum = age_num.fillna(0.0).to_numpy(dtype=np.float32)
    age_cnt = age_num.notna().to_numpy(dtype=np.uint8)
    df["Age Bucket"] = _normalize_blank_to_dash(pd.cut(age_num, bins=AGE_BINS, labels=AGE_LABELS).astype(str))

    codes = {}
    uniques = {}
    code_maps = {}

    for col in CAT_DIMS:
        c_arr, u_list = _encode_col(df[col])
        codes[col] = c_arr
        uniques[col] = u_list
        code_maps[col] = {val: idx for idx, val in enumerate(u_list)}

    pcs = pd.to_numeric(df["Pcs"], errors="coerce").fillna(0.0).to_numpy(dtype=np.float32)
    cts = pd.to_numeric(df["Cts"], errors="coerce").fillna(0.0).to_numpy(dtype=np.float32)
    cost = pd.to_numeric(df["Cost Amount$"], errors="coerce").fillna(0.0).to_numpy(dtype=np.float64)
    net = pd.to_numeric(df["Invoice Amount$"], errors="coerce").fillna(0.0).to_numpy(dtype=np.float64)
    pl = pd.to_numeric(df["P/L Amount$"], errors="coerce").fillna(0.0).to_numpy(dtype=np.float64)

    del df
    gc.collect()

    pos_cts = cts[cts > 0]
    min_cts = round(float(pos_cts.min()), 2) if len(pos_cts) > 0 else 0.0
    max_cts = round(float(cts.max()), 2) if len(cts) > 0 else 0.0

    def _shape_sort_key(val):
        u = str(val).strip().upper()
        if u in ("ROUND", "RBC", "BR", "RD"):
            return (0, u)
        if u in ("UNKNOWN", "-"):
            return (2, u)
        return (1, u)

    opts = {
        "min_d": min_d,
        "max_d": max_d,
        "min_cts": min_cts,
        "max_cts": max_cts,
        "Year": sorted(uniques["Year"]),
        "Handler": sorted(uniques["Handler"]),
        "Shape": sorted(uniques["Shape"], key=_shape_sort_key),
        "Shape Type": sorted(uniques["Shape Type"]),
        "Color": sorted(uniques["Color"], key=lambda x: (COLOR_RANK.get(str(x), 999), str(x))),
        "Clarity": sorted(uniques["Clarity"], key=lambda x: (CLARITY_RANK.get(str(x), 999), str(x))),
        "Customer Country": sorted(uniques["Customer Country"]),
        "Sales Person": sorted(uniques["Sales Person"]),
    }

    return {
        "n": n_rows,
        "has_year_col": has_year_col,
        "has_broker_col": has_broker_col,
        "db_col_count": db_col_count,
        "saved_cols_set": saved_cols_set,
        "date_int": date_int,
        "m_arr": m_arr,
        "yr_arr": yr_arr,
        "w_arr": w_arr,
        "codes": codes,
        "uniques": uniques,
        "code_maps": code_maps,
        "pcs": pcs,
        "cts": cts,
        "cost": cost,
        "net": net,
        "pl": pl,
        "age_sum": age_sum,
        "age_cnt": age_cnt,
        "opts": opts,
    }


@st.cache_data(ttl=3600, show_spinner=False)
def load_upload_log_cached():
    raw = gh_fetch_raw_direct(LOG_PATH)
    return pd.DataFrame(json.loads(raw.decode("utf-8"))) if raw else pd.DataFrame()


def _norm_col_key(name):
    s = str(name).replace("\ufeff", "").strip().lower()
    return re.sub(r"[^a-z0-9]+", "", s)


_KEEP_NORM_MAP = {_norm_col_key(c): c for c in KEEP_COLS}
_KEEP_NORM_MAP.update({
    "broker": "Broker Name",
    "brokername": "Broker Name",
    "brokers": "Broker Name",
    "broker1name": "Broker Name",
    "primarybroker": "Broker Name",
    "brokerparty": "Broker Name",
    "partybroker": "Broker Name",
    "broker1": "Broker Name",
})


def _count_keep_matches(cols):
    matched = set()
    for col in cols:
        nk = _norm_col_key(col)
        if nk in _KEEP_NORM_MAP:
            matched.add(_KEEP_NORM_MAP[nk])
    return len(matched)


def read_uploaded_sales_file(uploaded):
    """Smart CSV/Excel loader: auto-detects encoding, delimiter (, ; tab |), and skips title/blank rows above the header."""
    fname = uploaded.name
    raw_bytes = uploaded.getvalue()
    meta = {"sheet": None, "sep": ",", "encoding": "utf-8-sig", "header_row": 0}

    if fname.lower().endswith(".csv"):
        enc = "utf-8-sig"
        sample_text = ""
        for cand_enc in ("utf-8-sig", "utf-16", "cp1252", "latin1"):
            try:
                sample_text = raw_bytes[:65536].decode(cand_enc)
                enc = cand_enc
                break
            except Exception:
                continue
        if not sample_text:
            sample_text = raw_bytes[:65536].decode("latin1", errors="replace")
            enc = "latin1"
        meta["encoding"] = enc

        raw_lines = sample_text.splitlines()[:25]
        non_empty = [ln for ln in raw_lines if ln.strip()]
        best_sep, best_hdr, best_score = ",", 0, -1
        for cand_sep in (",", ";", "\t", "|"):
            for r_idx, ln in enumerate(raw_lines[:20]):
                if not ln.strip():
                    continue
                try:
                    parsed = next(csv.reader([ln], delimiter=cand_sep))
                except Exception:
                    parsed = ln.split(cand_sep)
                sc = _count_keep_matches(parsed)
                if sc > best_score:
                    best_score = sc
                    best_sep = cand_sep
                    best_hdr = r_idx

        if best_score < 2 and non_empty:
            try:
                sniffed = csv.Sniffer().sniff("\n".join(non_empty[:10]), delimiters=",;\t|")
                best_sep = sniffed.delimiter
            except Exception:
                best_sep = max((",", ";", "\t", "|"), key=lambda d: non_empty[0].count(d))
            best_hdr = next((i for i, ln in enumerate(raw_lines) if ln.strip()), 0)

        meta["sep"] = best_sep
        meta["header_row"] = best_hdr

        raw_df = pd.read_csv(
            io.BytesIO(raw_bytes),
            sep=best_sep,
            encoding=enc,
            header=best_hdr,
            skip_blank_lines=False,
            low_memory=False,
        )
        raw_df = raw_df.dropna(how="all").reset_index(drop=True)
        return raw_df, meta

    xls = pd.ExcelFile(io.BytesIO(raw_bytes))
    cand_sheets = ["Sales"] if "Sales" in xls.sheet_names else xls.sheet_names
    best_sheet, best_hdr, best_score = cand_sheets[0], 0, -1
    for sh in cand_sheets:
        probe = pd.read_excel(io.BytesIO(raw_bytes), sheet_name=sh, header=None, nrows=20)
        for r_idx in range(len(probe)):
            sc = _count_keep_matches(probe.iloc[r_idx].tolist())
            if sc > best_score:
                best_score = sc
                best_sheet = sh
                best_hdr = r_idx
    if best_score < 2:
        best_sheet = cand_sheets[0]
        best_hdr = 0
    meta["sheet"] = best_sheet
    meta["header_row"] = best_hdr

    raw_df = pd.read_excel(io.BytesIO(raw_bytes), sheet_name=best_sheet, header=best_hdr)
    raw_df = raw_df.dropna(how="all").reset_index(drop=True)
    return raw_df, meta


def _parse_numeric_col(series):
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(series, errors="coerce").fillna(0.0)
    cleaned = (
        series.astype(str)
        .str.replace("\ufeff", "", regex=False)
        .str.strip()
        .str.replace(r"^\((.*)\)$", r"-\1", regex=True)
        .str.replace(r"[$€£₹,%\s]", "", regex=True)
    )
    return pd.to_numeric(cleaned, errors="coerce").fillna(0.0)


def clean_sales_df(df, return_meta=False):
    df = df.copy()
    raw_cols = [str(c).replace("\ufeff", "").strip() for c in df.columns]
    df.columns = raw_cols
    # Drop duplicate column names (keep first occurrence)
    if df.columns.duplicated().any():
        df = df.loc[:, ~df.columns.duplicated()].copy()

    broker_src = _pick_broker_col(df.columns)
    if broker_src and broker_src != "Broker Name":
        if "Broker Name" in df.columns:
            df = df.drop(columns=["Broker Name"])
        df = df.rename(columns={broker_src: "Broker Name"})

    rename_map = {}
    used_targets = set(c for c in df.columns if c in KEEP_COLS)
    for col in df.columns:
        if col in KEEP_COLS:
            continue
        nk = _norm_col_key(col)
        target = _KEEP_NORM_MAP.get(nk)
        if target and target not in used_targets:
            rename_map[col] = target
            used_targets.add(target)
    if rename_map:
        df = df.rename(columns=rename_map)

    matched_cols = [c for c in KEEP_COLS if c in df.columns]

    num_set = set(NUM_COLS)
    date_set = set(DATE_COLS)
    for c in KEEP_COLS:
        if c not in df.columns:
            if c == "Pcs":
                df[c] = 1.0
            elif c in num_set:
                df[c] = 0.0
            elif c in date_set:
                df[c] = pd.NaT
            elif c == "Year":
                df[c] = np.nan
            else:
                df[c] = "-"

    df = df[KEEP_COLS].copy()
    for c in DATE_COLS:
        df[c] = pd.to_datetime(df[c], errors="coerce")
    df["Year"] = normalize_year_series(df)

    for c in NUM_COLS:
        df[c] = _parse_numeric_col(df[c])
    df["Pcs"] = df["Pcs"].replace(0, 1.0)

    id_set = set(ID_STR_COLS)
    str_cols = [c for c in KEEP_COLS if c not in num_set and c not in date_set and c != "Year"]
    for c in str_cols:
        if c in id_set:
            df[c] = _clean_int_str(df[c])
        else:
            df[c] = _normalize_blank_to_dash(df[c])

    if return_meta:
        return df, matched_cols, raw_cols
    return df


def inject_public_security_shield():
    """Apply toolbar/download hiding, anti-copy CSS, print-blocker, and focus-loss screenshot shield on public view."""
    st.markdown("""
    <style>
        [data-testid="stHeader"] {
            background: transparent !important;
            visibility: visible !important;
            opacity: 1 !important;
        }
        [data-testid="stToolbar"] {
            visibility: visible !important;
            opacity: 1 !important;
            pointer-events: auto !important;
        }
        section[data-testid="stSidebar"],
        [data-testid="stSidebarHeader"],
        [data-testid="stSidebarCollapseButton"],
        [data-testid="stExpandSidebarButton"],
        [data-testid="stSidebarCollapsedControl"],
        [data-testid="collapsedControl"] {
            visibility: visible !important;
            opacity: 1 !important;
            pointer-events: auto !important;
        }
        [data-testid="stToolbarActions"],
        [data-testid="stMainMenu"],
        [data-testid="stAppDeployButton"],
        [data-testid="stElementToolbar"],
        .modebar,
        .modebar-container {
            display: none !important;
            visibility: hidden !important;
        }
        html, body, .stApp, .stApp * {
            -webkit-user-select: none !important;
            -moz-user-select: none !important;
            -ms-user-select: none !important;
            user-select: none !important;
            -webkit-touch-callout: none !important;
            -webkit-user-drag: none !important;
        }
        .stApp input, .stApp textarea {
            -webkit-user-select: text !important;
            user-select: text !important;
        }
        @media print {
            html, body, .stApp, * {
                display: none !important;
                visibility: hidden !important;
            }
        }
        iframe[srcdoc][height="0"] { display: none !important; }
    </style>
    """, unsafe_allow_html=True)

    components.html("""
    <script>
    (function() {
        try {
            const w = window.parent;
            const d = w.document;
            if (!d || w.__sarPublicShieldInstalled) return;
            w.__sarPublicShieldInstalled = true;

            let curtain = d.getElementById("sar-privacy-curtain");
            if (!curtain) {
                curtain = d.createElement("div");
                curtain.id = "sar-privacy-curtain";
                curtain.style.cssText = [
                    "position:fixed", "inset:0", "z-index:2147483647",
                    "display:none", "flex-direction:column", "align-items:center", "justify-content:center",
                    "background:rgba(10,14,22,0.96)", "backdrop-filter:blur(22px)", "-webkit-backdrop-filter:blur(22px)",
                    "color:#f8fafc", "font-family:Century Gothic,CenturyGothic,sans-serif", "text-align:center", "padding:24px", "cursor:pointer"
                ].join(";");
                curtain.innerHTML = (
                    '<div style="display:inline-flex;align-items:center;justify-content:center;width:62px;height:62px;border-radius:16px;background:rgba(22,163,74,0.16);border:1px solid rgba(34,197,94,0.42);margin-bottom:14px;">' +
                    '<svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#4ade80" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' +
                    '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><rect x="9" y="11" width="6" height="5" rx="1"/><path d="M10 11V9a2 2 0 1 1 4 0v2"/></svg></div>' +
                    '<div style="font-size:1.25rem;font-weight:700;margin-bottom:6px;">Protected View</div>' +
                    '<div style="font-size:0.9rem;opacity:0.8;">Data copy, print, and screen capture are restricted. Click here to resume.</div>'
                );
                curtain.addEventListener("click", function() {
                    curtain.style.display = "none";
                });
                d.body.appendChild(curtain);
            }

            let flashTimer = null;
            function showCurtain(autoHideMs) {
                curtain.style.display = "flex";
                if (flashTimer) clearTimeout(flashTimer);
                if (autoHideMs && autoHideMs > 0) {
                    flashTimer = setTimeout(function() {
                        if (d.hasFocus && d.hasFocus()) curtain.style.display = "none";
                    }, autoHideMs);
                }
            }
            function hideCurtain() {
                if (flashTimer) clearTimeout(flashTimer);
                curtain.style.display = "none";
            }

            function isEditable(el) {
                if (!el) return false;
                const tag = (el.tagName || "").toUpperCase();
                return tag === "INPUT" || tag === "TEXTAREA" || el.isContentEditable;
            }

            d.addEventListener("contextmenu", function(e) { e.preventDefault(); }, true);
            d.addEventListener("copy", function(e) { e.preventDefault(); }, true);
            d.addEventListener("cut", function(e) { e.preventDefault(); }, true);
            d.addEventListener("dragstart", function(e) { e.preventDefault(); }, true);
            d.addEventListener("selectstart", function(e) {
                if (!isEditable(e.target)) e.preventDefault();
            }, true);

            d.addEventListener("keydown", function(e) {
                const k = (e.key || "").toLowerCase();
                const mod = e.ctrlKey || e.metaKey;
                if (k === "printscreen" || e.keyCode === 44) {
                    e.preventDefault();
                    showCurtain(2200);
                    if (w.navigator && w.navigator.clipboard && w.navigator.clipboard.writeText) {
                        w.navigator.clipboard.writeText("").catch(function(){});
                    }
                    return false;
                }
                if (e.key === "F12") {
                    e.preventDefault();
                    return false;
                }
                if (mod && e.shiftKey && (k === "i" || k === "j" || k === "c" || k === "s" || k === "3" || k === "4" || k === "5")) {
                    e.preventDefault();
                    if (k === "s" || k === "3" || k === "4" || k === "5") showCurtain(2200);
                    return false;
                }
                if (mod && (k === "c" || k === "x" || k === "a" || k === "p" || k === "s" || k === "u")) {
                    if (isEditable(e.target) && (k === "a" || k === "x")) return true;
                    e.preventDefault();
                    return false;
                }
            }, true);

            d.addEventListener("keyup", function(e) {
                if ((e.key || "").toLowerCase() === "printscreen" || e.keyCode === 44) {
                    showCurtain(2200);
                    if (w.navigator && w.navigator.clipboard && w.navigator.clipboard.writeText) {
                        w.navigator.clipboard.writeText("").catch(function(){});
                    }
                }
            }, true);

            w.addEventListener("blur", function() {
                w.setTimeout(function() {
                    const active = d.activeElement;
                    if (active && active.tagName === "IFRAME") {
                        const info = ((active.src || "") + " " + (active.title || "")).toLowerCase();
                        if (info.indexOf("sar_drag_slicer") >= 0 || info.indexOf("sar_sortable_table") >= 0) return;
                    }
                    if (!d.hasFocus || !d.hasFocus()) showCurtain(0);
                }, 35);
            });
            w.addEventListener("focus", function() { hideCurtain(); });
            d.addEventListener("visibilitychange", function() {
                if (d.hidden) showCurtain(0);
                else hideCurtain();
            });
            w.addEventListener("beforeprint", function() { showCurtain(0); });
        } catch (err) {}
    })();
    </script>
    """, height=0)


def _sl(arr, idx):
    return arr if idx is None else arr[idx]


def _fmt_compact_usd(val):
    sign = "-" if val < 0 else ""
    av = abs(float(val))
    if av >= 1_000_000:
        return f"{sign}${av / 1_000_000:.2f}M"
    if av >= 1_000:
        return f"{sign}${av / 1_000:.1f}K"
    return f"{sign}${av:,.0f}"


def _month_invoice_totals(store, idx):
    """Return {(calendar_year, month): invoice_amount_sum} for active months in idx."""
    cy = _sl(store["yr_arr"], idx)
    mo = _sl(store["m_arr"], idx)
    valid = (cy > 0) & (mo >= 1) & (mo <= 12)
    if not valid.any():
        return {}
    cy_v = cy[valid].astype(np.int32)
    mo_v = mo[valid].astype(np.int32)
    net_v = _sl(store["net"], idx)[valid]
    min_y = int(cy_v.min())
    max_y = int(cy_v.max())
    n_slots = (max_y - min_y + 1) * 12
    comp = (cy_v - min_y) * 12 + (mo_v - 1)
    sums = np.bincount(comp, weights=net_v, minlength=n_slots)
    cnts = np.bincount(comp, minlength=n_slots)
    out = {}
    for k in np.flatnonzero(cnts > 0):
        yk = min_y + int(k // 12)
        mk = int(k % 12) + 1
        out[(yk, mk)] = float(sums[k])
    return out


def compute_mom_and_daily_kpis(store, idx_f, idx_attr, tot_net, date_range, sel_year):
    """Compute (mom_card_dict, daily_card_dict) for the Executive Dashboard KPI row."""
    # --- 1) Latest (Current) Month Sold Amount + Previous Month +/- % ---
    m_f = _month_invoice_totals(store, idx_f)
    mom_card = {
        "icon": "calendar",
        "title": "Current Month",
        "value": "$0.00",
        "sub": "No valid dates",
        "tooltip": "No valid invoice dates available for Current Month Sold Amount.",
    }
    if m_f:
        sorted_ym = sorted(m_f.keys())
        curr_ym = sorted_ym[-1]
        curr_amt = m_f[curr_ym]
        prev_ym = None
        prev_amt = None
        if len(sorted_ym) >= 2:
            prev_ym = sorted_ym[-2]
            prev_amt = m_f[prev_ym]
        else:
            prev_cal = (curr_ym[0] - 1, 12) if curr_ym[1] == 1 else (curr_ym[0], curr_ym[1] - 1)
            m_attr = _month_invoice_totals(store, idx_attr)
            if prev_cal in m_attr:
                prev_ym = prev_cal
                prev_amt = m_attr[prev_cal]

        curr_lbl = f"{MONTH_NAMES[curr_ym[1]]}'{str(curr_ym[0])[-2:]}"
        card_title = f"{curr_lbl} Sale"
        if prev_ym is not None:
            prev_lbl = f"{MONTH_NAMES[prev_ym[1]]}'{str(prev_ym[0])[-2:]}"
            diff_amt = curr_amt - prev_amt
            if prev_amt != 0:
                mom_pct = (diff_amt / abs(prev_amt)) * 100.0
                is_pos = mom_pct >= 0
                diff_sign = "+" if diff_amt >= 0 else "-"
                mom_card = {
                    "icon": "mom_up" if is_pos else "mom_down",
                    "title": card_title,
                    "value": f"${curr_amt:,.2f}",
                    "sub": f"{mom_pct:+.2f}% vs {prev_lbl}",
                    "sub_cls": "kpi-sub-pos" if is_pos else "kpi-sub-neg",
                    "tooltip": (
                        f"{curr_lbl}: ${curr_amt:,.2f}  |  {prev_lbl}: ${prev_amt:,.2f}  |  "
                        f"Change: {diff_sign}${abs(diff_amt):,.2f} ({mom_pct:+.2f}%)"
                    ),
                }
            else:
                mom_card = {
                    "icon": "calendar",
                    "title": card_title,
                    "value": f"${curr_amt:,.2f}",
                    "sub": f"N/A vs {prev_lbl} ($0)",
                    "tooltip": f"{curr_lbl}: ${curr_amt:,.2f}  |  {prev_lbl}: $0.00",
                }
        else:
            mom_card = {
                "icon": "calendar",
                "title": card_title,
                "value": f"${curr_amt:,.2f}",
                "sub": "No prev month",
                "tooltip": f"{curr_lbl}: ${curr_amt:,.2f}  |  Previous month data unavailable.",
            }

    # --- 2) Per Day Sale (Invoice Amount$ / Calendar Days) ---
    d_arr = _sl(store["date_int"], idx_f)
    valid_d = d_arr[d_arr > -2147483648]
    opts = store["opts"]
    active_days = int(len(np.unique(valid_d))) if len(valid_d) > 0 else 0
    if len(valid_d) > 0:
        data_span_days = max(int(valid_d.max()) - int(valid_d.min()) + 1, 1)
        dr_is_custom = (
            len(date_range) == 2
            and opts.get("min_d") is not None
            and (date_range[0] != opts["min_d"] or date_range[1] != opts["max_d"])
        )
        if dr_is_custom:
            dr_span_days = max((date_range[1] - date_range[0]).days + 1, 1)
            if sel_year and dr_span_days > data_span_days + 31:
                cal_days = data_span_days
            else:
                cal_days = dr_span_days
        else:
            cal_days = data_span_days
    else:
        cal_days = 0

    if cal_days > 0:
        per_day_cal = tot_net / cal_days
        per_day_act = (tot_net / active_days) if active_days > 0 else 0.0
        sub_txt = (
            f"{cal_days:,} Day" if cal_days == 1
            else (f"{cal_days:,} Days" if active_days == cal_days else f"{cal_days:,} Days · {active_days:,} Active")
        )
        daily_card = {
            "icon": "daily_sale",
            "title": "Per Day Sale",
            "value": f"${per_day_cal:,.2f}",
            "sub": sub_txt,
            "tooltip": (
                f"Sold Amount: ${tot_net:,.2f}  |  Calendar Days: {cal_days:,} (${per_day_cal:,.2f}/day)  |  "
                f"Active Sale Days: {active_days:,} (${per_day_act:,.2f}/day)"
            ),
        }
    else:
        daily_card = {
            "icon": "daily_sale",
            "title": "Per Day Sale",
            "value": "$0.00",
            "sub": "No valid dates",
            "tooltip": "No valid invoice dates available for Per Day Sale calculation.",
        }

    return mom_card, daily_card


def build_summary_fast(store, idx, group_col):
    """Instant C-speed aggregation via np.bincount with zero-copy unfiltered fast path."""
    if group_col not in store.get("uniques", {}) or group_col not in store.get("codes", {}):
        n_rows = store.get("n", 0)
        sub_n = n_rows if idx is None else len(idx)
        if sub_n == 0:
            return pd.DataFrame(columns=[group_col, "Pcs", "Cts", "Cost", "Sold Amount", "PL", "Avg_Age", "Avg $/Ct", "P/L %"])
        tot_pcs = float(_sl(store["pcs"], idx).sum())
        tot_cts = float(_sl(store["cts"], idx).sum())
        tot_cost = float(_sl(store["cost"], idx).sum())
        tot_net = float(_sl(store["net"], idx).sum())
        tot_pl = float(_sl(store["pl"], idx).sum())
        age_c = float(_sl(store["age_cnt"], idx).sum())
        tot_avg_age = abs(round(float(_sl(store["age_sum"], idx).sum()) / age_c)) if age_c > 0 else 0
        return pd.DataFrame([
            {
                group_col: "-",
                "Pcs": tot_pcs,
                "Cts": tot_cts,
                "Cost": tot_cost,
                "Sold Amount": tot_net,
                "PL": tot_pl,
                "Avg_Age": tot_avg_age,
                "Avg $/Ct": (tot_net / tot_cts) if tot_cts > 0 else 0.0,
                "P/L %": (tot_pl / tot_cost) * 100.0 if tot_cost > 0 else 0.0,
            },
            {
                group_col: "GRAND TOTAL",
                "Pcs": tot_pcs,
                "Cts": tot_cts,
                "Cost": tot_cost,
                "Sold Amount": tot_net,
                "PL": tot_pl,
                "Avg_Age": tot_avg_age,
                "Avg $/Ct": (tot_net / tot_cts) if tot_cts > 0 else 0.0,
                "P/L %": (tot_pl / tot_cost) * 100.0 if tot_cost > 0 else 0.0,
            },
        ])
    u_list = store["uniques"][group_col]
    n_cats = len(u_list)
    c_sub = _sl(store["codes"][group_col], idx)

    pcs_arr = np.bincount(c_sub, weights=_sl(store["pcs"], idx), minlength=n_cats)
    cts_arr = np.bincount(c_sub, weights=_sl(store["cts"], idx), minlength=n_cats)
    cost_arr = np.bincount(c_sub, weights=_sl(store["cost"], idx), minlength=n_cats)
    net_arr = np.bincount(c_sub, weights=_sl(store["net"], idx), minlength=n_cats)
    pl_arr = np.bincount(c_sub, weights=_sl(store["pl"], idx), minlength=n_cats)
    age_sum_arr = np.bincount(c_sub, weights=_sl(store["age_sum"], idx), minlength=n_cats)
    age_cnt_arr = np.bincount(c_sub, weights=_sl(store["age_cnt"], idx), minlength=n_cats)

    active = (pcs_arr > 0) | (net_arr != 0) | (cost_arr != 0)
    g = pd.DataFrame({
        group_col: np.array(u_list, dtype=object)[active],
        "Pcs": pcs_arr[active],
        "Cts": cts_arr[active],
        "Cost": cost_arr[active],
        "Sold Amount": net_arr[active],
        "PL": pl_arr[active],
        "Avg_Age": np.where(age_cnt_arr[active] > 0, np.abs(np.round(age_sum_arr[active] / age_cnt_arr[active])), 0.0),
    })
    g["Avg $/Ct"] = np.where(g["Cts"] > 0, g["Sold Amount"] / g["Cts"], 0.0)
    g["P/L %"] = np.where(g["Cost"] > 0, (g["PL"] / g["Cost"]) * 100, 0.0)
    g = g.sort_values("Sold Amount", ascending=False)

    tot_cts = float(g["Cts"].sum())
    tot_cost = float(g["Cost"].sum())
    tot_net = float(g["Sold Amount"].sum())
    tot_pl = float(g["PL"].sum())
    tot_age_s = float(age_sum_arr.sum())
    tot_age_c = float(age_cnt_arr.sum())
    tot_avg_age = abs(round(tot_age_s / tot_age_c)) if tot_age_c > 0 else 0

    total_row = pd.DataFrame([{
        group_col: "GRAND TOTAL",
        "Pcs": float(g["Pcs"].sum()),
        "Cts": tot_cts,
        "Cost": tot_cost,
        "Sold Amount": tot_net,
        "PL": tot_pl,
        "Avg_Age": tot_avg_age,
        "Avg $/Ct": tot_net / tot_cts if tot_cts > 0 else 0.0,
        "P/L %": (tot_pl / tot_cost) * 100 if tot_cost > 0 else 0.0,
    }])
    return pd.concat([g, total_row], ignore_index=True)


def export_excel(summary_df, sheet_name="Summary"):
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="xlsxwriter") as writer:
        summary_df.to_excel(writer, index=False, sheet_name=sheet_name)
        wb = writer.book
        ws = writer.sheets[sheet_name]
        ws.freeze_panes(1, 0)
        ws.set_row(0, 26)
        base_font = {"font_name": "Century Gothic", "font_size": 10}
        hdr_fmt = wb.add_format({
            **base_font, "bold": True, "bg_color": "#1f2937", "font_color": "#ffffff",
            "border": 1, "align": "center", "valign": "vcenter"
        })
        dim_fmt = wb.add_format({**base_font, "bold": True, "bg_color": "#eef2f7", "right": 1, "border_color": "#cbd5e1"})
        txt_fmt = wb.add_format(base_font)
        curr_fmt = wb.add_format({**base_font, "num_format": "$#,##0.00"})
        dec_fmt = wb.add_format({**base_font, "num_format": "#,##0.00"})
        pct_fmt = wb.add_format({**base_font, "num_format": '0.00"%"'})
        int_fmt = wb.add_format({**base_font, "num_format": "#,##0"})

        tot_base = {**base_font, "bold": True, "bg_color": "#e2e8f0", "top": 1, "bottom": 6}
        tot_txt = wb.add_format(tot_base)
        tot_curr = wb.add_format({**tot_base, "num_format": "$#,##0.00"})
        tot_dec = wb.add_format({**tot_base, "num_format": "#,##0.00"})
        tot_pct = wb.add_format({**tot_base, "num_format": '0.00"%"'})
        tot_int = wb.add_format({**tot_base, "num_format": "#,##0"})

        for col_idx, col_name in enumerate(summary_df.columns):
            ws.write(0, col_idx, col_name, hdr_fmt)
            width = max(len(str(col_name)) + 4, 14)
            if col_name in ["Cost", "Sold Amount", "PL", "Avg $/Ct"]:
                ws.set_column(col_idx, col_idx, width, curr_fmt)
            elif col_name == "Cts":
                ws.set_column(col_idx, col_idx, width, dec_fmt)
            elif col_name == "P/L %":
                ws.set_column(col_idx, col_idx, width, pct_fmt)
            elif col_name in ["Pcs", "Avg_Age"]:
                ws.set_column(col_idx, col_idx, width, int_fmt)
            elif col_idx == 0:
                ws.set_column(col_idx, col_idx, 24, dim_fmt)
            else:
                ws.set_column(col_idx, col_idx, 24, txt_fmt)

        if not summary_df.empty and str(summary_df.iloc[-1, 0]) == "GRAND TOTAL":
            last_row = len(summary_df)
            ws.set_row(last_row, 22)
            for col_idx, col_name in enumerate(summary_df.columns):
                val = summary_df.iloc[-1, col_idx]
                if col_name in ["Cost", "Sold Amount", "PL", "Avg $/Ct"]:
                    ws.write(last_row, col_idx, val, tot_curr)
                elif col_name == "Cts":
                    ws.write(last_row, col_idx, val, tot_dec)
                elif col_name == "P/L %":
                    ws.write(last_row, col_idx, val, tot_pct)
                elif col_name in ["Pcs", "Avg_Age"]:
                    ws.write(last_row, col_idx, val, tot_int)
                else:
                    ws.write(last_row, col_idx, val, tot_txt)
    return buf.getvalue()






def _compute_parent_tree_base(store, idx, parent_col="Customer Name"):
    """Compute sorted parent totals once per filter state in pure NumPy (~8 ms for 1.2L rows)."""
    p_uniques = store["uniques"][parent_col]
    n_p = len(p_uniques)
    p_sub = _sl(store["codes"][parent_col], idx)
    pcs_w = _sl(store["pcs"], idx)
    cts_w = _sl(store["cts"], idx)
    cost_w = _sl(store["cost"], idx)
    net_w = _sl(store["net"], idx)
    pl_w = _sl(store["pl"], idx)
    age_s_w = _sl(store["age_sum"], idx)
    age_c_w = _sl(store["age_cnt"], idx)

    p_pcs = np.bincount(p_sub, weights=pcs_w, minlength=n_p)
    p_cts = np.bincount(p_sub, weights=cts_w, minlength=n_p)
    p_cost = np.bincount(p_sub, weights=cost_w, minlength=n_p)
    p_net = np.bincount(p_sub, weights=net_w, minlength=n_p)
    p_pl = np.bincount(p_sub, weights=pl_w, minlength=n_p)
    p_as = np.bincount(p_sub, weights=age_s_w, minlength=n_p)
    p_ac = np.bincount(p_sub, weights=age_c_w, minlength=n_p)

    p_active = np.flatnonzero((p_pcs > 0) | (p_net != 0) | (p_cost != 0))
    p_ord = p_active[np.argsort(-p_net[p_active], kind="mergesort")]

    p_rank = np.full(n_p, -1, dtype=np.int32)
    p_rank[p_ord] = np.arange(len(p_ord), dtype=np.int32)

    p_avg_age = np.where(p_ac[p_ord] > 0, np.abs(np.round(p_as[p_ord] / p_ac[p_ord])), 0.0).astype(np.int32)
    tot_ac = float(p_ac.sum())
    tot_age = int(abs(round(float(p_as.sum()) / tot_ac))) if tot_ac > 0 else 0

    return {
        "n_p": n_p,
        "n_act": len(p_ord),
        "p_rank": p_rank,
        "p_lbl": [str(p_uniques[i]) for i in p_ord],
        "p_pcs": np.rint(p_pcs[p_ord]).astype(np.int64).tolist(),
        "p_cts": np.round(p_cts[p_ord], 2).tolist(),
        "p_cost": np.round(p_cost[p_ord], 2).tolist(),
        "p_sold": np.round(p_net[p_ord], 2).tolist(),
        "p_pl": np.round(p_pl[p_ord], 2).tolist(),
        "p_age": p_avg_age.tolist(),
        "tot": [
            int(round(float(p_pcs[p_ord].sum()))),
            round(float(p_cts[p_ord].sum()), 2),
            round(float(p_cost[p_ord].sum()), 2),
            round(float(p_net[p_ord].sum()), 2),
            round(float(p_pl[p_ord].sum()), 2),
            tot_age,
        ],
    }


def build_tree_json_fast(store, idx, parent_col="Customer Name", child_col="Year", parent_base=None):
    """Build compact columnar JSON string for 2-level Tree Table in ~20-60 ms (zero DataFrames, zero string formatting)."""
    if (
        parent_col not in store.get("uniques", {})
        or parent_col not in store.get("codes", {})
    ):
        return json.dumps({
            "p_lbl": [], "p_pcs": [], "p_cts": [], "p_cost": [], "p_sold": [], "p_pl": [], "p_age": [],
            "ch_off": [0], "c_lbl": [], "c_id": [], "c_pcs": [], "c_cts": [], "c_cost": [], "c_sold": [], "c_pl": [], "c_age": [],
            "tot": [0, 0.0, 0.0, 0.0, 0.0, 0],
        }, separators=(",", ":"))

    pb = parent_base if parent_base is not None else _compute_parent_tree_base(store, idx, parent_col)
    n_act = pb["n_act"]
    if n_act == 0:
        return json.dumps({
            "p_lbl": [], "p_pcs": [], "p_cts": [], "p_cost": [], "p_sold": [], "p_pl": [], "p_age": [],
            "ch_off": [0], "c_lbl": [], "c_id": [], "c_pcs": [], "c_cts": [], "c_cost": [], "c_sold": [], "c_pl": [], "c_age": [],
            "tot": pb["tot"],
        }, separators=(",", ":"))

    if child_col not in store.get("uniques", {}) or child_col not in store.get("codes", {}):
        ch_off = list(range(n_act + 1))
        return json.dumps({
            "p_lbl": pb["p_lbl"], "p_pcs": pb["p_pcs"], "p_cts": pb["p_cts"],
            "p_cost": pb["p_cost"], "p_sold": pb["p_sold"], "p_pl": pb["p_pl"], "p_age": pb["p_age"],
            "ch_off": ch_off, "c_lbl": ["-"], "c_id": [0] * n_act,
            "c_pcs": pb["p_pcs"], "c_cts": pb["p_cts"], "c_cost": pb["p_cost"],
            "c_sold": pb["p_sold"], "c_pl": pb["p_pl"], "c_age": pb["p_age"],
            "tot": pb["tot"],
        }, separators=(",", ":"))

    c_uniques = store["uniques"][child_col]
    n_p = pb["n_p"]
    n_c = len(c_uniques)
    p_rank = pb["p_rank"]

    p_sub = _sl(store["codes"][parent_col], idx)
    c_sub = _sl(store["codes"][child_col], idx)
    pcs_w = _sl(store["pcs"], idx)
    cts_w = _sl(store["cts"], idx)
    cost_w = _sl(store["cost"], idx)
    net_w = _sl(store["net"], idx)
    pl_w = _sl(store["pl"], idx)
    age_s_w = _sl(store["age_sum"], idx)
    age_c_w = _sl(store["age_cnt"], idx)

    total_slots = n_p * n_c
    if total_slots <= 500_000:
        comp = p_sub.astype(np.int32) * n_c + c_sub.astype(np.int32)
        c_pcs = np.bincount(comp, weights=pcs_w, minlength=total_slots)
        c_cts = np.bincount(comp, weights=cts_w, minlength=total_slots)
        c_cost = np.bincount(comp, weights=cost_w, minlength=total_slots)
        c_net = np.bincount(comp, weights=net_w, minlength=total_slots)
        c_pl = np.bincount(comp, weights=pl_w, minlength=total_slots)
        c_as = np.bincount(comp, weights=age_s_w, minlength=total_slots)
        c_ac = np.bincount(comp, weights=age_c_w, minlength=total_slots)
        active = np.flatnonzero((c_pcs > 0) | (c_net != 0) | (c_cost != 0))
        p_idx = active // n_c
        c_idx = active % n_c
        pcs_v, cts_v, cost_v, net_v, pl_v, as_v, ac_v = (
            c_pcs[active], c_cts[active], c_cost[active], c_net[active], c_pl[active], c_as[active], c_ac[active]
        )
    else:
        comp = p_sub.astype(np.int64) * n_c + c_sub.astype(np.int64)
        uniq_k, inv = np.unique(comp, return_inverse=True)
        n_u = len(uniq_k)
        c_pcs = np.bincount(inv, weights=pcs_w, minlength=n_u)
        c_cts = np.bincount(inv, weights=cts_w, minlength=n_u)
        c_cost = np.bincount(inv, weights=cost_w, minlength=n_u)
        c_net = np.bincount(inv, weights=net_w, minlength=n_u)
        c_pl = np.bincount(inv, weights=pl_w, minlength=n_u)
        c_as = np.bincount(inv, weights=age_s_w, minlength=n_u)
        c_ac = np.bincount(inv, weights=age_c_w, minlength=n_u)
        active = np.flatnonzero((c_pcs > 0) | (c_net != 0) | (c_cost != 0))
        ak = uniq_k[active]
        p_idx = (ak // n_c).astype(np.int32)
        c_idx = (ak % n_c).astype(np.int32)
        pcs_v, cts_v, cost_v, net_v, pl_v, as_v, ac_v = (
            c_pcs[active], c_cts[active], c_cost[active], c_net[active], c_pl[active], c_as[active], c_ac[active]
        )

    pr_child = p_rank[p_idx]
    valid_c = pr_child >= 0
    if not valid_c.all():
        pr_child, c_idx = pr_child[valid_c], c_idx[valid_c]
        pcs_v, cts_v, cost_v, net_v, pl_v, as_v, ac_v = (
            pcs_v[valid_c], cts_v[valid_c], cost_v[valid_c], net_v[valid_c], pl_v[valid_c], as_v[valid_c], ac_v[valid_c]
        )

    ch_ord = np.lexsort((-net_v, pr_child))
    pr_s = pr_child[ch_ord]
    c_idx_s = c_idx[ch_ord]
    pcs_s = np.rint(pcs_v[ch_ord]).astype(np.int64)
    cts_s = np.round(cts_v[ch_ord], 2)
    cost_s = np.round(cost_v[ch_ord], 2)
    net_s = np.round(net_v[ch_ord], 2)
    pl_s = np.round(pl_v[ch_ord], 2)
    age_s = np.where(ac_v[ch_ord] > 0, np.abs(np.round(as_v[ch_ord] / ac_v[ch_ord])), 0.0).astype(np.int32)

    ch_counts = np.bincount(pr_s, minlength=n_act)
    ch_offsets = np.empty(n_act + 1, dtype=np.int32)
    ch_offsets[0] = 0
    np.cumsum(ch_counts, out=ch_offsets[1:])

    payload = {
        "p_lbl": pb["p_lbl"],
        "p_pcs": pb["p_pcs"],
        "p_cts": pb["p_cts"],
        "p_cost": pb["p_cost"],
        "p_sold": pb["p_sold"],
        "p_pl": pb["p_pl"],
        "p_age": pb["p_age"],
        "ch_off": ch_offsets.tolist(),
        "c_lbl": [str(x) for x in c_uniques],
        "c_id": c_idx_s.tolist(),
        "c_pcs": pcs_s.tolist(),
        "c_cts": cts_s.tolist(),
        "c_cost": cost_s.tolist(),
        "c_sold": net_s.tolist(),
        "c_pl": pl_s.tolist(),
        "c_age": age_s.tolist(),
        "tot": pb["tot"],
    }
    return json.dumps(payload, separators=(",", ":"))


def build_tree_summary_fast(store, idx, parent_col="Customer Name", child_col="Year"):
    """Fast vectorized 2-level tree aggregation: fixed parent_col -> dynamic child_col breakdown."""
    parent_df = build_summary_fast(store, idx, parent_col)
    metric_cols = ["Pcs", "Cts", "Cost", "Sold Amount", "PL", "Avg_Age", "Avg $/Ct", "P/L %"]
    if parent_df.empty:
        return parent_df, {}

    if (
        parent_col not in store.get("uniques", {})
        or child_col not in store.get("uniques", {})
        or parent_col not in store.get("codes", {})
        or child_col not in store.get("codes", {})
    ):
        children_map = {}
        body = parent_df[parent_df[parent_col].astype(str) != "GRAND TOTAL"]
        for _, row in body.iterrows():
            rec = {child_col: "-"}
            for mc in metric_cols:
                rec[mc] = row[mc]
            children_map[str(row[parent_col])] = pd.DataFrame([rec])
        return parent_df, children_map

    p_uniques = store["uniques"][parent_col]
    c_uniques = store["uniques"][child_col]
    n_p = len(p_uniques)
    n_c = len(c_uniques)
    if n_p == 0 or n_c == 0:
        return parent_df, {}

    p_sub = _sl(store["codes"][parent_col], idx)
    c_sub = _sl(store["codes"][child_col], idx)
    if len(p_sub) == 0:
        return parent_df, {}

    pcs_w = _sl(store["pcs"], idx)
    cts_w = _sl(store["cts"], idx)
    cost_w = _sl(store["cost"], idx)
    net_w = _sl(store["net"], idx)
    pl_w = _sl(store["pl"], idx)
    age_s_w = _sl(store["age_sum"], idx)
    age_c_w = _sl(store["age_cnt"], idx)

    total_slots = n_p * n_c
    if total_slots <= 500_000:
        comp = p_sub.astype(np.int32) * n_c + c_sub.astype(np.int32)
        pcs_arr = np.bincount(comp, weights=pcs_w, minlength=total_slots)
        cts_arr = np.bincount(comp, weights=cts_w, minlength=total_slots)
        cost_arr = np.bincount(comp, weights=cost_w, minlength=total_slots)
        net_arr = np.bincount(comp, weights=net_w, minlength=total_slots)
        pl_arr = np.bincount(comp, weights=pl_w, minlength=total_slots)
        age_sum_arr = np.bincount(comp, weights=age_s_w, minlength=total_slots)
        age_cnt_arr = np.bincount(comp, weights=age_c_w, minlength=total_slots)
        active = np.flatnonzero((pcs_arr > 0) | (net_arr != 0) | (cost_arr != 0))
        p_idx = active // n_c
        c_idx = active % n_c
        pcs_v = pcs_arr[active]
        cts_v = cts_arr[active]
        cost_v = cost_arr[active]
        net_v = net_arr[active]
        pl_v = pl_arr[active]
        age_s_v = age_sum_arr[active]
        age_c_v = age_cnt_arr[active]
    else:
        comp = p_sub.astype(np.int64) * n_c + c_sub.astype(np.int64)
        uniq_k, inv = np.unique(comp, return_inverse=True)
        n_u = len(uniq_k)
        pcs_arr = np.bincount(inv, weights=pcs_w, minlength=n_u)
        cts_arr = np.bincount(inv, weights=cts_w, minlength=n_u)
        cost_arr = np.bincount(inv, weights=cost_w, minlength=n_u)
        net_arr = np.bincount(inv, weights=net_w, minlength=n_u)
        pl_arr = np.bincount(inv, weights=pl_w, minlength=n_u)
        age_sum_arr = np.bincount(inv, weights=age_s_w, minlength=n_u)
        age_cnt_arr = np.bincount(inv, weights=age_c_w, minlength=n_u)
        active = np.flatnonzero((pcs_arr > 0) | (net_arr != 0) | (cost_arr != 0))
        act_keys = uniq_k[active]
        p_idx = (act_keys // n_c).astype(np.int32)
        c_idx = (act_keys % n_c).astype(np.int32)
        pcs_v = pcs_arr[active]
        cts_v = cts_arr[active]
        cost_v = cost_arr[active]
        net_v = net_arr[active]
        pl_v = pl_arr[active]
        age_s_v = age_sum_arr[active]
        age_c_v = age_cnt_arr[active]

    if len(p_idx) == 0:
        return parent_df, {}

    avg_age_v = np.where(age_c_v > 0, np.abs(np.round(age_s_v / age_c_v)), 0.0)
    avg_ct_v = np.where(cts_v > 0, net_v / cts_v, 0.0)
    pl_pct_v = np.where(cost_v > 0, (pl_v / cost_v) * 100.0, 0.0)

    c_names_arr = np.array(c_uniques, dtype=object)
    flat_df = pd.DataFrame({
        "_p_code": p_idx,
        child_col: c_names_arr[c_idx],
        "Pcs": pcs_v,
        "Cts": cts_v,
        "Cost": cost_v,
        "Sold Amount": net_v,
        "PL": pl_v,
        "Avg_Age": avg_age_v,
        "Avg $/Ct": avg_ct_v,
        "P/L %": pl_pct_v,
    })
    flat_df = flat_df.sort_values(["_p_code", "Sold Amount"], ascending=[True, False])

    children_map = {}
    for p_code, grp in flat_df.groupby("_p_code", sort=False):
        p_name = str(p_uniques[int(p_code)])
        children_map[p_name] = grp.drop(columns=["_p_code"]).reset_index(drop=True)

    return parent_df, children_map


def export_tree_excel(parent_df, children_map, parent_col, child_col, parent_order=None, child_order=None, sheet_name="Tree Summary"):
    """Export 2-level Tree Pivot Table to Excel with native +/- collapsible outline rows and Century Gothic formatting."""
    ordered_parent_df = apply_custom_row_order(parent_df, parent_order) if parent_order else parent_df
    cols = [f"{parent_col} › {child_col}"] + [c for c in ordered_parent_df.columns if c != parent_col]

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="xlsxwriter") as writer:
        wb = writer.book
        ws = wb.add_worksheet(sheet_name[:31])
        ws.freeze_panes(1, 1)
        ws.outline_settings(True, False, True, False)
        ws.set_row(0, 26)

        base_font = {"font_name": "Century Gothic", "font_size": 10}
        hdr_fmt = wb.add_format({
            **base_font, "bold": True, "bg_color": "#1f2937", "font_color": "#ffffff",
            "border": 1, "align": "center", "valign": "vcenter"
        })
        p_base = {**base_font, "bold": True, "bg_color": "#e8eef7", "top": 1, "bottom": 1, "border_color": "#cbd5e1"}
        p_lbl_fmt = wb.add_format({**p_base, "align": "left"})
        p_curr = wb.add_format({**p_base, "num_format": "$#,##0.00"})
        p_dec = wb.add_format({**p_base, "num_format": "#,##0.00"})
        p_pct = wb.add_format({**p_base, "num_format": '0.00"%"'})
        p_int = wb.add_format({**p_base, "num_format": "#,##0"})

        c_lbl_fmt = wb.add_format({**base_font, "indent": 2, "align": "left", "bg_color": "#ffffff"})
        c_curr = wb.add_format({**base_font, "num_format": "$#,##0.00"})
        c_dec = wb.add_format({**base_font, "num_format": "#,##0.00"})
        c_pct = wb.add_format({**base_font, "num_format": '0.00"%"'})
        c_int = wb.add_format({**base_font, "num_format": "#,##0"})

        tot_base = {**base_font, "bold": True, "bg_color": "#dbe4f0", "top": 2, "bottom": 6}
        tot_lbl = wb.add_format({**tot_base, "align": "left"})
        tot_curr = wb.add_format({**tot_base, "num_format": "$#,##0.00"})
        tot_dec = wb.add_format({**tot_base, "num_format": "#,##0.00"})
        tot_pct = wb.add_format({**tot_base, "num_format": '0.00"%"'})
        tot_int = wb.add_format({**tot_base, "num_format": "#,##0"})

        for ci, col_name in enumerate(cols):
            ws.write(0, ci, col_name, hdr_fmt)
            ws.set_column(ci, ci, 30 if ci == 0 else max(len(str(col_name)) + 5, 14))

        def _pick_fmt(col_name, tier):
            if tier == "parent":
                if col_name in ["Cost", "Sold Amount", "PL", "Avg $/Ct"]:
                    return p_curr
                if col_name == "Cts":
                    return p_dec
                if col_name == "P/L %":
                    return p_pct
                if col_name in ["Pcs", "Avg_Age"]:
                    return p_int
                return p_lbl_fmt
            if tier == "child":
                if col_name in ["Cost", "Sold Amount", "PL", "Avg $/Ct"]:
                    return c_curr
                if col_name == "Cts":
                    return c_dec
                if col_name == "P/L %":
                    return c_pct
                if col_name in ["Pcs", "Avg_Age"]:
                    return c_int
                return c_lbl_fmt
            if col_name in ["Cost", "Sold Amount", "PL", "Avg $/Ct"]:
                return tot_curr
            if col_name == "Cts":
                return tot_dec
            if col_name == "P/L %":
                return tot_pct
            if col_name in ["Pcs", "Avg_Age"]:
                return tot_int
            return tot_lbl

        r_idx = 1
        metric_cols = [c for c in ordered_parent_df.columns if c != parent_col]
        for _, p_row in ordered_parent_df.iterrows():
            p_name = str(p_row[parent_col])
            is_tot = (p_name == "GRAND TOTAL")
            tier = "total" if is_tot else "parent"
            ws.set_row(r_idx, 22 if is_tot else 21)
            ws.write(r_idx, 0, p_name, _pick_fmt(cols[0], tier))
            for ci, mc in enumerate(metric_cols, start=1):
                ws.write(r_idx, ci, p_row[mc], _pick_fmt(mc, tier))
            r_idx += 1

            if not is_tot:
                ch_df = children_map.get(p_name)
                if ch_df is not None and not ch_df.empty:
                    if child_order:
                        ch_df = apply_custom_row_order(ch_df, child_order)
                    for _, c_row in ch_df.iterrows():
                        ws.set_row(r_idx, 19, None, {"level": 1})
                        ws.write(r_idx, 0, str(c_row[child_col]), _pick_fmt(cols[0], "child"))
                        for ci, mc in enumerate(metric_cols, start=1):
                            ws.write(r_idx, ci, c_row[mc], _pick_fmt(mc, "child"))
                        r_idx += 1

    return buf.getvalue()


PLOTLY_FONT = dict(family="Century Gothic, CenturyGothic, AppleGothic, Didact Gothic, sans-serif", size=13)

PLOTLY_HOVERLABEL = dict(
    bgcolor="rgba(15, 23, 42, 0.96)",
    bordercolor="#38bdf8",
    font=dict(
        family=PLOTLY_FONT["family"],
        size=14,
        color="#f8fafc",
    ),
    align="left",
    namelength=0,
)


def _build_rich_hover_html(title, pcs, cts, cost, sold, pl, pl_pct, share_pct=None):
    """Rich multi-metric hover tooltip with larger font and P/L % in brackets beside P/L Amount."""
    safe_t = html.escape(str(title))
    pl_v = float(pl)
    pct_v = float(pl_pct)
    pl_color = "#4ade80" if pl_v >= 0 else "#f87171"
    pct_color = "#4ade80" if pct_v >= 0 else "#f87171"
    pl_sign = "-" if pl_v < 0 else ""
    pl_str = f"{pl_sign}${abs(pl_v):,.2f}"
    lines = [
        f'<span style="font-size:15px;"><b>{safe_t}</b></span>',
        f'Pcs: <b>{float(pcs):,.0f}</b>',
        f'Cts: <b>{float(cts):,.2f}</b>',
        f'Cost Amount: <b>${float(cost):,.2f}</b>',
        f'Sold Amount: <b>${float(sold):,.2f}</b>',
        f'P/L Amount: <span style="color:{pl_color};"><b>{pl_str}</b></span> <span style="color:{pct_color};"><b>({pct_v:+.2f}%)</b></span>',
    ]
    if share_pct is not None:
        lines.append(f'Share: <b>{float(share_pct):.2f}%</b>')
    return "<br>".join(lines)

COUNTRY_GEO_MAP = {
    "INDIA": ("IND", 20.5937, 78.9629),
    "HONG KONG": ("HKG", 22.3193, 114.1694),
    "HONGKONG": ("HKG", 22.3193, 114.1694),
    "HK": ("HKG", 22.3193, 114.1694),
    "UNITED STATES OF AMERICA": ("USA", 39.8283, -98.5795),
    "UNITED STATES": ("USA", 39.8283, -98.5795),
    "USA": ("USA", 39.8283, -98.5795),
    "U.S.A.": ("USA", 39.8283, -98.5795),
    "US": ("USA", 39.8283, -98.5795),
    "THAILAND": ("THA", 15.8700, 100.9925),
    "BELGIUM": ("BEL", 50.5039, 4.4699),
    "UNITED ARAB EMIRATES": ("ARE", 24.4539, 54.3773),
    "UAE": ("ARE", 24.4539, 54.3773),
    "U.A.E.": ("ARE", 24.4539, 54.3773),
    "DUBAI": ("ARE", 25.2048, 55.2708),
    "ISRAEL": ("ISR", 31.0461, 34.8516),
    "CHINA": ("CHN", 35.8617, 104.1954),
    "AUSTRALIA": ("AUS", -25.2744, 133.7751),
    "VIETNAM": ("VNM", 14.0583, 108.2772),
    "VIET NAM": ("VNM", 14.0583, 108.2772),
    "UNITED KINGDOM": ("GBR", 55.3781, -3.4360),
    "UK": ("GBR", 55.3781, -3.4360),
    "U.K.": ("GBR", 55.3781, -3.4360),
    "GREAT BRITAIN": ("GBR", 55.3781, -3.4360),
    "ENGLAND": ("GBR", 52.3555, -1.1743),
    "CAMBODIA": ("KHM", 12.5657, 104.9910),
    "SINGAPORE": ("SGP", 1.3521, 103.8198),
    "JAPAN": ("JPN", 36.2048, 138.2529),
    "SWITZERLAND": ("CHE", 46.8182, 8.2275),
    "GERMANY": ("DEU", 51.1657, 10.4515),
    "FRANCE": ("FRA", 46.2276, 2.2137),
    "ITALY": ("ITA", 41.8719, 12.5674),
    "CANADA": ("CAN", 56.1304, -106.3468),
    "SOUTH AFRICA": ("ZAF", -30.5595, 22.9375),
    "BOTSWANA": ("BWA", -22.3285, 24.6849),
    "NAMIBIA": ("NAM", -22.9576, 18.4904),
    "RUSSIA": ("RUS", 61.5240, 105.3188),
    "RUSSIAN FEDERATION": ("RUS", 61.5240, 105.3188),
    "TURKEY": ("TUR", 38.9637, 35.2433),
    "TURKIYE": ("TUR", 38.9637, 35.2433),
    "SOUTH KOREA": ("KOR", 35.9078, 127.7669),
    "KOREA": ("KOR", 35.9078, 127.7669),
    "REPUBLIC OF KOREA": ("KOR", 35.9078, 127.7669),
    "TAIWAN": ("TWN", 23.6978, 120.9605),
    "MALAYSIA": ("MYS", 4.2105, 101.9758),
    "INDONESIA": ("IDN", -0.7893, 113.9213),
    "NETHERLANDS": ("NLD", 52.1326, 5.2913),
    "SPAIN": ("ESP", 40.4637, -3.7492),
    "NEW ZEALAND": ("NZL", -40.9006, 174.8860),
    "SAUDI ARABIA": ("SAU", 23.8859, 45.0792),
    "QATAR": ("QAT", 25.3548, 51.1839),
    "KUWAIT": ("KWT", 29.3117, 47.4818),
    "BAHRAIN": ("BHR", 26.0667, 50.5577),
    "OMAN": ("OMN", 21.4735, 55.9754),
    "SRI LANKA": ("LKA", 7.8731, 80.7718),
    "NEPAL": ("NPL", 28.3949, 84.1240),
    "BANGLADESH": ("BGD", 23.6850, 90.3563),
    "PHILIPPINES": ("PHL", 12.8797, 121.7740),
    "MYANMAR": ("MMR", 21.9162, 95.9560),
    "LAOS": ("LAO", 19.8563, 102.4955),
    "MACAU": ("MAC", 22.1987, 113.5439),
    "MACAO": ("MAC", 22.1987, 113.5439),
    "POLAND": ("POL", 51.9194, 19.1451),
    "AUSTRIA": ("AUT", 47.5162, 14.5501),
    "SWEDEN": ("SWE", 60.1282, 18.6435),
    "NORWAY": ("NOR", 60.4720, 8.4689),
    "DENMARK": ("DNK", 56.2639, 9.5018),
    "FINLAND": ("FIN", 61.9241, 25.7482),
    "IRELAND": ("IRL", 53.1424, -7.6921),
    "PORTUGAL": ("PRT", 39.3999, -8.2245),
    "GREECE": ("GRC", 39.0742, 21.8243),
    "CZECH REPUBLIC": ("CZE", 49.8175, 15.4730),
    "CZECHIA": ("CZE", 49.8175, 15.4730),
    "HUNGARY": ("HUN", 47.1625, 19.5033),
    "ROMANIA": ("ROU", 45.9432, 24.9668),
    "UKRAINE": ("UKR", 48.3794, 31.1656),
    "LUXEMBOURG": ("LUX", 49.8153, 6.1296),
    "ARMENIA": ("ARM", 40.0691, 45.0382),
    "CYPRUS": ("CYP", 35.1264, 33.4299),
    "LEBANON": ("LBN", 33.8547, 35.8623),
    "JORDAN": ("JOR", 30.5852, 36.2384),
    "EGYPT": ("EGY", 26.8206, 30.8025),
    "MAURITIUS": ("MUS", -20.3484, 57.5522),
    "KENYA": ("KEN", -0.0236, 37.9062),
    "NIGERIA": ("NGA", 9.0820, 8.6753),
    "MOROCCO": ("MAR", 31.7917, -7.0926),
    "MEXICO": ("MEX", 23.6345, -102.5528),
    "BRAZIL": ("BRA", -14.2350, -51.9253),
    "ARGENTINA": ("ARG", -38.4161, -63.6167),
    "CHILE": ("CHL", -35.6751, -71.5430),
    "COLOMBIA": ("COL", 4.5709, -74.2973),
    "PERU": ("PER", -9.1900, -75.0152),
    "PANAMA": ("PAN", 8.5380, -80.7821),
    "PAKISTAN": ("PAK", 30.3753, 69.3451),
}


def make_country_world_map(c_df, m_col, m_short, chart_metric):
    """Interactive World Choropleth + Hub Bubble Map so small diamond hubs (Hong Kong, Belgium, Israel, UAE, Singapore) pop clearly."""
    is_pct = (chart_metric == "P/L %")
    df = c_df.copy()
    df["_clean_c"] = df["Customer Country"].astype(str).str.strip()
    df = df[~df["_clean_c"].str.lower().isin(["", "-", "unknown", "nan", "none"])].copy()
    if is_pct:
        if "_Cost" in df.columns:
            df = df[df["_Cost"] > 0].copy()
        df = df.sort_values(m_col, ascending=False).reset_index(drop=True)
    else:
        df = df[df[m_col] > 0].sort_values(m_col, ascending=False).reset_index(drop=True)

    tot_val = float(df[m_col].sum()) if (not df.empty and not is_pct) else 0.0

    def _fmt_val(v):
        if chart_metric == "Sold Amount ($)":
            return f"${v:,.2f}"
        if chart_metric == "P/L %":
            return f"{v:+.2f}%"
        if chart_metric == "Cts":
            return f"{v:,.2f} Cts"
        return f"{v:,.0f} Pcs"

    has_rich = {"_Pcs", "_Cts", "_Cost", "_Sold", "_PL"}.issubset(df.columns)
    has_pl_cost = ("_PL" in df.columns) and ("_Cost" in df.columns)
    mapped_rows, unmapped_rows = [], []
    for _, row in df.iterrows():
        cname = row["_clean_c"]
        val = float(row[m_col])
        pcs_v = float(row["_Pcs"]) if has_rich else 0.0
        cts_v = float(row["_Cts"]) if has_rich else 0.0
        cost_v = float(row["_Cost"]) if has_pl_cost else 0.0
        sold_v = float(row["_Sold"]) if has_rich else (val if chart_metric == "Sold Amount ($)" else 0.0)
        pl_v = float(row["_PL"]) if has_pl_cost else 0.0
        pl_pct_v = (pl_v / cost_v * 100.0) if cost_v > 0 else (val if is_pct else 0.0)
        share = (val / tot_val * 100.0) if (not is_pct and tot_val > 0) else 0.0
        if has_rich:
            hover_txt = _build_rich_hover_html(
                cname, pcs_v, cts_v, cost_v, sold_v, pl_v, pl_pct_v,
                share_pct=None if is_pct else share,
            )
        elif is_pct:
            hover_txt = (
                f"<b>{cname}</b><br>P/L %: <b>{_fmt_val(val)}</b>"
                + (f"<br>P/L: <b>${pl_v:,.2f}</b><br>Cost: <b>${cost_v:,.2f}</b>" if has_pl_cost else "")
            )
        else:
            hover_txt = f"<b>{cname}</b><br>{m_short}: <b>{_fmt_val(val)}</b><br>Share: <b>{share:.2f}%</b>"
        geo_info = COUNTRY_GEO_MAP.get(cname.upper())
        rec = {
            "Country": cname,
            "Val": val,
            "Share": share,
            "_Pcs": pcs_v,
            "_Cts": cts_v,
            "_Cost": cost_v,
            "_Sold": sold_v,
            "_PL": pl_v,
            "Hover": hover_txt,
        }
        if geo_info:
            rec["ISO3"], rec["Lat"], rec["Lon"] = geo_info
            mapped_rows.append(rec)
        else:
            unmapped_rows.append(rec)

    fig = go.Figure()
    colorscale = [
        [0.0, "#ef4444"],   # Red (Min / Low)
        [0.5, "#facc15"],   # Yellow (Mid)
        [1.0, "#22c55e"],   # Green (Max / High)
    ]

    iso_agg = None
    m_pdf = None
    if mapped_rows:
        m_pdf = pd.DataFrame(mapped_rows)
        # Aggregate if aliases map to the same ISO3 for choropleth polygons
        if has_rich:
            iso_agg = m_pdf.groupby("ISO3", as_index=False).agg(
                Country=("Country", "first"),
                Val=("Val", "sum"),
                Share=("Share", "sum"),
                _Pcs=("_Pcs", "sum"),
                _Cts=("_Cts", "sum"),
                _Cost=("_Cost", "sum"),
                _Sold=("_Sold", "sum"),
                _PL=("_PL", "sum"),
            )
            iso_pl_pct = np.where(iso_agg["_Cost"] > 0, (iso_agg["_PL"] / iso_agg["_Cost"]) * 100.0, 0.0)
            if is_pct:
                iso_agg["Val"] = iso_pl_pct
            iso_agg["Hover"] = [
                _build_rich_hover_html(c, p, ct, co, so, pl, pp, share_pct=None if is_pct else sh)
                for c, p, ct, co, so, pl, pp, sh in zip(
                    iso_agg["Country"], iso_agg["_Pcs"], iso_agg["_Cts"],
                    iso_agg["_Cost"], iso_agg["_Sold"], iso_agg["_PL"], iso_pl_pct, iso_agg["Share"],
                )
            ]
        elif is_pct and has_pl_cost:
            iso_agg = m_pdf.groupby("ISO3", as_index=False).agg(
                Country=("Country", "first"),
                _PL=("_PL", "sum"),
                _Cost=("_Cost", "sum"),
            )
            iso_agg["Val"] = np.where(iso_agg["_Cost"] > 0, (iso_agg["_PL"] / iso_agg["_Cost"]) * 100.0, 0.0)
            iso_agg["Hover"] = [
                f"<b>{c}</b><br>P/L %: <b>{_fmt_val(v)}</b><br>P/L: <b>${p:,.2f}</b><br>Cost: <b>${co:,.2f}</b>"
                for c, v, p, co in zip(iso_agg["Country"], iso_agg["Val"], iso_agg["_PL"], iso_agg["_Cost"])
            ]
        elif is_pct:
            iso_agg = m_pdf.groupby("ISO3", as_index=False).agg(
                Country=("Country", "first"),
                Val=("Val", "mean"),
            )
            iso_agg["Hover"] = [
                f"<b>{c}</b><br>P/L %: <b>{_fmt_val(v)}</b>"
                for c, v in zip(iso_agg["Country"], iso_agg["Val"])
            ]
        else:
            iso_agg = m_pdf.groupby("ISO3", as_index=False).agg(
                Country=("Country", "first"),
                Val=("Val", "sum"),
                Share=("Share", "sum"),
            )
            iso_agg["Hover"] = [
                f"<b>{c}</b><br>{m_short}: <b>{_fmt_val(v)}</b><br>Share: <b>{s:.2f}%</b>"
                for c, v, s in zip(iso_agg["Country"], iso_agg["Val"], iso_agg["Share"])
            ]

    all_vals = []
    if iso_agg is not None and not iso_agg.empty:
        all_vals.extend(iso_agg["Val"].astype(float).tolist())
    if unmapped_rows:
        all_vals.extend(float(r["Val"]) for r in unmapped_rows)

    if is_pct:
        if all_vals:
            z_min, z_max = min(all_vals), max(all_vals)
            if z_max <= z_min:
                z_min, z_max = z_min - 1.0, z_max + 1.0
        else:
            z_min, z_max = -5.0, 5.0
    else:
        z_min = 0.0
        z_max = max(all_vals) if all_vals else 1.0
        if z_max <= z_min:
            z_max = z_min + 1.0

    cb_prefix = "$" if chart_metric == "Sold Amount ($)" else ""
    cb_suffix = "%" if is_pct else ""
    colorbar_cfg = dict(
        title=dict(text=f"<b>{m_short}</b>", font=dict(family=PLOTLY_FONT["family"], size=11)),
        thickness=12,
        len=0.76,
        y=0.5,
        yanchor="middle",
        x=1.0,
        xanchor="left",
        xpad=14,
        tickprefix=f"<b>{cb_prefix}",
        ticksuffix=f"{cb_suffix}</b>",
        tickfont=dict(family=PLOTLY_FONT["family"], size=10),
    )

    if iso_agg is not None:
        fig.add_trace(go.Choropleth(
            locations=iso_agg["ISO3"],
            locationmode="ISO-3",
            z=iso_agg["Val"],
            zmin=z_min,
            zmax=z_max,
            text=iso_agg["Hover"],
            hovertemplate="%{text}<extra></extra>",
            colorscale=colorscale,
            marker_line_color="rgba(148, 163, 184, 0.55)",
            marker_line_width=0.75,
            colorbar=colorbar_cfg,
        ))

        if is_pct:
            size_src = m_pdf["_Cost"].abs() if (has_pl_cost and float(m_pdf["_Cost"].max()) > 0) else m_pdf["Val"].abs()
            max_s = float(size_src.max()) if len(size_src) else 1.0
            max_s = max_s if max_s > 0 else 1.0
            sizes = [7.5 + 17.5 * ((max(float(v), 0.0) / max_s) ** 0.45) for v in size_src]
        else:
            max_v = float(m_pdf["Val"].max()) if len(m_pdf) else 1.0
            max_v = max_v if max_v > 0 else 1.0
            sizes = [7.5 + 17.5 * ((max(float(v), 0.0) / max_v) ** 0.45) for v in m_pdf["Val"]]
        fig.add_trace(go.Scattergeo(
            lat=m_pdf["Lat"],
            lon=m_pdf["Lon"],
            text=m_pdf["Hover"],
            hovertemplate="%{text}<extra></extra>",
            mode="markers",
            showlegend=False,
            marker=dict(
                size=sizes,
                color=m_pdf["Val"],
                colorscale=colorscale,
                cmin=z_min,
                cmax=z_max,
                showscale=False,
                opacity=0.88,
                line=dict(color="#ffffff", width=1.15),
            ),
        ))

    if unmapped_rows:
        u_pdf = pd.DataFrame(unmapped_rows)
        fig.add_trace(go.Choropleth(
            locations=u_pdf["Country"],
            locationmode="country names",
            z=u_pdf["Val"],
            zmin=z_min,
            zmax=z_max,
            text=u_pdf["Hover"],
            hovertemplate="%{text}<extra></extra>",
            colorscale=colorscale,
            showscale=(iso_agg is None),
            colorbar=colorbar_cfg if iso_agg is None else None,
            marker_line_color="rgba(148, 163, 184, 0.55)",
            marker_line_width=0.75,
        ))

    fig.update_layout(
        font=PLOTLY_FONT,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        title=None,
        height=395,
        hoverlabel=PLOTLY_HOVERLABEL,
        margin=dict(t=22, b=10, l=40, r=96),
        annotations=[
            dict(
                text="<b>Country</b>",
                x=0.0,
                y=0.5,
                xref="paper",
                yref="paper",
                xshift=-22,
                xanchor="center",
                yanchor="middle",
                textangle=-90,
                showarrow=False,
                font=dict(family=PLOTLY_FONT["family"], size=12),
            )
        ],
        geo=dict(
            domain=dict(x=[0.0, 1.0], y=[0.0, 1.0]),
            projection_type="natural earth",
            showframe=False,
            showcoastlines=True,
            coastlinecolor="rgba(148, 163, 184, 0.38)",
            showland=True,
            landcolor="rgba(148, 163, 184, 0.14)",
            showocean=True,
            oceancolor="rgba(0, 0, 0, 0)",
            showcountries=True,
            countrycolor="rgba(148, 163, 184, 0.28)",
            bgcolor="rgba(0, 0, 0, 0)",
        ),
    )
    return fig
DRILL_LEVELS = ["Year", "Month", "Week"]

TREND_METRICS = {
    "Sold Amount ($)": {"col": "Sold_Amount", "y_title": "Sold Amount ($)", "title": "Sold Amount ($)", "hover": "$%{y:,.2f}"},
    "P/L ($)": {"col": "PL", "y_title": "P/L ($)", "title": "P/L ($)", "hover": "$%{y:,.2f}"},
    "P/L %": {"col": "PL_Pct", "y_title": "P/L %", "title": "P/L %", "hover": "%{y:+.2f}%"},
    "Cts": {"col": "Cts", "y_title": "Total Cts", "title": "Cts", "hover": "%{y:,.2f} Cts"},
    "Pcs": {"col": "Pcs", "y_title": "Stones (Pcs)", "title": "Pcs", "hover": "%{y:,.0f} Pcs"},
}


def _fmt_trend_label(val, metric_key):
    if pd.isna(val):
        return ""
    if metric_key == "Sale $/Cts":
        return f"{val:,.2f}"
    if metric_key == "P/L %":
        return f"{val:+.2f}%"
    if metric_key in ("Sold Amount ($)", "P/L ($)"):
        sign = "-" if val < 0 else ""
        av = abs(val)
        if av >= 1_000_000:
            return f"{sign}${av / 1_000_000:.2f}M"
        if av >= 1_000:
            return f"{sign}${av / 1_000:.1f}K"
        return f"{sign}${av:,.0f}"
    if metric_key == "Cts":
        return f"{val / 1_000:.1f}K" if abs(val) >= 10_000 else f"{val:,.1f}"
    return f"{val / 1_000:.1f}K" if abs(val) >= 10_000 else f"{val:,.0f}"

def build_trend_df_fast(store, idx_f, drill_level="Month"):
    """Fast vectorized aggregation for Year, Month, or true-chronological Week drill levels."""
    if drill_level == "Year":
        y_codes = _sl(store["codes"]["Year"], idx_f)
        y_uniques = store["uniques"]["Year"]
        n_y = len(y_uniques)
        net_k = np.bincount(y_codes, weights=_sl(store["net"], idx_f), minlength=n_y)
        pl_k = np.bincount(y_codes, weights=_sl(store["pl"], idx_f), minlength=n_y)
        cost_k = np.bincount(y_codes, weights=_sl(store["cost"], idx_f), minlength=n_y)
        cts_k = np.bincount(y_codes, weights=_sl(store["cts"], idx_f), minlength=n_y)
        pcs_k = np.bincount(y_codes, weights=_sl(store["pcs"], idx_f), minlength=n_y)
        rows = []
        for yi in range(n_y):
            yr_str = str(y_uniques[yi]).strip()
            if yr_str in ("Unknown", "-"):
                continue
            net_v, pl_v, cost_v, cts_v, pcs_v = float(net_k[yi]), float(pl_k[yi]), float(cost_k[yi]), float(cts_k[yi]), float(pcs_k[yi])
            if not ((pcs_v > 0) or (cts_v > 0) or (net_v != 0) or (pl_v != 0)):
                continue
            rows.append({
                "X_Bottom": "",
                "X_Top": yr_str,
                "Hover_Lbl": yr_str,
                "Sold_Amount": net_v, "PL": pl_v, "Cost": cost_v, "Cts": cts_v, "Pcs": pcs_v,
                "Sale_Per_Ct": (net_v / cts_v) if cts_v > 0 else 0.0,
                "PL_Pct": (pl_v / cost_v * 100.0) if cost_v > 0 else 0.0,
                "Has_Data": True,
                "_sort_k": yr_str,
            })
        return pd.DataFrame(rows).sort_values("_sort_k").reset_index(drop=True) if rows else pd.DataFrame()

    m_arr = _sl(store["m_arr"], idx_f)
    cy_arr = _sl(store["yr_arr"], idx_f)
    if drill_level == "Month":
        valid = (cy_arr > 0) & (m_arr >= 1) & (m_arr <= 12)
        if not valid.any():
            return pd.DataFrame()
        sub_idx = np.flatnonzero(valid).astype(np.int32) if idx_f is None else idx_f[valid]
        cy_v = cy_arr[valid].astype(np.int32)
        m_v = m_arr[valid].astype(np.int32)

        min_cy = int(cy_v.min())
        max_cy = int(cy_v.max())
        n_cy = max_cy - min_cy + 1
        comp = (cy_v - min_cy) * 13 + m_v
        max_k = n_cy * 13

        net_k = np.bincount(comp, weights=store["net"][sub_idx], minlength=max_k)
        pl_k = np.bincount(comp, weights=store["pl"][sub_idx], minlength=max_k)
        cost_k = np.bincount(comp, weights=store["cost"][sub_idx], minlength=max_k)
        cts_k = np.bincount(comp, weights=store["cts"][sub_idx], minlength=max_k)
        pcs_k = np.bincount(comp, weights=store["pcs"][sub_idx], minlength=max_k)
        active = np.flatnonzero((pcs_k > 0) | (cts_k > 0) | (net_k != 0) | (pl_k != 0))

        rows = []
        for k in active:
            cy_off, mi = int(k // 13), int(k % 13)
            cy_val = min_cy + cy_off
            if mi < 1 or mi > 12:
                continue
            net_v, pl_v, cost_v, cts_v, pcs_v = float(net_k[k]), float(pl_k[k]), float(cost_k[k]), float(cts_k[k]), float(pcs_k[k])
            m_lbl = f"{MONTH_NAMES[mi]}'{str(cy_val)[-2:]}"
            rows.append({
                "X_Bottom": "",
                "X_Top": m_lbl,
                "Hover_Lbl": f"{MONTH_NAMES[mi]} {cy_val}",
                "Sold_Amount": net_v, "PL": pl_v, "Cost": cost_v, "Cts": cts_v, "Pcs": pcs_v,
                "Sale_Per_Ct": (net_v / cts_v) if cts_v > 0 else 0.0,
                "PL_Pct": (pl_v / cost_v * 100.0) if cost_v > 0 else 0.0,
                "Has_Data": True,
                "_sort_key": cy_val * 100 + mi,
            })
        return pd.DataFrame(rows).sort_values("_sort_key").reset_index(drop=True) if rows else pd.DataFrame()

    # Week level: true chronological (Calendar Year, Month, Week 1..5)
    w_arr = _sl(store["w_arr"], idx_f)
    valid = (cy_arr > 0) & (m_arr >= 1) & (m_arr <= 12) & (w_arr >= 1) & (w_arr <= 5)
    if not valid.any():
        return pd.DataFrame()
    sub_idx = np.flatnonzero(valid).astype(np.int32) if idx_f is None else idx_f[valid]
    cy_v = cy_arr[valid].astype(np.int32)
    m_v = m_arr[valid].astype(np.int32)
    w_v = w_arr[valid].astype(np.int32)

    min_cy = int(cy_v.min())
    max_cy = int(cy_v.max())
    n_cy = max_cy - min_cy + 1
    comp = ((cy_v - min_cy) * 13 + m_v) * 6 + w_v
    max_k = n_cy * 13 * 6

    net_k = np.bincount(comp, weights=store["net"][sub_idx], minlength=max_k)
    pl_k = np.bincount(comp, weights=store["pl"][sub_idx], minlength=max_k)
    cost_k = np.bincount(comp, weights=store["cost"][sub_idx], minlength=max_k)
    cts_k = np.bincount(comp, weights=store["cts"][sub_idx], minlength=max_k)
    pcs_k = np.bincount(comp, weights=store["pcs"][sub_idx], minlength=max_k)
    active = np.flatnonzero((pcs_k > 0) | (cts_k > 0) | (net_k != 0) | (pl_k != 0))

    rows = []
    for k in active:
        ym_k, wi = int(k // 6), int(k % 6)
        cy_off, mi = int(ym_k // 13), int(ym_k % 13)
        cy_val = min_cy + cy_off
        if mi < 1 or mi > 12 or wi < 1 or wi > 5:
            continue
        net_v, pl_v, cost_v, cts_v, pcs_v = float(net_k[k]), float(pl_k[k]), float(cost_k[k]), float(cts_k[k]), float(pcs_k[k])
        m_grp_lbl = f"{MONTH_NAMES[mi]}'{str(cy_val)[-2:]}"
        rows.append({
            "X_Bottom": m_grp_lbl,
            "X_Top": f"W{wi}",
            "Hover_Lbl": f"{MONTH_NAMES[mi]} {cy_val} - Week {wi}",
            "Sold_Amount": net_v, "PL": pl_v, "Cost": cost_v, "Cts": cts_v, "Pcs": pcs_v,
            "Sale_Per_Ct": (net_v / cts_v) if cts_v > 0 else 0.0,
            "PL_Pct": (pl_v / cost_v * 100.0) if cost_v > 0 else 0.0,
            "Has_Data": True,
            "_sort_key": cy_val * 1000 + mi * 10 + wi,
        })
    return pd.DataFrame(rows).sort_values("_sort_key").reset_index(drop=True) if rows else pd.DataFrame()

def get_year_monthly_fast(store, idx_attr, year_val, month_order_key, drill_level="Month"):
    """Year Comparison aggregation supporting Year, Month, and Week drill levels."""
    yr_code = store["code_maps"]["Year"].get(str(year_val), -1)
    y_codes = _sl(store["codes"]["Year"], idx_attr)
    yr_mask = (y_codes == yr_code)
    yr_str = str(year_val).strip()

    if drill_level == "Year":
        sub_idx = np.flatnonzero(yr_mask).astype(np.int32) if idx_attr is None else idx_attr[yr_mask]
        net_v = float(store["net"][sub_idx].sum()) if len(sub_idx) else 0.0
        pl_v = float(store["pl"][sub_idx].sum()) if len(sub_idx) else 0.0
        cost_v = float(store["cost"][sub_idx].sum()) if len(sub_idx) else 0.0
        cts_v = float(store["cts"][sub_idx].sum()) if len(sub_idx) else 0.0
        pcs_v = float(store["pcs"][sub_idx].sum()) if len(sub_idx) else 0.0
        has_act = (pcs_v > 0) or (cts_v > 0) or (net_v != 0) or (pl_v != 0)
        return pd.DataFrame([{
            "Seq_Idx": 0, "X_Bottom": "", "X_Top": yr_str, "Hover_Lbl": yr_str,
            "Month_Only": yr_str, "Sold_Amount": net_v, "PL": pl_v, "Cost": cost_v,
            "Cts": cts_v, "Pcs": pcs_v,
            "Sale_Per_Ct": (net_v / cts_v) if cts_v > 0 else 0.0,
            "PL_Pct": (pl_v / cost_v * 100.0) if cost_v > 0 else 0.0,
            "Has_Data": has_act,
        }])

    m_sub = _sl(store["m_arr"], idx_attr)
    order = MONTH_ORDERS[month_order_key]

    if drill_level == "Month":
        valid = yr_mask & (m_sub >= 1) & (m_sub <= 12)
        sub_idx = np.flatnonzero(valid).astype(np.int32) if idx_attr is None else idx_attr[valid]
        m_valid = m_sub[valid]
        net_m = np.bincount(m_valid, weights=store["net"][sub_idx], minlength=13)
        pl_m = np.bincount(m_valid, weights=store["pl"][sub_idx], minlength=13)
        cost_m = np.bincount(m_valid, weights=store["cost"][sub_idx], minlength=13)
        cts_m = np.bincount(m_valid, weights=store["cts"][sub_idx], minlength=13)
        pcs_m = np.bincount(m_valid, weights=store["pcs"][sub_idx], minlength=13)

        yr_digits = "".join(ch for ch in yr_str[:4] if ch.isdigit())
        base_yr = int(yr_digits) if len(yr_digits) == 4 else None
        start_m = order[0]

        rows = []
        for seq_i, m in enumerate(order):
            net_v, pl_v, cost_v, cts_v, pcs_v = float(net_m[m]), float(pl_m[m]), float(cost_m[m]), float(cts_m[m]), float(pcs_m[m])
            has_act = (pcs_v > 0) or (cts_v > 0) or (net_v != 0) or (pl_v != 0)
            if base_yr is not None:
                disp_yr = base_yr if (start_m == 1 or m >= start_m) else (base_yr + 1)
                x_lbl = f"{MONTH_NAMES[m]}'{str(disp_yr)[-2:]}"
                hov_lbl = f"{MONTH_NAMES[m]} {disp_yr} ({yr_str})"
            else:
                x_lbl = MONTH_NAMES[m]
                hov_lbl = f"{MONTH_NAMES[m]} {yr_str}"
            rows.append({
                "Seq_Idx": seq_i, "X_Bottom": "", "X_Top": x_lbl,
                "Hover_Lbl": hov_lbl, "Month_Only": MONTH_NAMES[m],
                "Sold_Amount": net_v, "PL": pl_v, "Cost": cost_v, "Cts": cts_v, "Pcs": pcs_v,
                "Sale_Per_Ct": (net_v / cts_v) if cts_v > 0 else 0.0,
                "PL_Pct": (pl_v / cost_v * 100.0) if cost_v > 0 else 0.0,
                "Has_Data": has_act,
            })
        return pd.DataFrame(rows)

    w_sub = _sl(store["w_arr"], idx_attr)
    valid = yr_mask & (m_sub >= 1) & (m_sub <= 12) & (w_sub >= 1) & (w_sub <= 5)
    sub_idx = np.flatnonzero(valid).astype(np.int32) if idx_attr is None else idx_attr[valid]
    comp = m_sub[valid].astype(np.int32) * 6 + w_sub[valid].astype(np.int32)
    net_k = np.bincount(comp, weights=store["net"][sub_idx], minlength=13 * 6)
    pl_k = np.bincount(comp, weights=store["pl"][sub_idx], minlength=13 * 6)
    cost_k = np.bincount(comp, weights=store["cost"][sub_idx], minlength=13 * 6)
    cts_k = np.bincount(comp, weights=store["cts"][sub_idx], minlength=13 * 6)
    pcs_k = np.bincount(comp, weights=store["pcs"][sub_idx], minlength=13 * 6)

    rows = []
    seq_i = 0
    for m in order:
        m_has_any = any(
            (pcs_k[m * 6 + w] > 0) or (cts_k[m * 6 + w] > 0) or (net_k[m * 6 + w] != 0) or (pl_k[m * 6 + w] != 0)
            for w in range(1, 6)
        )
        if not m_has_any:
            rows.append({
                "Seq_Idx": seq_i, "X_Bottom": MONTH_NAMES[m], "X_Top": "W1",
                "Hover_Lbl": f"{MONTH_NAMES[m]} {yr_str} - Week 1", "Month_Only": f"{MONTH_NAMES[m]} W1",
                "Sold_Amount": 0.0, "PL": 0.0, "Cost": 0.0, "Cts": 0.0, "Pcs": 0.0,
                "Sale_Per_Ct": 0.0, "PL_Pct": 0.0, "Has_Data": False,
            })
            seq_i += 1
            continue
        for w in range(1, 6):
            k = m * 6 + w
            net_v, pl_v, cost_v, cts_v, pcs_v = float(net_k[k]), float(pl_k[k]), float(cost_k[k]), float(cts_k[k]), float(pcs_k[k])
            has_act = (pcs_v > 0) or (cts_v > 0) or (net_v != 0) or (pl_v != 0)
            if has_act:
                rows.append({
                    "Seq_Idx": seq_i, "X_Bottom": MONTH_NAMES[m], "X_Top": f"W{w}",
                    "Hover_Lbl": f"{MONTH_NAMES[m]} {yr_str} - Week {w}", "Month_Only": f"{MONTH_NAMES[m]} W{w}",
                    "Sold_Amount": net_v, "PL": pl_v, "Cost": cost_v, "Cts": cts_v, "Pcs": pcs_v,
                    "Sale_Per_Ct": (net_v / cts_v) if cts_v > 0 else 0.0,
                    "PL_Pct": (pl_v / cost_v * 100.0) if cost_v > 0 else 0.0,
                    "Has_Data": True,
                })
                seq_i += 1
    return pd.DataFrame(rows)

def make_excel_style_line_chart(m_df, metric_key, title_text, line_color="#3b82f6", height=400, y_range=None):
    """Excel-style line chart using strict integer X positions (zero zig-zags & exact badge alignment)."""
    m_meta = TREND_METRICS[metric_key]
    val_col = m_meta["col"]
    n_pts = len(m_df)

    y_vals = [
        float(v) if has_d else np.nan
        for v, has_d in zip(m_df[val_col], m_df["Has_Data"])
    ]
    valid_indices = [i for i, v in enumerate(y_vals) if not pd.isna(v)]

    max_i = max(valid_indices, key=lambda i: y_vals[i]) if len(valid_indices) >= 2 else None
    min_i = min(valid_indices, key=lambda i: y_vals[i]) if len(valid_indices) >= 2 else None
    if max_i == min_i:
        max_i = min_i = None

    use_multi = bool((m_df["X_Bottom"].astype(str).str.len() > 0).any())
    x_pos = list(range(n_pts))

    marker_colors, marker_sizes = [], []
    base_sz = 5 if n_pts > 28 else 7
    for i in range(n_pts):
        if i == max_i:
            marker_colors.append("#22c55e")
            marker_sizes.append(10)
        elif i == min_i:
            marker_colors.append("#ef4444")
            marker_sizes.append(10)
        else:
            marker_colors.append(line_color)
            marker_sizes.append(base_sz)

    _hex = line_color.lstrip("#")
    fill_rgba = (
        f"rgba({int(_hex[0:2], 16)}, {int(_hex[2:4], 16)}, {int(_hex[4:6], 16)}, 0.22)"
        if len(_hex) == 6
        else "rgba(59, 130, 246, 0.22)"
    )

    hover_texts = [
        _build_rich_hover_html(lbl, pcs_v, cts_v, cost_v, sold_v, pl_v, pl_pct_v) if has_d else ""
        for lbl, pcs_v, cts_v, cost_v, sold_v, pl_v, pl_pct_v, has_d in zip(
            m_df["Hover_Lbl"],
            m_df["Pcs"],
            m_df["Cts"],
            m_df["Cost"],
            m_df["Sold_Amount"],
            m_df["PL"],
            m_df["PL_Pct"],
            m_df["Has_Data"],
        )
    ]

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=x_pos,
        y=y_vals,
        mode="lines+markers",
        name=metric_key,
        customdata=hover_texts,
        fill="tozeroy",
        fillcolor=fill_rgba,
        line=dict(color=line_color, width=2.6 if n_pts <= 28 else 2.0),
        marker=dict(color=marker_colors, size=marker_sizes, line=dict(color="#ffffff", width=1.1)),
        hovertemplate="%{customdata}<extra></extra>",
        hoverlabel=PLOTLY_HOVERLABEL,
        connectgaps=False,
    ))

    annotations = []
    shapes = []
    show_all_labels = len(valid_indices) <= 28
    font_sz = 10 if n_pts > 15 else 11

    for i in valid_indices:
        if not show_all_labels and i not in (max_i, min_i):
            continue
        v = y_vals[i]
        lbl_txt = _fmt_trend_label(v, metric_key)
        if i == max_i:
            bg, brd, txt_c, y_off = "#16a34a", "#4ade80", "#ffffff", 18
        elif i == min_i:
            bg, brd, txt_c, y_off = "#dc2626", "#f87171", "#ffffff", 18
        else:
            bg, brd, txt_c, y_off = "rgba(30, 41, 59, 0.92)", "rgba(148, 163, 184, 0.45)", "#f8fafc", 16

        annotations.append(dict(
            x=i,
            y=v,
            xref="x",
            yref="y",
            text=f"<b>{lbl_txt}</b>" if i in (max_i, min_i) else lbl_txt,
            showarrow=False,
            yshift=y_off,
            bgcolor=bg,
            bordercolor=brd,
            borderwidth=1,
            borderpad=3,
            font=dict(size=font_sz, color=txt_c),
        ))

    tick_angle = 0 if n_pts <= 24 else (-45 if n_pts <= 45 else -90)
    bottom_margin = 52
    if use_multi and n_pts > 0:
        bottom_margin = 82 if tick_angle == -90 else 72
        plot_h = max(height - 32 - bottom_margin, 120)
        lbl_y = -(40 if tick_angle == -90 else 32) / plot_h
        div_y0 = -(56 if tick_angle == -90 else 46) / plot_h

        b_list = m_df["X_Bottom"].astype(str).tolist()
        groups = []
        g_start = 0
        for i in range(1, n_pts):
            if b_list[i] != b_list[g_start]:
                groups.append((b_list[g_start], g_start, i - 1))
                g_start = i
        groups.append((b_list[g_start], g_start, n_pts - 1))

        div_xs = [-0.5] + [end_i + 0.5 for _, _, end_i in groups]
        for dx in div_xs:
            shapes.append(dict(
                type="line",
                xref="x",
                yref="paper",
                x0=dx,
                x1=dx,
                y0=div_y0,
                y1=0.0,
                line=dict(color="rgba(148, 163, 184, 0.45)", width=1),
            ))

        grp_font_sz = 9 if len(groups) > 14 else 11
        for g_lbl, s_i, e_i in groups:
            annotations.append(dict(
                x=(s_i + e_i) / 2.0,
                y=lbl_y,
                xref="x",
                yref="paper",
                text=f"<b>{g_lbl}</b>",
                showarrow=False,
                font=dict(size=grp_font_sz, color="#94a3b8"),
                xanchor="center",
                yanchor="middle",
            ))

    y_bold_base = dict(
        title=dict(text=f"<b>{m_meta['y_title']}</b>", font=dict(family=PLOTLY_FONT["family"], size=12)),
        tickprefix="<b>",
        ticksuffix="%</b>" if metric_key == "P/L %" else "</b>",
        tickfont=dict(family=PLOTLY_FONT["family"], size=11),
        showgrid=True,
        gridcolor="rgba(148, 163, 184, 0.16)",
    )
    if y_range and y_range[0] < y_range[1]:
        y_cfg = {**y_bold_base, "range": list(y_range)}
    elif valid_indices:
        v_min = min(y_vals[i] for i in valid_indices)
        v_max = max(y_vals[i] for i in valid_indices)
        span = max(v_max - v_min, abs(v_max) * 0.25, 1.0)
        if metric_key == "Sale $/Cts":
            lo = max(0.0, v_min - span * 0.35)
        elif v_min >= 0 and metric_key != "P/L %":
            lo = 0.0
        else:
            lo = v_min - span * 0.22
        hi = v_max + span * 0.32
        y_cfg = {**y_bold_base, "range": [lo, hi]}
    else:
        y_cfg = y_bold_base

    fig.update_layout(
        font=PLOTLY_FONT,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        title=None,
        height=height,
        margin=dict(t=32, b=bottom_margin, l=64, r=28),
        xaxis=dict(
            type="linear",
            range=[-0.5, max(n_pts - 0.5, 0.5)],
            tickmode="array",
            tickvals=x_pos,
            ticktext=[f"<b>{t}</b>" for t in m_df["X_Top"].tolist()],
            tickangle=tick_angle,
            tickfont=dict(family=PLOTLY_FONT["family"], size=9 if n_pts > 40 else (10 if n_pts > 20 else 11)),
            showgrid=False,
            zeroline=False,
            showline=True,
            linecolor="rgba(148, 163, 184, 0.45)",
        ),
        yaxis=y_cfg,
        shapes=shapes,
        annotations=annotations,
        hoverlabel=PLOTLY_HOVERLABEL,
        showlegend=False,
    )
    return fig

APP_LOGO_SVG = (
    '<svg class="app-logo" width="44" height="44" viewBox="0 0 44 44" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<defs>'
    '<radialGradient id="sarBgEm" cx="84%" cy="16%" r="82%"><stop offset="0%" stop-color="#148a5b" stop-opacity="0.88"/><stop offset="100%" stop-color="#080e1b" stop-opacity="0"/></radialGradient>'
    '<radialGradient id="sarBgBl" cx="16%" cy="86%" r="85%"><stop offset="0%" stop-color="#1d4ed8" stop-opacity="0.72"/><stop offset="100%" stop-color="#080e1b" stop-opacity="0"/></radialGradient>'
    '<linearGradient id="sarBar1" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#38bdf8"/><stop offset="100%" stop-color="#0284c7"/></linearGradient>'
    '<linearGradient id="sarBar2" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#60a5fa"/><stop offset="100%" stop-color="#2563eb"/></linearGradient>'
    '<linearGradient id="sarBar3" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#4ade80"/><stop offset="100%" stop-color="#15803d"/></linearGradient>'
    '</defs>'
    '<rect x="2" y="2" width="40" height="40" rx="10" fill="#080e1b"/>'
    '<rect x="2" y="2" width="40" height="40" rx="10" fill="url(#sarBgEm)"/>'
    '<rect x="2" y="2" width="40" height="40" rx="10" fill="url(#sarBgBl)"/>'
    '<rect x="2.75" y="2.75" width="38.5" height="38.5" rx="9.25" stroke="#ffffff" stroke-opacity="0.24" stroke-width="1.25"/>'
    '<line x1="7" y1="15.5" x2="37" y2="15.5" stroke="#ffffff" stroke-opacity="0.08" stroke-width="1"/>'
    '<line x1="7" y1="25.5" x2="37" y2="25.5" stroke="#ffffff" stroke-opacity="0.08" stroke-width="1"/>'
    '<line x1="7" y1="35.5" x2="37" y2="35.5" stroke="#ffffff" stroke-opacity="0.08" stroke-width="1"/>'
    '<rect x="8.5" y="27.5" width="6.2" height="8.5" rx="1.8" fill="url(#sarBar1)"/>'
    '<rect x="18.9" y="22.5" width="6.2" height="13.5" rx="1.8" fill="url(#sarBar2)"/>'
    '<rect x="29.3" y="17" width="6.2" height="19" rx="1.8" fill="url(#sarBar3)"/>'
    '<path d="M9 22L18 15.5L24.5 18L33.5 9.8" stroke="#4ade80" stroke-opacity="0.45" stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round"/>'
    '<path d="M9 22L18 15.5L24.5 18L33.5 9.8" stroke="#f8fafc" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>'
    '<polygon points="36.2,7.4 30.2,9.2 34.4,13.5" fill="#4ade80"/>'
    '<circle cx="9" cy="22" r="2.1" fill="#38bdf8" stroke="#ffffff" stroke-width="1.1"/>'
    '<circle cx="18" cy="15.5" r="2.1" fill="#2563eb" stroke="#ffffff" stroke-width="1.1"/>'
    '</svg>'
)

# --- URL Route Check (?admin=1 -> Password-Protected Full Admin | Normal URL -> Reports-Only User Version) ---
_q_admin = str(st.query_params.get("admin", "")).strip()
wants_admin = (_q_admin == "1")

if wants_admin:
    if "admin_authenticated" not in st.session_state:
        st.session_state["admin_authenticated"] = False

    if not st.session_state["admin_authenticated"]:
        st.markdown("""
        <style>
            section[data-testid="stSidebar"],
            div[data-testid="stSidebarCollapsedControl"],
            div[data-testid="collapsedControl"],
            [data-testid="stExpandSidebarButton"],
            [data-testid="stSidebarCollapseButton"] {
                display: none !important;
            }
        </style>
        """, unsafe_allow_html=True)

        st.markdown(
            f'<div class="header-wrap"><div class="header-title-row">{APP_LOGO_SVG}'
            '<span class="main-title">Sales Analytics &amp; Reports</span></div></div>',
            unsafe_allow_html=True,
        )

        _, mid_col, _ = st.columns([1.25, 1.5, 1.25])
        with mid_col:
            with st.container(border=True):
                render_section_heading("Admin Login", icon="shield_lock")
                if not ADMIN_PASSWORD:
                    st.warning("Admin access enable karva mate Streamlit Secrets ma `ADMIN_PASSWORD` set karo.")
                else:
                    st.caption("Full Admin Dashboard, Excel Export ane Data Upload access karva password nakho.")
                    with st.form("admin_login_form", clear_on_submit=True):
                        pwd_input = st.text_input("Admin Password", type="password", placeholder="Enter admin password...")
                        submitted = st.form_submit_button("Unlock Admin Version", icon=":material/lock_open:", type="primary", use_container_width=True)
                        if submitted:
                            if hmac.compare_digest(pwd_input.strip(), ADMIN_PASSWORD):
                                st.session_state["admin_authenticated"] = True
                                st.rerun()
                            else:
                                st.error("Invalid password. Fari try karo.")
        st.stop()

    is_admin_url = True
else:
    is_admin_url = False
    inject_public_security_shield()

store = load_columnar_store(_schema_ver=6)
has_data = store is not None and store["n"] > 0

_title_period_html = ""
if has_data:
    _min_d_hdr = store["opts"].get("min_d")
    _max_d_hdr = store["opts"].get("max_d")
    if _min_d_hdr is not None and _max_d_hdr is not None:
        _period_txt = f"{_min_d_hdr.strftime('%d-%m-%Y')} to {_max_d_hdr.strftime('%d-%m-%Y')}"
        _title_period_html = (
            f'<span class="title-period-badge">{get_svg_icon("calendar", size=14)}'
            f'<span>{html.escape(_period_txt)}</span></span>'
        )

st.markdown(
    f'<div class="header-wrap"><div class="header-title-row">{APP_LOGO_SVG}'
    f'<span class="main-title">Sales Analytics &amp; Reports</span></div>{_title_period_html}</div>',
    unsafe_allow_html=True,
)

if is_admin_url and has_data and not store.get("has_year_col", True):
    st.info("The `Year` column is not yet saved in the current DB. Please re-upload your file in the **Upload & GitHub DB** tab to save it.")
if is_admin_url and has_data and not store.get("has_broker_col", False):
    st.warning("`Broker Name` column current GitHub DB (`sales_data.parquet`) ma haju save nathi thayu — **Upload & GitHub DB** tab ma tamari Excel/CSV **Replace entire DB** sathe ek vaar re-upload karso etle badha Broker Names live dekhase.")

# --- Fast O(1) LUT Filtering Helper + Reusable Horizontal Bar Builder ---
SUMMARY_FMT_DICT = {
    "Pcs": "{:,.0f}",
    "Cts": "{:,.2f}",
    "Cost": "${:,.2f}",
    "Sold Amount": "${:,.2f}",
    "PL": "${:,.2f}",
    "Avg_Age": "{:,.0f}",
    "Avg $/Ct": "${:,.2f}",
    "P/L %": "{:+.2f}%",
}

BREAKDOWN_METRIC_CFG = {
    "Sold Amount ($)": {
        "store_key": "net",
        "col_lbl": "Sold Amount ($)",
        "short": "Sold Amount",
        "bar_hover": "%{y}<br>Sold Amount: $%{x:,.2f}<extra></extra>",
        "pie_hover": "%{label}<br>Sold Amount: $%{value:,.2f}<br>Share: %{percent}<extra></extra>",
    },
    "P/L %": {
        "store_key": "pl_pct",
        "col_lbl": "P/L %",
        "short": "P/L %",
        "bar_hover": "%{y}<br>P/L %: %{x:+.2f}%<br>P/L: $%{customdata[0]:,.2f}<br>Cost: $%{customdata[1]:,.2f}<extra></extra>",
        "pie_hover": "%{label}<br>P/L %: %{x:+.2f}%<extra></extra>",
    },
    "Cts": {
        "store_key": "cts",
        "col_lbl": "Total Cts",
        "short": "Cts",
        "bar_hover": "%{y}<br>Total Cts: %{x:,.2f}<extra></extra>",
        "pie_hover": "%{label}<br>Total Cts: %{value:,.2f}<br>Share: %{percent}<extra></extra>",
    },
    "Pcs": {
        "store_key": "pcs",
        "col_lbl": "Stones (Pcs)",
        "short": "Pcs",
        "bar_hover": "%{y}<br>Stones: %{x:,.0f} Pcs<extra></extra>",
        "pie_hover": "%{label}<br>Stones: %{value:,.0f} Pcs<br>Share: %{percent}<extra></extra>",
    },
}

DIM_OPTIONS = [
    "Year", "Month", "Handler", "Shape", "Shape Type", "Size Group",
    "Color", "Clarity", "Customer Country", "Sales Person", "Broker",
    "Sales Type", "Source",
    "Line of Business", "Credit Terms", "Stone Origin", "Stock Group",
    "Fluo", "Cut Group", "Tinge", "Milky", "Table Inc", "Side Inc",
]


def _safe_float(val):
    if val is None or val == "":
        return None
    try:
        f = float(val)
        return f if f >= 0 else None
    except Exception:
        return None


def _apply_lut_filter(mask, codes, n_cats, target_codes):
    """O(1) lookup-table categorical filter (5x-15x faster than np.isin on 1L-10L rows)."""
    lut = np.zeros(n_cats, dtype=bool)
    if target_codes:
        lut[target_codes] = True
    hit = lut[codes]
    if mask is None:
        return hit
    mask &= hit
    return mask


def compute_filter_indices(store, cat_filters, sel_year, date_range, min_size, max_size):
    """Returns (idx_attr, idx_f, n_rows_f, size_err). Uses idx=None for zero-copy unfiltered fast path."""
    n_total = store["n"]
    opts = store["opts"]
    mask_attr = None
    size_err = None

    for col_name, sel_vals in cat_filters:
        if sel_vals:
            cmap = store["code_maps"][col_name]
            target_codes = [cmap[v] for v in sel_vals if v in cmap]
            mask_attr = _apply_lut_filter(mask_attr, store["codes"][col_name], len(store["uniques"][col_name]), target_codes)

    if min_size is not None and max_size is not None and min_size > max_size:
        size_err = f"Size Min ({min_size:.2f}) cannot be greater than Max ({max_size:.2f})."
        mask_attr = np.zeros(n_total, dtype=bool)
    else:
        if min_size is not None:
            cond = store["cts"] >= (float(min_size) - 1e-6)
            mask_attr = cond if mask_attr is None else (mask_attr & cond)
        if max_size is not None:
            cond = store["cts"] <= (float(max_size) + 1e-6)
            mask_attr = cond if mask_attr is None else (mask_attr & cond)

    idx_attr = None if mask_attr is None else np.flatnonzero(mask_attr).astype(np.int32)

    mask_f = None if mask_attr is None else mask_attr.copy()
    if sel_year:
        ymap = store["code_maps"]["Year"]
        y_codes = [ymap[v] for v in sel_year if v in ymap]
        mask_f = _apply_lut_filter(mask_f, store["codes"]["Year"], len(store["uniques"]["Year"]), y_codes)

    if len(date_range) == 2 and opts["min_d"] is not None:
        if date_range[0] != opts["min_d"] or date_range[1] != opts["max_d"]:
            d0 = np.datetime64(date_range[0], "D").astype(np.int32)
            d1 = np.datetime64(date_range[1], "D").astype(np.int32)
            d_arr = store["date_int"]
            d_cond = (d_arr >= d0) & (d_arr <= d1)
            mask_f = d_cond if mask_f is None else (mask_f & d_cond)

    if mask_f is None:
        return idx_attr, None, n_total, size_err
    idx_f = np.flatnonzero(mask_f).astype(np.int32)
    return idx_attr, idx_f, len(idx_f), size_err


def _make_hbar_chart(df, x_col, y_col, hover_tpl, color_seq=None, is_pct=False):
    x_range = None
    has_rich = {"_Pcs", "_Cts", "_Cost", "_Sold", "_PL", "_PL_Pct"}.issubset(df.columns) and not df.empty
    rich_hovers = (
        [
            _build_rich_hover_html(lbl, p, ct, co, so, pl, pp)
            for lbl, p, ct, co, so, pl, pp in zip(
                df[y_col], df["_Pcs"], df["_Cts"], df["_Cost"], df["_Sold"], df["_PL"], df["_PL_Pct"]
            )
        ]
        if has_rich
        else None
    )
    if is_pct:
        vals = df[x_col].astype(float).tolist() if not df.empty else []
        bar_colors = ["#22c55e" if v >= 0 else "#ef4444" for v in vals]
        if has_rich:
            cdata, h_tpl = rich_hovers, "%{customdata}<extra></extra>"
        else:
            cdata = (
                np.column_stack([df["_PL"].to_numpy(), df["_Cost"].to_numpy()])
                if ("_PL" in df.columns and "_Cost" in df.columns and not df.empty)
                else None
            )
            h_tpl = hover_tpl if cdata is not None else "%{y}<br>P/L %: %{x:+.2f}%<extra></extra>"
        fig = go.Figure(
            go.Bar(
                x=df[x_col],
                y=df[y_col],
                orientation="h",
                marker_color=bar_colors,
                customdata=cdata,
                text=[f"<b>{v:+.2f}%</b>" for v in vals],
                textposition="outside",
                textfont=dict(family=PLOTLY_FONT["family"], size=11),
                cliponaxis=False,
                hovertemplate=h_tpl,
                hoverlabel=PLOTLY_HOVERLABEL,
            )
        )
        if vals:
            v_min = min(0.0, min(vals))
            v_max = max(0.0, max(vals))
            span = max(v_max - v_min, 1.0)
            x_lo = (v_min - max(span * 0.30, abs(v_min) * 0.35)) if v_min < 0 else 0.0
            x_hi = (v_max + max(span * 0.24, abs(v_max) * 0.22)) if v_max > 0 else max(span * 0.06, 0.5)
            if x_lo < x_hi:
                x_range = [x_lo, x_hi]
    else:
        kw = {"color_discrete_sequence": color_seq} if color_seq else {}
        fig = px.bar(df, x=x_col, y=y_col, orientation="h", **kw)
        if has_rich:
            fig.update_traces(customdata=rich_hovers, hovertemplate="%{customdata}<extra></extra>", hoverlabel=PLOTLY_HOVERLABEL)
        else:
            fig.update_traces(hovertemplate=hover_tpl, hoverlabel=PLOTLY_HOVERLABEL)
    fig.update_layout(
        font=PLOTLY_FONT,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        title=None,
        height=395,
        hoverlabel=PLOTLY_HOVERLABEL,
        margin=dict(t=16, b=46, l=12, r=24 if is_pct else 18),
    )
    ax_font = dict(family=PLOTLY_FONT["family"], size=12)
    tk_font = dict(family=PLOTLY_FONT["family"], size=11)
    x_cfg = dict(
        title=dict(text=f"<b>{x_col}</b>", font=ax_font),
        tickprefix="<b>",
        ticksuffix="%</b>" if is_pct else "</b>",
        tickfont=tk_font,
        zeroline=is_pct,
        zerolinecolor="rgba(148, 163, 184, 0.45)",
    )
    if x_range is not None:
        x_cfg["range"] = x_range
    fig.update_xaxes(**x_cfg)
    fig.update_yaxes(
        title=dict(text=f"<b>{y_col}</b>", font=ax_font),
        tickprefix="<b>",
        ticksuffix="</b>",
        tickfont=tk_font,
        automargin=True,
        ticks="outside",
        ticklen=6,
        tickcolor="rgba(0,0,0,0)",
    )
    return fig


@_fragment
def render_trend_section(store, idx_f, idx_attr, enable_yoy, year_1, year_2, month_order_key, sync_yaxis, is_admin_url):
    if st.session_state.get("trend_drill_active") not in DRILL_LEVELS:
        prev_idx = st.session_state.get("trend_drill_idx", 1)
        st.session_state["trend_drill_active"] = DRILL_LEVELS[prev_idx] if prev_idx in (0, 1, 2) else "Month"
    drill_level = st.session_state["trend_drill_active"]

    def _sync_trend_drill_pill():
        picked = st.session_state.get("dash_trend_drill_pills")
        if picked in DRILL_LEVELS:
            st.session_state["trend_drill_active"] = picked
        else:
            st.session_state["dash_trend_drill_pills"] = st.session_state["trend_drill_active"]

    def _sync_trend_drill_radio():
        picked = st.session_state.get("dash_trend_drill_radio")
        if picked in DRILL_LEVELS:
            st.session_state["trend_drill_active"] = picked

    def _render_drill_pills():
        if hasattr(st, "pills"):
            if st.session_state.get("dash_trend_drill_pills") not in DRILL_LEVELS:
                st.session_state["dash_trend_drill_pills"] = st.session_state["trend_drill_active"]
            st.pills(
                "Period",
                DRILL_LEVELS,
                selection_mode="single",
                key="dash_trend_drill_pills",
                on_change=_sync_trend_drill_pill,
                label_visibility="collapsed",
            )
        else:
            if st.session_state.get("dash_trend_drill_radio") not in DRILL_LEVELS:
                st.session_state["dash_trend_drill_radio"] = st.session_state["trend_drill_active"]
            st.radio(
                "Period",
                DRILL_LEVELS,
                horizontal=True,
                key="dash_trend_drill_radio",
                on_change=_sync_trend_drill_radio,
                label_visibility="collapsed",
            )

    if st.session_state.get("dash_trend_metric") not in TREND_METRICS:
        st.session_state["dash_trend_metric"] = "Sold Amount ($)"
    st.markdown('<span class="trend-radio-anchor"></span>', unsafe_allow_html=True)
    trend_metric = st.radio(
        "Trend Metric:",
        list(TREND_METRICS.keys()),
        horizontal=True,
        key="dash_trend_metric",
    )
    t_col = TREND_METRICS[trend_metric]["col"]

    if enable_yoy and year_1 is not None and year_2 is not None:
        y1_df = get_year_monthly_fast(store, idx_attr, year_1, month_order_key, drill_level)
        y2_df = get_year_monthly_fast(store, idx_attr, year_2, month_order_key, drill_level)

        y_sync_range = None
        if sync_yaxis:
            both_vals = (
                y1_df.loc[y1_df["Has_Data"], t_col].dropna().tolist()
                + y2_df.loc[y2_df["Has_Data"], t_col].dropna().tolist()
            )
            if both_vals:
                vmin, vmax = min(both_vals), max(both_vals)
                span = max(vmax - vmin, abs(vmax) * 0.25, 1.0)
                lo = 0.0 if (vmin >= 0 and trend_metric != "P/L %") else (vmin - span * 0.22)
                hi = vmax + span * 0.32
                if lo < hi:
                    y_sync_range = (lo, hi)

        y1_net_s, y1_cts_s = float(y1_df["Sold_Amount"].sum()), float(y1_df["Cts"].sum())
        y2_net_s, y2_cts_s = float(y2_df["Sold_Amount"].sum()), float(y2_df["Cts"].sum())
        y1_avg_ct = (y1_net_s / y1_cts_s) if y1_cts_s > 0 else 0.0
        y2_avg_ct = (y2_net_s / y2_cts_s) if y2_cts_s > 0 else 0.0
        t1 = f"Year 1: {year_1} — {drill_level}-wise {trend_metric} | Avg $/Ct: ${y1_avg_ct:,.2f} | Sold Amount: ${y1_net_s:,.2f}"
        t2 = f"Year 2: {year_2} — {drill_level}-wise {trend_metric} | Avg $/Ct: ${y2_avg_ct:,.2f} | Sold Amount: ${y2_net_s:,.2f}"

        render_chart_card(
            make_excel_style_line_chart(y1_df, trend_metric, t1, line_color="#3b82f6", height=305, y_range=y_sync_range),
            t1,
            icon="trend_up",
            top_controls_fn=_render_drill_pills,
        )
        render_chart_card(
            make_excel_style_line_chart(y2_df, trend_metric, t2, line_color="#0ea5e9", height=305, y_range=y_sync_range),
            t2,
            icon="trend_up",
        )

        with st.expander(f"Month-wise Variance Table ({year_1} vs {year_2})", expanded=False, icon=":material/table_view:"):
            y1_m = y1_df if drill_level == "Month" else get_year_monthly_fast(store, idx_attr, year_1, month_order_key, "Month")
            y2_m = y2_df if drill_level == "Month" else get_year_monthly_fast(store, idx_attr, year_2, month_order_key, "Month")
            m_cmp = pd.merge(
                y1_m[["Seq_Idx", "Month_Only", "Sale_Per_Ct", "Sold_Amount", "PL"]],
                y2_m[["Seq_Idx", "Month_Only", "Sale_Per_Ct", "Sold_Amount", "PL"]],
                on="Seq_Idx",
                how="outer",
                suffixes=("_1", "_2"),
            ).sort_values("Seq_Idx").fillna({
                "Sale_Per_Ct_1": 0.0, "Sold_Amount_1": 0.0, "PL_1": 0.0,
                "Sale_Per_Ct_2": 0.0, "Sold_Amount_2": 0.0, "PL_2": 0.0,
            })

            cmp_tbl = pd.DataFrame({
                "Month": m_cmp["Month_Only_1"].fillna(m_cmp["Month_Only_2"]),
                f"{year_1} $/Ct": m_cmp["Sale_Per_Ct_1"],
                f"{year_2} $/Ct": m_cmp["Sale_Per_Ct_2"],
                "$/Ct Diff": m_cmp["Sale_Per_Ct_2"] - m_cmp["Sale_Per_Ct_1"],
                f"{year_1} Sold Amount": m_cmp["Sold_Amount_1"],
                f"{year_2} Sold Amount": m_cmp["Sold_Amount_2"],
                "Sold Amt Diff $": m_cmp["Sold_Amount_2"] - m_cmp["Sold_Amount_1"],
                f"{year_1} P/L": m_cmp["PL_1"],
                f"{year_2} P/L": m_cmp["PL_2"],
                "P/L Diff $": m_cmp["PL_2"] - m_cmp["PL_1"],
            })
            cmp_fmt = {
                f"{year_1} $/Ct": "${:,.2f}",
                f"{year_2} $/Ct": "${:,.2f}",
                "$/Ct Diff": "${:+,.2f}",
                f"{year_1} Sold Amount": "${:,.2f}",
                f"{year_2} Sold Amount": "${:,.2f}",
                "Sold Amt Diff $": "${:+,.2f}",
                f"{year_1} P/L": "${:,.2f}",
                f"{year_2} P/L": "${:,.2f}",
                "P/L Diff $": "${:+,.2f}",
            }
            render_sortable_summary_table(
                cmp_tbl,
                cmp_fmt,
                pl_cols=["$/Ct Diff", "Sold Amt Diff $", "P/L Diff $"],
                max_height=420,
                protected=(not is_admin_url),
                key="tab1_yoy_variance_tbl",
                table_id=f"yoy_{year_1}_{year_2}_{month_order_key}",
            )
    else:
        m_all_df = build_trend_df_fast(store, idx_f, drill_level)
        if not m_all_df.empty:
            main_t_title = f"{drill_level}-wise {TREND_METRICS[trend_metric]['title']}"
            render_chart_card(
                make_excel_style_line_chart(
                    m_all_df,
                    trend_metric,
                    main_t_title,
                    line_color="#3b82f6",
                    height=375,
                ),
                main_t_title,
                icon="trend_up",
                top_controls_fn=_render_drill_pills,
            )


@_fragment
def render_breakdown_section(store, idx_f):
    if st.session_state.get("dash_chart_metric") not in BREAKDOWN_METRIC_CFG:
        st.session_state["dash_chart_metric"] = "Sold Amount ($)"
    st.markdown('<span class="trend-radio-anchor"></span>', unsafe_allow_html=True)
    chart_metric = st.radio(
        "View Breakdown Charts By:",
        list(BREAKDOWN_METRIC_CFG.keys()),
        horizontal=True,
        key="dash_chart_metric",
    )
    m_cfg = BREAKDOWN_METRIC_CFG[chart_metric]
    m_col = m_cfg["col_lbl"]
    m_short = m_cfg["short"]
    is_pct = (chart_metric == "P/L %")

    pcs_w = _sl(store["pcs"], idx_f)
    cts_w = _sl(store["cts"], idx_f)
    cost_w = _sl(store["cost"], idx_f)
    net_w = _sl(store["net"], idx_f)
    pl_w = _sl(store["pl"], idx_f)

    def _dim_chart_df(col_name):
        u_list = store["uniques"][col_name]
        n_cats = len(u_list)
        codes = _sl(store["codes"][col_name], idx_f)
        pcs_s = np.bincount(codes, weights=pcs_w, minlength=n_cats)
        cts_s = np.bincount(codes, weights=cts_w, minlength=n_cats)
        cost_s = np.bincount(codes, weights=cost_w, minlength=n_cats)
        net_s = np.bincount(codes, weights=net_w, minlength=n_cats)
        pl_s = np.bincount(codes, weights=pl_w, minlength=n_cats)
        pl_pct_s = np.where(cost_s > 0, (pl_s / cost_s) * 100.0, 0.0)
        if is_pct:
            active = cost_s > 0
            metric_vals = pl_pct_s[active]
        else:
            sel_arr = {"net": net_s, "cts": cts_s, "pcs": pcs_s}[m_cfg["store_key"]]
            active = sel_arr != 0
            metric_vals = sel_arr[active]
        return pd.DataFrame({
            col_name: np.array(u_list, dtype=object)[active],
            m_col: metric_vals,
            "_Pcs": pcs_s[active],
            "_Cts": cts_s[active],
            "_Cost": cost_s[active],
            "_Sold": net_s[active],
            "_PL": pl_s[active],
            "_PL_Pct": pl_pct_s[active],
        })

    col_l, col_r = st.columns(2)
    with col_l:
        h_grp = _dim_chart_df("Handler").sort_values(m_col)
        render_chart_card(
            _make_hbar_chart(h_grp, m_col, "Handler", m_cfg["bar_hover"], is_pct=is_pct),
            f"{m_short} by Handler",
            icon="bars",
        )

    with col_r:
        c_grp_all = _dim_chart_df("Customer Country")
        render_chart_card(make_country_world_map(c_grp_all, m_col, m_short, chart_metric), f"{m_short} by Country (World Map)", icon="globe")

    col_l2, col_r2 = st.columns(2)
    with col_l2:
        sp_grp = _dim_chart_df("Sales Person").nlargest(10, m_col).sort_values(m_col)
        render_chart_card(
            _make_hbar_chart(sp_grp, m_col, "Sales Person", m_cfg["bar_hover"], color_seq=["#f59e0b"], is_pct=is_pct),
            f"Top 10 Sales Persons by {m_short}",
            icon="trophy",
        )

    with col_r2:
        if is_pct:
            src_grp = _dim_chart_df("Source").sort_values(m_col)
            render_chart_card(
                _make_hbar_chart(src_grp, m_col, "Source", m_cfg["bar_hover"], is_pct=True),
                f"{m_short} by Source",
                icon="bars",
            )
        else:
            src_grp = _dim_chart_df("Source").sort_values(m_col, ascending=False).reset_index(drop=True)
            palette = px.colors.qualitative.Plotly
            slice_colors = [palette[i % len(palette)] for i in range(len(src_grp))]
            tot_src = float(src_grp[m_col].sum())
            pcts = (src_grp[m_col] / tot_src * 100.0) if tot_src > 0 else [0.0] * len(src_grp)

            text_labels = []
            for p, c in zip(pcts, slice_colors):
                p_str = f"{p:.1f}%" if p >= 10 else (f"{p:.2f}%" if p >= 0.1 else f"{p:.4f}%")
                text_labels.append(f"<b>{p_str}</b>" if p >= 5 else f'<span style="color:{c};font-weight:700;">{p_str}</span>')

            src_hovers = [
                _build_rich_hover_html(lbl, p, ct, co, so, pl, pp, share_pct=sh)
                for lbl, p, ct, co, so, pl, pp, sh in zip(
                    src_grp["Source"], src_grp["_Pcs"], src_grp["_Cts"],
                    src_grp["_Cost"], src_grp["_Sold"], src_grp["_PL"], src_grp["_PL_Pct"], pcts,
                )
            ]
            fig_src = go.Figure(
                go.Pie(
                    labels=src_grp["Source"],
                    values=src_grp[m_col],
                    text=text_labels,
                    textinfo="text",
                    customdata=src_hovers,
                    hovertemplate="%{customdata}<extra></extra>",
                    hoverlabel=PLOTLY_HOVERLABEL,
                    hole=0.45,
                    sort=False,
                    direction="clockwise",
                    rotation=150,
                    marker=dict(colors=slice_colors),
                    insidetextfont=dict(color="#ffffff", size=13),
                    outsidetextfont=dict(size=12),
                )
            )
            fig_src.update_layout(
                font=PLOTLY_FONT,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                title=None,
                height=395,
                hoverlabel=PLOTLY_HOVERLABEL,
                margin=dict(t=24, b=28, l=16, r=16),
            )
            render_chart_card(fig_src, f"Sales Mix by Source ({m_short})", icon="donut")


@_fragment
def render_pivot_dimension_section(store, idx_f, is_admin_url, filter_sig=None):
    if st.session_state.get("tab2_dim_active") not in DIM_OPTIONS:
        st.session_state["tab2_dim_active"] = "Year"

    with st.container(border=True):
        if hasattr(st, "pills"):
            if st.session_state.get("tab2_dim_pills") not in DIM_OPTIONS:
                st.session_state["tab2_dim_pills"] = st.session_state["tab2_dim_active"]

            def _sync_tab2_dim_pill():
                picked = st.session_state.get("tab2_dim_pills")
                if picked in DIM_OPTIONS:
                    st.session_state["tab2_dim_active"] = picked
                else:
                    st.session_state["tab2_dim_pills"] = st.session_state["tab2_dim_active"]

            st.pills(
                "Select Breakdown Dimension (Inside Customer Name)",
                DIM_OPTIONS,
                selection_mode="single",
                key="tab2_dim_pills",
                on_change=_sync_tab2_dim_pill,
            )
            dim = st.session_state["tab2_dim_active"]
        else:
            dim = st.radio(
                "Select Breakdown Dimension (Inside Customer Name)",
                DIM_OPTIONS,
                horizontal=True,
                key="tab2_dim_radio",
            )

    _saved_cols = store.get("saved_cols_set")
    _src_col_needed = DIM_SRC_MAP.get(dim, dim)
    if dim == "Broker" and not store.get("has_broker_col", False):
        st.info("Current saved DB ma `Broker Name` column nathi (etle badha rows `-` ma dekhay che). Admin (`?admin=1`) -> **Upload & GitHub DB** ma Excel/CSV **Replace entire DB** sathe re-upload karso etle badha Broker Names aavi jase.")
    elif _saved_cols is not None and _src_col_needed not in _saved_cols and dim != "Broker":
        st.info(f"Current saved DB ma `{_src_col_needed}` column nathi. Admin (`?admin=1`) -> **Upload & GitHub DB** ma Excel/CSV **Replace entire DB** sathe ek vaar re-upload karso etle `{dim}` nu live data aavi jase.")

    parent_col = "Customer Name"
    f_key = filter_sig if filter_sig is not None else (store.get("n", 0), None if idx_f is None else len(idx_f))

    # Cache parent totals per filter state (reused instantaneously across all dimension pills!)
    p_cache = st.session_state.setdefault("_tree_parent_cache", {})
    if p_cache.get("sig") != f_key:
        p_cache["sig"] = f_key
        p_cache["base"] = _compute_parent_tree_base(store, idx_f, parent_col=parent_col)
        st.session_state["_tree_json_cache"] = {}

    # LRU cache for compact JSON payloads per (filter_sig, dim) -> 0 ms repeat switch!
    j_cache = st.session_state.setdefault("_tree_json_cache", {})
    tree_json_str = j_cache.get(dim)
    if tree_json_str is None:
        tree_json_str = build_tree_json_fast(
            store, idx_f, parent_col=parent_col, child_col=dim, parent_base=p_cache["base"]
        )
        if len(j_cache) >= 14:
            j_cache.pop(next(iter(j_cache)))
        j_cache[dim] = tree_json_str

    active_parent_order, active_child_order = render_tree_summary_table_fast(
        tree_json_str,
        parent_col=parent_col,
        child_col=dim,
        max_height=540,
        protected=(not is_admin_url),
        key="tab2_pivot_tree_tbl",
        table_id="tree_customer_name",
    )
    if is_admin_url:
        c_exp1, c_exp2 = st.columns([1.2, 2.8])
        with c_exp1:
            prep_xlsx = st.button(f"Prepare Customer Name › {dim} Excel", icon=":material/table_view:", key="btn_prep_xlsx")
        if prep_xlsx:
            parent_df, children_map = build_tree_summary_fast(store, idx_f, parent_col=parent_col, child_col=dim)
            with c_exp2:
                st.download_button(
                    f"Download Customer Name › {dim} Tree (.xlsx)",
                    icon=":material/download:",
                    data=export_tree_excel(
                        parent_df,
                        children_map,
                        parent_col=parent_col,
                        child_col=dim,
                        parent_order=active_parent_order,
                        child_order=active_child_order,
                        sheet_name=f"Cust_{dim}"[:31],
                    ),
                    file_name=f"Sales_Tree_Customer_Name_{dim.replace(' ', '_')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key="btn_dl_xlsx",
                )


# --- Sidebar: Year Comparison at Very Top, followed by Filters ---
enable_yoy = False
year_1, year_2 = None, None
month_order_key = "Oct–Sep"
sync_yaxis = True
date_range = []
sel_handler, sel_shape_type, sel_country, sel_sp = [], [], [], []
idx_f = None
idx_attr = None
n_rows_f = 0
active_top_slicers = []
active_filter_sig = None

if has_data:
    opts = store["opts"]

    # 1. Year Comparison (Top of Sidebar)
    render_section_heading("Year Comparison", icon="calendar", sidebar=True)
    enable_yoy = st.sidebar.toggle("Month-wise Year Comparison", value=False, key="sb_enable_yoy")
    if enable_yoy:
        avail_years = [y for y in opts["Year"] if y not in ("Unknown", "-")]
        if avail_years:
            year_1 = st.sidebar.selectbox("Year 1 (Top)", avail_years, index=0, key="sb_year_1")
            year_2 = st.sidebar.selectbox("Year 2 (Bottom)", avail_years, index=len(avail_years) - 1, key="sb_year_2")
            default_idx = 0 if any("-" in str(y) for y in avail_years) else 2
            month_order_key = st.sidebar.selectbox("Month Sequence", list(MONTH_ORDERS.keys()), index=default_idx, key="sb_month_seq")
            sync_yaxis = st.sidebar.checkbox("Sync Y-Axis Scale", value=True, key="sb_sync_yaxis")
        else:
            st.sidebar.warning("No valid values found in `Year` column.")

    st.sidebar.markdown("---")

    # 2. Sidebar Filters
    render_section_heading("Filters", icon="sliders", sidebar=True)
    if opts["min_d"] is not None and opts["max_d"] is not None:
        date_range = st.sidebar.date_input("Invoice Date Range", [opts["min_d"], opts["max_d"]], key="sb_date_range")

    sel_handler = st.sidebar.multiselect("Handler", opts["Handler"], key="sb_handler")
    sel_shape_type = st.sidebar.multiselect("Shape Type", opts["Shape Type"], key="sb_shape_type")
    sel_country = st.sidebar.multiselect("Customer Country", opts["Customer Country"], key="sb_country")
    sel_sp = st.sidebar.multiselect("Sales Person", opts["Sales Person"], key="sb_sp")

    if is_admin_url:
        st.sidebar.markdown("---")
        if st.sidebar.button("Lock Admin Session", icon=":material/lock:", use_container_width=True, key="sb_lock_admin"):
            st.session_state["admin_authenticated"] = False
            st.rerun()

if is_admin_url:
    tab1, tab2, tab3 = st.tabs([":material/monitoring: Executive Dashboard", ":material/table_chart: Pivot Reports & Age Analysis", ":material/cloud_upload: Upload & GitHub DB"])
else:
    tab1, tab2 = st.tabs([":material/monitoring: Executive Dashboard", ":material/table_chart: Pivot Reports & Age Analysis"])
    tab3 = None

# --- TAB 1: DASHBOARD (Top Slicers live ONLY inside this tab!) ---
with tab1:
    if not has_data:
        st.info(
            "No data available yet. Upload your Sales Excel file in the 'Upload & GitHub DB' tab."
            if is_admin_url
            else "No sales data available."
        )
    else:
        year_opts = [v for v in opts["Year"] if v not in ("Unknown", "-")] or opts["Year"]
        shape_slicer_col = "Shape" if any(v not in ("Unknown", "-") for v in opts["Shape"]) else "Shape Type"
        shape_opts = [v for v in opts[shape_slicer_col] if v not in ("Unknown", "-")] or opts[shape_slicer_col]
        color_opts = [v for v in opts["Color"] if v not in ("Unknown", "-")] or opts["Color"]
        clarity_opts = [v for v in opts["Clarity"] if v not in ("Unknown", "-")] or opts["Clarity"]
        sp_opts = [v for v in opts["Sales Person"] if v not in ("Unknown", "-")] or opts["Sales Person"]

        sl_val = render_top_drag_slicers(
            year_opts=year_opts,
            shape_opts=shape_opts,
            color_opts=color_opts,
            clarity_opts=clarity_opts,
            sp_opts=sp_opts,
            min_cts=opts["min_cts"],
            max_cts=opts["max_cts"],
        )

        sel_year = [v for v in sl_val.get("year", []) if v in set(year_opts)]
        sel_shape = [v for v in sl_val.get("shape", []) if v in set(shape_opts)]
        sel_color = [v for v in sl_val.get("color", []) if v in set(color_opts)]
        sel_clarity = [v for v in sl_val.get("clarity", []) if v in set(clarity_opts)]
        sel_sp_top = [v for v in sl_val.get("sales_person", []) if v in set(sp_opts)]
        min_size = _safe_float(sl_val.get("min_size"))
        max_size = _safe_float(sl_val.get("max_size"))

        if sel_year:
            active_top_slicers.append(f"Year: {', '.join(sel_year)}")
        if sel_shape:
            active_top_slicers.append(f"Shape: {', '.join(sel_shape)}")
        if min_size is not None or max_size is not None:
            lo_s = f"{min_size:.2f}" if min_size is not None else "Min"
            hi_s = f"{max_size:.2f}" if max_size is not None else "Max"
            active_top_slicers.append(f"Size: {lo_s}–{hi_s} Cts")
        if sel_color:
            active_top_slicers.append(f"Color: {', '.join(sel_color)}")
        if sel_clarity:
            active_top_slicers.append(f"Clarity: {', '.join(sel_clarity)}")
        if sel_sp_top:
            active_top_slicers.append(f"Sales Person: {', '.join(sel_sp_top)}")

        idx_attr, idx_f, n_rows_f, size_err = compute_filter_indices(
            store,
            cat_filters=[
                ("Handler", sel_handler),
                ("Shape Type", sel_shape_type),
                (shape_slicer_col, sel_shape),
                ("Color", sel_color),
                ("Clarity", sel_clarity),
                ("Customer Country", sel_country),
                ("Sales Person", sel_sp),
                ("Sales Person", sel_sp_top),
            ],
            sel_year=sel_year,
            date_range=date_range,
            min_size=min_size,
            max_size=max_size,
        )
        active_filter_sig = (
            store["n"],
            tuple(sel_handler),
            tuple(sel_shape_type),
            tuple(sel_shape),
            tuple(sel_color),
            tuple(sel_clarity),
            tuple(sel_country),
            tuple(sel_sp),
            tuple(sel_sp_top),
            tuple(sel_year),
            tuple(str(d) for d in date_range) if isinstance(date_range, (list, tuple)) else str(date_range),
            min_size,
            max_size,
        )
        if size_err:
            st.warning(size_err)

        if n_rows_f == 0:
            st.info("No sales data available for the selected filters.")
        else:
            tot_pcs = float(_sl(store["pcs"], idx_f).sum())
            tot_cts = float(_sl(store["cts"], idx_f).sum())
            tot_cost = float(_sl(store["cost"], idx_f).sum())
            tot_net = float(_sl(store["net"], idx_f).sum())
            tot_pl = float(_sl(store["pl"], idx_f).sum())
            pl_pct = (tot_pl / tot_cost * 100.0) if tot_cost > 0 else 0.0
            age_c = float(_sl(store["age_cnt"], idx_f).sum())
            avg_age = abs(round(float(_sl(store["age_sum"], idx_f).sum()) / age_c)) if age_c > 0 else 0

            mom_card, daily_card = compute_mom_and_daily_kpis(store, idx_f, idx_attr, tot_net, date_range, sel_year)
            pl_icon = "trend_up" if tot_pl >= 0 else "trend_down"
            render_kpi_row([
                {"icon": "gem", "title": "Stones (Pcs)", "value": f"{tot_pcs:,.0f}"},
                {"icon": "scale", "title": "Total Cts", "value": f"{tot_cts:,.2f}"},
                {"icon": "tag", "title": "Cost Amount", "value": f"${tot_cost:,.2f}"},
                {"icon": "dollar", "title": "Sold Amount", "value": f"${tot_net:,.2f}"},
                {"icon": pl_icon, "title": "P/L Amount", "value": f"${tot_pl:,.2f}", "delta": f"{pl_pct:+.2f}%", "is_positive": pl_pct >= 0},
                {"icon": "clock", "title": "Avg Age", "value": f"≈ {avg_age:,} Days"},
                mom_card,
                daily_card,
            ])

            st.markdown("---")
            render_trend_section(store, idx_f, idx_attr, enable_yoy, year_1, year_2, month_order_key, sync_yaxis, is_admin_url)

            st.markdown("---")
            render_breakdown_section(store, idx_f)

# --- TAB 2: PIVOT REPORTS & AGE ANALYSIS (Zero Top Slicers!) ---
with tab2:
    if not has_data or n_rows_f == 0:
        st.info("No data available.")
    else:
        if active_top_slicers:
            _sl_txt = html.escape("  |  ".join(active_top_slicers))
            st.markdown(
                f'<div class="slicer-banner">{get_svg_icon("filter", size=14)}'
                f'<span>Active Dashboard Slicers: {_sl_txt}</span></div>',
                unsafe_allow_html=True,
            )
        render_pivot_dimension_section(store, idx_f, is_admin_url, filter_sig=active_filter_sig)

        st.markdown("---")
        render_section_heading("Inventory Age Bucket Analysis", icon="clock", banner=True)
        age_rep = build_summary_fast(store, idx_f, "Age Bucket")

        rows_only = age_rep[age_rep["Age Bucket"] != "GRAND TOTAL"].copy()
        total_only = age_rep[age_rep["Age Bucket"] == "GRAND TOTAL"].copy()
        rows_only["Age Bucket"] = pd.Categorical(rows_only["Age Bucket"], categories=AGE_LABELS, ordered=True)
        rows_only = rows_only.sort_values("Age Bucket", ascending=True)
        rows_only["Age Bucket"] = rows_only["Age Bucket"].astype(str)
        age_rep = pd.concat([rows_only, total_only], ignore_index=True)

        render_sortable_summary_table(
            age_rep,
            SUMMARY_FMT_DICT,
            pl_cols=["PL", "P/L %"],
            max_height=340,
            protected=(not is_admin_url),
            key="tab2_age_tbl",
            table_id="age_bucket",
        )

# --- TAB 3: UPLOAD & GITHUB DB (ADMIN URL ?admin=1 ONLY — Zero Top Slicers!) ---
if is_admin_url and tab3 is not None:
    with tab3:
        hdr_l, hdr_r = st.columns([4.2, 1])
        with hdr_l:
            render_section_heading("Append / Replace Sales Data in GitHub DB", icon="cloud_db", align="left")
        with hdr_r:
            if st.button("Lock Admin", icon=":material/lock:", use_container_width=True, key="btn_lock_admin_tab3"):
                st.session_state["admin_authenticated"] = False
                st.rerun()

        if has_data:
            _opts = store["opts"]
            _d_rng = f"{_opts['min_d']} to {_opts['max_d']}" if (_opts["min_d"] and _opts["max_d"]) else "N/A"
            _yrs = ", ".join([y for y in _opts["Year"] if y not in ("Unknown", "-")]) or "N/A"
            _db_cols = store.get("db_col_count", 0)
            st.info(f"Live DB Rows: **{store['n']:,}** | Saved Columns: **{_db_cols}/{len(KEEP_COLS)}** | Date Range: **{_d_rng}** | Years: **{_yrs}**")
        else:
            st.warning("No data found in GitHub DB yet. Upload your first Sales Excel/CSV file below.")

        c_top1, c_top2, _ = st.columns([1.4, 1.4, 3.2])
        with c_top1:
            if not (GH_TOKEN and GH_REPO):
                st.warning("Set `GITHUB_TOKEN` and `GITHUB_REPO` in Streamlit Secrets to enable GitHub persistence.")
            elif st.button("Test GitHub Connection", icon=":material/cable:", use_container_width=True, key="btn_test_gh"):
                r = _gh_session().get(f"https://api.github.com/repos/{GH_REPO}", headers=gh_headers(), timeout=15)
                if r.status_code == 200:
                    info = r.json()
                    perms = info.get("permissions", {})
                    st.success(f"Connected to `{GH_REPO}` | Branch: `{info.get('default_branch')}` | Push: `{perms.get('push')}`")
                else:
                    st.error(f"Connection failed ({r.status_code}): {r.text}")
        with c_top2:
            if st.button("Refresh Live Cache", icon=":material/refresh:", use_container_width=True, key="btn_refresh_cache"):
                st.cache_resource.clear()
                st.cache_data.clear()
                st.rerun()

        st.markdown("---")
        uploaded = st.file_uploader("Upload Sales Excel (.xlsx) or CSV", type=["xlsx", "csv"], key="uploader_sales")
        if uploaded:
            try:
                new_raw, read_meta = read_uploaded_sales_file(uploaded)
            except Exception as exc:
                st.error(f"Could not read `{uploaded.name}`: {exc}")
                st.stop()

            new_df, matched_cols, raw_cols = clean_sales_df(new_raw, return_meta=True)
            detected_years = sorted(new_df["Year"].unique().tolist())
            n_matched = len(matched_cols)
            missing_core = [c for c in ("Inv Date", "Cts", "Invoice Amount$", "Handler") if c not in matched_cols]

            if n_matched < 3:
                st.error(
                    f"Column headers match nathi thata! `{uploaded.name}` mathi fakt **{n_matched} / {len(KEEP_COLS)}** expected columns malya che. "
                    "Possible reasons: (1) Excel mathi wrong sheet CSV ma save thayi hoy, (2) file ma column names alag hoy, athva (3) CSV format shifted hoy. "
                    "Live DB safe rakhva mate Save button disable rakhyu che.",
                    icon=":material/warning:",
                )
                with st.expander("Uploaded File ma Je Raw Columns Malya (Click to inspect)", expanded=True, icon=":material/search:"):
                    st.write(f"**Detected Settings:** `{read_meta}`")
                    st.write("**Raw Columns Found:**", raw_cols[:40])
                    st.dataframe(new_raw.head(5), use_container_width=True)
            else:
                src_note = (
                    f"Sheet: `{read_meta['sheet']}`"
                    if read_meta.get("sheet")
                    else f"CSV sep: `{repr(read_meta['sep'])}` | Header Row: `{read_meta['header_row'] + 1}`"
                )
                _tpl_matched = [c for c in TEMPLATE_COLS if c in matched_cols]
                _tpl_missing = [c for c in TEMPLATE_COLS if c not in matched_cols]
                _brk_matched = "Broker Name" in matched_cols
                _brk_unique = int((new_df["Broker Name"] != "-").sum())
                _brk_cnt = int(new_df.loc[new_df["Broker Name"] != "-", "Broker Name"].nunique())
                _brk_note = f" | Broker Name: **{_brk_cnt:,} unique** ({_brk_unique:,} rows)" if _brk_matched else " | Broker Name: **Not found in file**"
                st.success(
                    f"Loaded **{len(new_df):,}** rows from `{uploaded.name}` | Matched **{len(_tpl_matched)}/{len(TEMPLATE_COLS)}** template columns (+ Year = **{len(KEEP_COLS)}** total saved) "
                    f"| {src_note} | Detected Years: **{', '.join(detected_years)}**{_brk_note}"
                )
                if missing_core:
                    st.warning(f"Note: Key columns not found in file (filled with defaults): {', '.join(missing_core)}")
                if _tpl_missing:
                    with st.expander(f"Missing Template Columns ({len(_tpl_missing)}) — auto-filled with default", expanded=False):
                        st.write(_tpl_missing)
                st.dataframe(new_df.head(5), use_container_width=True)

            replace_db = st.checkbox("Replace entire DB (fresh overwrite instead of append)", value=False, key="chk_replace_db")
            btn_lbl = "Replace & Save to GitHub DB" if replace_db else "Append & Save to GitHub DB"
            btn_ico = ":material/sync:" if replace_db else ":material/cloud_upload:"

            if st.button(btn_lbl, icon=btn_ico, type="primary", key="btn_save_db", disabled=(n_matched < 3)):
                with st.spinner("Processing & pushing Parquet to GitHub..."):
                    if replace_db or not has_data:
                        combined = new_df.copy()
                    else:
                        raw_bytes = gh_fetch_raw_direct(DATA_PATH)
                        if raw_bytes is not None:
                            existing_raw = pd.read_parquet(io.BytesIO(raw_bytes))
                            existing_raw = clean_sales_df(existing_raw)
                            combined = pd.concat([existing_raw, new_df], ignore_index=True)
                        else:
                            combined = new_df.copy()

                    if {"Inv No", "Stone No"}.issubset(combined.columns):
                        combined = combined.drop_duplicates(subset=["Inv No", "Stone No"], keep="last")

                    p_buf = io.BytesIO()
                    combined.to_parquet(p_buf, index=False, compression="gzip")
                    action = "Replace" if replace_db else "Append"
                    ok, msg = gh_put_file(DATA_PATH, p_buf.getvalue(), f"{action} {uploaded.name} ({len(new_df)} rows)")
                    if not ok:
                        st.error(msg)
                        st.stop()

                    log_raw = gh_fetch_raw_direct(LOG_PATH)
                    logs = json.loads(log_raw.decode("utf-8")) if log_raw else []
                    logs.append({
                        "action": action,
                        "file": uploaded.name,
                        "rows_uploaded": len(new_df),
                        "total_db_rows": len(combined),
                        "years": ", ".join(detected_years),
                        "timestamp": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S"),
                    })
                    ok_log, msg_log = gh_put_file(LOG_PATH, json.dumps(logs, indent=2).encode("utf-8"), f"Log {uploaded.name}")
                    if not ok_log:
                        st.warning(f"Data saved, but log failed: {msg_log}")

                    st.cache_resource.clear()
                    st.cache_data.clear()
                    st.success(f"Saved! Total DB rows: {len(combined):,}")
                    st.rerun()

        st.markdown("---")
        render_section_heading("Upload History Log", icon="history")
        if st.toggle(":material/history: Show Upload History Log", value=False, key="tgl_show_log"):
            log_df = load_upload_log_cached()
            if not log_df.empty:
                st.dataframe(log_df, use_container_width=True, hide_index=True)
            else:
                st.caption("No uploads logged yet.")
