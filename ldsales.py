import io
import json
import base64
import requests
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Sales Analytics & Reports", layout="wide")

# --- Light & Dark Theme Adaptive Styling ---
st.markdown("""
<style>
    .block-container,
    div[data-testid="stMainBlockContainer"] {
        max-width: 100% !important;
        padding-top: 4rem !important;
        padding-left: 2rem !important;
        padding-right: 2rem !important;
    }
    .header-wrap {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 14px;
        margin: 0 0 1.15rem 0;
        padding: 4px 0;
    }
    .app-logo {
        flex-shrink: 0;
        filter: drop-shadow(0 3px 8px rgba(22, 163, 74, 0.28));
    }
    .main-title {
        font-size: clamp(1.65rem, 2.3vw, 2.2rem);
        font-weight: 800;
        letter-spacing: -0.02em;
        color: var(--text-color);
        line-height: 1.15;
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
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(6, minmax(0, 1fr));
        gap: 12px;
        width: 100%;
        margin: 8px 0 6px 0;
    }
    @media (max-width: 1150px) {
        .kpi-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
    }
    @media (max-width: 640px) {
        .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
    .kpi-card {
        background-color: var(--secondary-background-color);
        border: 1px solid rgba(128, 128, 128, 0.28);
        border-radius: 12px;
        overflow: hidden;
        min-height: 118px;
        display: flex;
        flex-direction: column;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
    }
    .kpi-header {
        background-color: rgba(128, 128, 128, 0.12);
        border-bottom: 1px solid rgba(128, 128, 128, 0.22);
        padding: 8px 6px;
        font-size: 0.82rem;
        font-weight: 600;
        color: var(--text-color);
        opacity: 0.88;
        white-space: nowrap;
        display: flex;
        align-items: center;
        justify-content: center;
        text-align: center;
    }
    .kpi-body {
        flex: 1;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        padding: 10px 8px;
        gap: 6px;
    }
    .kpi-value-wrap {
        display: flex;
        align-items: baseline;
        justify-content: center;
        gap: 5px;
        white-space: nowrap;
    }
    .kpi-value {
        font-size: clamp(0.84rem, 1.08vw, 1.32rem);
        font-weight: 700;
        color: var(--text-color);
        white-space: nowrap;
        line-height: 1.2;
        text-align: center;
    }
    .kpi-delta-pos {
        color: #16a34a;
        font-size: clamp(0.72rem, 0.88vw, 0.96rem);
        font-weight: 700;
        white-space: nowrap;
    }
    .kpi-delta-neg {
        color: #dc2626;
        font-size: clamp(0.72rem, 0.88vw, 0.96rem);
        font-weight: 700;
        white-space: nowrap;
    }
</style>
""", unsafe_allow_html=True)

# --- GitHub DB Config (Supports both [github] section & top-level Secrets) ---
_gh = st.secrets.get("github", {})
GH_TOKEN = str(_gh.get("token") or st.secrets.get("GITHUB_TOKEN", "")).strip()
GH_REPO = str(_gh.get("repo") or st.secrets.get("GITHUB_REPO", "")).strip().replace("https://github.com/", "").removesuffix(".git").strip("/")
GH_BRANCH = str(_gh.get("branch") or st.secrets.get("GITHUB_BRANCH", "main")).strip()
DATA_PATH = "sales_data.parquet"
LOG_PATH = "upload_log.json"

KEEP_COLS = [
    "Year", "Month", "Inv No", "Inv Date", "Age (In Days)", "Customer Name", "Customer Country",
    "Sales Person", "Stone No", "Lab", "Shape", "Shape Type", "Cts", "Pcs", "Color",
    "Clarity", "Cut_G", "Size Group", "Size", "Cost Amount$", "Invoice Amount$",
    "Final Net Amount$", "P/L Amount$", "Invoice Disc %", "Cost Disc %",
    "Sales Type", "Source", "Handler", "Handlers Type", "Line of Business"
]

NUM_COLS = [
    "Cts", "Pcs", "Age (In Days)", "Cost Amount$", "Invoice Amount$",
    "Final Net Amount$", "P/L Amount$", "Invoice Disc %", "Cost Disc %"
]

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


def render_kpi_row(cards):
    """Render all KPI cards in one aligned CSS Grid with bracketed delta on the right."""
    parts = ['<div class="kpi-grid">']
    for card in cards:
        title = card["title"]
        value = card["value"]
        delta = card.get("delta")
        is_pos = card.get("is_positive", True)
        delta_html = ""
        if delta is not None:
            cls = "kpi-delta-pos" if is_pos else "kpi-delta-neg"
            delta_html = f'<span class="{cls}">({delta})</span>'
        parts.append(
            f'<div class="kpi-card">'
            f'<div class="kpi-header">{title}</div>'
            f'<div class="kpi-body">'
            f'<div class="kpi-value-wrap">'
            f'<span class="kpi-value">{value}</span>'
            f'{delta_html}'
            f'</div></div></div>'
        )
    parts.append("</div>")
    st.markdown("".join(parts), unsafe_allow_html=True)


