import io
import re
import hmac
import math
import inspect
import html
import time
import json
import base64
import zipfile
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, date, timezone, timedelta
import numpy as np
import pandas as pd
import requests
import streamlit as st
import xlsxwriter

# ---------------------------------------------------------
# MODERN CUSTOM BROWSER TAB FAVICON (SELF-CONTAINED PNG)
# ---------------------------------------------------------
_FAVICON_PNG_B64 = (
    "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"
    "YII="
)


def _load_page_icon():
    try:
        from PIL import Image
        return Image.open(io.BytesIO(base64.b64decode(_FAVICON_PNG_B64)))
    except Exception:
        return "💎"


# ---------------------------------------------------------
# PAGE CONFIG & FORCED PURE BLACK THEME STYLING
# ---------------------------------------------------------
st.set_page_config(
    page_title="Inventory Forecasting & Stock Age",
    page_icon=_load_page_icon(),
    layout="wide",
    initial_sidebar_state="collapsed",
)

IST = timezone(timedelta(hours=5, minutes=30))
_CONTAINER_SUPPORTS_KEY = "key" in inspect.signature(st.container).parameters


def bordered_container(key: str):
    if _CONTAINER_SUPPORTS_KEY:
        return st.container(border=True, key=key)
    return st.container(border=True)

