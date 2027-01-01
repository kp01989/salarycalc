import streamlit as st
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, date, time, timedelta, timezone
import io, os, json, calendar, hashlib, uuid
from openpyxl.styles import Alignment, PatternFill, Border, Side, Font
from openpyxl.utils import get_column_letter

try:
    import xlsxwriter
    HAS_XLSXWRITER = True
except ImportError:
    HAS_XLSXWRITER = False

try:
    from fpdf import FPDF
    HAS_FPDF = True
except ImportError:
    HAS_FPDF = False

st.set_page_config(page_title="Advanced Attendance & Salary System", layout="wide", page_icon=":material/event_available:")
def _get_page_icon():
    try:
        import numpy as np
        from PIL import Image, ImageDraw
        S = 128
        t = (np.linspace(0, 1, S)[None, :] + np.linspace(0, 1, S)[:, None]) / 2.0
        c0, c1, c2 = np.array([99, 102, 241]), np.array([14, 165, 233]), np.array([16, 185, 129])
        rgb = np.where((t < 0.5)[..., None], c0 + (c1 - c0) * (t * 2)[..., None], c1 + (c2 - c1) * ((t - 0.5) * 2)[..., None]).astype(np.uint8)
        img, mask = Image.new("RGBA", (S, S), (0, 0, 0, 0)), Image.new("L", (S, S), 0)
        ImageDraw.Draw(mask).rounded_rectangle([4, 4, S - 5, S - 5], radius=32, fill=255)
        img.paste(Image.fromarray(rgb, "RGB").convert("RGBA"), (0, 0), mask)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([5, 5, S - 6, S - 6], radius=31, outline=(255, 255, 255, 120), width=3)
        d.rounded_rectangle([26, 36, S - 27, S - 28], radius=12, fill=(255, 255, 255, 45), outline=(255, 255, 255, 255), width=8)
        d.line([(26, 56), (S - 27, 56)], fill=(255, 255, 255, 255), width=7)
        d.line([(46, 24), (46, 42)], fill=(255, 255, 255, 255), width=8)
        d.line([(S - 47, 24), (S - 47, 42)], fill=(255, 255, 255, 255), width=8)
        d.line([(47, 77), (60, 90), (83, 66)], fill=(253, 224, 71, 255), width=11, joint="curve")
        return img.resize((64, 64), Image.LANCZOS)
    except Exception:
        return "🗓️"

st.set_page_config(page_title="Advanced Attendance & Salary System", layout="wide", page_icon=_get_page_icon())

# Modern Colorful Vector Brand Logo & Duotone UI Icons (Retina-sharp, Light/Dark Theme Native)
def _app_logo_svg(size=36):
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 40 40" fill="none" xmlns="http://www.w3.org/2000/svg" '
        f'style="flex-shrink:0;vertical-align:middle;margin-right:14px;transform:translateY(-2px);filter:drop-shadow(0 3px 8px rgba(14,165,233,0.32));">'
        '<defs><linearGradient id="attLogoGrad" x1="0" y1="0" x2="40" y2="40" gradientUnits="userSpaceOnUse">'
        '<stop offset="0%" stop-color="#6366f1"/><stop offset="52%" stop-color="#0ea5e9"/><stop offset="100%" stop-color="#10b981"/></linearGradient></defs>'
        '<rect width="40" height="40" rx="11" fill="url(#attLogoGrad)"/>'
        '<rect x="9.5" y="12" width="21" height="18.5" rx="3.5" fill="rgba(255,255,255,0.14)" stroke="#ffffff" stroke-width="2.1"/>'
        '<path d="M9.5 17.5H30.5" stroke="#ffffff" stroke-width="2"/>'
        '<path d="M15 9.2V13.6M25 9.2V13.6" stroke="#ffffff" stroke-width="2.2" stroke-linecap="round"/>'
        '<path d="M15.6 24L18.6 26.8L24.8 20.6" stroke="#fde047" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>'
        '</svg>'
    )

_SVG_COLOR_ICONS = {
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" fill="rgba(56,189,248,0.22)" stroke="#0ea5e9" stroke-width="2"/><path d="m9 12 2 2 4-4" stroke="#10b981" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/>',
    "lock": '<rect x="4" y="11" width="16" height="10" rx="2.5" fill="rgba(16,185,129,0.2)" stroke="#10b981" stroke-width="2"/><path d="M8 11V7.5a4 4 0 0 1 8 0V11" stroke="#0ea5e9" stroke-width="2" stroke-linecap="round"/><circle cx="12" cy="16" r="1.4" fill="#10b981"/>',
    "key": '<circle cx="7.5" cy="15.5" r="5" fill="rgba(245,158,11,0.22)" stroke="#f59e0b" stroke-width="2"/><path d="m21 3-9.3 9.3M15.5 8.5l2.8 2.8M18.5 5.5l2.5 2.5" stroke="#f97316" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>',
    "bolt": '<polygon points="13 2 3 14 11.5 14 10.5 22 21 10 12.5 10 13 2" fill="#f59e0b" stroke="#ea580c" stroke-width="1.4" stroke-linejoin="round"/>',
    "check": '<circle cx="12" cy="12" r="10" fill="#10b981"/><path d="m8.2 12.3 2.5 2.5 5.2-5.4" stroke="#ffffff" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/>',
}

def _ui_svg(name, size=18):
    inner = _SVG_COLOR_ICONS.get(name, "")
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" '
        f'style="flex-shrink:0;vertical-align:middle;display:inline-block;">{inner}</svg>'
    )

# ==========================================
# 1. CONSTANTS, HTTP SESSION & CORE UTILS
# ==========================================
FIREBASE_URL = "https://attendence-ec921-default-rtdb.firebaseio.com"
STANDARD_IN, STANDARD_OUT, DEFAULT_EMP_PWD = "08:00", "18:00", "123"
ATT_COLUMNS = ["Employee Name", "Date", "Day", "In Time", "Out Time", "Late Hours", "Out Hours", "Total Hours", "OT Hours", "Status"]
MONTH_ORDER = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
MONTH_DICT = {m: i + 1 for i, m in enumerate(MONTH_ORDER)}
MONEY_COLS = ["CTC", "OT Salary", "Net Salary", "In Hand Salary", "LWP", "Food", "Gratuity", "PT", "PF", "ESIC", "Advance", "Bonus", "Difference"]
SAL_COLS = [
    "Date", "Name", "Month", "Year", "CTC", "Working Hrs", "Present Hrs", "Late Hrs", "Out Hrs", "OT Hrs",
    "Final Present Hrs", "Total Pay Hrs", "Opening PL", "PL Used", "PL Balance", "OT Salary", "Net Salary",
    "In Hand Salary", "LWP", "Food", "Gratuity", "PT", "PF", "TDS", "ESIC", "Advance", "Bonus", "Difference"
]

@st.cache_resource
def get_http_session():
    s = requests.Session()
    ad = HTTPAdapter(pool_connections=20, pool_maxsize=20, max_retries=2)
    s.mount("https://", ad)
    s.mount("http://", ad)
    return s

http = get_http_session()

get_ist_now = lambda: datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)
get_ist_today = lambda: get_ist_now().date()
get_sheet_name = lambda d: d.strftime("%b'%Y")
hash_pwd = lambda p: hashlib.sha256(str(p).encode("utf-8")).hexdigest()

def normalize_month_str(v):
    s = str(v).strip()[:3].title()
    return s if s in MONTH_DICT else str(v).strip()

def get_emp_key(name):
    if not name:
        return "Unknown"
    s = str(name)
    for ch in ".#$[]":
        s = s.replace(ch, "")
    return s.strip()

def get_query_param(key):
    try:
        v = st.query_params.get(key)
        return v[0] if isinstance(v, list) and v else (None if isinstance(v, list) else v)
    except Exception:
        return None

def _safe_float(val, default=0.0):
    try:
        return float(default) if (val is None or pd.isna(val) or str(val).strip() == "") else float(val)
    except Exception:
        return float(default)

def _fmt_proper(val):
    if val is None or pd.isna(val):
        return ""
    s = " ".join(str(val).strip().split())
    return s.title() if s else ""

def _fmt_upper(val):
    if val is None or pd.isna(val):
        return ""
    s = " ".join(str(val).strip().split())
    return s.upper() if s else ""

def _raw_to_df(raw):
    if isinstance(raw, dict):
        return pd.DataFrame([v for v in raw.values() if isinstance(v, dict)])
    if isinstance(raw, list):
        return pd.DataFrame([v for v in raw if isinstance(v, dict)])
    return pd.DataFrame()

def _mins_to_hm(m, pad=True):
    m = max(0, int(m))
    h, mn = divmod(m, 60)
    return f"{h:02d}:{mn:02d}" if pad else f"{h}:{mn:02d}"