def gh_headers(raw=False):
    return {
        "Authorization": f"Bearer {GH_TOKEN}",
        "Accept": "application/vnd.github.raw" if raw else "application/vnd.github+json",
    }


def gh_get_sha(path):
    """Fetch file SHA via directory listing (works for files > 1 MB)."""
    if not (GH_TOKEN and GH_REPO):
        return None
    parent = path.rsplit("/", 1)[0] if "/" in path else ""
    url = f"https://api.github.com/repos/{GH_REPO}/contents/{parent}?ref={GH_BRANCH}"
    r = requests.get(url, headers=gh_headers(), timeout=30)
    if r.status_code == 200 and isinstance(r.json(), list):
        for item in r.json():
            if item.get("path") == path:
                return item.get("sha")
    return None


def gh_get_file(path):
    if not (GH_TOKEN and GH_REPO):
        return None, None
    sha = gh_get_sha(path)
    if not sha:
        return None, None
    url = f"https://api.github.com/repos/{GH_REPO}/contents/{path}?ref={GH_BRANCH}"
    r = requests.get(url, headers=gh_headers(raw=True), timeout=60)
    if r.status_code == 200:
        return r.content, sha
    return None, None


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
    r = requests.put(url, headers=gh_headers(), json=payload, timeout=90)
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
        missing = df["Year"].isna() | s.str.lower().isin(["", "nan", "none", "unknown"])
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
            s.loc[missing] = dt_yr.apply(lambda x: str(int(x)) if pd.notna(x) else "Unknown")

    return s.replace("", "Unknown")


@st.cache_data(ttl=300, show_spinner="Loading Sales DB from GitHub...")
def load_db():
    raw, sha = gh_get_file(DATA_PATH)
    if raw is None:
        return pd.DataFrame(columns=KEEP_COLS), None, False
    df = pd.read_parquet(io.BytesIO(raw))
    has_year_col = "Year" in df.columns
    if "Inv Date" in df.columns:
        df["Inv Date"] = pd.to_datetime(df["Inv Date"], errors="coerce")
    df["Year"] = normalize_year_series(df)
    return df, sha, has_year_col


def clean_sales_df(df):
    df = df.copy()
    df.columns = df.columns.astype(str).str.strip()

    if "Year" not in df.columns:
        for col in df.columns:
            if col.lower() == "year":
                df = df.rename(columns={col: "Year"})
                break

    for c in KEEP_COLS:
        if c not in df.columns:
            if c == "Pcs":
                df[c] = 1.0
            elif c in NUM_COLS:
                df[c] = 0.0
            elif c == "Inv Date":
                df[c] = pd.NaT
            elif c == "Year":
                df[c] = np.nan
            else:
                df[c] = "Unknown"

    df = df[KEEP_COLS].copy()
    df["Inv Date"] = pd.to_datetime(df["Inv Date"], errors="coerce")
    df["Year"] = normalize_year_series(df)

    for c in NUM_COLS:
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0.0)
    df["Pcs"] = df["Pcs"].replace(0, 1.0)

    str_cols = [c for c in KEEP_COLS if c not in NUM_COLS + ["Inv Date", "Year"]]
    for c in str_cols:
        df[c] = df[c].fillna("Unknown").astype(str).str.strip()
    return df


def style_pl(val):
    if isinstance(val, (int, float)):
        if val > 0:
            return "color: #16a34a; font-weight: 600;"
        if val < 0:
            return "color: #dc2626; font-weight: 600;"
    return ""


def style_summary_table(df, fmt_dict):
    def highlight_grand_total(row):
        if str(row.iloc[0]) == "GRAND TOTAL":
            return ["background-color: rgba(148, 163, 184, 0.22); font-weight: 700;"] * len(row)
        return [""] * len(row)

    return (
        df.style
        .format(fmt_dict)
        .apply(highlight_grand_total, axis=1)
        .map(style_pl, subset=["PL", "P/L %"])
    )


def build_summary(df, group_col):
    g = df.groupby(group_col, dropna=False).agg(
        Pcs=("Pcs", "sum"),
        Cts=("Cts", "sum"),
        Cost=("Cost Amount$", "sum"),
        Net_Sales=("Final Net Amount$", "sum"),
        PL=("P/L Amount$", "sum"),
        Avg_Age=("Age (In Days)", "mean"),
    ).reset_index()
    g["Avg_Age"] = g["Avg_Age"].fillna(0).abs().round(0)
    g["Avg $/Ct"] = np.where(g["Cts"] > 0, g["Net_Sales"] / g["Cts"], 0.0)
    g["P/L %"] = np.where(g["Cost"] > 0, (g["PL"] / g["Cost"]) * 100, 0.0)
    g = g.sort_values("Net_Sales", ascending=False)

    tot_cts = g["Cts"].sum()
    tot_cost = g["Cost"].sum()
    tot_net = g["Net_Sales"].sum()
    tot_pl = g["PL"].sum()
    raw_tot_age = df["Age (In Days)"].mean() if len(df) else 0.0
    total_row = pd.DataFrame([{
        group_col: "GRAND TOTAL",
        "Pcs": g["Pcs"].sum(),
        "Cts": tot_cts,
        "Cost": tot_cost,
        "Net_Sales": tot_net,
        "PL": tot_pl,
        "Avg_Age": 0 if pd.isna(raw_tot_age) else abs(round(raw_tot_age)),
        "Avg $/Ct": tot_net / tot_cts if tot_cts > 0 else 0.0,
        "P/L %": (tot_pl / tot_cost) * 100 if tot_cost > 0 else 0.0,
    }])
    return pd.concat([g, total_row], ignore_index=True)


