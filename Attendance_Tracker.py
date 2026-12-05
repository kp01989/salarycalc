import streamlit as st
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, date, time, timedelta, timezone
import io
import os
import json
import calendar
import hashlib
from openpyxl.styles import Alignment, PatternFill, Border, Side, Font
from openpyxl.utils import get_column_letter
import uuid
import time as time_module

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

# ---------------------------------------------------------
st.set_page_config(page_title="Advanced Attendance & Salary System", layout="wide", page_icon="📅")
# ---------------------------------------------------------

# ==========================================
# 1. SETTINGS, CONSTANTS & FAST HTTP SESSION
# ==========================================
FIREBASE_URL = "https://attendence-ec921-default-rtdb.firebaseio.com"

STANDARD_IN = "08:00"
STANDARD_OUT = "18:00"
DEFAULT_EMP_PWD = "123"

ATT_COLUMNS = ["Employee Name", "Date", "Day", "In Time", "Out Time", "Late Hours", "Out Hours", "Total Hours", "OT Hours", "Status"]
MONTH_ORDER = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
MONTH_DICT = {m: i + 1 for i, m in enumerate(MONTH_ORDER)}

@st.cache_resource
def get_http_session():
    session = requests.Session()
    adapter = HTTPAdapter(pool_connections=20, pool_maxsize=20, max_retries=2)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session

http = get_http_session()

def get_ist_now():
    return datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)

def get_ist_today():
    return get_ist_now().date()

def get_sheet_name(selected_date):
    return selected_date.strftime("%b'%Y")

def normalize_month_str(m_val):
    s = str(m_val).strip()[:3].title()
    return s if s in MONTH_DICT else str(m_val).strip()

def get_emp_key(name):
    if not name:
        return "Unknown"
    return str(name).replace(".", "").replace("#", "").replace("$", "").replace("[", "").replace("]", "").strip()

def hash_pwd(pwd_str):
    return hashlib.sha256(str(pwd_str).encode("utf-8")).hexdigest()

def get_query_param(key):
    try:
        val = st.query_params.get(key)
        if isinstance(val, list):
            return val[0] if val else None
        return val
    except Exception:
        return None

@st.cache_data(ttl=300, show_spinner=False)
def get_all_sheet_names():
    url = f"{FIREBASE_URL}.json?shallow=true"
    excluded = {"holidays_list", "employee_list", "employee_dict", "profiles", "salary_history", "active_sessions"}
    try:
        response = http.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data and isinstance(data, dict):
                return [k for k in data.keys() if k not in excluded]
    except Exception:
        pass

    fallback_sheets = []
    d = get_ist_today().replace(day=1)
    for _ in range(12):
        fallback_sheets.append(d.strftime("%b'%Y"))
        if d.month == 1:
            d = d.replace(year=d.year - 1, month=12)
        else:
            d = d.replace(month=d.month - 1)
    return fallback_sheets

# ==========================================
# EMPLOYEE DICTIONARY LOGIC (SAFE SECURITY SYSTEM)
# ==========================================
def migrate_old_list_to_dict():
    old_list = []
    try:
        res = http.get(f"{FIREBASE_URL}/employee_list.json", timeout=10)
        if res.status_code == 200 and res.json():
            data = res.json()
            if isinstance(data, list):
                old_list = [str(r).strip().title() for r in data if r]
            elif isinstance(data, dict):
                old_list = [str(v).strip().title() for v in data.values() if v]
    except Exception:
        pass

    new_dict = {"Administrator": {"password": "1234", "details": "Master Admin"}}
    for emp in set(old_list):
        if emp != "Administrator":
            new_dict[emp] = {"password": DEFAULT_EMP_PWD, "details": "", "must_change_pwd": True}
    return new_dict

@st.cache_data(ttl=300, show_spinner=False)
def fetch_employee_dict():
    try:
        res = http.get(f"{FIREBASE_URL}/employee_dict.json", timeout=10)
        if res.status_code == 200:
            data = res.json()
            if isinstance(data, dict) and len(data) > 0:
                if "Administrator" not in data:
                    data["Administrator"] = {"password": "1234", "details": "Master Admin"}
                return data
            migrated_dict = migrate_old_list_to_dict()
            if len(migrated_dict) > 1:
                save_employee_dict(migrated_dict)
                return migrated_dict
            return {"Administrator": {"password": "1234", "details": "Master Admin"}}
        return {"_error": f"Firebase HTTP {res.status_code} (Please check your Database Rules)"}
    except Exception as e:
        return {"_error": f"Firebase Connection Error: {e}"}

def save_employee_dict(emp_dict):
    try:
        http.put(f"{FIREBASE_URL}/employee_dict.json", json=emp_dict, timeout=10)
        fetch_employee_dict.clear()
    except Exception:
        pass
    st.session_state.emp_dict = emp_dict
    st.session_state.emp_list = sorted([k for k in emp_dict.keys() if k != "Administrator"])

if 'emp_dict' not in st.session_state or not st.session_state.emp_dict or "_error" in st.session_state.emp_dict:
    fetched_emps = fetch_employee_dict()
    if "_error" in fetched_emps:
        fetch_employee_dict.clear()
        st.error(f"⚠️ Database Load Error: {fetched_emps['_error']}")
        if st.button("🔄 Retry Connection"):
            st.rerun()
        st.stop()
    st.session_state.emp_dict = fetched_emps
    st.session_state.emp_list = sorted([k for k in st.session_state.emp_dict.keys() if k != "Administrator"])

# ==========================================
# PERSISTENT CLOUD SESSION (SURVIVES PAGE REFRESH)
# ==========================================
def create_cloud_session(user_name, role, pwd_plain):
    token = uuid.uuid4().hex
    expires_str = (get_ist_today() + timedelta(days=30)).isoformat()
    payload = {
        "user": user_name,
        "role": role,
        "pwd": hash_pwd(pwd_plain),
        "expires": expires_str
    }
    try:
        http.put(f"{FIREBASE_URL}/active_sessions/{token}.json", json=payload, timeout=10)
        st.query_params["sid"] = token
    except Exception:
        pass
    return token

def delete_cloud_session(token):
    if not token:
        return
    try:
        http.delete(f"{FIREBASE_URL}/active_sessions/{requests.utils.quote(str(token))}.json", timeout=10)
    except Exception:
        pass

def update_cloud_session_pwd(token, new_pwd_plain):
    if not token:
        return
    try:
        http.patch(
            f"{FIREBASE_URL}/active_sessions/{requests.utils.quote(str(token))}.json",
            json={"pwd": hash_pwd(new_pwd_plain)},
            timeout=10
        )
    except Exception:
        pass

def try_restore_cloud_session():
    sid = get_query_param("sid")
    if not sid:
        return None
    try:
        res = http.get(f"{FIREBASE_URL}/active_sessions/{requests.utils.quote(str(sid))}.json", timeout=10)
        if res.status_code == 200 and isinstance(res.json(), dict):
            sdata = res.json()
            s_user = sdata.get("user")
            s_role = sdata.get("role")
            s_pwd_hash = sdata.get("pwd")
            s_exp = sdata.get("expires", "")

            if s_user in st.session_state.emp_dict and s_exp >= get_ist_today().isoformat():
                actual_pwd = st.session_state.emp_dict[s_user].get("password", DEFAULT_EMP_PWD)
                if hash_pwd(actual_pwd) == s_pwd_hash:
                    return s_user, s_role, sid
        delete_cloud_session(sid)
        try:
            st.query_params.pop("sid", None)
        except Exception:
            pass
    except Exception:
        pass
    return None

# ==========================================
# HOLIDAYS LOGIC (CACHED)
# ==========================================
@st.cache_data(ttl=300, show_spinner=False)
def load_holidays_data():
    try:
        res = http.get(f"{FIREBASE_URL}/holidays_list.json", timeout=10)
        if res.status_code == 200 and res.json():
            return res.json()
    except Exception:
        pass
    return {}

@st.cache_data(ttl=300, show_spinner=False)
def get_flat_holiday_dates():
    hol_data = load_holidays_data()
    flat_dict = {}
    for hid, hinfo in hol_data.items():
        try:
            f_date = datetime.strptime(hinfo['from'], "%d/%m/%Y").date()
            t_date = datetime.strptime(hinfo['to'], "%d/%m/%Y").date()
            delta = (t_date - f_date).days
            for i in range(delta + 1):
                d = f_date + timedelta(days=i)
                flat_dict[d.strftime("%d/%m/%Y")] = hinfo['reason']
        except Exception:
            pass
    return flat_dict

def count_public_holidays_in_month(year_val, month_num):
    hol_dates = get_flat_holiday_dates()
    count = 0
    for d_str in hol_dates.keys():
        try:
            d_obj = datetime.strptime(d_str, "%d/%m/%Y").date()
            if d_obj.year == int(year_val) and d_obj.month == int(month_num) and d_obj.weekday() != 6:
                count += 1
        except Exception:
            pass
    return count

def save_holidays_data(data):
    try:
        http.put(f"{FIREBASE_URL}/holidays_list.json", json=data, timeout=10)
        load_holidays_data.clear()
        get_flat_holiday_dates.clear()
        st.session_state.cached_holidays = data
    except Exception:
        pass

# ==========================================
# TIME CALCULATIONS
# ==========================================
def parse_time(time_val):
    time_str = str(time_val).strip()
    try:
        return datetime.strptime(time_str, "%H:%M")
    except ValueError:
        try:
            return datetime.strptime(time_str, "%H:%M:%S")
        except ValueError:
            return datetime.strptime("00:00", "%H:%M")

def parse_hm_tuple(time_str):
    if pd.isna(time_str) or str(time_str).strip() == "":
        return 0, 0
    try:
        parts = str(time_str).strip().split(':')
        h = int(parts[0])
        m = int(parts[1]) if len(parts) > 1 else 0
        return h, m
    except Exception:
        return 0, 0

def check_time_overlap(curr_in_str, curr_out_str, new_in_str, new_out_str):
    if not curr_in_str or curr_in_str == "00:00":
        return False

    existing_ins = [parse_time(t) for t in str(curr_in_str).split(',') if t.strip()]
    existing_outs = [parse_time(t) for t in str(curr_out_str).split(',') if t.strip()]

    new_in = parse_time(new_in_str)
    new_out = parse_time(new_out_str)

    for ein, eout in zip(existing_ins, existing_outs):
        if max(new_in, ein) < min(new_out, eout):
            return True
        if new_in == ein or new_out == eout:
            return True

    return False