st.markdown(
    """
    <style>
    :root {
        color-scheme: dark !important;
    }
    html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"],
    [data-testid="stMain"], .main, .block-container {
        background-color: #000000 !important;
        color: #f0f6fc !important;
        font-family: "Century Gothic", "Segoe UI", sans-serif !important;
    }
    header[data-testid="stHeader"] {
        background-color: #000000 !important;
        border-bottom: 1px solid #1f242c !important;
    }
    section[data-testid="stSidebar"], section[data-testid="stSidebar"] > div {
        background-color: #0a0c10 !important;
        border-right: 1px solid #21262d !important;
        color: #f0f6fc !important;
    }
    section[data-testid="stSidebar"] * {
        color: #e6edf3;
    }
    h1, h2, h3, h4, p, label, span, div {
        color: #f0f6fc;
    }
    div[data-baseweb="select"] > div,
    div[data-baseweb="input"] > div,
    div[data-baseweb="base-input"],
    input, textarea {
        background-color: #0d1117 !important;
        color: #f0f6fc !important;
        border-color: #30363d !important;
        border-radius: 8px !important;
    }
    div[data-baseweb="select"] input {
        background-color: transparent !important;
        border: none !important;
        box-shadow: none !important;
    }
    /* Unified Rounded Border Frame for Streamlit border=True containers (Control Bar & Report 1) */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #070b12 !important;
        border: 1.5px solid #30363d !important;
        border-radius: 14px !important;
        padding: 14px 16px !important;
        margin-bottom: 14px !important;
    }
    ul[data-baseweb="menu"], div[data-baseweb="popover"] > div {
        background-color: #0d1117 !important;
        border: 1px solid #30363d !important;
        color: #f0f6fc !important;
    }
    li[role="option"]:hover {
        background-color: #1f6feb !important;
        color: #ffffff !important;
    }
    span[data-baseweb="tag"] {
        background-color: #1f6feb !important;
        color: #ffffff !important;
        border-radius: 6px !important;
        font-weight: 600 !important;
    }
    span[data-baseweb="tag"] svg {
        fill: #ffffff !important;
    }
    section[data-testid="stFileUploaderDropzone"] {
        background-color: #0d1117 !important;
        border: 1px dashed #30363d !important;
        border-radius: 10px !important;
        color: #f0f6fc !important;
    }
    section[data-testid="stFileUploaderDropzone"] button {
        background-color: #161b22 !important;
        color: #f0f6fc !important;
        border: 1px solid #30363d !important;
    }
    div[data-testid="stMetric"] {
        background-color: #0d1117 !important;
        border: 1px solid #21262d !important;
        border-radius: 12px !important;
        padding: 12px 14px !important;
    }
    div[data-testid="stMetricLabel"] p {
        color: #9ea7b3 !important;
        font-size: 0.85rem !important;
    }
    div[data-testid="stMetricValue"] {
        color: #58a6ff !important;
        font-weight: 700 !important;
        font-size: clamp(1.05rem, 1.4vw, 1.5rem) !important;
        line-height: 1.3 !important;
    }
    div[data-testid="stMetricValue"] > div {
        overflow: visible !important;
        text-overflow: clip !important;
        white-space: nowrap !important;
        color: #58a6ff !important;
    }
    .control-bar {
        background-color: #0d1117 !important;
        border: 1px solid #21262d !important;
        border-radius: 12px !important;
        padding: 14px 18px !important;
        margin-bottom: 14px !important;
    }
    button[data-baseweb="tab"] {
        background-color: transparent !important;
        color: #8b949e !important;
    }
    button[data-baseweb="tab"][aria-selected="true"] {
        border-bottom: 3px solid #2ea043 !important;
        color: #3fb950 !important;
        font-weight: 700 !important;
    }
    button[kind="primary"] {
        background-color: #1f6feb !important;
        color: #ffffff !important;
        border: 1px solid #58a6ff !important;
        font-weight: 700 !important;
        border-radius: 8px !important;
    }
    button[kind="primary"]:hover {
        background-color: #388bfd !important;
    }
    button[kind="secondary"] {
        background-color: #161b22 !important;
        color: #c9d1d9 !important;
        border: 1px solid #30363d !important;
        border-radius: 8px !important;
    }
    button[kind="secondary"]:hover {
        border-color: #58a6ff !important;
        color: #ffffff !important;
    }
    div[data-testid="stHorizontalBlock"] button[kind="primary"] {
        box-shadow: 0 0 8px rgba(88, 166, 255, 0.4) !important;
    }
    .active-days-badge {
        display: inline-block;
        background-color: #1f6feb;
        color: #ffffff !important;
        font-weight: 700;
        padding: 4px 12px;
        border-radius: 16px;
        font-size: 0.86rem;
    }
    .db-badge-ok {
        background-color: #0b2416;
        border: 1px solid #2ea043;
        color: #3fb950 !important;
        padding: 8px 12px;
        border-radius: 8px;
        font-size: 0.84rem;
        font-weight: 600;
    }
    .db-badge-warn {
        background-color: #241b0b;
        border: 1px solid #d29922;
        color: #e3b341 !important;
        padding: 8px 12px;
        border-radius: 8px;
        font-size: 0.84rem;
        font-weight: 600;
    }
    .danger-box {
        background-color: #1a0b0e;
        border: 1px solid #f85149;
        border-radius: 10px;
        padding: 14px 16px;
        margin-top: 8px;
    }
    .stDownloadButton > button {
        background-color: #c00000 !important;
        color: #ffffff !important;
        font-weight: 700 !important;
        border: none !important;
        border-radius: 8px !important;
        padding: 0.65rem 1.25rem !important;
    }
    .stDownloadButton > button:hover {
        background-color: #9e0000 !important;
    }
    div[data-testid="stExpander"] {
        background-color: #0d1117 !important;
        border: 1px solid #21262d !important;
        border-radius: 10px !important;
    }
    /* Custom High-Contrast Sticky Matrix Tables */
    .inv-matrix-wrap {
        width: 100%;
        max-height: 540px;
        overflow: auto;
        border: 1px solid #30363d;
        border-radius: 10px;
        background-color: #000000;
        margin-bottom: 18px;
    }
    .inv-sub-wrap {
        width: 100%;
        overflow: auto;
        border: 1px solid #30363d;
        border-radius: 10px;
        background-color: #000000;
    }
    table.inv-matrix-tbl {
        width: 100%;
        border-collapse: separate;
        border-spacing: 0;
        font-family: "Century Gothic", "Segoe UI", sans-serif;
        font-size: 13px;
        color: #f0f6fc;
    }
    table.inv-matrix-tbl th,
    table.inv-matrix-tbl td {
        padding: 7px 10px;
        border-bottom: 1px solid #1f242c;
        border-right: 1px solid #1a1f26;
        white-space: nowrap;
    }
    /* Sticky Top Headers — Unified Single Background & Single Font Color */
    table.inv-matrix-tbl thead tr.hdr-r1 th {
        position: sticky;
        top: 0;
        z-index: 6;
        height: 34px;
        background-color: #111b2a !important;
        color: #f0f6fc !important;
        border-bottom: 1px solid #263448;
    }
    table.inv-matrix-tbl thead tr.hdr-r2 th {
        position: sticky;
        top: 34px;
        z-index: 6;
        background-color: #111b2a !important;
        color: #f0f6fc !important;
        border-bottom: 2px solid #263448;
    }
    /* Clarity Group Headers: CENTER + BOLD + Unified Heading Font Color */
    table.inv-matrix-tbl th.clar-hdr {
        text-align: center !important;
        font-weight: 700 !important;
        font-size: 14px !important;
        background-color: #111b2a !important;
        color: #f0f6fc !important;
        letter-spacing: 0.4px;
    }
    table.inv-matrix-tbl th.tot-grp-hdr {
        background-color: #111b2a !important;
        color: #f0f6fc !important;
    }
    table.inv-matrix-tbl th.sub-hdr,
    table.inv-matrix-tbl th.sub-hdr-single {
        text-align: center !important;
        font-weight: 700 !important;
        font-size: 12px !important;
        background-color: #111b2a !important;
        color: #f0f6fc !important;
        line-height: 1.25;
    }
    table.inv-matrix-tbl th.tot-sub-hdr {
        background-color: #111b2a !important;
        color: #f0f6fc !important;
    }
    /* Color / Shape / Color Group Left Column: STICKY LEFT + BOLD */
    table.inv-matrix-tbl th.col-color-hdr {
        position: sticky;
        left: 0;
        top: 0;
        z-index: 8;
        min-width: 108px;
        text-align: center !important;
        font-weight: 700 !important;
        font-size: 13px !important;
        background-color: #111b2a !important;
        color: #f0f6fc !important;
        border-right: 2px solid #263448 !important;
        border-bottom: 2px solid #263448 !important;
    }
    table.inv-matrix-tbl td.col-color-cell {
        position: sticky;
        left: 0;
        z-index: 4;
        min-width: 108px;
        text-align: center !important;
        font-weight: 700 !important;
        background-color: #0d1117 !important;
        color: #ffffff !important;
        border-right: 2px solid #30363d !important;
    }
    table.inv-matrix-tbl td.num {
        text-align: right;
        background-color: #000000;
    }
    table.inv-matrix-tbl td.ctr {
        text-align: center;
        background-color: #000000;
    }
    table.inv-matrix-tbl td.tot-col {
        background-color: #080d16;
        font-weight: 600;
    }
    table.inv-matrix-tbl td.age-cell {
        color: #c9d1d9;
    }
    table.inv-matrix-tbl .grp-end {
        border-right: 2px solid #30363d !important;
    }
    table.inv-matrix-tbl tbody tr.data-row:hover td {
        background-color: #111927 !important;
    }
    table.inv-matrix-tbl tbody tr.data-row:hover td.col-color-cell {
        background-color: #162235 !important;
    }
    /* Fixed (Sticky Bottom) Total Row: BOLD + Highlighted */
    table.inv-matrix-tbl tfoot tr.total-row td {
        position: sticky;
        bottom: 0;
        z-index: 5;
        font-weight: 700 !important;
        font-size: 13.5px !important;
        background-color: #132033 !important;
        color: #ffffff !important;
        border-top: 2px solid #58a6ff !important;
        border-bottom: none !important;
    }
    table.inv-matrix-tbl tfoot td.total-corner {
        position: sticky;
        left: 0;
        bottom: 0;
        z-index: 7;
        background-color: #132033 !important;
        color: #f0f6fc !important;
        font-weight: 700 !important;
        border-right: 2px solid #30363d !important;
        border-top: 2px solid #58a6ff !important;
    }
    /* Months Remaining Legend Bar */
    .inv-legend-bar {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 14px;
        background-color: #0d1117;
        border: 1px solid #30363d;
        border-radius: 10px;
        padding: 9px 14px;
        margin: 4px 0 12px 0;
        font-family: "Century Gothic", "Segoe UI", sans-serif;
        font-size: 12.5px;
    }
    .inv-legend-title {
        color: #c9d1d9 !important;
        font-weight: 700;
        letter-spacing: 0.6px;
        font-size: 11.5px;
        margin-right: 4px;
    }
    .inv-legend-item {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        color: #e6edf3 !important;
        font-weight: 600;
    }
    .inv-legend-item small {
        color: #e6edf3 !important;
        font-weight: 600;
        font-size: 12px;
    }
    .inv-swatch {
        display: inline-block;
        width: 13px;
        height: 13px;
        border-radius: 3px;
        flex-shrink: 0;
    }
    .sw-1-3    { background-color: #22c55e; }
    .sw-3-5    { background-color: #eab308; }
    .sw-6-8    { background-color: #e69138; }
    .sw-9-11   { background-color: #f97316; }
    .sw-12p    { background-color: #ef4444; }
    .sw-nosale { background-color: #94a3b8; }

    /* 6-Tier Inventory Remaining Cell Colors */
    table.inv-matrix-tbl td.inv-m-1-3 {
        background-color: rgba(34, 197, 94, 0.16) !important;
        color: #4ade80 !important;
        font-weight: 700 !important;
    }
    table.inv-matrix-tbl td.inv-m-3-5 {
        background-color: rgba(234, 179, 8, 0.16) !important;
        color: #facc15 !important;
        font-weight: 700 !important;
    }
    table.inv-matrix-tbl td.inv-m-6-8 {
        background-color: rgba(230, 145, 56, 0.18) !important;
        color: #f6ad55 !important;
        font-weight: 700 !important;
    }
    table.inv-matrix-tbl td.inv-m-9-11 {
        background-color: rgba(249, 115, 22, 0.22) !important;
        color: #fb923c !important;
        font-weight: 700 !important;
    }
    table.inv-matrix-tbl td.inv-m-12p {
        background-color: rgba(239, 68, 68, 0.22) !important;
        color: #f87171 !important;
        font-weight: 700 !important;
    }
    table.inv-matrix-tbl td.inv-m-nosale {
        background-color: rgba(148, 163, 184, 0.16) !important;
        color: #94a3b8 !important;
        font-weight: 600 !important;
    }
    table.inv-matrix-tbl td.inv-nostock {
        color: #6e7681 !important;
    }
    /* Solid opaque tier colors inside sticky Total footer row */
    table.inv-matrix-tbl tfoot tr.total-row td.inv-m-1-3 {
        background-color: #0d281c !important;
        color: #4ade80 !important;
    }
    table.inv-matrix-tbl tfoot tr.total-row td.inv-m-3-5 {
        background-color: #29220d !important;
        color: #facc15 !important;
    }
    table.inv-matrix-tbl tfoot tr.total-row td.inv-m-6-8 {
        background-color: #2b1f0f !important;
        color: #f6ad55 !important;
    }
    table.inv-matrix-tbl tfoot tr.total-row td.inv-m-9-11 {
        background-color: #2e1a0f !important;
        color: #fb923c !important;
    }
    table.inv-matrix-tbl tfoot tr.total-row td.inv-m-12p {
        background-color: #2e1215 !important;
        color: #f87171 !important;
    }
    table.inv-matrix-tbl tfoot tr.total-row td.inv-m-nosale {
        background-color: #1a2230 !important;
        color: #94a3b8 !important;
    }
    table.inv-matrix-tbl tfoot tr.total-row td.inv-nostock {
        background-color: #132033 !important;
        color: #8b949e !important;
    }
    /* Equal-Size 4 KPI Cards inside Rounded Border Frame */
    .inv-kpi-panel {
        background-color: #070b12;
        border: 1.5px solid #30363d;
        border-radius: 14px;
        padding: 14px;
        margin: 6px 0 14px 0;
    }
    .inv-kpi-grid {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 14px;
        align-items: stretch;
    }
    @media (max-width: 960px) {
        .inv-kpi-grid {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }
    }
    .inv-kpi-card {
        background-color: #0b0f17;
        border: 1.5px solid #2b3545;
        border-radius: 12px;
        padding: 0;
        overflow: hidden;
        min-height: 124px;
        height: 100%;
        box-sizing: border-box;
        display: flex;
        flex-direction: column;
    }
    .kpi-card-cyan,
    .kpi-card-amber,
    .kpi-card-emerald,
    .kpi-card-violet {
        border-color: #2b3545;
    }
    .inv-kpi-label {
        display: flex;
        align-items: center;
        gap: 8px;
        width: 100%;
        box-sizing: border-box;
        padding: 9px 14px;
        background-color: #111b2a !important;
        border-bottom: 1.5px solid #263448 !important;
        font-family: "Century Gothic", "Segoe UI", sans-serif;
        font-size: 0.85rem;
        font-weight: 700;
        color: #f0f6fc !important;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .kpi-hdr-cyan,
    .kpi-hdr-amber,
    .kpi-hdr-emerald,
    .kpi-hdr-violet {
        background: #111b2a !important;
        border-bottom-color: #263448 !important;
    }
    .inv-kpi-body {
        padding: 12px 14px 13px 14px;
        flex: 1;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
    }
    .inv-kpi-value {
        font-family: "Century Gothic", "Segoe UI", sans-serif;
        font-size: clamp(1.1rem, 1.5vw, 1.55rem);
        font-weight: 700;
        color: #f0f6fc !important;
        line-height: 1.25;
        white-space: nowrap;
    }
    .inv-kpi-pill {
        display: inline-block;
        width: fit-content;
        margin-top: 8px;
        padding: 2px 10px;
        border-radius: 999px;
        background-color: #161b22;
        border: 1px solid #2b323d;
        font-family: "Century Gothic", "Segoe UI", sans-serif;
        font-size: 0.78rem;
        font-weight: 600;
        color: #9ea7b3 !important;
        white-space: nowrap;
    }
    /* Rounded Report Card Frame for ALL Reports (Flush Top Header) */
    .inv-report-card {
        background-color: #070b12;
        border: 1.5px solid #30363d;
        border-radius: 14px;
        padding: 0;
        overflow: hidden;
        margin-bottom: 16px;
    }
    .inv-report-body {
        padding: 12px 14px 14px 14px;
    }
    .inv-report-card .inv-matrix-wrap {
        margin-bottom: 0 !important;
    }
    /* Compact Section Headings so long Handler names & bottom report titles fit cleanly */
    .inv-sec-heading {
        font-family: "Century Gothic", "Segoe UI", sans-serif !important;
        font-size: clamp(0.95rem, 1.12vw, 1.15rem) !important;
        font-weight: 700 !important;
        color: #f0f6fc !important;
        margin: 2px 0 4px 0 !important;
        line-height: 1.3 !important;
        letter-spacing: 0.2px;
    }
    .inv-sub-heading {
        font-family: "Century Gothic", "Segoe UI", sans-serif !important;
        font-size: clamp(0.90rem, 1.05vw, 1.08rem) !important;
        font-weight: 700 !important;
        color: #f0f6fc !important;
        margin: 0 0 10px 0 !important;
        line-height: 1.3 !important;
    }
    .inv-small-report-heading {
        font-family: "Century Gothic", "Segoe UI", sans-serif !important;
        font-size: clamp(0.86rem, 0.98vw, 1.02rem) !important;
        font-weight: 700 !important;
        color: #f0f6fc !important;
        margin: 0 0 10px 0 !important;
        line-height: 1.3 !important;
    }
    .inv-sub-wrap table.inv-matrix-tbl {
        font-size: 12.2px !important;
    }
    .inv-sub-wrap table.inv-matrix-tbl th {
        font-size: 11.8px !important;
        padding: 6px 8px !important;
    }
    .inv-sub-wrap table.inv-matrix-tbl td {
        padding: 6px 8px !important;
    }
    /* Right-aligned sleek rounded pill toggle for Days / Months */
    div[data-testid="stRadio"] {
        display: flex !important;
        justify-content: flex-end !important;
        width: 100% !important;
        margin: 0 !important;
    }
    div[data-testid="stRadio"] > div[role="radiogroup"] {
        display: inline-flex !important;
        align-items: center !important;
        gap: 5px !important;
        background: linear-gradient(135deg, #0c1424 0%, #121e33 100%) !important;
        border: 1.5px solid #388bfd !important;
        border-radius: 999px !important;
        padding: 4px 6px !important;
        box-shadow: 0 0 12px rgba(31, 111, 235, 0.28) !important;
        width: fit-content !important;
        margin-left: auto !important;
    }
    div[data-testid="stRadio"] label[data-baseweb="radio"] {
        padding: 5px 16px !important;
        border-radius: 999px !important;
        border: 1px solid transparent !important;
        margin: 0 !important;
        cursor: pointer !important;
        transition: all 0.18s ease !important;
        background-color: transparent !important;
    }
    div[data-testid="stRadio"] label[data-baseweb="radio"] > div:first-child {
        display: none !important;
    }
    div[data-testid="stRadio"] label[data-baseweb="radio"] p {
        font-size: 0.88rem !important;
        font-weight: 700 !important;
        color: #9ea7b3 !important;
        margin: 0 !important;
    }
    div[data-testid="stRadio"] label[data-baseweb="radio"]:hover {
        background-color: #162235 !important;
        border-color: #30363d !important;
    }
    div[data-testid="stRadio"] label[data-baseweb="radio"]:hover p {
        color: #ffffff !important;
    }
    div[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) {
        background: linear-gradient(135deg, #1f6feb 0%, #2563eb 100%) !important;
        border: 1px solid #79c0ff !important;
        box-shadow: 0 0 8px rgba(88, 166, 255, 0.45) !important;
    }
    div[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) p {
        color: #ffffff !important;
    }
    /* Inventory Age Bucket Analysis Banner & Sleek Slate Table (Matches Reference UI) */
    .age-bucket-banner {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 10px;
        background: linear-gradient(90deg, rgba(16, 185, 129, 0.16) 0%, rgba(11, 18, 32, 0.96) 48%, rgba(30, 58, 138, 0.30) 100%);
        border: 1px solid #1f7a4c;
        border-radius: 10px;
        padding: 9px 16px;
        margin-bottom: 10px;
        font-family: "Century Gothic", "Segoe UI", sans-serif;
    }
    .age-bucket-icon {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 26px;
        height: 26px;
        border-radius: 7px;
        background-color: rgba(56, 139, 253, 0.16);
        border: 1px solid rgba(88, 166, 255, 0.38);
        color: #58a6ff;
        flex-shrink: 0;
    }
    .age-bucket-title {
        font-size: clamp(0.95rem, 1.12vw, 1.15rem);
        font-weight: 700;
        color: #f0f6fc !important;
        letter-spacing: 0.2px;
    }
    .age-bucket-scope {
        font-size: 0.86rem;
        font-weight: 600;
        color: #f0f6fc !important;
        opacity: 0.88;
        margin-left: 2px;
    }
    .age-bucket-wrap {
        width: 100%;
        overflow-x: auto;
        border: 1px solid #263040;
        border-radius: 10px;
        background-color: #0b111c;
    }
    table.age-bucket-tbl {
        width: 100%;
        border-collapse: separate;
        border-spacing: 0;
        font-family: "Century Gothic", "Segoe UI", sans-serif;
        font-size: 13px;
        color: #f0f6fc;
    }
    table.age-bucket-tbl thead th {
        background-color: #111b2a !important;
        color: #f0f6fc !important;
        font-weight: 700 !important;
        font-size: 12.5px !important;
        text-align: center !important;
        padding: 10px 12px;
        border-bottom: 1.5px solid #263448;
        border-right: 1px solid #1e2a3b;
        white-space: nowrap;
    }
    table.age-bucket-tbl thead th:last-child {
        border-right: none;
    }
    table.age-bucket-tbl tbody td {
        padding: 9px 12px;
        border-bottom: 1px solid #1b2434;
        border-right: 1px solid #151d2b;
        background-color: #0f1726;
        white-space: nowrap;
    }
    table.age-bucket-tbl tbody tr:nth-child(even) td {
        background-color: #131c2e;
    }
    table.age-bucket-tbl tbody tr:hover td {
        background-color: #18253b !important;
    }
    table.age-bucket-tbl tbody td.ab-lbl {
        text-align: left !important;
        font-weight: 700 !important;
        color: #ffffff !important;
        padding-left: 14px;
    }
    .ab-grip {
        color: #4b5563 !important;
        margin-right: 7px;
        font-size: 11px;
        letter-spacing: -1px;
    }
    table.age-bucket-tbl td.num {
        text-align: right;
    }
    table.age-bucket-tbl td.ctr {
        text-align: center;
    }
    table.age-bucket-tbl tfoot tr.ab-total td {
        background-color: #0a101d !important;
        color: #ffffff !important;
        font-weight: 700 !important;
        font-size: 13.5px !important;
        padding: 10px 12px;
        border-top: 2px solid #2f4362 !important;
        border-right: 1px solid #161d29;
        white-space: nowrap;
    }
    table.age-bucket-tbl tfoot tr.ab-total td.ab-lbl {
        text-align: left !important;
        padding-left: 14px;
        color: #ffffff !important;
    }
    /* 6-Tier Heatmap Colors inside Age Bucket Table */
    table.age-bucket-tbl td.inv-m-1-3 {
        background-color: rgba(34, 197, 94, 0.17) !important;
        color: #4ade80 !important;
        font-weight: 700 !important;
    }
    table.age-bucket-tbl td.inv-m-3-5 {
        background-color: rgba(234, 179, 8, 0.17) !important;
        color: #facc15 !important;
        font-weight: 700 !important;
    }
    table.age-bucket-tbl td.inv-m-6-8 {
        background-color: rgba(230, 145, 56, 0.19) !important;
        color: #f6ad55 !important;
        font-weight: 700 !important;
    }
    table.age-bucket-tbl td.inv-m-9-11 {
        background-color: rgba(249, 115, 22, 0.23) !important;
        color: #fb923c !important;
        font-weight: 700 !important;
    }
    table.age-bucket-tbl td.inv-m-12p {
        background-color: rgba(239, 68, 68, 0.23) !important;
        color: #f87171 !important;
        font-weight: 700 !important;
    }
    table.age-bucket-tbl td.inv-m-nosale {
        background-color: rgba(148, 163, 184, 0.16) !important;
        color: #94a3b8 !important;
        font-weight: 600 !important;
    }
    table.age-bucket-tbl td.inv-nostock {
        color: #6e7681 !important;
    }
    /* Unified Executive Brand Header Banner (Single System Heading Color) */
    .app-hero-banner {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 16px;
        background-color: #111b2a;
        border: 1.5px solid #263448;
        border-radius: 14px;
        padding: 14px 20px;
        margin: 0 0 14px 0;
        box-shadow: 0 4px 18px rgba(0, 0, 0, 0.45);
    }
    .app-hero-left {
        display: flex;
        align-items: center;
        gap: 14px;
    }
    .app-brand-logo {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 46px;
        height: 46px;
        border-radius: 12px;
        background-color: #18263b;
        border: 1.5px solid #304463;
        flex-shrink: 0;
    }
    .app-hero-title {
        font-family: "Century Gothic", "Segoe UI", sans-serif !important;
        font-size: clamp(1.22rem, 1.75vw, 1.60rem) !important;
        font-weight: 700 !important;
        color: #f0f6fc !important;
        line-height: 1.2 !important;
        margin: 0 !important;
    }
    .app-hero-sub {
        font-family: "Century Gothic", "Segoe UI", sans-serif !important;
        font-size: 0.80rem !important;
        font-weight: 600 !important;
        color: #94a3b8 !important;
        margin-top: 3px;
        letter-spacing: 0.4px;
    }
    .app-hero-badge {
        display: inline-flex;
        align-items: center;
        gap: 7px;
        padding: 6px 13px;
        border-radius: 999px;
        background: rgba(16, 185, 129, 0.12);
        border: 1px solid rgba(52, 211, 153, 0.35);
        color: #34d399 !important;
        font-size: 0.78rem;
        font-weight: 700;
        white-space: nowrap;
    }
    .app-live-dot {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background-color: #22c55e;
        box-shadow: 0 0 8px #22c55e;
        display: inline-block;
    }
    /* Sidebar Brand & Section Headers */
    .sb-brand-card {
        display: flex;
        align-items: center;
        gap: 10px;
        background-color: #111b2a;
        border: 1px solid #263448;
        border-radius: 12px;
        padding: 10px 12px;
        margin-bottom: 14px;
    }
    .sb-brand-name {
        font-family: "Century Gothic", "Segoe UI", sans-serif;
        font-size: 0.94rem;
        font-weight: 700;
        color: #f0f6fc !important;
        line-height: 1.15;
    }
    .sb-brand-tag {
        font-size: 0.70rem;
        font-weight: 700;
        color: #94a3b8 !important;
        letter-spacing: 0.8px;
        text-transform: uppercase;
    }
    .ui-hdr-row {
        display: flex;
        align-items: center;
        gap: 9px;
        margin: 2px 0 8px 0;
        font-family: "Century Gothic", "Segoe UI", sans-serif;
    }
    .ui-sb-hdr {
        display: flex;
        align-items: center;
        gap: 9px;
        margin: 2px 0 10px 0;
        font-family: "Century Gothic", "Segoe UI", sans-serif;
        font-size: 1.02rem;
        font-weight: 700;
        color: #f0f6fc !important;
    }
    /* Unified Monochrome Professional Icon Badges (No Rainbow Clutter) */
    .ico-badge {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 28px;
        height: 28px;
        border-radius: 8px;
        flex-shrink: 0;
    }
    .ico-badge-sm {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 22px;
        height: 22px;
        border-radius: 6px;
        flex-shrink: 0;
    }
    .ico-cyan,
    .ico-emerald,
    .ico-amber,
    .ico-violet,
    .ico-rose,
    .ico-sky {
        background-color: #18263b;
        border: 1px solid #2e4260;
        color: #f0f6fc;
    }
    /* Unified Material Icons inside Streamlit Tabs */
    button[data-baseweb="tab"] span[data-testid="stIconMaterial"] {
        color: #f0f6fc !important;
    }
    .quick-days-lbl {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        font-family: "Century Gothic", "Segoe UI", sans-serif;
        font-size: 0.88rem;
        font-weight: 700;
        color: #e6edf3 !important;
        padding-top: 6px;
        white-space: nowrap;
    }
    .db-badge-flex {
        display: flex;
        align-items: center;
        gap: 8px;
    }
    .app-hero-right {
        display: flex;
        align-items: center;
        gap: 10px;
        flex-wrap: wrap;
        justify-content: flex-end;
    }
    .app-admin-badge {
        display: inline-flex;
        align-items: center;
        gap: 7px;
        padding: 6px 13px;
        border-radius: 999px;
        background: rgba(139, 92, 246, 0.16);
        border: 1px solid rgba(192, 132, 252, 0.48);
        color: #d8b4fe !important;
        font-size: 0.78rem;
        font-weight: 700;
        white-space: nowrap;
    }
    .admin-badge-ok {
        background: linear-gradient(135deg, rgba(139, 92, 246, 0.18), rgba(59, 130, 246, 0.16));
        border: 1px solid rgba(192, 132, 252, 0.55);
        color: #e9d5ff !important;
        padding: 8px 12px;
        border-radius: 8px;
        font-size: 0.84rem;
        font-weight: 700;
        margin-bottom: 8px;
    }
    .admin-gate-header {
        display: flex;
        flex-direction: column;
        align-items: center;
        text-align: center;
        gap: 10px;
        padding: 12px 6px 14px 6px;
    }
    .admin-gate-title {
        font-family: "Century Gothic", "Segoe UI", sans-serif !important;
        font-size: 1.35rem !important;
        font-weight: 700 !important;
        color: #ffffff !important;
        margin: 0 !important;
    }
    .admin-gate-sub {
        font-family: "Century Gothic", "Segoe UI", sans-serif !important;
        font-size: 0.84rem !important;
        color: #94a3b8 !important;
        margin: 0 !important;
    }
    /* Unified Control Bar & Gate Box Styling (Works on Streamlit 1.39 through 1.55+) */
    div[data-testid="stVerticalBlock"][class*="st-key-ctrl_box_"],
    div[class*="st-key-ctrl_box_"] > div[data-testid="stVerticalBlockBorderWrapper"],
    div[class*="st-key-ctrl_box_"]:not([data-testid="stVerticalBlock"]):not(:has([data-testid="stVerticalBlockBorderWrapper"])) > div[data-testid="stVerticalBlock"] {
        background-color: #070b12 !important;
        border: 1.5px solid #30363d !important;
        border-radius: 14px !important;
        padding: 14px 16px !important;
        margin-bottom: 14px !important;
    }
    /* Bulletproof Flush Edge-to-Edge Report Cards (Zero Top/Left/Right Gap on Streamlit 1.39–1.55+) */
    div[data-testid="stVerticalBlock"][class*="st-key-flush_"],
    div[class*="st-key-flush_"] > div[data-testid="stVerticalBlockBorderWrapper"],
    div[class*="st-key-flush_"]:not([data-testid="stVerticalBlock"]):not(:has([data-testid="stVerticalBlockBorderWrapper"])) > div[data-testid="stVerticalBlock"],
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.rep-hdr-marker),
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.rep-hdr-flush),
    div[data-testid="stVerticalBlock"]:has(> div[data-testid="stHorizontalBlock"] .rep-hdr-marker),
    div[data-testid="stVerticalBlock"]:has(> div[data-testid="stLayoutWrapper"] > div[data-testid="stHorizontalBlock"] .rep-hdr-marker) {
        background-color: #070b12 !important;
        border: 1.5px solid #30363d !important;
        border-radius: 14px !important;
        padding: 0 !important;
        overflow: hidden !important;
        gap: 0 !important;
        margin-bottom: 14px !important;
    }
    div[class*="st-key-flush_"]:not([data-testid="stVerticalBlock"]) {
        padding: 0 !important;
        border: none !important;
        background: transparent !important;
    }
    div[class*="st-key-flush_"] div[data-testid="stVerticalBlockBorderWrapper"] div[data-testid="stVerticalBlock"] {
        padding: 0 !important;
        gap: 0 !important;
    }
    /* Direct Header Child inside Flush Card: 0px Padding & 0px Margin so Header Touches Top/Left/Right Border */
    div[data-testid="stVerticalBlock"][class*="st-key-flush_"] > div:has(.rep-hdr-marker),
    div[data-testid="stVerticalBlock"][class*="st-key-flush_"] > div:has(.rep-hdr-flush),
    div[class*="st-key-flush_"]:not([data-testid="stVerticalBlock"]) > div[data-testid="stVerticalBlock"] > div:has(.rep-hdr-marker),
    div[class*="st-key-flush_"]:not([data-testid="stVerticalBlock"]) > div[data-testid="stVerticalBlock"] > div:has(.rep-hdr-flush),
    div[class*="st-key-flush_"] div[data-testid="stVerticalBlockBorderWrapper"] div[data-testid="stVerticalBlock"] > div:has(.rep-hdr-marker),
    div[class*="st-key-flush_"] div[data-testid="stVerticalBlockBorderWrapper"] div[data-testid="stVerticalBlock"] > div:has(.rep-hdr-flush) {
        padding: 0 !important;
        margin: 0 !important;
        width: 100% !important;
    }
    div[data-testid="stElementContainer"]:has(.rep-hdr-flush),
    div[data-testid="stElementContainer"]:has(.rep-hdr-flush) > div[data-testid="stMarkdown"],
    div[data-testid="stElementContainer"]:has(.rep-hdr-flush) div[data-testid="stMarkdownContainer"] {
        margin: 0 !important;
        padding: 0 !important;
        width: 100% !important;
    }
    /* Direct Body Children inside Flush Card: Clean 16px Left/Right Padding & 14px Bottom Padding */
    div[data-testid="stVerticalBlock"][class*="st-key-flush_"] > div:not(:has(.rep-hdr-marker)):not(:has(.rep-hdr-flush)),
    div[class*="st-key-flush_"]:not([data-testid="stVerticalBlock"]) > div[data-testid="stVerticalBlock"] > div:not(:has(.rep-hdr-marker)):not(:has(.rep-hdr-flush)),
    div[class*="st-key-flush_"] div[data-testid="stVerticalBlockBorderWrapper"] div[data-testid="stVerticalBlock"] > div:not(:has(.rep-hdr-marker)):not(:has(.rep-hdr-flush)) {
        padding: 10px 16px 0 16px !important;
        margin: 0 !important;
        box-sizing: border-box !important;
        width: 100% !important;
    }
    div[data-testid="stVerticalBlock"][class*="st-key-flush_"] > div:last-child:not(:has(.rep-hdr-marker)):not(:has(.rep-hdr-flush)),
    div[class*="st-key-flush_"]:not([data-testid="stVerticalBlock"]) > div[data-testid="stVerticalBlock"] > div:last-child:not(:has(.rep-hdr-marker)):not(:has(.rep-hdr-flush)),
    div[class*="st-key-flush_"] div[data-testid="stVerticalBlockBorderWrapper"] div[data-testid="stVerticalBlock"] > div:last-child:not(:has(.rep-hdr-marker)):not(:has(.rep-hdr-flush)) {
        padding-bottom: 14px !important;
    }
    div[class*="st-key-flush_"] .inv-matrix-wrap {
        margin-bottom: 0 !important;
    }
    div[class*="st-key-flush_"] .inv-legend-bar {
        margin: 0 !important;
    }
    /* Unified Single-Color Full-Width Report Header Bar (Attached Flush to Top/Left/Right Borders) */
    div[data-testid="stHorizontalBlock"]:has(.rep-hdr-marker) {
        display: flex !important;
        align-items: center !important;
        justify-content: space-between !important;
        gap: 12px !important;
        width: 100% !important;
        box-sizing: border-box !important;
        padding: 10px 16px !important;
        margin: 0 !important;
        border-radius: 0 !important;
        border: none !important;
        border-bottom: 1.5px solid #263448 !important;
        background: #111b2a !important;
        box-shadow: none !important;
    }
    /* Left column takes all remaining space; Right column shrinks tightly & sits flush at far right edge */
    div[data-testid="stHorizontalBlock"]:has(.rep-hdr-marker) > div[data-testid="stColumn"]:first-child {
        flex: 1 1 auto !important;
        width: auto !important;
        min-width: 0 !important;
        padding: 0 !important;
        margin: 0 !important;
    }
    div[data-testid="stHorizontalBlock"]:has(.rep-hdr-marker) > div[data-testid="stColumn"]:last-child {
        flex: 0 0 auto !important;
        width: auto !important;
        min-width: fit-content !important;
        max-width: fit-content !important;
        margin-left: auto !important;
        padding: 0 !important;
        display: flex !important;
        justify-content: flex-end !important;
        align-items: center !important;
    }
    div[data-testid="stHorizontalBlock"]:has(.rep-hdr-marker) div[data-testid="stVerticalBlock"],
    div[data-testid="stHorizontalBlock"]:has(.rep-hdr-marker) div[data-testid="stElementContainer"],
    div[data-testid="stHorizontalBlock"]:has(.rep-hdr-marker) div[data-testid="stMarkdown"],
    div[data-testid="stHorizontalBlock"]:has(.rep-hdr-marker) div[data-testid="stMarkdownContainer"] {
        margin: 0 !important;
        padding: 0 !important;
        gap: 0 !important;
    }
    div[data-testid="stHorizontalBlock"]:has(.rep-hdr-marker) > div[data-testid="stColumn"]:last-child div[data-testid="stVerticalBlock"],
    div[data-testid="stHorizontalBlock"]:has(.rep-hdr-marker) > div[data-testid="stColumn"]:last-child div[data-testid="stElementContainer"],
    div[data-testid="stHorizontalBlock"]:has(.rep-hdr-marker) > div[data-testid="stColumn"]:last-child div[data-testid="stRadio"] {
        width: auto !important;
        display: flex !important;
        justify-content: flex-end !important;
        align-items: center !important;
        margin-left: auto !important;
    }
    div[data-testid="stHorizontalBlock"]:has(.rep-hdr-marker) .ui-hdr-row {
        margin: 0 !important;
    }
    /* Age Bucket inline title inside Unified Header Bar */
    .age-bucket-inline {
        display: flex;
        align-items: center;
        gap: 10px;
        font-family: "Century Gothic", "Segoe UI", sans-serif;
    }
    /* Standalone Flush Full-Width Header Bars (Reports 3 & 4 + Admin Cards) */
    .rep-hdr-bar {
        display: flex;
        align-items: center;
        gap: 9px;
        width: 100%;
        box-sizing: border-box;
        padding: 10px 16px;
        margin: 0;
        border: none;
        border-bottom: 1.5px solid #263448;
        border-radius: 0;
        background-color: #111b2a;
        font-family: "Century Gothic", "Segoe UI", sans-serif;
    }
    .rep-hdr-bar-amber,
    .rep-hdr-bar-rose,
    .rep-hdr-bar-emerald,
    .rep-hdr-bar-cyan,
    .rep-hdr-bar-sky,
    .rep-hdr-bar-violet {
        background-color: #111b2a !important;
        border-bottom-color: #263448 !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------
# MASTER LOOKUP DATA (EXACT REPLICA OF HIDDEN 'List' SHEET)
# ---------------------------------------------------------
SIZE_TABLE_DATA = [
    (0.15, "0.15 UP", "0.15 - 0.29"),
    (0.18, "0.18 UP", "0.15 - 0.29"),
    (0.23, "0.23 UP", "0.15 - 0.29"),
    (0.30, "0.30 UP", "0.30 - 0.49"),
    (0.35, "0.35 UP", "0.30 - 0.49"),
    (0.40, "0.40 UP", "0.30 - 0.49"),
    (0.45, "0.45 UP", "0.30 - 0.49"),
    (0.50, "0.50 UP", "0.50 - 0.69"),
    (0.55, "0.55 UP", "0.50 - 0.69"),
    (0.60, "0.60 UP", "0.50 - 0.69"),
    (0.65, "0.65 UP", "0.50 - 0.69"),
    (0.70, "0.70 UP", "0.70 - 0.99"),
    (0.75, "0.75 UP", "0.70 - 0.99"),
    (0.80, "0.80 UP", "0.70 - 0.99"),
    (0.85, "0.85 UP", "0.70 - 0.99"),
    (0.90, "0.90 UP", "0.70 - 0.99"),
    (1.00, "1.00 UP", "1.00 - 1.19"),
    (1.20, "1.20 UP", "1.20 - 1.49"),
    (1.50, "1.50 UP", "1.50 - 1.99"),
    (2.00, "2.00 UP", "2.00 - 2.99"),
    (2.50, "2.50 UP", "2.00 - 2.99"),
    (3.00, "3.00 UP", "3.00 - 3.99"),
    (3.50, "3.50 UP", "3.00 - 3.99"),
    (4.00, "4.00 UP", "4.00 - 4.99"),
    (5.00, "5.00 UP", "5.00 - 5.99"),
    (6.00, "6.00 UP", "6.00 - 6.99"),
    (7.00, "7.00 UP", "7.00 - 7.99"),
    (8.00, "8.00 UP", "8.00 - 8.99"),
    (9.00, "9.00 UP", "9.00 - 9.99"),
    (10.00, "10.00 UP", "10.00 & Up"),
]

CTS_BINS = np.array([s[0] for s in SIZE_TABLE_DATA], dtype=float)
SIZE_LABELS = np.array([s[1] for s in SIZE_TABLE_DATA], dtype=object)
GROUP_LABELS = np.array([s[2] for s in SIZE_TABLE_DATA], dtype=object)

SHAPE_LIST = [
    "RBC", "Cushion", "Marquise", "Pear", "Princess", "Heart", "Oval",
    "Emerald", "Radiant", "SqEmerald", "FS", "KITE", "Bullet", "Old Miner",
    "Triple", "PNT",
]

COLOR_MAP_DATA = [
    ("D", "DEF"), ("E", "DEF"), ("F", "DEF"),
    ("G", "GH"), ("H", "GH"),
    ("I", "IJK"), ("J", "IJK"), ("K", "IJK"),
    ("L", "LMN & Down"), ("M", "LMN & Down"), ("N", "LMN & Down"),
    ("O", "LMN & Down"), ("P", "LMN & Down"), ("Q", "LMN & Down"),
    ("R", "LMN & Down"), ("S", "LMN & Down"), ("T", "LMN & Down"),
    ("U", "LMN & Down"), ("V", "LMN & Down"), ("W", "LMN & Down"),
    ("X", "LMN & Down"), ("Y", "LMN & Down"), ("Z", "LMN & Down"),
    ("Fancy Color", "Fancy Color"),
]

CLARITY_MAP_DATA = [
    ("FL", "IF"), ("IF", "IF"),
    ("VVS1", "VVS"), ("VVS2", "VVS"),
    ("VS1", "VS"), ("VS2", "VS"),
    ("SI1", "SI"), ("SI2", "SI"),
    ("I1", "I"), ("I2", "I"), ("I3", "I"),
]

COL_ALIASES = {
    "Date": [
        "inv date", "invoice date", "sale date", "sales date", "bill date",
        "date", "upload date", "stock date", "inward date", "tran date", "vch date",
        "receive date", "rec date", "purchase date", "pur date", "entry date",
        "lab report date", "lab date"
    ],
    "Age": [
        "age (in days)", "age", "stock age", "stock.age", "sale.age", "days",
        "age days", "age(days)", "stock days", "inv age", "aging", "aging days",
        "ageing", "days in stock", "stock_age"
    ],
    "Stone No": [
        "stone no", "stone id", "stone_no", "stoneno", "stoneid",
        "packet no", "packet", "lot no", "lot", "stock id", "id",
        "barcode", "cert no", "report no", "item", "sku"
    ],
    "Shape": ["shape", "cut"],
    "Cts": ["cts", "weight", "sales.cts", "stock.cts", "carats", "carat", "wt"],
    "Color": ["color", "colour", "col"],
    "Clarity": ["clarity", "purity", "clar"],
    "Cost Amt$": [
        "cost amount$", "cost amount $", "cost amt$", "sale.cost amt$", "stock.cost amt$",
        "cost amt", "cost amount", "cost$", "cost", "total cost",
        "sale amt$", "sale amt", "sales amt$", "sales amt",
        "sale amount", "sales amount", "amount$", "amount $", "amount",
        "net amt", "net amount", "value", "total$", "total"
    ],
    "Handler": ["handler", "category", "dept", "group", "party", "customer"],
    "Pcs": ["pcs", "sale.pcs", "stock.pcs", "pieces", "qty", "quantity"],
}

DASH_COLORS = ["D", "E", "F", "G", "H", "I", "J", "K", "L", "M", "N", "Y", "Fancy Color"]
DASH_CLARITIES = ["IF", "VVS1", "VVS2", "VS1", "VS2", "SI1", "SI2"]
GROUP_COLORS = ["DEF", "GH", "IJK", "LMN & DOWN", "Fancy Color"]
GROUP_CLARITIES = ["IF", "VVS", "VS", "SI"]
AGE_BUCKETS = ["0-30 Days", "31-90 Days", "91-180 Days", "181-365 Days", "365+ Days"]

RAW_COLS = [
    "Date", "Age", "Stone No", "Shape", "Cts",
    "Color", "Clarity", "Cost Amt$", "Handler", "Pcs"
]

MAPPED_COLS = ["Date_ord", "Size", "Size Group", "Color Group", "Clarity Group"]

SALES_PARQUET_PATH = "data/sales.parquet"
STOCK_PARQUET_PATH = "data/stock.parquet"
LOG_JSON_PATH = "data/upload_log.json"


# ---------------------------------------------------------
# VECTORIZED DATE & MAPPING HELPERS (ZERO SLOW LAMBDAS)
# ---------------------------------------------------------
def fast_date_to_ordinal(series: pd.Series) -> np.ndarray:
    if series.empty:
        return np.array([], dtype=np.int32)
    dt = pd.to_datetime(series, errors="coerce")
    unix_days = (dt - pd.Timestamp("1970-01-01")).dt.days
    return np.where(unix_days.notna(), unix_days.fillna(0) + 719163, -1).astype(np.int32)


def fast_date_to_iso(series: pd.Series) -> pd.Series:
    dt = pd.to_datetime(series, errors="coerce")
    out = dt.dt.strftime("%Y-%m-%d")
    return out.where(dt.notna(), None)


def add_mapped_columns_fast(df: pd.DataFrame) -> pd.DataFrame:
    """Vectorized mapping (~20ms for 200,000 rows)."""
    if df is None or df.empty:
        return pd.DataFrame(columns=RAW_COLS + MAPPED_COLS)
    out = df.copy()
    cts_vals = pd.to_numeric(out["Cts"], errors="coerce").fillna(0.0).to_numpy()
    idx = np.clip(np.searchsorted(CTS_BINS, cts_vals, side="right") - 1, 0, len(CTS_BINS) - 1)
    out["Size"] = SIZE_LABELS[idx]
    out["Size Group"] = GROUP_LABELS[idx]
    out["Color"] = out["Color"].fillna("").astype(str).str.strip()
    out.loc[out["Color"] == "", "Color"] = "Fancy Color"
    out["Color Group"] = out["Color"].map(dict(COLOR_MAP_DATA)).fillna("Fancy Color")
    out["Clarity Group"] = out["Clarity"].map(dict(CLARITY_MAP_DATA)).fillna("")
    out["Date_ord"] = fast_date_to_ordinal(out["Date"])
    if (out["Age"] == 0).all() and (out["Date_ord"] > 0).any():
        today_ord = date.today().toordinal()
        out["Age"] = np.where(out["Date_ord"] > 0, np.maximum(today_ord - out["Date_ord"], 0), 0).astype(int)
    return out


def ensure_mapped_schema(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return add_mapped_columns_fast(pd.DataFrame(columns=RAW_COLS))
    if not set(MAPPED_COLS).issubset(df.columns):
        return add_mapped_columns_fast(df)
    if (df["Age"] == 0).all() and (df["Date_ord"] > 0).any():
        out = df.copy()
        today_ord = date.today().toordinal()
        out["Age"] = np.where(out["Date_ord"] > 0, np.maximum(today_ord - out["Date_ord"], 0), 0).astype(int)
        return out
    return df


def parse_smart_date_series(series: pd.Series) -> pd.Series:
    """Vectorized parser for datetime64, Excel serials (46357), and DD-MM-YYYY / YYYY-MM-DD strings."""
    if series.empty:
        return pd.Series(dtype="object")
    if pd.api.types.is_datetime64_any_dtype(series):
        dt = series
    else:
        num = pd.to_numeric(series, errors="coerce")
        is_ser = num.notna() & (num >= 20000) & (num <= 80000)
        dt = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")
        if is_ser.any():
            dt.loc[is_ser] = pd.Timestamp("1899-12-30") + pd.to_timedelta(num[is_ser], unit="D")
        rem = ~is_ser & series.notna()
        if rem.any():
            parsed = pd.to_datetime(series[rem], dayfirst=True, errors="coerce")
            still_na = parsed.isna()
            if still_na.any():
                parsed.loc[still_na] = pd.to_datetime(series[rem][still_na], dayfirst=False, errors="coerce")
            dt.loc[rem] = parsed
    return pd.Series([d.date() if pd.notna(d) else None for d in dt], index=series.index, dtype="object")


def clean_numeric_series(series: pd.Series) -> pd.Series:
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(series, errors="coerce")
    cleaned = series.astype(str).str.replace(r"[\$,\s]", "", regex=True)
    return pd.to_numeric(cleaned, errors="coerce")


def normalize_raw_df(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return add_mapped_columns_fast(pd.DataFrame(columns=RAW_COLS))

    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]

    lower_map = {c.lower(): c for c in df.columns}
    selected = {}
    for target, aliases in COL_ALIASES.items():
        found = None
        for a in aliases:
            if a in lower_map:
                found = lower_map[a]
                break
        if found is not None:
            selected[target] = df[found]
        else:
            selected[target] = 1 if target == "Pcs" else (0 if target in ("Age", "Cts", "Cost Amt$") else "")

    out = pd.DataFrame(selected)
    out["Date"] = parse_smart_date_series(out["Date"])
    out["Age"] = clean_numeric_series(out["Age"]).fillna(0).astype(int)
    out["Stone No"] = out["Stone No"].fillna("").astype(str).str.strip()
    out["Shape"] = out["Shape"].fillna("").astype(str).str.strip()
    out["Cts"] = clean_numeric_series(out["Cts"]).fillna(0.0).round(4)
    out["Color"] = out["Color"].fillna("").astype(str).str.strip()
    out.loc[out["Color"] == "", "Color"] = "Fancy Color"
    out["Clarity"] = out["Clarity"].fillna("").astype(str).str.strip()
    out["Cost Amt$"] = clean_numeric_series(out["Cost Amt$"]).fillna(0.0).round(2)
    out["Handler"] = out["Handler"].fillna("").astype(str).str.strip()
    out["Pcs"] = clean_numeric_series(out["Pcs"]).fillna(1).astype(int)

    valid_mask = (
        (out["Stone No"] != "")
        | (out["Cts"] > 0)
        | (out["Cost Amt$"] > 0)
        | (out["Shape"] != "")
    )
    out = out[valid_mask].reset_index(drop=True)
    return add_mapped_columns_fast(out)


# ---------------------------------------------------------
# ULTRA-FAST LOW-RAM CHUNKED 9-COLUMN XLSX PARSER
# (Skips 60-77 unneeded columns -> 65 MB reads in ~5s, <50 MB RAM!)
# ---------------------------------------------------------
def stream_fast_xlsx_only_target_cols(file_bytes: bytes, preferred_sheet: str = "") -> pd.DataFrame:
    with zipfile.ZipFile(io.BytesIO(file_bytes), "r") as z:
        ns_main = {"main": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
        ns_rel = {"rel": "http://schemas.openxmlformats.org/package/2006/relationships"}
        r_ns = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"

        rid_to_path = {}
        if "xl/_rels/workbook.xml.rels" in z.namelist():
            rels_xml = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
            for r in rels_xml.findall(".//rel:Relationship", ns_rel):
                target = r.attrib.get("Target", "")
                if not target.startswith("xl/"):
                    target = "xl/" + target.lstrip("/")
                rid_to_path[r.attrib.get("Id")] = target

        wb_xml = ET.fromstring(z.read("xl/workbook.xml"))
        sheet_path = None
        sheets_list = wb_xml.findall(".//main:sheet", ns_main)
        if preferred_sheet:
            for idx, s in enumerate(sheets_list, 1):
                if s.attrib.get("name", "").strip().lower() == preferred_sheet.strip().lower():
                    rid = s.attrib.get(r_ns)
                    sheet_path = rid_to_path.get(rid, f"xl/worksheets/sheet{idx}.xml")
                    break
        if sheet_path is None and sheets_list:
            rid = sheets_list[0].attrib.get(r_ns)
            sheet_path = rid_to_path.get(rid, "xl/worksheets/sheet1.xml")
        if not sheet_path or sheet_path not in z.namelist():
            return pd.DataFrame()

        shared_strings = []
        if "xl/sharedStrings.xml" in z.namelist():
            ss_raw = z.read("xl/sharedStrings.xml")
            t_re_b = re.compile(rb"<t\b[^>]*>(.*?)</t>", flags=re.DOTALL)
            for block in ss_raw.split(b"</si>")[:-1]:
                parts = t_re_b.findall(block)
                txt = (parts[0] if len(parts) == 1 else b"".join(parts)).decode("utf-8", errors="ignore")
                if "&" in txt:
                    txt = html.unescape(txt)
                shared_strings.append(txt)

        cell_hdr_re = re.compile(rb'<c\b([^>/]*)r="([A-Z]+)\d+"([^>/]*)>(.*?)</c>', flags=re.DOTALL)
        v_re_b = re.compile(rb"<v>(.*?)</v>")
        t_re_b = re.compile(rb"<t\b[^>]*>(.*?)</t>", flags=re.DOTALL)

        with z.open(sheet_path) as f:
            buf = b""
            header_parsed = False
            col_to_idx = {}
            target_names = []
            target_cell_re = None
            r_first = True
            rows_out = []
            n_cols = 0

            while True:
                chunk = f.read(4 * 1024 * 1024)
                if not chunk:
                    break
                buf += chunk
                parts = buf.split(b"</row>")
                buf = parts.pop()

                if not header_parsed and parts:
                    row1 = parts[0]
                    r_first = b'<c r="' in row1
                    hdr_by_lower = {}
                    for cm in cell_hdr_re.finditer(row1):
                        attrs = cm.group(1) + cm.group(3)
                        col_b = cm.group(2)
                        inner = cm.group(4)
                        if b't="inlineStr"' in attrs:
                            h_val = b"".join(t_re_b.findall(inner)).decode("utf-8", errors="ignore")
                        else:
                            vm = v_re_b.search(inner)
                            if not vm:
                                continue
                            v_b = vm.group(1)
                            h_val = shared_strings[int(v_b)] if b't="s"' in attrs else v_b.decode("utf-8", errors="ignore")
                        if "&" in h_val:
                            h_val = html.unescape(h_val)
                        h_clean = h_val.strip().lower()
                        if h_clean and h_clean not in hdr_by_lower:
                            hdr_by_lower[h_clean] = (col_b, h_val.strip())

                    for target, aliases in COL_ALIASES.items():
                        for a in aliases:
                            if a in hdr_by_lower:
                                col_b, orig_name = hdr_by_lower[a]
                                if col_b not in col_to_idx:
                                    col_to_idx[col_b] = len(target_names)
                                    target_names.append(orig_name)
                                break

                    if not target_names:
                        return pd.DataFrame()
                    n_cols = len(target_names)
                    cols_alt = b"|".join(sorted(col_to_idx.keys(), key=len, reverse=True))
                    if r_first:
                        target_cell_re = re.compile(
                            rb'<c r="(' + cols_alt + rb')\d+"([^>/]*)>(?:<f[^>]*>.*?</f>)?(?:<v>(.*?)</v>|<is>(.*?)</is>)',
                            flags=re.DOTALL,
                        )
                    else:
                        target_cell_re = re.compile(
                            rb'<c\b([^>/]*)r="(' + cols_alt + rb')\d+"([^>/]*)>(?:<f[^>]*>.*?</f>)?(?:<v>(.*?)</v>|<is>(.*?)</is>)',
                            flags=re.DOTALL,
                        )
                    header_parsed = True
                    parts = parts[1:]

                if header_parsed:
                    if r_first:
                        for row_b in parts:
                            vals = [None] * n_cols
                            found = False
                            for cm in target_cell_re.finditer(row_b):
                                c_idx = col_to_idx[cm.group(1)]
                                attrs = cm.group(2)
                                v_b = cm.group(3)
                                is_b = cm.group(4)
                                if v_b is not None:
                                    vals[c_idx] = shared_strings[int(v_b)] if b't="s"' in attrs else v_b.decode("utf-8", errors="ignore")
                                    found = True
                                elif is_b is not None:
                                    s_val = b"".join(t_re_b.findall(is_b)).decode("utf-8", errors="ignore")
                                    vals[c_idx] = html.unescape(s_val) if "&" in s_val else s_val
                                    found = True
                            if found:
                                rows_out.append(vals)
                    else:
                        for row_b in parts:
                            vals = [None] * n_cols
                            found = False
                            for cm in target_cell_re.finditer(row_b):
                                c_idx = col_to_idx[cm.group(2)]
                                attrs = cm.group(1) + cm.group(3)
                                v_b = cm.group(4)
                                is_b = cm.group(5)
                                if v_b is not None:
                                    vals[c_idx] = shared_strings[int(v_b)] if b't="s"' in attrs else v_b.decode("utf-8", errors="ignore")
                                    found = True
                                elif is_b is not None:
                                    s_val = b"".join(t_re_b.findall(is_b)).decode("utf-8", errors="ignore")
                                    vals[c_idx] = html.unescape(s_val) if "&" in s_val else s_val
                                    found = True
                            if found:
                                rows_out.append(vals)

        return pd.DataFrame(rows_out, columns=target_names)


def parse_uploaded_file_fast(uploaded_file, preferred_sheet: str = "") -> pd.DataFrame:
    """Zero-hashing, low-RAM parser: reads ONLY the 9-10 required columns."""
    name = uploaded_file.name.lower()
    raw_bytes = uploaded_file.getvalue()

    if name.endswith(".csv"):
        df = pd.read_csv(io.BytesIO(raw_bytes))
        return normalize_raw_df(df)

    # 1) Primary for .xlsx: Chunked 9-column byte-stream XML parser
    if name.endswith(".xlsx"):
        try:
            df_stream = stream_fast_xlsx_only_target_cols(raw_bytes, preferred_sheet)
            if not df_stream.empty:
                return normalize_raw_df(df_stream)
        except Exception:
            pass

    # 2) Secondary: Rust calamine (handles .xlsb and unusual .xlsx)
    try:
        xls = pd.ExcelFile(io.BytesIO(raw_bytes), engine="calamine")
        sheet_to_use = xls.sheet_names[0]
        if preferred_sheet:
            for s in xls.sheet_names:
                if s.strip().lower() == preferred_sheet.strip().lower():
                    sheet_to_use = s
                    break
        df = pd.read_excel(xls, sheet_name=sheet_to_use)
        return normalize_raw_df(df)
    except Exception:
        pass

    # 3) Final fallback: pyxlsb / openpyxl
    engine_name = "pyxlsb" if name.endswith(".xlsb") else "openpyxl"
    xls = pd.ExcelFile(io.BytesIO(raw_bytes), engine=engine_name)
    sheet_to_use = xls.sheet_names[0]
    if preferred_sheet:
        for s in xls.sheet_names:
            if s.strip().lower() == preferred_sheet.strip().lower():
                sheet_to_use = s
                break
    df = pd.read_excel(xls, sheet_name=sheet_to_use)
    return normalize_raw_df(df)


def deduplicate_sales(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    df = ensure_mapped_schema(df)
    has_stone = df["Stone No"].astype(str).str.strip() != ""
    with_stone = df[has_stone].drop_duplicates(subset=["Stone No", "Date"], keep="last")
    without_stone = df[~has_stone]
    return pd.concat([with_stone, without_stone], ignore_index=True).reset_index(drop=True)


# ---------------------------------------------------------
# GITHUB CLOUD DB PERSISTENCE LAYER (SEQUENTIAL + 409 RETRY)
# ---------------------------------------------------------
def get_github_config():
    try:
        gh = st.secrets.get("github", {})
        token = gh.get("token", "").strip()
        repo = gh.get("repo", "").strip()
        branch = gh.get("branch", "main").strip() or "main"
        if token and repo:
            return {"enabled": True, "token": token, "repo": repo, "branch": branch}
    except Exception:
        pass
    return {"enabled": False, "token": "", "repo": "", "branch": "main"}


def get_admin_password() -> str:
    """Reads Admin Password from Streamlit Secrets ([admin] password or ADMIN_PASSWORD), with fallback."""
    try:
        adm = st.secrets.get("admin", {})
        if hasattr(adm, "get"):
            pwd = str(adm.get("password", "")).strip()
            if pwd:
                return pwd
        for k in ("ADMIN_PASSWORD", "admin_password"):
            if k in st.secrets:
                pwd = str(st.secrets[k]).strip()
                if pwd:
                    return pwd
    except Exception:
        pass
    return "admin123"


def is_admin_url_requested() -> bool:
    """Returns True when URL contains ?admin=1 (or ?admin=true)."""
    try:
        val = st.query_params.get("admin", "")
        if isinstance(val, list):
            val = val[0] if val else ""
        return str(val).strip().lower() in ("1", "true", "yes")
    except Exception:
        return False


def gh_headers(token: str, raw: bool = False) -> dict:
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github.raw+json" if raw else "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def gh_get_sha(cfg: dict, path: str):
    url = f"https://api.github.com/repos/{cfg['repo']}/contents/{path}"
    resp = requests.get(url, headers=gh_headers(cfg["token"], raw=False), params={"ref": cfg["branch"]}, timeout=30)
    if resp.status_code == 200:
        return resp.json().get("sha")
    return None


def gh_download_bytes(cfg: dict, path: str):
    url = f"https://api.github.com/repos/{cfg['repo']}/contents/{path}"
    resp = requests.get(url, headers=gh_headers(cfg["token"], raw=True), params={"ref": cfg["branch"]}, timeout=60)
    if resp.status_code == 200:
        return resp.content
    return None


def gh_upload_bytes(cfg: dict, path: str, content_bytes: bytes, commit_msg: str) -> tuple[bool, str]:
    url = f"https://api.github.com/repos/{cfg['repo']}/contents/{path}"
    b64_data = base64.b64encode(content_bytes).decode("utf-8")
    for attempt in range(3):
        sha = gh_get_sha(cfg, path)
        payload = {
            "message": commit_msg,
            "content": b64_data,
            "branch": cfg["branch"],
        }
        if sha:
            payload["sha"] = sha
        resp = requests.put(url, headers=gh_headers(cfg["token"], raw=False), json=payload, timeout=90)
        if resp.status_code in (200, 201):
            return True, "Saved to GitHub DB"
        if resp.status_code == 409 and attempt < 2:
            time.sleep(1.5)
            continue
        return False, f"GitHub API Error ({resp.status_code}): {resp.text[:250]}"
    return False, "GitHub API Error (409): Conflict after retries"


def df_to_parquet_bytes(df: pd.DataFrame) -> bytes:
    clean = df[RAW_COLS].copy() if not df.empty else pd.DataFrame(columns=RAW_COLS)
    if not clean.empty:
        clean["Date"] = fast_date_to_iso(clean["Date"])
    buf = io.BytesIO()
    clean.to_parquet(buf, index=False, compression="snappy")
    return buf.getvalue()


def parquet_bytes_to_df(raw_bytes: bytes) -> pd.DataFrame:
    if not raw_bytes:
        return add_mapped_columns_fast(pd.DataFrame(columns=RAW_COLS))
    df = pd.read_parquet(io.BytesIO(raw_bytes))
    if df.empty:
        return add_mapped_columns_fast(pd.DataFrame(columns=RAW_COLS))
    if "Date" in df.columns:
        parsed_dt = pd.to_datetime(df["Date"], errors="coerce")
        df["Date"] = [d.date() if pd.notna(d) else None for d in parsed_dt]
    for col in RAW_COLS:
        if col not in df.columns:
            df[col] = 1 if col == "Pcs" else (0 if col in ("Age", "Cts", "Cost Amt$") else "")
    return add_mapped_columns_fast(df[RAW_COLS])


@st.cache_data(show_spinner=False, ttl=3600)
def cached_download_cloud_db(token: str, repo: str, branch: str):
    cfg = {"token": token, "repo": repo, "branch": branch}
    with ThreadPoolExecutor(max_workers=3) as ex:
        f_s = ex.submit(gh_download_bytes, cfg, SALES_PARQUET_PATH)
        f_st = ex.submit(gh_download_bytes, cfg, STOCK_PARQUET_PATH)
        f_l = ex.submit(gh_download_bytes, cfg, LOG_JSON_PATH)
        return f_s.result(), f_st.result(), f_l.result()


def load_all_from_cloud_db(cfg: dict):
    sales_bytes, stock_bytes, log_bytes = cached_download_cloud_db(cfg["token"], cfg["repo"], cfg["branch"])
    sales_df = parquet_bytes_to_df(sales_bytes) if sales_bytes else add_mapped_columns_fast(pd.DataFrame(columns=RAW_COLS))
    stock_df = parquet_bytes_to_df(stock_bytes) if stock_bytes else add_mapped_columns_fast(pd.DataFrame(columns=RAW_COLS))
    logs = json.loads(log_bytes.decode("utf-8")) if log_bytes else []
    return sales_df, stock_df, logs


# ---------------------------------------------------------
# 6-TIER COLOR HEATMAP & STICKY HTML TABLE RENDERERS
# ---------------------------------------------------------
def calc_abs_months(days_val: float) -> int:
    d = float(days_val)
    if d <= 0:
        return 0
    return max(1, int(d / 30.0 + 0.5))


def get_inv_tier_class(days_val, unit: str = "Days") -> str:
    if isinstance(days_val, (int, float, np.integer, np.floating)) and pd.notna(days_val):
        if unit == "Months":
            m = calc_abs_months(days_val)
            if m <= 3:
                return "inv-m-1-3"
            elif m <= 5:
                return "inv-m-3-5"
            elif m <= 8:
                return "inv-m-6-8"
            elif m <= 11:
                return "inv-m-9-11"
            else:
                return "inv-m-12p"
        d = float(days_val)
        if d <= 90:
            return "inv-m-1-3"
        elif d < 180:
            return "inv-m-3-5"
        elif d < 270:
            return "inv-m-6-8"
        elif d < 360:
            return "inv-m-9-11"
        else:
            return "inv-m-12p"
    if days_val == "No Sale":
        return "inv-m-nosale"
    if days_val == "No Stock":
        return "inv-nostock"
    return ""


def format_inv_runout(days_val, unit: str = "Days") -> tuple[str, str]:
    if isinstance(days_val, (int, float, np.integer, np.floating)) and pd.notna(days_val):
        d = int(round(float(days_val)))
        m_abs = calc_abs_months(days_val)
        if unit == "Months":
            return f"{m_abs:,}", f"{d:,} days ({m_abs:,} months)"
        return f"{d:,}", f"{d:,} days ({m_abs:,} months)"
    if days_val == "No Sale":
        return "No sales", "No sales in selected period"
    if days_val == "No Stock":
        return "No Stock", "No active stock"
    return "-", ""


# ---------------------------------------------------------
# MODERN COLORFUL SVG ICON & BRAND LOGO LIBRARY
# ---------------------------------------------------------
BRAND_LOGO_SVG = (
    '<svg width="30" height="30" viewBox="0 0 36 36" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<defs>'
    '<linearGradient id="diaTop" x1="4" y1="5" x2="32" y2="15" gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#38bdf8"/><stop offset="50%" stop-color="#818cf8"/><stop offset="100%" stop-color="#e879f9"/>'
    '</linearGradient>'
    '<linearGradient id="diaLeft" x1="4" y1="14" x2="18" y2="32" gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#06b6d4"/><stop offset="100%" stop-color="#2563eb"/>'
    '</linearGradient>'
    '<linearGradient id="diaMid" x1="12" y1="14" x2="24" y2="32" gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#60a5fa"/><stop offset="100%" stop-color="#7c3aed"/>'
    '</linearGradient>'
    '<linearGradient id="diaRight" x1="24" y1="14" x2="32" y2="32" gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#a855f7"/><stop offset="100%" stop-color="#ec4899"/>'
    '</linearGradient>'
    '</defs>'
    '<polygon points="9,6 27,6 33,14 3,14" fill="url(#diaTop)"/>'
    '<polygon points="3,14 13,14 18,32" fill="url(#diaLeft)"/>'
    '<polygon points="13,14 23,14 18,32" fill="url(#diaMid)"/>'
    '<polygon points="23,14 33,14 18,32" fill="url(#diaRight)"/>'
    '<polygon points="9,6 13,14 23,14 27,6" fill="#ffffff" fill-opacity="0.22"/>'
    '<path d="M29.5 2L30.4 4.6L33 5.5L30.4 6.4L29.5 9L28.6 6.4L26 5.5L28.6 4.6L29.5 2Z" fill="#facc15"/>'
    '</svg>'
)

MINI_LOGO_SVG = (
    '<svg width="24" height="24" viewBox="0 0 36 36" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<defs>'
    '<linearGradient id="sbDia1" x1="3" y1="6" x2="33" y2="32" gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#22d3ee"/><stop offset="52%" stop-color="#6366f1"/><stop offset="100%" stop-color="#f472b6"/>'
    '</linearGradient>'
    '</defs>'
    '<polygon points="9,6 27,6 33,14 18,32 3,14" fill="url(#sbDia1)"/>'
    '<polygon points="9,6 13,14 23,14 27,6" fill="#ffffff" fill-opacity="0.28"/>'
    '<polygon points="13,14 23,14 18,32" fill="#ffffff" fill-opacity="0.14"/>'
    '</svg>'
)

UI_ICONS = {
    "diamond": (
        '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M6 3h12l4 6-10 13L2 9z"/><path d="M2 9h20"/><path d="M12 22 8 9l4-6 4 6-4 13z"/></svg>'
    ),
    "hourglass": (
        '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M5 2h14"/><path d="M5 22h14"/><path d="M6 2v4.2a4 4 0 0 0 1.4 3L12 13l4.6-3.8A4 4 0 0 0 18 6.2V2"/>'
        '<path d="M6 22v-4.2a4 4 0 0 1 1.4-3L12 11l4.6 3.8a4 4 0 0 1 1.4 3V22"/></svg>'
    ),
    "trending": (
        '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/></svg>'
    ),
    "gauge": (
        '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M12 14l4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/></svg>'
    ),
    "matrix": (
        '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<rect x="3" y="3" width="18" height="18" rx="3"/><path d="M3 9h18"/><path d="M3 15h18"/>'
        '<path d="M9 3v18"/><path d="M15 3v18"/></svg>'
    ),
    "heatmap": (
        '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<rect x="3" y="3" width="7" height="7" rx="1.5" fill="currentColor" fill-opacity="0.35"/>'
        '<rect x="14" y="3" width="7" height="7" rx="1.5"/>'
        '<rect x="3" y="14" width="7" height="7" rx="1.5"/>'
        '<rect x="14" y="14" width="7" height="7" rx="1.5" fill="currentColor" fill-opacity="0.35"/></svg>'
    ),
    "layers": (
        '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<polygon points="12 2 2 7 12 12 22 7 12 2"/>'
        '<polyline points="2 12 12 17 22 12"/><polyline points="2 17 12 22 22 17"/></svg>'
    ),
    "shapes": (
        '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M12 2l9 7-9 13L3 9l9-7z"/><path d="M3 9h18"/></svg>'
    ),
    "cloud_db": (
        '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v6c0 1.66 3.58 3 8 3s8-1.34 8-3V5"/>'
        '<path d="M4 11v6c0 1.66 3.58 3 8 3s8-1.34 8-3v-6"/></svg>'
    ),
    "sliders": (
        '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/>'
        '<line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/>'
        '<line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/>'
        '<line x1="1" y1="14" x2="7" y2="14"/><line x1="9" y1="8" x2="15" y2="8"/>'
        '<line x1="17" y1="16" x2="23" y2="16"/></svg>'
    ),
    "bolt": (
        '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>'
    ),
    "upload_sales": (
        '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>'
        '<polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>'
    ),
    "stock_snap": (
        '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M21 12a9 9 0 1 1-9-9c2.52 0 4.93 1 6.74 2.74L21 8"/>'
        '<path d="M21 3v5h-5"/></svg>'
    ),
    "trash": (
        '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/>'
        '<path d="M10 11v6"/><path d="M14 11v6"/><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/></svg>'
    ),
    "zip_down": (
        '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>'
        '<polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>'
    ),
    "restore": (
        '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/>'
        '<path d="M3 3v5h5"/><path d="M12 7v5l4 2"/></svg>'
    ),
    "log_list": (
        '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>'
        '<polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/>'
        '<line x1="16" y1="17" x2="8" y2="17"/></svg>'
    ),
    "check_ok": (
        '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#34d399" stroke-width="2.4" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>'
    ),
    "warn_tri": (
        '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#fbbf24" stroke-width="2.2" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/>'
        '<line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>'
    ),
    "shield_lock": (
        '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>'
    ),
    "shield_ok": (
        '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#d8b4fe" stroke-width="2.2" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><polyline points="9 12 11 14 15 10"/></svg>'
    ),
}


def ui_icon_badge(name: str, tone: str = "cyan", small: bool = False) -> str:
    cls = "ico-badge-sm" if small else "ico-badge"
    return f'<span class="{cls} ico-{tone}">{UI_ICONS.get(name, "")}</span>'


def render_app_hero_header_html(db_connected: bool, is_admin: bool = False) -> str:
    right_html = ""
    if is_admin:
        status_pill = (
            '<div class="app-hero-badge"><span class="app-live-dot"></span>Cloud DB Live</div>'
            if db_connected else
            '<div class="app-hero-badge" style="background:rgba(245,158,11,0.12);border-color:rgba(251,191,36,0.4);color:#fbbf24 !important;">Session Mode</div>'
        )
        admin_pill = f'<div class="app-admin-badge">{UI_ICONS["shield_ok"]}<span>Admin Mode</span></div>'
        right_html = f'<div class="app-hero-right">{admin_pill}{status_pill}</div>'
    return (
        '<div class="app-hero-banner">'
        '<div class="app-hero-left">'
        f'<div class="app-brand-logo">{BRAND_LOGO_SVG}</div>'
        '<div>'
        '<div class="app-hero-title">Inventory Forecasting &amp; Stock Age</div>'
        '<div class="app-hero-sub">Diamond Stock Velocity • Aging &amp; Run-Out Intelligence</div>'
        '</div></div>'
        f'{right_html}'
        '</div>'
    )


def render_section_heading_html(
    icon_name: str,
    tone: str,
    title: str,
    css_class: str = "inv-sec-heading",
    small_badge: bool = False,
    header_bar_tone: str = "",
    standalone_bar: bool = False,
) -> str:
    if standalone_bar:
        bar_cls = f"rep-hdr-bar rep-hdr-bar-{tone} rep-hdr-flush"
        return (
            f'<div class="{bar_cls}">'
            f'{ui_icon_badge(icon_name, tone, small=small_badge)}'
            f'<div class="{css_class}" style="margin:0 !important;">{html.escape(title)}</div>'
            '</div>'
        )
    extra_cls = f" rep-hdr-marker rep-hdr-{header_bar_tone}" if header_bar_tone else ""
    return (
        f'<div class="ui-hdr-row{extra_cls}">'
        f'{ui_icon_badge(icon_name, tone, small=small_badge)}'
        f'<div class="{css_class}" style="margin:0 !important;">{html.escape(title)}</div>'
        '</div>'
    )


def render_kpi_cards_html(
    tot_stock_pcs: int,
    tot_stock_cost: float,
    avg_age: float,
    active_days_int: int,
    win_sales_cost: float,
    daily_sales_rate: float,
    overall_pred_days,
    active_ref_date: date,
) -> str:
    if tot_stock_pcs <= 0 and tot_stock_cost <= 0:
        runout_val = "No Stock"
        runout_pill = "No active stock"
    elif isinstance(overall_pred_days, (int, float)):
        d_int = int(overall_pred_days)
        runout_val = f"{d_int:,} Days"
        runout_pill = f"Till {(active_ref_date + pd.Timedelta(days=d_int)).strftime('%d-%b-%Y')}"
    else:
        runout_val = "No Sale"
        runout_pill = "No recent sales"
    cards = [
        ("Active Stock Pcs", f"{tot_stock_pcs:,}", f"${tot_stock_cost:,.2f}", "diamond", "cyan"),
        ("Avg. Stock Age (Days)", f"{int(round(avg_age)):,}", "Cost-Weighted Avg", "hourglass", "amber"),
        (f"Last {active_days_int}d Sale ($)", f"${win_sales_cost:,.2f}", f"${daily_sales_rate:,.2f}/day", "trending", "emerald"),
        ("Predicted Stock Run-Out", runout_val, runout_pill, "gauge", "violet"),
    ]
    cards_html = []
    for lbl, val, pill, ico_name, ico_tone in cards:
        cards_html.append(
            f'<div class="inv-kpi-card kpi-card-{ico_tone}">'
            f'<div class="inv-kpi-label kpi-hdr-{ico_tone}">{ui_icon_badge(ico_name, ico_tone, small=True)}<span>{html.escape(lbl)}</span></div>'
            '<div class="inv-kpi-body">'
            f'<div class="inv-kpi-value">{html.escape(val)}</div>'
            f'<div class="inv-kpi-pill">{html.escape(pill)}</div>'
            '</div>'
            '</div>'
        )
    return (
        '<div class="inv-kpi-panel">'
        f'<div class="inv-kpi-grid">{"".join(cards_html)}</div>'
        '</div>'
    )


def render_months_legend_html(unit: str = "Days") -> str:
    if unit == "Months":
        title = "MONTHS OF INVENTORY REMAINING AT CURRENT SELL RATE:"
        tiers = [
            ("sw-1-3", "1–3m", "(≤90d)"),
            ("sw-3-5", "3–5m", "(91–179d)"),
            ("sw-6-8", "6–8m", "(180–269d)"),
            ("sw-9-11", "9–11m", "(270–359d)"),
            ("sw-12p", "12m+", "(360d+)"),
        ]
    else:
        title = "DAYS OF INVENTORY REMAINING AT CURRENT SELL RATE:"
        tiers = [
            ("sw-1-3", "≤90d", "(1–3m)"),
            ("sw-3-5", "91–179d", "(3–5m)"),
            ("sw-6-8", "180–269d", "(6–8m)"),
            ("sw-9-11", "270–359d", "(9–11m)"),
            ("sw-12p", "360d+", "(12m+)"),
        ]

    items_html = "".join(
        f'<span class="inv-legend-item"><span class="inv-swatch {sw}"></span>{main_lbl} <small>{sub_lbl}</small></span>'
        for sw, main_lbl, sub_lbl in tiers
    )
    return (
        '<div class="inv-legend-bar">'
        f'<span class="inv-legend-title">{title}</span>'
        f'{items_html}'
        '<span class="inv-legend-item"><span class="inv-swatch sw-nosale"></span>No sales</span>'
        '</div>'
    )


def render_forecasting_matrix_html(matrix_rows: list, dash_colors: list, dash_clarities: list, unit: str = "Days") -> str:
    row_labels = dash_colors + ["Total"]
    runout_hdr = "Inventory<br>Months" if unit == "Months" else "Inventory<br>Days"

    def _fmt_int(v):
        if isinstance(v, (int, float, np.integer, np.floating)) and pd.notna(v):
            return f"{int(round(v)):,}"
        return "-"

    def _fmt_amt(v):
        if isinstance(v, (int, float, np.integer, np.floating)) and pd.notna(v):
            return f"${float(v):,.2f}"
        return "$0.00"

    def _days_cell(v):
        cls = get_inv_tier_class(v, unit)
        txt, tip = format_inv_runout(v, unit)
        tip_attr = f' title="{html.escape(tip)}"' if tip else ""
        return f'<td class="num grp-end {cls}"{tip_attr}>{html.escape(txt)}</td>'

    hdr_row1 = ['<th class="col-color-hdr" rowspan="2">Color</th>']
    for clar in dash_clarities:
        hdr_row1.append(f'<th class="clar-hdr grp-end" colspan="4">{html.escape(clar)}</th>')
    hdr_row1.append('<th class="clar-hdr tot-grp-hdr" colspan="3">Total</th>')

    hdr_row2 = []
    for _ in dash_clarities:
        hdr_row2.append('<th class="sub-hdr">Inventory<br>Pcs</th>')
        hdr_row2.append('<th class="sub-hdr">Inventory<br>Age</th>')
        hdr_row2.append('<th class="sub-hdr">Cost Amount $</th>')
        hdr_row2.append(f'<th class="sub-hdr grp-end">{runout_hdr}</th>')
    hdr_row2.append('<th class="sub-hdr tot-sub-hdr">Inventory<br>Pcs</th>')
    hdr_row2.append('<th class="sub-hdr tot-sub-hdr">Inventory<br>Age</th>')
    hdr_row2.append('<th class="sub-hdr tot-sub-hdr">Cost Amount $</th>')

    body_trs = []
    total_tr = ""
    for idx_r, (lbl, row) in enumerate(zip(row_labels, matrix_rows)):
        is_total = (idx_r == len(row_labels) - 1)
        cells = [
            '<td class="col-color-cell total-corner">Total</td>'
            if is_total else f'<td class="col-color-cell">{html.escape(lbl)}</td>'
        ]
        for c_i in range(len(dash_clarities)):
            base = c_i * 4
            pcs_v, age_v, cost_v, days_v = row[base], row[base + 1], row[base + 2], row[base + 3]
            cells.append(f'<td class="num">{_fmt_int(pcs_v)}</td>')
            cells.append(f'<td class="num age-cell">{_fmt_int(age_v)}</td>')
            cells.append(f'<td class="num">{_fmt_amt(cost_v)}</td>')
            cells.append('<td class="num grp-end"></td>' if is_total else _days_cell(days_v))

        t_pcs, t_age, t_cost = row[28], row[29], row[30]
        cells.append(f'<td class="num tot-col">{_fmt_int(t_pcs)}</td>')
        cells.append(f'<td class="num tot-col age-cell">{_fmt_int(t_age)}</td>')
        cells.append(f'<td class="num tot-col">{_fmt_amt(t_cost)}</td>')

        tr_html = f'<tr class="{"total-row" if is_total else "data-row"}">{"".join(cells)}</tr>'
        if is_total:
            total_tr = tr_html
        else:
            body_trs.append(tr_html)

    return (
        '<div class="inv-matrix-wrap">'
        '<table class="inv-matrix-tbl">'
        f'<thead><tr class="hdr-r1">{"".join(hdr_row1)}</tr><tr class="hdr-r2">{"".join(hdr_row2)}</tr></thead>'
        f'<tbody>{"".join(body_trs)}</tbody>'
        f'<tfoot>{total_tr}</tfoot>'
        '</table></div>'
    )


def render_compact_runout_matrix_html(
    compact_rows: list,
    dash_colors: list,
    dash_clarities: list,
    unit: str = "Days",
) -> str:
    """
    Compact Color x Clarity matrix showing ONLY Inventory Days or Months
    (1 column per Clarity + Total), driven by Pcs or Cost Amount toggle,
    with sticky-left bold Color, centered-bold Clarity headers, sticky-bottom bold Total,
    and 6-tier heatmap colors.
    """
    row_labels = dash_colors + ["Total"]

    def _cell_td(cell_tuple, is_tot_col: bool = False) -> str:
        val, extra_tip = cell_tuple
        cls = get_inv_tier_class(val, unit)
        txt, base_tip = format_inv_runout(val, unit)
        full_tip = f"{base_tip} | {extra_tip}" if (base_tip and extra_tip) else (base_tip or extra_tip)
        tip_attr = f' title="{html.escape(full_tip)}"' if full_tip else ""
        tot_cls = " tot-col" if is_tot_col else ""
        return f'<td class="ctr{tot_cls} {cls}"{tip_attr}>{html.escape(txt)}</td>'

    hdrs = ['<th class="col-color-hdr">Color</th>']
    for clar in dash_clarities:
        hdrs.append(f'<th class="clar-hdr">{html.escape(clar)}</th>')
    hdrs.append('<th class="clar-hdr tot-grp-hdr">Total</th>')

    body_trs = []
    total_tr = ""
    n_cols = len(dash_clarities) + 1

    for idx_r, (lbl, row) in enumerate(zip(row_labels, compact_rows)):
        is_total = (idx_r == len(row_labels) - 1)
        cells = [
            '<td class="col-color-cell total-corner">Total</td>'
            if is_total else f'<td class="col-color-cell">{html.escape(lbl)}</td>'
        ]
        for c_i in range(n_cols):
            cells.append(_cell_td(row[c_i], is_tot_col=(c_i == n_cols - 1)))

        tr_html = f'<tr class="{"total-row" if is_total else "data-row"}">{"".join(cells)}</tr>'
        if is_total:
            total_tr = tr_html
        else:
            body_trs.append(tr_html)

    return (
        '<div class="inv-matrix-wrap">'
        '<table class="inv-matrix-tbl">'
        f'<thead><tr class="hdr-r1">{"".join(hdrs)}</tr></thead>'
        f'<tbody>{"".join(body_trs)}</tbody>'
        f'<tfoot>{total_tr}</tfoot>'
        '</table></div>'
    )


def calc_runout_days(stock_val: float, sale_val: float, active_days: int):
    if stock_val <= 0:
        return "No Stock"
    if sale_val <= 0:
        return "No Sale"
    ratio = (float(stock_val) * float(active_days)) / float(sale_val)
    return int(math.ceil(round(ratio, 9)))


def assign_age_bucket_array(age_series: pd.Series) -> np.ndarray:
    a = pd.to_numeric(age_series, errors="coerce").fillna(0).to_numpy()
    return np.select(
        [a <= 30, a <= 90, a <= 180, a <= 365],
        AGE_BUCKETS[:4],
        default=AGE_BUCKETS[4],
    )


def compute_age_bucket_summary(st_df: pd.DataFrame, sl_df: pd.DataFrame, active_days_int: int) -> tuple[list, dict]:
    """
    Computes Inventory Age Bucket Analysis across:
    0-30 Days, 31-90 Days, 91-180 Days, 181-365 Days, 365+ Days + GRAND TOTAL.
    Includes Stock Pcs, Cts, Cost, Cost %, Cost-Weighted Avg Age, Avg $/Ct,
    plus Pcs-Wise & Cost-Wise Stock Run-Out (Days / Months).
    """
    st_map = {}
    tot_st_cost = 0.0
    if st_df is not None and not st_df.empty:
        tmp_st = st_df[["Age", "Pcs", "Cts", "Cost Amt$"]].copy()
        tmp_st["bucket"] = assign_age_bucket_array(tmp_st["Age"])
        tmp_st["prod"] = tmp_st["Age"] * tmp_st["Cost Amt$"]
        g_st = tmp_st.groupby("bucket", as_index=False).agg(
            pcs=("Pcs", "sum"),
            cts=("Cts", "sum"),
            cost=("Cost Amt$", "sum"),
            prod=("prod", "sum"),
        )
        tot_st_cost = float(g_st["cost"].sum())
        for r in g_st.itertuples(index=False):
            st_map[r.bucket] = (int(r.pcs), float(r.cts), float(r.cost), float(r.prod))

    sl_map = {}
    if sl_df is not None and not sl_df.empty:
        tmp_sl = sl_df[["Age", "Pcs", "Cost Amt$"]].copy()
        tmp_sl["bucket"] = assign_age_bucket_array(tmp_sl["Age"])
        g_sl = tmp_sl.groupby("bucket", as_index=False).agg(
            pcs=("Pcs", "sum"),
            cost=("Cost Amt$", "sum"),
        )
        for r in g_sl.itertuples(index=False):
            sl_map[r.bucket] = (int(r.pcs), float(r.cost))

    rows = []
    g_st_pcs, g_st_cts, g_st_cost, g_st_prod = 0, 0.0, 0.0, 0.0
    g_sl_pcs, g_sl_cost = 0, 0.0

    for b in AGE_BUCKETS:
        s_pcs, s_cts, s_cost, s_prod = st_map.get(b, (0, 0.0, 0.0, 0.0))
        sl_pcs, sl_cost = sl_map.get(b, (0, 0.0))

        g_st_pcs += s_pcs
        g_st_cts += s_cts
        g_st_cost += s_cost
        g_st_prod += s_prod
        g_sl_pcs += sl_pcs
        g_sl_cost += sl_cost

        cost_pct = (s_cost / tot_st_cost * 100.0) if tot_st_cost > 0 else 0.0
        w_age = int(round(s_prod / s_cost)) if s_cost > 0 else None
        avg_per_ct = (s_cost / s_cts) if s_cts > 0 else None
        pcs_days = calc_runout_days(s_pcs, sl_pcs, active_days_int)
        cost_days = calc_runout_days(s_cost, sl_cost, active_days_int)

        rows.append({
            "bucket": b,
            "st_pcs": s_pcs,
            "st_cts": s_cts,
            "st_cost": s_cost,
            "cost_pct": cost_pct,
            "avg_age": w_age,
            "avg_per_ct": avg_per_ct,
            "sl_pcs": sl_pcs,
            "sl_cost": sl_cost,
            "pcs_days": pcs_days,
            "cost_days": cost_days,
        })

    grand = {
        "bucket": "GRAND TOTAL",
        "st_pcs": g_st_pcs,
        "st_cts": g_st_cts,
        "st_cost": g_st_cost,
        "cost_pct": 100.0 if g_st_cost > 0 else 0.0,
        "avg_age": int(round(g_st_prod / g_st_cost)) if g_st_cost > 0 else None,
        "avg_per_ct": (g_st_cost / g_st_cts) if g_st_cts > 0 else None,
        "sl_pcs": g_sl_pcs,
        "sl_cost": g_sl_cost,
        "pcs_days": calc_runout_days(g_st_pcs, g_sl_pcs, active_days_int),
        "cost_days": calc_runout_days(g_st_cost, g_sl_cost, active_days_int),
    }
    return rows, grand


def render_age_bucket_banner_html(scope_label: str) -> str:
    clock_svg = (
        '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="12" cy="12" r="9"></circle>'
        '<polyline points="12 7 12 12 15.5 14"></polyline></svg>'
    )
    return (
        '<div class="age-bucket-inline rep-hdr-marker">'
        f'<span class="ico-badge ico-cyan">{clock_svg}</span>'
        '<span class="age-bucket-title">Inventory Age Bucket Analysis</span>'
        f'<span class="age-bucket-scope">({html.escape(scope_label)})</span>'
        '</div>'
    )


def render_age_bucket_table_html(
    bucket_rows: list,
    grand_row: dict,
    active_days_int: int,
    unit: str = "Days",
) -> str:
    unit_short = "Months" if unit == "Months" else "Days"

    def _runout_td(val, extra_tip: str) -> str:
        cls = get_inv_tier_class(val, unit)
        txt, base_tip = format_inv_runout(val, unit)
        full_tip = f"{base_tip} | {extra_tip}" if (base_tip and extra_tip) else (base_tip or extra_tip)
        tip_attr = f' title="{html.escape(full_tip)}"' if full_tip else ""
        return f'<td class="ctr {cls}"{tip_attr}>{html.escape(txt)}</td>'

    def _build_tr(r: dict, is_total: bool = False) -> str:
        lbl_html = (
            html.escape(r["bucket"])
            if is_total
            else f'<span class="ab-grip">⋮⋮</span>{html.escape(r["bucket"])}'
        )
        pcs_tip = f"Stock: {r['st_pcs']:,} pcs | {active_days_int}d Sale: {r['sl_pcs']:,} pcs"
        cost_tip = f"Stock: ${r['st_cost']:,.2f} | {active_days_int}d Sale: ${r['sl_cost']:,.2f}"
        tr_cls = ' class="ab-total"' if is_total else ""
        return (
            f"<tr{tr_cls}>"
            f'<td class="ab-lbl">{lbl_html}</td>'
            f'<td class="num">{r["st_pcs"]:,}</td>'
            f'<td class="num">{r["st_cts"]:,.2f}</td>'
            f'<td class="num">${r["st_cost"]:,.2f}</td>'
            f'{_runout_td(r["pcs_days"], pcs_tip)}'
            f'{_runout_td(r["cost_days"], cost_tip)}'
            "</tr>"
        )

    hdrs = [
        "Age Bucket",
        "Stock Pcs",
        "Stock Cts",
        "Stock Cost $",
        f"Pcs Wise ({unit_short})",
        f"Cost Wise ({unit_short})",
    ]
    thead_html = "".join(f"<th>{html.escape(h)}</th>" for h in hdrs)
    tbody_html = "".join(_build_tr(r, is_total=False) for r in bucket_rows)
    tfoot_html = _build_tr(grand_row, is_total=True)

    return (
        '<div class="age-bucket-wrap">'
        '<table class="age-bucket-tbl">'
        f"<thead><tr>{thead_html}</tr></thead>"
        f"<tbody>{tbody_html}</tbody>"
        f"<tfoot>{tfoot_html}</tfoot>"
        "</table></div>"
    )


def render_group_table_html(grp_rows: list, group_clarities: list, unit: str = "Days") -> str:
    hdrs = ['<th class="col-color-hdr">Color Group</th>'] + [
        f'<th class="clar-hdr">{html.escape(c)}</th>' for c in group_clarities
    ]
    trs = []
    for r in grp_rows:
        tds = [f'<td class="col-color-cell">{html.escape(str(r["Color Group"]))}</td>']
        for c in group_clarities:
            v = r.get(c, "")
            if v == "" or pd.isna(v):
                tds.append('<td class="ctr inv-nostock">-</td>')
            else:
                cls = get_inv_tier_class(v, unit)
                txt, tip = format_inv_runout(v, unit)
                tip_attr = f' title="{html.escape(tip)}"' if tip else ""
                tds.append(f'<td class="ctr {cls}"{tip_attr}>{html.escape(txt)}</td>')
        trs.append(f'<tr class="data-row">{"".join(tds)}</tr>')
    return (
        '<div class="inv-sub-wrap">'
        '<table class="inv-matrix-tbl">'
        f'<thead><tr class="hdr-r1">{"".join(hdrs)}</tr></thead>'
        f'<tbody>{"".join(trs)}</tbody>'
        '</table></div>'
    )


def render_shape_table_html(shp_rows: list, sale_col_name: str, active_days_int: int, unit: str = "Days") -> str:
    runout_col = "Inventory Months" if unit == "Months" else "Inventory Days"
    hdrs = [
        '<th class="col-color-hdr">Shape</th>',
        '<th class="sub-hdr-single">Stock Pcs</th>',
        '<th class="sub-hdr-single">Stock Cost ($)</th>',
        f'<th class="sub-hdr-single">{html.escape(sale_col_name)}</th>',
        '<th class="sub-hdr-single">Daily Sale ($/d)</th>',
        f'<th class="sub-hdr-single">{runout_col}</th>',
    ]
    trs = []
    tot_pcs, tot_cost, tot_sale = 0, 0.0, 0.0
    for r in shp_rows:
        tot_pcs += int(r["Stock Pcs"])
        tot_cost += float(r["Stock Cost ($)"])
        tot_sale += float(r[sale_col_name])
        d_val = r["Inventory Days"]
        d_cls = get_inv_tier_class(d_val, unit)
        d_txt, d_tip = format_inv_runout(d_val, unit)
        tip_attr = f' title="{html.escape(d_tip)}"' if d_tip else ""
        tds = [
            f'<td class="col-color-cell">{html.escape(str(r["Shape"]))}</td>',
            f'<td class="num">{int(r["Stock Pcs"]):,}</td>',
            f'<td class="num">${float(r["Stock Cost ($)"]):,.2f}</td>',
            f'<td class="num">${float(r[sale_col_name]):,.2f}</td>',
            f'<td class="num">${float(r["Daily Sale ($/d)"]):,.2f}</td>',
            f'<td class="num {d_cls}"{tip_attr}>{html.escape(d_txt)}</td>',
        ]
        trs.append(f'<tr class="data-row">{"".join(tds)}</tr>')

    tot_daily = tot_sale / float(active_days_int) if active_days_int > 0 else 0.0
    tot_days_val = int(-(-tot_cost // tot_daily)) if tot_daily > 0 else "No Sale"
    tot_d_cls = get_inv_tier_class(tot_days_val, unit)
    tot_d_txt, tot_d_tip = format_inv_runout(tot_days_val, unit)
    tot_tip_attr = f' title="{html.escape(tot_d_tip)}"' if tot_d_tip else ""

    tfoot_tr = (
        '<tr class="total-row">'
        '<td class="col-color-cell total-corner">Total</td>'
        f'<td class="num">{tot_pcs:,}</td>'
        f'<td class="num">${tot_cost:,.2f}</td>'
        f'<td class="num">${tot_sale:,.2f}</td>'
        f'<td class="num">${tot_daily:,.2f}</td>'
        f'<td class="num {tot_d_cls}"{tot_tip_attr}>{html.escape(tot_d_txt)}</td>'
        '</tr>'
    )
    return (
        '<div class="inv-sub-wrap" style="max-height: 360px;">'
        '<table class="inv-matrix-tbl">'
        f'<thead><tr class="hdr-r1">{"".join(hdrs)}</tr></thead>'
        f'<tbody>{"".join(trs)}</tbody>'
        f'<tfoot>{tfoot_tr}</tfoot>'
        '</table></div>'
    )


# ---------------------------------------------------------
# ULTRA-FAST EXCEL WORKBOOK GENERATOR (~1.5s FOR 220K ROWS)
# ---------------------------------------------------------
def inject_vlookup_formulas_into_sheet_xml(sheet_xml_bytes: bytes, last_row: int, style_idx: int) -> bytes:
    if last_row < 2:
        return sheet_xml_bytes
    xml_str = sheet_xml_bytes.decode("utf-8")
    row_pattern = re.compile(r'<row r="(\d+)"([^>]*)>(.*?)</row>', flags=re.DOTALL)

    def _add_formula_cells(match):
        r_num = int(match.group(1))
        if r_num < 2 or r_num > last_row:
            return match.group(0)
        attrs = match.group(2)
        body = match.group(3)
        f_cells = (
            f'<c r="K{r_num}" s="{style_idx}"><f>VLOOKUP(E{r_num},List!$A$1:$C$31,2,1)</f></c>'
            f'<c r="L{r_num}" s="{style_idx}"><f>VLOOKUP(E{r_num},List!$A$1:$C$31,3,1)</f></c>'
            f'<c r="M{r_num}" s="{style_idx}"><f>IFERROR(VLOOKUP(F{r_num},List!$G$2:$H$25,2,0),"Fancy Color")</f></c>'
            f'<c r="N{r_num}" s="{style_idx}"><f>VLOOKUP(G{r_num},List!$J$1:$K$10,2,0)</f></c>'
        )
        return f'<row r="{r_num}"{attrs}>{body}{f_cells}</row>'

    updated_xml = row_pattern.sub(_add_formula_cells, xml_str)
    return updated_xml.encode("utf-8")


def build_forecasting_workbook(
    sales_df: pd.DataFrame,
    stock_df: pd.DataFrame,
    default_shape: str = "RBC",
    default_size: str = "1.00 UP",
    last_days: int = 365,
    ref_date: date = None,
    use_live_today: bool = False,
) -> bytes:
    raw_output = io.BytesIO()
    wb = xlsxwriter.Workbook(raw_output, {"in_memory": True})

    ws_sales = wb.add_worksheet("sales ")
    ws_list = wb.add_worksheet("List")
    ws_stock = wb.add_worksheet("Stock")
    ws_dash = wb.add_worksheet("Avg. Inventory Days")

    ws_list.hide()
    ws_dash.set_tab_color("#C00000")
    ws_dash.hide_gridlines(2)
    ws_dash.freeze_panes("C1")
    ws_dash.activate()

    date_fmt = wb.add_format({"num_format": "mm/dd/yyyy", "font_name": "Calibri", "font_size": 11})
    int_fmt = wb.add_format({"num_format": "#,##0", "font_name": "Calibri", "font_size": 11})
    dec_fmt = wb.add_format({"num_format": "0.00", "font_name": "Calibri", "font_size": 11})
    amt_fmt = wb.add_format({"num_format": "$#,##0.00", "font_name": "Calibri", "font_size": 11})
    txt_fmt = wb.add_format({"font_name": "Calibri", "font_size": 11})

    list_row_odd = wb.add_format({"font_name": "Calibri", "font_size": 11, "bg_color": "#FFFFFF", "border": 1})
    list_cts_odd = wb.add_format({"font_name": "Calibri", "font_size": 11, "num_format": "0.00", "bg_color": "#FFFFFF", "border": 1})

    ws_list.set_column("A:A", 7.5)
    ws_list.set_column("B:C", 13.5)
    ws_list.set_column("E:E", 12.0)
    ws_list.set_column("G:H", 13.5)
    ws_list.set_column("J:K", 10.0)

    ws_list.write("E1", "Shape", wb.add_format({"bold": True, "align": "center"}))
    ws_list.write("E2", "Select All")
    for i, shp in enumerate(SHAPE_LIST, start=3):
        ws_list.write(f"E{i}", shp)

    ws_list.write("M1", "Size Dropdown", wb.add_format({"bold": True, "align": "center"}))
    ws_list.write("M2", "Select All")
    for i, s_item in enumerate(SIZE_TABLE_DATA, start=3):
        ws_list.write(f"M{i}", s_item[1])

    for i, (col_code, col_grp) in enumerate(COLOR_MAP_DATA, start=2):
        ws_list.write(f"G{i}", col_code)
        ws_list.write(f"H{i}", col_grp)

    for i, (cl_code, cl_grp) in enumerate(CLARITY_MAP_DATA, start=1):
        ws_list.write(f"J{i}", cl_code)
        ws_list.write(f"K{i}", cl_grp)

    table2_rows = [[c, s1, s2] for c, s1, s2 in SIZE_TABLE_DATA]
    ws_list.add_table("A1:C31", {
        "name": "Table2",
        "style": "Table Style Medium 2",
        "data": table2_rows,
        "columns": [
            {"header": "Cts", "format": list_cts_odd},
            {"header": "Size Group", "format": list_row_odd},
            {"header": "Size Group2", "format": list_row_odd},
        ],
    })

    def write_transaction_sheet_fast(ws, df: pd.DataFrame, table_name: str, is_sales: bool) -> int:
        widths = [11.5, 9.0, 16.5, 11.0, 11.5, 9.5, 10.0, 17.5, 22.5, 11.0, 10.5, 13.5, 14.5, 15.0]
        for idx, w in enumerate(widths):
            ws.set_column(idx, idx, w)

        headers = [
            "Date",
            "Age",
            "Stone No",
            "Shape",
            "Sales.Cts" if is_sales else "Stock.Cts",
            "Color",
            "Clarity",
            "Sale.Cost Amt$" if is_sales else "Stock.Cost Amt$",
            "Handler",
            "Sale.Pcs" if is_sales else "Stock.Pcs",
            "Size",
            "Size Group",
            "Color Group",
            "Clarity Croup" if is_sales else "Clarity Group",
        ]

        if df.empty:
            last_row = 2
            ws.add_table("A1:N2", {
                "name": table_name,
                "style": "Table Style Medium 2",
                "columns": [{"header": h} for h in headers],
            })
            return last_row

        last_row = len(df) + 1
        ws.add_table(f"A1:N{last_row}", {
            "name": table_name,
            "style": "Table Style Medium 2",
            "columns": [{"header": h} for h in headers],
        })

        dates_list = [
            datetime(d.year, d.month, d.day) if pd.notna(d) and isinstance(d, (datetime, date, pd.Timestamp)) else None
            for d in df["Date"].tolist()
        ]
        ws.write_column(1, 0, dates_list, date_fmt)
        ws.write_column(1, 1, df["Age"].astype(int).tolist(), int_fmt)
        ws.write_column(1, 2, df["Stone No"].astype(str).tolist(), txt_fmt)
        ws.write_column(1, 3, df["Shape"].astype(str).tolist(), txt_fmt)
        ws.write_column(1, 4, df["Cts"].astype(float).tolist(), dec_fmt)
        ws.write_column(1, 5, df["Color"].astype(str).tolist(), txt_fmt)
        ws.write_column(1, 6, df["Clarity"].astype(str).tolist(), txt_fmt)
        ws.write_column(1, 7, df["Cost Amt$"].astype(float).tolist(), amt_fmt)
        ws.write_column(1, 8, df["Handler"].astype(str).tolist(), txt_fmt)
        ws.write_column(1, 9, df["Pcs"].astype(int).tolist(), int_fmt)
        return last_row

    sales_last_row = write_transaction_sheet_fast(ws_sales, sales_df, "Table1", is_sales=True)
    stock_last_row = write_transaction_sheet_fast(ws_stock, stock_df, "Table3", is_sales=False)

    # Dashboard Sheet
    ws_dash.set_column("A:A", 1.8)
    ws_dash.set_column("B:B", 13.0)
    for idx in range(2, 30):
        mod = (idx - 2) % 4
        if mod == 0:
            ws_dash.set_column(idx, idx, 11.5)
        elif mod == 1:
            ws_dash.set_column(idx, idx, 11.0)
        elif mod == 2:
            ws_dash.set_column(idx, idx, 15.5)
        else:
            ws_dash.set_column(idx, idx, 11.2)
    ws_dash.set_column("AE:AE", 11.0)
    ws_dash.set_column("AF:AF", 11.0)
    ws_dash.set_column("AG:AG", 18.0)

    ws_dash.set_row(0, 9)
    ws_dash.set_row(1, 8.25)
    ws_dash.set_row(2, 16)
    ws_dash.set_row(3, 28)
    ws_dash.set_row(4, 8)
    ws_dash.set_row(5, 8)
    ws_dash.set_row(6, 31)
    ws_dash.set_row(7, 22)
    ws_dash.set_row(8, 32)
    for r in range(9, 22):
        ws_dash.set_row(r, 20)
    ws_dash.set_row(22, 25)
    ws_dash.set_row(23, 12)
    ws_dash.set_row(24, 28)
    ws_dash.set_row(25, 19)
    for r in range(26, 31):
        ws_dash.set_row(r, 19)

    fmt_ctrl_lbl = wb.add_format({
        "font_name": "Century Gothic", "font_size": 12, "bold": True,
        "bg_color": "#FFFF00", "font_color": "#000000",
        "align": "center", "valign": "vcenter", "border": 1
    })
    fmt_ctrl_val = wb.add_format({
        "font_name": "Century Gothic", "font_size": 18, "bold": True,
        "bg_color": "#595959", "font_color": "#FFFFFF",
        "align": "center", "valign": "vcenter", "border": 1
    })
    fmt_cutoff_date = wb.add_format({
        "font_name": "Century Gothic", "font_size": 11, "bold": False,
        "font_color": "#FFFFFF", "num_format": "mm/dd/yyyy",
        "align": "center", "valign": "vcenter"
    })
    fmt_banner = wb.add_format({
        "font_name": "Century Gothic", "font_size": 18, "bold": True,
        "bg_color": "#595959", "font_color": "#FFFFFF",
        "align": "center", "valign": "vcenter", "border": 2
    })
    fmt_color_hdr = wb.add_format({
        "font_name": "Century Gothic", "font_size": 10, "bold": True,
        "bg_color": "#595959", "font_color": "#FFFFFF",
        "align": "center", "valign": "vcenter", "text_wrap": True,
        "left": 2, "right": 2, "top": 2, "bottom": 2
    })
    fmt_clar_hdr = wb.add_format({
        "font_name": "Century Gothic", "font_size": 11, "bold": True,
        "bg_color": "#FFFF00", "font_color": "#000000",
        "align": "center", "valign": "vcenter",
        "left": 2, "right": 2, "top": 2, "bottom": 1
    })
    fmt_subhdr_left = wb.add_format({
        "font_name": "Century Gothic", "font_size": 10, "bold": True,
        "bg_color": "#595959", "font_color": "#FFFFFF",
        "align": "center", "valign": "vcenter", "text_wrap": True,
        "left": 2, "right": 1, "top": 1, "bottom": 2
    })
    fmt_subhdr_mid = wb.add_format({
        "font_name": "Century Gothic", "font_size": 10, "bold": True,
        "bg_color": "#595959", "font_color": "#FFFFFF",
        "align": "center", "valign": "vcenter", "text_wrap": True,
        "left": 1, "right": 1, "top": 1, "bottom": 2
    })
    fmt_subhdr_right = wb.add_format({
        "font_name": "Century Gothic", "font_size": 10, "bold": True,
        "bg_color": "#595959", "font_color": "#FFFFFF",
        "align": "center", "valign": "vcenter", "text_wrap": True,
        "left": 1, "right": 2, "top": 1, "bottom": 2
    })
    fmt_row_color = wb.add_format({
        "font_name": "Century Gothic", "font_size": 11, "bold": True,
        "bg_color": "#FFFF00", "font_color": "#000000",
        "align": "center", "valign": "vcenter", "text_wrap": True,
        "left": 2, "right": 2, "top": 1, "bottom": 1
    })

    fmt_data_pcs = wb.add_format({
        "font_name": "Century Gothic", "font_size": 11, "num_format": "#,##0",
        "bg_color": "#FDE9D9", "align": "right", "valign": "vcenter",
        "left": 2, "right": 1, "top": 1, "bottom": 1
    })
    fmt_data_age = wb.add_format({
        "font_name": "Century Gothic", "font_size": 11, "num_format": "#,##0",
        "bg_color": "#FDE9D9", "align": "right", "valign": "vcenter",
        "left": 1, "right": 1, "top": 1, "bottom": 1
    })
    fmt_data_cost = wb.add_format({
        "font_name": "Century Gothic", "font_size": 11, "num_format": "$#,##0.00",
        "bg_color": "#FDE9D9", "align": "right", "valign": "vcenter",
        "left": 1, "right": 1, "top": 1, "bottom": 1
    })
    fmt_data_days = wb.add_format({
        "font_name": "Century Gothic", "font_size": 11,
        "bg_color": "#FDE9D9", "align": "right", "valign": "vcenter",
        "left": 1, "right": 2, "top": 1, "bottom": 1
    })

    fmt_rtot_pcs = wb.add_format({
        "font_name": "Century Gothic", "font_size": 11, "bold": True, "num_format": "#,##0",
        "bg_color": "#E4DFEC", "align": "right", "valign": "vcenter",
        "left": 2, "right": 1, "top": 1, "bottom": 1
    })
    fmt_rtot_age = wb.add_format({
        "font_name": "Century Gothic", "font_size": 11, "bold": True, "num_format": "#,##0",
        "bg_color": "#E4DFEC", "align": "right", "valign": "vcenter",
        "left": 1, "right": 1, "top": 1, "bottom": 1
    })
    fmt_rtot_cost = wb.add_format({
        "font_name": "Century Gothic", "font_size": 11, "bold": True, "num_format": "$#,##0.00",
        "bg_color": "#E4DFEC", "align": "right", "valign": "vcenter",
        "left": 1, "right": 2, "top": 1, "bottom": 1
    })

    fmt_btot_lbl = wb.add_format({
        "font_name": "Century Gothic", "font_size": 14, "bold": True,
        "bg_color": "#FFFF00", "align": "center", "valign": "vcenter",
        "left": 2, "right": 2, "top": 2, "bottom": 2
    })
    fmt_btot_pcs = wb.add_format({
        "font_name": "Century Gothic", "font_size": 14, "bold": True, "num_format": "#,##0",
        "bg_color": "#FFFF00", "align": "center", "valign": "vcenter",
        "left": 2, "right": 1, "top": 2, "bottom": 2
    })
    fmt_btot_age = wb.add_format({
        "font_name": "Century Gothic", "font_size": 14, "bold": True, "num_format": "#,##0",
        "bg_color": "#FFFF00", "align": "center", "valign": "vcenter",
        "left": 1, "right": 1, "top": 2, "bottom": 2
    })
    fmt_btot_cost = wb.add_format({
        "font_name": "Century Gothic", "font_size": 14, "bold": True, "num_format": "$#,##0.00",
        "bg_color": "#FFFF00", "align": "center", "valign": "vcenter",
        "left": 1, "right": 1, "top": 2, "bottom": 2
    })
    fmt_btot_blank = wb.add_format({
        "font_name": "Century Gothic", "font_size": 14, "bold": True,
        "bg_color": "#FFFF00", "align": "center", "valign": "vcenter",
        "left": 1, "right": 2, "top": 2, "bottom": 2
    })

    ws_dash.write("G4", "Shape", fmt_ctrl_lbl)
    ws_dash.merge_range("H4:I4", default_shape, fmt_ctrl_val)
    ws_dash.data_validation("H4:I4", {"validate": "list", "source": f"=List!$E$2:$E${len(SHAPE_LIST) + 2}"})

    ws_dash.write("K4", "Size", fmt_ctrl_lbl)
    ws_dash.merge_range("L4:M4", default_size, fmt_ctrl_val)
    ws_dash.data_validation("L4:M4", {"validate": "list", "source": f"=List!$M$2:$M${len(SIZE_TABLE_DATA) + 2}"})

    ws_dash.write("O4", "Last", fmt_ctrl_lbl)
    ws_dash.write_number("P4", int(last_days), fmt_ctrl_val)
    ws_dash.data_validation("P4", {
        "validate": "list",
        "source": ["15", "30", "45", "60", "90", "120", "180", "365"],
        "error_type": "information",
        "error_title": "Custom Sale Days",
        "error_message": "Any custom positive integer number of days is accepted.",
    })
    ws_dash.write("Q4", "Days Sale", fmt_ctrl_lbl)

    if use_live_today or ref_date is None:
        ws_dash.write_formula("R4", "=TODAY()-P4", fmt_cutoff_date)
    else:
        ws_dash.write_formula("R4", f"=DATE({ref_date.year},{ref_date.month},{ref_date.day})-P4", fmt_cutoff_date)

    ws_dash.merge_range("C7:AG7", '="Inventory Forecasting (based on last "&P4&" days Sales)"', fmt_banner)

    ws_dash.merge_range("B8:B9", "Color", fmt_color_hdr)
    for idx, clar in enumerate(DASH_CLARITIES):
        start_c = 2 + idx * 4
        end_c = start_c + 3
        ws_dash.merge_range(7, start_c, 7, end_c, clar, fmt_clar_hdr)
        ws_dash.write(8, start_c, "Inventory\nPcs", fmt_subhdr_left)
        ws_dash.write(8, start_c + 1, "Inventory Age (Avg.)", fmt_subhdr_mid)
        ws_dash.write(8, start_c + 2, "Cost Amount $", fmt_subhdr_mid)
        ws_dash.write(8, start_c + 3, " Inventry Days", fmt_subhdr_right)

    ws_dash.merge_range("AE8:AG8", "Total", fmt_clar_hdr)
    ws_dash.write("AE9", "Inventory\nPcs", fmt_subhdr_left)
    ws_dash.write("AF9", "Inventory Age", fmt_subhdr_mid)
    ws_dash.write("AG9", "Cost Amount $", fmt_subhdr_right)

    for r_i, color_val in enumerate(DASH_COLORS):
        excel_r = 10 + r_i
        py_r = excel_r - 1
        ws_dash.write(py_r, 1, color_val, fmt_row_color)

        pcs_refs, age_refs, cost_refs = [], [], []
        for idx in range(len(DASH_CLARITIES)):
            start_c = 2 + idx * 4
            c_pcs = xlsxwriter.utility.xl_col_to_name(start_c)
            c_age = xlsxwriter.utility.xl_col_to_name(start_c + 1)
            c_cost = xlsxwriter.utility.xl_col_to_name(start_c + 2)

            pcs_refs.append(f"{c_pcs}{excel_r}")
            age_refs.append(f"{c_age}{excel_r}")
            cost_refs.append(f"{c_cost}{excel_r}")

            shp_crit = 'IF($H$4="Select All","*",$H$4)'
            siz_crit = 'IF($L$4="Select All","*",$L$4)'
            f_pcs = f"=SUMIFS(Table3[Stock.Pcs],Table3[Shape],{shp_crit},Table3[Size],{siz_crit},Table3[Color],$B{excel_r},Table3[Clarity],{c_pcs}$8)"
            f_age = f'=IFERROR(ROUNDUP(AVERAGEIFS(Table3[Age],Table3[Shape],{shp_crit},Table3[Size],{siz_crit},Table3[Color],$B{excel_r},Table3[Clarity],{c_pcs}$8),0),"")'
            f_cost = f'=IFERROR(SUMIFS(Table3[Stock.Cost Amt$],Table3[Shape],{shp_crit},Table3[Size],{siz_crit},Table3[Color],$B{excel_r},Table3[Clarity],{c_pcs}$8),"")'
            f_days = (
                f'=IFERROR(IF(OR({c_cost}{excel_r}=0,{c_cost}{excel_r}=""),"No Stock",'
                f'ROUNDUP({c_cost}{excel_r}/(SUMIFS(Table1[Sale.Cost Amt$],Table1[Shape],{shp_crit},Table1[Size],{siz_crit},'
                f'Table1[Color],$B{excel_r},Table1[Clarity],{c_pcs}$8,Table1[Date],">"&$R$4)/$P$4),0)),"No Sale")'
            )

            ws_dash.write_formula(py_r, start_c, f_pcs, fmt_data_pcs)
            ws_dash.write_formula(py_r, start_c + 1, f_age, fmt_data_age)
            ws_dash.write_formula(py_r, start_c + 2, f_cost, fmt_data_cost)
            ws_dash.write_formula(py_r, start_c + 3, f_days, fmt_data_days)

        ws_dash.write_formula(py_r, 30, f"=SUM({','.join(pcs_refs)})", fmt_rtot_pcs)
        ws_dash.write_formula(py_r, 31, f'=IFERROR(AVERAGE({",".join(age_refs)}),"")', fmt_rtot_age)
        ws_dash.write_formula(py_r, 32, f"=SUM({','.join(cost_refs)})", fmt_rtot_cost)

    ws_dash.write(22, 1, "Total", fmt_btot_lbl)
    for idx in range(len(DASH_CLARITIES)):
        start_c = 2 + idx * 4
        c_pcs = xlsxwriter.utility.xl_col_to_name(start_c)
        c_age = xlsxwriter.utility.xl_col_to_name(start_c + 1)
        c_cost = xlsxwriter.utility.xl_col_to_name(start_c + 2)
        ws_dash.write_formula(22, start_c, f"=SUM({c_pcs}10:{c_pcs}22)", fmt_btot_pcs)
        ws_dash.write_formula(22, start_c + 1, f'=IFERROR(AVERAGE({c_age}10:{c_age}22),"")', fmt_btot_age)
        ws_dash.write_formula(22, start_c + 2, f"=SUM({c_cost}10:{c_cost}22)", fmt_btot_cost)
        ws_dash.write_blank(22, start_c + 3, None, fmt_btot_blank)

    ws_dash.write_formula(22, 30, "=SUM(AE10:AE22)", fmt_btot_pcs)
    ws_dash.write_formula(22, 31, '=IFERROR(AVERAGE(AF10:AF22),"")', fmt_btot_age)
    ws_dash.write_formula(22, 32, "=SUM(AG10:AG22)", fmt_btot_cost)

    # Matching 6-tier conditional formatting in Excel
    cf_1_3 = wb.add_format({"bold": True, "font_color": "#008000", "bg_color": "#D9F7E4"})
    cf_3_5 = wb.add_format({"bold": True, "font_color": "#9C6500", "bg_color": "#FFF2CC"})
    cf_6_8 = wb.add_format({"bold": True, "font_color": "#B45309", "bg_color": "#FDE6C4"})
    cf_9_11 = wb.add_format({"bold": True, "font_color": "#C2410C", "bg_color": "#FBD3B6"})
    cf_12p = wb.add_format({"bold": True, "font_color": "#C00000", "bg_color": "#FADBD8"})
    cf_nostock = wb.add_format({"bold": True, "font_color": "#806000"})
    cf_nosale = wb.add_format({"bold": True, "font_color": "#475569", "bg_color": "#E2E8F0"})

    for idx in range(len(DASH_CLARITIES)):
        c_days = xlsxwriter.utility.xl_col_to_name(2 + idx * 4 + 3)
        rng = f"{c_days}10:{c_days}22"
        ws_dash.conditional_format(rng, {"type": "formula", "criteria": f'={c_days}10="No Stock"', "format": cf_nostock, "stop_if_true": True})
        ws_dash.conditional_format(rng, {"type": "formula", "criteria": f'={c_days}10="No Sale"', "format": cf_nosale, "stop_if_true": True})
        ws_dash.conditional_format(rng, {"type": "cell", "criteria": "<=", "value": 90, "format": cf_1_3, "stop_if_true": True})
        ws_dash.conditional_format(rng, {"type": "cell", "criteria": "between", "minimum": 91, "maximum": 179, "format": cf_3_5, "stop_if_true": True})
        ws_dash.conditional_format(rng, {"type": "cell", "criteria": "between", "minimum": 180, "maximum": 269, "format": cf_6_8, "stop_if_true": True})
        ws_dash.conditional_format(rng, {"type": "cell", "criteria": "between", "minimum": 270, "maximum": 359, "format": cf_9_11, "stop_if_true": True})
        ws_dash.conditional_format(rng, {"type": "cell", "criteria": ">=", "value": 360, "format": cf_12p, "stop_if_true": True})

    fmt_grp_size = wb.add_format({
        "font_name": "Century Gothic", "font_size": 11, "bold": True,
        "bg_color": "#FFFF00", "align": "center", "valign": "vcenter",
        "left": 2, "right": 1, "top": 2, "bottom": 1
    })
    fmt_grp_title = wb.add_format({
        "font_name": "Century Gothic", "font_size": 14, "bold": True,
        "bg_color": "#FFFF00", "align": "center", "valign": "vcenter",
        "left": 1, "right": 2, "top": 2, "bottom": 1
    })
    fmt_grp_chdr = wb.add_format({
        "font_name": "Century Gothic", "font_size": 11, "bold": True,
        "bg_color": "#D9D9D9", "align": "center", "valign": "vcenter",
        "border": 1
    })
    fmt_grp_rhdr = wb.add_format({
        "font_name": "Century Gothic", "font_size": 10, "bold": True,
        "bg_color": "#D9D9D9", "align": "center", "valign": "vcenter",
        "left": 2, "right": 1, "top": 1, "bottom": 1
    })
    fmt_grp_cell = wb.add_format({
        "font_name": "Century Gothic", "font_size": 11, "bold": False,
        "bg_color": "#FDE9D9", "align": "center", "valign": "vcenter",
        "border": 1
    })

    ws_dash.merge_range("C25:C26", '=IF($L$4="Select All","All Sizes",VLOOKUP($L$4,List!$B:$C,2,0))', fmt_grp_size)
    ws_dash.merge_range("D25:G25", "Inventory Days", fmt_grp_title)
    for idx, g_clar in enumerate(GROUP_CLARITIES):
        ws_dash.write(25, 3 + idx, g_clar, fmt_grp_chdr)

    shp_crit_g = 'IF($H$4="Select All","*",$H$4)'
    sgrp_crit_g = 'IF($C$25="All Sizes","*",$C$25)'
    for r_i, g_col in enumerate(GROUP_COLORS):
        excel_r = 27 + r_i
        py_r = excel_r - 1
        ws_dash.write(py_r, 2, g_col, fmt_grp_rhdr)
        for c_i in range(len(GROUP_CLARITIES)):
            col_let = xlsxwriter.utility.xl_col_to_name(3 + c_i)
            f_grp = (
                f'=IFERROR(ROUNDUP(SUMIFS(Stock!$H:$H,Stock!$D:$D,{shp_crit_g},Stock!$L:$L,{sgrp_crit_g},'
                f'Stock!$M:$M,$C{excel_r},Stock!$N:$N,{col_let}$26)/'
                f'(SUMIFS(Table1[Sale.Cost Amt$],Table1[Shape],{shp_crit_g},Table1[Size Group],{sgrp_crit_g},'
                f'Table1[Color Group],$C{excel_r},Table1[Clarity Croup],{col_let}$26,'
                f'Table1[Date],">"&$R$4)/$P$4),0),"")'
            )
            ws_dash.write_formula(py_r, 3 + c_i, f_grp, fmt_grp_cell)

    ws_dash.conditional_format("D27:G31", {"type": "cell", "criteria": "<=", "value": 90, "format": cf_1_3, "stop_if_true": True})
    ws_dash.conditional_format("D27:G31", {"type": "cell", "criteria": "between", "minimum": 91, "maximum": 179, "format": cf_3_5, "stop_if_true": True})
    ws_dash.conditional_format("D27:G31", {"type": "cell", "criteria": "between", "minimum": 180, "maximum": 269, "format": cf_6_8, "stop_if_true": True})
    ws_dash.conditional_format("D27:G31", {"type": "cell", "criteria": "between", "minimum": 270, "maximum": 359, "format": cf_9_11, "stop_if_true": True})
    ws_dash.conditional_format("D27:G31", {"type": "cell", "criteria": ">=", "value": 360, "format": cf_12p, "stop_if_true": True})

    txt_xf = txt_fmt.xf_index
    wb.close()

    final_output = io.BytesIO()
    with zipfile.ZipFile(raw_output, "r") as zin, zipfile.ZipFile(final_output, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "xl/worksheets/sheet1.xml":
                data = inject_vlookup_formulas_into_sheet_xml(data, sales_last_row, txt_xf)
            elif item.filename == "xl/worksheets/sheet3.xml":
                data = inject_vlookup_formulas_into_sheet_xml(data, stock_last_row, txt_xf)
            zout.writestr(item, data)

    return final_output.getvalue()


# ---------------------------------------------------------
# SESSION STATE INIT & AUTO-LOAD FROM GITHUB DB
# ---------------------------------------------------------
gh_cfg = get_github_config()

if "last_days_input" not in st.session_state:
    st.session_state["last_days_input"] = 365

if "is_admin" not in st.session_state:
    st.session_state["is_admin"] = False

if "db_loaded" not in st.session_state:
    st.session_state["db_loaded"] = False
    st.session_state["sales_df"] = add_mapped_columns_fast(pd.DataFrame(columns=RAW_COLS))
    st.session_state["stock_df"] = add_mapped_columns_fast(pd.DataFrame(columns=RAW_COLS))
    st.session_state["upload_logs"] = []
    st.session_state["last_sync_ist"] = "Not synced yet"
    st.session_state["ready_excel_bytes"] = None
    st.session_state["ready_excel_key"] = None
    st.session_state["ready_zip_bytes"] = None

if gh_cfg["enabled"] and not st.session_state["db_loaded"]:
    with st.spinner(f"Loading persistent data from {gh_cfg['repo']}..."):
        s_df, st_df, u_logs = load_all_from_cloud_db(gh_cfg)
        st.session_state["sales_df"] = s_df
        st.session_state["stock_df"] = st_df
        st.session_state["upload_logs"] = u_logs
        st.session_state["db_loaded"] = True
        st.session_state["last_sync_ist"] = datetime.now(IST).strftime("%d-%b-%Y %I:%M %p IST")

st.session_state["sales_df"] = ensure_mapped_schema(st.session_state["sales_df"])
st.session_state["stock_df"] = ensure_mapped_schema(st.session_state["stock_df"])


def set_preset_days(days_val: int):
    st.session_state["last_days_input"] = int(days_val)


def save_state_to_cloud(action_type: str, filename: str, rows_affected: int, save_sales: bool, save_stock: bool, reset_logs: bool = False) -> bool:
    now_str = datetime.now(IST).strftime("%d-%b-%Y %I:%M:%S %p IST")
    new_entry = {
        "Timestamp": now_str,
        "Action": action_type,
        "File Name": filename,
        "Rows Affected": rows_affected,
        "Total Sales DB": len(st.session_state["sales_df"]),
        "Active Stock DB": len(st.session_state["stock_df"]),
    }
    if reset_logs:
        st.session_state["upload_logs"] = [new_entry]
    else:
        st.session_state["upload_logs"].insert(0, new_entry)

    st.session_state["ready_excel_bytes"] = None
    st.session_state["ready_excel_key"] = None
    st.session_state["ready_zip_bytes"] = None

    if not gh_cfg["enabled"]:
        st.warning("Saved in current session only (configure Streamlit Secrets `[github]` to persist across reboots).")
        return True

    tasks = []
    if save_sales:
        tasks.append((SALES_PARQUET_PATH, df_to_parquet_bytes(st.session_state["sales_df"]), f"{action_type}: {filename} ({now_str})"))
    if save_stock:
        tasks.append((STOCK_PARQUET_PATH, df_to_parquet_bytes(st.session_state["stock_df"]), f"{action_type}: {filename} ({now_str})"))

    ok_all = True
    for p, b, m in tasks:
        ok, msg = gh_upload_bytes(gh_cfg, p, b, m)
        if not ok:
            st.error(msg)
            ok_all = False
            break

    if ok_all:
        log_bytes = json.dumps(st.session_state["upload_logs"], indent=2).encode("utf-8")
        gh_upload_bytes(gh_cfg, LOG_JSON_PATH, log_bytes, f"Update log: {action_type}")
        cached_download_cloud_db.clear()
        st.session_state["last_sync_ist"] = now_str
    return ok_all


# ---------------------------------------------------------
# ?admin=1 PASSWORD GATE (BLOCKS ADMIN URL UNTIL PASSWORD VERIFIED)
# ---------------------------------------------------------
admin_url_requested = is_admin_url_requested()

if not admin_url_requested and st.session_state["is_admin"]:
    st.session_state["is_admin"] = False

HIDE_SIDEBAR_CSS = """
<style>
section[data-testid="stSidebar"],
div[data-testid="stSidebarCollapsedControl"],
button[data-testid="collapsedControl"],
button[kind="headerNoPadding"] {
    display: none !important;
}
</style>
"""

if admin_url_requested and not st.session_state["is_admin"]:
    st.markdown(HIDE_SIDEBAR_CSS, unsafe_allow_html=True)
    st.markdown("<div style='height: 48px;'></div>", unsafe_allow_html=True)
    _, gate_col, _ = st.columns([1.3, 1.4, 1.3])
    with gate_col:
        with bordered_container("ctrl_box_gate"):
            st.markdown(
                '<div class="admin-gate-header">'
                f'<div class="app-brand-logo" style="width:54px;height:54px;">{BRAND_LOGO_SVG}</div>'
                '<div class="admin-gate-title">Admin Mode Login</div>'
                '<div class="admin-gate-sub">Enter Admin Password to unlock Excel Export, Upload &amp; Backup controls</div>'
                '</div>',
                unsafe_allow_html=True,
            )
            with st.form("admin_url_login_form", clear_on_submit=True):
                admin_pwd_in = st.text_input(
                    "Admin Password",
                    type="password",
                    placeholder="Enter admin password...",
                    label_visibility="collapsed",
                )
                login_submitted = st.form_submit_button(
                    "Unlock Admin Mode",
                    icon=":material/lock_open:",
                    type="primary",
                    use_container_width=True,
                )
                if login_submitted:
                    if hmac.compare_digest(admin_pwd_in.strip(), get_admin_password()):
                        st.session_state["is_admin"] = True
                        st.rerun()
                    else:
                        st.error("Incorrect Admin Password. Please try again.")
            if st.button("Back to Public Dashboard", icon=":material/arrow_back:", use_container_width=True):
                st.query_params.clear()
                st.rerun()
    st.stop()

is_admin = bool(st.session_state["is_admin"]) and admin_url_requested

# ---------------------------------------------------------
# SIDEBAR (ADMIN MODE ONLY — COMPLETELY HIDDEN IN PUBLIC MODE)
# ---------------------------------------------------------
report_date = date.today()
dedup_sales = True
ref_mode_sidebar = "Latest Sales Date"
custom_ref_date_sidebar = None

if not is_admin:
    st.markdown(HIDE_SIDEBAR_CSS, unsafe_allow_html=True)
else:
    with st.sidebar:
        st.markdown(
            '<div class="sb-brand-card">'
            f'<div class="ico-badge ico-cyan" style="width:36px;height:36px;border-radius:10px;">{MINI_LOGO_SVG}</div>'
            '<div><div class="sb-brand-name">Inventory Pro</div><div class="sb-brand-tag">Diamond Analytics</div></div>'
            '</div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            f'<div class="ui-sb-hdr">{ui_icon_badge("shield_lock", "violet")}<span>Admin Access</span></div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<div class="admin-badge-ok db-badge-flex">{UI_ICONS["shield_ok"]}<span>Admin Mode Unlocked</span></div>',
            unsafe_allow_html=True,
        )
        if st.button("Lock / Logout Admin", icon=":material/lock:", use_container_width=True):
            st.session_state["is_admin"] = False
            st.session_state["ready_excel_bytes"] = None
            st.session_state["ready_excel_key"] = None
            st.session_state["ready_zip_bytes"] = None
            st.query_params.clear()
            st.rerun()
        st.divider()

        st.markdown(
            f'<div class="ui-sb-hdr">{ui_icon_badge("cloud_db", "cyan")}<span>Cloud Database Status</span></div>',
            unsafe_allow_html=True,
        )
        if gh_cfg["enabled"]:
            st.markdown(
                f'<div class="db-badge-ok db-badge-flex">{UI_ICONS["check_ok"]}<span>Connected: {html.escape(gh_cfg["repo"])} ({html.escape(gh_cfg["branch"])})</span></div>',
                unsafe_allow_html=True,
            )
            st.caption(f"Last Synced: {st.session_state['last_sync_ist']}")
            if st.button("Reload Latest Data from Cloud DB", icon=":material/sync:", use_container_width=True):
                with st.spinner("Syncing from GitHub DB..."):
                    cached_download_cloud_db.clear()
                    s_df, st_df, u_logs = load_all_from_cloud_db(gh_cfg)
                    st.session_state["sales_df"] = ensure_mapped_schema(s_df)
                    st.session_state["stock_df"] = ensure_mapped_schema(st_df)
                    st.session_state["upload_logs"] = u_logs
                    st.session_state["ready_excel_bytes"] = None
                    st.session_state["ready_zip_bytes"] = None
                    st.session_state["last_sync_ist"] = datetime.now(IST).strftime("%d-%b-%Y %I:%M %p IST")
                st.success("Cloud DB reloaded!")
                st.rerun()
        else:
            st.markdown(
                f'<div class="db-badge-warn db-badge-flex">{UI_ICONS["warn_tri"]}<span>Cloud DB Secrets Not Set (Session Mode)</span></div>',
                unsafe_allow_html=True,
            )
            st.caption("Add `[github]` token & repo in Streamlit Secrets for permanent storage.")

        st.divider()
        st.markdown(
            f'<div class="ui-sb-hdr">{ui_icon_badge("sliders", "violet")}<span>Export Options</span></div>',
            unsafe_allow_html=True,
        )
        report_date = st.date_input("Output Filename Date", value=date.today())
        dedup_sales = st.checkbox("Skip duplicate Sales (Stone No + Date)", value=True)
        ref_mode_sidebar = st.selectbox(
            "Cutoff Reference Date (R4)",
            [
                "Latest Sales Date",
                "Today (Live =TODAY()-P4)",
                "Custom Date",
            ],
            index=0,
        )
        if ref_mode_sidebar == "Custom Date":
            custom_ref_date_sidebar = st.date_input("Custom Reference Date", value=date.today())


# ---------------------------------------------------------
# MAIN HERO HEADER & ROLE-BASED TABS
# ---------------------------------------------------------
st.markdown(render_app_hero_header_html(gh_cfg["enabled"], is_admin=is_admin), unsafe_allow_html=True)
if is_admin:
    tab_dash, tab_upload, tab_backup = st.tabs([
        ":material/analytics: Forecasting & Export",
        ":material/cloud_upload: Upload & Update DB",
        ":material/folder_zip: DB Log & Zip Backup",
    ])
else:
    tab_dash = st.container()
    tab_upload = None
    tab_backup = None

sales_df = st.session_state["sales_df"]
stock_df = st.session_state["stock_df"]

# =========================================================
# TAB 1: FORECASTING DASHBOARD & EXCEL EXPORT (FAST)
# =========================================================
with tab_dash:
    if sales_df.empty and stock_df.empty:
        if is_admin:
            st.info("Cloud DB is currently empty. Go to the **Upload & Update DB** tab to upload your Sales Invoice and Current Stock files.")
        else:
            st.info("No inventory data available yet. Open **`?admin=1`** and log in with Admin Password to upload files.")
    else:
        valid_mask = sales_df["Date_ord"] > 0 if not sales_df.empty else pd.Series(dtype=bool)
        if not sales_df.empty and valid_mask.any():
            min_ord = int(sales_df.loc[valid_mask, "Date_ord"].min())
            max_ord = int(sales_df.loc[valid_mask, "Date_ord"].max())
            min_sale_dt = date.fromordinal(min_ord)
            latest_sale_dt = date.fromordinal(max_ord)
            st.caption(
                f"Cloud DB Sales: **{len(sales_df):,} rows** (`{min_sale_dt.strftime('%d-%b-%Y')}` to `{latest_sale_dt.strftime('%d-%b-%Y')}`) | "
                f"Active Stock: **{len(stock_df):,} rows**"
            )
        else:
            latest_sale_dt = date.today()

        # Resolve Cutoff Reference Date from Sidebar setting (defaults to Latest Sales Date)
        if ref_mode_sidebar == "Custom Date" and custom_ref_date_sidebar is not None:
            active_ref_date = custom_ref_date_sidebar
            use_live_today = False
        elif ref_mode_sidebar == "Today (Live =TODAY()-P4)":
            active_ref_date = date.today()
            use_live_today = True
        else:
            active_ref_date = latest_sale_dt
            use_live_today = False

        # Collect sorted unique Handlers across Stock & Sales
        handler_set = set()
        if not stock_df.empty and "Handler" in stock_df.columns:
            handler_set.update(stock_df["Handler"].dropna().astype(str).str.strip().unique())
        if not sales_df.empty and "Handler" in sales_df.columns:
            handler_set.update(sales_df["Handler"].dropna().astype(str).str.strip().unique())
        handler_options = sorted([h for h in handler_set if h])

        # Dynamic Control Bar inside Rounded Border Container (Handler FIRST)
        with bordered_container("ctrl_box_main"):
            c_hdl, c_shp, c_siz, c_days = st.columns([1.85, 1.15, 1.15, 1.35])

            with c_hdl:
                selected_handlers = st.multiselect(
                    "Handler",
                    options=handler_options,
                    default=[],
                    placeholder="All Handlers",
                    key="selected_handlers_filter",
                )

            with c_shp:
                default_shape = st.selectbox("Shape (H4)", ["Select All"] + SHAPE_LIST, index=0)

            with c_siz:
                default_size = st.selectbox("Size (L4)", ["Select All"] + [s[1] for s in SIZE_TABLE_DATA], index=0)

            with c_days:
                st.number_input(
                    "Last N Days Sale (P4)",
                    min_value=1,
                    max_value=3650,
                    step=1,
                    key="last_days_input",
                )

            preset_list = [15, 30, 45, 60, 90, 180, 365]
            active_days_int = int(st.session_state["last_days_input"])
            p_cols = st.columns([1.15, 0.7, 0.7, 0.7, 0.7, 0.7, 0.7, 0.7, 3.1])
            p_cols[0].markdown(f'<div class="quick-days-lbl">{ui_icon_badge("bolt", "amber", small=True)}<span>Quick Sale Days:</span></div>', unsafe_allow_html=True)
            for idx_p, preset_d in enumerate(preset_list, start=1):
                is_selected = (active_days_int == preset_d)
                p_cols[idx_p].button(
                    f"✓ {preset_d}d" if is_selected else f"{preset_d}d",
                    key=f"preset_{preset_d}",
                    type="primary" if is_selected else "secondary",
                    on_click=set_preset_days,
                    args=(preset_d,),
                    use_container_width=True,
                )
            cutoff_dt = active_ref_date - pd.Timedelta(days=active_days_int)
            cutoff_ord = cutoff_dt.toordinal()
            badge_txt = f"Selected: {active_days_int} Days" if active_days_int in preset_list else f"Custom: {active_days_int} Days"
            p_cols[8].markdown(
                f'<span class="active-days-badge">{badge_txt}</span> &nbsp; **Cutoff (`R4`):** `{cutoff_dt.strftime("%d-%b-%Y")}`',
                unsafe_allow_html=True,
            )

        # 1) Handler Filter (for Excel export & All-Stock reference)
        if selected_handlers:
            f_stock_df = stock_df[stock_df["Handler"].isin(selected_handlers)] if not stock_df.empty else stock_df
            f_sales_df = sales_df[sales_df["Handler"].isin(selected_handlers)] if not sales_df.empty else sales_df
            handler_label = ", ".join(selected_handlers) if len(selected_handlers) <= 2 else f"{len(selected_handlers)} Handlers"
        else:
            f_stock_df = stock_df
            f_sales_df = sales_df
            handler_label = "All Handlers"

        win_sales = f_sales_df[f_sales_df["Date_ord"] > cutoff_ord] if not f_sales_df.empty else pd.DataFrame(columns=sales_df.columns)

        # 2) Combined Active Filters (Handler + Shape + Size + Last N Days) — drives KPI Cards & All Reports
        hdl_suffix = f" | {handler_label}" if selected_handlers else ""
        shape_disp = "All Shapes" if default_shape == "Select All" else default_shape
        size_disp = "All Sizes" if default_size == "Select All" else default_size

        if not f_stock_df.empty:
            st_mask = pd.Series(True, index=f_stock_df.index)
            if default_shape != "Select All":
                st_mask &= (f_stock_df["Shape"] == default_shape)
            if default_size != "Select All":
                st_mask &= (f_stock_df["Size"] == default_size)
            st_sub_ss = f_stock_df[st_mask]
        else:
            st_sub_ss = pd.DataFrame(columns=stock_df.columns)

        if not win_sales.empty:
            sl_mask = pd.Series(True, index=win_sales.index)
            if default_shape != "Select All":
                sl_mask &= (win_sales["Shape"] == default_shape)
            if default_size != "Select All":
                sl_mask &= (win_sales["Size"] == default_size)
            sl_sub_ss = win_sales[sl_mask]
        else:
            sl_sub_ss = pd.DataFrame(columns=sales_df.columns)

        # KPI Cards computed on FULL filtered slice (Handler + Shape + Size + Last N Days)
        tot_stock_cost = float(st_sub_ss["Cost Amt$"].sum()) if not st_sub_ss.empty else 0.0
        tot_stock_pcs = int(st_sub_ss["Pcs"].sum()) if not st_sub_ss.empty else 0
        if not st_sub_ss.empty and tot_stock_cost > 0:
            avg_age = int(round(float((st_sub_ss["Age"] * st_sub_ss["Cost Amt$"]).sum()) / tot_stock_cost))
        elif not st_sub_ss.empty:
            avg_age = int(round(float(st_sub_ss["Age"].mean())))
        else:
            avg_age = 0

        win_sales_cost = float(sl_sub_ss["Cost Amt$"].sum()) if not sl_sub_ss.empty else 0.0
        daily_sales_rate = win_sales_cost / float(active_days_int) if active_days_int > 0 else 0.0
        overall_pred_days = calc_runout_days(tot_stock_cost, win_sales_cost, active_days_int)

        # 4 Equal-Size KPI Cards inside Rounded Border Frame (All Filters Active)
        st.markdown(
            render_kpi_cards_html(
                tot_stock_pcs=tot_stock_pcs,
                tot_stock_cost=tot_stock_cost,
                avg_age=avg_age,
                active_days_int=active_days_int,
                win_sales_cost=win_sales_cost,
                daily_sales_rate=daily_sales_rate,
                overall_pred_days=overall_pred_days,
                active_ref_date=active_ref_date,
            ),
            unsafe_allow_html=True,
        )

        if is_admin:
            out_filename = f"Inventory Forcasting updated on {report_date.strftime('%d-%m-%Y')}.xlsx"
            current_excel_key = (
                len(f_sales_df), len(f_stock_df), default_shape, default_size,
                active_days_int, str(active_ref_date), use_live_today, tuple(selected_handlers)
            )

            ex_c1, ex_c2 = st.columns([1.2, 2.8])
            with ex_c1:
                if st.button("Prepare Excel (.xlsx)", icon=":material/table_view:", use_container_width=True):
                    with st.spinner("Building Excel workbook (~1.5s)..."):
                        st.session_state["ready_excel_bytes"] = build_forecasting_workbook(
                            sales_df=f_sales_df,
                            stock_df=f_stock_df,
                            default_shape=default_shape,
                            default_size=default_size,
                            last_days=active_days_int,
                            ref_date=active_ref_date,
                            use_live_today=use_live_today,
                        )
                        st.session_state["ready_excel_key"] = current_excel_key
            with ex_c2:
                if st.session_state["ready_excel_bytes"] is not None and st.session_state["ready_excel_key"] == current_excel_key:
                    st.download_button(
                        label=f"Download {out_filename}",
                        icon=":material/download:",
                        data=st.session_state["ready_excel_bytes"],
                        file_name=out_filename,
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    )
                else:
                    st.caption("Click **Prepare Excel (.xlsx)** whenever you want to download the updated Excel report.")

        # Pre-compute matrix data so Report 1 sits cleanly inside its own Rounded Border Container
        matrix_rows = []
        compact_pcs_rows = []
        compact_cost_rows = []

        if not f_stock_df.empty:

            st_grp_dict = {}
            if not st_sub_ss.empty:
                g_st = st_sub_ss.groupby(["Color", "Clarity"], as_index=False).agg(
                    pcs=("Pcs", "sum"),
                    cost=("Cost Amt$", "sum"),
                    age=("Age", "mean"),
                )
                for r in g_st.itertuples(index=False):
                    st_grp_dict[(r.Color, r.Clarity)] = (int(r.pcs), float(r.cost), float(r.age))

            sl_grp_dict = {}
            if not sl_sub_ss.empty:
                g_sl = sl_sub_ss.groupby(["Color", "Clarity"], as_index=False).agg(
                    pcs=("Pcs", "sum"),
                    cost=("Cost Amt$", "sum"),
                )
                for r in g_sl.itertuples(index=False):
                    sl_grp_dict[(r.Color, r.Clarity)] = (int(r.pcs), float(r.cost))

            compact_pcs_rows = []
            compact_cost_rows = []
            col_st_pcs = [0] * len(DASH_CLARITIES)
            col_sl_pcs = [0] * len(DASH_CLARITIES)
            col_st_cost = [0.0] * len(DASH_CLARITIES)
            col_sl_cost = [0.0] * len(DASH_CLARITIES)

            for clr in DASH_COLORS:
                row_vals = []
                row_pcs_cells = []
                row_cost_cells = []
                row_pcs_list, row_age_list, row_cost_list = [], [], []
                row_sl_pcs_sum, row_sl_cost_sum = 0, 0.0

                for c_i, clar in enumerate(DASH_CLARITIES):
                    pcs, cost, raw_age = st_grp_dict.get((clr, clar), (0, 0.0, 0.0))
                    sl_pcs, sl_cost = sl_grp_dict.get((clr, clar), (0, 0.0))
                    age = int(-(-raw_age // 1)) if pcs > 0 else np.nan
                    inv_cost_days = calc_runout_days(cost, sl_cost, active_days_int)
                    inv_pcs_days = calc_runout_days(pcs, sl_pcs, active_days_int)

                    row_vals.extend([pcs, age, round(cost, 2), inv_cost_days])
                    row_pcs_cells.append((inv_pcs_days, f"Stock: {pcs:,} pcs | {active_days_int}d Sale: {sl_pcs:,} pcs"))
                    row_cost_cells.append((inv_cost_days, f"Stock: ${cost:,.2f} | {active_days_int}d Sale: ${sl_cost:,.2f}"))

                    row_pcs_list.append(pcs)
                    if not np.isnan(age):
                        row_age_list.append(age)
                    row_cost_list.append(cost)
                    row_sl_pcs_sum += sl_pcs
                    row_sl_cost_sum += sl_cost

                    col_st_pcs[c_i] += pcs
                    col_sl_pcs[c_i] += sl_pcs
                    col_st_cost[c_i] += cost
                    col_sl_cost[c_i] += sl_cost

                tot_pcs = sum(row_pcs_list)
                tot_age = round(sum(row_age_list) / len(row_age_list)) if row_age_list else np.nan
                tot_cost = round(sum(row_cost_list), 2)
                row_vals.extend([tot_pcs, tot_age, tot_cost])
                matrix_rows.append(row_vals)

                r_pcs_d = calc_runout_days(tot_pcs, row_sl_pcs_sum, active_days_int)
                r_cost_d = calc_runout_days(tot_cost, row_sl_cost_sum, active_days_int)
                row_pcs_cells.append((r_pcs_d, f"Stock: {tot_pcs:,} pcs | {active_days_int}d Sale: {row_sl_pcs_sum:,} pcs"))
                row_cost_cells.append((r_cost_d, f"Stock: ${tot_cost:,.2f} | {active_days_int}d Sale: ${row_sl_cost_sum:,.2f}"))
                compact_pcs_rows.append(row_pcs_cells)
                compact_cost_rows.append(row_cost_cells)

            tot_row = []
            tot_pcs_cells = []
            tot_cost_cells = []
            for idx in range(len(DASH_CLARITIES)):
                base = idx * 4
                c_pcs_sum = sum(r[base] for r in matrix_rows)
                c_ages = [r[base + 1] for r in matrix_rows if isinstance(r[base + 1], (int, float)) and not np.isnan(r[base + 1])]
                c_age_avg = round(sum(c_ages) / len(c_ages)) if c_ages else np.nan
                c_cost_sum = round(sum(r[base + 2] for r in matrix_rows), 2)
                tot_row.extend([c_pcs_sum, c_age_avg, c_cost_sum, ""])

                c_pcs_d = calc_runout_days(col_st_pcs[idx], col_sl_pcs[idx], active_days_int)
                c_cost_d = calc_runout_days(col_st_cost[idx], col_sl_cost[idx], active_days_int)
                tot_pcs_cells.append((c_pcs_d, f"Stock: {col_st_pcs[idx]:,} pcs | {active_days_int}d Sale: {col_sl_pcs[idx]:,} pcs"))
                tot_cost_cells.append((c_cost_d, f"Stock: ${col_st_cost[idx]:,.2f} | {active_days_int}d Sale: ${col_sl_cost[idx]:,.2f}"))

            grand_pcs = sum(r[28] for r in matrix_rows)
            grand_ages = [r[29] for r in matrix_rows if isinstance(r[29], (int, float)) and not np.isnan(r[29])]
            grand_age_avg = round(sum(grand_ages) / len(grand_ages)) if grand_ages else np.nan
            grand_cost = round(sum(r[30] for r in matrix_rows), 2)
            tot_row.extend([grand_pcs, grand_age_avg, grand_cost])
            matrix_rows.append(tot_row)

            grand_sl_pcs = sum(col_sl_pcs)
            grand_sl_cost = sum(col_sl_cost)
            g_pcs_d = calc_runout_days(grand_pcs, grand_sl_pcs, active_days_int)
            g_cost_d = calc_runout_days(grand_cost, grand_sl_cost, active_days_int)
            tot_pcs_cells.append((g_pcs_d, f"Stock: {grand_pcs:,} pcs | {active_days_int}d Sale: {grand_sl_pcs:,} pcs"))
            tot_cost_cells.append((g_cost_d, f"Stock: ${grand_cost:,.2f} | {active_days_int}d Sale: ${grand_sl_cost:,.2f}"))
            compact_pcs_rows.append(tot_pcs_cells)
            compact_cost_rows.append(tot_cost_cells)

        # REPORT 1: Main Inventory Forecasting Matrix inside Rounded Border Frame
        with bordered_container("flush_rep_1"):
            hdr_l, hdr_r = st.columns([4.5, 1.2], vertical_alignment="center")
            with hdr_l:
                st.markdown(
                    render_section_heading_html(
                        "matrix", "cyan",
                        f"Inventory Forecasting (based on last {active_days_int} days Sales) — {shape_disp} | {size_disp}{hdl_suffix}",
                        css_class="inv-sec-heading",
                        header_bar_tone="cyan",
                    ),
                    unsafe_allow_html=True,
                )
            with hdr_r:
                runout_unit = st.radio(
                    "Run-Out Display",
                    ["Days", "Months"],
                    horizontal=True,
                    label_visibility="collapsed",
                    key="runout_unit_toggle",
                )
            st.markdown(render_months_legend_html(unit=runout_unit), unsafe_allow_html=True)

            if f_stock_df.empty:
                st.info(f"No active stock found for Handler: **{handler_label}**.")
            else:
                st.markdown(
                    render_forecasting_matrix_html(matrix_rows, DASH_COLORS, DASH_CLARITIES, unit=runout_unit),
                    unsafe_allow_html=True,
                )

        # REPORT 1B: Compact Inventory Days / Months Only Matrix (Pcs vs Cost Amount Toggle)
        if not f_stock_df.empty:
            with bordered_container("flush_rep_1b"):
                cm_l, cm_r = st.columns([3.9, 1.8], vertical_alignment="center")
                with cm_r:
                    compact_basis = st.radio(
                        "Compact Matrix Basis",
                        ["Cost Amount", "Pcs"],
                        horizontal=True,
                        label_visibility="collapsed",
                        key="compact_matrix_basis_toggle",
                    )
                with cm_l:
                    st.markdown(
                        render_section_heading_html(
                            "heatmap", "violet",
                            f"Inventory {runout_unit} Summary ({compact_basis} Wise, Last {active_days_int}d Sales) — {shape_disp} | {size_disp}{hdl_suffix}",
                            css_class="inv-sec-heading",
                            header_bar_tone="violet",
                        ),
                        unsafe_allow_html=True,
                    )
                st.markdown(render_months_legend_html(unit=runout_unit), unsafe_allow_html=True)
                active_compact_rows = compact_pcs_rows if compact_basis == "Pcs" else compact_cost_rows
                st.markdown(
                    render_compact_runout_matrix_html(active_compact_rows, DASH_COLORS, DASH_CLARITIES, unit=runout_unit),
                    unsafe_allow_html=True,
                )

        if not f_stock_df.empty:
            # REPORT 2: Inventory Age Bucket Analysis (0-30, 31-90, 91-180, 181-365, 365+ Days)
            with bordered_container("flush_rep_2"):
                ab_l, ab_r = st.columns([4.2, 1.5], vertical_alignment="center")
                with ab_r:
                    ab_scope = st.radio(
                        "Age Bucket Scope",
                        ["Filtered", "All Stock"],
                        horizontal=True,
                        label_visibility="collapsed",
                        key="age_bucket_scope_toggle",
                    )
                if ab_scope == "Filtered":
                    ab_st_df = st_sub_ss
                    ab_sl_df = sl_sub_ss
                    ab_scope_lbl = f"{shape_disp} | {size_disp}{hdl_suffix} • Last {active_days_int}d"
                else:
                    ab_st_df = f_stock_df
                    ab_sl_df = win_sales
                    ab_scope_lbl = f"All Shapes & Sizes{hdl_suffix} • Last {active_days_int}d"

                with ab_l:
                    st.markdown(render_age_bucket_banner_html(ab_scope_lbl), unsafe_allow_html=True)

                ab_rows, ab_grand = compute_age_bucket_summary(ab_st_df, ab_sl_df, active_days_int)
                st.markdown(
                    render_age_bucket_table_html(ab_rows, ab_grand, active_days_int, unit=runout_unit),
                    unsafe_allow_html=True,
                )

            # REPORTS 3 & 4: Group Summary & Shape-Wise Run-Out inside Rounded Border Frames (Smaller Fonts)
            g_col1, g_col2 = st.columns([0.95, 1.45])
            with g_col1:
                active_size_grp = (
                    "All Sizes"
                    if default_size == "Select All"
                    else dict((s[1], s[2]) for s in SIZE_TABLE_DATA).get(default_size, "")
                )

                st_sg_mask = pd.Series(True, index=f_stock_df.index)
                if default_shape != "Select All":
                    st_sg_mask &= (f_stock_df["Shape"] == default_shape)
                if default_size != "Select All":
                    st_sg_mask &= (f_stock_df["Size Group"] == active_size_grp)
                st_sg = f_stock_df[st_sg_mask]

                if not win_sales.empty:
                    sl_sg_mask = pd.Series(True, index=win_sales.index)
                    if default_shape != "Select All":
                        sl_sg_mask &= (win_sales["Shape"] == default_shape)
                    if default_size != "Select All":
                        sl_sg_mask &= (win_sales["Size Group"] == active_size_grp)
                    sl_sg = win_sales[sl_sg_mask]
                else:
                    sl_sg = pd.DataFrame()

                st_sg_map = st_sg.groupby(["Color Group", "Clarity Group"])["Cost Amt$"].sum().to_dict() if not st_sg.empty else {}
                sl_sg_map = sl_sg.groupby(["Color Group", "Clarity Group"])["Cost Amt$"].sum().to_dict() if not sl_sg.empty else {}

                grp_rows = []
                for g_col in GROUP_COLORS:
                    g_row = {"Color Group": g_col}
                    g_col_match = "LMN & Down" if g_col == "LMN & DOWN" else g_col
                    for g_clar in GROUP_CLARITIES:
                        g_cost = float(st_sg_map.get((g_col_match, g_clar), 0.0))
                        g_sl_cost = float(sl_sg_map.get((g_col_match, g_clar), 0.0))
                        if g_cost <= 0:
                            g_row[g_clar] = ""
                        elif g_sl_cost <= 0:
                            g_row[g_clar] = "No Sale"
                        else:
                            g_row[g_clar] = int(-(-g_cost // (g_sl_cost / float(active_days_int))))
                    grp_rows.append(g_row)

                rep3_html = (
                    '<div class="inv-report-card">'
                    f'{render_section_heading_html("layers", "amber", f"Inventory {runout_unit} by Group — {active_size_grp}", css_class="inv-small-report-heading", small_badge=True, standalone_bar=True)}'
                    '<div class="inv-report-body">'
                    f'{render_group_table_html(grp_rows, GROUP_CLARITIES, unit=runout_unit)}'
                    '</div></div>'
                )
                st.markdown(rep3_html, unsafe_allow_html=True)

            with g_col2:
                st_shp_grp = st_sub_ss.groupby("Shape", as_index=False).agg(pcs=("Pcs", "sum"), cost=("Cost Amt$", "sum")) if not st_sub_ss.empty else pd.DataFrame(columns=["Shape", "pcs", "cost"])
                st_shp_map = {r.Shape: (int(r.pcs), float(r.cost)) for r in st_shp_grp.itertuples(index=False)}
                sl_shp_map = sl_sub_ss.groupby("Shape")["Cost Amt$"].sum().to_dict() if not sl_sub_ss.empty else {}

                sale_col_name = f"{active_days_int}d Sale ($)"
                shp_rows = []
                for shp in SHAPE_LIST:
                    s_pcs, s_cost = st_shp_map.get(shp, (0, 0.0))
                    if s_pcs == 0 and s_cost == 0:
                        continue
                    s_sl_cost = float(sl_shp_map.get(shp, 0.0))
                    s_daily = s_sl_cost / float(active_days_int) if active_days_int > 0 else 0.0
                    s_days = calc_runout_days(s_cost, s_sl_cost, active_days_int)
                    shp_rows.append({
                        "Shape": shp,
                        "Stock Pcs": s_pcs,
                        "Stock Cost ($)": round(s_cost, 2),
                        sale_col_name: round(s_sl_cost, 2),
                        "Daily Sale ($/d)": round(s_daily, 2),
                        "Inventory Days": s_days,
                    })
                shp_title_suffix = f" — {size_disp}" if default_size != "Select All" else ""
                if shp_rows:
                    rep4_html = (
                        '<div class="inv-report-card">'
                        f'{render_section_heading_html("shapes", "rose", f"Shape-Wise Stock Run-Out Prediction (Last {active_days_int}d{shp_title_suffix})", css_class="inv-small-report-heading", small_badge=True, standalone_bar=True)}'
                        '<div class="inv-report-body">'
                        f'{render_shape_table_html(shp_rows, sale_col_name, active_days_int, unit=runout_unit)}'
                        '</div></div>'
                    )
                    st.markdown(rep4_html, unsafe_allow_html=True)
                else:
                    st.markdown(
                        '<div class="inv-report-card">'
                        f'{render_section_heading_html("shapes", "rose", f"Shape-Wise Stock Run-Out Prediction (Last {active_days_int}d{shp_title_suffix})", css_class="inv-small-report-heading", small_badge=True, standalone_bar=True)}'
                        '<div class="inv-report-body"><div style="color:#8b949e;padding:4px 0;font-size:0.88rem;">No active stock for selected filters.</div></div>'
                        '</div>',
                        unsafe_allow_html=True,
                    )

# =========================================================
# TAB 2: UPLOAD & UPDATE DB (ADMIN ONLY)
# =========================================================
if is_admin and tab_upload is not None:
    with tab_upload:
        up_c1, up_c2 = st.columns(2)

        with up_c1:
            with bordered_container("flush_adm_sales"):
                st.markdown(
                    render_section_heading_html("upload_sales", "emerald", "1. Append New Sales Invoice File", css_class="inv-sec-heading", standalone_bar=True),
                    unsafe_allow_html=True,
                )
                st.caption("Reads ONLY 9 target columns (~5s for 65 MB). Drops instantly; parses when you click Save.")
                new_sales_up = st.file_uploader("Upload Sales Invoice File", type=["xlsx", "xlsb", "csv"], key="up_sales_db")
                if new_sales_up is not None:
                    st.caption(f"Ready: `{new_sales_up.name}` ({new_sales_up.size / (1024 * 1024):.1f} MB)")
                    if st.button("Append & Save Sales to Cloud DB", icon=":material/save:", type="primary", use_container_width=True):
                        t0 = time.time()
                        with st.spinner(f"Fast-reading `{new_sales_up.name}` & syncing to Cloud DB..."):
                            parsed_sales = parse_uploaded_file_fast(new_sales_up, "sales ")
                            before_cnt = len(st.session_state["sales_df"])
                            merged = pd.concat([st.session_state["sales_df"], parsed_sales], ignore_index=True)
                            if dedup_sales:
                                merged = deduplicate_sales(merged)
                            st.session_state["sales_df"] = ensure_mapped_schema(merged)
                            added_net = len(st.session_state["sales_df"]) - before_cnt
                            if save_state_to_cloud("Append Sales", new_sales_up.name, added_net, save_sales=True, save_stock=False):
                                st.success(f"Done in {time.time() - t0:.1f}s! Added {added_net:,} rows | Total Sales DB: {len(st.session_state['sales_df']):,}.")
                                st.rerun()

        with up_c2:
            with bordered_container("flush_adm_stock"):
                st.markdown(
                    render_section_heading_html("stock_snap", "cyan", "2. Replace Current Stock Snapshot", css_class="inv-sec-heading", standalone_bar=True),
                    unsafe_allow_html=True,
                )
                st.caption("Reads ONLY 9 target columns (~1.5s for 16 MB). Drops instantly; parses when you click Save.")
                new_stock_up = st.file_uploader("Upload Current Stock File", type=["xlsx", "xlsb", "csv"], key="up_stock_db")
                if new_stock_up is not None:
                    st.caption(f"Ready: `{new_stock_up.name}` ({new_stock_up.size / (1024 * 1024):.1f} MB)")
                    if st.button("Replace & Save Stock to Cloud DB", icon=":material/sync:", type="primary", use_container_width=True):
                        t0 = time.time()
                        with st.spinner(f"Fast-reading `{new_stock_up.name}` & syncing to Cloud DB..."):
                            parsed_stock = parse_uploaded_file_fast(new_stock_up, "Stock")
                            st.session_state["stock_df"] = ensure_mapped_schema(parsed_stock)
                            if save_state_to_cloud("Replace Stock", new_stock_up.name, len(parsed_stock), save_sales=False, save_stock=True):
                                st.success(f"Done in {time.time() - t0:.1f}s! Stock replaced with {len(parsed_stock):,} rows.")
                                st.rerun()

        if new_sales_up is not None and new_stock_up is not None:
            if st.button("Save BOTH (Sales + Stock) to Cloud DB Together", icon=":material/bolt:", type="primary", use_container_width=True):
                t0 = time.time()
                with st.spinner("Fast-reading Sales & Stock (9-col streaming) and pushing to Cloud DB..."):
                    parsed_sales = parse_uploaded_file_fast(new_sales_up, "sales ")
                    parsed_stock = parse_uploaded_file_fast(new_stock_up, "Stock")

                    before_cnt = len(st.session_state["sales_df"])
                    merged = pd.concat([st.session_state["sales_df"], parsed_sales], ignore_index=True)
                    if dedup_sales:
                        merged = deduplicate_sales(merged)
                    st.session_state["sales_df"] = ensure_mapped_schema(merged)
                    st.session_state["stock_df"] = ensure_mapped_schema(parsed_stock)
                    added_net = len(st.session_state["sales_df"]) - before_cnt

                    if save_state_to_cloud(
                        "Bulk Sales + Stock Update",
                        f"{new_sales_up.name} + {new_stock_up.name}",
                        added_net + len(parsed_stock),
                        save_sales=True,
                        save_stock=True,
                    ):
                        st.success(
                            f"Both saved in {time.time() - t0:.1f}s! Sales DB: {len(st.session_state['sales_df']):,} rows | "
                            f"Stock DB: {len(st.session_state['stock_df']):,} rows."
                        )
                        st.rerun()

        with st.expander("Optional: Seed / Overwrite from Master Workbook (.xlsx / .xlsb)", icon=":material/inventory_2:", expanded=False):
            st.caption("Upload a full `Inventory Forcasting updated on ...xlsx` containing both `sales ` and `Stock` sheets.")
            master_seed_up = st.file_uploader("Upload Master Workbook", type=["xlsx", "xlsb"], key="up_master_seed")
            if master_seed_up is not None:
                st.caption(f"Ready: `{master_seed_up.name}` ({master_seed_up.size / (1024 * 1024):.1f} MB)")
                if st.button("Seed Both Sales & Stock into Cloud DB", icon=":material/rocket_launch:", type="primary"):
                    t0 = time.time()
                    with st.spinner("Fast-reading Master Sales & Stock sheets and saving to Cloud DB..."):
                        seed_sales = parse_uploaded_file_fast(master_seed_up, "sales ")
                        seed_stock = parse_uploaded_file_fast(master_seed_up, "Stock")
                        if dedup_sales:
                            seed_sales = deduplicate_sales(seed_sales)
                        st.session_state["sales_df"] = ensure_mapped_schema(seed_sales)
                        st.session_state["stock_df"] = ensure_mapped_schema(seed_stock)
                        if save_state_to_cloud("Seed Master Workbook", master_seed_up.name, len(seed_sales) + len(seed_stock), save_sales=True, save_stock=True):
                            st.success(f"Master Workbook saved in {time.time() - t0:.1f}s!")
                            st.rerun()

        with bordered_container("flush_adm_clear"):
            st.markdown(
                render_section_heading_html("trash", "rose", "Clear Cloud Database", css_class="inv-sec-heading", standalone_bar=True),
                unsafe_allow_html=True,
            )
            confirm_clear = st.checkbox("Confirm permanent clear of selected Cloud DB records", key="confirm_db_clear")
            clr_c1, clr_c2, clr_c3 = st.columns(3)
            with clr_c1:
                if st.button("Clear ALL DB (Sales + Stock + Log)", icon=":material/delete_forever:", disabled=not confirm_clear, use_container_width=True):
                    with st.spinner("Clearing Sales, Stock & Logs from Cloud DB..."):
                        st.session_state["sales_df"] = add_mapped_columns_fast(pd.DataFrame(columns=RAW_COLS))
                        st.session_state["stock_df"] = add_mapped_columns_fast(pd.DataFrame(columns=RAW_COLS))
                        if save_state_to_cloud("Clear Full DB", "ALL", 0, save_sales=True, save_stock=True, reset_logs=True):
                            st.success("Cloud DB completely cleared!")
                            st.rerun()
            with clr_c2:
                if st.button("Clear Sales DB Only", icon=":material/cleaning_services:", disabled=not confirm_clear, use_container_width=True):
                    with st.spinner("Clearing Sales DB..."):
                        st.session_state["sales_df"] = add_mapped_columns_fast(pd.DataFrame(columns=RAW_COLS))
                        if save_state_to_cloud("Clear Sales DB", "sales.parquet", 0, save_sales=True, save_stock=False):
                            st.success("Sales DB cleared!")
                            st.rerun()
            with clr_c3:
                if st.button("Clear Stock DB Only", icon=":material/cleaning_services:", disabled=not confirm_clear, use_container_width=True):
                    with st.spinner("Clearing Stock DB..."):
                        st.session_state["stock_df"] = add_mapped_columns_fast(pd.DataFrame(columns=RAW_COLS))
                        if save_state_to_cloud("Clear Stock DB", "stock.parquet", 0, save_sales=False, save_stock=True):
                            st.success("Stock DB cleared!")
                            st.rerun()


# =========================================================
# TAB 3: UPLOAD LOG & ON-DEMAND ZIP BACKUP / RESTORE (ADMIN ONLY)
# =========================================================
if is_admin and tab_backup is not None:
    with tab_backup:
        b_col1, b_col2 = st.columns(2)

        with b_col1:
            with bordered_container("flush_adm_zip"):
                st.markdown(
                    render_section_heading_html("zip_down", "emerald", "Download Full DB Zip Backup", css_class="inv-sec-heading", standalone_bar=True),
                    unsafe_allow_html=True,
                )
                st.caption("On-demand backup (`sales.parquet`, `stock.parquet`, `upload_log.json`) — doesn't slow down uploads.")
                if st.button("Prepare Cloud DB Backup (.zip)", icon=":material/archive:", use_container_width=True):
                    with st.spinner("Compressing backup zip..."):
                        zip_buf = io.BytesIO()
                        with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
                            zf.writestr("sales.parquet", df_to_parquet_bytes(st.session_state["sales_df"]))
                            zf.writestr("stock.parquet", df_to_parquet_bytes(st.session_state["stock_df"]))
                            zf.writestr("upload_log.json", json.dumps(st.session_state["upload_logs"], indent=2))
                        st.session_state["ready_zip_bytes"] = zip_buf.getvalue()
                if st.session_state.get("ready_zip_bytes"):
                    st.download_button(
                        label="Download Cloud DB Backup (.zip)",
                        icon=":material/download:",
                        data=st.session_state["ready_zip_bytes"],
                        file_name=f"invforecast_db_backup_{datetime.now(IST).strftime('%Y%m%d_%H%M')}.zip",
                        mime="application/zip",
                    )

        with b_col2:
            with bordered_container("flush_adm_restore"):
                st.markdown(
                    render_section_heading_html("restore", "amber", "Restore DB from Zip Backup", css_class="inv-sec-heading", standalone_bar=True),
                    unsafe_allow_html=True,
                )
                st.caption("Restores `sales.parquet` & `stock.parquet` from a backup zip and pushes to Cloud DB.")
                restore_zip = st.file_uploader("Upload Backup Zip", type=["zip"], key="restore_zip_up")
                if restore_zip is not None:
                    if st.button("Restore & Push to Cloud DB", icon=":material/restore:", type="primary"):
                        with st.spinner("Restoring backup to Cloud DB..."):
                            with zipfile.ZipFile(io.BytesIO(restore_zip.getvalue()), "r") as zf:
                                if "sales.parquet" in zf.namelist():
                                    st.session_state["sales_df"] = ensure_mapped_schema(parquet_bytes_to_df(zf.read("sales.parquet")))
                                if "stock.parquet" in zf.namelist():
                                    st.session_state["stock_df"] = ensure_mapped_schema(parquet_bytes_to_df(zf.read("stock.parquet")))
                                if "upload_log.json" in zf.namelist():
                                    st.session_state["upload_logs"] = json.loads(zf.read("upload_log.json").decode("utf-8"))
                            if save_state_to_cloud("Zip Restore", restore_zip.name, len(st.session_state["sales_df"]), save_sales=True, save_stock=True):
                                st.success("Backup restored and synced to Cloud DB!")
                                st.rerun()

        with bordered_container("flush_adm_log"):
            st.markdown(
                render_section_heading_html("log_list", "sky", "Uploaded Files Log", css_class="inv-sec-heading", standalone_bar=True),
                unsafe_allow_html=True,
            )
            search_q = st.text_input("Search Log (file name or action)", "")
            logs_list = st.session_state["upload_logs"]
            if logs_list:
                df_log = pd.DataFrame(logs_list)
                if search_q.strip():
                    mask = df_log.apply(lambda r: search_q.lower() in str(r.values).lower(), axis=1)
                    df_log = df_log[mask]
                st.dataframe(df_log, use_container_width=True, hide_index=True)
            else:
                st.info("No upload logs recorded yet.")