@st.cache_data(ttl=300, show_spinner=False)
def export_excel(summary_df, sheet_name="Summary"):
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="xlsxwriter") as writer:
        summary_df.to_excel(writer, index=False, sheet_name=sheet_name)
        wb = writer.book
        ws = writer.sheets[sheet_name]
        ws.freeze_panes(1, 0)
        ws.set_row(0, 26)
        hdr_fmt = wb.add_format({
            "bold": True, "bg_color": "#1f2937", "font_color": "#ffffff",
            "border": 1, "align": "center", "valign": "vcenter"
        })
        curr_fmt = wb.add_format({"num_format": "$#,##0.00"})
        dec_fmt = wb.add_format({"num_format": "#,##0.00"})
        pct_fmt = wb.add_format({"num_format": "0.00\"%\""})
        int_fmt = wb.add_format({"num_format": "#,##0"})

        tot_base = {"bold": True, "bg_color": "#e2e8f0", "top": 1, "bottom": 6}
        tot_txt = wb.add_format(tot_base)
        tot_curr = wb.add_format({**tot_base, "num_format": "$#,##0.00"})
        tot_dec = wb.add_format({**tot_base, "num_format": "#,##0.00"})
        tot_pct = wb.add_format({**tot_base, "num_format": "0.00\"%\""})
        tot_int = wb.add_format({**tot_base, "num_format": "#,##0"})

        for col_idx, col_name in enumerate(summary_df.columns):
            ws.write(0, col_idx, col_name, hdr_fmt)
            width = max(len(str(col_name)) + 4, 14)
            if col_name in ["Cost", "Net_Sales", "PL", "Avg $/Ct"]:
                ws.set_column(col_idx, col_idx, width, curr_fmt)
            elif col_name == "Cts":
                ws.set_column(col_idx, col_idx, width, dec_fmt)
            elif col_name == "P/L %":
                ws.set_column(col_idx, col_idx, width, pct_fmt)
            elif col_name in ["Pcs", "Avg_Age"]:
                ws.set_column(col_idx, col_idx, width, int_fmt)
            else:
                ws.set_column(col_idx, col_idx, 24)

        if not summary_df.empty and str(summary_df.iloc[-1, 0]) == "GRAND TOTAL":
            last_row = len(summary_df)
            ws.set_row(last_row, 22)
            for col_idx, col_name in enumerate(summary_df.columns):
                val = summary_df.iloc[-1, col_idx]
                if col_name in ["Cost", "Net_Sales", "PL", "Avg $/Ct"]:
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


def get_year_monthly_df(df_src, year_val, month_order_key):
    """Aggregate monthly Net Sales & P/L by exact (Calendar Year, Month) so Oct '25 & Oct '26 never mix."""
    d = df_src[df_src["Year"].astype(str) == str(year_val)].copy()
    dt = pd.to_datetime(d["Inv Date"], errors="coerce")
    m_num = dt.dt.month
    c_yr = dt.dt.year

    if m_num.isna().any() and "Month" in d.columns:
        fallback_m = d["Month"].astype(str).str[:3].str.lower().map(MONTH_ABBR_TO_NUM)
        m_num = m_num.fillna(fallback_m)
    if c_yr.isna().any() and "Month" in d.columns:
        ext_yr = d["Month"].astype(str).str.extract(r"(20\d{2}|'\d{2})", expand=False)
        ext_yr = ext_yr.str.replace("'", "20", regex=False)
        c_yr = c_yr.fillna(pd.to_numeric(ext_yr, errors="coerce"))

    d["M_Num"] = m_num
    d["Cal_Yr"] = c_yr
    d = d.dropna(subset=["M_Num", "Cal_Yr"]).copy()
    d["M_Num"] = d["M_Num"].astype(int)
    d["Cal_Yr"] = d["Cal_Yr"].astype(int)

    grp = d.groupby(["Cal_Yr", "M_Num"], as_index=False).agg(
        Net_Sales=("Final Net Amount$", "sum"),
        PL=("P/L Amount$", "sum"),
        Cost=("Cost Amount$", "sum"),
    )

    order = MONTH_ORDERS[month_order_key]
    start_m = order[0]

    if not grp.empty:
        yr_match = pd.Series([str(year_val)]).str.extract(r"^(20\d{2})", expand=False).iloc[0]
        if pd.notna(yr_match):
            base_yr = int(yr_match)
        else:
            min_row = grp.sort_values(["Cal_Yr", "M_Num"]).iloc[0]
            base_yr = int(min_row["Cal_Yr"]) if int(min_row["M_Num"]) >= start_m else int(min_row["Cal_Yr"]) - 1

        cycle_rows = []
        for idx, m in enumerate(order):
            yr = base_yr if (start_m == 1 or m >= start_m) else base_yr + 1
            cycle_rows.append({"Cal_Yr": yr, "M_Num": m, "Seq_Idx": idx})
        base = pd.DataFrame(cycle_rows)

        extra = grp.merge(base[["Cal_Yr", "M_Num"]], on=["Cal_Yr", "M_Num"], how="left", indicator=True)
        extra = extra[extra["_merge"] == "left_only"][["Cal_Yr", "M_Num"]].sort_values(["Cal_Yr", "M_Num"])
        if not extra.empty:
            extra["Seq_Idx"] = range(len(base), len(base) + len(extra))
            base = pd.concat([base, extra], ignore_index=True)
    else:
        base = pd.DataFrame({
            "Cal_Yr": [0] * len(order),
            "M_Num": order,
            "Seq_Idx": range(len(order))
        })

    out = base.merge(grp, on=["Cal_Yr", "M_Num"], how="left").fillna({"Net_Sales": 0.0, "PL": 0.0, "Cost": 0.0})
    out["Month_Only"] = out["M_Num"].map(MONTH_NAMES)
    out["Month_Lbl"] = out.apply(
        lambda r: f"{MONTH_NAMES[int(r['M_Num'])]} '{str(int(r['Cal_Yr']))[-2:]}" if int(r["Cal_Yr"]) > 0 else MONTH_NAMES[int(r["M_Num"])],
        axis=1
    )
    out["PL_Pct"] = np.where(out["Cost"] > 0, (out["PL"] / out["Cost"]) * 100, 0.0)
    return out.sort_values("Seq_Idx").reset_index(drop=True)