def calculate_times(in_time_str, out_time_str, day_str, status="Regular", is_public_holiday=False):
    if status in ["PL", "LWP", "Absent"]:
        return "00:00", "00:00", "00:00", "00:00"

    in_times = [parse_time(t) for t in str(in_time_str).split(',') if t.strip()]
    out_times = [parse_time(t) for t in str(out_time_str).split(',') if t.strip()]

    if not in_times or not out_times:
        return "00:00", "00:00", "00:00", "00:00"

    min_len = min(len(in_times), len(out_times))
    in_times = in_times[:min_len]
    out_times = out_times[:min_len]

    std_in = datetime.strptime(STANDARD_IN, "%H:%M")
    std_out = datetime.strptime(STANDARD_OUT, "%H:%M")

    total_worked_mins = 0
    reg_mins = 0

    for t1, t2 in zip(in_times, out_times):
        if t2 > t1:
            pair_worked_mins = (t2 - t1).seconds // 60
            total_worked_mins += pair_worked_mins

            if not (day_str == "Sun" or status == "Holiday" or is_public_holiday):
                actual_start = max(t1, std_in)
                actual_end = min(t2, std_out)
                if actual_end > actual_start:
                    reg_mins += (actual_end - actual_start).seconds // 60

    if day_str == "Sun" or status == "Holiday" or is_public_holiday:
        ot_mins = total_worked_mins
        reg_mins = 0
        late_mins = 0
        out_early_mins = 0
    else:
        ot_mins = total_worked_mins - reg_mins
        if ot_mins < 30:
            ot_mins = 0

        first_in = min(in_times) if in_times else std_in
        last_out = max(out_times) if out_times else std_out

        late_mins = max(0, (first_in - std_in).total_seconds() // 60) if first_in > std_in else 0
        out_early_mins = max(0, (std_out - last_out).total_seconds() // 60) if last_out < std_out else 0

    def mins_to_str(m):
        if m <= 0:
            return "00:00"
        h, m = divmod(int(m), 60)
        return f"{h:02d}:{m:02d}"

    return mins_to_str(reg_mins), mins_to_str(late_mins), mins_to_str(out_early_mins), mins_to_str(ot_mins)

@st.cache_data(ttl=300, show_spinner=False)
def load_data(sheet_name):
    url = f"{FIREBASE_URL}/{requests.utils.quote(str(sheet_name))}.json"
    holidays_dict = get_flat_holiday_dates()

    try:
        response = http.get(url, timeout=10)
        data = response.json()
        if data:
            if isinstance(data, dict):
                df = pd.DataFrame(list(data.values()))
            else:
                df = pd.DataFrame([row for row in data if row is not None])

            for col in ATT_COLUMNS:
                if col not in df.columns:
                    df[col] = ""
                    if col == "Status":
                        df[col] = "Regular"
                    if col in ["Late Hours", "Out Hours", "Total Hours", "OT Hours"]:
                        df[col] = "00:00"
                    if col == "In Time":
                        df[col] = "08:00"
                    if col == "Out Time":
                        df[col] = "18:00"

            for idx, row in df.iterrows():
                in_t = str(row.get("In Time", "08:00"))
                out_t = str(row.get("Out Time", "18:00"))
                day_s = str(row.get("Day", "Mon"))
                status = str(row.get("Status", "Regular"))
                date_s = str(row.get("Date", ""))

                is_pub_hol = date_s in holidays_dict

                if pd.isna(row.get("In Time")) or in_t.lower() == 'nan':
                    continue

                try:
                    tot, late, out_e, ot = calculate_times(in_t, out_t, day_s, status, is_pub_hol)
                    df.at[idx, "Total Hours"] = tot
                    df.at[idx, "Late Hours"] = late
                    df.at[idx, "Out Hours"] = out_e
                    df.at[idx, "OT Hours"] = ot
                except Exception:
                    pass

            return df[ATT_COLUMNS]
        else:
            return pd.DataFrame(columns=ATT_COLUMNS)
    except Exception:
        return pd.DataFrame(columns=ATT_COLUMNS)

def save_data(df, sheet_name):
    df_clean = df.fillna("").reset_index(drop=True)
    for col in ATT_COLUMNS:
        if col not in df_clean.columns:
            df_clean[col] = ""
    df_clean = df_clean[ATT_COLUMNS]
    url = f"{FIREBASE_URL}/{requests.utils.quote(str(sheet_name))}.json"
    data = df_clean.to_dict(orient='records')
    try:
        http.put(url, json=data, timeout=10)
        load_data.clear()
        get_all_sheet_names.clear()
        if 'cached_data' in st.session_state:
            st.session_state.cached_data[sheet_name] = df_clean.copy()
    except Exception:
        pass

# ==========================================
# SALARY & HRIS CLOUD HELPERS (AUTO UPPER / PROPER CASE)
# ==========================================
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

def format_profile_record(rec):
    if not isinstance(rec, dict):
        return {}
    try:
        raw_sal = rec.get("base_salary", 0.0)
        ctc_val = 0.0 if (raw_sal is None or pd.isna(raw_sal) or str(raw_sal).strip() == "") else float(raw_sal)
    except Exception:
        ctc_val = 0.0
    return {
        "emp_code": _fmt_upper(rec.get("emp_code", "")),
        "base_salary": ctc_val,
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
        res = http.get(f"{FIREBASE_URL}/profiles.json", timeout=10)
        if res.status_code == 200 and isinstance(res.json(), dict):
            raw_profs = res.json()
            formatted = {}
            for k, v in raw_profs.items():
                clean_k = _fmt_proper(k)
                if clean_k:
                    formatted[clean_k] = format_profile_record(v)
            return formatted
    except Exception:
        pass
    return {}

def find_profile_data(all_profiles, emp_name):
    if not emp_name or not isinstance(all_profiles, dict):
        return emp_name, {}
    if emp_name in all_profiles:
        return emp_name, all_profiles[emp_name]
    target_lower = emp_name.strip().lower()
    for k, v in all_profiles.items():
        if str(k).strip().lower() == target_lower:
            return k, v
    return emp_name, {}

def save_profiles(profiles):
    try:
        clean_profiles = {}
        if isinstance(profiles, dict):
            for k, v in profiles.items():
                clean_k = _fmt_proper(k)
                if clean_k:
                    clean_profiles[clean_k] = format_profile_record(v)
        http.put(f"{FIREBASE_URL}/profiles.json", json=clean_profiles, timeout=10)
        load_profiles.clear()
    except Exception as e:
        st.error(f"Failed to save profile to cloud: {e}")

@st.cache_data(ttl=300, show_spinner=False)
def load_salary_history_keys():
    try:
        res = http.get(f"{FIREBASE_URL}/salary_history.json?shallow=true", timeout=10)
        if res.status_code == 200 and isinstance(res.json(), dict):
            return list(res.json().keys())
    except Exception:
        pass
    return []

@st.cache_data(ttl=300, show_spinner=False)
def load_salary_history(emp_name):
    if not emp_name:
        return pd.DataFrame()
    emp_key = get_emp_key(emp_name)

    def _raw_to_df(raw):
        if isinstance(raw, dict):
            rows = [v for v in raw.values() if isinstance(v, dict)]
        elif isinstance(raw, list):
            rows = [v for v in raw if isinstance(v, dict)]
        else:
            rows = []
        return pd.DataFrame(rows)

    try:
        res = http.get(f"{FIREBASE_URL}/salary_history/{requests.utils.quote(emp_key)}.json", timeout=10)
        if res.status_code == 200 and res.json():
            return _raw_to_df(res.json())
        for k in load_salary_history_keys():
            if str(k).strip().lower() == emp_key.lower():
                res2 = http.get(f"{FIREBASE_URL}/salary_history/{requests.utils.quote(str(k))}.json", timeout=10)
                if res2.status_code == 200 and res2.json():
                    return _raw_to_df(res2.json())
    except Exception:
        pass
    return pd.DataFrame()

def save_salary_history(emp_name, df):
    emp_key = get_emp_key(emp_name)
    try:
        records = json.loads(df.to_json(orient='records'))
        http.put(f"{FIREBASE_URL}/salary_history/{requests.utils.quote(emp_key)}.json", json=records, timeout=10)
        load_salary_history.clear()
        load_salary_history_keys.clear()
    except Exception as e:
        st.error(f"Error saving salary history to cloud: {e}")

def delete_salary_history(emp_name):
    emp_key = get_emp_key(emp_name)
    try:
        http.delete(f"{FIREBASE_URL}/salary_history/{requests.utils.quote(emp_key)}.json", timeout=10)
        for k in load_salary_history_keys():
            if str(k).strip().lower() == emp_key.lower() and k != emp_key:
                http.delete(f"{FIREBASE_URL}/salary_history/{requests.utils.quote(str(k))}.json", timeout=10)
        load_salary_history.clear()
        load_salary_history_keys.clear()
    except Exception as e:
        st.error(f"Error deleting salary history: {e}")

def format_mins_to_hrs(val):
    try:
        if pd.isna(val):
            return "0:00"
        v = int(float(val))
        return f"{v // 60}:{v % 60:02d}"
    except Exception:
        return str(val)

def reorder_salary_columns(df):
    if df.empty:
        return df
    desired_cols = [
        "Date", "Name", "Month", "Year", "CTC", "Working Hrs", "Present Hrs",
        "Late Hrs", "Out Hrs", "OT Hrs", "Final Present Hrs", "Total Pay Hrs",
        "Opening PL", "PL Used", "PL Balance", "OT Salary", "Net Salary",
        "In Hand Salary", "LWP", "Food", "Gratuity", "PT", "PF", "TDS", "ESIC",
        "Advance", "Bonus", "Difference"
    ]
    existing_cols = [col for col in desired_cols if col in df.columns]
    remaining_cols = [col for col in df.columns if col not in existing_cols]
    return df[existing_cols + remaining_cols]

def clean_legacy_salary_columns(df):
    if df.empty:
        return df
    df = df.copy()
    if 'Std Hrs' in df.columns:
        if 'Working Hrs' in df.columns:
            df['Working Hrs'] = df['Working Hrs'].fillna(df['Std Hrs'])
            df['Working Hrs'] = df.apply(lambda r: r['Std Hrs'] if pd.isna(r.get('Working Hrs')) or r.get('Working Hrs') == 0 else r['Working Hrs'], axis=1)
            df = df.drop(columns=['Std Hrs'])
        else:
            df = df.rename(columns={'Std Hrs': 'Working Hrs'})

    rename_map = {'Late Mins': 'Late Hrs', 'Early Mins': 'Out Hrs', 'OT Mins': 'OT Hrs'}
    df = df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns})

    if 'Month' in df.columns:
        df['Month'] = df['Month'].apply(normalize_month_str)

    for col in ['Late Hrs', 'Out Hrs', 'OT Hrs']:
        if col in df.columns:
            df[col] = df[col].apply(lambda x: format_mins_to_hrs(x) if str(x).replace('.0', '').isdigit() else str(x))

    if 'Final Present Hrs' in df.columns:
        df['Final Present Hrs'] = df['Final Present Hrs'].astype(str).str.replace('h ', ':').str.replace('m', '')

    if 'Opening PL' not in df.columns:
        df['Opening PL'] = 0.0
    if 'In Hand Salary' not in df.columns:
        df['In Hand Salary'] = 0.0
    if 'Total Pay Hrs' not in df.columns:
        df['Total Pay Hrs'] = ""
    if 'LWP' not in df.columns:
        df['LWP'] = 0.0
    else:
        df['LWP'] = pd.to_numeric(df['LWP'], errors='coerce').fillna(0.0)
    if 'PF' not in df.columns:
        df['PF'] = 0.0
    else:
        df['PF'] = pd.to_numeric(df['PF'], errors='coerce').fillna(0.0)

    df = df.loc[:, ~df.columns.duplicated()]
    return reorder_salary_columns(df)

def recalculate_future_pl(df, start_index):
    for i in range(start_index + 1, len(df)):
        prev_balance = int(float(df.at[df.index[i - 1], 'PL Balance']))
        used_pl_current = int(float(df.at[df.index[i], 'PL Used']))
        prev_m = MONTH_DICT.get(normalize_month_str(df.at[df.index[i - 1], 'Month']), 1)
        prev_y = int(float(df.at[df.index[i - 1], 'Year']))
        curr_m = MONTH_DICT.get(normalize_month_str(df.at[df.index[i], 'Month']), 1)
        curr_y = int(float(df.at[df.index[i], 'Year']))
        month_gap = max(1, (curr_y - prev_y) * 12 + (curr_m - prev_m))
        new_opening = prev_balance + month_gap
        new_balance = new_opening - used_pl_current
        df.at[df.index[i], 'Opening PL'] = new_opening
        df.at[df.index[i], 'PL Balance'] = new_balance
    return df

def fetch_attendance_totals_for_salary(emp_name, month_name, year):
    sheet_name = f"{month_name}'{year}"
    if sheet_name not in st.session_state.cached_data:
        st.session_state.cached_data[sheet_name] = load_data(sheet_name)
    df_att = st.session_state.cached_data[sheet_name]

    total_reg_mins, total_ot_mins, total_late_mins, total_out_mins_att, pl_days = 0, 0, 0, 0, 0

    if not df_att.empty and emp_name:
        df_emp = df_att[df_att["Employee Name"].astype(str).str.strip().str.lower() == emp_name.strip().lower()]
        for _, row in df_emp.iterrows():
            h, m = parse_hm_tuple(row.get("Total Hours", "00:00"))
            total_reg_mins += (h * 60) + m

            h, m = parse_hm_tuple(row.get("OT Hours", "00:00"))
            total_ot_mins += (h * 60) + m

            h, m = parse_hm_tuple(row.get("Late Hours", "00:00"))
            total_late_mins += (h * 60) + m

            h, m = parse_hm_tuple(row.get("Out Hours", "00:00"))
            total_out_mins_att += (h * 60) + m

            if str(row.get("Status", "")).strip() == "PL":
                pl_days += 1

    return {
        "reg_h": total_reg_mins // 60, "reg_m": total_reg_mins % 60,
        "ot_h": total_ot_mins // 60, "ot_m": total_ot_mins % 60,
        "late_h": total_late_mins // 60, "late_m": total_late_mins % 60,
        "out_h": total_out_mins_att // 60, "out_m": total_out_mins_att % 60,
        "pl_days": pl_days
    }

@st.cache_data(show_spinner=False)
def get_company_logo_path():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    local_candidates = [
        os.path.join(base_dir, "logo.png"),
        os.path.join(base_dir, "logo.jpg"),
        os.path.join(base_dir, "logo.jpeg"),
        "logo.png",
    ]
    src_path = next((p for p in local_candidates if os.path.exists(p)), None)

    if not src_path:
        fallback_path = "temp_logo.png"
        if not os.path.exists(fallback_path):
            try:
                res = http.get("https://www.laxmidiamond.com/images/logo.png", timeout=4)
                if res.status_code == 200:
                    with open(fallback_path, "wb") as f:
                        f.write(res.content)
            except Exception:
                return None
        src_path = fallback_path if os.path.exists(fallback_path) else None

    if not src_path:
        return None

    clean_path = "pdf_logo_clean.png"
    try:
        from PIL import Image
        img = Image.open(src_path).convert("RGBA")
        bg = Image.new("RGBA", img.size, (255, 255, 255, 255))
        bg.paste(img, (0, 0), img)
        bg.convert("RGB").save(clean_path, format="PNG")
        return clean_path
    except Exception:
        return src_path

@st.cache_data(show_spinner=False)
def generate_excel_slip(slip_data, emp_name, month_str, year_val):
    if not HAS_XLSXWRITER:
        return None
    sd = slip_data
    pf_val = float(sd.get('pf', 0.0) or 0.0)
    esic_val = float(sd.get('esic', 0.0) or 0.0)
    tds_val = float(sd.get('tds', 0.0) or 0.0)
    slip_df = pd.DataFrame({
        "Label": [
            "CTC Salary", "Gratuity", "Bonus", "Actual Salary",
            "Working Hrs", "Pay Hrs", "PL Used",
            "OT Hrs", "Late Hrs", "Out Hrs", "Total Pay Hrs",
            "PT", "PF", "ESI", "TDS", "Loan", "Food", "LWP",
            "PL Balance", "Pay Salary", "OT Salary", "In Hand Salary", "Bank Salary", "Diff"
        ],
        "Value": [
            sd['ctc'], sd['gratuity'], sd['bonus'], sd['actual_salary'],
            sd['work_hrs_str'], sd['present_hrs'], sd['pl_used'],
            sd['ot_hrs'], sd['late_hrs'], sd['out_hrs'], sd['pay_hrs'],
            sd['pt'], pf_val if pf_val else "-", esic_val if esic_val else "-", tds_val if tds_val else "-",
            sd['advance'], sd['food'], sd.get('lwp_val', 0.0), sd['pl_balance'],
            sd['pay_salary_val'], sd['ot_sal'], sd['in_hand_salary'], sd['bank_salary_val'], sd['difference']
        ]
    })

    header_row = pd.DataFrame({"Label": [f"{month_str}'{year_val}"], "Value": [f"{emp_name}"]})
    slip_df = pd.concat([header_row, slip_df], ignore_index=True)

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        slip_df.to_excel(writer, index=False, header=False, sheet_name='Salary_Slip')
        workbook = writer.book
        worksheet = writer.sheets['Salary_Slip']

        base_header_left = {'bold': True, 'bg_color': '#1F4E78', 'font_color': 'white', 'align': 'left', 'valign': 'vcenter', 'indent': 1}
        base_header_center = {'bold': True, 'bg_color': '#1F4E78', 'font_color': 'white', 'align': 'center', 'valign': 'vcenter'}
        base_label_left = {'bold': True, 'bg_color': '#D9E1F2', 'align': 'left', 'valign': 'vcenter', 'indent': 1}
        base_val_text = {'align': 'center', 'valign': 'vcenter'}

        base_val_curr = {'align': 'center', 'valign': 'vcenter', 'num_format': '₹ #,##0'}
        base_val_curr_tds = {'align': 'center', 'valign': 'vcenter', 'num_format': '₹ #,##0.00'}

        base_val_yellow = {'bg_color': '#FFFF00', 'align': 'center', 'valign': 'vcenter'}
        base_val_green = {'bg_color': '#C6E0B4', 'align': 'center', 'valign': 'vcenter'}

        base_pay_label_left = {'bold': True, 'bg_color': '#C6E0B4', 'align': 'left', 'valign': 'vcenter', 'indent': 1}
        base_pay_val_center = {'bold': True, 'bg_color': '#C6E0B4', 'align': 'center', 'valign': 'vcenter', 'num_format': '₹ #,##0'}

        base_ot_label_left = {'bold': True, 'bg_color': '#F4B084', 'align': 'left', 'valign': 'vcenter', 'indent': 1}
        base_ot_val_center = {'bold': True, 'bg_color': '#F4B084', 'align': 'center', 'valign': 'vcenter', 'num_format': '₹ #,##0'}

        base_diff_pos_red = {'bold': True, 'align': 'center', 'valign': 'vcenter', 'font_color': '#FF0000', 'num_format': '₹ #,##0'}
        base_diff_neg_green = {'bold': True, 'align': 'center', 'valign': 'vcenter', 'font_color': '#228B22', 'num_format': '₹ #,##0'}
        base_diff_zero = {'bold': True, 'align': 'center', 'valign': 'vcenter', 'font_color': '#000000', 'num_format': '₹ #,##0'}

        worksheet.set_column('A:A', 22)
        worksheet.set_column('B:B', 25)

        for i in range(len(slip_df)):
            worksheet.set_row(i, 18)

        currency_labels = ["CTC Salary", "Bonus", "Gratuity", "Actual Salary", "PT", "PF", "ESI", "Loan", "Food", "LWP", "Bank Salary", "Diff"]
        total_rows = len(slip_df)

        for row_num, (lbl, val) in enumerate(zip(slip_df['Label'], slip_df['Value'])):
            if row_num == 0:
                dict_col0 = base_header_left.copy()
            elif lbl in ["Pay Salary", "In Hand Salary"]:
                dict_col0 = base_pay_label_left.copy()
            elif lbl == "OT Salary":
                dict_col0 = base_ot_label_left.copy()
            else:
                dict_col0 = base_label_left.copy()

            dict_col0['border'] = 1
            if row_num == 0:
                dict_col0['top'] = 2
            if row_num == total_rows - 1:
                dict_col0['bottom'] = 2
            dict_col0['left'] = 2
            worksheet.write(row_num, 0, lbl, workbook.add_format(dict_col0))

            if row_num == 0:
                dict_col1 = base_header_center.copy()
            elif lbl == "Working Hrs":
                dict_col1 = base_val_yellow.copy()
            elif lbl in ["Pay Hrs", "PL Used", "Total Pay Hrs"]:
                dict_col1 = base_val_green.copy()
            elif lbl in ["Pay Salary", "In Hand Salary"]:
                dict_col1 = base_pay_val_center.copy()
            elif lbl == "OT Salary":
                dict_col1 = base_ot_val_center.copy()
            elif lbl == "Diff":
                diff_val = float(val) if val != "-" else 0
                if diff_val > 0:
                    dict_col1 = base_diff_pos_red.copy()
                elif diff_val < 0:
                    dict_col1 = base_diff_neg_green.copy()
                else:
                    dict_col1 = base_diff_zero.copy()
            elif lbl == "TDS" and val != "-":
                dict_col1 = base_val_curr_tds.copy()
            elif lbl in currency_labels and val != "-":
                dict_col1 = base_val_curr.copy()
            else:
                dict_col1 = base_val_text.copy()

            dict_col1['border'] = 1
            if row_num == 0:
                dict_col1['top'] = 2
            if row_num == total_rows - 1:
                dict_col1['bottom'] = 2
            dict_col1['right'] = 2
            worksheet.write(row_num, 1, val, workbook.add_format(dict_col1))

    return output.getvalue()

@st.cache_data(show_spinner=False)
def generate_pdf_slip(slip_data, emp_name, month_str, year_val, profile=None, paid_holidays_count=0):
    if not HAS_FPDF:
        return None
    sd = slip_data
    if profile is None:
        profile = {}

    emp_code = profile.get("emp_code", "") or "-"
    department = profile.get("department", "") or "-"
    designation = profile.get("designation", "") or "-"
    doj = profile.get("doj", "") or "-"
    dob = profile.get("dob", "") or "-"
    pan_no = profile.get("pan_no", "") or "-"
    pf_no = profile.get("pf_no", "") or "-"
    uan_no = profile.get("uan", "") or "-"
    esi_no = profile.get("esi_no", "") or "-"
    bank_name = profile.get("bank_name", "") or "-"
    bank_ac = profile.get("bank_ac", "") or "-"

    month_num = MONTH_DICT.get(normalize_month_str(month_str), 1)
    month_days_val = calendar.monthrange(int(year_val), month_num)[1]
    sundays = sum(1 for week in calendar.monthcalendar(int(year_val), month_num) if week[6] != 0)

    paid_holiday_val = int(paid_holidays_count or 0)
    working_days_val = max(0, month_days_val - sundays - paid_holiday_val)

    try:
        h = int(sd['present_hrs'].split(':')[0])
        m = int(sd['present_hrs'].split(':')[1])
        total_present_hrs = h + (m / 60.0)
        days_present_val = round(total_present_hrs / 10.0, 2)
        days_present_str = f"{days_present_val:g}"
    except Exception:
        days_present_val = 0.0
        days_present_str = "0"

    pl_used_val = float(sd.get('pl_used', 0) or 0)
    days_absent_val = max(0.0, round(working_days_val - days_present_val - pl_used_val, 2))
    days_absent_str = f"{days_absent_val:g}"

    # Earnings Breakup (Basic = Fixed CTC * 60%, Remaining distributed: HRA 50%, DA 20%, CA 15%, MA 10%, EA 5%)
    ctc_val = float(sd.get('ctc', 0.0) or profile.get('base_salary', 0.0) or 0.0)
    actual_sal = float(sd.get('actual_salary', 0.0) or 0.0)
    basic_salary = round(min(ctc_val * 0.60, actual_sal), 2)
    rem_sal = max(0.0, round(actual_sal - basic_salary, 2))

    hra = round(rem_sal * 0.50, 2)
    da = round(rem_sal * 0.20, 2)
    ca = round(rem_sal * 0.15, 2)
    ma = round(rem_sal * 0.10, 2)
    ea = round(rem_sal - (hra + da + ca + ma), 2)
    gross_salary = actual_sal + float(sd.get('ot_sal', 0.0) or 0.0)

    pf_fund = float(sd.get('pf', 0.0) or 0.0)
    esi_cont = float(sd.get('esic', 0.0) or 0.0)
    lwp_fund = float(sd.get('lwp_val', 0.0) or 0.0)

    total_deduct = sd['pt'] + sd['tds'] + sd['advance'] + sd['food'] + pf_fund + esi_cont + lwp_fund
    net_salary = gross_salary - total_deduct

    sr_suffix = emp_code if emp_code != "-" else get_emp_key(emp_name)[:6].upper()
    sr_no = f"{year_val}{month_str}-{sr_suffix}"
    section_lbl = (department if department != "-" else "General")[:24]
    adv_bonus = 0.00

    pdf = FPDF(orientation='L', unit='mm', format='A4')
    pdf.add_page()
    pdf.set_margins(10, 10, 10)

    logo_path = get_company_logo_path()
    if logo_path:
        try:
            pdf.image(logo_path, x=12, y=10.5, h=15)
        except Exception:
            pdf.set_xy(10, 10)
            pdf.set_font("Arial", 'B', 12)
            pdf.cell(35, 15, "LAXMI", border=1, align='C')
    else:
        pdf.set_xy(10, 10)
        pdf.set_font("Arial", 'B', 12)
        pdf.cell(35, 15, "LAXMI", border=1, align='C')

    pdf.set_xy(45, 10)
    pdf.set_font("Arial", 'B', 18)
    pdf.cell(192, 7, "LAXMI DIAMOND PVT. LTD.(SURAT)", ln=1, align='C')

    pdf.set_font("Arial", '', 10)
    pdf.set_x(45)
    pdf.cell(192, 5, "Nr. Gajera Circle, Katargam Fulpada Road, Katargam, Surat.", ln=1, align='C')
    pdf.set_font("Arial", 'B', 10)
    pdf.set_x(45)
    pdf.cell(192, 5, "(Minimum Wages Act. Rule 25-2)", ln=1, align='C')

    pdf.set_xy(237, 10)
    pdf.set_font("Arial", '', 10)
    pdf.cell(40, 5, "(S)", border=0, align='C', ln=1)
    pdf.set_x(237)
    pdf.set_font("Arial", '', 9)
    pdf.cell(40, 4, "SIGHTHOLDER", border=0, align='C', ln=1)
    pdf.set_x(237)
    pdf.set_font("Arial", '', 4.5)
    pdf.cell(40, 3, "OF THE DE BEERS GROUP OF COMPANIES", border=0, align='C', ln=1)

    pdf.ln(2)
    pdf.rect(10, 9, 277, 18)

    pdf.set_xy(10, 27)
    pdf.set_font("Arial", 'B', 10)

    emp_display = f"Employee's Name : {emp_name.upper()}"
    if emp_code != "-":
        emp_display += f" ({emp_code})"

    pdf.cell(277, 7, emp_display, border=1, ln=1)
    pdf.cell(138.5, 7, f"Department : {department}", border='L', align='L')
    pdf.cell(138.5, 7, f"Designation : {designation}", border='R', align='L', ln=1)

    y = pdf.get_y()
    pdf.line(10, y, 287, y)

    pdf.cell(92, 7, f"Date of Joining : {doj}", border='L')
    pdf.cell(92, 7, f"Date of Birth : {dob}", border=0)
    pdf.cell(93, 7, f"PAN : {pan_no}", border='R', ln=1)

    y = pdf.get_y()
    pdf.line(10, y, 287, y)

    pdf.set_font("Arial", 'B', 9)
    pdf.cell(50, 7, f"Section : {section_lbl}", border='LRT')
    pdf.cell(85, 7, "Earning", border='LRT')
    pdf.cell(85, 7, "Deduction", border='LRT')
    pdf.cell(57, 7, "", border='LRT', ln=1)

    row_h = 7.5

    def draw_row(c1_lbl, c1_val, c2_lbl, c2_val, c3_lbl, c3_val, c4_lbl, c4_val, is_bold=False, c3_subtext=None):
        curr_y = pdf.get_y()
        base_size = 10 if is_bold else 9
        base_style = 'B' if is_bold else ''
        pdf.set_font("Arial", base_style, base_size)

        pdf.cell(32, row_h, c1_lbl, border=1)
        pdf.cell(18, row_h, c1_val, border=1, align='R')

        pdf.cell(55, row_h, c2_lbl, border=1)
        pdf.cell(30, row_h, c2_val, border=1, align='R')

        c3_x = pdf.get_x()
        if c3_subtext:
            pdf.cell(55, row_h, "", border=1)
            pdf.set_xy(c3_x, curr_y + 0.6)
            pdf.cell(55, 3.6, c3_lbl, border=0, align='L')
            pdf.set_xy(c3_x, curr_y + 4.1)
            pdf.set_font("Arial", '', 7)
            pdf.cell(55, 3.0, c3_subtext, border=0, align='L')
            pdf.set_font("Arial", base_style, base_size)
        else:
            pdf.cell(55, row_h, c3_lbl, border=1, align='L')

        pdf.set_xy(c3_x + 55, curr_y)
        pdf.cell(30, row_h, c3_val, border=1, align='R')

        if c4_lbl != "MERGE_DISCLAIMER":
            pdf.cell(27, row_h, c4_lbl, border=1)
            c4_val_x = pdf.get_x()
            val_str = str(c4_val).strip()

            if c4_lbl in ["Sr No", "Bank A/c. No."]:
                pdf.set_font("Arial", base_style, 9)
                if pdf.get_string_width(val_str) > 28:
                    pdf.set_font("Arial", base_style, 8)
                pdf.set_xy(c4_val_x, curr_y)
                pdf.cell(30, row_h, val_str, border=1, align='R')
                pdf.set_font("Arial", base_style, base_size)
            elif c4_lbl == "Bank Name":
                pdf.cell(30, row_h, "", border=1)
                chosen_size = None
                for sz in (9, 8.5, 8):
                    pdf.set_font("Arial", '', sz)
                    if pdf.get_string_width(val_str) <= 28:
                        chosen_size = sz
                        break
                if chosen_size:
                    pdf.set_xy(c4_val_x, curr_y)
                    pdf.cell(30, row_h, val_str, border=0, align='R')
                else:
                    pdf.set_font("Arial", '', 7.5)
                    pdf.set_xy(c4_val_x, curr_y + 0.6)
                    pdf.multi_cell(30, 3.2, val_str, border=0, align='C')
                pdf.set_font("Arial", base_style, base_size)
            else:
                pdf.set_xy(c4_val_x, curr_y)
                pdf.cell(30, row_h, val_str, border=1, align='R')

        pdf.set_xy(10, curr_y + row_h)

    draw_row("Working Days", str(working_days_val), "Basic Salary", f"{basic_salary:,.2f}", "Provident Fund", f"{pf_fund:,.2f}", "Sr No", sr_no)
    draw_row("Present Days", days_present_str, "D.A.", f"{da:,.2f}", "E.S.I Contribution", f"{esi_cont:,.2f}", "Month", f"{month_str}-{year_val}")
    draw_row("Paid Holiday", str(paid_holiday_val), "HRA", f"{hra:,.2f}", "Professional Tax", f"{sd['pt']:,.2f}", "P.F. No.", pf_no)
    draw_row("Week Off", str(sundays), "C.A.", f"{ca:,.2f}", "T.D.S", f"{sd['tds']:,.2f}", "UAN", uan_no)
    draw_row("Days Absent", days_absent_str, "E.A.", f"{ea:,.2f}", "LWP", f"{lwp_fund:,.2f}", "E.S.I. No.", esi_no, c3_subtext="(Leave Without Pay)")
    draw_row("PL", str(sd['pl_used']), "M.A.", f"{ma:,.2f}", "Other/Adv./Loan", f"{sd['advance']:,.2f}", "Bank Name", bank_name)
    draw_row("Month Days", str(month_days_val), "OT Salary", f"{sd['ot_sal']:,.2f}", "Food Charge", f"{sd['food']:,.2f}", "Bank A/c. No.", bank_ac)
    draw_row("Actual Salary", f"{actual_sal:,.2f}", "Gross Salary", f"{gross_salary:,.2f}", "Total Deduction", f"{total_deduct:,.2f}", "Net Salary", f"{net_salary:,.2f}", is_bold=True)

    pdf.set_font("Arial", '', 9)
    pdf.cell(50, row_h, "", border=1)
    pdf.cell(85, row_h, "", border=1)
    pdf.cell(85, row_h, "", border=1)
    pdf.cell(27, row_h, "Adv agst Bonus", border=1)
    pdf.cell(30, row_h, f"{adv_bonus:,.2f}", border=1, align='R')
    pdf.ln()

    curr_y = pdf.get_y()
    pdf.set_xy(230, curr_y)
    pdf.set_font("Arial", 'I', 7.5)
    pdf.set_text_color(150, 150, 150)
    pdf.multi_cell(57, 4.5, "This is computer generated slip hence signature is not required.", border=1, align='C')
    pdf.set_text_color(0, 0, 0)

    pdf.set_y(curr_y + 12)
    pdf.set_font("Arial", 'B', 8)
    pdf.cell(277, 5, "Company's Details : P.F Code : GJ/SRT/30549      E.S.I.C Code : 39000207770000910    PAN : AABCL1815G    TAN : SRTL00591D", border=0, align='L')
    pdf.ln(4.5)
    pdf.set_font("Arial", '', 7)
    pdf.cell(277, 4, "DA - Dearness Allowance, HRA - House Rent Allowance, CA - Conveyance Allowance, EA - Education Allowance, MA - Medical Allowance, TDS - Tax Deducted At Source", border=0, align='L')

    pdf_out = pdf.output(dest='S')
    return bytes(pdf_out) if isinstance(pdf_out, (bytes, bytearray)) else pdf_out.encode('latin1')

def generate_all_employees_salary_excel(df_master, month_str, year_val):
    output = io.BytesIO()
    sheet_n = f"Salary_{month_str}_{year_val}"
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df_master.to_excel(writer, index=False, startrow=1, sheet_name=sheet_n)
        ws = writer.sheets[sheet_n]

        thin_border = Border(
            left=Side(style='thin'), right=Side(style='thin'),
            top=Side(style='thin'), bottom=Side(style='thin')
        )
        title_fill = PatternFill(start_color='1F4E78', end_color='1F4E78', fill_type='solid')
        hdr_fill = PatternFill(start_color='D9E1F2', end_color='D9E1F2', fill_type='solid')
        tot_fill = PatternFill(start_color='FFF2CC', end_color='FFF2CC', fill_type='solid')
        center_align = Alignment(horizontal='center', vertical='center')

        max_col = len(df_master.columns)
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max_col)
        t_cell = ws.cell(row=1, column=1, value=f"MASTER SALARY REGISTER — {month_str.upper()} {year_val}")
        t_cell.fill = title_fill
        t_cell.font = Font(color="FFFFFF", bold=True, size=13)
        t_cell.alignment = center_align
        ws.row_dimensions[1].height = 24

        sum_cols = {"CTC", "OT Salary", "Net Salary", "In Hand Salary", "LWP", "Food", "Gratuity", "PT", "PF", "TDS", "ESIC", "Advance", "Bonus", "Difference"}
        tds_col = "TDS"

        for c_idx in range(1, max_col + 1):
            h_cell = ws.cell(row=2, column=c_idx)
            h_cell.fill = hdr_fill
            h_cell.font = Font(bold=True)
            h_cell.alignment = center_align
            h_cell.border = thin_border
        ws.row_dimensions[2].height = 20

        data_start = 3
        data_end = 2 + len(df_master)
        for r_idx in range(data_start, data_end + 1):
            ws.row_dimensions[r_idx].height = 18
            for c_idx in range(1, max_col + 1):
                col_name = df_master.columns[c_idx - 1]
                cell = ws.cell(row=r_idx, column=c_idx)
                cell.border = thin_border
                cell.alignment = center_align
                if col_name == tds_col:
                    cell.number_format = '₹ #,##0.00'
                elif col_name in sum_cols:
                    cell.number_format = '₹ #,##0'

        tot_row = data_end + 1
        ws.row_dimensions[tot_row].height = 21
        for c_idx in range(1, max_col + 1):
            col_name = df_master.columns[c_idx - 1]
            cell = ws.cell(row=tot_row, column=c_idx)
            cell.fill = tot_fill
            cell.font = Font(bold=True)
            cell.alignment = center_align
            cell.border = thin_border
            if c_idx == 1:
                cell.value = "TOTAL"
            elif col_name in sum_cols:
                col_let = get_column_letter(c_idx)
                cell.value = f"=SUM({col_let}{data_start}:{col_let}{data_end})"
                cell.number_format = '₹ #,##0.00' if col_name == tds_col else '₹ #,##0'

        for c_idx in range(1, max_col + 1):
            col_let = get_column_letter(c_idx)
            max_len = max([len(str(ws.cell(row=r, column=c_idx).value or "")) for r in range(2, tot_row + 1)] + [10])
            ws.column_dimensions[col_let].width = min(max_len + 4, 28)

    return output.getvalue()