def parse_time(val):
    s = str(val).strip()
    for fmt in ("%H:%M", "%H:%M:%S"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            pass
    return datetime.strptime("00:00", "%H:%M")

def parse_hm_tuple(val):
    if pd.isna(val) or not str(val).strip():
        return 0, 0
    try:
        parts = str(val).strip().split(":")
        return int(parts[0]), (int(parts[1]) if len(parts) > 1 else 0)
    except Exception:
        return 0, 0

def _sum_col_mins(df, col):
    tot = 0
    for v in df[col]:
        if pd.notna(v) and ":" in str(v):
            h, m = parse_hm_tuple(v)
            tot += h * 60 + m
    return tot

def _parse_sheet_ym(sheet_str):
    try:
        dt = datetime.strptime(str(sheet_str).strip(), "%b'%Y")
        return dt.year, dt.month
    except Exception:
        t = get_ist_today()
        return t.year, t.month

# ==========================================
# 2. FIREBASE AUTH, SESSIONS & HOLIDAYS
# ==========================================
@st.cache_data(ttl=300, show_spinner=False)
def get_all_sheet_names():
    excluded = {"holidays_list", "employee_list", "employee_dict", "profiles", "salary_history", "active_sessions"}
    try:
        r = http.get(f"{FIREBASE_URL}.json?shallow=true", timeout=10)
        if r.status_code == 200 and isinstance(r.json(), dict):
            return [k for k in r.json().keys() if k not in excluded]
    except Exception:
        pass
    out, d = [], get_ist_today().replace(day=1)
    for _ in range(12):
        out.append(d.strftime("%b'%Y"))
        d = d.replace(year=d.year - 1, month=12) if d.month == 1 else d.replace(month=d.month - 1)
    return out

@st.cache_data(ttl=300, show_spinner=False)
def fetch_employee_dict():
    admin_def = {"password": "1234", "details": "Master Admin"}
    try:
        r = http.get(f"{FIREBASE_URL}/employee_dict.json", timeout=10)
        if r.status_code != 200:
            return {"_error": f"Firebase HTTP {r.status_code} (Please check your Database Rules)"}
        data = r.json()
        if isinstance(data, dict) and data:
            data.setdefault("Administrator", admin_def)
            return data
        new_d = {"Administrator": admin_def}
        r_old = http.get(f"{FIREBASE_URL}/employee_list.json", timeout=10)
        if r_old.status_code == 200 and r_old.json():
            raw = r_old.json()
            vals = raw.values() if isinstance(raw, dict) else (raw if isinstance(raw, list) else [])
            for v in {str(x).strip().title() for x in vals if x}:
                if v != "Administrator":
                    new_d[v] = {"password": DEFAULT_EMP_PWD, "details": "", "must_change_pwd": True}
        if len(new_d) > 1:
            save_employee_dict(new_d)
        return new_d
    except Exception as e:
        return {"_error": f"Firebase Connection Error: {e}"}

def save_employee_dict(emp_dict):
    try:
        http.put(f"{FIREBASE_URL}/employee_dict.json", json=emp_dict, timeout=10)
        fetch_employee_dict.clear()
    except Exception:
        pass
    st.session_state.emp_dict = emp_dict
    st.session_state.emp_list = sorted([k for k in emp_dict if k != "Administrator"])

if not st.session_state.get("emp_dict") or "_error" in st.session_state.get("emp_dict", {}):
    fetched = fetch_employee_dict()
    if "_error" in fetched:
        fetch_employee_dict.clear()
        st.error(f"Database Load Error: {fetched['_error']}", icon=":material/error:")
        if st.button("Retry Connection", icon=":material/sync:"):
            st.rerun()
        st.stop()
    st.session_state.emp_dict = fetched
    st.session_state.emp_list = sorted([k for k in fetched if k != "Administrator"])

def create_cloud_session(user_name, role, pwd_plain):
    token = uuid.uuid4().hex
    payload = {"user": user_name, "role": role, "pwd": hash_pwd(pwd_plain), "expires": (get_ist_today() + timedelta(days=30)).isoformat()}
    try:
        http.put(f"{FIREBASE_URL}/active_sessions/{token}.json", json=payload, timeout=10)
        st.query_params["sid"] = token
    except Exception:
        pass
    return token

def delete_cloud_session(token):
    if token:
        try:
            http.delete(f"{FIREBASE_URL}/active_sessions/{requests.utils.quote(str(token))}.json", timeout=10)
        except Exception:
            pass

def update_cloud_session_pwd(token, new_pwd):
    if token:
        try:
            http.patch(f"{FIREBASE_URL}/active_sessions/{requests.utils.quote(str(token))}.json", json={"pwd": hash_pwd(new_pwd)}, timeout=10)
        except Exception:
            pass

def try_restore_cloud_session():
    sid = get_query_param("sid")
    if not sid:
        return None
    try:
        r = http.get(f"{FIREBASE_URL}/active_sessions/{requests.utils.quote(str(sid))}.json", timeout=10)
        if r.status_code == 200 and isinstance(r.json(), dict):
            sd = r.json()
            u, role = sd.get("user"), sd.get("role")
            if u in st.session_state.emp_dict and sd.get("expires", "") >= get_ist_today().isoformat():
                if hash_pwd(st.session_state.emp_dict[u].get("password", DEFAULT_EMP_PWD)) == sd.get("pwd"):
                    return u, role, sid
        delete_cloud_session(sid)
        st.query_params.pop("sid", None)
    except Exception:
        pass
    return None

@st.cache_data(ttl=300, show_spinner=False)
def load_holidays_data():
    try:
        r = http.get(f"{FIREBASE_URL}/holidays_list.json", timeout=10)
        if r.status_code == 200 and r.json():
            return r.json()
    except Exception:
        pass
    return {}

@st.cache_data(ttl=300, show_spinner=False)
def get_flat_holiday_dates():
    flat = {}
    for h in load_holidays_data().values():
        try:
            f_d = datetime.strptime(h['from'], "%d/%m/%Y").date()
            t_d = datetime.strptime(h['to'], "%d/%m/%Y").date()
            for i in range((t_d - f_d).days + 1):
                flat[(f_d + timedelta(days=i)).strftime("%d/%m/%Y")] = h['reason']
        except Exception:
            pass
    return flat

def count_public_holidays_in_month(year_val, month_num):
    cnt = 0
    for d_s in get_flat_holiday_dates():
        try:
            d = datetime.strptime(d_s, "%d/%m/%Y").date()
            if d.year == int(year_val) and d.month == int(month_num) and d.weekday() != 6:
                cnt += 1
        except Exception:
            pass
    return cnt

def save_holidays_data(data):
    try:
        http.put(f"{FIREBASE_URL}/holidays_list.json", json=data, timeout=10)
        load_holidays_data.clear()
        get_flat_holiday_dates.clear()
        st.session_state.cached_holidays = data
    except Exception:
        pass

# ==========================================
# 3. ATTENDANCE CALCULATIONS & CLOUD IO
# ==========================================
def check_time_overlap(curr_in, curr_out, new_in, new_out):
    if not curr_in or curr_in == "00:00":
        return False
    ins = [parse_time(t) for t in str(curr_in).split(',') if t.strip()]
    outs = [parse_time(t) for t in str(curr_out).split(',') if t.strip()]
    ni, no = parse_time(new_in), parse_time(new_out)
    return any(max(ni, ei) < min(no, eo) or ni == ei or no == eo for ei, eo in zip(ins, outs))

def calculate_times(in_s, out_s, day_s, status="Regular", is_pub_hol=False):
    if status in ("PL", "LWP", "Absent"):
        return "00:00", "00:00", "00:00", "00:00"
    ins = [parse_time(t) for t in str(in_s).split(',') if t.strip()]
    outs = [parse_time(t) for t in str(out_s).split(',') if t.strip()]
    if not ins or not outs:
        return "00:00", "00:00", "00:00", "00:00"
    pairs = sorted([(t1, t2) for t1, t2 in zip(ins, outs) if t2 > t1], key=lambda x: x[0])
    if not pairs:
        return "00:00", "00:00", "00:00", "00:00"
    std_in, std_out = datetime.strptime(STANDARD_IN, "%H:%M"), datetime.strptime(STANDARD_OUT, "%H:%M")
    is_hol = (day_s == "Sun" or status == "Holiday" or is_pub_hol)
    tot_m = reg_m = 0
    for t1, t2 in pairs:
        tot_m += (t2 - t1).seconds // 60
        if not is_hol:
            a, b = max(t1, std_in), min(t2, std_out)
            if b > a:
                reg_m += (b - a).seconds // 60
    if is_hol:
        return "00:00", "00:00", "00:00", _mins_to_hm(tot_m)
    ot_m = tot_m - reg_m
    ot_m = 0 if ot_m < 30 else ot_m
    late_m = max(0, int((pairs[0][0] - std_in).total_seconds() // 60))
    early_m = max(0, int((std_out - max(t2 for _, t2 in pairs)).total_seconds() // 60))
    gap_m, prev_out = 0, pairs[0][1]
    for t1, t2 in pairs[1:]:
        gs, ge = max(prev_out, std_in), min(t1, std_out)
        if ge > gs:
            gap_m += int((ge - gs).total_seconds() // 60)
        prev_out = max(prev_out, t2)
    return _mins_to_hm(reg_m), _mins_to_hm(late_m), _mins_to_hm(early_m + gap_m), _mins_to_hm(ot_m)

def _build_att_df(raw_data, hols):
    if not raw_data:
        return pd.DataFrame(columns=ATT_COLUMNS)
    df = pd.DataFrame(list(raw_data.values())) if isinstance(raw_data, dict) else pd.DataFrame([r for r in raw_data if r is not None])
    defaults = {"Status": "Regular", "In Time": "08:00", "Out Time": "18:00", "Late Hours": "00:00", "Out Hours": "00:00", "Total Hours": "00:00", "OT Hours": "00:00"}
    for c in ATT_COLUMNS:
        if c not in df.columns:
            df[c] = defaults.get(c, "")
    for idx, row in df.iterrows():
        in_t = str(row.get("In Time", "08:00"))
        if pd.isna(row.get("In Time")) or in_t.lower() == "nan":
            continue
        try:
            tot, late, out_e, ot = calculate_times(in_t, str(row.get("Out Time", "18:00")), str(row.get("Day", "Mon")), str(row.get("Status", "Regular")), str(row.get("Date", "")) in hols)
            df.at[idx, "Total Hours"], df.at[idx, "Late Hours"], df.at[idx, "Out Hours"], df.at[idx, "OT Hours"] = tot, late, out_e, ot
        except Exception:
            pass
    return df[ATT_COLUMNS]

@st.cache_data(ttl=300, show_spinner=False)
def load_data(sheet_name):
    try:
        r = http.get(f"{FIREBASE_URL}/{requests.utils.quote(str(sheet_name))}.json", timeout=10)
        return _build_att_df(r.json(), get_flat_holiday_dates())
    except Exception:
        return pd.DataFrame(columns=ATT_COLUMNS)

def save_data(df, sheet_name):
    df_c = df.fillna("").reset_index(drop=True)
    for c in ATT_COLUMNS:
        if c not in df_c.columns:
            df_c[c] = ""
    df_c = df_c[ATT_COLUMNS]
    try:
        http.put(f"{FIREBASE_URL}/{requests.utils.quote(str(sheet_name))}.json", json=df_c.to_dict(orient='records'), timeout=10)
        load_data.clear()
        get_all_sheet_names.clear()
        if 'cached_data' in st.session_state:
            st.session_state.cached_data[sheet_name] = df_c.copy()
    except Exception:
        pass

def _upsert_att_entry(df, emp_n, date_s, day_s, in_t, out_t, stat, hols, is_admin=True):
    if stat in ("PL", "LWP", "Absent"):
        in_t, out_t = "00:00", "00:00"
    is_hol = date_s in hols
    m = df[(df["Employee Name"].astype(str).str.strip().str.lower() == emp_n.strip().lower()) & (df["Date"] == date_s)]
    if not m.empty:
        idx = m.index[0]
        if stat not in ("PL", "LWP", "Absent"):
            ci, co = str(df.at[idx, "In Time"]), str(df.at[idx, "Out Time"])
            if check_time_overlap(ci, co, in_t, out_t):
                return df, "overlap"
            if ci and ci != "00:00":
                in_t = f"{ci}, {in_t}"
            if co and co != "00:00":
                out_t = f"{co}, {out_t}"
        tot, late, out_e, ot = calculate_times(in_t, out_t, day_s, stat, is_hol)
        df.loc[idx, ["In Time", "Out Time", "Total Hours", "Late Hours", "Out Hours", "OT Hours", "Status"]] = [in_t, out_t, tot, late, out_e, ot, stat]
        return df, "updated"
    tot, late, out_e, ot = calculate_times(in_t, out_t, day_s, stat, is_hol)
    row = pd.DataFrame([{"Employee Name": emp_n, "Date": date_s, "Day": day_s, "In Time": in_t, "Out Time": out_t, "Late Hours": late, "Out Hours": out_e, "Total Hours": tot, "OT Hours": ot, "Status": stat}])
    return pd.concat([df, row], ignore_index=True), "added"

def _is_emp_shift_done(sub_df, d_obj):
    for _, r in sub_df[sub_df["RealDate"].dt.date == d_obj].iterrows():
        if str(r.get("Status", "Regular")) in ("PL", "LWP", "Absent"):
            return True
        outs = [parse_time(t) for t in str(r.get("Out Time", "")).split(',') if t.strip()]
        if outs and max(outs).time() >= time(18, 0):
            return True
    return False

def _get_last_out_str(sub_df, d_obj):
    outs = []
    for _, r in sub_df[sub_df["RealDate"].dt.date == d_obj].iterrows():
        if str(r.get("Status", "Regular")) not in ("PL", "LWP", "Absent"):
            outs.extend([parse_time(t) for t in str(r.get("Out Time", "")).split(',') if t.strip()])
    return max(outs).time().strftime("%H:%M") if (outs and max(outs).time() > time(0, 0)) else "08:00"

def _collect_pending_rows(df_src, emps, start_d, end_d, today_ist, hols, mark_val=None, emp_min_start=False):
    rows = []
    if end_d is None:
        return rows
    for emp in emps:
        dates_set, sub = set(), pd.DataFrame()
        if not df_src.empty:
            sub = df_src[df_src["Employee Name"].astype(str).str.strip().str.lower() == emp.strip().lower()].copy()
            if not sub.empty:
                sub["RealDate"] = pd.to_datetime(sub["Date"], format="%d/%m/%Y", errors="coerce")
                sub = sub.dropna(subset=["RealDate"])
                dates_set = set(sub["RealDate"].dt.date.tolist())
        d = (min(dates_set) if (emp_min_start and dates_set) else start_d)
        while d <= end_d:
            if d.weekday() != 6 and d.strftime("%d/%m/%Y") not in hols:
                if d not in dates_set:
                    ptype = "Pending (Today)" if d == today_ist else "Missing"
                    if mark_val is not None:
                        rows.append({"Mark": mark_val, "Employee Name": emp, "Date": d.strftime("%d/%m/%Y"), "Day": d.strftime("%a"), "Pending Type": ptype, "Status": "Regular", "In Time": "08:00", "Out Time": "18:00"})
                    else:
                        rows.append({"Employee Name": emp, "Pending Date": d.strftime("%d/%m/%Y"), "Day": d.strftime("%a"), "Status": ptype})
                elif d == today_ist and not _is_emp_shift_done(sub, d):
                    if mark_val is not None:
                        lo = _get_last_out_str(sub, d)
                        rows.append({"Mark": mark_val, "Employee Name": emp, "Date": d.strftime("%d/%m/%Y"), "Day": d.strftime("%a"), "Pending Type": "Incomplete Shift", "Status": "Regular", "In Time": lo, "Out Time": ("18:00" if lo < "18:00" else lo)})
                    else:
                        rows.append({"Employee Name": emp, "Pending Date": d.strftime("%d/%m/%Y"), "Day": d.strftime("%a"), "Status": "Incomplete Shift"})
            d += timedelta(days=1)
    return rows

# ==========================================
# 4. PROFILES & SALARY CLOUD HELPERS
# ==========================================
def format_profile_record(rec):
    if not isinstance(rec, dict):
        return {}
    return {
        "emp_code": _fmt_upper(rec.get("emp_code", "")),
        "base_salary": _safe_float(rec.get("base_salary", 0.0)),
        "department": _fmt_proper(rec.get("department", "")),
        "designation": _fmt_proper(rec.get("designation", "")),
        "doj": _fmt_upper(rec.get("doj", "")),
        "dob": _fmt_upper(rec.get("dob", "")),
        "pan_no": _fmt_upper(rec.get("pan_no", "")),
        "pf_no": _fmt_upper(rec.get("pf_no", "")),
        "uan": _fmt_upper(rec.get("uan", "")),
        "esi_no": _fmt_upper(rec.get("esi_no", "")),
        "bank_name": _fmt_proper(rec.get("bank_name", "")),
        "bank_ac": _fmt_upper(rec.get("bank_ac", ""))
    }

@st.cache_data(ttl=300, show_spinner=False)
def load_profiles():
    try:
        r = http.get(f"{FIREBASE_URL}/profiles.json", timeout=10)
        if r.status_code == 200 and isinstance(r.json(), dict):
            return {_fmt_proper(k): format_profile_record(v) for k, v in r.json().items() if _fmt_proper(k)}
    except Exception:
        pass
    return {}

def find_profile_data(all_profiles, emp_name):
    if not emp_name or not isinstance(all_profiles, dict):
        return emp_name, {}
    if emp_name in all_profiles:
        return emp_name, all_profiles[emp_name]
    tl = emp_name.strip().lower()
    for k, v in all_profiles.items():
        if str(k).strip().lower() == tl:
            return k, v
    return emp_name, {}

def save_profiles(profiles):
    try:
        clean = {_fmt_proper(k): format_profile_record(v) for k, v in (profiles or {}).items() if _fmt_proper(k)}
        http.put(f"{FIREBASE_URL}/profiles.json", json=clean, timeout=10)
        load_profiles.clear()
    except Exception as e:
        st.error(f"Failed to save profile to cloud: {e}")

@st.cache_data(ttl=300, show_spinner=False)
def load_salary_history_keys():
    try:
        r = http.get(f"{FIREBASE_URL}/salary_history.json?shallow=true", timeout=10)
        if r.status_code == 200 and isinstance(r.json(), dict):
            return list(r.json().keys())
    except Exception:
        pass
    return []

@st.cache_data(ttl=300, show_spinner=False)
def load_salary_history(emp_name):
    if not emp_name:
        return pd.DataFrame()
    ek = get_emp_key(emp_name)
    try:
        r = http.get(f"{FIREBASE_URL}/salary_history/{requests.utils.quote(ek)}.json", timeout=10)
        if r.status_code == 200 and r.json():
            return _raw_to_df(r.json())
        for k in load_salary_history_keys():
            if str(k).strip().lower() == ek.lower():
                r2 = http.get(f"{FIREBASE_URL}/salary_history/{requests.utils.quote(str(k))}.json", timeout=10)
                if r2.status_code == 200 and r2.json():
                    return _raw_to_df(r2.json())
    except Exception:
        pass
    return pd.DataFrame()

def save_salary_history(emp_name, df):
    try:
        http.put(f"{FIREBASE_URL}/salary_history/{requests.utils.quote(get_emp_key(emp_name))}.json", json=json.loads(df.to_json(orient='records')), timeout=10)
        load_salary_history.clear()
        load_salary_history_keys.clear()
    except Exception as e:
        st.error(f"Error saving salary history to cloud: {e}")

def reorder_salary_columns(df):
    if df.empty:
        return df
    ex = [c for c in SAL_COLS if c in df.columns]
    return df[ex + [c for c in df.columns if c not in ex]]

def clean_salary_df(df):
    if df.empty:
        return df
    df = df.copy()
    if 'Std Hrs' in df.columns:
        if 'Working Hrs' in df.columns:
            df['Working Hrs'] = df.apply(lambda r: r['Std Hrs'] if pd.isna(r.get('Working Hrs')) or r.get('Working Hrs') == 0 else r['Working Hrs'], axis=1)
            df = df.drop(columns=['Std Hrs'])
        else:
            df = df.rename(columns={'Std Hrs': 'Working Hrs'})
    df = df.rename(columns={k: v for k, v in {'Late Mins': 'Late Hrs', 'Early Mins': 'Out Hrs', 'OT Mins': 'OT Hrs'}.items() if k in df.columns})
    if 'Month' in df.columns:
        df['Month'] = df['Month'].apply(normalize_month_str)
    for col in ('Late Hrs', 'Out Hrs', 'OT Hrs'):
        if col in df.columns:
            df[col] = df[col].apply(lambda x: _mins_to_hm(int(float(x)), pad=False) if str(x).replace('.0', '').isdigit() else str(x))
    if 'Final Present Hrs' in df.columns:
        df['Final Present Hrs'] = df['Final Present Hrs'].astype(str).str.replace('h ', ':').str.replace('m', '')
    for col, dval in (('Opening PL', 0.0), ('In Hand Salary', 0.0), ('Total Pay Hrs', ''), ('LWP', 0.0), ('PF', 0.0)):
        if col not in df.columns:
            df[col] = dval
    for num_c in ('LWP', 'PF'):
        df[num_c] = pd.to_numeric(df[num_c], errors='coerce').fillna(0.0)
    return reorder_salary_columns(df.loc[:, ~df.columns.duplicated()])

def recalculate_future_pl(df, start_idx):
    for i in range(start_idx + 1, len(df)):
        prev_i, curr_i = df.index[i - 1], df.index[i]
        pm, py = MONTH_DICT.get(normalize_month_str(df.at[prev_i, 'Month']), 1), int(float(df.at[prev_i, 'Year']))
        cm, cy = MONTH_DICT.get(normalize_month_str(df.at[curr_i, 'Month']), 1), int(float(df.at[curr_i, 'Year']))
        new_open = int(float(df.at[prev_i, 'PL Balance'])) + max(1, (cy - py) * 12 + (cm - pm))
        df.at[curr_i, 'Opening PL'] = new_open
        df.at[curr_i, 'PL Balance'] = new_open - int(float(df.at[curr_i, 'PL Used']))
    return df

def fetch_attendance_totals_for_salary(emp_name, month_name, year):
    sht = f"{month_name}'{year}"
    if sht not in st.session_state.cached_data:
        st.session_state.cached_data[sht] = load_data(sht)
    df_a = st.session_state.cached_data[sht]
    reg_tot = ot_tot = late_tot = out_tot = pl_days = 0
    pres_dates = set()
    if not df_a.empty and emp_name:
        sub = df_a[df_a["Employee Name"].astype(str).str.strip().str.lower() == emp_name.strip().lower()]
        for _, r in sub.iterrows():
            rh, rm = parse_hm_tuple(r.get("Total Hours", "00:00"))
            lh, lm = parse_hm_tuple(r.get("Late Hours", "00:00"))
            oh, om = parse_hm_tuple(r.get("Out Hours", "00:00"))
            th, tm = parse_hm_tuple(r.get("OT Hours", "00:00"))
            r_m, l_m, o_m = rh * 60 + rm, lh * 60 + lm, oh * 60 + om
            if r_m > 0:
                reg_tot += min(r_m + l_m + o_m, 600)
                pres_dates.add(str(r.get("Date", "")).strip())
            late_tot += l_m
            out_tot += o_m
            ot_tot += th * 60 + tm
            if str(r.get("Status", "")).strip() == "PL":
                pl_days += 1
    return {
        "reg_h": reg_tot // 60, "reg_m": reg_tot % 60,
        "ot_h": ot_tot // 60, "ot_m": ot_tot % 60,
        "late_h": late_tot // 60, "late_m": late_tot % 60,
        "out_h": out_tot // 60, "out_m": out_tot % 60,
        "pl_days": pl_days,
        "pres_days": len(pres_dates)
    }

# ==========================================
# 5. SLIP & MASTER EXCEL GENERATORS + UI HELPERS
# ==========================================
@st.cache_data(show_spinner=False)
def get_company_logo_path():
    base = os.path.dirname(os.path.abspath(__file__))
    src = next((p for p in (os.path.join(base, "logo.png"), os.path.join(base, "logo.jpg"), os.path.join(base, "logo.jpeg"), "logo.png") if os.path.exists(p)), None)
    if not src:
        fb = "temp_logo.png"
        if not os.path.exists(fb):
            try:
                r = http.get("https://www.laxmidiamond.com/images/logo.png", timeout=4)
                if r.status_code == 200:
                    open(fb, "wb").write(r.content)
            except Exception:
                return None
        src = fb if os.path.exists(fb) else None
    if not src:
        return None
    clean = "pdf_logo_clean.png"
    try:
        from PIL import Image
        img = Image.open(src).convert("RGBA")
        bg = Image.new("RGBA", img.size, (255, 255, 255, 255))
        bg.paste(img, (0, 0), img)
        bg.convert("RGB").save(clean, format="PNG")
        return clean
    except Exception:
        return src

@st.cache_data(show_spinner=False)
def generate_excel_slip(sd, emp_name, month_str, year_val):
    if not HAS_XLSXWRITER:
        return None
    pf_v, esi_v, tds_v = _safe_float(sd.get('pf')), _safe_float(sd.get('esic')), _safe_float(sd.get('tds'))
    rows = [
        (f"{month_str}'{year_val}", emp_name), ("CTC Salary", sd['ctc']), ("Gratuity", sd['gratuity']), ("Bonus", sd['bonus']),
        ("Actual Salary", sd['actual_salary']), ("Working Hrs", sd['work_hrs_str']), ("Pay Hrs", sd['present_hrs']),
        ("PL Used", sd['pl_used']), ("OT Hrs", sd['ot_hrs']), ("Late Hrs", sd['late_hrs']), ("Out Hrs", sd['out_hrs']),
        ("Total Pay Hrs", sd['pay_hrs']), ("PT", sd['pt']), ("PF", pf_v or "-"), ("ESI", esi_v or "-"), ("TDS", tds_v or "-"),
        ("Loan", sd['advance']), ("Food", sd['food']), ("LWP", sd.get('lwp_val', 0.0)), ("PL Balance", sd['pl_balance']),
        ("Pay Salary", sd['pay_salary_val']), ("OT Salary", sd['ot_sal']), ("In Hand Salary", sd['in_hand_salary']),
        ("Bank Salary", sd['bank_salary_val']), ("Diff", sd['difference'])
    ]
    curr_lbls = {"CTC Salary", "Bonus", "Gratuity", "Actual Salary", "PT", "PF", "ESI", "Loan", "Food", "LWP", "Bank Salary", "Diff"}
    out = io.BytesIO()
    with pd.ExcelWriter(out, engine='xlsxwriter') as w:
        wb = w.book
        ws = wb.add_worksheet('Salary_Slip')
        ws.set_column('A:A', 22)
        ws.set_column('B:B', 25)
        n = len(rows)
        for i, (lbl, val) in enumerate(rows):
            ws.set_row(i, 18)
            if i == 0:
                f0 = {'bold': True, 'bg_color': '#1F4E78', 'font_color': 'white', 'align': 'left', 'valign': 'vcenter', 'indent': 1}
                f1 = {'bold': True, 'bg_color': '#1F4E78', 'font_color': 'white', 'align': 'center', 'valign': 'vcenter'}
            else:
                bg0 = '#C6E0B4' if lbl in ("Pay Salary", "In Hand Salary") else ('#F4B084' if lbl == "OT Salary" else '#D9E1F2')
                f0 = {'bold': True, 'bg_color': bg0, 'align': 'left', 'valign': 'vcenter', 'indent': 1}
                f1 = {'align': 'center', 'valign': 'vcenter'}
                if lbl == "Working Hrs":
                    f1['bg_color'] = '#FFFF00'
                elif lbl in ("Pay Hrs", "PL Used", "Total Pay Hrs"):
                    f1['bg_color'] = '#C6E0B4'
                elif lbl in ("Pay Salary", "In Hand Salary"):
                    f1.update({'bold': True, 'bg_color': '#C6E0B4', 'num_format': '₹ #,##0'})
                elif lbl == "OT Salary":
                    f1.update({'bold': True, 'bg_color': '#F4B084', 'num_format': '₹ #,##0'})
                elif lbl == "Diff":
                    dv = _safe_float(val)
                    f1.update({'bold': True, 'num_format': '₹ #,##0', 'font_color': '#FF0000' if dv > 0 else ('#228B22' if dv < 0 else '#000000')})
                elif lbl == "TDS" and val != "-":
                    f1['num_format'] = '₹ #,##0.00'
                elif lbl in curr_lbls and val != "-":
                    f1['num_format'] = '₹ #,##0'
            for col_i, f in ((0, f0), (1, f1)):
                f['border'] = 1
                if i == 0:
                    f['top'] = 2
                if i == n - 1:
                    f['bottom'] = 2
                f['left' if col_i == 0 else 'right'] = 2
            ws.write(i, 0, lbl, wb.add_format(f0))
            ws.write(i, 1, val, wb.add_format(f1))
    return out.getvalue()

@st.cache_data(show_spinner=False)
def generate_pdf_slip(sd, emp_name, month_str, year_val, profile=None, paid_holidays_count=0):
    if not HAS_FPDF:
        return None
    p = profile or {}
    g = lambda k: p.get(k, "") or "-"
    emp_code, dept, desig, doj, dob, pan, pf_no, uan, esi_no, bank, ac = (
        g("emp_code"), g("department"), g("designation"), g("doj"), g("dob"),
        g("pan_no"), g("pf_no"), g("uan"), g("esi_no"), g("bank_name"), g("bank_ac")
    )
    m_num = MONTH_DICT.get(normalize_month_str(month_str), 1)
    m_days = calendar.monthrange(int(year_val), m_num)[1]
    sundays = sum(1 for w in calendar.monthcalendar(int(year_val), m_num) if w[6] != 0)
    paid_hol = int(paid_holidays_count or 0)
    work_days = max(0, m_days - sundays - paid_hol)

    ph, pm = parse_hm_tuple(sd.get('present_hrs', '0:00'))
    days_pres = round((ph + pm / 60.0) / 10.0, 2)
    days_abs = max(0.0, round(work_days - days_pres - _safe_float(sd.get('pl_used')), 2))

    ctc_val = _safe_float(sd.get('ctc')) or _safe_float(p.get('base_salary'))
    actual_sal = _safe_float(sd.get('actual_salary'))
    ot_sal = _safe_float(sd.get('ot_sal'))
    pf_f, esi_c, lwp_f = _safe_float(sd.get('pf')), _safe_float(sd.get('esic')), _safe_float(sd.get('lwp_val'))
    tot_ded = sd['pt'] + sd['tds'] + sd['advance'] + sd['food'] + pf_f + esi_c + lwp_f
    extra_pl = max(0.0, round(_safe_float(sd.get('in_hand_salary')) - ((actual_sal + ot_sal) - tot_ded), 2))
    basic = round(min(ctc_val * 0.60, actual_sal), 2)
    rem = max(0.0, round(actual_sal + extra_pl - basic, 2))
    hra, da, ca, ma = round(rem * 0.50, 2), round(rem * 0.20, 2), round(rem * 0.15, 2), round(rem * 0.10, 2)
    ea = round(rem - (hra + da + ca + ma), 2)
    gross = actual_sal + extra_pl + ot_sal
    net_sal = gross - tot_ded

    sr_no = f"{year_val}{month_str}-{emp_code if emp_code != '-' else get_emp_key(emp_name)[:6].upper()}"
    sec_lbl = (dept if dept != "-" else "General")[:24]

    pdf = FPDF(orientation='L', unit='mm', format='A4')
    pdf.add_page()
    pdf.set_margins(10, 10, 10)
    logo = get_company_logo_path()
    try:
        if logo:
            pdf.image(logo, x=12, y=10.5, h=15)
        else:
            raise FileNotFoundError
    except Exception:
        pdf.set_xy(10, 10); pdf.set_font("Arial", 'B', 12); pdf.cell(35, 15, "LAXMI", border=1, align='C')

    pdf.set_xy(45, 10); pdf.set_font("Arial", 'B', 18); pdf.cell(192, 7, "LAXMI DIAMOND PVT. LTD.(SURAT)", ln=1, align='C')
    pdf.set_font("Arial", '', 10); pdf.set_x(45); pdf.cell(192, 5, "Nr. Gajera Circle, Katargam Fulpada Road, Katargam, Surat.", ln=1, align='C')
    pdf.set_font("Arial", 'B', 10); pdf.set_x(45); pdf.cell(192, 5, "(Minimum Wages Act. Rule 25-2)", ln=1, align='C')

    for y_off, sz, h_c, txt in ((10, 10, 5, "(S)"), (15, 9, 4, "SIGHTHOLDER"), (19, 4.5, 3, "OF THE DE BEERS GROUP OF COMPANIES")):
        pdf.set_xy(237, y_off); pdf.set_font("Arial", '', sz); pdf.cell(40, h_c, txt, border=0, align='C')

    pdf.rect(10, 9, 277, 18)
    pdf.set_xy(10, 27); pdf.set_font("Arial", 'B', 10)
    pdf.cell(277, 7, f"Employee's Name : {emp_name.upper()}" + (f" ({emp_code})" if emp_code != "-" else ""), border=1, ln=1)
    pdf.cell(138.5, 7, f"Department : {dept}", border='L')
    pdf.cell(138.5, 7, f"Designation : {desig}", border='R', ln=1)
    pdf.line(10, pdf.get_y(), 287, pdf.get_y())
    pdf.cell(92, 7, f"Date of Joining : {doj}", border='L')
    pdf.cell(92, 7, f"Date of Birth : {dob}", border=0)
    pdf.cell(93, 7, f"PAN : {pan}", border='R', ln=1)
    pdf.line(10, pdf.get_y(), 287, pdf.get_y())

    pdf.set_font("Arial", 'B', 9)
    pdf.cell(50, 7, f"Section : {sec_lbl}", border='LRT')
    pdf.cell(85, 7, "Earning", border='LRT')
    pdf.cell(85, 7, "Deduction", border='LRT')
    pdf.cell(57, 7, "", border='LRT', ln=1)

    row_h = 7.5
    def draw_row(c1l, c1v, c2l, c2v, c3l, c3v, c4l, c4v, bold=False, sub=None):
        cy = pdf.get_y()
        bs, bt = (10 if bold else 9), ('B' if bold else '')
        pdf.set_font("Arial", bt, bs)
        pdf.cell(32, row_h, c1l, border=1); pdf.cell(18, row_h, c1v, border=1, align='R')
        pdf.cell(55, row_h, c2l, border=1); pdf.cell(30, row_h, c2v, border=1, align='R')
        c3x = pdf.get_x()
        if sub:
            pdf.cell(55, row_h, "", border=1)
            pdf.set_xy(c3x, cy + 0.6); pdf.cell(55, 3.6, c3l, border=0)
            pdf.set_xy(c3x, cy + 4.1); pdf.set_font("Arial", '', 7); pdf.cell(55, 3.0, sub, border=0)
            pdf.set_font("Arial", bt, bs)
        else:
            pdf.cell(55, row_h, c3l, border=1)
        pdf.set_xy(c3x + 55, cy); pdf.cell(30, row_h, c3v, border=1, align='R')
        pdf.cell(27, row_h, c4l, border=1)
        c4x, vs = pdf.get_x(), str(c4v).strip()
        if c4l in ("Sr No", "Bank A/c. No."):
            pdf.set_font("Arial", bt, 9)
            if pdf.get_string_width(vs) > 28:
                pdf.set_font("Arial", bt, 8)
            pdf.set_xy(c4x, cy); pdf.cell(30, row_h, vs, border=1, align='R')
        elif c4l == "Bank Name":
            pdf.cell(30, row_h, "", border=1)
            fit = next((sz for sz in (9, 8.5, 8) if (pdf.set_font("Arial", '', sz) or True) and pdf.get_string_width(vs) <= 28), None)
            if fit:
                pdf.set_xy(c4x, cy); pdf.cell(30, row_h, vs, border=0, align='R')
            else:
                pdf.set_font("Arial", '', 7.5); pdf.set_xy(c4x, cy + 0.6); pdf.multi_cell(30, 3.2, vs, border=0, align='C')
        else:
            pdf.set_xy(c4x, cy); pdf.cell(30, row_h, vs, border=1, align='R')
        pdf.set_font("Arial", bt, bs); pdf.set_xy(10, cy + row_h)

    draw_row("Working Days", str(work_days), "Basic Salary", f"{basic:,.2f}", "Provident Fund", f"{pf_f:,.2f}", "Sr No", sr_no)
    draw_row("Present Days", f"{days_pres:g}", "D.A.", f"{da:,.2f}", "E.S.I Contribution", f"{esi_c:,.2f}", "Month", f"{month_str}-{year_val}")
    draw_row("Paid Holiday", str(paid_hol), "HRA", f"{hra:,.2f}", "Professional Tax", f"{sd['pt']:,.2f}", "P.F. No.", pf_no)
    draw_row("Week Off", str(sundays), "C.A.", f"{ca:,.2f}", "T.D.S", f"{sd['tds']:,.2f}", "UAN", uan)
    draw_row("Days Absent", f"{days_abs:g}", "E.A.", f"{ea:,.2f}", "LWP", f"{lwp_f:,.2f}", "E.S.I. No.", esi_no, sub="(Leave Without Pay)")
    draw_row("PL", str(sd['pl_used']), "M.A.", f"{ma:,.2f}", "Other/Adv./Loan", f"{sd['advance']:,.2f}", "Bank Name", bank)
    draw_row("Month Days", str(m_days), "OT Salary", f"{ot_sal:,.2f}", "Food Charge", f"{sd['food']:,.2f}", "Bank A/c. No.", ac)
    draw_row("Actual Salary", f"{actual_sal:,.2f}", "Gross Salary", f"{gross:,.2f}", "Total Deduction", f"{tot_ded:,.2f}", "Net Salary", f"{net_sal:,.2f}", bold=True)

    pdf.set_font("Arial", '', 9)
    pdf.cell(50, row_h, "", border=1); pdf.cell(85, row_h, "", border=1); pdf.cell(85, row_h, "", border=1)
    pdf.cell(27, row_h, "Adv agst Bonus", border=1); pdf.cell(30, row_h, "0.00", border=1, align='R'); pdf.ln()

    cy = pdf.get_y()
    pdf.set_xy(230, cy); pdf.set_font("Arial", 'I', 7.5); pdf.set_text_color(150, 150, 150)
    pdf.multi_cell(57, 4.5, "This is computer generated slip hence signature is not required.", border=1, align='C')
    pdf.set_text_color(0, 0, 0); pdf.set_y(cy + 12)
    pdf.set_font("Arial", 'B', 8)
    pdf.cell(277, 5, "Company's Details : P.F Code : GJ/SRT/30549      E.S.I.C Code : 39000207770000910    PAN : AABCL1815G    TAN : SRTL00591D", ln=1)
    pdf.set_font("Arial", '', 7)
    pdf.cell(277, 4, "DA - Dearness Allowance, HRA - House Rent Allowance, CA - Conveyance Allowance, EA - Education Allowance, MA - Medical Allowance, TDS - Tax Deducted At Source")
    out = pdf.output(dest='S')
    return bytes(out) if isinstance(out, (bytes, bytearray)) else out.encode('latin1')

def generate_all_employees_salary_excel(df_master, month_str, year_val):
    out = io.BytesIO()
    sn = f"Salary_{month_str}_{year_val}"
    with pd.ExcelWriter(out, engine='openpyxl') as w:
        df_master.to_excel(w, index=False, startrow=1, sheet_name=sn)
        ws = w.sheets[sn]
        tb = Border(*(Side(style='thin'),) * 4)
        ca = Alignment(horizontal='center', vertical='center')
        mc = len(df_master.columns)
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=mc)
        tc = ws.cell(1, 1, f"MASTER SALARY REGISTER — {month_str.upper()} {year_val}")
        tc.fill, tc.font, tc.alignment = PatternFill('solid', fgColor='1F4E78'), Font(color="FFFFFF", bold=True, size=13), ca
        ws.row_dimensions[1].height, ws.row_dimensions[2].height = 24, 20
        sum_set = set(MONEY_COLS) | {"TDS"}
        for c in range(1, mc + 1):
            hc = ws.cell(2, c)
            hc.fill, hc.font, hc.alignment, hc.border = PatternFill('solid', fgColor='D9E1F2'), Font(bold=True), ca, tb
        d_end = 2 + len(df_master)
        for r in range(3, d_end + 1):
            ws.row_dimensions[r].height = 18
            for c in range(1, mc + 1):
                cn, cell = df_master.columns[c - 1], ws.cell(r, c)
                cell.border, cell.alignment = tb, ca
                if cn in sum_set:
                    cell.number_format = '₹ #,##0.00' if cn == "TDS" else '₹ #,##0'
        tr = d_end + 1
        ws.row_dimensions[tr].height = 21
        for c in range(1, mc + 1):
            cn, cl, cell = df_master.columns[c - 1], get_column_letter(c), ws.cell(tr, c)
            cell.fill, cell.font, cell.alignment, cell.border = PatternFill('solid', fgColor='FFF2CC'), Font(bold=True), ca, tb
            if c == 1:
                cell.value = "TOTAL"
            elif cn in sum_set:
                cell.value = f"=SUM({cl}3:{cl}{d_end})"
                cell.number_format = '₹ #,##0.00' if cn == "TDS" else '₹ #,##0'
            ws.column_dimensions[cl].width = min(max([len(str(ws.cell(r, c).value or "")) for r in range(2, tr + 1)] + [10]) + 4, 28)
    return out.getvalue()

def _render_slip_downloads(slip_data, emp_name, m_str, y_val, profile, col_x, col_p, kp="", lbl_x="Excel Slip", lbl_p="PDF Slip"):
    with col_x:
        if HAS_XLSXWRITER:
            st.download_button(lbl_x, generate_excel_slip(slip_data, emp_name, m_str, y_val), f"{emp_name}_Salary_Slip_{m_str}_{y_val}.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", icon=":material/table_view:", use_container_width=False, key=f"dl_x_{kp}" if kp else None)
        else:
            st.caption(":orange[:material/warning:] Add `xlsxwriter`")
    with col_p:
        if HAS_FPDF:
            hols = count_public_holidays_in_month(int(y_val), MONTH_DICT.get(normalize_month_str(m_str), 1))
            st.download_button(lbl_p, generate_pdf_slip(slip_data, emp_name, m_str, y_val, profile, paid_holidays_count=hols), f"{emp_name}_Salary_Slip_{m_str}_{y_val}.pdf", "application/pdf", icon=":material/picture_as_pdf:", use_container_width=False, key=f"dl_p_{kp}" if kp else None)
        else:
            st.caption(":orange[:material/warning:] Add `fpdf`")

def _render_profile_form(emp_name, all_profiles, prof_ver, is_admin):
    m_key, d = find_profile_data(all_profiles, emp_name)
    btn_lbl = "Save Profile to Cloud" if is_admin else "Save Profile Details"
    with st.form(f"prof_form_{'adm' if is_admin else 'emp'}_{emp_name}_{prof_ver}"):
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            p_code = st.text_input("Emp Code", value=d.get("emp_code", ""), placeholder="e.g. EMP001")
            p_doj = st.text_input("Date of Joining", value=d.get("doj", ""), placeholder="DD/MM/YYYY")
            p_pf = st.text_input("PF No", value=d.get("pf_no", ""), placeholder="Enter PF No...")
        with c2:
            p_sal = st.number_input("Fixed CTC (₹)", value=float(d.get("base_salary", 0.0)), step=500.0)
            p_dob = st.text_input("Date of Birth", value=d.get("dob", ""), placeholder="DD/MM/YYYY")
            p_esi = st.text_input("ESI No", value=d.get("esi_no", ""), placeholder="Enter ESI No...")
        with c3:
            p_dept = st.text_input("Department", value=d.get("department", ""), placeholder="Enter department...")
            p_pan = st.text_input("PAN No", value=d.get("pan_no", ""), placeholder="Enter PAN No...")
            p_bank = st.text_input("Bank Name", value=d.get("bank_name", ""), placeholder="Enter bank name...")
        with c4:
            p_desig = st.text_input("Designation", value=d.get("designation", ""), placeholder="Enter designation...")
            p_uan = st.text_input("UAN", value=d.get("uan", ""), placeholder="Enter UAN...")
            p_ac = st.text_input("Bank A/c No", value=d.get("bank_ac", ""), placeholder="Enter A/c No...")
        if st.form_submit_button(btn_lbl, icon=":material/save:", type="primary", use_container_width=False):
            upd = dict(all_profiles)
            if m_key != emp_name and m_key in upd:
                del upd[m_key]
            upd[emp_name] = {
                "emp_code": p_code, "base_salary": p_sal, "department": p_dept, "designation": p_desig,
                "doj": p_doj, "dob": p_dob, "pan_no": p_pan, "pf_no": p_pf, "uan": p_uan,
                "esi_no": p_esi, "bank_name": p_bank, "bank_ac": p_ac
            }
            save_profiles(upd)
            st.session_state["prof_form_ver"] = prof_ver + 1
            st.session_state.flash_msg = f"Profile saved for {emp_name}!"
            st.rerun()

# ==========================================
# 6. SESSION INIT, COMPACT CSS, LOGIN & NAV
# ==========================================
current_month_str = get_sheet_name(get_ist_today())
for k, v in {
    "current_user": "", "is_logged_in": False, "user_role": None, "session_token": None,
    "last_edited": None, "form_reset_counter": 0, "sal_form_key": 0, "sal_calc_result": None,
    "flash_msg": "", "cached_data": {}, "cached_holidays": None, "edit_row": None,
    "del_row": None, "filter_month_dash": current_month_str
}.items():
    st.session_state.setdefault(k, v)

if not st.session_state.is_logged_in:
    restored = try_restore_cloud_session()
    if restored:
        st.session_state.current_user, st.session_state.user_role, st.session_state.session_token = restored
        st.session_state.is_logged_in = True

def logout():
    delete_cloud_session(st.session_state.get("session_token") or get_query_param("sid"))
    try:
        st.query_params.clear()
    except Exception:
        pass
    st.session_state.update({"current_user": "", "is_logged_in": False, "user_role": None, "session_token": None, "sal_calc_result": None})
    for k in ("active_nav_tab", "synced_emp_sig", "synced_date_sig"):
        st.session_state.pop(k, None)

is_admin_unlocked = (st.session_state.is_logged_in and st.session_state.user_role == "Admin")
is_employee_unlocked = (st.session_state.is_logged_in and st.session_state.user_role == "Employee")

if not is_admin_unlocked:
    st.markdown("""<style>[data-testid="stToolbar"],[data-testid="stToolbarActions"],[data-testid="stActionButton"],[data-testid="stMainMenu"],#MainMenu,[data-testid="stAppDeployButton"],.stAppDeployButton,[data-testid="stHeader"]{display:none!important;visibility:hidden!important;}</style>""", unsafe_allow_html=True)
else:
    st.markdown("""<style>[data-testid="stHeader"]{background:transparent!important;}[data-testid="stMain"] [data-testid="stMainBlockContainer"],section.main .block-container{margin-top:48px!important;min-height:calc(100vh - 72px)!important;}</style>""", unsafe_allow_html=True)

st.markdown("""<style>
html,body,.stApp,[data-testid="stAppViewContainer"]{overscroll-behavior-y:none!important;overflow:hidden!important;height:100%!important;}
[data-testid="stMain"],section.main{height:100vh!important;height:100dvh!important;overflow-y:auto!important;overflow-x:hidden!important;-webkit-overflow-scrolling:touch!important;overscroll-behavior-y:contain!important;}
.block-container{overflow:visible!important;height:auto!important;}
[data-testid="stDataFrame"] canvas,[data-testid="stDataFrame"] div,[data-testid="stTable"]{touch-action:pan-x pan-y!important;overscroll-behavior:contain!important;}
input[aria-label="Emp Code"],input[aria-label="PAN No"],input[aria-label="PF No"]{text-transform:uppercase!important;}
input[aria-label="Department"],input[aria-label="Designation"],input[aria-label="Bank Name"],input[aria-label="Enter New Employee Name"],input[aria-label="Or Type New Name Manually"],input[aria-label="Occasion / Reason"],input[aria-label="Reason"]{text-transform:capitalize!important;}
input::placeholder,textarea::placeholder,[data-baseweb="input"] input::placeholder,[data-baseweb="base-input"] input::placeholder,[data-baseweb="select"] input::placeholder{color:var(--text-color)!important;opacity:0.42!important;font-weight:400!important;text-transform:none!important;}
[data-testid="stSelectbox"] [data-baseweb="select"] div[value=""],[data-testid="stMultiSelect"] [data-baseweb="select"] div[value=""]{color:var(--text-color)!important;opacity:0.42!important;font-weight:400!important;}
@keyframes instantHide{to{opacity:0;max-height:0;padding:0;margin:0;border:none;overflow:hidden;}}
.auto-hide-success,.auto-hide-error{display:flex;align-items:center;gap:10px;color:var(--text-color);font-weight:600;padding:14px 16px;border-radius:10px;margin-bottom:1rem;animation:instantHide 0s 5s forwards;}
[data-testid="stIconMaterial"]{vertical-align:middle!important;}
[class*="st-key-nav_idle_att"] [data-testid="stIconMaterial"],[class*="st-key-nav_active_att"] [data-testid="stIconMaterial"]{color:#10b981!important;}
[class*="st-key-nav_idle_hol"] [data-testid="stIconMaterial"],[class*="st-key-nav_active_hol"] [data-testid="stIconMaterial"]{color:#0ea5e9!important;}
[class*="st-key-nav_idle_dash"] [data-testid="stIconMaterial"],[class*="st-key-nav_active_dash"] [data-testid="stIconMaterial"]{color:#8b5cf6!important;}
[class*="st-key-nav_idle_sal"] [data-testid="stIconMaterial"],[class*="st-key-nav_active_sal"] [data-testid="stIconMaterial"]{color:#f59e0b!important;}
[class*="st-key-nav_idle_prof"] [data-testid="stIconMaterial"],[class*="st-key-nav_active_prof"] [data-testid="stIconMaterial"]{color:#ec4899!important;}
[class*="st-key-nav_idle_emp"] [data-testid="stIconMaterial"],[class*="st-key-nav_active_emp"] [data-testid="stIconMaterial"]{color:#14b8a6!important;}
[class*="st-key-nav_idle_pwd"] [data-testid="stIconMaterial"],[class*="st-key-nav_active_pwd"] [data-testid="stIconMaterial"]{color:#f97316!important;}
.st-key-hdr_sync_btn [data-testid="stIconMaterial"],.st-key-adm_back_emp_btn [data-testid="stIconMaterial"]{color:#0ea5e9!important;}
.st-key-hdr_logout_btn [data-testid="stIconMaterial"],[class*="st-key-del_"] [data-testid="stIconMaterial"],[class*="st-key-d_"] [data-testid="stIconMaterial"]{color:#ef4444!important;}
[class*="st-key-edit_"] [data-testid="stIconMaterial"],[class*="st-key-e_"] [data-testid="stIconMaterial"]{color:#f59e0b!important;}
div[data-testid="stDownloadButton"] [data-testid="stIconMaterial"],[data-testid="stExpander"] summary [data-testid="stIconMaterial"]{color:#10b981!important;}
[class*="st-key-dl_p_"] [data-testid="stIconMaterial"]{color:#ef4444!important;}
.auto-hide-success{background-color:rgba(29,169,85,0.2);border:1px solid rgba(29,169,85,0.5);}
.auto-hide-error{background-color:rgba(255,43,43,0.2);border:1px solid rgba(255,43,43,0.5);}
div[data-testid="InputInstructions"]{display:none!important;}
div[data-testid="stFormSubmitButton"] button{position:relative!important;top:-5px!important;height:40px!important;min-height:40px!important;}
[class*="st-key-nav_idle_"] button,[class*="st-key-nav_active_"] button{background-color:transparent!important;border:none!important;border-radius:0!important;padding:6px 2px 10px 2px!important;box-shadow:none!important;min-height:0!important;height:auto!important;transition:all 0.2s ease!important;}
[class*="st-key-nav_idle_"] button{border-bottom:3px solid transparent!important;opacity:0.86!important;color:var(--text-color)!important;}
[class*="st-key-nav_idle_"] button:hover{opacity:1!important;border-bottom:3px solid rgba(46,204,113,0.5)!important;color:var(--text-color)!important;}
[class*="st-key-nav_idle_"] button:focus{box-shadow:none!important;}
[class*="st-key-nav_active_"] button,[class*="st-key-nav_active_"] button:hover,[class*="st-key-nav_active_"] button:focus{border-bottom:3px solid #2ecc71!important;opacity:1!important;color:var(--text-color)!important;box-shadow:none!important;}
[class*="st-key-nav_active_"] button p{color:var(--text-color)!important;font-weight:700!important;}
[class*="st-key-nav_idle_"] button p,[class*="st-key-nav_active_"] button p{font-size:0.95rem!important;white-space:nowrap!important;margin:0!important;}
div[data-testid="stHorizontalBlock"]:has([class*="st-key-nav_active_"]){display:flex!important;flex-direction:row!important;flex-wrap:nowrap!important;justify-content:flex-start!important;gap:14px!important;}
div[data-testid="stHorizontalBlock"]:has([class*="st-key-nav_active_"])>[data-testid="stColumn"],div[data-testid="stHorizontalBlock"]:has([class*="st-key-nav_active_"])>[data-testid="column"]{flex:0 0 auto!important;width:fit-content!important;min-width:0!important;}
[class*="st-key-nav_idle_"],[class*="st-key-nav_active_"],[class*="st-key-nav_idle_"] [data-testid="stButton"],[class*="st-key-nav_active_"] [data-testid="stButton"],[class*="st-key-nav_idle_"] button,[class*="st-key-nav_active_"] button{width:fit-content!important;min-width:0!important;padding-left:2px!important;padding-right:2px!important;}
@media (max-width:768px){
.block-container{padding:2.3rem 0.7rem 2.5rem 0.7rem!important;}
h1{font-size:1.4rem!important;line-height:1.25!important;margin-bottom:0.25rem!important;}
h2{font-size:1.2rem!important;} h3{font-size:1.05rem!important;} hr{margin:0.6rem 0!important;}
[data-testid="stColumn"]:has(.sal-vline),[data-testid="column"]:has(.sal-vline),[data-testid="stColumn"]:not(:has(input,button,select,textarea,table,canvas,[role="combobox"],[data-testid="stWidgetLabel"],[data-testid="stMarkdownContainer"],[data-testid="stMetric"],[data-testid="stDataFrame"],[data-testid="stAlert"],[data-testid="stFileUploader"],[data-testid="stExpander"])),[data-testid="column"]:not(:has(input,button,select,textarea,table,canvas,[role="combobox"],[data-testid="stWidgetLabel"],[data-testid="stMarkdownContainer"],[data-testid="stMetric"],[data-testid="stDataFrame"],[data-testid="stAlert"],[data-testid="stFileUploader"],[data-testid="stExpander"])){display:none!important;}
div[data-testid="stHorizontalBlock"]:has(.st-key-hdr_sync_btn),div[data-testid="stHorizontalBlock"]:has([class*="st-key-e_"]){display:flex!important;flex-direction:row!important;flex-wrap:wrap!important;gap:8px!important;margin-bottom:6px!important;}
div[data-testid="stHorizontalBlock"]:has(.st-key-hdr_sync_btn)>[data-testid="stColumn"]:first-child,div[data-testid="stHorizontalBlock"]:has(.st-key-hdr_sync_btn)>[data-testid="column"]:first-child,div[data-testid="stHorizontalBlock"]:has([class*="st-key-e_"])>[data-testid="stColumn"]:first-child,div[data-testid="stHorizontalBlock"]:has([class*="st-key-e_"])>[data-testid="column"]:first-child{flex:1 1 100%!important;min-width:100%!important;}
div[data-testid="stHorizontalBlock"]:has(.st-key-hdr_sync_btn)>[data-testid="stColumn"]:not(:first-child),div[data-testid="stHorizontalBlock"]:has(.st-key-hdr_sync_btn)>[data-testid="column"]:not(:first-child),div[data-testid="stHorizontalBlock"]:has([class*="st-key-e_"])>[data-testid="stColumn"]:not(:first-child),div[data-testid="stHorizontalBlock"]:has([class*="st-key-e_"])>[data-testid="column"]:not(:first-child){flex:1 1 45%!important;min-width:45%!important;}
.st-key-hdr_sync_btn button,.st-key-hdr_logout_btn button{min-height:36px!important;height:36px!important;padding:4px 10px!important;font-size:0.85rem!important;}
div[data-testid="stHorizontalBlock"]:has([class*="st-key-nav_active_"]){overflow-x:auto!important;overflow-y:hidden!important;-webkit-overflow-scrolling:touch!important;gap:16px!important;padding:2px 2px 0 2px!important;margin-bottom:4px!important;scrollbar-width:none!important;}
div[data-testid="stHorizontalBlock"]:has([class*="st-key-nav_active_"])::-webkit-scrollbar{display:none!important;}
div[data-testid="stHorizontalBlock"]:has([class*="st-key-nav_active_"])>[data-testid="stColumn"],div[data-testid="stHorizontalBlock"]:has([class*="st-key-nav_active_"])>[data-testid="column"]{width:auto!important;min-width:max-content!important;}
[class*="st-key-nav_idle_"] button p,[class*="st-key-nav_active_"] button p{font-size:0.88rem!important;}
div[data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]){display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:8px!important;}
div[data-testid="stHorizontalBlock"]:has([data-testid="stMetric"])>[data-testid="stColumn"],div[data-testid="stHorizontalBlock"]:has([data-testid="stMetric"])>[data-testid="column"]{width:100%!important;min-width:0!important;}
div[data-testid="stHorizontalBlock"]:has([data-testid="stMetric"])>[data-testid="stColumn"]:nth-child(5),div[data-testid="stHorizontalBlock"]:has([data-testid="stMetric"])>[data-testid="column"]:nth-child(5){grid-column:1/-1!important;}
[data-testid="stMetric"]{background-color:rgba(255,255,255,0.04)!important;border:1px solid rgba(255,255,255,0.1)!important;border-radius:10px!important;padding:10px 12px!important;}
[data-testid="stMetricLabel"] p{font-size:0.78rem!important;} [data-testid="stMetricValue"]{font-size:1.25rem!important;}
[data-testid="stForm"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"]{display:flex!important;flex-direction:row!important;flex-wrap:nowrap!important;gap:8px!important;}
[data-testid="stForm"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"]>[data-testid="stColumn"],[data-testid="stForm"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"]>[data-testid="column"]{flex:1 1 48%!important;min-width:0!important;}
button[data-testid="stNumberInputStepDown"],button[data-testid="stNumberInputStepUp"]{width:28px!important;padding:0!important;}
div[data-testid="stFormSubmitButton"] button,[class*="st-key-save_btn_"] button,.st-key-save_pending_bulk_btn button,div[data-testid="stDownloadButton"] button{width:100%!important;top:0!important;min-height:44px!important;height:44px!important;margin-top:6px!important;}
div:has(.login-card-marker) .stButton>button{width:100%!important;min-height:44px!important;}
div[data-testid="stVerticalBlockBorderWrapper"]{padding:0.65rem!important;}
div[role="radiogroup"]{flex-wrap:wrap!important;gap:8px!important;}
}
</style>""", unsafe_allow_html=True)

# --- LOGIN PORTAL (?admin=1 FOR ADMIN) ---
if not st.session_state.is_logged_in:
    st.markdown("""<style>div[data-testid="stVerticalBlockBorderWrapper"]:has(.login-card-marker):not(:has(div[data-testid="stVerticalBlockBorderWrapper"] .login-card-marker)),div[data-testid="stVerticalBlock"]:has(.login-card-marker):not(:has(div[data-testid="stVerticalBlock"] .login-card-marker)):not([data-testid="stVerticalBlockBorderWrapper"] div){border-radius:20px!important;border:1px solid rgba(128,128,128,0.25)!important;padding:35px 30px!important;background-color:rgba(128,128,128,0.03)!important;box-shadow:0 8px 30px rgba(0,0,0,0.22)!important;}</style>""", unsafe_allow_html=True)
    is_admin_portal = str(get_query_param("admin") or "").strip().lower() in ("1", "true", "yes")

    def _do_emp_login(u_name, pwd_k, from_btn=False):
        entered = str(st.session_state.get(pwd_k, "")).strip()
        if not entered:
            if from_btn:
                st.session_state["login_err_msg"] = "Please enter your Password!"
            return
        cp = str(st.session_state.emp_dict.get(u_name, {}).get("password", DEFAULT_EMP_PWD)).strip()
        if entered == cp:
            st.session_state.update({"is_logged_in": True, "user_role": "Employee", "current_user": u_name, "session_token": create_cloud_session(u_name, "Employee", cp), "login_err_msg": ""})
        else:
            st.session_state["login_err_msg"] = "Incorrect Password!"

    def _clear_login_err():
        st.session_state["login_err_msg"] = ""

    st.write(""); st.write("")
    _, col_l, _ = st.columns([2.5, 5, 2.5])
    with col_l:
        with st.container(border=True):
            st.markdown(f"<h2 class='login-card-marker' style='display:flex;align-items:center;justify-content:center;gap:12px;margin-top:0;font-weight:700;letter-spacing:-0.01em;'>{_app_logo_svg(34)}<span>Advanced Attendance & Salary</span></h2>", unsafe_allow_html=True)
            if is_admin_portal:
                st.markdown("""<style>div[data-testid="stHorizontalBlock"]:has(.st-key-adm_unlock_btn):not(:has(div[data-testid="stHorizontalBlock"])){display:flex!important;flex-direction:row!important;flex-wrap:wrap!important;justify-content:flex-start!important;align-items:center!important;gap:10px!important;}div[data-testid="stHorizontalBlock"]:has(.st-key-adm_unlock_btn):not(:has(div[data-testid="stHorizontalBlock"]))>[data-testid="stColumn"],div[data-testid="stHorizontalBlock"]:has(.st-key-adm_unlock_btn):not(:has(div[data-testid="stHorizontalBlock"]))>[data-testid="column"]{flex:0 0 auto!important;width:fit-content!important;min-width:0!important;}div:has(.login-card-marker) .st-key-adm_unlock_btn,div:has(.login-card-marker) .st-key-adm_back_emp_btn,div:has(.login-card-marker) .st-key-adm_unlock_btn [data-testid="stButton"],div:has(.login-card-marker) .st-key-adm_back_emp_btn [data-testid="stButton"],div:has(.login-card-marker) .st-key-adm_unlock_btn [data-testid="stButton"]>button,div:has(.login-card-marker) .st-key-adm_back_emp_btn [data-testid="stButton"]>button{width:fit-content!important;min-width:0!important;white-space:nowrap!important;}</style>""" + f"<p style='display:flex;align-items:center;justify-content:center;gap:8px;font-size:1.05rem;opacity:0.85;margin-bottom:20px;'>{_ui_svg('shield', 19)}<span>Administrator Portal</span></p>", unsafe_allow_html=True)
                admin_pwd = st.text_input(":orange[:material/key:] Enter Admin Password", type="password", placeholder="Enter admin password...", key="admin_login_pwd")
                ac1, ac2 = st.columns(2, gap="small")
                b_adm = ac1.button("Unlock Admin", icon=":material/login:", type="primary", use_container_width=False, key="adm_unlock_btn")
                b_emp = ac2.button("Employee Login", icon=":material/arrow_back:", use_container_width=False, key="adm_back_emp_btn")
                if b_emp:
                    st.session_state["login_err_msg"] = ""
                    st.query_params.pop("admin", None)
                    st.rerun()
                if b_adm:
                    cp = str(st.session_state.emp_dict.get("Administrator", {}).get("password", "1234")).strip()
                    if str(admin_pwd).strip() == cp:
                        st.session_state.update({"is_logged_in": True, "user_role": "Admin", "current_user": "Administrator", "login_err_msg": ""})
                        st.query_params.pop("admin", None)
                        st.session_state.session_token = create_cloud_session("Administrator", "Admin", cp)
                        st.rerun()
                    st.error("Incorrect Admin Password!", icon=":material/error:")
            else:
                st.markdown(f"<p style='display:flex;align-items:center;justify-content:center;gap:8px;font-size:1.05rem;opacity:0.85;margin-bottom:20px;'>{_ui_svg('lock', 18)}<span>Please Login to Continue</span></p>", unsafe_allow_html=True)
                login_user = st.selectbox(":blue[:material/person:] Select Your Profile", options=st.session_state.emp_list, index=None, placeholder="Select Employee...", key="login_select", on_change=_clear_login_err)
                if login_user:
                    pk = f"login_pwd_{login_user}"
                    st.text_input(":orange[:material/key:] Enter Password", type="password", placeholder="Enter your password...", key=pk, on_change=_do_emp_login, args=(login_user, pk))
                    st.button("Unlock", icon=":material/login:", type="primary", on_click=_do_emp_login, args=(login_user, pk, True))
                    if st.session_state.get("login_err_msg"):
                        st.error(st.session_state["login_err_msg"], icon=":material/error:")
    st.stop()

# --- MANDATORY FIRST-TIME / DEFAULT PASSWORD CHANGE ---
if is_employee_unlocked:
    ud = st.session_state.emp_dict.get(st.session_state.current_user, {})
    up = str(ud.get("password", DEFAULT_EMP_PWD)).strip()
    def_p = str(ud.get("default_pwd", DEFAULT_EMP_PWD)).strip()
    blocked_pwds = {DEFAULT_EMP_PWD, "1234", def_p}
    if bool(ud.get("must_change_pwd", False)) or not up or len(up) < 4 or up in blocked_pwds:
        st.write(""); st.write("")
        _, col_fp, _ = st.columns([2.5, 5, 2.5])
        with col_fp:
            with st.container(border=True):
                st.markdown(f"<h3 style='display:flex;align-items:center;justify-content:center;gap:10px;margin-top:0;'>{_ui_svg('key', 23)}<span>Password Change Required</span></h3>", unsafe_allow_html=True)
                st.warning(f"Hi **{st.session_state.current_user}**, default password (`{up or DEFAULT_EMP_PWD}`) cannot be kept. Please set a new personal password (min 4 chars) to continue.", icon=":material/warning:")
                with st.form("force_pwd_change_form"):
                    f_np = st.text_input(":orange[:material/key:] New Password", type="password", placeholder="Enter new password (min 4 chars)...")
                    f_cp = st.text_input(":orange[:material/key:] Confirm New Password", type="password", placeholder="Re-enter new password...")
                    fc1, fc2 = st.columns(2)
                    b_save = fc1.form_submit_button("Save & Continue", icon=":material/save:", type="primary", use_container_width=True)
                    b_out = fc2.form_submit_button("Logout", icon=":material/logout:", use_container_width=True)
                if b_out:
                    logout(); st.rerun()
                if b_save:
                    np_c, cp_c = f_np.strip(), f_cp.strip()
                    if len(np_c) < 4:
                        st.error("Password must be at least 4 characters long!", icon=":material/error:")
                    elif np_c in (blocked_pwds | {up}):
                        st.error("You cannot use a default password (e.g. 123 / 1234) or your current password!", icon=":material/error:")
                    elif np_c != cp_c:
                        st.error("New Password and Confirm Password do not match!", icon=":material/error:")
                    else:
                        cd = st.session_state.emp_dict.copy()
                        cd[st.session_state.current_user].update({"password": np_c, "must_change_pwd": False, "default_pwd": def_p})
                        save_employee_dict(cd)
                        update_cloud_session_pwd(st.session_state.get("session_token"), np_c)
                        st.session_state.flash_msg = "Password updated successfully! You can now access the application."
                        st.rerun()
        st.stop()

st.markdown("""<style>[data-testid="stMain"],section.main{padding-bottom:24px!important;}.block-container,[data-testid="stMainBlockContainer"]{flex:0 0 auto!important;height:auto!important;width:calc(100% - 36px)!important;max-width:calc(100% - 36px)!important;min-height:calc(100vh - 44px)!important;margin:18px auto 24px auto!important;padding:1.4rem 1.8rem 2rem 1.8rem!important;border:1px solid rgba(148,163,184,0.22)!important;border-radius:18px!important;background-color:rgba(148,163,184,0.035)!important;box-shadow:none!important;box-sizing:border-box!important;}[data-testid="stMetric"]{background-color:rgba(148,163,184,0.06)!important;border:1px solid rgba(148,163,184,0.18)!important;border-radius:12px!important;padding:12px 16px!important;}div[data-testid="stVerticalBlockBorderWrapper"]{border-color:rgba(148,163,184,0.2)!important;}@media (max-width:768px){[data-testid="stMain"],section.main{padding-bottom:16px!important;}.block-container,[data-testid="stMainBlockContainer"]{width:calc(100% - 14px)!important;max-width:calc(100% - 14px)!important;min-height:calc(100dvh - 26px)!important;margin:10px auto 16px auto!important;padding:1rem 0.7rem 1.5rem 0.7rem!important;border-radius:14px!important;}}</style>""" + f"<h1 style='display:flex;align-items:center;justify-content:center;gap:12px;margin:0;padding:0.2rem 0 0.8rem 0;font-weight:700;letter-spacing:-0.01em;'>{_app_logo_svg(36)}<span>Advanced Attendance & Salary Tracker</span></h1>", unsafe_allow_html=True)
if st.session_state.flash_msg:
    st.markdown(f'<div class="auto-hide-success">{_ui_svg("check", 19)}<span>{st.session_state.flash_msg}</span></div>', unsafe_allow_html=True)
    st.session_state.flash_msg = ""

hc1, hc2, hc3 = st.columns([8, 1, 1], vertical_alignment="center")
role_ico = ":blue[:material/admin_panel_settings:]" if is_admin_unlocked else ":green[:material/account_circle:]"
hc1.markdown(f"{role_ico} Logged in as: **{st.session_state.current_user}** ({st.session_state.user_role})")
if hc2.button("Sync", icon=":material/sync:", use_container_width=True, key="hdr_sync_btn"):
    st.cache_data.clear()
    st.session_state.cached_data.clear()
    st.session_state.cached_holidays = None
    se = fetch_employee_dict()
    if "_error" not in se:
        st.session_state.emp_dict = se
        st.session_state.emp_list = sorted([k for k in se if k != "Administrator"])
    st.session_state.flash_msg = "Cloud data synced!"
    st.rerun()
if hc3.button("Logout", icon=":material/logout:", use_container_width=True, key="hdr_logout_btn"):
    logout(); st.rerun()

nav_items = [
    ("Add Attendance", ":material/edit_calendar:", "att"),
    ("Holiday Calendar", ":material/calendar_month:", "hol"),
    ("Dashboard & History", ":material/analytics:", "dash"),
    ("Salary & Payroll", ":material/payments:", "sal"),
    ("Profile", ":material/person:", "prof"),
] + ([("Manage Employees", ":material/manage_accounts:", "emp")] if is_admin_unlocked else []) + [
    ("Change Password", ":material/lock_reset:", "pwd")
]
nav_options = [lbl for lbl, _, _ in nav_items]
if st.session_state.get("active_nav_tab") not in nav_options:
    ti = get_query_param("tab")
    st.session_state.active_nav_tab = nav_options[int(ti)] if (ti and str(ti).isdigit() and 0 <= int(ti) < len(nav_options)) else nav_options[0]

for idx, (col, (opt, ico, slug)) in enumerate(zip(st.columns(len(nav_items), gap="small"), nav_items)):
    bk = f"nav_active_{slug}" if st.session_state.active_nav_tab == opt else f"nav_idle_{slug}"
    if col.button(opt, icon=ico, key=bk, use_container_width=False):
        st.session_state.active_nav_tab = opt
        try:
            st.query_params["tab"] = str(idx)
        except Exception:
            pass
        st.rerun()

st.markdown("<hr style='margin:-16px 0 18px 0;border:none;border-top:1px solid rgba(128,128,128,0.22);'>", unsafe_allow_html=True)
selected_tab = st.session_state.active_nav_tab

# ==========================================
# TAB 1: ADD ATTENDANCE (MANUAL, PENDING & BULK)
# ==========================================
if selected_tab == "Add Attendance":
    entry_mode = st.radio("Choose Entry Method:", [":green[:material/edit_note:] Manual Entry", ":blue[:material/upload_file:] Bulk Upload (Excel/CSV)"], horizontal=True)
    st.divider()

    if entry_mode == ":green[:material/edit_note:] Manual Entry":
        if is_admin_unlocked:
            target_emp = st.columns([3, 7])[0].selectbox("Select Employee to Add Attendance", options=st.session_state.emp_list, index=None, placeholder="Select an Employee...")
        else:
            target_emp = st.session_state.current_user
            st.markdown(f"### Adding Attendance for: **{target_emp}**")

        today_ist = get_ist_today()
        today_sheet = get_sheet_name(today_ist)
        df_month_check = st.session_state.cached_data.setdefault(today_sheet, load_data(today_sheet))
        hols_curr = get_flat_holiday_dates()

        emp_sig = (target_emp, st.session_state.form_reset_counter)
        if st.session_state.get("synced_emp_sig") != emp_sig or "manual_entry_date" not in st.session_state:
            def_date = today_ist
            if target_emp and not df_month_check.empty:
                de = df_month_check[df_month_check["Employee Name"].astype(str).str.strip().str.lower() == target_emp.lower()].copy()
                de["RealDate"] = pd.to_datetime(de["Date"], format="%d/%m/%Y", errors="coerce")
                de = de.dropna(subset=["RealDate"])
                if not de.empty:
                    ld = de["RealDate"].dt.date.max()
                    if ld >= today_ist:
                        if _is_emp_shift_done(de, ld):
                            def_date = ld + timedelta(days=1)
                            while def_date.strftime("%d/%m/%Y") in hols_curr or def_date.weekday() == 6:
                                def_date += timedelta(days=1)
                        else:
                            def_date = ld
            st.session_state.update({"manual_entry_date": def_date, "synced_emp_sig": emp_sig})

        with st.container(border=True):
            c1, c2, c3, c4, c5, _ = st.columns([1.5, 1.5, 1, 1, 1.5, 2.5], vertical_alignment="bottom")
            entry_date = c1.date_input("Date", format="DD/MM/YYYY", key="manual_entry_date")

            date_sig = (target_emp, entry_date, st.session_state.form_reset_counter)
            if st.session_state.get("synced_date_sig") != date_sig or "manual_in_time" not in st.session_state:
                cin, cout = time(8, 0), time(18, 0)
                if target_emp and entry_date:
                    ss = get_sheet_name(entry_date)
                    df_sm = st.session_state.cached_data.setdefault(ss, load_data(ss))
                    if not df_sm.empty:
                        sub_d = df_sm[(df_sm["Employee Name"].astype(str).str.strip().str.lower() == target_emp.lower()) & (df_sm["Date"] == entry_date.strftime("%d/%m/%Y"))]
                        outs = [parse_time(t) for _, dr in sub_d.iterrows() if str(dr.get("Status", "Regular")) not in ("PL", "LWP", "Absent") for t in str(dr.get("Out Time", "")).split(',') if t.strip()]
                        if outs and max(outs).time() > time(0, 0):
                            cin = max(outs).time()
                            cout = time(18, 0) if cin < time(18, 0) else cin
                st.session_state.update({"manual_in_time": cin, "manual_out_time": cout, "manual_status": "Regular", "synced_date_sig": date_sig})

            status_opts = ["Regular", "Holiday", "PL", "LWP", "Absent"]
            if st.session_state.get("manual_status") not in status_opts:
                st.session_state["manual_status"] = "Regular"
            entry_status = c2.selectbox("Status", status_opts, key="manual_status")
            in_time = c3.time_input("In Time", key="manual_in_time")
            out_time = c4.time_input("Out Time", key="manual_out_time")
            submit = c5.button("Save Entry", icon=":material/save:", type="primary", key=f"save_btn_{st.session_state.form_reset_counter}")

        if submit:
            if not target_emp:
                st.error("Please select an Employee Name!", icon=":material/error:")
            elif out_time < in_time and entry_status not in ("PL", "LWP", "Absent"):
                st.error("Out Time cannot be before In Time for a single shift!", icon=":material/error:")
            else:
                ts = get_sheet_name(entry_date)
                df_m = st.session_state.cached_data.setdefault(ts, load_data(ts)).copy()
                ds, d_str = entry_date.strftime("%d/%m/%Y"), entry_date.strftime("%a")
                in_s, out_s = in_time.strftime("%H:%M"), out_time.strftime("%H:%M")
                df_m, res_tag = _upsert_att_entry(df_m, target_emp, ds, d_str, in_s, out_s, entry_status, hols_curr, is_admin=is_admin_unlocked)
                if res_tag == "overlap":
                    st.error(f"Overlap Error: The entered time ({in_s} to {out_s}) overlaps with an already existing entry!", icon=":material/warning:")
                else:
                    save_data(df_m, ts)
                    st.session_state.flash_msg = f"{'Additional punch added' if res_tag == 'updated' else 'Record saved'} for {target_emp} on {ds}!"
                    st.session_state.update({"filter_month_dash": ts, "last_edited": f"{target_emp}_{ds}", "form_reset_counter": st.session_state.form_reset_counter + 1})
                    st.rerun()

        st.divider()
        pend_title = (target_emp or 'All Employees') if is_admin_unlocked else target_emp
        st.subheader(f":orange[:material/pending_actions:] Pending Attendance & Bulk Entry ({pend_title})")
        all_sh = list(dict.fromkeys(get_all_sheet_names() + [today_sheet]))
        pend_opts = sorted(all_sh, key=_parse_sheet_ym, reverse=True)
        pf1, pf2, _ = st.columns([2, 3, 5], vertical_alignment="bottom")
        sel_pm = pf1.selectbox(":blue[:material/calendar_month:] Select Month", options=pend_opts, key="pend_bulk_month")
        sel_all = pf2.checkbox(":green[:material/select_all:] Select All Pending Rows", value=False, key=f"sel_all_pend_{sel_pm}_{target_emp or 'ALL'}_{st.session_state.form_reset_counter}")

        py, pm = _parse_sheet_ym(sel_pm)
        m_start, m_end = date(py, pm, 1), date(py, pm, calendar.monthrange(py, pm)[1])
        scan_end = None if (py, pm) > (today_ist.year, today_ist.month) else (today_ist if (py, pm) == (today_ist.year, today_ist.month) else m_end)
        df_ps = st.session_state.cached_data.setdefault(sel_pm, load_data(sel_pm))
        target_emps_pend = ([target_emp] if target_emp else st.session_state.emp_list) if is_admin_unlocked else ([target_emp] if target_emp else [])
        p_rows = _collect_pending_rows(df_ps, target_emps_pend, m_start, scan_end, today_ist, hols_curr, mark_val=sel_all)

        if p_rows:
            ed_p = st.data_editor(
                pd.DataFrame(p_rows), use_container_width=True, hide_index=True,
                column_config={
                    "Mark": st.column_config.CheckboxColumn("Mark", default=False),
                    "Employee Name": st.column_config.TextColumn("Employee Name", disabled=True),
                    "Date": st.column_config.TextColumn("Pending Date", disabled=True),
                    "Day": st.column_config.TextColumn("Day", disabled=True),
                    "Pending Type": st.column_config.TextColumn("Pending Type", disabled=True),
                    "Status": st.column_config.SelectboxColumn("Status", options=["Regular", "Holiday", "PL", "LWP", "Absent"], required=True),
                    "In Time": st.column_config.TextColumn("In Time", required=True),
                    "Out Time": st.column_config.TextColumn("Out Time", required=True),
                },
                key=f"pend_bulk_ed_{sel_pm}_{sel_all}_{target_emp or 'ALL'}_{st.session_state.form_reset_counter}"
            )
            if st.button("Save Selected Pending Entries", icon=":material/save:", type="primary", use_container_width=False, key="save_pending_bulk_btn"):
                to_save = ed_p[ed_p["Mark"] == True]
                if to_save.empty:
                    st.warning("Please tick at least one row in the 'Mark' column to save.", icon=":material/warning:")
                else:
                    df_t, saved, skipped = df_ps.copy(), 0, 0
                    for _, r in to_save.iterrows():
                        emp_n = str(r["Employee Name"]).strip() if is_admin_unlocked else st.session_state.current_user
                        st_v = str(r["Status"]).strip() if pd.notna(r["Status"]) else "Regular"
                        st_v = st_v if st_v in ("Regular", "Holiday", "PL", "LWP", "Absent") else "Regular"
                        it = str(r["In Time"]).strip() if pd.notna(r["In Time"]) and str(r["In Time"]).strip() else "08:00"
                        ot = str(r["Out Time"]).strip() if pd.notna(r["Out Time"]) and str(r["Out Time"]).strip() else "18:00"
                        if st_v not in ("PL", "LWP", "Absent") and parse_time(ot) < parse_time(it):
                            skipped += 1; continue
                        df_t, tag = _upsert_att_entry(df_t, emp_n, str(r["Date"]).strip(), str(r["Day"]).strip(), it, ot, st_v, hols_curr, is_admin=is_admin_unlocked)
                        if tag == "overlap":
                            skipped += 1
                        else:
                            saved += 1
                    if saved:
                        save_data(df_t, sel_pm)
                        st.session_state.update({"filter_month_dash": sel_pm, "form_reset_counter": st.session_state.form_reset_counter + 1, "flash_msg": f"{saved} pending entry(s) saved for {sel_pm}!" + (f" ({skipped} skipped)" if skipped else "")})
                        st.rerun()
                    st.error("Could not save selected entries (check for overlapping or invalid In/Out times).", icon=":material/warning:")
        else:
            st.success(f"No pending attendance for {sel_pm}!", icon=":material/check_circle:")

    elif entry_mode == ":blue[:material/upload_file:] Bulk Upload (Excel/CSV)":
        st.subheader(":blue[:material/upload_file:] Upload Monthly Excel/CSV")
        with st.columns([6, 4])[0]:
            st.markdown("**Instructions:** Columns required: `Employee Name`, `Date` (DD/MM/YYYY), `In Time` (HH:MM), `Out Time` (HH:MM), `Status` (Optional). Overlap protection auto-skips duplicates.")
            if not is_admin_unlocked:
                st.info(f"You can upload attendance records for your own profile (**{st.session_state.current_user}**) only.", icon=":material/info:")
            tpl_names = ["Manoj Kumar", "Ramesh Patel", "Suresh Desai"] if is_admin_unlocked else [st.session_state.current_user] * 3
            tpl = pd.DataFrame({"Employee Name": tpl_names, "Date": ["01/11/2026", "02/11/2026", "03/11/2026"], "In Time": ["08:00", "09:15", ""], "Out Time": ["18:00", "18:00", ""], "Status": ["Regular", "Holiday", "PL"]})
            st.download_button("Download CSV Template", tpl.to_csv(index=False).encode('utf-8'), "Attendance_Template.csv", "text/csv", icon=":material/download:")
            st.write("")
            up_f = st.file_uploader("Upload CSV or Excel file", type=["csv", "xlsx"])
            if up_f is not None:
                try:
                    df_up = pd.read_csv(up_f) if up_f.name.endswith('.csv') else pd.read_excel(up_f)
                    req = ["Employee Name", "Date", "In Time", "Out Time"]
                    if not all(c in df_up.columns for c in req):
                        st.error(f"Missing required columns! Required: {req}", icon=":material/error:")
                    else:
                        st.dataframe(df_up.head(3), use_container_width=True)
                        if st.button("Process & Upload Bulk Data", icon=":material/cloud_upload:", type="primary"):
                            ok, hols = 0, get_flat_holiday_dates()
                            allowed_map = {e.strip().lower(): e for e in (st.session_state.emp_list if is_admin_unlocked else [st.session_state.current_user])}
                            for d_val, grp in df_up.groupby('Date'):
                                d_obj = pd.to_datetime(d_val, format='%d/%m/%Y', errors='coerce').date()
                                if pd.isna(d_obj):
                                    continue
                                sn, ds, dy = get_sheet_name(d_obj), d_obj.strftime("%d/%m/%Y"), d_obj.strftime("%a")
                                df_db = st.session_state.cached_data.setdefault(sn, load_data(sn)).copy()
                                changed = False
                                for _, r in grp.iterrows():
                                    en = allowed_map.get(str(r['Employee Name']).strip().lower())
                                    if not en:
                                        continue
                                    st_v = str(r.get('Status', 'Regular')) if pd.notna(r.get('Status')) else 'Regular'
                                    st_v = st_v if st_v in ("Regular", "Holiday", "PL", "LWP", "Absent") else "Regular"
                                    iv = str(r['In Time']).strip() if pd.notna(r['In Time']) else "08:00"
                                    ov = str(r['Out Time']).strip() if pd.notna(r['Out Time']) else "18:00"
                                    df_db, tag = _upsert_att_entry(df_db, en, ds, dy, iv, ov, st_v, hols, is_admin=is_admin_unlocked)
                                    if tag != "overlap":
                                        ok += 1; changed = True
                                if changed:
                                    save_data(df_db, sn)
                            st.session_state.form_reset_counter += 1
                            st.session_state.flash_msg = f"Successfully processed {ok} valid records!"
                            st.rerun()
                except Exception as e:
                    st.error(f"Error reading file: {e}")

# ==========================================
# TAB 2: HOLIDAY CALENDAR
# ==========================================
elif selected_tab == "Holiday Calendar":
    st.subheader(":blue[:material/calendar_month:] Holiday Calendar")
    if st.session_state.cached_holidays is None:
        st.session_state.cached_holidays = load_holidays_data()
    hol_data = st.session_state.cached_holidays

    if is_admin_unlocked:
        st.info("You have Administrator access to manage holidays.", icon=":material/admin_panel_settings:")
        with st.form("add_holiday_form"):
            c1, c2, c3, c4, _ = st.columns([1.5, 1.5, 2.5, 1.5, 2], vertical_alignment="bottom")
            fd = c1.date_input("From Date", value=get_ist_today(), format="DD/MM/YYYY")
            td = c2.date_input("To Date", value=fd, format="DD/MM/YYYY")
            hr = c3.text_input("Occasion / Reason", placeholder="e.g. Diwali Holidays")
            add_h = c4.form_submit_button("Add Holiday", icon=":material/add_circle:", type="primary")
        if add_h:
            if td < fd:
                st.error("'To Date' cannot be before 'From Date'!", icon=":material/warning:")
            elif not hr.strip():
                st.error("Please enter a Reason!", icon=":material/warning:")
            else:
                dc = (td - fd).days + 1
                hol_data[str(uuid.uuid4())[:8]] = {"from": fd.strftime("%d/%m/%Y"), "to": td.strftime("%d/%m/%Y"), "reason": _fmt_proper(hr), "days": dc}
                save_holidays_data(hol_data)
                st.session_state.flash_msg = f"Holiday Range Added! ({dc} Days)"
                st.rerun()

        if hol_data:
            st.write("### :violet[:material/event_note:] Existing Holidays")
            with st.columns([6, 4])[0]:
                for hid, hi in list(hol_data.items()):
                    with st.container(border=True):
                        c1, c2, c3, c4 = st.columns([3, 3, 1.1, 1.1], vertical_alignment="center")
                        c1.write(f":blue[:material/date_range:] **{hi['from']}** to **{hi['to']}**")
                        c2.write(f":orange[:material/celebration:] {hi['reason']} ({hi['days']} Days)")
                        if c3.button("Edit", icon=":material/edit:", key=f"edit_{hid}", use_container_width=True):
                            st.session_state[f"edit_mode_{hid}"] = not st.session_state.get(f"edit_mode_{hid}", False); st.rerun()
                        if c4.button("Delete", icon=":material/delete:", key=f"del_{hid}", use_container_width=True):
                            del hol_data[hid]; save_holidays_data(hol_data)
                            st.session_state.flash_msg = "Holiday entry deleted successfully!"; st.rerun()
                        if st.session_state.get(f"edit_mode_{hid}", False):
                            with st.form(f"edit_form_{hid}"):
                                ec1, ec2, ec3, ec4 = st.columns([1.5, 1.5, 2, 1.1], vertical_alignment="bottom")
                                ef = ec1.date_input("From Date", value=datetime.strptime(hi['from'], "%d/%m/%Y").date(), format="DD/MM/YYYY", key=f"ef_{hid}")
                                et = ec2.date_input("To Date", value=datetime.strptime(hi['to'], "%d/%m/%Y").date(), format="DD/MM/YYYY", key=f"et_{hid}")
                                er = ec3.text_input("Reason", value=hi['reason'], placeholder="Enter occasion...", key=f"er_{hid}")
                                if ec4.form_submit_button("Save", icon=":material/save:", type="primary"):
                                    if et < ef:
                                        st.error("'To Date' cannot be before 'From Date'!", icon=":material/warning:")
                                    else:
                                        hol_data[hid].update({"from": ef.strftime("%d/%m/%Y"), "to": et.strftime("%d/%m/%Y"), "reason": _fmt_proper(er), "days": (et - ef).days + 1})
                                        save_holidays_data(hol_data); st.session_state[f"edit_mode_{hid}"] = False
                                        st.session_state.flash_msg = "Holiday updated!"; st.rerun()
    else:
        st.write("### :violet[:material/event_note:] Upcoming / Declared Holidays")
        if hol_data:
            df_h = pd.DataFrame([{"Reason": h['reason'], "From Date": h['from'], "To Date": h['to'], "Total Days": h['days']} for h in hol_data.values()])
            df_h['SortDate'] = pd.to_datetime(df_h['From Date'], format='%d/%m/%Y', errors='coerce')
            df_h = df_h.sort_values('SortDate').drop(columns=['SortDate']).reset_index(drop=True)
            df_h.index = range(1, len(df_h) + 1)
            st.columns([6, 4])[0].dataframe(df_h, use_container_width=True)
        else:
            st.write("No holidays declared yet.")

# ==========================================
# TAB 3: DASHBOARD & HISTORY (PARALLEL FETCH)
# ==========================================
elif selected_tab == "Dashboard & History":
    all_sh_raw = get_all_sheet_names()
    if current_month_str not in all_sh_raw:
        all_sh_raw.insert(0, current_month_str)

    cf1, cf2, _ = st.columns([2, 3.5, 4.5])
    selected_sheet = cf1.selectbox(":blue[:material/calendar_month:] Select Month to View", ["All Months"] + all_sh_raw, key="filter_month_dash")
    if is_admin_unlocked:
        selected_emps = cf2.multiselect(":violet[:material/group:] Select Employee(s)", options=st.session_state.emp_list, placeholder="All Employees (Select 1 or more...)", key="admin_emp_multiselect")
        selected_emp = selected_emps[0] if len(selected_emps) == 1 else "All Employees"
    else:
        selected_emps, selected_emp = [st.session_state.current_user], st.session_state.current_user

    hols_hl = get_flat_holiday_dates()
    if selected_sheet == "All Months":
        sheets_all = get_all_sheet_names()
        missing = [s for s in sheets_all if s not in st.session_state.cached_data]
        if missing:
            def _get_raw(sn):
                try:
                    r = http.get(f"{FIREBASE_URL}/{requests.utils.quote(str(sn))}.json", timeout=10)
                    return sn, (r.json() if r.status_code == 200 else None)
                except Exception:
                    return sn, None
            with ThreadPoolExecutor(max_workers=min(8, len(missing))) as ex:
                for sn, raw_d in ex.map(_get_raw, missing):
                    st.session_state.cached_data[sn] = _build_att_df(raw_d, hols_hl)
        dfs = [st.session_state.cached_data[s].assign(_Original_Sheet=s, _Original_Index=st.session_state.cached_data[s].index) for s in sheets_all if not st.session_state.cached_data.get(s, pd.DataFrame()).empty]
        df_disp = pd.concat(dfs, ignore_index=True) if dfs else pd.DataFrame()
    else:
        dft = st.session_state.cached_data.setdefault(selected_sheet, load_data(selected_sheet))
        df_disp = dft.assign(_Original_Sheet=selected_sheet, _Original_Index=dft.index) if not dft.empty else pd.DataFrame()

    if not df_disp.empty:
        df_disp["RealDate"] = pd.to_datetime(df_disp["Date"], format="%d/%m/%Y")
        df_disp = df_disp.sort_values(by=["Employee Name", "RealDate"]).drop(columns=["RealDate"]).reset_index(drop=True).fillna("")
        if selected_emps:
            low_set = {e.strip().lower() for e in selected_emps}
            df_disp = df_disp[df_disp["Employee Name"].astype(str).str.strip().str.lower().isin(low_set)]
        for c in ATT_COLUMNS + ["_Original_Sheet", "_Original_Index"]:
            if c not in df_disp.columns:
                df_disp[c] = ""
        df_disp = df_disp[ATT_COLUMNS + ["_Original_Sheet", "_Original_Index"]]
        st.divider()

    if df_disp.empty:
        st.warning("No records found with the current filters.")
    else:
        reg_m, ot_m, late_m, out_m = (_sum_col_mins(df_disp, c) for c in ("Total Hours", "OT Hours", "Late Hours", "Out Hours"))
        pl_cnt = int((df_disp["Status"] == "PL").sum())
        abs_cnt = int(df_disp["Status"].isin(["LWP", "Absent"]).sum())

        st.subheader(f":violet[:material/analytics:] Summary Data ({selected_emps[0]})" if len(selected_emps) == 1 else (f":violet[:material/analytics:] Summary Data ({len(selected_emps)} Employees Selected)" if len(selected_emps) > 1 else ":violet[:material/analytics:] Master Attendance Data (All Employees)"))
        for col, lbl, val in zip(st.columns(5), (":blue[:material/schedule:] Total Working Hrs", ":orange[:material/more_time:] Total OT Hrs", ":red[:material/warning:] Total Late/Out Hrs", ":green[:material/beach_access:] Paid Leaves (PL)", ":red[:material/event_busy:] Absent (LWP)"), (_mins_to_hm(reg_m), _mins_to_hm(ot_m), _mins_to_hm(late_m + out_m), pl_cnt, abs_cnt)):
            col.metric(lbl, val)
        st.write(""); st.divider()

        hc1, hc2 = st.columns([8, 2], vertical_alignment="center")
        hc1.subheader(":blue[:material/list_alt:] Attendance Records")
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine='openpyxl') as w:
            sn_exp = selected_sheet if selected_sheet != "All Months" else "All_Months"
            if selected_emp != "All Employees":
                dfe = df_disp.drop(columns=["_Original_Sheet", "_Original_Index", "Employee Name"], errors='ignore')
                dfe.to_excel(w, index=False, startrow=2, sheet_name=sn_exp)
                ws = w.sheets[sn_exp]
                ca, tb = Alignment(horizontal='center', vertical='center'), Border(*(Side(style='thin'),) * 4)
                fills = {k: PatternFill('solid', fgColor=v) for k, v in {'r': 'FF4C4C', 'g': 'D9D9D9', 'y': 'FFFF00', 't': 'FFF2CC', 'h': 'B3D9FF'}.items()}
                ws.merge_cells('A1:B1'); ws.merge_cells('C1:D1')
                ws['A1'], ws['C1'] = "Employee Name :", selected_emp
                for ref, fl in (('A1', fills['g']), ('C1', fills['y'])):
                    ws[ref].fill, ws[ref].font, ws[ref].alignment = fl, Font(bold=True), ca
                for r in ws['A1:D1']:
                    for c in r:
                        c.border = tb
                for ci in range(1, 10):
                    c = ws.cell(3, ci); c.fill, c.font, c.alignment, c.border = fills['g'], Font(bold=True), ca, tb
                max_r = 3 + len(dfe)
                for ri in range(4, max_r + 1):
                    is_s = ws.cell(ri, 2).value == "Sun"
                    is_h = ws.cell(ri, 9).value == "Holiday" or str(ws.cell(ri, 1).value) in hols_hl
                    for ci in range(1, 10):
                        c = ws.cell(ri, ci); c.alignment, c.border = ca, tb
                        if is_s:
                            c.fill, c.font = fills['r'], Font(color="FFFFFF", bold=True)
                        elif is_h:
                            c.fill, c.font = fills['h'], Font(color="000000", bold=True)
                tr = max_r + 2
                ws.merge_cells(start_row=tr, start_column=3, end_row=tr, end_column=4)
                for ci, val in ((3, "TOTAL"), (5, _mins_to_hm(late_m)), (6, _mins_to_hm(out_m)), (7, _mins_to_hm(reg_m)), (8, _mins_to_hm(ot_m))):
                    ws.cell(tr, ci, val)
                for ci in range(1, 10):
                    c = ws.cell(tr, ci); c.border, c.fill, c.font, c.alignment = tb, fills['t'], Font(bold=True, size=12), ca
                for ri in range(1, ws.max_row + 1):
                    ws.row_dimensions[ri].height = 6 if ri in (2, max_r + 1) else 18
                for ci in range(1, ws.max_column + 1):
                    ws.column_dimensions[get_column_letter(ci)].width = max([len(str(ws.cell(r, ci).value or "")) for r in range(3, ws.max_row + 1)] + [8]) + 3
            else:
                dfe = df_disp.drop(columns=["_Original_Sheet", "_Original_Index"], errors='ignore')
                dfe.to_excel(w, index=False, sheet_name=sn_exp)
                ws = w.sheets[sn_exp]
                for c in ws[1]:
                    c.fill, c.font = PatternFill('solid', fgColor='D9D9D9'), Font(bold=True)
                for col_c in ws.columns:
                    ws.column_dimensions[get_column_letter(col_c[0].column)].width = max(len(str(c.value)) for c in col_c) + 2
        hc2.download_button("Download Excel", buf.getvalue(), f"Attendance_{selected_sheet}.xlsx".replace(" ", "_"), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", icon=":material/download:")
        st.markdown(":orange[:material/lightbulb:] **Tip:** Click Edit or Delete to manage individual records.")

        for _, row in df_disp.iterrows():
            sc = "#ff4c4c" if row['Day'] == 'Sun' else ("#4da6ff" if (row['Status'] == 'Holiday' or row['Date'] in hols_hl) else ("#ffb366" if row['Status'] in ('PL', 'LWP', 'Absent') else ("#ffff66" if st.session_state.last_edited == f"{row['Employee Name']}_{row['Date']}" else "#5cd65c")))
            can_ed = is_admin_unlocked or (is_employee_unlocked and row['Employee Name'].strip().lower() == st.session_state.current_user.strip().lower())
            oi, osht = row['_Original_Index'], row['_Original_Sheet']

            with st.columns([8, 2])[0]:
                with st.container(border=True):
                    cols_r = st.columns([6, 1, 1], vertical_alignment="center") if can_ed else st.columns([7, 1], vertical_alignment="center")
                    cols_r[0].markdown(f"""<div style="border-left:5px solid {sc};padding:4px 15px;border-radius:2px;"><span style="color:var(--text-color);opacity:0.7;font-size:0.9em;margin-right:15px;">{row['Date']} ({row['Day']})</span><strong style="font-size:1.05em;margin-right:15px;color:var(--text-color);">{row['Employee Name']}</strong><span style="font-size:0.95em;color:var(--text-color);opacity:0.8;">{row['Status']} | In: {row['In Time']} - Out: {row['Out Time']} | Total: <b>{row['Total Hours']}</b> <span style="font-size:0.9em;">(OT: {row['OT Hours']} | Late: {row['Late Hours']} | Out: {row['Out Hours']})</span></span></div>""", unsafe_allow_html=True)

                    if can_ed:
                        if cols_r[1].button("Edit", icon=":material/edit:", key=f"e_{oi}_{osht}", use_container_width=True):
                            st.session_state.update({"edit_row": {"index": oi, "sheet": osht, "data": row}, "del_row": None}); st.rerun()
                        if cols_r[2].button("Del", icon=":material/delete:", key=f"d_{oi}_{osht}", use_container_width=True):
                            st.session_state.update({"del_row": {"index": oi, "sheet": osht, "data": row}, "edit_row": None}); st.rerun()

                        if st.session_state.edit_row and st.session_state.edit_row["index"] == oi and st.session_state.edit_row["sheet"] == osht:
                            st.markdown("---")
                            rd = st.session_state.edit_row["data"]
                            with st.form(f"edit_form_hist_{oi}_{osht}"):
                                ce1, ce2, ce3, ce4, ce5, ce6 = st.columns([1.4, 1.4, 1, 1, 1, 1], vertical_alignment="bottom")
                                e_dt = ce1.date_input("Date", value=datetime.strptime(rd["Date"], "%d/%m/%Y").date(), format="DD/MM/YYYY")
                                stats = ["Regular", "Holiday", "PL", "LWP", "Absent"]
                                e_st = ce2.selectbox("Status", stats, index=stats.index(rd.get("Status", "Regular")) if rd.get("Status") in stats else 0)
                                e_in = ce3.text_input("In Time", value=rd["In Time"], placeholder="HH:MM")
                                e_out = ce4.text_input("Out Time", value=rd["Out Time"], placeholder="HH:MM")
                                b_u, b_c = ce5.form_submit_button("Save", icon=":material/save:", type="primary", use_container_width=True), ce6.form_submit_button("Cancel", icon=":material/close:", use_container_width=True)
                                if b_u:
                                    en, dse, ns = rd["Employee Name"].strip().title(), e_dt.strftime("%d/%m/%Y"), get_sheet_name(e_dt)
                                    df_o = st.session_state.cached_data.setdefault(osht, load_data(osht)).copy()
                                    if ns == osht:
                                        tc = df_o.drop(oi, errors='ignore')
                                        dup = not tc[(tc["Employee Name"].astype(str).str.strip().str.lower() == en.lower()) & (tc["Date"] == dse)].empty
                                    else:
                                        df_n = st.session_state.cached_data.setdefault(ns, load_data(ns)).copy()
                                        dup = not df_n[(df_n["Employee Name"].astype(str).str.strip().str.lower() == en.lower()) & (df_n["Date"] == dse)].empty
                                    if dup:
                                        st.error("An entry for this employee on this date already exists!", icon=":material/warning:")
                                    else:
                                        dye = e_dt.strftime("%a")
                                        th, lh, oh, oth = calculate_times(e_in, e_out, dye, e_st, dse in hols_hl)
                                        it_s, ot_s = ("00:00", "00:00") if e_st in ("PL", "LWP", "Absent") else (e_in, e_out)
                                        ur = pd.DataFrame([{"Employee Name": en, "Date": dse, "Day": dye, "In Time": it_s, "Out Time": ot_s, "Late Hours": lh, "Out Hours": oh, "Total Hours": th, "OT Hours": oth, "Status": e_st}])
                                        if ns == osht:
                                            ur.index = [oi]; df_o.update(ur); save_data(df_o, osht)
                                        else:
                                            save_data(df_o.drop(oi, errors='ignore'), osht); save_data(pd.concat([df_n, ur], ignore_index=True), ns)
                                        st.session_state.update({"edit_row": None, "form_reset_counter": st.session_state.form_reset_counter + 1, "flash_msg": "Record updated successfully!"}); st.rerun()
                                if b_c:
                                    st.session_state.edit_row = None; st.rerun()

                        elif st.session_state.del_row and st.session_state.del_row["index"] == oi and st.session_state.del_row["sheet"] == osht:
                            st.markdown("---")
                            st.warning(f"Are you sure you want to delete this record for {row['Employee Name']}?", icon=":material/warning:")
                            cy, cn = st.columns([1.2, 9.8])
                            if cy.button("Yes", icon=":material/delete:", type="primary", key=f"conf_d_{oi}_{osht}"):
                                df_o = st.session_state.cached_data.setdefault(osht, load_data(osht)).copy()
                                save_data(df_o.drop(oi, errors='ignore'), osht)
                                st.session_state.update({"del_row": None, "form_reset_counter": st.session_state.form_reset_counter + 1, "flash_msg": "Entry permanently deleted!"}); st.rerun()
                            if cn.button("Cancel", key=f"canc_d_{oi}_{osht}"):
                                st.session_state.del_row = None; st.rerun()

# ==========================================
# TAB 4: SALARY & PAYROLL (AUTO HOLIDAYS + MASTER EXPORT)
# ==========================================
elif selected_tab == "Salary & Payroll":
    all_profiles = load_profiles()
    sal_cfg = {c: st.column_config.NumberColumn(format="₹ %,.0f") for c in MONEY_COLS}
    sal_cfg["TDS"] = st.column_config.NumberColumn(format="₹ %,.2f")
    for pc in ("Opening PL", "PL Used", "PL Balance"):
        sal_cfg[pc] = st.column_config.NumberColumn(format="%d")

    sal_emp = st.columns([3, 7])[0].selectbox(":violet[:material/person:] Select Employee for Salary", options=st.session_state.emp_list, placeholder="Select Employee...", key="sal_emp_select") if (is_admin_unlocked and st.session_state.emp_list) else ("" if is_admin_unlocked else st.session_state.current_user)

    if not sal_emp:
        st.info("No employees found. Please add employees in 'Manage Employees' first.")
    else:
        _, emp_prof = find_profile_data(all_profiles, sal_emp)
        df_sr = load_salary_history(sal_emp)
        has_hist = not df_sr.empty
        now_s = get_ist_now()
        curr_m, curr_y = now_s.strftime("%b"), now_s.year
        is_new, df_ss = True, pd.DataFrame()
        if has_hist:
            dfc = clean_salary_df(df_sr)
            if not dfc.empty:
                is_new = False
                dfc['Year'] = pd.to_numeric(dfc['Year'], errors='coerce').fillna(curr_y).astype(int)
                dfc['Month'] = dfc['Month'].apply(normalize_month_str)
                dfc['Month_Num'] = dfc['Month'].map(MONTH_DICT).fillna(0).astype(int)
                df_ss = dfc.sort_values(['Year', 'Month_Num']).reset_index(drop=True)

        def_m, def_y = curr_m, curr_y
        if not is_new and not df_ss.empty:
            lr = df_ss.iloc[-1]
            lm = normalize_month_str(lr.get("Month", ""))
            if lm in MONTH_ORDER:
                li = MONTH_ORDER.index(lm)
                def_m, def_y = (MONTH_ORDER[li + 1], int(lr.get("Year", curr_y))) if li < 11 else ('Jan', int(lr.get("Year", curr_y)) + 1)

        kb = f"{st.session_state.sal_form_key}_{sal_emp.strip()}"
        with st.container(border=True):
            cm, cy, cu, ce = st.columns([1.2, 1.2, 1.3, 2.3], vertical_alignment="bottom")
            unlock = cu.checkbox(":orange[:material/lock_open:] Edit Any Month", value=False, key=f"sal_unlock_{kb}") if not is_new else True
            sel_m = cm.selectbox(":blue[:material/calendar_month:] Month", MONTH_ORDER, index=MONTH_ORDER.index(def_m) if def_m in MONTH_ORDER else 0, disabled=(not is_new and not unlock), key=f"sal_m_{kb}")
            sel_y = cy.number_input(":violet[:material/calendar_today:] Year", min_value=2024, max_value=2030, value=def_y, disabled=(not is_new and not unlock), key=f"sal_y_{kb}")
            ce.text_input("Employee Name", value=sal_emp, disabled=True)

            sm_num = MONTH_DICT.get(normalize_month_str(sel_m), 1)
            m_days = calendar.monthrange(int(sel_y), sm_num)[1]
            suns = sum(1 for w in calendar.monthcalendar(int(sel_y), sm_num) if w[6] != 0)
            phols = count_public_holidays_in_month(int(sel_y), sm_num)
            auto_wd = max(0, m_days - suns - phols)
            auto_wh = float(auto_wd * 10)
            st.caption(f":blue[:material/date_range:] **{sel_m}'{int(sel_y)} Calendar:** {m_days} Days − {suns} Sundays − {phols} Public Holidays = **{auto_wd} Working Days ({int(auto_wh)} Hrs)**")

        prof_ctc = _safe_float(emp_prof.get("base_salary"))
        fd = {"CTC": prof_ctc, "Working_Hrs": auto_wh, "Food": 0.0, "Gratuity": 0.0, "PT": 200.0, "PF": 0.0, "Bonus": 0.0, "Advance": 0.0, "Difference": 0.0, "TDS": 0.0, "ESIC": 0.0, "PL_Used": 0}
        open_pl, is_edit, rex = 0, False, None
        if not is_new and not df_ss.empty:
            df_ss['_ym'] = df_ss['Year'] * 12 + df_ss['Month_Num']
            sym = int(sel_y) * 12 + sm_num
            ex_r = df_ss[df_ss['_ym'] == sym]
            if not ex_r.empty:
                is_edit, rex = True, ex_r.iloc[-1]
                for fk, col_k, dv in (("CTC", "CTC", 0), ("Food", "Food", 0), ("Gratuity", "Gratuity", 0), ("PT", "PT", 200), ("PF", "PF", 0), ("Bonus", "Bonus", 0), ("Advance", "Advance", 0), ("Difference", "Difference", 0), ("TDS", "TDS", 0), ("ESIC", "ESIC", 0)):
                    fd[fk] = _safe_float(rex.get(col_k), dv)
                fd["Working_Hrs"] = _safe_float(rex.get("Working Hrs")) or auto_wh
                fd["PL_Used"], open_pl = int(_safe_float(rex.get("PL Used"))), int(_safe_float(rex.get("Opening PL")))
            else:
                prev = df_ss[df_ss['_ym'] < sym]
                if not prev.empty:
                    rr = prev.iloc[-1]; open_pl = int(_safe_float(rr.get("PL Balance"))) + (sym - int(rr['_ym']))
                else:
                    rr = df_ss.iloc[0]; open_pl = max(0, int(_safe_float(rr.get("Opening PL"))) - (int(rr['_ym']) - sym))
                fd["CTC"] = prof_ctc or _safe_float(rr.get("CTC"))
                for fk, dv in (("PT", 200), ("PF", 0), ("TDS", 0), ("ESIC", 0)):
                    fd[fk] = _safe_float(rr.get(fk), dv)

        att = fetch_attendance_totals_for_salary(sal_emp, sel_m, int(sel_y))
        if is_edit and rex is not None and not any(att.values()):
            drh, drm = parse_hm_tuple(rex.get("Present Hrs", "0:00"))
            dlh, dlm = parse_hm_tuple(rex.get("Late Hrs", "0:00"))
            doh, dom = parse_hm_tuple(rex.get("Out Hrs", "0:00"))
            dth, dtm = parse_hm_tuple(rex.get("OT Hrs", "0:00"))
        else:
            drh, drm, dlh, dlm, doh, dom, dth, dtm = att["reg_h"], att["reg_m"], att["late_h"], att["late_m"], att["out_h"], att["out_m"], att["ot_h"], att["ot_m"]
        def_plu = fd["PL_Used"] if is_edit else att["pl_days"]
        def_food = float(fd["Food"]) if is_edit else float(att["pres_days"] * 11)

        fk = f"{kb}_{sel_m}_{int(sel_y)}_{int(open_pl)}_{phols}_{att['pres_days']}_{st.session_state.form_reset_counter}"
        with st.container(border=True):
            col1, col_ln, col2 = st.columns([1, 0.04, 1])
            with col1:
                st.subheader(":green[:material/payments:] Basic Details (Auto-Synced from Attendance)")
                c11, c12 = st.columns(2)
                with c11:
                    ctc_sal = st.number_input("CTC Salary (₹)", value=float(fd["CTC"]), format="%.0f", key=f"s_ctc_{fk}")
                    pc1, pc2 = st.columns(2)
                    p_hi = pc1.number_input("Present Hrs", value=int(drh), step=1, key=f"s_ph_{fk}")
                    p_mi = pc2.number_input("Present Mins", value=int(drm), min_value=0, max_value=59, step=1, key=f"s_pm_{fk}")
                    if is_new:
                        open_pl = st.number_input("Opening PL Balance", value=0, step=1, key=f"s_opl_{fk}")
                    else:
                        st.text_input("Opening PL Balance (Auto)", value=str(int(open_pl)), disabled=True, key=f"open_pl_auto_{fk}")
                    used_pl = st.number_input("PL Used", value=int(def_plu), step=1, key=f"s_plu_{fk}")
                with c12:
                    work_hrs = st.number_input("Working Hrs", value=float(fd["Working_Hrs"]), min_value=0.0, step=10.0, format="%.0f", key=f"work_hrs_{fk}")
                    lc1, lc2 = st.columns(2)
                    l_hi = lc1.number_input("Late Hrs", value=int(dlh), step=1, key=f"s_lh_{fk}")
                    l_mi = lc2.number_input("Late Mins", value=int(dlm), min_value=0, max_value=59, step=1, key=f"s_lm_{fk}")
                    ec1, ec2 = st.columns(2)
                    e_hi = ec1.number_input("Out Hrs", value=int(doh), step=1, key=f"s_eh_{fk}")
                    e_mi = ec2.number_input("Out Mins", value=int(dom), min_value=0, max_value=59, step=1, key=f"s_em_{fk}")
                    oc1, oc2 = st.columns(2)
                    o_hi = oc1.number_input("OT Hrs", value=int(dth), step=1, key=f"s_oh_{fk}")
                    o_mi = oc2.number_input("OT Mins", value=int(dtm), min_value=0, max_value=59, step=1, key=f"s_om_{fk}")
            col_ln.markdown('<style>.sal-vline{width:2px;background-color:rgba(128,128,128,0.25);height:450px;margin:30px auto 0 auto;border-radius:2px;}@media (max-width:768px){.sal-vline{display:none;}}</style><div class="sal-vline"></div>', unsafe_allow_html=True)
            with col2:
                st.subheader(":red[:material/receipt_long:] Deductions & Additions")
                c21, c22 = st.columns(2)
                with c21:
                    food = st.number_input("Food (₹)", value=float(def_food), format="%.0f", key=f"s_fd_{fk}")
                    pt_tax = st.number_input("PT Tax (₹)", value=float(fd["PT"]), format="%.0f", key=f"s_pt_{fk}")
                    pf = st.number_input("PF (₹)", value=float(fd["PF"]), format="%.0f", key=f"s_pf_{fk}")
                    tds = st.number_input("TDS (₹)", value=float(fd["TDS"]), format="%.2f", key=f"s_tds_{fk}")
                    bonus = st.number_input("Bonus (₹)", value=float(fd["Bonus"]), format="%.0f", key=f"s_bon_{fk}")
                with c22:
                    gratuity = st.number_input("Gratuity (₹)", value=float(fd["Gratuity"]), format="%.0f", key=f"s_gra_{fk}")
                    advance = st.number_input("Loan/Advance (₹)", value=float(fd["Advance"]), format="%.0f", key=f"s_adv_{fk}")
                    esic = st.number_input("ESIC (₹)", value=float(fd["ESIC"]), format="%.0f", key=f"s_esi_{fk}")
                    diff_v = st.number_input("Difference (₹)", value=float(fd["Difference"]), format="%.0f", key=f"s_dif_{fk}")

                    wh = float(work_hrs or 0.0)
                    fin_pl = int(open_pl) - int(used_pl)
                    lt_m, out_m, ot_m, pay_m = l_hi * 60 + l_mi, e_hi * 60 + e_mi, o_hi * 60 + o_mi, p_hi * 60 + p_mi
                    tot_m = max(0, pay_m + int(used_pl) * 600)
                    ded_m = max(0, (lt_m + out_m) - 120)
                    net_m = max(0, tot_m - ded_m)
                    lwp_m = max(0, int(round(wh * 60)) - net_m) if wh > 0 else ded_m
                    extra_pl_m = max(0, net_m - int(round(wh * 60))) if wh > 0 else 0
                    tph_str = _mins_to_hm(max(0, tot_m + ot_m - ded_m), pad=False)
                    act_sal = ctc_sal - gratuity - bonus
                    hr_r = act_sal / wh if wh > 0 else 0.0
                    lwp_v = round(((lwp_m // 60) * hr_r) + ((lwp_m % 60) * (hr_r / 60.0)))
                    extra_pl_v = round((extra_pl_m / 60.0) * hr_r)
                    ot_sal = round((ot_m / 60.0) * hr_r)
                    in_hand = round((act_sal + extra_pl_v + ot_sal) - (lwp_v + pt_tax + pf + tds + esic + advance + food))
                    pay_sal, bank_sal = in_hand - ot_sal, in_hand + diff_v
                    pres_str, fin_str, lt_s, ea_s, ot_s = f"{int(p_hi)}:{int(p_mi):02d}", _mins_to_hm(tot_m, False), _mins_to_hm(lt_m, False), _mins_to_hm(out_m, False), _mins_to_hm(ot_m, False)

                    _th = getattr(getattr(st, "context", None), "theme", None)
                    _tt = (_th.get("type") if isinstance(_th, dict) else getattr(_th, "type", None)) if _th else None
                    _is_lt = (str(_tt or "").lower() == "light")
                    if _is_lt:
                        box_bg = "#e8f5e9" if in_hand >= 0 else "#fdecea"
                        box_bd = "#16a34a" if in_hand >= 0 else "#dc2626"
                        val_cl = "#14532d" if in_hand >= 0 else "#991b1b"
                        pay_st = "color:#1f2937;font-weight:600;"
                        sub_st = "color:#1f2937;font-weight:500;"
                    else:
                        box_bg = "rgba(28,74,34,0.45)" if in_hand >= 0 else "rgba(74,28,28,0.45)"
                        box_bd = "#2ecc71" if in_hand >= 0 else "#ff6b6b"
                        val_cl = "#99ff99" if in_hand >= 0 else "#ff9999"
                        pay_st = "opacity:0.85;"
                        sub_st = "opacity:0.75;"
                    _lt_css = "" if _tt else (
                        "<style>@media (prefers-color-scheme:light){"
                        f".live-sal-card{{background:{'#e8f5e9' if in_hand >= 0 else '#fdecea'}!important;border-color:{'#16a34a' if in_hand >= 0 else '#dc2626'}!important;}}"
                        f".live-sal-val{{color:{'#14532d' if in_hand >= 0 else '#991b1b'}!important;}}"
                        ".live-sal-pay,.live-sal-sub{color:#1f2937!important;opacity:1!important;font-weight:600!important;}"
                        "}</style>"
                    )
                    bank_part = f" &nbsp;|&nbsp; <span style='font-size:0.8rem;opacity:0.85;font-weight:500;'>Bank: ₹ {int(bank_sal):,}</span>" if diff_v != 0 else ""
                    st.markdown(
                        f"{_lt_css}"
                        f"<div style='display:flex;align-items:center;gap:6px;font-size:14px;margin-bottom:5px;color:var(--text-color);'>{_ui_svg('bolt', 16)}<span>Live In-Hand Salary</span></div>"
                        f"<div class='live-sal-card' style='background:{box_bg};border:1px solid {box_bd};border-radius:8px;min-height:40px;padding:6px 12px;display:flex;align-items:center;justify-content:space-between;'>"
                        f"<span class='live-sal-val' style='color:{val_cl};font-size:1.05rem;font-weight:700;'>₹ {int(in_hand):,}{bank_part}</span>"
                        f"<span class='live-sal-pay' style='font-size:0.78rem;{pay_st}'>Pay: {tph_str}</span></div>"
                        f"<div class='live-sal-sub' style='font-size:0.76rem;{sub_st}margin-top:4px;'>LWP: ₹ {int(lwp_v):,} &nbsp;|&nbsp; OT: ₹ {int(ot_sal):,} &nbsp;|&nbsp; PL Bal: {fin_pl}</div>",
                        unsafe_allow_html=True
                    )

            st.markdown('<style>@media (min-width:769px){.st-key-sal_save_cloud_btn{width:100%!important;display:flex!important;justify-content:center!important;}.st-key-sal_save_cloud_btn button{width:auto!important;padding:0 22px!important;height:40px!important;min-height:40px!important;}}@media (max-width:768px){.st-key-sal_save_cloud_btn button{width:100%!important;min-height:44px!important;height:44px!important;margin-top:6px!important;}div[data-testid="stVerticalBlockBorderWrapper"]:has(.sal-live-marker) [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"]{display:flex!important;flex-direction:row!important;flex-wrap:nowrap!important;gap:8px!important;}div[data-testid="stVerticalBlockBorderWrapper"]:has(.sal-live-marker) [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"]>[data-testid="stColumn"],div[data-testid="stVerticalBlockBorderWrapper"]:has(.sal-live-marker) [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"]>[data-testid="column"]{flex:1 1 48%!important;min-width:0!important;}}</style><span class="sal-live-marker"></span>', unsafe_allow_html=True)
            save_sal = st.button("Calculate & Save Salary to Cloud", icon=":material/save:", type="primary", use_container_width=False, key="sal_save_cloud_btn")

        if save_sal:
            st.session_state.sal_calc_result = {
                "name": sal_emp, "month": sel_m, "year": int(sel_y),
                "slip_data": {
                    "work_hrs_str": f"{int(wh)}:00", "ctc": ctc_sal, "bonus": bonus, "gratuity": gratuity, "actual_salary": act_sal,
                    "present_hrs": pres_str, "pl_used": used_pl, "pl_balance": fin_pl, "ot_hrs": ot_s, "late_hrs": lt_s, "out_hrs": ea_s,
                    "pay_hrs": tph_str, "pt": pt_tax, "pf": pf, "tds": tds, "esic": esic, "advance": advance, "food": food,
                    "lwp_val": lwp_v, "difference": diff_v, "pay_salary_val": pay_sal, "ot_sal": ot_sal, "in_hand_salary": in_hand, "bank_salary_val": bank_sal
                }
            }
            nr = reorder_salary_columns(pd.DataFrame([{
                "Date": get_ist_now().strftime("%d-%m-%Y"), "Name": sal_emp, "Month": sel_m, "Year": int(sel_y), "CTC": ctc_sal,
                "Working Hrs": wh, "Present Hrs": pres_str, "Late Hrs": lt_s, "Out Hrs": ea_s, "OT Hrs": ot_s,
                "Final Present Hrs": fin_str, "Total Pay Hrs": tph_str, "Opening PL": open_pl, "PL Used": used_pl, "PL Balance": fin_pl,
                "OT Salary": ot_sal, "Net Salary": bank_sal, "In Hand Salary": in_hand, "LWP": lwp_v, "Food": food,
                "Gratuity": gratuity, "PT": pt_tax, "PF": pf, "TDS": tds, "ESIC": esic, "Advance": advance, "Bonus": bonus, "Difference": diff_v
            }]))
            df_ex = load_salary_history(sal_emp)
            if not df_ex.empty:
                df_ex = clean_salary_df(df_ex)
                df_ex = df_ex[~((df_ex['Month'].apply(normalize_month_str) == sel_m) & (pd.to_numeric(df_ex['Year'], errors='coerce').fillna(0).astype(int) == int(sel_y)))]
                df_cb = pd.concat([df_ex, nr], ignore_index=True)
                df_cb['Year'] = pd.to_numeric(df_cb['Year'], errors='coerce').fillna(curr_y).astype(int)
                df_cb['Month'] = df_cb['Month'].apply(normalize_month_str)
                df_cb['MN'] = df_cb['Month'].map(MONTH_DICT).fillna(0).astype(int)
                df_cb = df_cb.sort_values(['Year', 'MN']).reset_index(drop=True)
                ui = df_cb.index[(df_cb['Month'] == sel_m) & (df_cb['Year'] == int(sel_y))].tolist()[0]
                if ui < len(df_cb) - 1:
                    df_cb = recalculate_future_pl(df_cb, ui)
                save_salary_history(sal_emp, reorder_salary_columns(df_cb.drop(columns=['MN'])))
            else:
                save_salary_history(sal_emp, nr)

            st.session_state.sal_form_key += 1
            st.session_state.flash_msg = f"Salary Saved! {sal_emp} ({sel_m}'{int(sel_y)}) | PL Bal: {fin_pl} | OT: ₹ {int(ot_sal):,} | LWP: ₹ {int(lwp_v):,}" + (f" | PF: ₹ {int(pf):,}" if pf > 0 else "") + f" | In Hand: ₹ {int(in_hand):,}"
            st.rerun()

        if st.session_state.get('sal_calc_result') and st.session_state.sal_calc_result['name'] == sal_emp:
            rs = st.session_state.sal_calc_result
            _, d1, d2, _ = st.columns([2, 1.2, 1.2, 2])
            _render_slip_downloads(rs['slip_data'], rs['name'], rs['month'], rs['year'], find_profile_data(all_profiles, rs['name'])[1], d1, d2, kp="latest_sal", lbl_x="Download Excel Slip", lbl_p="Download PDF Slip")

        if has_hist:
            st.divider()
            st.subheader(f":violet[:material/history:] Salary History: {sal_emp}")
            hdf = clean_salary_df(df_sr)
            if 'Month' in hdf.columns:
                hdf['Month'] = hdf['Month'].apply(normalize_month_str)
                hdf['_sm'] = hdf['Month'].map(MONTH_DICT).fillna(0).astype(int)
                if 'Year' in hdf.columns:
                    hdf['Year'] = pd.to_numeric(hdf['Year'], errors='coerce').fillna(curr_y).astype(int)
                    hdf = hdf.sort_values(['Year', '_sm']).drop(columns=['_sm']).reset_index(drop=True)
                else:
                    hdf = hdf.sort_values('_sm').drop(columns=['_sm']).reset_index(drop=True)
            hdf = reorder_salary_columns(hdf)
            hl = lambda col: (['background-color:#4a1c1c;color:#ff9999;font-weight:bold'] * len(col)) if col.name == 'Net Salary' else ((['background-color:#1c4a22;color:#99ff99;font-weight:bold'] * len(col)) if col.name == 'In Hand Salary' else [''] * len(col))
            ed_sal = st.data_editor(hdf.style.apply(hl, axis=0), use_container_width=True, num_rows="dynamic", key=f"sal_editor_{sal_emp.lower().replace(' ', '_')}", column_config=sal_cfg)
            if not hdf.equals(ed_sal):
                save_salary_history(sal_emp, ed_sal); st.toast("Salary Cloud Record updated!", icon=":material/check_circle:"); st.rerun()

            st.write("")
            with st.container(border=True):
                st.markdown("#### :green[:material/download:] Download Slip from History")
                hs1, hs2, hs3, _ = st.columns([2, 0.8, 0.8, 4.4], vertical_alignment="bottom")
                h_opts = list(dict.fromkeys([f"{normalize_month_str(r.get('Month', ''))} - {int(r.get('Year', curr_y))}" for _, r in hdf.iterrows()]))
                sel_ho = hs1.selectbox("Select Month & Year:", h_opts, key=f"sal_hist_sel_{sal_emp}")
                if sel_ho:
                    sm, sy = sel_ho.split(" - ")
                    hr = hdf[(hdf['Month'].apply(normalize_month_str) == sm) & (hdf['Year'] == int(sy))].iloc[-1]
                    act_h = _safe_float(hr.get("CTC")) - _safe_float(hr.get("Bonus")) - _safe_float(hr.get("Gratuity"))
                    net_h, inh_h, dif_h, ots_h = _safe_float(hr.get("Net Salary")), _safe_float(hr.get("In Hand Salary")), _safe_float(hr.get("Difference")), _safe_float(hr.get("OT Salary"))
                    pay_h = round(net_h - dif_h - ots_h) if inh_h == 0 else inh_h - ots_h
                    inh_h = pay_h + ots_h if inh_h == 0 else inh_h
                    hsd = {
                        "work_hrs_str": f"{int(_safe_float(hr.get('Working Hrs')))}:00", "ctc": _safe_float(hr.get("CTC")), "bonus": _safe_float(hr.get("Bonus")),
                        "gratuity": _safe_float(hr.get("Gratuity")), "actual_salary": act_h, "present_hrs": str(hr.get("Present Hrs", "0:00")).strip(),
                        "pl_used": int(_safe_float(hr.get("PL Used"))), "pl_balance": int(_safe_float(hr.get("PL Balance"))),
                        "ot_hrs": str(hr.get("OT Hrs", "0:00")).strip(), "late_hrs": str(hr.get("Late Hrs", "0:00")).strip(), "out_hrs": str(hr.get("Out Hrs", "0:00")).strip(),
                        "pay_hrs": str(hr.get("Total Pay Hrs", hr.get("Final Present Hrs", "0:00"))).strip(), "pt": _safe_float(hr.get("PT")), "pf": _safe_float(hr.get("PF")),
                        "tds": _safe_float(hr.get("TDS")), "esic": _safe_float(hr.get("ESIC")), "advance": _safe_float(hr.get("Advance")), "food": _safe_float(hr.get("Food")),
                        "lwp_val": _safe_float(hr.get("LWP")), "difference": dif_h, "pay_salary_val": pay_h, "ot_sal": ots_h, "in_hand_salary": inh_h, "bank_salary_val": round(net_h)
                    }
                    _render_slip_downloads(hsd, str(hr.get("Name", sal_emp)), sm, sy, emp_prof, hs2, hs3, kp=f"hist_{sal_emp}")

    if is_admin_unlocked:
        st.divider()
        with st.expander("Master Salary Register — Export All Employees (Excel)", icon=":material/table_chart:", expanded=False):
            ne = get_ist_now()
            em1, em2, em3, _ = st.columns([1.5, 1.5, 2.5, 4.5], vertical_alignment="bottom")
            exp_m = em1.selectbox(":blue[:material/calendar_month:] Month", MONTH_ORDER, index=MONTH_ORDER.index(ne.strftime("%b")), key="master_sal_exp_m")
            exp_y = em2.number_input(":violet[:material/calendar_today:] Year", min_value=2024, max_value=2030, value=ne.year, key="master_sal_exp_y")
            if em3.button("Prepare Master Excel", icon=":material/sync:", type="primary", key="gen_master_sal_btn"):
                m_rows, seen = [], set()
                for en in list(dict.fromkeys(st.session_state.emp_list + load_salary_history_keys())):
                    nk = get_emp_key(en).lower()
                    if not en or nk in seen:
                        continue
                    deh = load_salary_history(en)
                    if not deh.empty:
                        deh = clean_salary_df(deh)
                        mat = deh[(deh['Month'].apply(normalize_month_str) == exp_m) & (pd.to_numeric(deh['Year'], errors='coerce').fillna(0).astype(int) == int(exp_y))]
                        if not mat.empty:
                            rm = mat.iloc[-1].to_dict()
                            _, pi = find_profile_data(all_profiles, str(rm.get("Name", en)).strip())
                            rm.update({"Emp Code": pi.get("emp_code", ""), "Department": pi.get("department", "")})
                            m_rows.append(rm); seen.add(nk)
                if m_rows:
                    dfm = reorder_salary_columns(pd.DataFrame(m_rows))
                    for nc in MONEY_COLS + ["TDS"]:
                        if nc in dfm.columns:
                            dfm[nc] = pd.to_numeric(dfm[nc], errors='coerce').fillna(0.0)
                    bc = [c for c in dfm.columns if c not in ("Emp Code", "Department")]
                    if "Name" in bc:
                        ni = bc.index("Name") + 1
                        bc = bc[:ni] + ["Emp Code", "Department"] + bc[ni:]
                    dfm = dfm[bc].sort_values("Name").reset_index(drop=True)
                    st.session_state.update({"master_sal_excel_bytes": generate_all_employees_salary_excel(dfm, exp_m, int(exp_y)), "master_sal_excel_label": f"{exp_m}_{int(exp_y)}", "master_sal_preview": dfm})
                else:
                    st.session_state.pop("master_sal_excel_bytes", None)
                    st.warning(f"No saved salary records found for {exp_m}'{int(exp_y)}.", icon=":material/warning:")
            if st.session_state.get("master_sal_excel_bytes"):
                lbl_ms = st.session_state.get("master_sal_excel_label", "")
                st.dataframe(st.session_state["master_sal_preview"], use_container_width=True, hide_index=True, column_config=sal_cfg)
                st.download_button(f"Download Master Salary Register ({lbl_ms}.xlsx)", st.session_state["master_sal_excel_bytes"], f"Master_Salary_Register_{lbl_ms}.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", icon=":material/download:", key="dl_master_sal_xlsx")

# ==========================================
# TAB 5: PROFILE (EMPLOYEE SELF & ADMIN MASTER)
# ==========================================
elif selected_tab == "Profile":
    all_profiles = load_profiles()
    p_ver = st.session_state.get("prof_form_ver", 0)
    if is_admin_unlocked:
        st.subheader(":blue[:material/edit_note:] Add / Edit Employee Profile")
        with st.container(border=True):
            t_emp = st.columns([3, 7])[0].selectbox(":violet[:material/person:] Select Employee to Edit Profile:", options=st.session_state.emp_list, index=None, placeholder="Select Employee...", key="prof_tab_admin_sel")
            if t_emp:
                _render_profile_form(t_emp, all_profiles, p_ver, True)
        st.divider()
        st.subheader(":violet[:material/group:] All Employee Master Profiles (Cloud Data)")
        if all_profiles:
            col_map = {'index': 'Employee Name', 'emp_code': 'Emp Code', 'base_salary': 'Fixed CTC', 'department': 'Department', 'designation': 'Designation', 'doj': 'DOJ', 'dob': 'DOB', 'pan_no': 'PAN No', 'pf_no': 'PF No', 'uan': 'UAN', 'esi_no': 'ESI No', 'bank_name': 'Bank Name', 'bank_ac': 'Bank A/c No'}
            dfp = pd.DataFrame.from_dict(all_profiles, orient='index').reset_index().rename(columns=col_map)
            p_ord = list(col_map.values())
            for c in p_ord:
                if c not in dfp.columns:
                    dfp[c] = 0.0 if c == 'Fixed CTC' else ""
            dfp = dfp[p_ord]
            dfp['Fixed CTC'] = pd.to_numeric(dfp['Fixed CTC'], errors='coerce').fillna(0.0).astype(float)
            for c in p_ord:
                if c != 'Fixed CTC':
                    dfp[c] = dfp[c].fillna("").astype(str)
            dfp = dfp.sort_values('Employee Name').reset_index(drop=True)
            ed_p = st.data_editor(dfp, use_container_width=True, hide_index=True, num_rows="dynamic", disabled=["Employee Name"], column_config={"Fixed CTC": st.column_config.NumberColumn("Fixed CTC (₹)", format="₹ %,.0f", min_value=0.0, step=500.0)}, key=f"prof_master_editor_{p_ver}")
            b1, b2, _ = st.columns([2, 2.2, 5.8])
            if b1.button("Save Table Changes", icon=":material/save:", type="primary", key="prof_master_save_btn"):
                cp = lambda v: "" if pd.isna(v) else str(v).strip()
                rev = {v: k for k, v in col_map.items() if k != 'index'}
                upd_m = {}
                for _, r in ed_p.iterrows():
                    en = cp(r.get("Employee Name", ""))
                    if en and en.lower() != "nan":
                        upd_m[en] = {k: (_safe_float(r.get(lbl)) if k == 'base_salary' else cp(r.get(lbl, ""))) for lbl, k in rev.items()}
                save_profiles(upd_m); st.session_state["prof_form_ver"] = p_ver + 1
                st.session_state.flash_msg = "All Employee Master Profiles updated in Cloud!"; st.rerun()
            b2.download_button("Download Profile Data (CSV)", ed_p.to_csv(index=False).encode('utf-8'), "employee_master_data.csv", "text/csv", icon=":material/download:", key="prof_tab_csv_dl")
        else:
            st.info("No employee profiles found in Cloud Database.", icon=":material/info:")
    else:
        st.subheader(f":blue[:material/person:] Profile Details — {st.session_state.current_user}")
        _render_profile_form(st.session_state.current_user, all_profiles, p_ver, False)

# ==========================================
# TAB 6: MANAGE EMPLOYEES (ADMIN ONLY)
# ==========================================
elif selected_tab == "Manage Employees" and is_admin_unlocked:
    st.subheader(":blue[:material/manage_accounts:] Master Employee Control (Passwords & Details)")
    st.info("Edit employee names, passwords, or details directly in the table below and click 'Save Master Data' at the bottom.", icon=":material/lightbulb:")
    with st.form("add_new_emp_form"):
        e1, e2, e3, _ = st.columns([2.5, 1.5, 1.5, 2.5], vertical_alignment="bottom")
        nn = e1.text_input("Enter New Employee Name", placeholder="e.g. Rahul Patel")
        np_v = e2.text_input("Initial Password", value=DEFAULT_EMP_PWD, placeholder="Default password...")
        if e3.form_submit_button("Add Employee", icon=":material/add_circle:", type="primary"):
            cn = nn.strip().title()
            if not cn or cn == "Administrator":
                st.error("Please enter a valid employee name!", icon=":material/warning:")
            elif cn in st.session_state.emp_dict:
                st.error("Employee already exists!", icon=":material/warning:")
            else:
                init_p = np_v.strip() or DEFAULT_EMP_PWD
                cd = st.session_state.emp_dict.copy()
                cd[cn] = {"password": init_p, "default_pwd": init_p, "details": "", "must_change_pwd": True}
                save_employee_dict(cd); st.session_state.flash_msg = f"Employee '{cn}' successfully added!"; st.rerun()

    st.divider()
    edf = pd.DataFrame([{"Employee Name": n, "Password": d.get("password", DEFAULT_EMP_PWD), "Details/Phone": d.get("details", "")} for n, d in st.session_state.emp_dict.items() if n != "Administrator"] or [], columns=["Employee Name", "Password", "Details/Phone"])
    ed_e = st.data_editor(edf, num_rows="dynamic", use_container_width=True, column_config={"Employee Name": st.column_config.TextColumn("Employee Name", required=True), "Password": st.column_config.TextColumn("Password (Required)", required=True), "Details/Phone": st.column_config.TextColumn("Details/Phone")})
    if st.button("Save Master Data", icon=":material/save:", type="primary"):
        nd = {"Administrator": st.session_state.emp_dict.get("Administrator", {"password": "1234", "details": "Master Admin"})}
        for _, r in ed_e.iterrows():
            if pd.isna(r.get("Employee Name")):
                continue
            en = str(r["Employee Name"]).strip().title()
            if en and en != "Administrator":
                rp = r.get("Password", DEFAULT_EMP_PWD)
                cp = DEFAULT_EMP_PWD if (pd.isna(rp) or not str(rp).strip()) else str(rp).strip()
                oi = st.session_state.emp_dict.get(en, {})
                op = str(oi.get("password", "")).strip()
                old_def = str(oi.get("default_pwd", DEFAULT_EMP_PWD)).strip()
                is_reset = (not oi) or (cp in {DEFAULT_EMP_PWD, "1234", old_def}) or (len(cp) < 4) or (op and cp != op)
                nd[en] = {
                    "password": cp,
                    "default_pwd": cp if (not oi or (op and cp != op)) else old_def,
                    "details": "" if pd.isna(r.get("Details/Phone")) else str(r["Details/Phone"]).strip(),
                    "must_change_pwd": True if is_reset else bool(oi.get("must_change_pwd", False))
                }
        save_employee_dict(nd); st.session_state.flash_msg = "All passwords and details saved successfully!"; st.rerun()

# ==========================================
# TAB 7: CHANGE PASSWORD (FOR EVERYONE)
# ==========================================
elif selected_tab == "Change Password":
    st.subheader(f":orange[:material/lock_reset:] Update Password for: **{st.session_state.current_user}**")
    st.markdown("Update your password below. Please do not share your new password with anyone.")
    with st.form("change_pwd_form"):
        cp1, cp2, cp3, cp4 = st.columns([1.5, 1.5, 1.5, 1.5], vertical_alignment="bottom")
        op = cp1.text_input("Current Password", type="password", placeholder="Enter current password...")
        np_i = cp2.text_input("New Password", type="password", placeholder="Enter new password (min 4 chars)...")
        cp_i = cp3.text_input("Confirm New Password", type="password", placeholder="Re-enter new password...")
        if cp4.form_submit_button("Update Password", icon=":material/lock_reset:", type="primary"):
            cd = st.session_state.emp_dict.copy()
            u_rec = cd.get(st.session_state.current_user, {})
            ap = str(u_rec.get("password", DEFAULT_EMP_PWD)).strip()
            def_p = str(u_rec.get("default_pwd", DEFAULT_EMP_PWD)).strip()
            nc, cc = np_i.strip(), cp_i.strip()
            blocked_set = {DEFAULT_EMP_PWD} if is_admin_unlocked else {DEFAULT_EMP_PWD, "1234", def_p}
            if op.strip() != ap:
                st.error("Incorrect Current Password!", icon=":material/error:")
            elif len(nc) < 4:
                st.error("New password must be at least 4 characters long!", icon=":material/error:")
            elif nc in blocked_set:
                st.error("Default password cannot be used! Please choose a personal password.", icon=":material/error:")
            elif nc != cc:
                st.error("New Password and Confirm Password do not match!", icon=":material/error:")
            elif op.strip() == nc:
                st.warning("New password cannot be the same as the current password.", icon=":material/warning:")
            else:
                cd[st.session_state.current_user].update({"password": nc, "must_change_pwd": False, "default_pwd": def_p})
                save_employee_dict(cd)
                update_cloud_session_pwd(st.session_state.get("session_token"), nc)
                st.success("Your new password has been successfully updated!", icon=":material/check_circle:")