def make_yoy_chart(m_df, title_text, bar_color="#3b82f6", line_color="#16a34a", y1_max=None, y2_bounds=None):
    pl_plot = np.where((m_df["Net_Sales"] == 0) & (m_df["PL"] == 0), np.nan, m_df["PL"])
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=m_df["Month_Lbl"],
        y=m_df["Net_Sales"],
        name="Net Sales ($)",
        marker_color=bar_color,
        hovertemplate="%{x}<br>Net Sales: $%{y:,.2f}<extra></extra>"
    ))
    fig.add_trace(go.Scatter(
        x=m_df["Month_Lbl"],
        y=pl_plot,
        name="P/L ($)",
        yaxis="y2",
        mode="lines+markers",
        line=dict(color=line_color, width=3),
        hovertemplate="%{x}<br>P/L: $%{y:,.2f}<extra></extra>"
    ))
    y1_cfg = dict(title="Net Sales ($)", range=[0, y1_max]) if (y1_max and y1_max > 0) else dict(title="Net Sales ($)")
    y2_cfg = dict(title="P/L ($)", overlaying="y", side="right")
    if y2_bounds and y2_bounds[0] < y2_bounds[1]:
        y2_cfg["range"] = list(y2_bounds)

    fig.update_layout(
        title=dict(text=title_text, x=0.5, xanchor="center"),
        height=320,
        margin=dict(t=60, b=30, l=50, r=50),
        xaxis=dict(type="category"),
        yaxis=y1_cfg,
        yaxis2=y2_cfg,
        legend=dict(orientation="h", x=0.5, xanchor="center", y=1.15)
    )
    return fig


# --- Header & Load Data ---
st.markdown(
    '<div class="header-wrap">'
    '<svg class="app-logo" width="42" height="42" viewBox="0 0 40 40" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<defs><linearGradient id="sarGrad" x1="0" y1="0" x2="40" y2="40" gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#16a34a"/><stop offset="100%" stop-color="#2563eb"/>'
    '</linearGradient></defs>'
    '<rect x="2" y="2" width="36" height="36" rx="10" fill="url(#sarGrad)"/>'
    '<rect x="2.75" y="2.75" width="34.5" height="34.5" rx="9.25" stroke="white" stroke-opacity="0.24" stroke-width="1.5"/>'
    '<rect x="10" y="21" width="4" height="9" rx="1.5" fill="white" fill-opacity="0.85"/>'
    '<rect x="16.5" y="16.5" width="4" height="13.5" rx="1.5" fill="white" fill-opacity="0.92"/>'
    '<rect x="23" y="12" width="4" height="18" rx="1.5" fill="white"/>'
    '<path d="M10 17L16.5 13L22 14.5L30 8.5" stroke="#bbf7d0" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'
    '<path d="M26.2 8.2H30.3V12.3" stroke="#bbf7d0" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'
    '</svg>'
    '<span class="main-title">Sales Analytics &amp; Reports</span>'
    '</div>',
    unsafe_allow_html=True,
)
df_db, db_sha, has_year_col = load_db()

if not df_db.empty and not has_year_col:
    st.info("The `Year` column is not yet saved in the current DB. Please re-upload your file in the **Upload & GitHub DB** tab to save it.")

# --- Sidebar: Year Comparison at Very Top, followed by Filters ---
enable_yoy = False
year_1, year_2 = None, None
month_order_key = "Oct–Sep"
sync_yaxis = True

