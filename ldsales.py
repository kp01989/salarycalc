import gc
import io
import json
import base64
import requests
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Sales Analytics & Reports", page_icon="📊", layout="wide")

# --- Light & Dark Theme Adaptive Styling ---
st.markdown("""
<style>
    [data-testid="stToolbar"],
    [data-testid="stToolbarActions"],
    [data-testid="stMainMenu"],
    [data-testid="stAppDeployButton"],
    [data-testid="stElementToolbar"],
    .modebar,
    .modebar-container,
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

# --- GitHub DB Config ---
try:
    _gh = st.secrets.get("github", {})
    GH_TOKEN = str(_gh.get("token") or st.secrets.get("GITHUB_TOKEN", "")).strip()
    GH_REPO = str(_gh.get("repo") or st.secrets.get("GITHUB_REPO", "")).strip().replace("https://github.com/", "").removesuffix(".git").strip("/")
    GH_BRANCH = str(_gh.get("branch") or st.secrets.get("GITHUB_BRANCH", "main")).strip()
except Exception:
    GH_TOKEN, GH_REPO, GH_BRANCH = "", "", "main"

DATA_PATH = "sales_data.parquet"
LOG_PATH = "upload_log.json"

KEEP_COLS = [
    "Year", "Month", "Inv No", "Inv Date", "Age (In Days)", "Customer Name", "Customer Country",
    "Sales Person", "Stone No", "Lab", "Shape", "Shape Type", "Cts", "Pcs", "Color",
    "Clarity", "Cut_G", "Size Group", "Size", "Cost Amount$", "Invoice Amount$",
    "Final Net Amount$", "P/L Amount$", "Invoice Disc %", "Cost Disc %",
    "Sales Type", "Source", "Handler", "Handlers Type", "Line of Business"
]

READ_COLS = [
    "Year", "Month", "Inv Date", "Age (In Days)", "Customer Name", "Customer Country",
    "Sales Person", "Shape Type", "Cts", "Pcs", "Color", "Clarity", "Size Group",
    "Size", "Cost Amount$", "Final Net Amount$", "P/L Amount$", "Sales Type", "Source", "Handler"
]

CAT_DIMS = [
    "Year", "Handler", "Month", "Size Group", "Size", "Shape Type", "Color", "Clarity",
    "Customer Country", "Sales Person", "Customer Name", "Sales Type", "Source", "Age Bucket"
]

NUM_COLS = [
    "Cts", "Pcs", "Age (In Days)", "Cost Amount$", "Invoice Amount$",
    "Final Net Amount$", "P/L Amount$", "Invoice Disc %", "Cost Disc %"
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


def _size_key(val):
    s = str(val).strip()
    try:
        return (0, float(s.split("-")[0].strip()))
    except Exception:
        return (1, s)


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


def gh_fetch_raw_direct(path):
    """Fast 1-hop raw download from GitHub without extra directory listing call."""
    if not (GH_TOKEN and GH_REPO):
        return None
    url = f"https://api.github.com/repos/{GH_REPO}/contents/{path}?ref={GH_BRANCH}"
    r = requests.get(url, headers=gh_headers(raw=True), timeout=60)
    if r.status_code == 200:
        return r.content
    return None


def gh_get_sha(path):
    """Fetch file SHA via directory listing (only used when writing/updating files)."""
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


def _encode_col(series):
    s = series.fillna("Unknown").astype(str).str.strip()
    cat = pd.Categorical(s)
    return cat.codes.astype(np.int16), cat.categories.tolist()


@st.cache_resource(ttl=86400, show_spinner="Loading Sales DB...")
def load_columnar_store():
    """
    Stores up to 10 Lakh+ rows in ~70 MB RAM as compact NumPy arrays (int16 codes + float arrays).
    Enables ~50 ms vectorized filtering and np.bincount aggregations with minimal memory usage.
    """
    raw = gh_fetch_raw_direct(DATA_PATH)
    if raw is None:
        return None

    buf = io.BytesIO(raw)
    try:
        df = pd.read_parquet(buf, columns=READ_COLS)
        has_year_col = True
    except Exception:
        buf.seek(0)
        df = pd.read_parquet(buf)
        has_year_col = "Year" in df.columns

    del raw, buf
    gc.collect()

    n_rows = len(df)
    if n_rows == 0:
        return {"n": 0, "has_year_col": has_year_col}

    for col in READ_COLS:
        if col not in df.columns:
            if col == "Pcs":
                df[col] = 1.0
            elif col in ("Cts", "Age (In Days)", "Cost Amount$", "Final Net Amount$", "P/L Amount$"):
                df[col] = 0.0
            elif col == "Inv Date":
                df[col] = pd.NaT
            elif col == "Year":
                df[col] = np.nan
            else:
                df[col] = "Unknown"

    dt = pd.to_datetime(df["Inv Date"], errors="coerce")
    valid_dt = dt.dropna()
    min_d = valid_dt.min().date() if not valid_dt.empty else None
    max_d = valid_dt.max().date() if not valid_dt.empty else None

    date_int = np.full(n_rows, -2147483648, dtype=np.int32)
    valid_mask = dt.notna().to_numpy()
    date_int[valid_mask] = dt.loc[valid_mask].values.astype("datetime64[D]").astype(np.int32)

    ym_series = dt.dt.strftime("%Y-%m").fillna("Unknown")
    ym_codes, ym_uniques = _encode_col(ym_series)

    m_num = dt.dt.month
    c_yr = dt.dt.year
    if m_num.isna().any():
        m_num = m_num.fillna(df["Month"].astype(str).str[:3].str.lower().map(MONTH_ABBR_TO_NUM))
    if c_yr.isna().any():
        ext_yr = df["Month"].astype(str).str.extract(r"(20\d{2}|'\d{2})", expand=False).str.replace("'", "20", regex=False)
        c_yr = c_yr.fillna(pd.to_numeric(ext_yr, errors="coerce"))
    m_arr = m_num.fillna(-1).to_numpy(dtype=np.int16)
    yr_arr = c_yr.fillna(-1).to_numpy(dtype=np.int16)

    df["Year"] = normalize_year_series(df)

    age_num = pd.to_numeric(df["Age (In Days)"], errors="coerce")
    age_sum = age_num.fillna(0.0).to_numpy(dtype=np.float32)
    age_cnt = age_num.notna().to_numpy(dtype=np.int32)
    df["Age Bucket"] = pd.cut(age_num, bins=AGE_BINS, labels=AGE_LABELS).astype(str).replace("nan", "Unknown")

    codes = {"_YearMonth": ym_codes}
    uniques = {"_YearMonth": ym_uniques}
    code_maps = {}

    for col in CAT_DIMS:
        c_arr, u_list = _encode_col(df[col])
        codes[col] = c_arr
        uniques[col] = u_list
        code_maps[col] = {val: idx for idx, val in enumerate(u_list)}

    m_codes_all = codes["Month"]
    month_sort_order = {}
    for idx_u, m_str in enumerate(uniques["Month"]):
        mask_u = (m_codes_all == idx_u) & (date_int > -2147483648)
        month_sort_order[m_str] = int(date_int[mask_u].min()) if mask_u.any() else 999999999

    pcs = pd.to_numeric(df["Pcs"], errors="coerce").fillna(0.0).to_numpy(dtype=np.float32)
    cts = pd.to_numeric(df["Cts"], errors="coerce").fillna(0.0).to_numpy(dtype=np.float32)
    cost = pd.to_numeric(df["Cost Amount$"], errors="coerce").fillna(0.0).to_numpy(dtype=np.float64)
    net = pd.to_numeric(df["Final Net Amount$"], errors="coerce").fillna(0.0).to_numpy(dtype=np.float64)
    pl = pd.to_numeric(df["P/L Amount$"], errors="coerce").fillna(0.0).to_numpy(dtype=np.float64)

    del df
    gc.collect()

    opts = {
        "min_d": min_d,
        "max_d": max_d,
        "Year": sorted(uniques["Year"]),
        "Handler": sorted(uniques["Handler"]),
        "Shape Type": sorted(uniques["Shape Type"]),
        "Size": sorted(uniques["Size"], key=_size_key),
        "Color": sorted(uniques["Color"], key=lambda x: (COLOR_RANK.get(str(x), 999), str(x))),
        "Clarity": sorted(uniques["Clarity"], key=lambda x: (CLARITY_RANK.get(str(x), 999), str(x))),
        "Customer Country": sorted(uniques["Customer Country"]),
        "Sales Person": sorted(uniques["Sales Person"]),
    }

    return {
        "n": n_rows,
        "has_year_col": has_year_col,
        "date_int": date_int,
        "m_arr": m_arr,
        "yr_arr": yr_arr,
        "codes": codes,
        "uniques": uniques,
        "code_maps": code_maps,
        "month_sort_order": month_sort_order,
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


def build_summary_fast(store, idx, group_col):
    """Instant C-speed aggregation via np.bincount even on 10 Lakh+ rows."""
    u_list = store["uniques"][group_col]
    n_cats = len(u_list)
    c_sub = store["codes"][group_col][idx]

    pcs_arr = np.bincount(c_sub, weights=store["pcs"][idx], minlength=n_cats)
    cts_arr = np.bincount(c_sub, weights=store["cts"][idx], minlength=n_cats)
    cost_arr = np.bincount(c_sub, weights=store["cost"][idx], minlength=n_cats)
    net_arr = np.bincount(c_sub, weights=store["net"][idx], minlength=n_cats)
    pl_arr = np.bincount(c_sub, weights=store["pl"][idx], minlength=n_cats)
    age_sum_arr = np.bincount(c_sub, weights=store["age_sum"][idx], minlength=n_cats)
    age_cnt_arr = np.bincount(c_sub, weights=store["age_cnt"][idx], minlength=n_cats)

    active = (pcs_arr > 0) | (net_arr != 0) | (cost_arr != 0)
    g = pd.DataFrame({
        group_col: np.array(u_list, dtype=object)[active],
        "Pcs": pcs_arr[active],
        "Cts": cts_arr[active],
        "Cost": cost_arr[active],
        "Net_Sales": net_arr[active],
        "PL": pl_arr[active],
        "Avg_Age": np.where(age_cnt_arr[active] > 0, np.abs(np.round(age_sum_arr[active] / age_cnt_arr[active])), 0.0),
    })
    g["Avg $/Ct"] = np.where(g["Cts"] > 0, g["Net_Sales"] / g["Cts"], 0.0)
    g["P/L %"] = np.where(g["Cost"] > 0, (g["PL"] / g["Cost"]) * 100, 0.0)
    g = g.sort_values("Net_Sales", ascending=False)

    tot_cts = float(g["Cts"].sum())
    tot_cost = float(g["Cost"].sum())
    tot_net = float(g["Net_Sales"].sum())
    tot_pl = float(g["PL"].sum())
    tot_age_s = float(age_sum_arr.sum())
    tot_age_c = float(age_cnt_arr.sum())
    tot_avg_age = abs(round(tot_age_s / tot_age_c)) if tot_age_c > 0 else 0

    total_row = pd.DataFrame([{
        group_col: "GRAND TOTAL",
        "Pcs": float(g["Pcs"].sum()),
        "Cts": tot_cts,
        "Cost": tot_cost,
        "Net_Sales": tot_net,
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
        hdr_fmt = wb.add_format({
            "bold": True, "bg_color": "#1f2937", "font_color": "#ffffff",
            "border": 1, "align": "center", "valign": "vcenter"
        })
        curr_fmt = wb.add_format({"num_format": "$#,##0.00"})
        dec_fmt = wb.add_format({"num_format": "#,##0.00"})
        pct_fmt = wb.add_format({"num_format": '0.00"%"'})
        int_fmt = wb.add_format({"num_format": "#,##0"})

        tot_base = {"bold": True, "bg_color": "#e2e8f0", "top": 1, "bottom": 6}
        tot_txt = wb.add_format(tot_base)
        tot_curr = wb.add_format({**tot_base, "num_format": "$#,##0.00"})
        tot_dec = wb.add_format({**tot_base, "num_format": "#,##0.00"})
        tot_pct = wb.add_format({**tot_base, "num_format": '0.00"%"'})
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


def get_year_monthly_fast(store, idx_attr, year_val, month_order_key):
    """Aggregate monthly Net Sales & P/L by exact (Calendar Year, Month) using NumPy indexing."""
    yr_code = store["code_maps"]["Year"].get(str(year_val), -1)
    y_codes = store["codes"]["Year"][idx_attr]
    m_sub = store["m_arr"][idx_attr]
    cy_sub = store["yr_arr"][idx_attr]

    valid = (y_codes == yr_code) & (m_sub > 0) & (cy_sub > 0)
    sub_idx = idx_attr[valid]

    if len(sub_idx) > 0:
        d = pd.DataFrame({
            "Cal_Yr": store["yr_arr"][sub_idx],
            "M_Num": store["m_arr"][sub_idx],
            "Net_Sales": store["net"][sub_idx],
            "PL": store["pl"][sub_idx],
            "Cost": store["cost"][sub_idx],
        })
        grp = d.groupby(["Cal_Yr", "M_Num"], as_index=False).sum()
    else:
        grp = pd.DataFrame(columns=["Cal_Yr", "M_Num", "Net_Sales", "PL", "Cost"])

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
        for i, m in enumerate(order):
            yr = base_yr if (start_m == 1 or m >= start_m) else base_yr + 1
            cycle_rows.append({"Cal_Yr": yr, "M_Num": m, "Seq_Idx": i})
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
    yr_str = str(year_val).strip()
    out["Month_Lbl"] = [
        f"{MONTH_NAMES[int(m)]}'{yr_str}" if "-" in yr_str else (f"{MONTH_NAMES[int(m)]} '{str(int(y))[-2:]}" if int(y) > 0 else MONTH_NAMES[int(m)])
        for y, m in zip(out["Cal_Yr"], out["M_Num"])
    ]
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
store = load_columnar_store()
has_data = store is not None and store["n"] > 0

if has_data and not store["has_year_col"]:
    st.info("The `Year` column is not yet saved in the current DB. Please re-upload your file in the **Upload & GitHub DB** tab to save it.")

# --- Sidebar: Year Comparison at Very Top, followed by Filters ---
enable_yoy = False
year_1, year_2 = None, None
month_order_key = "Oct–Sep"
sync_yaxis = True
idx_f = np.array([], dtype=np.int64)
idx_attr = np.array([], dtype=np.int64)

if has_data:
    opts = store["opts"]
    n_total = store["n"]

    # 1. Year Comparison (Top of Sidebar)
    st.sidebar.subheader("📅 Year Comparison")
    enable_yoy = st.sidebar.toggle("Month-wise Year Comparison", value=False, key="sb_enable_yoy")
    if enable_yoy:
        avail_years = [y for y in opts["Year"] if y != "Unknown"]
        if avail_years:
            year_1 = st.sidebar.selectbox("Year 1 (Top)", avail_years, index=0, key="sb_year_1")
            year_2 = st.sidebar.selectbox("Year 2 (Bottom)", avail_years, index=len(avail_years) - 1, key="sb_year_2")
            default_idx = 0 if any("-" in str(y) for y in avail_years) else 2
            month_order_key = st.sidebar.selectbox("Month Sequence", list(MONTH_ORDERS.keys()), index=default_idx, key="sb_month_seq")
            sync_yaxis = st.sidebar.checkbox("Sync Y-Axis Scale", value=True, key="sb_sync_yaxis")
        else:
            st.sidebar.warning("No valid values found in `Year` column.")

    st.sidebar.markdown("---")

    # 2. Filters (Pure NumPy int16 boolean masks -> < 5 ms even at 10 Lakh+ rows)
    st.sidebar.header("Filters")
    date_range = []
    if opts["min_d"] is not None and opts["max_d"] is not None:
        date_range = st.sidebar.date_input("Invoice Date Range", [opts["min_d"], opts["max_d"]], key="sb_date_range")

    sel_year = st.sidebar.multiselect("Year", opts["Year"], key="sb_year")
    sel_handler = st.sidebar.multiselect("Handler", opts["Handler"], key="sb_handler")
    sel_shape = st.sidebar.multiselect("Shape Type", opts["Shape Type"], key="sb_shape")
    sel_size = st.sidebar.multiselect("Size", opts["Size"], key="sb_size")
    sel_color = st.sidebar.multiselect("Color", opts["Color"], key="sb_color")
    sel_clarity = st.sidebar.multiselect("Clarity", opts["Clarity"], key="sb_clarity")
    sel_country = st.sidebar.multiselect("Customer Country", opts["Customer Country"], key="sb_country")
    sel_sp = st.sidebar.multiselect("Sales Person", opts["Sales Person"], key="sb_sp")

    mask_attr = np.ones(n_total, dtype=bool)
    for col_name, sel_vals in [
        ("Handler", sel_handler),
        ("Shape Type", sel_shape),
        ("Size", sel_size),
        ("Color", sel_color),
        ("Clarity", sel_clarity),
        ("Customer Country", sel_country),
        ("Sales Person", sel_sp),
    ]:
        if sel_vals:
            cmap = store["code_maps"][col_name]
            target_codes = [cmap[v] for v in sel_vals if v in cmap]
            mask_attr &= np.isin(store["codes"][col_name], target_codes)

    idx_attr = np.flatnonzero(mask_attr)

    mask_f = mask_attr.copy()
    if sel_year:
        ymap = store["code_maps"]["Year"]
        y_codes = [ymap[v] for v in sel_year if v in ymap]
        mask_f &= np.isin(store["codes"]["Year"], y_codes)

    if len(date_range) == 2 and opts["min_d"] is not None:
        if date_range[0] != opts["min_d"] or date_range[1] != opts["max_d"]:
            d0 = np.datetime64(date_range[0], "D").astype(np.int32)
            d1 = np.datetime64(date_range[1], "D").astype(np.int32)
            d_arr = store["date_int"]
            mask_f &= (d_arr >= d0) & (d_arr <= d1)

    idx_f = np.flatnonzero(mask_f)

tab1, tab2, tab3 = st.tabs(["📊 Executive Dashboard", "📑 Pivot Reports & Age Analysis", "☁️ Upload & GitHub DB"])

# --- TAB 1: DASHBOARD ---
with tab1:
    if not has_data or len(idx_f) == 0:
        st.info("No data available yet. Upload your Sales Excel file in the 'Upload & GitHub DB' tab.")
    else:
        tot_pcs = float(store["pcs"][idx_f].sum())
        tot_cts = float(store["cts"][idx_f].sum())
        tot_cost = float(store["cost"][idx_f].sum())
        tot_net = float(store["net"][idx_f].sum())
        tot_pl = float(store["pl"][idx_f].sum())
        pl_pct = (tot_pl / tot_cost * 100) if tot_cost > 0 else 0.0
        age_c = float(store["age_cnt"][idx_f].sum())
        raw_age = (float(store["age_sum"][idx_f].sum()) / age_c) if age_c > 0 else 0.0
        avg_age = abs(round(raw_age))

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
            y1_df = get_year_monthly_fast(store, idx_attr, year_1, month_order_key)
            y2_df = get_year_monthly_fast(store, idx_attr, year_2, month_order_key)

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
            m_uniques = store["uniques"]["Month"]
            m_codes_sub = store["codes"]["Month"][idx_f]
            m_net = np.bincount(m_codes_sub, weights=store["net"][idx_f], minlength=len(m_uniques))
            m_pl = np.bincount(m_codes_sub, weights=store["pl"][idx_f], minlength=len(m_uniques))

            m_grp = pd.DataFrame({
                "Month_Label": m_uniques,
                "Net_Sales": m_net,
                "PL": m_pl,
            })
            m_grp = m_grp[(m_grp["Month_Label"] != "Unknown") & ((m_grp["Net_Sales"] != 0) | (m_grp["PL"] != 0))].copy()
            sort_map = store.get("month_sort_order", {})
            m_grp["_sort"] = m_grp["Month_Label"].map(sort_map).fillna(999999999)
            m_grp = m_grp.sort_values("_sort")

            if not m_grp.empty:
                fig_m = go.Figure()
                fig_m.add_trace(go.Bar(x=m_grp["Month_Label"], y=m_grp["Net_Sales"], name="Net Sales ($)", marker_color="#3b82f6"))
                fig_m.add_trace(go.Scatter(x=m_grp["Month_Label"], y=m_grp["PL"], name="P/L ($)", yaxis="y2", line=dict(color="#16a34a", width=3)))
                fig_m.update_layout(
                    title=dict(text="Monthly Net Sales vs P/L Trend", x=0.5, xanchor="center"),
                    height=380,
                    xaxis=dict(type="category"),
                    yaxis=dict(title="Net Sales ($)"),
                    yaxis2=dict(title="P/L ($)", overlaying="y", side="right"),
                    legend=dict(orientation="h", x=0.5, xanchor="center", y=1.12)
                )
                st.plotly_chart(fig_m, use_container_width=True, theme="streamlit")

        st.markdown("---")
        _, m_mid, _ = st.columns([1.2, 1.6, 1.2])
        with m_mid:
            chart_metric = st.radio(
                "View Breakdown Charts By:",
                ["Net Sales ($)", "Cts", "Pcs"],
                horizontal=True,
                key="dash_chart_metric",
            )

        METRIC_CFG = {
            "Net Sales ($)": {
                "store_key": "net",
                "col_lbl": "Final Net Amount$",
                "short": "Net Sales",
                "bar_hover": "%{y}<br>Net Sales: $%{x:,.2f}<extra></extra>",
                "pie_hover": "%{label}<br>Net Sales: $%{value:,.2f}<br>Share: %{percent}<extra></extra>",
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
        m_cfg = METRIC_CFG[chart_metric]
        m_col = m_cfg["col_lbl"]
        m_short = m_cfg["short"]

        def _dim_chart_df(col_name):
            u_list = store["uniques"][col_name]
            sums = np.bincount(store["codes"][col_name][idx_f], weights=store[m_cfg["store_key"]][idx_f], minlength=len(u_list))
            active = sums != 0
            return pd.DataFrame({col_name: np.array(u_list, dtype=object)[active], m_col: sums[active]})

        col_l, col_r = st.columns(2)
        with col_l:
            h_grp = _dim_chart_df("Handler").sort_values(m_col)
            fig_h = px.bar(h_grp, x=m_col, y="Handler", orientation="h", title=f"{m_short} by Handler")
            fig_h.update_traces(hovertemplate=m_cfg["bar_hover"])
            fig_h.update_layout(title_x=0.5, title_xanchor="center")
            st.plotly_chart(fig_h, use_container_width=True, theme="streamlit")

        with col_r:
            c_grp = _dim_chart_df("Customer Country").nlargest(10, m_col).sort_values(m_col)
            fig_c = px.bar(c_grp, x=m_col, y="Customer Country", orientation="h", title=f"Top 10 Countries by {m_short}", color_discrete_sequence=["#10b981"])
            fig_c.update_traces(hovertemplate=m_cfg["bar_hover"])
            fig_c.update_layout(title_x=0.5, title_xanchor="center")
            st.plotly_chart(fig_c, use_container_width=True, theme="streamlit")

        col_l2, col_r2 = st.columns(2)
        with col_l2:
            sp_grp = _dim_chart_df("Sales Person").nlargest(10, m_col).sort_values(m_col)
            fig_sp = px.bar(sp_grp, x=m_col, y="Sales Person", orientation="h", title=f"Top 10 Sales Persons by {m_short}", color_discrete_sequence=["#f59e0b"])
            fig_sp.update_traces(hovertemplate=m_cfg["bar_hover"])
            fig_sp.update_layout(title_x=0.5, title_xanchor="center")
            st.plotly_chart(fig_sp, use_container_width=True, theme="streamlit")

        with col_r2:
            src_grp = _dim_chart_df("Source").sort_values(m_col, ascending=False).reset_index(drop=True)
            palette = px.colors.qualitative.Plotly
            slice_colors = [palette[i % len(palette)] for i in range(len(src_grp))]
            tot_src = src_grp[m_col].sum()
            pcts = (src_grp[m_col] / tot_src * 100) if tot_src > 0 else [0] * len(src_grp)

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
                    values=src_grp[m_col],
                    text=text_labels,
                    textinfo="text",
                    hovertemplate=m_cfg["pie_hover"],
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
                title=dict(text=f"Sales Mix by Source ({m_short})", x=0.5, xanchor="center"),
                height=430,
                margin=dict(t=70, b=55, l=20, r=20),
            )
            st.plotly_chart(fig_src, use_container_width=True, theme="streamlit")
            
# --- TAB 2: PIVOT REPORTS & AGE ANALYSIS ---
with tab2:
    if not has_data or len(idx_f) == 0:
        st.info("No data available.")
    else:
        dim = st.selectbox(
            "Select Report Dimension",
            ["Year", "Handler", "Month", "Size Group", "Size", "Shape Type", "Color", "Clarity", "Customer Country", "Sales Person", "Customer Name", "Sales Type", "Source"],
            key="tab2_dim"
        )
        rep_df = build_summary_fast(store, idx_f, dim)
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

        if st.session_state.get("tab3_unlocked", False):
            c_exp1, c_exp2 = st.columns([1, 3])
            with c_exp1:
                prep_xlsx = st.button(f"📊 Prepare {dim} Excel", key="btn_prep_xlsx")
            if prep_xlsx:
                with c_exp2:
                    st.download_button(
                        f"⬇️ Download {dim} Report (.xlsx)",
                        data=export_excel(rep_df, sheet_name=dim[:31]),
                        file_name=f"Sales_Report_{dim.replace(' ', '_')}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        key="btn_dl_xlsx"
                    )

        st.markdown("---")
        st.subheader("Inventory Age Bucket Analysis")
        age_rep = build_summary_fast(store, idx_f, "Age Bucket")

        rows_only = age_rep[age_rep["Age Bucket"] != "GRAND TOTAL"].copy()
        total_only = age_rep[age_rep["Age Bucket"] == "GRAND TOTAL"].copy()
        rows_only["Age Bucket"] = pd.Categorical(rows_only["Age Bucket"], categories=AGE_LABELS, ordered=True)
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
    _admin_sec = st.secrets.get("admin", {})
    ADMIN_PASSWORD = str(st.secrets.get("ADMIN_PASSWORD") or _admin_sec.get("password", "")).strip()

    if "tab3_unlocked" not in st.session_state:
        st.session_state["tab3_unlocked"] = False

    if not ADMIN_PASSWORD:
        st.warning("Data management lock rakhva mate Streamlit Secrets ma `ADMIN_PASSWORD` set karo.")
    elif not st.session_state["tab3_unlocked"]:
        _, mid_col, _ = st.columns([1.2, 1.6, 1.2])
        with mid_col:
            with st.container(border=True):
                st.subheader("🔒 Admin Access Required")
                st.caption("Reports badha mate public che. Data upload ke DB update karva password nakho.")
                with st.form("tab3_login_form", clear_on_submit=True):
                    pwd_input = st.text_input("Admin Password", type="password", placeholder="Enter password...")
                    submitted = st.form_submit_button("🔓 Unlock Data Panel", type="primary", use_container_width=True)
                    if submitted:
                        if pwd_input == ADMIN_PASSWORD:
                            st.session_state["tab3_unlocked"] = True
                            st.rerun()
                        else:
                            st.error("Invalid password. Fari try karo.")
    else:
        hdr_l, hdr_r = st.columns([4, 1])
        with hdr_l:
            st.subheader("Append New Sales Data to GitHub DB")
        with hdr_r:
            if st.button("🔒 Lock Tab", use_container_width=True, key="btn_lock_tab3"):
                st.session_state["tab3_unlocked"] = False
                st.rerun()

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
                    if replace_db or not has_data:
                        combined = new_df.copy()
                    else:
                        raw_bytes = gh_fetch_raw_direct(DATA_PATH)
                        if raw_bytes is not None:
                            existing_raw = pd.read_parquet(io.BytesIO(raw_bytes))
                            for c in KEEP_COLS:
                                if c not in existing_raw.columns:
                                    existing_raw[c] = "Unknown"
                            existing_raw = existing_raw[KEEP_COLS]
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
                        "timestamp": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S")
                    })
                    ok_log, msg_log = gh_put_file(LOG_PATH, json.dumps(logs, indent=2).encode("utf-8"), f"Log {uploaded.name}")
                    if not ok_log:
                        st.warning(f"Data saved, but log failed: {msg_log}")

                    st.cache_resource.clear()
                    st.cache_data.clear()
                    st.success(f"Saved! Total DB rows: {len(combined):,}")
                    st.rerun()

        st.markdown("---")
        st.subheader("Upload History Log")
        if st.toggle("📜 Show Upload History Log", value=False, key="tgl_show_log"):
            log_df = load_upload_log_cached()
            if not log_df.empty:
                st.dataframe(log_df, use_container_width=True, hide_index=True)
            else:
                st.caption("No uploads logged yet.")