# ==========================================
# SESSION STATE & AUTHENTICATION LOGIC
# ==========================================
current_month_str = get_sheet_name(get_ist_today())

if 'current_user' not in st.session_state:
    st.session_state.current_user = ""
if 'is_logged_in' not in st.session_state:
    st.session_state.is_logged_in = False
if 'user_role' not in st.session_state:
    st.session_state.user_role = None
if 'session_token' not in st.session_state:
    st.session_state.session_token = None

if not st.session_state.is_logged_in:
    restored = try_restore_cloud_session()
    if restored:
        st.session_state.current_user, st.session_state.user_role, st.session_state.session_token = restored
        st.session_state.is_logged_in = True

def logout():
    tok = st.session_state.get("session_token") or get_query_param("sid")
    delete_cloud_session(tok)
    try:
        st.query_params.clear()
    except Exception:
        pass
    st.session_state.current_user = ""
    st.session_state.is_logged_in = False
    st.session_state.user_role = None
    st.session_state.session_token = None
    st.session_state.pop("active_nav_tab", None)
    st.session_state.pop("synced_emp_sig", None)
    st.session_state.pop("synced_date_sig", None)
    st.session_state['sal_calc_result'] = None

is_admin_unlocked = (st.session_state.is_logged_in and st.session_state.user_role == "Admin")
is_employee_unlocked = (st.session_state.is_logged_in and st.session_state.user_role == "Employee")

if 'last_edited' not in st.session_state:
    st.session_state.last_edited = None
if 'form_reset_counter' not in st.session_state:
    st.session_state.form_reset_counter = 0
if 'sal_form_key' not in st.session_state:
    st.session_state.sal_form_key = 0
if 'sal_calc_result' not in st.session_state:
    st.session_state.sal_calc_result = None
if 'flash_msg' not in st.session_state:
    st.session_state.flash_msg = ""
if 'cached_data' not in st.session_state:
    st.session_state.cached_data = {}
if 'cached_holidays' not in st.session_state:
    st.session_state.cached_holidays = None
if 'edit_row' not in st.session_state:
    st.session_state.edit_row = None
if 'del_row' not in st.session_state:
    st.session_state.del_row = None
if 'edit_emp' not in st.session_state:
    st.session_state.edit_emp = None
if 'del_emp' not in st.session_state:
    st.session_state.del_emp = None
if 'filter_month_dash' not in st.session_state:
    st.session_state.filter_month_dash = current_month_str

# ==========================================
# UI STYLING (CASING + MUTED PLACEHOLDERS + COMPACT TABS + MOBILE-FIRST)
# ==========================================
st.markdown("""<style>
/* --- SINGLE SMOOTH SCROLL CONTAINER FIX --- */
html, body {
    overscroll-behavior-y: none !important;
    overflow: hidden !important;
    height: 100% !important;
}
.stApp, [data-testid="stAppViewContainer"] {
    overflow: hidden !important;
    overscroll-behavior-y: none !important;
    height: 100% !important;
}
[data-testid="stMain"], section.main {
    height: 100vh !important;
    height: 100dvh !important;
    overflow-y: auto !important;
    overflow-x: hidden !important;
    -webkit-overflow-scrolling: touch !important;
    overscroll-behavior-y: contain !important;
}
.block-container {
    overflow: visible !important;
    height: auto !important;
}
[data-testid="stDataFrame"] canvas,
[data-testid="stDataFrame"] div,
[data-testid="stTable"] {
    touch-action: pan-x pan-y !important;
    overscroll-behavior: contain !important;
}
/* --- LIVE UPPERCASE WHILE TYPING FOR EMP CODE, PAN NO & PF NO --- */
input[aria-label="Emp Code"],
input[aria-label="PAN No"],
input[aria-label="PF No"] {
    text-transform: uppercase !important;
}
/* --- LIVE PROPER CASE WHILE TYPING FOR TEXT-ONLY FIELDS --- */
input[aria-label="Department"],
input[aria-label="Designation"],
input[aria-label="Bank Name"],
input[aria-label="Enter New Employee Name"],
input[aria-label="Or Type New Name Manually"],
input[aria-label="Occasion / Reason"],
input[aria-label="Reason"] {
    text-transform: capitalize !important;
}
/* --- UNIFORM MUTED PLACEHOLDER COLOR ACROSS ALL INPUTS & DROPDOWNS --- */
input::placeholder,
textarea::placeholder,
[data-baseweb="input"] input::placeholder,
[data-baseweb="base-input"] input::placeholder,
[data-baseweb="select"] input::placeholder {
    color: var(--text-color) !important;
    opacity: 0.42 !important;
    font-weight: 400 !important;
    text-transform: none !important;
}
[data-testid="stSelectbox"] [data-baseweb="select"] div[value=""],
[data-testid="stMultiSelect"] [data-baseweb="select"] div[value=""] {
    color: var(--text-color) !important;
    opacity: 0.42 !important;
    font-weight: 400 !important;
}
@keyframes instantHide {
    to {
        opacity: 0;
        max-height: 0;
        padding: 0;
        margin: 0;
        border: none;
        overflow: hidden;
    }
}
.auto-hide-success {
    background-color: rgba(29, 169, 85, 0.2);
    border: 1px solid rgba(29, 169, 85, 0.5);
    color: var(--text-color);
    font-weight: 600;
    padding: 16px;
    border-radius: 8px;
    margin-bottom: 1rem;
    animation: instantHide 0s 5s forwards;
}
.auto-hide-error {
    background-color: rgba(255, 43, 43, 0.2);
    border: 1px solid rgba(255, 43, 43, 0.5);
    color: var(--text-color);
    font-weight: 600;
    padding: 16px;
    border-radius: 8px;
    margin-bottom: 1rem;
    animation: instantHide 0s 5s forwards;
}
div[data-testid="InputInstructions"] {
    display: none !important;
}
div[data-testid="stFormSubmitButton"] button {
    position: relative !important;
    top: -5px !important;
    height: 40px !important;
    min-height: 40px !important;
}
/* --- CLEAN COMPACT UNDERLINE NAVIGATION TABS (GREEN ACTIVE) --- */
[class*="st-key-nav_idle_"] button,
[class*="st-key-nav_active_"] button {
    background-color: transparent !important;
    border: none !important;
    border-radius: 0px !important;
    padding: 6px 2px 10px 2px !important;
    box-shadow: none !important;
    min-height: 0px !important;
    height: auto !important;
    transition: all 0.2s ease !important;
}
[class*="st-key-nav_idle_"] button {
    border-bottom: 3px solid transparent !important;
    opacity: 0.72 !important;
    color: var(--text-color) !important;
}
[class*="st-key-nav_idle_"] button:hover {
    opacity: 1 !important;
    border-bottom: 3px solid rgba(46, 204, 113, 0.5) !important;
    color: var(--text-color) !important;
}
[class*="st-key-nav_idle_"] button:focus {
    box-shadow: none !important;
}
[class*="st-key-nav_active_"] button,
[class*="st-key-nav_active_"] button:hover,
[class*="st-key-nav_active_"] button:focus {
    border-bottom: 3px solid #2ecc71 !important;
    opacity: 1 !important;
    color: var(--text-color) !important;
    box-shadow: none !important;
}
[class*="st-key-nav_active_"] button p {
    color: var(--text-color) !important;
    font-weight: 700 !important;
}
[class*="st-key-nav_idle_"] button p,
[class*="st-key-nav_active_"] button p {
    font-size: 0.95rem !important;
    white-space: nowrap !important;
    margin: 0 !important;
}
div[data-testid="stHorizontalBlock"]:has([class*="st-key-nav_active_"]) {
    display: flex !important;
    flex-direction: row !important;
    flex-wrap: nowrap !important;
    justify-content: flex-start !important;
    gap: 14px !important;
}
div[data-testid="stHorizontalBlock"]:has([class*="st-key-nav_active_"]) > [data-testid="stColumn"],
div[data-testid="stHorizontalBlock"]:has([class*="st-key-nav_active_"]) > [data-testid="column"] {
    flex: 0 0 auto !important;
    width: fit-content !important;
    min-width: 0 !important;
}
[class*="st-key-nav_idle_"],
[class*="st-key-nav_active_"],
[class*="st-key-nav_idle_"] [data-testid="stButton"],
[class*="st-key-nav_active_"] [data-testid="stButton"],
[class*="st-key-nav_idle_"] button,
[class*="st-key-nav_active_"] button {
    width: fit-content !important;
    min-width: 0 !important;
    padding-left: 2px !important;
    padding-right: 2px !important;
}
/* --- MOBILE-ONLY RESPONSIVE DESIGN (<= 768px) --- */
@media (max-width: 768px) {
    .block-container {
        padding-top: 2.3rem !important;
        padding-left: 0.7rem !important;
        padding-right: 0.7rem !important;
        padding-bottom: 2.5rem !important;
    }
    h1 {
        font-size: 1.4rem !important;
        line-height: 1.25 !important;
        margin-bottom: 0.25rem !important;
    }
    h2 {
        font-size: 1.2rem !important;
    }
    h3 {
        font-size: 1.05rem !important;
    }
    hr {
        margin: 0.6rem 0 !important;
    }
    [data-testid="stColumn"]:has(.sal-vline),
    [data-testid="column"]:has(.sal-vline),
    [data-testid="stColumn"]:not(:has(input, button, select, textarea, table, canvas, [role="combobox"], [data-testid="stWidgetLabel"], [data-testid="stMarkdownContainer"], [data-testid="stMetric"], [data-testid="stDataFrame"], [data-testid="stAlert"], [data-testid="stFileUploader"], [data-testid="stExpander"])),
    [data-testid="column"]:not(:has(input, button, select, textarea, table, canvas, [role="combobox"], [data-testid="stWidgetLabel"], [data-testid="stMarkdownContainer"], [data-testid="stMetric"], [data-testid="stDataFrame"], [data-testid="stAlert"], [data-testid="stFileUploader"], [data-testid="stExpander"])) {
        display: none !important;
    }
    div[data-testid="stHorizontalBlock"]:has(.st-key-hdr_sync_btn) {
        display: flex !important;
        flex-direction: row !important;
        flex-wrap: wrap !important;
        gap: 8px !important;
        margin-bottom: 6px !important;
    }
    div[data-testid="stHorizontalBlock"]:has(.st-key-hdr_sync_btn) > [data-testid="stColumn"]:first-child,
    div[data-testid="stHorizontalBlock"]:has(.st-key-hdr_sync_btn) > [data-testid="column"]:first-child {
        flex: 1 1 100% !important;
        min-width: 100% !important;
    }
    div[data-testid="stHorizontalBlock"]:has(.st-key-hdr_sync_btn) > [data-testid="stColumn"]:not(:first-child),
    div[data-testid="stHorizontalBlock"]:has(.st-key-hdr_sync_btn) > [data-testid="column"]:not(:first-child) {
        flex: 1 1 46% !important;
        min-width: 45% !important;
    }
    .st-key-hdr_sync_btn button,
    .st-key-hdr_logout_btn button {
        min-height: 36px !important;
        height: 36px !important;
        padding: 4px 10px !important;
        font-size: 0.85rem !important;
    }
    div[data-testid="stHorizontalBlock"]:has([class*="st-key-nav_active_"]) {
        display: flex !important;
        flex-direction: row !important;
        flex-wrap: nowrap !important;
        overflow-x: auto !important;
        overflow-y: hidden !important;
        -webkit-overflow-scrolling: touch !important;
        gap: 16px !important;
        padding: 2px 2px 0px 2px !important;
        margin-bottom: 4px !important;
        scrollbar-width: none !important;
    }
    div[data-testid="stHorizontalBlock"]:has([class*="st-key-nav_active_"])::-webkit-scrollbar {
        display: none !important;
    }
    div[data-testid="stHorizontalBlock"]:has([class*="st-key-nav_active_"]) > [data-testid="stColumn"],
    div[data-testid="stHorizontalBlock"]:has([class*="st-key-nav_active_"]) > [data-testid="column"] {
        flex: 0 0 auto !important;
        width: auto !important;
        min-width: max-content !important;
    }
    [class*="st-key-nav_idle_"] button p,
    [class*="st-key-nav_active_"] button p {
        font-size: 0.88rem !important;
    }
    div[data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) {
        display: grid !important;
        grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
        gap: 8px !important;
    }
    div[data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > [data-testid="stColumn"],
    div[data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > [data-testid="column"] {
        width: 100% !important;
        min-width: 0 !important;
    }
    div[data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > [data-testid="stColumn"]:nth-child(5),
    div[data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > [data-testid="column"]:nth-child(5) {
        grid-column: 1 / -1 !important;
    }
    [data-testid="stMetric"] {
        background-color: rgba(255, 255, 255, 0.04) !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        border-radius: 10px !important;
        padding: 10px 12px !important;
    }
    [data-testid="stMetricLabel"] p {
        font-size: 0.78rem !important;
    }
    [data-testid="stMetricValue"] {
        font-size: 1.25rem !important;
    }
    div[data-testid="stHorizontalBlock"]:has([class*="st-key-e_"]) {
        display: flex !important;
        flex-direction: row !important;
        flex-wrap: wrap !important;
        gap: 8px !important;
    }
    div[data-testid="stHorizontalBlock"]:has([class*="st-key-e_"]) > [data-testid="stColumn"]:first-child,
    div[data-testid="stHorizontalBlock"]:has([class*="st-key-e_"]) > [data-testid="column"]:first-child {
        flex: 1 1 100% !important;
        min-width: 100% !important;
    }
    div[data-testid="stHorizontalBlock"]:has([class*="st-key-e_"]) > [data-testid="stColumn"]:not(:first-child),
    div[data-testid="stHorizontalBlock"]:has([class*="st-key-e_"]) > [data-testid="column"]:not(:first-child) {
        flex: 1 1 45% !important;
        min-width: 45% !important;
    }
    [data-testid="stForm"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] {
        display: flex !important;
        flex-direction: row !important;
        flex-wrap: nowrap !important;
        gap: 8px !important;
    }
    [data-testid="stForm"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"],
    [data-testid="stForm"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] > [data-testid="column"] {
        flex: 1 1 48% !important;
        min-width: 0 !important;
    }
    button[data-testid="stNumberInputStepDown"],
    button[data-testid="stNumberInputStepUp"] {
        width: 28px !important;
        padding: 0 !important;
    }
    div[data-testid="stFormSubmitButton"] button,
    [class*="st-key-save_btn_"] button,
    .st-key-save_pending_bulk_btn button,
    div[data-testid="stDownloadButton"] button {
        width: 100% !important;
        top: 0px !important;
        min-height: 44px !important;
        height: 44px !important;
        margin-top: 6px !important;
    }
    div:has(.login-card-marker) .stButton > button {
        width: 100% !important;
        min-height: 44px !important;
    }
    div[data-testid="stVerticalBlockBorderWrapper"] {
        padding: 0.65rem !important;
    }
    div[role="radiogroup"] {
        flex-wrap: wrap !important;
        gap: 8px !important;
    }
}
</style>""", unsafe_allow_html=True)

# ==========================================
# MASTER LOGIN SYSTEM (HIDDEN ADMIN PORTAL VIA ?admin=1)
# ==========================================
if not st.session_state.is_logged_in:
    st.markdown("""<style>
div[data-testid="stVerticalBlockBorderWrapper"]:has(.login-card-marker):not(:has(div[data-testid="stVerticalBlockBorderWrapper"] .login-card-marker)),
div[data-testid="stVerticalBlock"]:has(.login-card-marker):not(:has(div[data-testid="stVerticalBlock"] .login-card-marker)):not([data-testid="stVerticalBlockBorderWrapper"] div) {
    border-radius: 20px !important;
    border: 1px solid rgba(255, 255, 255, 0.2) !important;
    padding: 35px 30px !important;
    background-color: rgba(255, 255, 255, 0.03) !important;
    box-shadow: 0 8px 30px rgba(0, 0, 0, 0.45) !important;
}
</style>""", unsafe_allow_html=True)

    is_admin_portal = str(get_query_param("admin") or "").strip().lower() in ["1", "true", "yes"]

    st.write("")
    st.write("")
    _, col_login, _ = st.columns([2.5, 5, 2.5])
    with col_login:
        with st.container(border=True):
            st.markdown("<h2 class='login-card-marker' style='text-align: center; margin-top: 0;'>📅 Advanced Attendance & Salary</h2>", unsafe_allow_html=True)

            if is_admin_portal:
                st.markdown("<p style='text-align: center; font-size: 1.1rem; opacity: 0.85; margin-bottom: 20px;'>🛡️ Administrator Portal</p>", unsafe_allow_html=True)
                admin_pwd = st.text_input("🔑 Enter Admin Password", type="password", placeholder="Enter admin password...", key="admin_login_pwd")
                ac1, ac2 = st.columns(2)
                with ac1:
                    if st.button("Unlock Admin", type="primary", use_container_width=True):
                        correct_pwd = st.session_state.emp_dict.get("Administrator", {}).get("password", "1234")
                        if admin_pwd == correct_pwd:
                            st.session_state.is_logged_in = True
                            st.session_state.user_role = "Admin"
                            st.session_state.current_user = "Administrator"
                            try:
                                st.query_params.pop("admin", None)
                            except Exception:
                                pass
                            st.session_state.session_token = create_cloud_session("Administrator", "Admin", correct_pwd)
                            st.rerun()
                        else:
                            st.error("❌ Incorrect Admin Password!")
                with ac2:
                    if st.button("← Employee Login", use_container_width=True):
                        try:
                            st.query_params.pop("admin", None)
                        except Exception:
                            pass
                        st.rerun()
            else:
                st.markdown("<p style='text-align: center; font-size: 1.1rem; opacity: 0.85; margin-bottom: 20px;'>🔒 Please Login to Continue</p>", unsafe_allow_html=True)
                login_user = st.selectbox(
                    "Select Your Profile",
                    options=st.session_state.emp_list,
                    index=None,
                    placeholder="Select Employee...",
                    key="login_select"
                )

                if login_user:
                    pwd = st.text_input("🔑 Enter Password", type="password", placeholder="Enter your password...", key="login_pwd")
                    if st.button("Unlock", type="primary"):
                        correct_pwd = st.session_state.emp_dict.get(login_user, {}).get("password", DEFAULT_EMP_PWD)
                        if pwd == correct_pwd:
                            st.session_state.is_logged_in = True
                            st.session_state.user_role = "Employee"
                            st.session_state.current_user = login_user
                            st.session_state.session_token = create_cloud_session(login_user, "Employee", correct_pwd)
                            st.rerun()
                        else:
                            st.error("❌ Incorrect Password!")
    st.stop()

# ==========================================
# MANDATORY FIRST-TIME PASSWORD CHANGE (SECURITY)
# ==========================================
if is_employee_unlocked:
    curr_u_data = st.session_state.emp_dict.get(st.session_state.current_user, {})
    curr_u_pwd = str(curr_u_data.get("password", DEFAULT_EMP_PWD)).strip()
    must_change = bool(curr_u_data.get("must_change_pwd", False)) or (curr_u_pwd == DEFAULT_EMP_PWD)

    if must_change:
        st.write("")
        st.write("")
        _, col_fp, _ = st.columns([2.5, 5, 2.5])
        with col_fp:
            with st.container(border=True):
                st.markdown("<h3 style='text-align: center; margin-top: 0;'>🔐 First-Time Password Setup</h3>", unsafe_allow_html=True)
                st.warning(f"Hi **{st.session_state.current_user}**, the default password (`{DEFAULT_EMP_PWD}`) is valid for first-time login only. Please set a new personal password to continue.")

                with st.form("force_pwd_change_form"):
                    f_new_pwd = st.text_input("🔑 New Password", type="password", placeholder="Enter new password (min 4 chars)...")
                    f_conf_pwd = st.text_input("🔑 Confirm New Password", type="password", placeholder="Re-enter new password...")
                    fc1, fc2 = st.columns(2)
                    with fc1:
                        btn_force_save = st.form_submit_button("💾 Save & Continue", type="primary", use_container_width=True)
                    with fc2:
                        btn_force_logout = st.form_submit_button("🚪 Logout", use_container_width=True)

                if btn_force_logout:
                    logout()
                    st.rerun()

                if btn_force_save:
                    np_clean = f_new_pwd.strip()
                    cp_clean = f_conf_pwd.strip()
                    if len(np_clean) < 4:
                        st.error("❌ Password must be at least 4 characters long!")
                    elif np_clean == DEFAULT_EMP_PWD or np_clean == curr_u_pwd:
                        st.error(f"❌ You cannot reuse the default password ('{DEFAULT_EMP_PWD}') or your current password!")
                    elif np_clean != cp_clean:
                        st.error("❌ New Password and Confirm Password do not match!")
                    else:
                        curr_dict = st.session_state.emp_dict.copy()
                        curr_dict[st.session_state.current_user]["password"] = np_clean
                        curr_dict[st.session_state.current_user]["must_change_pwd"] = False
                        save_employee_dict(curr_dict)
                        update_cloud_session_pwd(st.session_state.get("session_token"), np_clean)
                        st.session_state.flash_msg = "✅ Password updated successfully! You can now access the application."
                        st.rerun()
        st.stop()