if not df_db.empty:
    # 1. Year Comparison (Top of Sidebar)
    st.sidebar.subheader("📅 Year Comparison")
    enable_yoy = st.sidebar.toggle("Month-wise Year Comparison", value=False, key="sb_enable_yoy")
    if enable_yoy:
        avail_years = sorted([y for y in df_db["Year"].dropna().unique().tolist() if y != "Unknown"])
        if avail_years:
            year_1 = st.sidebar.selectbox("Year 1 (Top)", avail_years, index=0, key="sb_year_1")
            year_2 = st.sidebar.selectbox("Year 2 (Bottom)", avail_years, index=len(avail_years) - 1, key="sb_year_2")
            default_idx = 0 if any("-" in str(y) for y in avail_years) else 2
            month_order_key = st.sidebar.selectbox("Month Sequence", list(MONTH_ORDERS.keys()), index=default_idx, key="sb_month_seq")
            sync_yaxis = st.sidebar.checkbox("Sync Y-Axis Scale", value=True, key="sb_sync_yaxis")
        else:
            st.sidebar.warning("No valid values found in `Year` column.")

    st.sidebar.markdown("---")

    # 2. Filters
    st.sidebar.header("Filters")
    valid_dates = df_db["Inv Date"].dropna()
    date_range = []
    if not valid_dates.empty:
        min_d, max_d = valid_dates.min().date(), valid_dates.max().date()
        date_range = st.sidebar.date_input("Invoice Date Range", [min_d, max_d], key="sb_date_range")

    color_rank = {c: i for i, c in enumerate(["D", "E", "F", "G", "H", "I", "J", "K", "L", "M", "N", "O", "P", "Q", "R", "S", "T", "U", "V", "W", "X", "Y", "Z", "Fancy Color"])}
    clarity_rank = {c: i for i, c in enumerate(["FL", "IF", "VVS1", "VVS2", "VS1", "VS2", "SI1", "SI2", "I1", "I2", "I3"])}

    def _size_key(val):
        s = str(val).strip()
        try:
            return (0, float(s.split("-")[0].strip()))
        except Exception:
            return (1, s)

    sel_year = st.sidebar.multiselect("Year", sorted(df_db["Year"].unique()), key="sb_year")
    sel_handler = st.sidebar.multiselect("Handler", sorted(df_db["Handler"].unique()), key="sb_handler")
    sel_shape = st.sidebar.multiselect("Shape Type", sorted(df_db["Shape Type"].unique()), key="sb_shape")
    sel_size = st.sidebar.multiselect("Size", sorted(df_db["Size"].unique(), key=_size_key), key="sb_size")
    sel_color = st.sidebar.multiselect("Color", sorted(df_db["Color"].unique(), key=lambda x: (color_rank.get(str(x), 999), str(x))), key="sb_color")
    sel_clarity = st.sidebar.multiselect("Clarity", sorted(df_db["Clarity"].unique(), key=lambda x: (clarity_rank.get(str(x), 999), str(x))), key="sb_clarity")
    sel_country = st.sidebar.multiselect("Customer Country", sorted(df_db["Customer Country"].unique()), key="sb_country")
    sel_sp = st.sidebar.multiselect("Sales Person", sorted(df_db["Sales Person"].unique()), key="sb_sp")

    comp_df = df_db.copy()
    if sel_handler:
        comp_df = comp_df[comp_df["Handler"].isin(sel_handler)]
    if sel_shape:
        comp_df = comp_df[comp_df["Shape Type"].isin(sel_shape)]
    if sel_size:
        comp_df = comp_df[comp_df["Size"].isin(sel_size)]
    if sel_color:
        comp_df = comp_df[comp_df["Color"].isin(sel_color)]
    if sel_clarity:
        comp_df = comp_df[comp_df["Clarity"].isin(sel_clarity)]
    if sel_country:
        comp_df = comp_df[comp_df["Customer Country"].isin(sel_country)]
    if sel_sp:
        comp_df = comp_df[comp_df["Sales Person"].isin(sel_sp)]

    f_df = comp_df.copy()
    if sel_year:
        f_df = f_df[f_df["Year"].isin(sel_year)]
    if len(date_range) == 2:
        f_df = f_df[(f_df["Inv Date"].dt.date >= date_range[0]) & (f_df["Inv Date"].dt.date <= date_range[1])]
else:
    f_df = df_db
    comp_df = df_db

tab1, tab2, tab3 = st.tabs(["📊 Executive Dashboard", "📑 Pivot Reports & Age Analysis", "☁️ Upload & GitHub DB"])