st.title("📅 Advanced Attendance & Salary Tracker")

if st.session_state.flash_msg:
    st.markdown(f'<div class="auto-hide-success">{st.session_state.flash_msg}</div>', unsafe_allow_html=True)
    st.session_state.flash_msg = ""

# ==========================================
# NAVIGATION MENU (COMPACT UNDERLINE TABS + PROFILE TAB)
# ==========================================
header_col1, header_col2, header_col3 = st.columns([8, 1, 1], vertical_alignment="center")
with header_col1:
    st.markdown(f"👤 Logged in as: **{st.session_state.current_user}** ({st.session_state.user_role})")
with header_col2:
    if st.button("🔄 Sync", use_container_width=True, key="hdr_sync_btn"):
        st.cache_data.clear()
        st.session_state.cached_data.clear()
        st.session_state.cached_holidays = None
        synced_emps = fetch_employee_dict()
        if "_error" not in synced_emps:
            st.session_state.emp_dict = synced_emps
            st.session_state.emp_list = sorted([k for k in synced_emps.keys() if k != "Administrator"])
        st.session_state.flash_msg = "✅ Cloud data synced!"
        st.rerun()
with header_col3:
    if st.button("🚪 Logout", use_container_width=True, key="hdr_logout_btn"):
        logout()
        st.rerun()

if is_admin_unlocked:
    nav_options = ["📝 Add Attendance", "🌴 Holiday Calendar", "📊 Dashboard & History", "💰 Salary & Payroll", "👤 Profile", "⚙️ Manage Employees", "🔑 Change Password"]
else:
    nav_options = ["📝 Add Attendance", "🌴 Holiday Calendar", "📊 Dashboard & History", "💰 Salary & Payroll", "👤 Profile", "🔑 Change Password"]

if 'active_nav_tab' not in st.session_state or st.session_state.active_nav_tab not in nav_options:
    t_idx = get_query_param("tab")
    if t_idx is not None and str(t_idx).isdigit() and 0 <= int(t_idx) < len(nav_options):
        st.session_state.active_nav_tab = nav_options[int(t_idx)]
    else:
        st.session_state.active_nav_tab = nav_options[0]

nav_cols = st.columns(len(nav_options), gap="small")
for idx, opt in enumerate(nav_options):
    is_active = (st.session_state.active_nav_tab == opt)
    btn_key = f"nav_active_{idx}" if is_active else f"nav_idle_{idx}"
    with nav_cols[idx]:
        if st.button(opt, key=btn_key, use_container_width=False):
            st.session_state.active_nav_tab = opt
            try:
                st.query_params["tab"] = str(idx)
            except Exception:
                pass
            st.rerun()

st.markdown("<hr style='margin: -16px 0 18px 0; border: none; border-top: 1px solid rgba(255, 255, 255, 0.15);'>", unsafe_allow_html=True)
selected_tab = st.session_state.active_nav_tab

# ==========================================
# TAB 1: ADD ATTENDANCE (SMART PENDING & ADMIN BULK SAVE)
# ==========================================
if selected_tab == "📝 Add Attendance":
    entry_mode = st.radio("Choose Entry Method:", ["✏️ Manual Entry", "📂 Bulk Upload (Excel/CSV)"], horizontal=True) if is_admin_unlocked else "✏️ Manual Entry"
    if is_admin_unlocked:
        st.divider()

    if entry_mode == "✏️ Manual Entry":
        if is_admin_unlocked:
            col_sel, _ = st.columns([3, 7])
            with col_sel:
                target_emp = st.selectbox(
                    "Select Employee to Add Attendance",
                    options=st.session_state.emp_list,
                    placeholder="Select Employee..."
                )
        else:
            target_emp = st.session_state.current_user
            st.markdown(f"### Adding Attendance for: **{target_emp}**")

        now_ist = get_ist_now()
        today_ist = now_ist.date()
        today_sheet = get_sheet_name(today_ist)
        if today_sheet not in st.session_state.cached_data:
            st.session_state.cached_data[today_sheet] = load_data(today_sheet)
        df_month_check = st.session_state.cached_data[today_sheet]
        holidays_dict_curr = get_flat_holiday_dates()

        def _is_emp_shift_done(sub_df, d_obj):
            d_rows = sub_df[sub_df["RealDate"].dt.date == d_obj]
            for _, r in d_rows.iterrows():
                st_val = str(r.get("Status", "Regular"))
                if st_val in ["PL", "LWP", "Absent"]:
                    return True
                outs = [parse_time(t) for t in str(r.get("Out Time", "")).split(',') if t.strip()]
                if outs and max(outs).time() >= time(18, 0):
                    return True
            return False

        def _get_last_out_str(sub_df, d_obj):
            d_rows = sub_df[sub_df["RealDate"].dt.date == d_obj]
            out_list = []
            for _, r in d_rows.iterrows():
                if str(r.get("Status", "Regular")) not in ["PL", "LWP", "Absent"]:
                    out_list.extend([parse_time(t) for t in str(r.get("Out Time", "")).split(',') if t.strip()])
            if out_list:
                last_t = max(out_list).time()
                if last_t > time(0, 0):
                    return last_t.strftime("%H:%M")
            return "08:00"

        def _parse_sheet_ym(sheet_str):
            try:
                dt_obj = datetime.strptime(str(sheet_str).strip(), "%b'%Y")
                return dt_obj.year, dt_obj.month
            except Exception:
                return today_ist.year, today_ist.month

        emp_sig = (target_emp, st.session_state.form_reset_counter)
        if st.session_state.get("synced_emp_sig") != emp_sig or "manual_entry_date" not in st.session_state:
            default_date = today_ist

            if target_emp and not df_month_check.empty:
                df_emp = df_month_check[df_month_check["Employee Name"].astype(str).str.strip().str.lower() == target_emp.lower()].copy()
                if not df_emp.empty:
                    df_emp["RealDate"] = pd.to_datetime(df_emp["Date"], format="%d/%m/%Y", errors="coerce")
                    df_emp = df_emp.dropna(subset=["RealDate"])

                if not df_emp.empty:
                    latest_date = df_emp["RealDate"].dt.date.max()
                    if latest_date >= today_ist:
                        if _is_emp_shift_done(df_emp, latest_date):
                            default_date = latest_date + timedelta(days=1)
                            while default_date.strftime("%d/%m/%Y") in holidays_dict_curr or default_date.weekday() == 6:
                                default_date += timedelta(days=1)
                        else:
                            default_date = latest_date
                    else:
                        default_date = today_ist

            st.session_state["manual_entry_date"] = default_date
            st.session_state["synced_emp_sig"] = emp_sig

        with st.container(border=True):
            c1, c2, c3, c4, c5, c_blank = st.columns([1.5, 1.5, 1, 1, 1.5, 2.5], vertical_alignment="bottom")
            with c1:
                entry_date = st.date_input("Date", format="DD/MM/YYYY", key="manual_entry_date")

            date_sig = (target_emp, entry_date, st.session_state.form_reset_counter)
            if st.session_state.get("synced_date_sig") != date_sig or "manual_in_time" not in st.session_state or "manual_out_time" not in st.session_state:
                calc_in = time(8, 0)
                calc_out = time(18, 0)

                if target_emp and entry_date:
                    sel_sheet = get_sheet_name(entry_date)
                    if sel_sheet not in st.session_state.cached_data:
                        st.session_state.cached_data[sel_sheet] = load_data(sel_sheet)
                    df_sel_month = st.session_state.cached_data[sel_sheet]

                    if not df_sel_month.empty:
                        sel_date_str = entry_date.strftime("%d/%m/%Y")
                        df_date_emp = df_sel_month[
                            (df_sel_month["Employee Name"].astype(str).str.strip().str.lower() == target_emp.lower()) &
                            (df_sel_month["Date"] == sel_date_str)
                        ]
                        if not df_date_emp.empty:
                            out_list_for_date = []
                            for _, dr in df_date_emp.iterrows():
                                date_stat = str(dr.get("Status", "Regular"))
                                if date_stat not in ["PL", "LWP", "Absent"]:
                                    date_out_str = str(dr.get("Out Time", ""))
                                    out_list_for_date.extend([parse_time(t) for t in date_out_str.split(',') if t.strip()])

                            if out_list_for_date:
                                last_out_for_date = max(out_list_for_date).time()
                                if last_out_for_date > time(0, 0):
                                    calc_in = last_out_for_date
                                    calc_out = time(18, 0) if calc_in < time(18, 0) else calc_in

                st.session_state["manual_in_time"] = calc_in
                st.session_state["manual_out_time"] = calc_out
                st.session_state["manual_status"] = "Regular"
                st.session_state["synced_date_sig"] = date_sig

            with c2:
                entry_status = st.selectbox("Status", ["Regular", "Holiday", "PL", "LWP", "Absent"], key="manual_status")
            with c3:
                in_time = st.time_input("In Time", key="manual_in_time")
            with c4:
                out_time = st.time_input("Out Time", key="manual_out_time")
            with c5:
                submit = st.button("Save Entry", type="primary", key=f"save_btn_{st.session_state.form_reset_counter}")

        if submit:
            if not target_emp:
                st.error("Please select an Employee Name!")
            elif out_time < in_time and entry_status not in ["PL", "LWP", "Absent"]:
                st.error("Out Time cannot be before In Time for a single shift!")
            else:
                target_sheet = get_sheet_name(entry_date)
                if target_sheet not in st.session_state.cached_data:
                    st.session_state.cached_data[target_sheet] = load_data(target_sheet)
                df_month = st.session_state.cached_data[target_sheet].copy()
                day_str = entry_date.strftime("%a")
                date_str = entry_date.strftime("%d/%m/%Y")

                existing_match = df_month[(df_month["Employee Name"].astype(str).str.strip().str.lower() == target_emp.lower()) & (df_month["Date"] == date_str)]
                is_pub_hol = date_str in holidays_dict_curr

                if entry_status in ["PL", "LWP", "Absent"]:
                    in_t_str, out_t_str = "00:00", "00:00"
                else:
                    in_t_str, out_t_str = in_time.strftime("%H:%M"), out_time.strftime("%H:%M")

                is_overlapping = False

                if not existing_match.empty:
                    idx = existing_match.index[0]
                    if entry_status not in ["PL", "LWP", "Absent"]:
                        curr_in = str(df_month.at[idx, "In Time"])
                        curr_out = str(df_month.at[idx, "Out Time"])

                        if check_time_overlap(curr_in, curr_out, in_t_str, out_t_str):
                            st.error(f"⚠️ Overlap Error: The entered time ({in_t_str} to {out_t_str}) overlaps with an already existing entry!")
                            is_overlapping = True
                        else:
                            if curr_in and curr_in != "00:00":
                                in_t_str = curr_in + ", " + in_t_str
                            if curr_out and curr_out != "00:00":
                                out_t_str = curr_out + ", " + out_t_str

                if not is_overlapping:
                    if not existing_match.empty:
                        tot, late, out_e, ot = calculate_times(in_t_str, out_t_str, day_str, entry_status, is_pub_hol)

                        df_month.at[idx, "In Time"] = in_t_str
                        df_month.at[idx, "Out Time"] = out_t_str
                        df_month.at[idx, "Total Hours"] = tot
                        df_month.at[idx, "Late Hours"] = late
                        df_month.at[idx, "Out Hours"] = out_e
                        df_month.at[idx, "OT Hours"] = ot
                        df_month.at[idx, "Status"] = entry_status

                        save_data(df_month, target_sheet)
                        st.session_state.flash_msg = f"✅ Additional punch added for {target_emp} on {date_str}!"
                    else:
                        tot, late, out_e, ot = calculate_times(in_t_str, out_t_str, day_str, entry_status, is_pub_hol)
                        new_entry = pd.DataFrame({
                            "Employee Name": [target_emp],
                            "Date": [date_str],
                            "Day": [day_str],
                            "In Time": [in_t_str],
                            "Out Time": [out_t_str],
                            "Late Hours": [late],
                            "Out Hours": [out_e],
                            "Total Hours": [tot],
                            "OT Hours": [ot],
                            "Status": [entry_status]
                        })
                        df_month = pd.concat([df_month, new_entry], ignore_index=True)
                        save_data(df_month, target_sheet)
                        st.session_state.flash_msg = f"✅ Record for {target_emp} on {date_str} saved successfully!"

                    st.session_state.filter_month_dash = target_sheet
                    st.session_state.last_edited = f"{target_emp}_{date_str}"
                    st.session_state.form_reset_counter += 1
                    st.rerun()

        st.divider()

        # ==========================================
        # PENDING ATTENDANCE SECTION
        # ==========================================
        if is_admin_unlocked:
            st.subheader("⏳ Pending Attendance & Bulk Entry (Admin)")

            all_sheets_pend = get_all_sheet_names()
            if today_sheet not in all_sheets_pend:
                all_sheets_pend.append(today_sheet)
            pend_month_opts = sorted(list(dict.fromkeys(all_sheets_pend)), key=_parse_sheet_ym, reverse=True)

            pf1, pf2, pf3 = st.columns([2, 4, 4], vertical_alignment="bottom")
            with pf1:
                sel_pend_sheet = st.selectbox("📅 Select Month", options=pend_month_opts, key="admin_pend_month")
            with pf2:
                sel_pend_emps = st.multiselect(
                    "👤 Filter Employee(s)",
                    options=st.session_state.emp_list,
                    placeholder="All Employees...",
                    key="admin_pend_emps"
                )
            with pf3:
                select_all_pend = st.checkbox(
                    "✅ Select All Pending Rows",
                    value=False,
                    key=f"sel_all_pend_{sel_pend_sheet}_{st.session_state.form_reset_counter}"
                )

            p_year, p_month = _parse_sheet_ym(sel_pend_sheet)
            m_start = date(p_year, p_month, 1)
            m_end = date(p_year, p_month, calendar.monthrange(p_year, p_month)[1])

            if (p_year, p_month) > (today_ist.year, today_ist.month):
                scan_end = None
            elif (p_year, p_month) == (today_ist.year, today_ist.month):
                scan_end = today_ist
            else:
                scan_end = m_end

            if sel_pend_sheet not in st.session_state.cached_data:
                st.session_state.cached_data[sel_pend_sheet] = load_data(sel_pend_sheet)
            df_pend_src = st.session_state.cached_data[sel_pend_sheet]

            emps_to_scan = sel_pend_emps if sel_pend_emps else st.session_state.emp_list
            admin_pending_rows = []

            if scan_end is not None:
                for emp_check in emps_to_scan:
                    emp_dates_set = set()
                    df_e_sub = pd.DataFrame()
                    if not df_pend_src.empty:
                        df_e_sub = df_pend_src[
                            df_pend_src["Employee Name"].astype(str).str.strip().str.lower() == emp_check.strip().lower()
                        ].copy()
                        if not df_e_sub.empty:
                            df_e_sub["RealDate"] = pd.to_datetime(df_e_sub["Date"], format="%d/%m/%Y", errors="coerce")
                            df_e_sub = df_e_sub.dropna(subset=["RealDate"])
                            emp_dates_set = set(df_e_sub["RealDate"].dt.date.tolist())

                    scan_d = m_start
                    while scan_d <= scan_end:
                        is_sun = (scan_d.weekday() == 6)
                        is_hol = (scan_d.strftime("%d/%m/%Y") in holidays_dict_curr)
                        if not is_sun and not is_hol:
                            if scan_d not in emp_dates_set:
                                admin_pending_rows.append({
                                    "Mark": select_all_pend,
                                    "Employee Name": emp_check,
                                    "Date": scan_d.strftime("%d/%m/%Y"),
                                    "Day": scan_d.strftime("%a"),
                                    "Pending Type": "Pending (Today)" if scan_d == today_ist else "Missing",
                                    "Status": "Regular",
                                    "In Time": "08:00",
                                    "Out Time": "18:00"
                                })
                            elif scan_d == today_ist and not _is_emp_shift_done(df_e_sub, scan_d):
                                last_out_s = _get_last_out_str(df_e_sub, scan_d)
                                def_out_s = "18:00" if last_out_s < "18:00" else last_out_s
                                admin_pending_rows.append({
                                    "Mark": select_all_pend,
                                    "Employee Name": emp_check,
                                    "Date": scan_d.strftime("%d/%m/%Y"),
                                    "Day": scan_d.strftime("%a"),
                                    "Pending Type": "Incomplete Shift",
                                    "Status": "Regular",
                                    "In Time": last_out_s,
                                    "Out Time": def_out_s
                                })
                        scan_d += timedelta(days=1)

            if admin_pending_rows:
                df_pend_admin = pd.DataFrame(admin_pending_rows)
                edited_pend = st.data_editor(
                    df_pend_admin,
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
                    use_container_width=True,
                    hide_index=True,
                    key=f"admin_pend_ed_{sel_pend_sheet}_{select_all_pend}_{len(sel_pend_emps)}_{st.session_state.form_reset_counter}"
                )

                if st.button("💾 Save Selected Pending Entries", type="primary", use_container_width=False, key="save_pending_bulk_btn"):
                    rows_to_save = edited_pend[edited_pend["Mark"] == True]
                    if rows_to_save.empty:
                        st.warning("⚠️ Please tick at least one row in the 'Mark' column to save.")
                    else:
                        df_target = df_pend_src.copy()
                        new_rows_bulk = []
                        saved_cnt = 0
                        skipped_cnt = 0

                        for _, r in rows_to_save.iterrows():
                            emp_n = str(r["Employee Name"]).strip()
                            date_s = str(r["Date"]).strip()
                            day_s = str(r["Day"]).strip()
                            stat = str(r["Status"]).strip() if pd.notna(r["Status"]) else "Regular"
                            if stat not in ["Regular", "Holiday", "PL", "LWP", "Absent"]:
                                stat = "Regular"
                            is_pub_hol = date_s in holidays_dict_curr

                            if stat in ["PL", "LWP", "Absent"]:
                                in_t, out_t = "00:00", "00:00"
                            else:
                                in_t = str(r["In Time"]).strip() if pd.notna(r["In Time"]) and str(r["In Time"]).strip() else "08:00"
                                out_t = str(r["Out Time"]).strip() if pd.notna(r["Out Time"]) and str(r["Out Time"]).strip() else "18:00"
                                if parse_time(out_t) < parse_time(in_t):
                                    skipped_cnt += 1
                                    continue

                            existing_m = df_target[
                                (df_target["Employee Name"].astype(str).str.strip().str.lower() == emp_n.lower()) &
                                (df_target["Date"] == date_s)
                            ]

                            if not existing_m.empty:
                                idx_ex = existing_m.index[0]
                                if stat not in ["PL", "LWP", "Absent"]:
                                    curr_in = str(df_target.at[idx_ex, "In Time"])
                                    curr_out = str(df_target.at[idx_ex, "Out Time"])
                                    if check_time_overlap(curr_in, curr_out, in_t, out_t):
                                        skipped_cnt += 1
                                        continue
                                    if curr_in and curr_in != "00:00":
                                        in_t = curr_in + ", " + in_t
                                    if curr_out and curr_out != "00:00":
                                        out_t = curr_out + ", " + out_t

                                tot, late, out_e, ot = calculate_times(in_t, out_t, day_s, stat, is_pub_hol)
                                df_target.at[idx_ex, "In Time"] = in_t
                                df_target.at[idx_ex, "Out Time"] = out_t
                                df_target.at[idx_ex, "Total Hours"] = tot
                                df_target.at[idx_ex, "Late Hours"] = late
                                df_target.at[idx_ex, "Out Hours"] = out_e
                                df_target.at[idx_ex, "OT Hours"] = ot
                                df_target.at[idx_ex, "Status"] = stat
                                saved_cnt += 1
                            else:
                                tot, late, out_e, ot = calculate_times(in_t, out_t, day_s, stat, is_pub_hol)
                                new_rows_bulk.append({
                                    "Employee Name": emp_n, "Date": date_s, "Day": day_s,
                                    "In Time": in_t, "Out Time": out_t, "Late Hours": late, "Out Hours": out_e,
                                    "Total Hours": tot, "OT Hours": ot, "Status": stat
                                })
                                saved_cnt += 1

                        if new_rows_bulk:
                            df_target = pd.concat([df_target, pd.DataFrame(new_rows_bulk)], ignore_index=True)

                        if saved_cnt > 0:
                            save_data(df_target, sel_pend_sheet)
                            st.session_state.filter_month_dash = sel_pend_sheet
                            st.session_state.form_reset_counter += 1
                            msg = f"✅ {saved_cnt} pending attendance entry(s) saved for {sel_pend_sheet}!"
                            if skipped_cnt > 0:
                                msg += f" ({skipped_cnt} skipped due to invalid/overlapping time)"
                            st.session_state.flash_msg = msg
                            st.rerun()
                        else:
                            st.error("⚠️ Could not save selected entries (check for overlapping or invalid In/Out times).")
            else:
                st.success(f"✅ No pending attendance for {sel_pend_sheet}!")

        else:
            active_emp_date = max(today_ist, entry_date)
            emp_pend_sheet = get_sheet_name(active_emp_date)
            emp_pending_rows = []

            if (active_emp_date.year, active_emp_date.month) == (today_ist.year, today_ist.month) and target_emp:
                emp_dates_set = set()
                df_e_sub = pd.DataFrame()
                if not df_month_check.empty:
                    df_e_sub = df_month_check[
                        df_month_check["Employee Name"].astype(str).str.strip().str.lower() == target_emp.strip().lower()
                    ].copy()
                    if not df_e_sub.empty:
                        df_e_sub["RealDate"] = pd.to_datetime(df_e_sub["Date"], format="%d/%m/%Y", errors="coerce")
                        df_e_sub = df_e_sub.dropna(subset=["RealDate"])
                        emp_dates_set = set(df_e_sub["RealDate"].dt.date.tolist())

                scan_d = min(emp_dates_set) if emp_dates_set else date(today_ist.year, today_ist.month, 1)
                while scan_d <= today_ist:
                    is_sun = (scan_d.weekday() == 6)
                    is_hol = (scan_d.strftime("%d/%m/%Y") in holidays_dict_curr)
                    if not is_sun and not is_hol:
                        if scan_d not in emp_dates_set:
                            emp_pending_rows.append({
                                "Employee Name": target_emp,
                                "Pending Date": scan_d.strftime("%d/%m/%Y"),
                                "Day": scan_d.strftime("%a"),
                                "Status": "Pending (Today)" if scan_d == today_ist else "Missing"
                            })
                        elif scan_d == today_ist and not _is_emp_shift_done(df_e_sub, scan_d):
                            emp_pending_rows.append({
                                "Employee Name": target_emp,
                                "Pending Date": scan_d.strftime("%d/%m/%Y"),
                                "Day": scan_d.strftime("%a"),
                                "Status": "Incomplete Shift"
                            })
                    scan_d += timedelta(days=1)

            st.subheader(f"⏳ Pending Attendance ({emp_pend_sheet})")
            pend_col, _ = st.columns([6, 4])
            with pend_col:
                if emp_pending_rows:
                    st.dataframe(pd.DataFrame(emp_pending_rows), use_container_width=True, hide_index=True)
                else:
                    st.success(f"✅ No pending attendance for {emp_pend_sheet}!")

    elif entry_mode == "📂 Bulk Upload (Excel/CSV)" and is_admin_unlocked:
        st.subheader("📂 Upload Monthly Excel/CSV")

        col_up1, col_up_blank = st.columns([6, 4])
        with col_up1:
            st.markdown("""
            **Instructions:**
            1. File must have columns: `Employee Name`, `Date` (DD/MM/YYYY), `In Time` (HH:MM), `Out Time` (HH:MM), `Status` (Optional).
            2. Overlap Protection is Active: Duplicates or overlapping times will be automatically skipped!
            """)

            template_df = pd.DataFrame({
                "Employee Name": ["Manoj Kumar", "Ramesh Patel", "Suresh Desai"],
                "Date": ["01/11/2026", "02/11/2026", "03/11/2026"],
                "In Time": ["08:00", "09:15", ""],
                "Out Time": ["18:00", "18:00", ""],
                "Status": ["Regular", "Holiday", "PL"]
            })
            csv_template = template_df.to_csv(index=False).encode('utf-8')

            st.download_button(
                label="📥 Download CSV Template",
                data=csv_template,
                file_name="Attendance_Template.csv",
                mime="text/csv",
            )
            st.write("")

            uploaded_file = st.file_uploader("Upload CSV or Excel file", type=["csv", "xlsx"])

            if uploaded_file is not None:
                try:
                    if uploaded_file.name.endswith('.csv'):
                        df_upload = pd.read_csv(uploaded_file)
                    else:
                        df_upload = pd.read_excel(uploaded_file)

                    required_cols = ["Employee Name", "Date", "In Time", "Out Time"]
                    if not all(c in df_upload.columns for c in required_cols):
                        st.error(f"Missing required columns! Required: {required_cols}")
                    else:
                        st.write("Preview of Uploaded Data:")
                        st.dataframe(df_upload.head(3), use_container_width=True)

                        if st.button("🚀 Process & Upload Bulk Data", type="primary"):
                            success_count = 0
                            grouped = df_upload.groupby('Date')
                            holidays_dict = get_flat_holiday_dates()
                            master_emps = st.session_state.emp_list

                            for date_val, group in grouped:
                                try:
                                    d_obj = pd.to_datetime(date_val, format='%d/%m/%Y', errors='coerce').date()
                                    if pd.isna(d_obj):
                                        continue

                                    sheet_n = get_sheet_name(d_obj)
                                    day_s = d_obj.strftime("%a")
                                    date_s = d_obj.strftime("%d/%m/%Y")
                                    is_pub_hol = date_s in holidays_dict

                                    if sheet_n not in st.session_state.cached_data:
                                        st.session_state.cached_data[sheet_n] = load_data(sheet_n)
                                    df_db = st.session_state.cached_data[sheet_n].copy()
                                    new_rows = []

                                    for _, r in group.iterrows():
                                        ename = str(r['Employee Name']).strip().title()
                                        if ename not in master_emps:
                                            continue

                                        stat = str(r.get('Status', 'Regular')) if pd.notna(r.get('Status')) else 'Regular'
                                        if stat not in ["Regular", "Holiday", "PL", "LWP", "Absent"]:
                                            stat = "Regular"

                                        in_val = str(r['In Time']).strip() if pd.notna(r['In Time']) else "08:00"
                                        out_val = str(r['Out Time']).strip() if pd.notna(r['Out Time']) else "18:00"

                                        existing_match = df_db[(df_db["Employee Name"].str.lower() == ename.lower()) & (df_db["Date"] == date_s)]

                                        if not existing_match.empty:
                                            idx = existing_match.index[0]
                                            if stat not in ["PL", "LWP", "Absent"]:
                                                curr_in = str(df_db.at[idx, "In Time"])
                                                curr_out = str(df_db.at[idx, "Out Time"])

                                                if check_time_overlap(curr_in, curr_out, in_val, out_val):
                                                    continue

                                                if in_val != "00:00" and curr_in != "00:00":
                                                    in_val = curr_in + ", " + in_val
                                                if out_val != "00:00" and curr_out != "00:00":
                                                    out_val = curr_out + ", " + out_val

                                            tot, late, out_e, ot = calculate_times(in_val, out_val, day_s, stat, is_pub_hol)
                                            df_db.at[idx, "In Time"] = in_val
                                            df_db.at[idx, "Out Time"] = out_val
                                            df_db.at[idx, "Total Hours"] = tot
                                            df_db.at[idx, "Late Hours"] = late
                                            df_db.at[idx, "Out Hours"] = out_e
                                            df_db.at[idx, "OT Hours"] = ot
                                            df_db.at[idx, "Status"] = stat
                                            success_count += 1
                                            continue

                                        tot, late, out_e, ot = calculate_times(in_val, out_val, day_s, stat, is_pub_hol)
                                        new_rows.append({
                                            "Employee Name": ename, "Date": date_s, "Day": day_s,
                                            "In Time": in_val, "Out Time": out_val, "Late Hours": late, "Out Hours": out_e,
                                            "Total Hours": tot, "OT Hours": ot, "Status": stat
                                        })
                                        success_count += 1

                                    if new_rows:
                                        df_db = pd.concat([df_db, pd.DataFrame(new_rows)], ignore_index=True)
                                    save_data(df_db, sheet_n)

                                except Exception:
                                    pass

                            st.session_state.form_reset_counter += 1
                            st.session_state.flash_msg = f"✅ Successfully processed {success_count} valid records!"
                            st.rerun()
                except Exception as e:
                    st.error(f"Error reading file: {e}")

# ==========================================
# TAB 2: HOLIDAY CALENDAR
# ==========================================
elif selected_tab == "🌴 Holiday Calendar":
    st.subheader("🌴 Holiday Calendar")
    if st.session_state.cached_holidays is None:
        st.session_state.cached_holidays = load_holidays_data()
    hol_data = st.session_state.cached_holidays

    if is_admin_unlocked:
        st.info("🔓 You have Administrator access to manage holidays.")

        with st.form("add_holiday_form"):
            hc1, hc2, hc3, hc4, hc_blank = st.columns([1.5, 1.5, 2.5, 1.5, 2], vertical_alignment="bottom")
            with hc1:
                f_date = st.date_input("From Date", value=get_ist_today(), format="DD/MM/YYYY")
            with hc2:
                t_date = st.date_input("To Date", value=f_date, format="DD/MM/YYYY")
            with hc3:
                hol_reason = st.text_input("Occasion / Reason", placeholder="e.g. Diwali Holidays")
            with hc4:
                add_hol = st.form_submit_button("➕ Add Holiday", type="primary")

        if add_hol:
            if t_date < f_date:
                st.error("⚠️ 'To Date' cannot be before 'From Date'!")
            elif not hol_reason.strip():
                st.error("⚠️ Please enter a Reason!")
            else:
                days_count = (t_date - f_date).days + 1
                unique_id = str(uuid.uuid4())[:8]

                hol_data[unique_id] = {
                    "from": f_date.strftime("%d/%m/%Y"),
                    "to": t_date.strftime("%d/%m/%Y"),
                    "reason": _fmt_proper(hol_reason),
                    "days": days_count
                }
                save_holidays_data(hol_data)
                st.session_state.flash_msg = f"✅ Holiday Range Added! ({days_count} Days)"
                st.rerun()

        if hol_data:
            st.write("### 📅 Existing Holidays")
            hol_col, hol_blank = st.columns([6, 4])
            with hol_col:
                for hid, hinfo in list(hol_data.items()):
                    with st.container(border=True):
                        c1, c2, c3, c4 = st.columns([3, 3, 1, 1], vertical_alignment="center")
                        c1.write(f"🗓️ **{hinfo['from']}** to **{hinfo['to']}**")
                        c2.write(f"✨ {hinfo['reason']} ({hinfo['days']} Days)")

                        if c3.button("✏️ Edit", key=f"edit_{hid}", use_container_width=True):
                            st.session_state[f"edit_mode_{hid}"] = not st.session_state.get(f"edit_mode_{hid}", False)
                            st.rerun()

                        if c4.button("🗑️ Delete", key=f"del_{hid}", use_container_width=True):
                            del hol_data[hid]
                            save_holidays_data(hol_data)
                            st.session_state.flash_msg = "✅ Holiday entry deleted successfully!"
                            st.rerun()

                        if st.session_state.get(f"edit_mode_{hid}", False):
                            with st.form(f"edit_form_{hid}"):
                                ec1, ec2, ec3, ec4 = st.columns([1.5, 1.5, 2, 1], vertical_alignment="bottom")
                                curr_f = datetime.strptime(hinfo['from'], "%d/%m/%Y").date()
                                curr_t = datetime.strptime(hinfo['to'], "%d/%m/%Y").date()
                                with ec1:
                                    ef_date = st.date_input("From Date", value=curr_f, format="DD/MM/YYYY", key=f"ef_{hid}")
                                with ec2:
                                    et_date = st.date_input("To Date", value=curr_t, format="DD/MM/YYYY", key=f"et_{hid}")
                                with ec3:
                                    ereason = st.text_input("Reason", value=hinfo['reason'], placeholder="Enter occasion...", key=f"er_{hid}")
                                with ec4:
                                    update_btn = st.form_submit_button("💾 Save", type="primary")

                            if update_btn:
                                if et_date < ef_date:
                                    st.error("⚠️ 'To Date' cannot be before 'From Date'!")
                                else:
                                    hol_data[hid]['from'] = ef_date.strftime("%d/%m/%Y")
                                    hol_data[hid]['to'] = et_date.strftime("%d/%m/%Y")
                                    hol_data[hid]['reason'] = _fmt_proper(ereason)
                                    hol_data[hid]['days'] = (et_date - ef_date).days + 1
                                    save_holidays_data(hol_data)
                                    st.session_state[f"edit_mode_{hid}"] = False
                                    st.session_state.flash_msg = "✅ Holiday updated!"
                                    st.rerun()
    else:
        st.write("### 📅 Upcoming / Declared Holidays")
        if hol_data:
            hol_list = []
            for hid, hinfo in hol_data.items():
                hol_list.append({
                    "Reason": hinfo['reason'],
                    "From Date": hinfo['from'],
                    "To Date": hinfo['to'],
                    "Total Days": hinfo['days']
                })
            df_hol = pd.DataFrame(hol_list)
            df_hol['SortDate'] = pd.to_datetime(df_hol['From Date'], format='%d/%m/%Y', errors='coerce')
            df_hol = df_hol.sort_values('SortDate').drop(columns=['SortDate']).reset_index(drop=True)
            df_hol.index = range(1, len(df_hol) + 1)

            hol_col, _ = st.columns([6, 4])
            with hol_col:
                st.dataframe(df_hol, use_container_width=True)
        else:
            st.write("No holidays declared yet.")