# --- TAB 1: DASHBOARD ---
with tab1:
    if f_df.empty:
        st.info("No data available yet. Upload your Sales Excel file in the 'Upload & GitHub DB' tab.")
    else:
        tot_pcs = f_df["Pcs"].sum()
        tot_cts = f_df["Cts"].sum()
        tot_cost = f_df["Cost Amount$"].sum()
        tot_net = f_df["Final Net Amount$"].sum()
        tot_pl = f_df["P/L Amount$"].sum()
        pl_pct = (tot_pl / tot_cost * 100) if tot_cost > 0 else 0.0
        raw_age = f_df["Age (In Days)"].mean()
        avg_age = 0 if pd.isna(raw_age) else abs(round(raw_age))

        pl_icon = "📈" if tot_pl >= 0 else "📉"
        render_kpi_row([
            {"title": "💠 Stones (Pcs)", "value": f"{tot_pcs:,.0f}"},
            {"title": "⚖️ Total Cts", "value": f"{tot_cts:,.2f}"},
            {"title": "🏷️ Cost Amount", "value": f"${tot_cost:,.2f}"},
            {"title": "💰 Final Net Sales", "value": f"${tot_net:,.2f}"},
            {"title": f"{pl_icon} P/L Amount", "value": f"${tot_pl:,.2f}", "delta": f"{pl_pct:+.2f}%", "is_positive": pl_pct >= 0},
            {"title": "⏳ Avg Age", "value": f"≈ {avg_age:,} Days"},
        ])

        st.markdown("---")
        if enable_yoy and year_1 is not None and year_2 is not None:
            y1_df = get_year_monthly_df(comp_df, year_1, month_order_key)
            y2_df = get_year_monthly_df(comp_df, year_2, month_order_key)

            y1_max, y2_bounds = None, None
            if sync_yaxis:
                y1_max = max(y1_df["Net_Sales"].max(), y2_df["Net_Sales"].max()) * 1.15
                all_pl = pd.concat([y1_df["PL"], y2_df["PL"]])
                y2_min = min(all_pl.min(), 0) * 1.15
                y2_max = max(all_pl.max(), 0) * 1.15
                if y2_min < y2_max:
                    y2_bounds = (y2_min, y2_max)

            t1 = f"Year 1: {year_1} — Net Sales: ${y1_df['Net_Sales'].sum():,.2f} | P/L: ${y1_df['PL'].sum():,.2f}"
            t2 = f"Year 2: {year_2} — Net Sales: ${y2_df['Net_Sales'].sum():,.2f} | P/L: ${y2_df['PL'].sum():,.2f}"

            st.plotly_chart(
                make_yoy_chart(y1_df, t1, bar_color="#3b82f6", line_color="#16a34a", y1_max=y1_max, y2_bounds=y2_bounds),
                use_container_width=True,
                theme="streamlit"
            )
            st.plotly_chart(
                make_yoy_chart(y2_df, t2, bar_color="#0ea5e9", line_color="#16a34a", y1_max=y1_max, y2_bounds=y2_bounds),
                use_container_width=True,
                theme="streamlit"
            )

            with st.expander(f"📋 Month-wise Variance Table ({year_1} vs {year_2})", expanded=False):
                m_cmp = pd.merge(
                    y1_df[["Seq_Idx", "Month_Only", "Net_Sales", "PL"]],
                    y2_df[["Seq_Idx", "Month_Only", "Net_Sales", "PL"]],
                    on="Seq_Idx",
                    how="outer",
                    suffixes=("_1", "_2")
                ).sort_values("Seq_Idx").fillna({"Net_Sales_1": 0.0, "PL_1": 0.0, "Net_Sales_2": 0.0, "PL_2": 0.0})

                cmp_tbl = pd.DataFrame({
                    "Month": m_cmp["Month_Only_1"].fillna(m_cmp["Month_Only_2"]),
                    f"{year_1} Sales": m_cmp["Net_Sales_1"],
                    f"{year_2} Sales": m_cmp["Net_Sales_2"],
                    "Sales Diff $": m_cmp["Net_Sales_2"] - m_cmp["Net_Sales_1"],
                    "Sales Diff %": np.where(m_cmp["Net_Sales_1"] > 0, ((m_cmp["Net_Sales_2"] - m_cmp["Net_Sales_1"]) / m_cmp["Net_Sales_1"]) * 100, 0.0),
                    f"{year_1} P/L": m_cmp["PL_1"],
                    f"{year_2} P/L": m_cmp["PL_2"],
                    "P/L Diff $": m_cmp["PL_2"] - m_cmp["PL_1"],
                })
                st.dataframe(
                    cmp_tbl.style.format({
                        f"{year_1} Sales": "${:,.2f}",
                        f"{year_2} Sales": "${:,.2f}",
                        "Sales Diff $": "${:+,.2f}",
                        "Sales Diff %": "{:+.2f}%",
                        f"{year_1} P/L": "${:,.2f}",
                        f"{year_2} P/L": "${:,.2f}",
                        "P/L Diff $": "${:+,.2f}",
                    }).map(style_pl, subset=["Sales Diff $", "Sales Diff %", "P/L Diff $"]),
                    use_container_width=True,
                    hide_index=True
                )
        else:
            m_df = f_df.dropna(subset=["Inv Date"]).copy()
            if not m_df.empty:
                m_df["YearMonth"] = m_df["Inv Date"].dt.to_period("M").astype(str)
                m_grp = m_df.groupby("YearMonth", as_index=False).agg(
                    Net_Sales=("Final Net Amount$", "sum"),
                    PL=("P/L Amount$", "sum")
                )
                fig_m = go.Figure()
                fig_m.add_trace(go.Bar(x=m_grp["YearMonth"], y=m_grp["Net_Sales"], name="Net Sales ($)", marker_color="#3b82f6"))
                fig_m.add_trace(go.Scatter(x=m_grp["YearMonth"], y=m_grp["PL"], name="P/L ($)", yaxis="y2", line=dict(color="#16a34a", width=3)))
                fig_m.update_layout(
                    title=dict(text="Monthly Net Sales vs P/L Trend", x=0.5, xanchor="center"),
                    height=380,
                    yaxis=dict(title="Net Sales ($)"),
                    yaxis2=dict(title="P/L ($)", overlaying="y", side="right"),
                    legend=dict(orientation="h", x=0.5, xanchor="center", y=1.12)
                )
                st.plotly_chart(fig_m, use_container_width=True, theme="streamlit")

        col_l, col_r = st.columns(2)
        with col_l:
            h_grp = f_df.groupby("Handler", as_index=False)["Final Net Amount$"].sum().sort_values("Final Net Amount$")
            fig_h = px.bar(h_grp, x="Final Net Amount$", y="Handler", orientation="h", title="Net Sales by Handler")
            fig_h.update_layout(title_x=0.5, title_xanchor="center")
            st.plotly_chart(fig_h, use_container_width=True, theme="streamlit")

        with col_r:
            c_grp = f_df.groupby("Customer Country", as_index=False)["Final Net Amount$"].sum().nlargest(10, "Final Net Amount$").sort_values("Final Net Amount$")
            fig_c = px.bar(c_grp, x="Final Net Amount$", y="Customer Country", orientation="h", title="Top 10 Countries by Net Sales", color_discrete_sequence=["#10b981"])
            fig_c.update_layout(title_x=0.5, title_xanchor="center")
            st.plotly_chart(fig_c, use_container_width=True, theme="streamlit")

        col_l2, col_r2 = st.columns(2)
        with col_l2:
            sp_grp = f_df.groupby("Sales Person", as_index=False)["Final Net Amount$"].sum().nlargest(10, "Final Net Amount$").sort_values("Final Net Amount$")
            fig_sp = px.bar(sp_grp, x="Final Net Amount$", y="Sales Person", orientation="h", title="Top 10 Sales Persons", color_discrete_sequence=["#f59e0b"])
            fig_sp.update_layout(title_x=0.5, title_xanchor="center")
            st.plotly_chart(fig_sp, use_container_width=True, theme="streamlit")

        with col_r2:
            src_grp = (
                f_df.groupby("Source", as_index=False)["Final Net Amount$"]
                .sum()
                .sort_values("Final Net Amount$", ascending=False)
                .reset_index(drop=True)
            )
            palette = px.colors.qualitative.Plotly
            slice_colors = [palette[i % len(palette)] for i in range(len(src_grp))]
            tot_src = src_grp["Final Net Amount$"].sum()
            pcts = (src_grp["Final Net Amount$"] / tot_src * 100) if tot_src > 0 else [0] * len(src_grp)

            text_labels = []
            for p, c in zip(pcts, slice_colors):
                p_str = f"{p:.1f}%" if p >= 10 else (f"{p:.2f}%" if p >= 0.1 else f"{p:.4f}%")
                if p >= 5:
                    text_labels.append(p_str)
                else:
                    text_labels.append(f'<span style="color:{c};font-weight:700;">{p_str}</span>')

            fig_src = go.Figure(
                go.Pie(
                    labels=src_grp["Source"],
                    values=src_grp["Final Net Amount$"],
                    text=text_labels,
                    textinfo="text",
                    hovertemplate="%{label}<br>Net Sales: $%{value:,.2f}<br>Share: %{percent}<extra></extra>",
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
                title=dict(text="Sales Mix by Source", x=0.5, xanchor="center"),
                height=430,
                margin=dict(t=70, b=55, l=20, r=20),
            )
            st.plotly_chart(fig_src, use_container_width=True, theme="streamlit")

# --- TAB 2: PIVOT REPORTS & AGE ANALYSIS ---
with tab2:
    if f_df.empty:
        st.info("No data available.")
    else:
        dim = st.selectbox(
            "Select Report Dimension",
            ["Year", "Handler", "Month", "Size Group", "Size", "Shape Type", "Color", "Clarity", "Customer Country", "Sales Person", "Customer Name", "Sales Type", "Source"],
            key="tab2_dim"
        )
        rep_df = build_summary(f_df, dim)
        fmt_dict = {
            "Pcs": "{:,.0f}",
            "Cts": "{:,.2f}",
            "Cost": "${:,.2f}",
            "Net_Sales": "${:,.2f}",
            "PL": "${:,.2f}",
            "Avg_Age": "{:,.0f}",
            "Avg $/Ct": "${:,.2f}",
            "P/L %": "{:+.2f}%"
        }
        st.dataframe(
            style_summary_table(rep_df, fmt_dict),
            use_container_width=True,
            hide_index=True,
            height=420
        )

        st.download_button(
            f"⬇️ Download {dim} Report (.xlsx)",
            data=export_excel(rep_df, sheet_name=dim[:31]),
            file_name=f"Sales_Report_{dim.replace(' ', '_')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

        st.markdown("---")
        st.subheader("Inventory Age Bucket Analysis")
        age_df = f_df.copy()
        bins = [-1, 30, 60, 90, 180, 365, 999999]
        labels = ["0-30 Days", "31-60 Days", "61-90 Days", "91-180 Days", "181-365 Days", "365+ Days"]
        age_df["Age Bucket"] = pd.cut(age_df["Age (In Days)"], bins=bins, labels=labels).astype(str)
        age_rep = build_summary(age_df, "Age Bucket")

        rows_only = age_rep[age_rep["Age Bucket"] != "GRAND TOTAL"].copy()
        total_only = age_rep[age_rep["Age Bucket"] == "GRAND TOTAL"].copy()
        rows_only["Age Bucket"] = pd.Categorical(rows_only["Age Bucket"], categories=labels, ordered=True)
        rows_only = rows_only.sort_values("Age Bucket", ascending=True)
        rows_only["Age Bucket"] = rows_only["Age Bucket"].astype(str)
        age_rep = pd.concat([rows_only, total_only], ignore_index=True)

        st.dataframe(
            style_summary_table(age_rep, fmt_dict),
            use_container_width=True,
            hide_index=True
        )

# --- TAB 3: UPLOAD & GITHUB DB ---
with tab3:
    st.subheader("Append New Sales Data to GitHub DB")
    if not (GH_TOKEN and GH_REPO):
        st.warning("Set `GITHUB_TOKEN` and `GITHUB_REPO` in Streamlit Secrets to enable GitHub persistence.")
    else:
        if st.button("🔌 Test GitHub Connection", key="btn_test_gh"):
            r = requests.get(f"https://api.github.com/repos/{GH_REPO}", headers=gh_headers(), timeout=15)
            if r.status_code == 200:
                info = r.json()
                perms = info.get("permissions", {})
                st.success(f"Connected to `{GH_REPO}` | Default branch: `{info.get('default_branch')}` | Push access: `{perms.get('push')}`")
            else:
                st.error(f"Connection failed ({r.status_code}): {r.text}")

    uploaded = st.file_uploader("Upload Sales Excel (.xlsx) or CSV", type=["xlsx", "csv"], key="uploader_sales")
    if uploaded:
        if uploaded.name.endswith(".csv"):
            new_raw = pd.read_csv(uploaded)
        else:
            xls = pd.ExcelFile(uploaded)
            sheet = "Sales" if "Sales" in xls.sheet_names else xls.sheet_names[0]
            new_raw = pd.read_excel(uploaded, sheet_name=sheet)

        new_df = clean_sales_df(new_raw)
        detected_years = sorted(new_df["Year"].unique().tolist())
        st.success(f"Loaded {len(new_df):,} rows from `{uploaded.name}` | Detected Years: {', '.join(detected_years)}")
        st.dataframe(new_df.head(5), use_container_width=True)

        replace_db = st.checkbox("Replace entire DB (fresh overwrite instead of append)", value=False, key="chk_replace_db")
        btn_lbl = "🔄 Replace & Save to GitHub DB" if replace_db else "🚀 Append & Save to GitHub DB"

        if st.button(btn_lbl, type="primary", key="btn_save_db"):
            with st.spinner("Processing & pushing Parquet to GitHub..."):
                if replace_db or df_db.empty:
                    combined = new_df.copy()
                else:
                    combined = pd.concat([df_db, new_df], ignore_index=True)

                if {"Inv No", "Stone No"}.issubset(combined.columns):
                    combined = combined.drop_duplicates(subset=["Inv No", "Stone No"], keep="last")

                p_buf = io.BytesIO()
                combined.to_parquet(p_buf, index=False, compression="gzip")
                action = "Replace" if replace_db else "Append"
                ok, msg = gh_put_file(DATA_PATH, p_buf.getvalue(), f"{action} {uploaded.name} ({len(new_df)} rows)")
                if not ok:
                    st.error(msg)
                    st.stop()

                log_raw, _ = gh_get_file(LOG_PATH)
                logs = json.loads(log_raw.decode("utf-8")) if log_raw else []
                logs.append({
                    "action": action,
                    "file": uploaded.name,
                    "rows_uploaded": len(new_df),
                    "total_db_rows": len(combined),
                    "years": ", ".join(detected_years),
                    "timestamp": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S")
                })
                ok_log, msg_log = gh_put_file(LOG_PATH, json.dumps(logs, indent=2).encode("utf-8"), f"Log {uploaded.name}")
                if not ok_log:
                    st.warning(f"Data saved, but log failed: {msg_log}")

                st.cache_data.clear()
                st.success(f"Saved! Total DB rows: {len(combined):,}")
                st.rerun()

    @st.cache_data(ttl=300, show_spinner=False)
    def load_upload_log():
        raw, _ = gh_get_file(LOG_PATH)
        return pd.DataFrame(json.loads(raw.decode("utf-8"))) if raw else pd.DataFrame()

    st.markdown("---")
    st.subheader("Upload History Log")
    log_df = load_upload_log()
    if not log_df.empty:
        st.dataframe(log_df, use_container_width=True, hide_index=True)
    else:
        st.caption("No uploads logged yet.")