# ==========================================
# TAB 3: DASHBOARD & HISTORY (PARALLEL FETCH)
# ==========================================
elif selected_tab == "📊 Dashboard & History":
    formatted_name = st.session_state.current_user
    current_month_str = get_sheet_name(get_ist_today())
    all_sheets_raw = get_all_sheet_names()
    if current_month_str not in all_sheets_raw:
        all_sheets_raw.insert(0, current_month_str)

    available_sheets = ["All Months"] + all_sheets_raw

    col_f1, col_f2, col_f_blank = st.columns([2, 3.5, 4.5])
    with col_f1:
        selected_sheet = st.selectbox("Select Month to View", available_sheets, key="filter_month_dash")

    if is_admin_unlocked:
        with col_f2:
            selected_emps = st.multiselect(
                "👤 Select Employee(s)",
                options=st.session_state.emp_list,
                placeholder="All Employees (Select 1 or more...)",
                key="admin_emp_multiselect"
            )
        selected_emp = selected_emps[0] if len(selected_emps) == 1 else "All Employees"
    else:
        selected_emps = [formatted_name]
        selected_emp = formatted_name

    if selected_sheet == "All Months":
        sheets_all = get_all_sheet_names()
        missing_sheets = [s for s in sheets_all if s not in st.session_state.cached_data]
        if missing_sheets:
            holidays_for_par = get_flat_holiday_dates()

            def _fetch_raw_sheet(sht_name):
                try:
                    u = f"{FIREBASE_URL}/{requests.utils.quote(str(sht_name))}.json"
                    r = http.get(u, timeout=10)
                    return sht_name, r.json() if r.status_code == 200 else None
                except Exception:
                    return sht_name, None

            with ThreadPoolExecutor(max_workers=min(8, len(missing_sheets))) as executor:
                fetched_results = list(executor.map(_fetch_raw_sheet, missing_sheets))

            for sht_name, raw_d in fetched_results:
                if raw_d:
                    if isinstance(raw_d, dict):
                        df_p = pd.DataFrame(list(raw_d.values()))
                    else:
                        df_p = pd.DataFrame([row for row in raw_d if row is not None])
                    for col in ATT_COLUMNS:
                        if col not in df_p.columns:
                            if col == "Status":
                                df_p[col] = "Regular"
                            elif col in ["Late Hours", "Out Hours", "Total Hours", "OT Hours"]:
                                df_p[col] = "00:00"
                            elif col == "In Time":
                                df_p[col] = "08:00"
                            elif col == "Out Time":
                                df_p[col] = "18:00"
                            else:
                                df_p[col] = ""
                    for idx_p, row_p in df_p.iterrows():
                        in_t = str(row_p.get("In Time", "08:00"))
                        if pd.isna(row_p.get("In Time")) or in_t.lower() == 'nan':
                            continue
                        try:
                            tot, late, out_e, ot = calculate_times(
                                in_t,
                                str(row_p.get("Out Time", "18:00")),
                                str(row_p.get("Day", "Mon")),
                                str(row_p.get("Status", "Regular")),
                                str(row_p.get("Date", "")) in holidays_for_par
                            )
                            df_p.at[idx_p, "Total Hours"] = tot
                            df_p.at[idx_p, "Late Hours"] = late
                            df_p.at[idx_p, "Out Hours"] = out_e
                            df_p.at[idx_p, "OT Hours"] = ot
                        except Exception:
                            pass
                    st.session_state.cached_data[sht_name] = df_p[ATT_COLUMNS]
                else:
                    st.session_state.cached_data[sht_name] = pd.DataFrame(columns=ATT_COLUMNS)

        df_list = []
        for sht in sheets_all:
            df_temp = st.session_state.cached_data.get(sht, pd.DataFrame())
            if not df_temp.empty:
                df_temp = df_temp.copy()
                df_temp["_Original_Sheet"] = sht
                df_temp["_Original_Index"] = df_temp.index
                df_list.append(df_temp)
        df_display = pd.concat(df_list, ignore_index=True) if df_list else pd.DataFrame()
    else:
        if selected_sheet not in st.session_state.cached_data:
            st.session_state.cached_data[selected_sheet] = load_data(selected_sheet)
        df_temp = st.session_state.cached_data[selected_sheet]
        if not df_temp.empty:
            df_display = df_temp.copy()
            df_display["_Original_Sheet"] = selected_sheet
            df_display["_Original_Index"] = df_temp.index
        else:
            df_display = pd.DataFrame()

    if not df_display.empty:
        df_display["RealDate"] = pd.to_datetime(df_display["Date"], format="%d/%m/%Y")
        df_display = df_display.sort_values(by=["Employee Name", "RealDate"]).drop(columns=["RealDate"])
        df_display = df_display.reset_index(drop=True)
        df_display = df_display.fillna("")

        if selected_emps:
            lower_emps = [e.strip().lower() for e in selected_emps]
            df_display = df_display[df_display["Employee Name"].astype(str).str.strip().str.lower().isin(lower_emps)]

        final_display_columns = ATT_COLUMNS + ["_Original_Sheet", "_Original_Index"]
        for c in final_display_columns:
            if c not in df_display.columns:
                df_display[c] = ""
        df_display = df_display[final_display_columns]

        st.divider()

    if df_display.empty:
        st.warning("No records found with the current filters.")
    else:
        total_reg_mins = 0
        for val in df_display["Total Hours"]:
            if pd.notna(val) and ":" in str(val):
                h, m = map(int, str(val).split(":"))
                total_reg_mins += h * 60 + m
        reg_hours, reg_mins = divmod(total_reg_mins, 60)

        total_ot_mins = 0
        for val in df_display["OT Hours"]:
            if pd.notna(val) and ":" in str(val):
                h, m = map(int, str(val).split(":"))
                total_ot_mins += h * 60 + m
        ot_hours, ot_mins = divmod(total_ot_mins, 60)

        total_late_mins = 0
        for val in df_display["Late Hours"]:
            if pd.notna(val) and ":" in str(val):
                h, m = map(int, str(val).split(":"))
                total_late_mins += h * 60 + m
        late_hours, late_mins = divmod(total_late_mins, 60)

        total_out_mins = 0
        for val in df_display["Out Hours"]:
            if pd.notna(val) and ":" in str(val):
                h, m = map(int, str(val).split(":"))
                total_out_mins += h * 60 + m
        out_hours, out_mins = divmod(total_out_mins, 60)

        tot_lo_hours, tot_lo_mins = divmod(total_late_mins + total_out_mins, 60)

        pl_count = len(df_display[df_display["Status"] == "PL"])
        absent_count = len(df_display[df_display["Status"].isin(["LWP", "Absent"])])

        st.markdown('<div class="summary-container">', unsafe_allow_html=True)
        if len(selected_emps) == 1:
            st.subheader(f"📊 Summary Data ({selected_emps[0]})")
        elif len(selected_emps) > 1:
            st.subheader(f"📊 Summary Data ({len(selected_emps)} Employees Selected)")
        else:
            st.subheader("📊 Master Attendance Data (All Employees)")

        m1, m2, m3, m4, m5 = st.columns(5)
        with m1:
            st.metric(label="🕒 Total Working Hrs", value=f"{reg_hours:02d}:{reg_mins:02d}")
        with m2:
            st.metric(label="🔥 Total OT Hrs", value=f"{ot_hours:02d}:{ot_mins:02d}")
        with m3:
            st.metric(label="⚠️ Total Late/Out Hrs", value=f"{tot_lo_hours:02d}:{tot_lo_mins:02d}")
        with m4:
            st.metric(label="🌴 Paid Leaves (PL)", value=pl_count)
        with m5:
            st.metric(label="❌ Absent (LWP)", value=absent_count)
        st.markdown('</div>', unsafe_allow_html=True)

        st.write("")
        st.divider()

        hol_dict_hl = get_flat_holiday_dates()

        head_col1, head_col2 = st.columns([8, 2], vertical_alignment="center")
        with head_col1:
            st.subheader("📋 Attendance Records")
        with head_col2:
            buffer = io.BytesIO()
            with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
                export_sheet_name = selected_sheet if selected_sheet != "All Months" else "All_Months"

                if selected_emp != "All Employees":
                    df_export = df_display.drop(columns=["_Original_Sheet", "_Original_Index", "Employee Name"], errors='ignore')
                    df_export.to_excel(writer, index=False, startrow=2, sheet_name=export_sheet_name)
                    worksheet = writer.sheets[export_sheet_name]

                    center_align = Alignment(horizontal='center', vertical='center')
                    thin_border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'), bottom=Side(style='thin'))

                    red_fill = PatternFill(start_color='FF4C4C', end_color='FF4C4C', fill_type='solid')
                    gray_fill = PatternFill(start_color='D9D9D9', end_color='D9D9D9', fill_type='solid')
                    yellow_fill_name = PatternFill(start_color='FFFF00', end_color='FFFF00', fill_type='solid')
                    total_fill = PatternFill(start_color='FFF2CC', end_color='FFF2CC', fill_type='solid')
                    holiday_fill = PatternFill(start_color='B3D9FF', end_color='B3D9FF', fill_type='solid')

                    white_bold_font = Font(color="FFFFFF", bold=True)
                    black_bold_font = Font(color="000000", bold=True)
                    header_font = Font(bold=True)
                    total_font = Font(bold=True, size=12)

                    worksheet.merge_cells('A1:B1')
                    worksheet.merge_cells('C1:D1')

                    a1 = worksheet['A1']
                    a1.value = "Employee Name :"
                    a1.fill = gray_fill
                    a1.font = header_font
                    a1.alignment = center_align

                    c1 = worksheet['C1']
                    c1.value = selected_emp
                    c1.fill = yellow_fill_name
                    c1.font = header_font
                    c1.alignment = center_align

                    for r in worksheet['A1:D1']:
                        for c in r:
                            c.border = thin_border

                    for col_idx in range(1, 10):
                        cell = worksheet.cell(row=3, column=col_idx)
                        cell.fill = gray_fill
                        cell.font = header_font
                        cell.alignment = center_align
                        cell.border = thin_border

                    day_col_idx = 2
                    status_col_idx = 9
                    max_data_row = 3 + len(df_export)

                    for row_idx in range(4, max_data_row + 1):
                        date_val_xls = worksheet.cell(row=row_idx, column=1).value
                        day_val = worksheet.cell(row=row_idx, column=day_col_idx).value
                        status_val = worksheet.cell(row=row_idx, column=status_col_idx).value

                        is_sunday = (day_val == "Sun")
                        is_holiday = (status_val == "Holiday") or (str(date_val_xls) in hol_dict_hl)

                        for col_idx in range(1, 10):
                            cell = worksheet.cell(row=row_idx, column=col_idx)
                            cell.alignment = center_align
                            cell.border = thin_border
                            if is_sunday:
                                cell.fill = red_fill
                                cell.font = white_bold_font
                            elif is_holiday:
                                cell.fill = holiday_fill
                                cell.font = black_bold_font

                    total_row_idx = max_data_row + 2
                    worksheet.merge_cells(start_row=total_row_idx, start_column=3, end_row=total_row_idx, end_column=4)

                    worksheet.cell(row=total_row_idx, column=3, value="TOTAL")
                    worksheet.cell(row=total_row_idx, column=5, value=f"{late_hours:02d}:{late_mins:02d}")
                    worksheet.cell(row=total_row_idx, column=6, value=f"{out_hours:02d}:{out_mins:02d}")
                    worksheet.cell(row=total_row_idx, column=7, value=f"{reg_hours:02d}:{reg_mins:02d}")
                    worksheet.cell(row=total_row_idx, column=8, value=f"{ot_hours:02d}:{ot_mins:02d}")

                    for col_idx in range(1, 10):
                        cell = worksheet.cell(row=total_row_idx, column=col_idx)
                        cell.border = thin_border
                        cell.fill = total_fill
                        cell.font = total_font
                        cell.alignment = center_align

                    empty_row_idx = max_data_row + 1
                    for row_idx in range(1, worksheet.max_row + 1):
                        if row_idx == 2 or row_idx == empty_row_idx:
                            worksheet.row_dimensions[row_idx].height = 6
                        else:
                            worksheet.row_dimensions[row_idx].height = 18

                    for col_idx in range(1, worksheet.max_column + 1):
                        max_length = 0
                        col_letter = get_column_letter(col_idx)
                        for row_idx in range(3, worksheet.max_row + 1):
                            cell_val = worksheet.cell(row=row_idx, column=col_idx).value
                            try:
                                if cell_val and len(str(cell_val)) > max_length:
                                    max_length = len(str(cell_val))
                            except Exception:
                                pass
                        worksheet.column_dimensions[col_letter].width = max_length + 3
                else:
                    df_export = df_display.drop(columns=["_Original_Sheet", "_Original_Index"], errors='ignore')
                    df_export.to_excel(writer, index=False, sheet_name=export_sheet_name)
                    worksheet = writer.sheets[export_sheet_name]

                    header_fill = PatternFill(start_color='D9D9D9', end_color='D9D9D9', fill_type='solid')
                    header_font = Font(bold=True)
                    for cell in worksheet[1]:
                        cell.fill = header_fill
                        cell.font = header_font

                    for column_cells in worksheet.columns:
                        length = max(len(str(cell.value)) for cell in column_cells)
                        worksheet.column_dimensions[get_column_letter(column_cells[0].column)].width = length + 2

            excel_data = buffer.getvalue()
            file_name_export = f"Attendance_{selected_sheet}.xlsx".replace(" ", "_")

            st.download_button(
                label="⬇️ Download Excel",
                data=excel_data,
                file_name=file_name_export,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

        st.markdown("💡 **Tip:** Click Edit or Delete to manage individual records.")

        for index, row in df_display.iterrows():
            status_color = "#5cd65c"

            if row['Day'] == 'Sun':
                status_color = "#ff4c4c"
            elif row['Status'] == 'Holiday' or row['Date'] in hol_dict_hl:
                status_color = "#4da6ff"
            elif row['Status'] in ['PL', 'LWP', 'Absent']:
                status_color = "#ffb366"
            elif st.session_state.last_edited == f"{row['Employee Name']}_{row['Date']}":
                status_color = "#ffff66"

            can_edit = is_admin_unlocked or (is_employee_unlocked and row['Employee Name'].strip().lower() == st.session_state.current_user.strip().lower())

            col_rec, col_blank = st.columns([8, 2])
            with col_rec:
                with st.container(border=True):
                    if can_edit:
                        c_info, c_edit, c_del = st.columns([6, 1, 1], vertical_alignment="center")
                    else:
                        c_info, c_blank_space = st.columns([7, 1], vertical_alignment="center")

                    with c_info:
                        st.markdown(f"""
                        <div style="border-left: 5px solid {status_color}; padding: 4px 15px; border-radius: 2px;">
                            <span style="color: var(--text-color); opacity: 0.7; font-size: 0.9em; margin-right: 15px;">{row['Date']} ({row['Day']})</span>
                            <strong style="font-size: 1.05em; margin-right: 15px; color: var(--text-color);">{row['Employee Name']}</strong>
                            <span style="font-size: 0.95em; color: var(--text-color); opacity: 0.8;">{row['Status']} | In: {row['In Time']} - Out: {row['Out Time']} | Total: <span style="font-weight:bold;">{row['Total Hours']}</span> <span style="font-size: 0.9em;">(OT: {row['OT Hours']} | Late: {row['Late Hours']} | Out: {row['Out Hours']})</span></span>
                        </div>
                        """, unsafe_allow_html=True)

                    if can_edit:
                        with c_edit:
                            if st.button("✏️ Edit", key=f"e_{row['_Original_Index']}_{row['_Original_Sheet']}", use_container_width=True):
                                st.session_state.edit_row = {"index": row['_Original_Index'], "sheet": row['_Original_Sheet'], "data": row}
                                st.session_state.del_row = None
                                st.rerun()

                        with c_del:
                            if st.button("🗑️ Del", key=f"d_{row['_Original_Index']}_{row['_Original_Sheet']}", use_container_width=True):
                                st.session_state.del_row = {"index": row['_Original_Index'], "sheet": row['_Original_Sheet'], "data": row}
                                st.session_state.edit_row = None
                                st.rerun()

                        if st.session_state.edit_row and st.session_state.edit_row["index"] == row['_Original_Index'] and st.session_state.edit_row["sheet"] == row['_Original_Sheet']:
                            st.markdown("---")
                            row_data = st.session_state.edit_row["data"]
                            selected_idx = st.session_state.edit_row["index"]
                            selected_sheet_orig = st.session_state.edit_row["sheet"]

                            with st.form(f"edit_form_hist_{selected_idx}_{selected_sheet_orig}"):
                                ce1, ce2, ce3, ce4, ce5, ce6 = st.columns([1.5, 1.5, 1, 1, 0.8, 0.8], vertical_alignment="bottom")
                                with ce1:
                                    d_obj = datetime.strptime(row_data["Date"], "%d/%m/%Y").date()
                                    e_date = st.date_input("Date", value=d_obj, format="DD/MM/YYYY")
                                with ce2:
                                    def_status = ["Regular", "Holiday", "PL", "LWP", "Absent"]
                                    curr_stat = row_data.get("Status", "Regular")
                                    e_stat = st.selectbox("Status", def_status, index=def_status.index(curr_stat) if curr_stat in def_status else 0)
                                with ce3:
                                    e_in = st.text_input("In Time", value=row_data["In Time"], placeholder="HH:MM")
                                with ce4:
                                    e_out = st.text_input("Out Time", value=row_data["Out Time"], placeholder="HH:MM")
                                with ce5:
                                    btn_update = st.form_submit_button("Save", type="primary", use_container_width=True)
                                with ce6:
                                    btn_cancel = st.form_submit_button("Cancel", use_container_width=True)

                                if btn_update:
                                    formatted_e_name = row_data["Employee Name"].strip().title()
                                    date_str_e = e_date.strftime("%d/%m/%Y")
                                    new_sheet = get_sheet_name(e_date)

                                    if selected_sheet_orig not in st.session_state.cached_data:
                                        st.session_state.cached_data[selected_sheet_orig] = load_data(selected_sheet_orig)
                                    df_orig = st.session_state.cached_data[selected_sheet_orig].copy()

                                    if new_sheet == selected_sheet_orig:
                                        temp_check = df_orig.drop(selected_idx, errors='ignore')
                                        is_dup = not temp_check[(temp_check["Employee Name"].astype(str).str.strip().str.lower() == formatted_e_name.lower()) & (temp_check["Date"] == date_str_e)].empty
                                    else:
                                        if new_sheet not in st.session_state.cached_data:
                                            st.session_state.cached_data[new_sheet] = load_data(new_sheet)
                                        df_new = st.session_state.cached_data[new_sheet].copy()
                                        is_dup = not df_new[(df_new["Employee Name"].astype(str).str.strip().str.lower() == formatted_e_name.lower()) & (df_new["Date"] == date_str_e)].empty

                                    if is_dup:
                                        st.error("⚠️ An entry for this employee on this date already exists!")
                                    else:
                                        day_str_e = e_date.strftime("%a")
                                        is_pub_hol = date_str_e in hol_dict_hl
                                        t_hrs, l_hrs, o_hrs, ot_hrs = calculate_times(e_in, e_out, day_str_e, e_stat, is_pub_hol)

                                        if e_stat in ["PL", "LWP", "Absent"]:
                                            in_t_str, out_t_str = "00:00", "00:00"
                                        else:
                                            in_t_str, out_t_str = e_in, e_out

                                        updated_row = pd.DataFrame({
                                            "Employee Name": [formatted_e_name],
                                            "Date": [date_str_e],
                                            "Day": [day_str_e],
                                            "In Time": [in_t_str],
                                            "Out Time": [out_t_str],
                                            "Late Hours": [l_hrs],
                                            "Out Hours": [o_hrs],
                                            "Total Hours": [t_hrs],
                                            "OT Hours": [ot_hrs],
                                            "Status": [e_stat]
                                        })

                                        if new_sheet == selected_sheet_orig:
                                            updated_row.index = [selected_idx]
                                            df_orig.update(updated_row)
                                            save_data(df_orig, selected_sheet_orig)
                                        else:
                                            df_orig = df_orig.drop(selected_idx, errors='ignore')
                                            save_data(df_orig, selected_sheet_orig)
                                            df_new = pd.concat([df_new, updated_row], ignore_index=True)
                                            save_data(df_new, new_sheet)

                                        st.session_state.edit_row = None
                                        st.session_state.form_reset_counter += 1
                                        st.session_state.flash_msg = "✅ Record updated successfully!"
                                        st.rerun()
                                if btn_cancel:
                                    st.session_state.edit_row = None
                                    st.rerun()

                        elif st.session_state.del_row and st.session_state.del_row["index"] == row['_Original_Index'] and st.session_state.del_row["sheet"] == row['_Original_Sheet']:
                            st.markdown("---")
                            st.warning(f"Are you sure you want to delete this record for {row['Employee Name']}?")
                            col_y, col_n = st.columns([1, 10])
                            with col_y:
                                if st.button("Yes", type="primary", key=f"conf_d_{row['_Original_Index']}_{row['_Original_Sheet']}"):
                                    sht = st.session_state.del_row["sheet"]
                                    idx = st.session_state.del_row["index"]
                                    if sht not in st.session_state.cached_data:
                                        st.session_state.cached_data[sht] = load_data(sht)
                                    df_orig = st.session_state.cached_data[sht].copy()
                                    df_orig = df_orig.drop(idx, errors='ignore')
                                    save_data(df_orig, sht)

                                    st.session_state.del_row = None
                                    st.session_state.form_reset_counter += 1
                                    st.session_state.flash_msg = "✅ Entry permanently deleted!"
                                    st.rerun()
                            with col_n:
                                if st.button("Cancel", key=f"canc_d_{row['_Original_Index']}_{row['_Original_Sheet']}"):
                                    st.session_state.del_row = None
                                    st.rerun()

# ==========================================
# TAB 4: SALARY & PAYROLL (AUTO HOLIDAYS + PF + MASTER EXPORT)
# ==========================================
elif selected_tab == "💰 Salary & Payroll":
    all_profiles = load_profiles()

    def _safe_float(val, default=0.0):
        try:
            if val is None or pd.isna(val) or str(val).strip() == "":
                return float(default)
            return float(val)
        except Exception:
            return float(default)

    money_cols = ["CTC", "OT Salary", "Net Salary", "In Hand Salary", "LWP", "Food", "Gratuity", "PT", "PF", "ESIC", "Advance", "Bonus", "Difference"]
    sal_table_config = {col: st.column_config.NumberColumn(format="₹ %,.0f") for col in money_cols}
    sal_table_config["TDS"] = st.column_config.NumberColumn(format="₹ %,.2f")
    for pl_c in ["Opening PL", "PL Used", "PL Balance"]:
        sal_table_config[pl_c] = st.column_config.NumberColumn(format="%d")

    if is_admin_unlocked:
        sal_emp_opts = st.session_state.emp_list
        c_se1, c_se2 = st.columns([3, 7], vertical_alignment="bottom")
        with c_se1:
            sal_emp_name = st.selectbox(
                "👤 Select Employee for Salary",
                options=sal_emp_opts,
                placeholder="Select Employee...",
                key="sal_emp_select"
            ) if sal_emp_opts else ""
    else:
        sal_emp_name = st.session_state.current_user

    if not sal_emp_name:
        st.info("No employees found. Please add employees in 'Manage Employees' first.")
    else:
        matched_prof_key, emp_profile_data = find_profile_data(all_profiles, sal_emp_name)
        df_sal_raw = load_salary_history(sal_emp_name)
        has_sal_history = not df_sal_raw.empty

        now_ist_sal = get_ist_now()
        current_m_name = now_ist_sal.strftime("%b")
        current_yr = now_ist_sal.year

        is_new_sal_emp = True
        df_sal_sorted = pd.DataFrame()
        if has_sal_history:
            df_clean = clean_legacy_salary_columns(df_sal_raw)
            if not df_clean.empty:
                is_new_sal_emp = False
                df_clean['Year'] = pd.to_numeric(df_clean['Year'], errors='coerce').fillna(current_yr).astype(int)
                df_clean['Month'] = df_clean['Month'].apply(normalize_month_str)
                df_clean['Month_Num'] = df_clean['Month'].map(MONTH_DICT).fillna(0).astype(int)
                df_sal_sorted = df_clean.sort_values(by=['Year', 'Month_Num']).reset_index(drop=True)

        default_m = current_m_name
        default_yr = current_yr

        if not is_new_sal_emp and not df_sal_sorted.empty:
            last_r = df_sal_sorted.iloc[-1]
            last_m = normalize_month_str(last_r.get("Month", ""))
            if last_m in MONTH_ORDER:
                l_idx = MONTH_ORDER.index(last_m)
                if l_idx < 11:
                    default_m = MONTH_ORDER[l_idx + 1]
                    default_yr = int(last_r.get("Year", current_yr))
                else:
                    default_m = 'Jan'
                    default_yr = int(last_r.get("Year", current_yr)) + 1

        def_m_idx = MONTH_ORDER.index(default_m) if default_m in MONTH_ORDER else 0
        kb = f"{st.session_state.sal_form_key}_{sal_emp_name.strip()}"

        with st.container(border=True):
            col_m, col_y, col_unlock, col_emp = st.columns([1.2, 1.2, 1.3, 2.3], vertical_alignment="bottom")
            with col_unlock:
                unlock_my = st.checkbox("🔓 Edit Any Month", value=False, key=f"sal_unlock_{kb}") if not is_new_sal_emp else True
            with col_m:
                selected_month = st.selectbox("📅 Month", MONTH_ORDER, index=def_m_idx, disabled=(not is_new_sal_emp and not unlock_my), key=f"sal_m_{kb}")
            with col_y:
                selected_year = st.number_input("🗓️ Year", min_value=2024, max_value=2030, value=default_yr, disabled=(not is_new_sal_emp and not unlock_my), key=f"sal_y_{kb}")
            with col_emp:
                st.text_input("Employee Name", value=sal_emp_name, disabled=True)

            sel_m_num = MONTH_DICT.get(normalize_month_str(selected_month), 1)
            total_m_days = calendar.monthrange(int(selected_year), sel_m_num)[1]
            sundays_in_m = sum(1 for week in calendar.monthcalendar(int(selected_year), sel_m_num) if week[6] != 0)
            pub_hols_in_m = count_public_holidays_in_month(int(selected_year), sel_m_num)
            auto_work_days = max(0, total_m_days - sundays_in_m - pub_hols_in_m)
            auto_work_hrs = float(auto_work_days * 10)
            st.caption(f"📆 **{selected_month}'{int(selected_year)} Calendar:** {total_m_days} Days − {sundays_in_m} Sundays − {pub_hols_in_m} Public Holidays = **{auto_work_days} Working Days ({int(auto_work_hrs)} Hrs)**")

        prof_ctc = _safe_float(emp_profile_data.get("base_salary", 0.0), 0.0)
        form_data = {
            "CTC": prof_ctc, "Working_Hrs": auto_work_hrs, "Food": 0.0, "Gratuity": 0.0,
            "PT": 200.0, "PF": 0.0, "Bonus": 0.0, "Advance": 0.0, "Difference": 0.0,
            "TDS": 0.0, "ESIC": 0.0, "PL_Used": 0
        }
        opening_pl = 0
        is_editing_past = False
        r_ex = None

        if not is_new_sal_emp and not df_sal_sorted.empty:
            df_sal_sorted['_yr_int'] = pd.to_numeric(df_sal_sorted['Year'], errors='coerce').fillna(current_yr).astype(int)
            df_sal_sorted['_m_int'] = df_sal_sorted['Month'].apply(normalize_month_str).map(MONTH_DICT).fillna(0).astype(int)
            df_sal_sorted['_ym'] = df_sal_sorted['_yr_int'] * 12 + df_sal_sorted['_m_int']

            sel_ym = int(selected_year) * 12 + MONTH_DICT.get(normalize_month_str(selected_month), 1)
            existing_row = df_sal_sorted[df_sal_sorted['_ym'] == sel_ym]

            if not existing_row.empty:
                is_editing_past = True
                r_ex = existing_row.iloc[-1]
                form_data["CTC"] = _safe_float(r_ex.get("CTC", 0.0), 0.0)
                saved_wh = _safe_float(r_ex.get("Working Hrs", 0.0), 0.0)
                form_data["Working_Hrs"] = saved_wh if saved_wh > 0 else auto_work_hrs
                form_data["Food"] = _safe_float(r_ex.get("Food", 0.0), 0.0)
                form_data["Gratuity"] = _safe_float(r_ex.get("Gratuity", 0.0), 0.0)
                form_data["PT"] = _safe_float(r_ex.get("PT", 200.0), 200.0)
                form_data["PF"] = _safe_float(r_ex.get("PF", 0.0), 0.0)
                form_data["Bonus"] = _safe_float(r_ex.get("Bonus", 0.0), 0.0)
                form_data["Advance"] = _safe_float(r_ex.get("Advance", 0.0), 0.0)
                form_data["Difference"] = _safe_float(r_ex.get("Difference", 0.0), 0.0)
                form_data["TDS"] = _safe_float(r_ex.get("TDS", 0.0), 0.0)
                form_data["ESIC"] = _safe_float(r_ex.get("ESIC", 0.0), 0.0)
                form_data["PL_Used"] = int(_safe_float(r_ex.get("PL Used", 0), 0.0))
                opening_pl = int(_safe_float(r_ex.get("Opening PL", 0), 0.0))
            else:
                prev_rows = df_sal_sorted[df_sal_sorted['_ym'] < sel_ym]
                if not prev_rows.empty:
                    ref_r = prev_rows.iloc[-1]
                    month_gap = sel_ym - int(ref_r['_ym'])
                    opening_pl = int(_safe_float(ref_r.get("PL Balance", 0), 0.0)) + month_gap
                else:
                    ref_r = df_sal_sorted.iloc[0]
                    month_gap = int(ref_r['_ym']) - sel_ym
                    opening_pl = max(0, int(_safe_float(ref_r.get("Opening PL", 0), 0.0)) - month_gap)

                form_data["CTC"] = prof_ctc if prof_ctc > 0 else _safe_float(ref_r.get("CTC", 0.0), 0.0)
                form_data["PT"] = _safe_float(ref_r.get("PT", 200.0), 200.0)
                form_data["PF"] = _safe_float(ref_r.get("PF", 0.0), 0.0)
                form_data["TDS"] = _safe_float(ref_r.get("TDS", 0.0), 0.0)
                form_data["ESIC"] = _safe_float(ref_r.get("ESIC", 0.0), 0.0)

        att_data = fetch_attendance_totals_for_salary(sal_emp_name, selected_month, int(selected_year))
        att_has_data = any([
            att_data["reg_h"], att_data["reg_m"], att_data["ot_h"], att_data["ot_m"],
            att_data["late_h"], att_data["late_m"], att_data["out_h"], att_data["out_m"], att_data["pl_days"]
        ])

        if is_editing_past and r_ex is not None and not att_has_data:
            def_reg_h, def_reg_m = parse_hm_tuple(r_ex.get("Present Hrs", "0:00"))
            def_late_h, def_late_m = parse_hm_tuple(r_ex.get("Late Hrs", "0:00"))
            def_out_h, def_out_m = parse_hm_tuple(r_ex.get("Out Hrs", "0:00"))
            def_ot_h, def_ot_m = parse_hm_tuple(r_ex.get("OT Hrs", "0:00"))
        else:
            def_reg_h, def_reg_m = att_data["reg_h"], att_data["reg_m"]
            def_late_h, def_late_m = att_data["late_h"], att_data["late_m"]
            def_out_h, def_out_m = att_data["out_h"], att_data["out_m"]
            def_ot_h, def_ot_m = att_data["ot_h"], att_data["ot_m"]

        default_pl_used = form_data["PL_Used"] if is_editing_past else att_data["pl_days"]

        with st.form(key=f"salary_calc_form_{kb}_{selected_month}_{int(selected_year)}_{int(opening_pl)}_{pub_hols_in_m}"):
            col1, col_line, col2 = st.columns([1, 0.04, 1])

            with col1:
                st.subheader("💰 Basic Details (Auto-Synced from Attendance)")
                c1_1, c1_2 = st.columns(2)
                with c1_1:
                    ctc_salary = st.number_input("CTC Salary (₹)", value=float(form_data["CTC"]), format="%.0f")

                    p_h_col, p_m_col = st.columns(2)
                    with p_h_col:
                        present_hrs_input = st.number_input("Present Hrs", value=int(def_reg_h), step=1)
                    with p_m_col:
                        present_mins_input = st.number_input("Present Mins", value=int(def_reg_m), min_value=0, max_value=59, step=1)

                    if is_new_sal_emp:
                        opening_pl = st.number_input("Opening PL Balance", value=0, step=1)
                    else:
                        st.text_input(
                            "Opening PL Balance (Auto)",
                            value=str(int(opening_pl)),
                            disabled=True,
                            key=f"open_pl_auto_{kb}_{selected_month}_{int(selected_year)}_{int(opening_pl)}"
                        )

                    used_pl = st.number_input("PL Used", value=int(default_pl_used), step=1)

                with c1_2:
                    work_hrs = st.number_input(
                        "Working Hrs",
                        value=float(form_data["Working_Hrs"]),
                        min_value=0.0,
                        step=10.0,
                        format="%.0f",
                        key=f"work_hrs_{kb}_{selected_month}_{int(selected_year)}_{pub_hols_in_m}"
                    )

                    l_h_col, l_m_col = st.columns(2)
                    with l_h_col:
                        late_hrs_input = st.number_input("Late Hrs", value=int(def_late_h), step=1)
                    with l_m_col:
                        late_mins_input = st.number_input("Late Mins", value=int(def_late_m), min_value=0, max_value=59, step=1)

                    e_h_col, e_m_col = st.columns(2)
                    with e_h_col:
                        out_hrs_input = st.number_input("Out Hrs", value=int(def_out_h), step=1)
                    with e_m_col:
                        out_mins_input = st.number_input("Out Mins", value=int(def_out_m), min_value=0, max_value=59, step=1)

                    o_h_col, o_m_col = st.columns(2)
                    with o_h_col:
                        ot_hrs_input = st.number_input("OT Hrs", value=int(def_ot_h), step=1)
                    with o_m_col:
                        ot_mins_input = st.number_input("OT Mins", value=int(def_ot_m), min_value=0, max_value=59, step=1)

            with col_line:
                st.markdown("""<style>
.sal-vline {
    width: 2px;
    background-color: rgba(255, 255, 255, 0.2);
    height: 450px;
    margin: 30px auto 0 auto;
    border-radius: 2px;
}
@media (max-width: 768px) { .sal-vline { display: none; } }
</style>
<div class="sal-vline"></div>""", unsafe_allow_html=True)

            with col2:
                st.subheader("📉 Deductions & Additions")
                c2_1, c2_2 = st.columns(2)
                with c2_1:
                    food = st.number_input("Food (₹)", value=float(form_data["Food"]), format="%.0f")
                    pt_tax = st.number_input("PT Tax (₹)", value=float(form_data["PT"]), format="%.0f")
                    pf = st.number_input("PF (₹)", value=float(form_data["PF"]), format="%.0f")
                    tds = st.number_input("TDS (₹)", value=float(form_data["TDS"]), format="%.2f")
                    bonus = st.number_input("Bonus (₹)", value=float(form_data["Bonus"]), format="%.0f")
                with c2_2:
                    gratuity = st.number_input("Gratuity (₹)", value=float(form_data["Gratuity"]), format="%.0f")
                    advance = st.number_input("Loan/Advance (₹)", value=float(form_data["Advance"]), format="%.0f")
                    esic = st.number_input("ESIC (₹)", value=float(form_data["ESIC"]), format="%.0f")
                    difference = st.number_input("Difference (₹)", value=float(form_data["Difference"]), format="%.0f")

            st.markdown('<style>@media (min-width: 769px){[data-testid="stForm"]:has(.sal-btn-center) [data-testid="stElementContainer"]:has([data-testid="stFormSubmitButton"]),[data-testid="stForm"]:has(.sal-btn-center) .element-container:has([data-testid="stFormSubmitButton"]),[data-testid="stForm"]:has(.sal-btn-center) [data-testid="stFormSubmitButton"]{width:100%!important;max-width:100%!important;display:flex!important;justify-content:center!important;}[data-testid="stForm"]:has(.sal-btn-center) [data-testid="stFormSubmitButton"] button{width:auto!important;flex:0 0 auto!important;padding:0 22px!important;}}</style><span class="sal-btn-center"></span>', unsafe_allow_html=True)
            sal_save_clicked = st.form_submit_button("💾 Calculate & Save Salary to Cloud", type="primary", use_container_width=False)

        if sal_save_clicked:
            work_hrs = float(work_hrs) if work_hrs is not None else 0.0
            final_pl_balance = int(opening_pl) - int(used_pl)
            pl_hours_to_add = int(used_pl) * 10

            total_late_mins = (late_hrs_input * 60) + late_mins_input
            total_out_mins = (out_hrs_input * 60) + out_mins_input
            total_ot_mins = (ot_hrs_input * 60) + ot_mins_input
            total_pay_mins = (present_hrs_input * 60) + present_mins_input
            total_min = max(0, total_pay_mins + int(pl_hours_to_add * 60))

            calc_final_hrs = f"{total_min // 60}:{total_min % 60:02d}"
            late_hrs_str = f"{total_late_mins // 60}:{total_late_mins % 60:02d}"
            early_hrs_str = f"{total_out_mins // 60}:{total_out_mins % 60:02d}"
            ot_hrs_str = f"{total_ot_mins // 60}:{total_ot_mins % 60:02d}"

            total_late_out_mins = total_late_mins + total_out_mins
            deductible_mins = max(0, total_late_out_mins - 120)

            work_mins = int(round(work_hrs * 60))
            absent_mins = max(0, work_mins - total_min) if work_mins > 0 else 0
            total_lwp_mins = absent_mins + deductible_mins

            total_pay_hrs_mins = max(0, (total_min + total_ot_mins) - deductible_mins)
            total_pay_hrs_str = f"{total_pay_hrs_mins // 60}:{total_pay_hrs_mins % 60:02d}"

            actual_salary_val = ctc_salary - gratuity - bonus
            hr_rate = actual_salary_val / work_hrs if work_hrs > 0 else 0
            min_rate = hr_rate / 60.0 if work_hrs > 0 else 0

            lwp_val = round(((total_lwp_mins // 60) * hr_rate) + ((total_lwp_mins % 60) * min_rate))
            ot_salary = round((total_ot_mins / 60.0) * hr_rate)

            gross_salary_calc = actual_salary_val + ot_salary
            total_deductions_calc = lwp_val + pt_tax + pf + tds + esic + advance + food

            in_hand_salary = round(gross_salary_calc - total_deductions_calc)
            pay_salary_val = in_hand_salary - ot_salary
            bank_salary_val = in_hand_salary + difference

            st.session_state.sal_calc_result = {
                "name": sal_emp_name, "month": selected_month, "year": int(selected_year),
                "in_hand": in_hand_salary, "ot_sal": ot_salary, "pl": final_pl_balance,
                "slip_data": {
                    "work_hrs_str": f"{int(work_hrs)}:00",
                    "ctc": ctc_salary, "bonus": bonus, "gratuity": gratuity,
                    "actual_salary": actual_salary_val,
                    "present_hrs": f"{int(present_hrs_input)}:{int(present_mins_input):02d}",
                    "pl_used": used_pl, "pl_balance": final_pl_balance,
                    "ot_hrs": ot_hrs_str, "late_hrs": late_hrs_str, "out_hrs": early_hrs_str,
                    "pay_hrs": total_pay_hrs_str,
                    "pt": pt_tax, "pf": pf, "tds": tds, "esic": esic, "advance": advance, "food": food,
                    "lwp_val": lwp_val, "difference": difference,
                    "pay_salary_val": pay_salary_val, "ot_sal": ot_salary,
                    "in_hand_salary": in_hand_salary, "bank_salary_val": bank_salary_val
                }
            }

            new_rec_dict = {
                "Date": get_ist_now().strftime("%d-%m-%Y"), "Name": sal_emp_name, "Month": selected_month, "Year": int(selected_year),
                "CTC": ctc_salary, "Working Hrs": work_hrs, "Present Hrs": f"{int(present_hrs_input)}:{int(present_mins_input):02d}",
                "Late Hrs": late_hrs_str, "Out Hrs": early_hrs_str, "OT Hrs": ot_hrs_str,
                "Final Present Hrs": calc_final_hrs, "Total Pay Hrs": total_pay_hrs_str,
                "Opening PL": opening_pl, "PL Used": used_pl, "PL Balance": final_pl_balance,
                "OT Salary": ot_salary, "Net Salary": bank_salary_val, "In Hand Salary": in_hand_salary,
                "LWP": lwp_val, "Food": food, "Gratuity": gratuity, "PT": pt_tax, "PF": pf, "TDS": tds, "ESIC": esic,
                "Advance": advance, "Bonus": bonus, "Difference": difference
            }
            new_rec = reorder_salary_columns(pd.DataFrame([new_rec_dict]))

            df_existing = load_salary_history(sal_emp_name)
            if not df_existing.empty:
                df_existing = clean_legacy_salary_columns(df_existing)
                df_existing['_yr_chk'] = pd.to_numeric(df_existing['Year'], errors='coerce').fillna(0).astype(int)
                df_existing = df_existing[~((df_existing['Month'].apply(normalize_month_str) == selected_month) & (df_existing['_yr_chk'] == int(selected_year)))].drop(columns=['_yr_chk'])
                df_combined = pd.concat([df_existing, new_rec], ignore_index=True)
                df_combined['Year'] = pd.to_numeric(df_combined['Year'], errors='coerce').fillna(current_yr).astype(int)
                df_combined['Month'] = df_combined['Month'].apply(normalize_month_str)
                df_combined['Month_Num'] = df_combined['Month'].map(MONTH_DICT).fillna(0).astype(int)
                df_combined = df_combined.sort_values(by=['Year', 'Month_Num']).reset_index(drop=True)

                updated_idx = df_combined.index[(df_combined['Month'] == selected_month) & (df_combined['Year'] == int(selected_year))].tolist()[0]
                if updated_idx < len(df_combined) - 1:
                    df_combined = recalculate_future_pl(df_combined, updated_idx)

                df_combined = reorder_salary_columns(df_combined.drop(columns=['Month_Num']))
                save_salary_history(sal_emp_name, df_combined)
            else:
                save_salary_history(sal_emp_name, new_rec)

            st.session_state.sal_form_key += 1
            pf_msg_part = f" | PF: ₹ {int(pf):,}" if pf > 0 else ""
            st.session_state.flash_msg = f"✅ Salary Saved! {sal_emp_name} ({selected_month}'{int(selected_year)}) | PL Bal: {final_pl_balance} | OT: ₹ {int(ot_salary):,} | LWP: ₹ {int(lwp_val):,}{pf_msg_part} | In Hand: ₹ {int(in_hand_salary):,}"
            st.rerun()

        if st.session_state.get('sal_calc_result') and st.session_state.sal_calc_result['name'] == sal_emp_name:
            res_s = st.session_state.sal_calc_result
            _, dl_c1, dl_c2, _ = st.columns([2, 1.2, 1.2, 2])
            with dl_c1:
                if HAS_XLSXWRITER:
                    excel_slip = generate_excel_slip(res_s['slip_data'], res_s['name'], res_s['month'], res_s['year'])
                    st.download_button(
                        label="📄 Download Excel Slip",
                        data=excel_slip,
                        file_name=f"{res_s['name']}_Salary_Slip_{res_s['month']}_{res_s['year']}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=False
                    )
                else:
                    st.warning("⚠️ Add `xlsxwriter` to requirements.txt for Excel Slip.")
            with dl_c2:
                if HAS_FPDF:
                    _, prof_pdf = find_profile_data(all_profiles, res_s['name'])
                    res_m_num = MONTH_DICT.get(normalize_month_str(res_s['month']), 1)
                    res_hols = count_public_holidays_in_month(int(res_s['year']), res_m_num)
                    pdf_slip = generate_pdf_slip(res_s['slip_data'], res_s['name'], res_s['month'], res_s['year'], prof_pdf, paid_holidays_count=res_hols)
                    st.download_button(
                        label="📕 Download PDF Slip",
                        data=pdf_slip,
                        file_name=f"{res_s['name']}_Salary_Slip_{res_s['month']}_{res_s['year']}.pdf",
                        mime="application/pdf",
                        use_container_width=False
                    )
                else:
                    st.warning("⚠️ Add `fpdf` to requirements.txt for PDF Slip.")

        if has_sal_history:
            st.divider()
            st.subheader(f"📂 Salary History: {sal_emp_name}")
            h_df = clean_legacy_salary_columns(df_sal_raw)
            if 'Month' in h_df.columns:
                h_df['Month'] = h_df['Month'].apply(normalize_month_str)
                h_df['Sort_M'] = h_df['Month'].map(MONTH_DICT).fillna(0).astype(int)
                if 'Year' in h_df.columns:
                    h_df['Year'] = pd.to_numeric(h_df['Year'], errors='coerce').fillna(current_yr).astype(int)
                    h_df = h_df.sort_values(['Year', 'Sort_M']).drop(columns=['Sort_M']).reset_index(drop=True)
                else:
                    h_df = h_df.sort_values('Sort_M').drop(columns=['Sort_M']).reset_index(drop=True)
            h_df = reorder_salary_columns(h_df)

            def highlight_sal_cols(col):
                if col.name == 'Net Salary':
                    return ['background-color: #4a1c1c; color: #ff9999; font-weight: bold'] * len(col)
                elif col.name == 'In Hand Salary':
                    return ['background-color: #1c4a22; color: #99ff99; font-weight: bold'] * len(col)
                return [''] * len(col)

            edited_sal_df = st.data_editor(
                h_df.style.apply(highlight_sal_cols, axis=0),
                use_container_width=True,
                num_rows="dynamic",
                key=f"sal_editor_{sal_emp_name.lower().replace(' ', '_')}",
                column_config=sal_table_config
            )

            if not h_df.equals(edited_sal_df):
                save_salary_history(sal_emp_name, edited_sal_df)
                st.toast("✅ Salary Cloud Record updated!")
                st.rerun()

            st.write("")
            with st.container(border=True):
                st.markdown("#### 📥 Download Slip from History")
                hs1, hs2, hs3, hs_blank = st.columns([2, 0.8, 0.8, 4.4], vertical_alignment="bottom")
                with hs1:
                    hist_opts = list(dict.fromkeys([
                        f"{normalize_month_str(r.get('Month', ''))} - {int(r.get('Year', current_yr))}"
                        for _, r in h_df.iterrows()
                    ]))
                    sel_hist_opt = st.selectbox("Select Month & Year:", hist_opts, key=f"sal_hist_sel_{sal_emp_name}")

                if sel_hist_opt:
                    sm, sy = sel_hist_opt.split(" - ")
                    h_row = h_df[(h_df['Month'].apply(normalize_month_str) == sm) & (h_df['Year'] == int(sy))].iloc[-1]

                    actual_sal_h = _safe_float(h_row.get("CTC", 0)) - _safe_float(h_row.get("Bonus", 0)) - _safe_float(h_row.get("Gratuity", 0))
                    net_sal_h = _safe_float(h_row.get("Net Salary", 0))
                    in_hand_h = _safe_float(h_row.get("In Hand Salary", 0))
                    diff_h = _safe_float(h_row.get("Difference", 0))
                    ot_sal_h = _safe_float(h_row.get("OT Salary", 0))

                    if in_hand_h == 0:
                        pay_sal_h = round(net_sal_h - diff_h - ot_sal_h)
                        in_hand_h = pay_sal_h + ot_sal_h
                    else:
                        pay_sal_h = in_hand_h - ot_sal_h

                    hist_slip_data = {
                        "work_hrs_str": f"{int(_safe_float(h_row.get('Working Hrs', 0)))}:00",
                        "ctc": _safe_float(h_row.get("CTC", 0)),
                        "bonus": _safe_float(h_row.get("Bonus", 0)),
                        "gratuity": _safe_float(h_row.get("Gratuity", 0)),
                        "actual_salary": actual_sal_h,
                        "present_hrs": str(h_row.get("Present Hrs", "0:00")).strip(),
                        "pl_used": int(_safe_float(h_row.get("PL Used", 0))),
                        "pl_balance": int(_safe_float(h_row.get("PL Balance", 0))),
                        "ot_hrs": str(h_row.get("OT Hrs", "0:00")).strip(),
                        "late_hrs": str(h_row.get("Late Hrs", "0:00")).strip(),
                        "out_hrs": str(h_row.get("Out Hrs", "0:00")).strip(),
                        "pay_hrs": str(h_row.get("Total Pay Hrs", h_row.get("Final Present Hrs", "0:00"))).strip(),
                        "pt": _safe_float(h_row.get("PT", 0)),
                        "pf": _safe_float(h_row.get("PF", 0.0)),
                        "tds": _safe_float(h_row.get("TDS", 0)),
                        "esic": _safe_float(h_row.get("ESIC", 0)),
                        "advance": _safe_float(h_row.get("Advance", 0)),
                        "food": _safe_float(h_row.get("Food", 0)),
                        "lwp_val": _safe_float(h_row.get("LWP", 0.0)),
                        "difference": diff_h,
                        "pay_salary_val": pay_sal_h,
                        "ot_sal": ot_sal_h,
                        "in_hand_salary": in_hand_h,
                        "bank_salary_val": round(net_sal_h)
                    }

                    with hs2:
                        if HAS_XLSXWRITER:
                            xls_h = generate_excel_slip(hist_slip_data, str(h_row.get("Name", sal_emp_name)), sm, sy)
                            st.download_button(
                                label="📄 Excel Slip",
                                data=xls_h,
                                file_name=f"{sal_emp_name}_Salary_Slip_{sm}_{sy}.xlsx",
                                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                use_container_width=False,
                                key=f"sal_dl_xls_{sal_emp_name}"
                            )
                        else:
                            st.caption("⚠️ Add `xlsxwriter`")
                    with hs3:
                        if HAS_FPDF:
                            hist_m_num = MONTH_DICT.get(normalize_month_str(sm), 1)
                            hist_hols = count_public_holidays_in_month(int(sy), hist_m_num)
                            pdf_h = generate_pdf_slip(hist_slip_data, str(h_row.get("Name", sal_emp_name)), sm, sy, emp_profile_data, paid_holidays_count=hist_hols)
                            st.download_button(
                                label="📕 PDF Slip",
                                data=pdf_h,
                                file_name=f"{sal_emp_name}_Salary_Slip_{sm}_{sy}.pdf",
                                mime="application/pdf",
                                use_container_width=False,
                                key=f"sal_dl_pdf_{sal_emp_name}"
                            )
                        else:
                            st.caption("⚠️ Add `fpdf`")

    # --- ADMIN MONTHLY MASTER SALARY REGISTER (ALL EMPLOYEES EXPORT) ---
    if is_admin_unlocked:
        st.divider()
        with st.expander("📊 Master Salary Register — Export All Employees (Excel)", expanded=False):
            now_exp = get_ist_now()
            em1, em2, em3, _ = st.columns([1.5, 1.5, 2.5, 4.5], vertical_alignment="bottom")
            with em1:
                exp_m = st.selectbox("📅 Month", MONTH_ORDER, index=MONTH_ORDER.index(now_exp.strftime("%b")), key="master_sal_exp_m")
            with em2:
                exp_y = st.number_input("🗓️ Year", min_value=2024, max_value=2030, value=now_exp.year, key="master_sal_exp_y")
            with em3:
                gen_master_btn = st.button("🔄 Prepare Master Excel", type="primary", key="gen_master_sal_btn")

            if gen_master_btn:
                master_rows = []
                all_hist_keys = load_salary_history_keys()
                emp_sources = list(dict.fromkeys(st.session_state.emp_list + all_hist_keys))
                seen_emps = set()

                for emp_n in emp_sources:
                    if not emp_n:
                        continue
                    norm_key = get_emp_key(emp_n).lower()
                    if norm_key in seen_emps:
                        continue
                    df_eh = load_salary_history(emp_n)
                    if not df_eh.empty:
                        df_eh = clean_legacy_salary_columns(df_eh)
                        df_eh['_yr'] = pd.to_numeric(df_eh['Year'], errors='coerce').fillna(0).astype(int)
                        df_eh['_m'] = df_eh['Month'].apply(normalize_month_str)
                        matched = df_eh[(df_eh['_m'] == exp_m) & (df_eh['_yr'] == int(exp_y))]
                        if not matched.empty:
                            row_m = matched.iloc[-1].drop(labels=['_yr', '_m']).to_dict()
                            disp_name = str(row_m.get("Name", emp_n)).strip()
                            _, p_info = find_profile_data(all_profiles, disp_name)
                            row_m["Emp Code"] = p_info.get("emp_code", "")
                            row_m["Department"] = p_info.get("department", "")
                            master_rows.append(row_m)
                            seen_emps.add(norm_key)

                if master_rows:
                    df_m_out = pd.DataFrame(master_rows)
                    for num_c in money_cols + ["TDS"]:
                        if num_c in df_m_out.columns:
                            df_m_out[num_c] = pd.to_numeric(df_m_out[num_c], errors='coerce').fillna(0.0)
                    df_m_out = reorder_salary_columns(df_m_out)
                    base_cols = [c for c in df_m_out.columns if c not in ["Emp Code", "Department"]]
                    if "Name" in base_cols:
                        n_idx = base_cols.index("Name") + 1
                        base_cols = base_cols[:n_idx] + ["Emp Code", "Department"] + base_cols[n_idx:]
                    df_m_out = df_m_out[base_cols].sort_values("Name").reset_index(drop=True)
                    st.session_state["master_sal_excel_bytes"] = generate_all_employees_salary_excel(df_m_out, exp_m, int(exp_y))
                    st.session_state["master_sal_excel_label"] = f"{exp_m}_{int(exp_y)}"
                    st.session_state["master_sal_preview"] = df_m_out
                else:
                    st.session_state.pop("master_sal_excel_bytes", None)
                    st.warning(f"⚠️ No saved salary records found for {exp_m}'{int(exp_y)}.")

            if st.session_state.get("master_sal_excel_bytes"):
                lbl_ms = st.session_state.get("master_sal_excel_label", "")
                st.dataframe(
                    st.session_state["master_sal_preview"],
                    use_container_width=True,
                    hide_index=True,
                    column_config=sal_table_config
                )
                st.download_button(
                    label=f"⬇️ Download Master Salary Register ({lbl_ms}.xlsx)",
                    data=st.session_state["master_sal_excel_bytes"],
                    file_name=f"Master_Salary_Register_{lbl_ms}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key="dl_master_sal_xlsx"
                )

# ==========================================
# TAB 5: PROFILE (EMPLOYEE SELF & EDITABLE ADMIN MASTER)
# ==========================================
elif selected_tab == "👤 Profile":
    all_profiles = load_profiles()
    prof_ver = st.session_state.get("prof_form_ver", 0)

    if is_admin_unlocked:
        st.subheader("📝 Add / Edit Employee Profile")
        merged_names = st.session_state.emp_list
        with st.container(border=True):
            c_pe, _ = st.columns([3, 7])
            with c_pe:
                target_prof_emp = st.selectbox(
                    "Select Employee to Edit Profile:",
                    options=merged_names,
                    index=None,
                    placeholder="Select Employee...",
                    key="prof_tab_admin_sel"
                )

            if target_prof_emp:
                t_key, t_data = find_profile_data(all_profiles, target_prof_emp)
                with st.form(f"prof_tab_admin_form_{target_prof_emp}_{prof_ver}"):
                    col_s1, col_s2, col_s3, col_s4 = st.columns(4)
                    with col_s1:
                        p_code = st.text_input("Emp Code", value=t_data.get("emp_code", ""), placeholder="e.g. EMP001")
                        p_doj = st.text_input("Date of Joining", value=t_data.get("doj", ""), placeholder="DD/MM/YYYY")
                        p_pf = st.text_input("PF No", value=t_data.get("pf_no", ""), placeholder="Enter PF No...")
                    with col_s2:
                        p_salary = st.number_input("Fixed CTC (₹)", value=float(t_data.get("base_salary", 0.0)), step=500.0)
                        p_dob = st.text_input("Date of Birth", value=t_data.get("dob", ""), placeholder="DD/MM/YYYY")
                        p_esi = st.text_input("ESI No", value=t_data.get("esi_no", ""), placeholder="Enter ESI No...")
                    with col_s3:
                        p_dept = st.text_input("Department", value=t_data.get("department", ""), placeholder="Enter department...")
                        p_pan = st.text_input("PAN No", value=t_data.get("pan_no", ""), placeholder="Enter PAN No...")
                        p_bank = st.text_input("Bank Name", value=t_data.get("bank_name", ""), placeholder="Enter bank name...")
                    with col_s4:
                        p_desig = st.text_input("Designation", value=t_data.get("designation", ""), placeholder="Enter designation...")
                        p_uan = st.text_input("UAN", value=t_data.get("uan", ""), placeholder="Enter UAN...")
                        p_ac = st.text_input("Bank A/c No", value=t_data.get("bank_ac", ""), placeholder="Enter A/c No...")

                    if st.form_submit_button("💾 Save Profile to Cloud", type="primary", use_container_width=False):
                        updated_profiles = dict(all_profiles)
                        if t_key != target_prof_emp and t_key in updated_profiles:
                            del updated_profiles[t_key]
                        updated_profiles[target_prof_emp] = {
                            "emp_code": p_code, "base_salary": p_salary, "department": p_dept, "designation": p_desig,
                            "doj": p_doj, "dob": p_dob, "pan_no": p_pan, "pf_no": p_pf,
                            "uan": p_uan, "esi_no": p_esi, "bank_name": p_bank, "bank_ac": p_ac
                        }
                        save_profiles(updated_profiles)
                        st.session_state["prof_form_ver"] = prof_ver + 1
                        st.session_state.flash_msg = f"✅ Cloud Profile for {target_prof_emp} saved successfully!"
                        st.rerun()

        st.divider()
        st.subheader("👥 All Employee Master Profiles (Cloud Data)")
        if all_profiles:
            df_profs = pd.DataFrame.from_dict(all_profiles, orient='index').reset_index()
            df_profs = df_profs.rename(columns={
                'index': 'Employee Name', 'emp_code': 'Emp Code', 'base_salary': 'Fixed CTC',
                'department': 'Department', 'designation': 'Designation', 'doj': 'DOJ',
                'dob': 'DOB', 'pan_no': 'PAN No', 'pf_no': 'PF No', 'uan': 'UAN',
                'esi_no': 'ESI No', 'bank_name': 'Bank Name', 'bank_ac': 'Bank A/c No'
            })
            prof_cols_order = [
                'Employee Name', 'Emp Code', 'Fixed CTC', 'Department', 'Designation',
                'DOJ', 'DOB', 'PAN No', 'PF No', 'UAN', 'ESI No', 'Bank Name', 'Bank A/c No'
            ]
            for c in prof_cols_order:
                if c not in df_profs.columns:
                    df_profs[c] = 0.0 if c == 'Fixed CTC' else ""
            df_profs = df_profs[prof_cols_order]
            df_profs['Fixed CTC'] = pd.to_numeric(df_profs['Fixed CTC'], errors='coerce').fillna(0.0).astype(float)
            for c in prof_cols_order:
                if c != 'Fixed CTC':
                    df_profs[c] = df_profs[c].fillna("").astype(str)
            df_profs = df_profs.sort_values('Employee Name').reset_index(drop=True)

            edited_profs_df = st.data_editor(
                df_profs,
                use_container_width=True,
                hide_index=True,
                num_rows="dynamic",
                disabled=["Employee Name"],
                column_config={
                    "Fixed CTC": st.column_config.NumberColumn("Fixed CTC (₹)", format="₹ %,.0f", min_value=0.0, step=500.0)
                },
                key=f"prof_master_editor_{prof_ver}"
            )

            p_btn1, p_btn2, _ = st.columns([2, 2.2, 5.8])
            with p_btn1:
                if st.button("💾 Save Table Changes", type="primary", key="prof_master_save_btn"):
                    def _clean_p(val):
                        return "" if pd.isna(val) else str(val).strip()

                    updated_master_profs = {}
                    for _, r in edited_profs_df.iterrows():
                        ename = _clean_p(r.get("Employee Name", ""))
                        if not ename or ename.lower() == "nan":
                            continue
                        ctc_val = r.get("Fixed CTC", 0.0)
                        updated_master_profs[ename] = {
                            "emp_code": _clean_p(r.get("Emp Code", "")),
                            "base_salary": float(ctc_val) if pd.notna(ctc_val) else 0.0,
                            "department": _clean_p(r.get("Department", "")),
                            "designation": _clean_p(r.get("Designation", "")),
                            "doj": _clean_p(r.get("DOJ", "")),
                            "dob": _clean_p(r.get("DOB", "")),
                            "pan_no": _clean_p(r.get("PAN No", "")),
                            "pf_no": _clean_p(r.get("PF No", "")),
                            "uan": _clean_p(r.get("UAN", "")),
                            "esi_no": _clean_p(r.get("ESI No", "")),
                            "bank_name": _clean_p(r.get("Bank Name", "")),
                            "bank_ac": _clean_p(r.get("Bank A/c No", ""))
                        }
                    save_profiles(updated_master_profs)
                    st.session_state["prof_form_ver"] = prof_ver + 1
                    st.session_state.flash_msg = "✅ All Employee Master Profiles updated in Cloud!"
                    st.rerun()
            with p_btn2:
                csv_profs = edited_profs_df.to_csv(index=False).encode('utf-8')
                st.download_button(
                    label="📥 Download Profile Data (CSV)",
                    data=csv_profs,
                    file_name="employee_master_data.csv",
                    mime="text/csv",
                    key="prof_tab_csv_dl"
                )
        else:
            st.info("⚠️ No employee profiles found in Cloud Database.")
    else:
        prof_emp_name = st.session_state.current_user
        matched_prof_key, emp_profile_data = find_profile_data(all_profiles, prof_emp_name)
        st.subheader(f"👤 Profile Details — {prof_emp_name}")

        with st.form(f"prof_tab_emp_form_{prof_emp_name}_{prof_ver}"):
            p1, p2, p3, p4 = st.columns(4)
            with p1:
                p_code = st.text_input("Emp Code", value=emp_profile_data.get("emp_code", ""), placeholder="e.g. EMP001")
                p_doj = st.text_input("Date of Joining", value=emp_profile_data.get("doj", ""), placeholder="DD/MM/YYYY")
                p_pf = st.text_input("PF No", value=emp_profile_data.get("pf_no", ""), placeholder="Enter PF No...")
            with p2:
                p_salary = st.number_input("Fixed CTC (₹)", value=float(emp_profile_data.get("base_salary", 0.0)), step=500.0)
                p_dob = st.text_input("Date of Birth", value=emp_profile_data.get("dob", ""), placeholder="DD/MM/YYYY")
                p_esi = st.text_input("ESI No", value=emp_profile_data.get("esi_no", ""), placeholder="Enter ESI No...")
            with p3:
                p_dept = st.text_input("Department", value=emp_profile_data.get("department", ""), placeholder="Enter department...")
                p_pan = st.text_input("PAN No", value=emp_profile_data.get("pan_no", ""), placeholder="Enter PAN No...")
                p_bank = st.text_input("Bank Name", value=emp_profile_data.get("bank_name", ""), placeholder="Enter bank name...")
            with p4:
                p_desig = st.text_input("Designation", value=emp_profile_data.get("designation", ""), placeholder="Enter designation...")
                p_uan = st.text_input("UAN", value=emp_profile_data.get("uan", ""), placeholder="Enter UAN...")
                p_ac = st.text_input("Bank A/c No", value=emp_profile_data.get("bank_ac", ""), placeholder="Enter A/c No...")

            if st.form_submit_button("💾 Save Profile Details", type="primary", use_container_width=False):
                updated_profiles = dict(all_profiles)
                if matched_prof_key != prof_emp_name and matched_prof_key in updated_profiles:
                    del updated_profiles[matched_prof_key]
                updated_profiles[prof_emp_name] = {
                    "emp_code": p_code, "base_salary": p_salary, "department": p_dept, "designation": p_desig,
                    "doj": p_doj, "dob": p_dob, "pan_no": p_pan, "pf_no": p_pf,
                    "uan": p_uan, "esi_no": p_esi, "bank_name": p_bank, "bank_ac": p_ac
                }
                save_profiles(updated_profiles)
                st.session_state["prof_form_ver"] = prof_ver + 1
                st.session_state.flash_msg = f"✅ Profile updated for {prof_emp_name}!"
                st.rerun()

# ==========================================
# TAB 6: MANAGE EMPLOYEES (ADMIN ONLY)
# ==========================================
elif selected_tab == "⚙️ Manage Employees" and is_admin_unlocked:
    st.subheader("⚙️ Master Employee Control (Passwords & Details)")
    st.info("💡 Edit employee names, passwords, or details directly in the table below and click 'Save Master Data' at the bottom.")

    with st.form("add_new_emp_form"):
        col_e1, col_e2, col_e3, col_e_blank = st.columns([2.5, 1.5, 1.5, 2.5], vertical_alignment="bottom")
        with col_e1:
            new_emp_name = st.text_input("Enter New Employee Name", placeholder="e.g. Rahul Patel")
        with col_e2:
            new_emp_pwd = st.text_input("Initial Password", value=DEFAULT_EMP_PWD, placeholder="Default password...")
        with col_e3:
            add_emp_btn = st.form_submit_button("➕ Add Employee", type="primary")

    if add_emp_btn:
        clean_name = new_emp_name.strip().title()
        if not clean_name:
            st.error("⚠️ Please enter a valid name!")
        elif clean_name == "Administrator":
            st.error("⚠️ You cannot add 'Administrator' as an employee.")
        else:
            curr_dict = st.session_state.emp_dict.copy()
            if clean_name not in curr_dict:
                curr_dict[clean_name] = {
                    "password": new_emp_pwd.strip() or DEFAULT_EMP_PWD,
                    "details": "",
                    "must_change_pwd": True
                }
                save_employee_dict(curr_dict)
                st.session_state.flash_msg = f"✅ Employee '{clean_name}' successfully added!"
                st.rerun()
            else:
                st.error("⚠️ Employee already exists!")

    st.divider()

    emp_records = []
    for name, data in st.session_state.emp_dict.items():
        if name != "Administrator":
            emp_records.append({
                "Employee Name": name,
                "Password": data.get("password", DEFAULT_EMP_PWD),
                "Details/Phone": data.get("details", "")
            })

    if emp_records:
        emp_df = pd.DataFrame(emp_records)
    else:
        emp_df = pd.DataFrame(columns=["Employee Name", "Password", "Details/Phone"])

    edited_emp_df = st.data_editor(
        emp_df,
        num_rows="dynamic",
        use_container_width=True,
        column_config={
            "Employee Name": st.column_config.TextColumn("Employee Name", required=True),
            "Password": st.column_config.TextColumn("Password (Required)", required=True),
            "Details/Phone": st.column_config.TextColumn("Details/Phone")
        }
    )

    if st.button("💾 Save Master Data", type="primary"):
        new_emp_dict = {"Administrator": st.session_state.emp_dict.get("Administrator", {"password": "1234", "details": "Master Admin"})}
        for _, r in edited_emp_df.iterrows():
            raw_name = r.get("Employee Name", "")
            if pd.isna(raw_name):
                continue
            ename = str(raw_name).strip().title()
            if ename and ename != "Administrator":
                raw_pwd = r.get("Password", DEFAULT_EMP_PWD)
                raw_det = r.get("Details/Phone", "")
                clean_pwd = DEFAULT_EMP_PWD if pd.isna(raw_pwd) or not str(raw_pwd).strip() else str(raw_pwd).strip()
                old_info = st.session_state.emp_dict.get(ename, {})
                old_pwd_val = str(old_info.get("password", "")).strip()
                force_flag = True if (clean_pwd == DEFAULT_EMP_PWD or (old_pwd_val and clean_pwd != old_pwd_val)) else bool(old_info.get("must_change_pwd", False))
                new_emp_dict[ename] = {
                    "password": clean_pwd,
                    "details": "" if pd.isna(raw_det) else str(raw_det).strip(),
                    "must_change_pwd": force_flag
                }
        save_employee_dict(new_emp_dict)
        st.session_state.flash_msg = "✅ All passwords and details saved successfully!"
        st.rerun()

    st.divider()

    # Emergency Data Fixer (Cached on render, live fetch only on submit)
    st.subheader("🛠️ Emergency Data Fixer (Sync Attendance, Profile & Salary History)")
    st.error("⚠️ If you renamed an employee (e.g., 'KP' to 'Krutin Patel'), select the old and new names below to transfer all Attendance, Profile, and Salary History in one click.")

    cached_profs_fix = load_profiles()
    cached_hist_keys = load_salary_history_keys()

    old_name_candidates = sorted(list(set(
        [str(k).strip() for k in cached_hist_keys if k] +
        [str(k).strip() for k in cached_profs_fix.keys() if k] +
        [str(k).strip() for k in st.session_state.emp_list if k]
    )))

    if cached_hist_keys:
        st.caption(f"📌 Saved names currently in Firebase Salary History: **{', '.join(sorted(cached_hist_keys))}**")

    with st.form("fix_data_form"):
        f_col1, f_col2, f_col3 = st.columns([2, 2, 2], vertical_alignment="bottom")
        with f_col1:
            old_sel_fix = st.selectbox(
                "Old Name (Select from Dropdown)",
                options=old_name_candidates,
                index=None,
                placeholder="Select Old Name..."
            )
            old_manual_fix = st.text_input("Or Type Old Name Manually", placeholder="e.g. KP")
        with f_col2:
            new_sel_fix = st.selectbox(
                "New Name (Employee List)",
                options=st.session_state.emp_list,
                index=None,
                placeholder="Select New Name..."
            )
            new_manual_fix = st.text_input("Or Type New Name Manually", placeholder="e.g. Krutin Patel")
        with f_col3:
            fix_submit = st.form_submit_button("🚀 Fix All Data & Transfer History", type="primary", use_container_width=True)

    if fix_submit:
        old_clean = old_manual_fix.strip() if old_manual_fix.strip() else (old_sel_fix.strip() if old_sel_fix else "")
        clean_new = new_manual_fix.strip().title() if new_manual_fix.strip() else (new_sel_fix.strip() if new_sel_fix else "")

        if not old_clean or not clean_new:
            st.error("⚠️ Both Old Name and New Name are required!")
        elif old_clean == clean_new:
            st.warning("⚠️ Old Name and New Name cannot be the same.")
        else:
            def _raw_to_df_fix(raw):
                if isinstance(raw, dict):
                    return pd.DataFrame([v for v in raw.values() if isinstance(v, dict)])
                elif isinstance(raw, list):
                    return pd.DataFrame([v for v in raw if isinstance(v, dict)])
                return pd.DataFrame()

            fresh_profs_fix = {}
            try:
                r_pf = http.get(f"{FIREBASE_URL}/profiles.json", timeout=10)
                if r_pf.status_code == 200 and isinstance(r_pf.json(), dict):
                    fresh_profs_fix = r_pf.json()
            except Exception:
                fresh_profs_fix = dict(cached_profs_fix)

            fresh_hist_keys = []
            try:
                r_hk = http.get(f"{FIREBASE_URL}/salary_history.json?shallow=true", timeout=10)
                if r_hk.status_code == 200 and isinstance(r_hk.json(), dict):
                    fresh_hist_keys = list(r_hk.json().keys())
            except Exception:
                fresh_hist_keys = list(cached_hist_keys)

            success_count = 0
            prof_transferred = False
            sal_records_moved = 0
            sheets_to_check = get_all_sheet_names()

            # Step 1: Fix historical Attendance sheets
            for sheet in sheets_to_check:
                url_sheet = f"{FIREBASE_URL}/{requests.utils.quote(str(sheet))}.json"
                try:
                    res_sheet = http.get(url_sheet, timeout=10)
                    if res_sheet.status_code == 200 and res_sheet.json():
                        sheet_data = res_sheet.json()
                        updated = False

                        if isinstance(sheet_data, dict):
                            for k, v in sheet_data.items():
                                if v and str(v.get("Employee Name", "")).strip().lower() == old_clean.lower():
                                    sheet_data[k]["Employee Name"] = clean_new
                                    updated = True
                            if updated:
                                http.put(url_sheet, json=sheet_data, timeout=10)
                                success_count += 1

                        elif isinstance(sheet_data, list):
                            for i in range(len(sheet_data)):
                                if sheet_data[i] and str(sheet_data[i].get("Employee Name", "")).strip().lower() == old_clean.lower():
                                    sheet_data[i]["Employee Name"] = clean_new
                                    updated = True
                            if updated:
                                http.put(url_sheet, json=sheet_data, timeout=10)
                                success_count += 1
                except Exception:
                    pass

            # Step 2: Migrate password & employee_dict
            curr_dict = st.session_state.emp_dict.copy()
            matched_old_keys = [k for k in curr_dict.keys() if k.strip().lower() == old_clean.lower() and k != "Administrator"]
            for old_key in matched_old_keys:
                old_details = curr_dict[old_key]
                if clean_new not in curr_dict:
                    curr_dict[clean_new] = old_details
                if old_key != clean_new:
                    del curr_dict[old_key]
            if matched_old_keys:
                save_employee_dict(curr_dict)

            # Step 3: Migrate HRIS Profile (/profiles.json) with smart merge
            matched_prof_keys = [k for k in list(fresh_profs_fix.keys()) if str(k).strip().lower() == old_clean.lower()]
            if matched_prof_keys:
                updated_profs = dict(fresh_profs_fix)
                for pk in matched_prof_keys:
                    old_p = updated_profs.get(pk, {})
                    if clean_new in updated_profs and isinstance(updated_profs[clean_new], dict):
                        merged_p = dict(old_p)
                        for fld, val in updated_profs[clean_new].items():
                            if val not in ("", None, 0, 0.0, "-"):
                                merged_p[fld] = val
                        updated_profs[clean_new] = merged_p
                    else:
                        updated_profs[clean_new] = old_p
                    if pk != clean_new:
                        del updated_profs[pk]
                    prof_transferred = True
                save_profiles(updated_profs)

            # Step 4: Migrate HRIS Salary History (/salary_history)
            old_h_key_lower = get_emp_key(old_clean).lower()
            new_h_key = get_emp_key(clean_new)
            matched_hist_keys = [hk for hk in fresh_hist_keys if str(hk).strip().lower() == old_h_key_lower]

            for hk in matched_hist_keys:
                try:
                    res_old_h = http.get(f"{FIREBASE_URL}/salary_history/{requests.utils.quote(str(hk))}.json", timeout=10)
                    if res_old_h.status_code == 200 and res_old_h.json():
                        df_old_h = _raw_to_df_fix(res_old_h.json())
                        if not df_old_h.empty:
                            df_old_h["Name"] = clean_new
                            df_merged = df_old_h
                            if hk != new_h_key:
                                res_new_h = http.get(f"{FIREBASE_URL}/salary_history/{requests.utils.quote(new_h_key)}.json", timeout=10)
                                if res_new_h.status_code == 200 and res_new_h.json():
                                    df_ex_new = _raw_to_df_fix(res_new_h.json())
                                    if not df_ex_new.empty:
                                        df_merged = pd.concat([df_old_h, df_ex_new], ignore_index=True)

                            df_merged = clean_legacy_salary_columns(df_merged)
                            if "Month" in df_merged.columns and "Year" in df_merged.columns:
                                df_merged["Month"] = df_merged["Month"].apply(normalize_month_str)
                                df_merged["Year"] = pd.to_numeric(df_merged["Year"], errors="coerce").fillna(get_ist_now().year).astype(int)
                                df_merged = df_merged.drop_duplicates(subset=["Month", "Year"], keep="last")
                                df_merged["_m_sort"] = df_merged["Month"].map(MONTH_DICT).fillna(0)
                                df_merged = df_merged.sort_values(["Year", "_m_sort"]).drop(columns=["_m_sort"]).reset_index(drop=True)

                            save_salary_history(clean_new, df_merged)
                            sal_records_moved = len(df_merged)
                            if hk != new_h_key:
                                http.delete(f"{FIREBASE_URL}/salary_history/{requests.utils.quote(str(hk))}.json", timeout=10)
                except Exception as e:
                    st.error(f"Salary History error for '{hk}': {e}")

            st.session_state.cached_data.clear()
            st.cache_data.clear()
            st.session_state.form_reset_counter += 1
            st.session_state.sal_form_key += 1
            st.session_state.flash_msg = f"✅ Done! '{old_clean}' → '{clean_new}' | Attendance: {success_count} months | Profile: {'Synced' if prof_transferred else 'Not Found'} | Salary History: {sal_records_moved} records transferred!"
            st.rerun()

# ==========================================
# TAB 7: CHANGE PASSWORD (FOR EVERYONE)
# ==========================================
elif selected_tab == "🔑 Change Password":
    st.subheader(f"🔑 Update Password for: **{st.session_state.current_user}**")
    st.markdown("Update your password below. Please do not share your new password with anyone.")

    with st.form("change_pwd_form"):
        cp1, cp2, cp3 = st.columns([1.5, 1.5, 3], vertical_alignment="bottom")
        with cp1:
            old_pwd = st.text_input("Current Password", type="password", placeholder="Enter current password...")
        with cp2:
            new_pwd = st.text_input("New Password", type="password", placeholder="Enter new password (min 4 chars)...")
        with cp3:
            btn_update_pwd = st.form_submit_button("Update Password", type="primary")

        if btn_update_pwd:
            curr_dict = st.session_state.emp_dict.copy()
            actual_pwd = curr_dict.get(st.session_state.current_user, {}).get("password", DEFAULT_EMP_PWD)

            if old_pwd != actual_pwd:
                st.error("❌ Incorrect Current Password!")
            elif len(new_pwd.strip()) < 4:
                st.error("❌ New password must be at least 4 characters long!")
            elif new_pwd.strip() == DEFAULT_EMP_PWD:
                st.error(f"❌ Default password ('{DEFAULT_EMP_PWD}') cannot be used!")
            elif old_pwd == new_pwd.strip():
                st.warning("⚠️ New password cannot be the same as the current password.")
            else:
                new_pwd_clean = new_pwd.strip()
                curr_dict[st.session_state.current_user]["password"] = new_pwd_clean
                curr_dict[st.session_state.current_user]["must_change_pwd"] = False
                save_employee_dict(curr_dict)
                update_cloud_session_pwd(st.session_state.get("session_token"), new_pwd_clean)
                st.success("✅ Your new password has been successfully updated!")
