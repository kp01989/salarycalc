import io
import re
import urllib.parse
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="WhatsApp Click-to-Chat & Number Verifier",
    page_icon="💬",
    layout="wide",
)

# Dark-mode friendly subdued styling
st.markdown(
    """
    <style>
    .stApp {
        background-color: #0e1117;
        color: #e6edf3;
    }
    .status-sent {
        color: #58a6ff;
        font-weight: 600;
    }
    .status-invalid {
        color: #f85149;
        font-weight: 600;
    }
    .status-pending {
        color: #8b949e;
        font-weight: 600;
    }
    div[data-testid="stMetricValue"] {
        font-size: 1.6rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def clean_phone_number(raw_val, india_only=True):
    """Cleans phone numbers and validates format."""
    if pd.isna(raw_val):
        return None, "Empty cell"

    s = str(raw_val).strip()
    if s.endswith(".0"):
        s = s[:-2]

    digits = re.sub(r"\D", "", s)
    if not digits:
        return None, "No digits found"

    if india_only:
        if len(digits) == 11 and digits.startswith("0"):
            digits = digits[1:]
        elif len(digits) == 12 and digits.startswith("91"):
            digits = digits[2:]

        if len(digits) == 10 and digits[0] in {"6", "7", "8", "9"}:
            return f"91{digits}", "Valid Format"
        return None, f"Invalid Indian mobile ({len(digits)} digits)"
    else:
        if 10 <= len(digits) <= 15:
            return digits, "Valid Format"
        return None, f"Invalid length ({len(digits)} digits)"


def format_message(template, row_dict):
    """Replaces {ColumnName} placeholders safely."""
    msg = template
    for key, val in row_dict.items():
        placeholder = "{" + str(key) + "}"
        if placeholder in msg:
            clean_val = "" if pd.isna(val) else str(val).strip()
            msg = msg.replace(placeholder, clean_val)
    return msg


def build_whatsapp_url(phone, message):
    encoded_msg = urllib.parse.quote(message)
    return f"https://wa.me/{phone}?text={encoded_msg}"


def export_excel(valid_df, invalid_df):
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        valid_df.to_excel(writer, index=False, sheet_name="Verified_Contacts")
        invalid_df.to_excel(writer, index=False, sheet_name="Invalid_Format")
    return output.getvalue()


st.title("WhatsApp Click-to-Chat & Number Verifier")
st.caption("Clean Excel contacts, verify active numbers via WhatsApp Web, and export verified lists.")

# Step 1: File Upload & Settings
col_up, col_opt = st.columns([3, 1])
with col_up:
    uploaded_file = st.file_uploader(
        "Upload Contact Excel or CSV File",
        type=["xlsx", "xls", "csv"],
    )
with col_opt:
    india_only = st.checkbox("Indian Numbers Only (+91)", value=True)
    remove_dups = st.checkbox("Remove Duplicate Numbers", value=True)

if uploaded_file is not None:
    file_key = f"{uploaded_file.name}_{uploaded_file.size}_{india_only}_{remove_dups}"

    if st.session_state.get("loaded_file_key") != file_key:
        if uploaded_file.name.endswith(".csv"):
            raw_df = pd.read_csv(uploaded_file)
        else:
            raw_df = pd.read_excel(uploaded_file)

        st.session_state["raw_df"] = raw_df
        st.session_state["loaded_file_key"] = file_key
        st.session_state["statuses"] = {}

    raw_df = st.session_state["raw_df"]

    if raw_df.empty:
        st.warning("The uploaded file has no rows.")
        st.stop()

    # Column selection & Message template
    c1, c2 = st.columns([1, 2])
    with c1:
        default_phone_idx = 0
        for idx, col in enumerate(raw_df.columns):
            if any(k in str(col).lower() for k in ["phone", "mobile", "contact", "whatsapp", "number"]):
                default_phone_idx = idx
                break

        phone_col = st.selectbox("Select Phone Number Column", raw_df.columns, index=default_phone_idx)
        st.info(f"Available placeholders: {', '.join(['{' + str(c) + '}' for c in raw_df.columns])}")

    with c2:
        sample_col = raw_df.columns[0]
        default_msg = f"Hello {{{sample_col}}}, greetings from our team! Please let us know if you need any assistance."
        msg_template = st.text_area("Message Template", value=default_msg, height=110)

    # Process & Validate Numbers
    valid_records = []
    invalid_records = []
    seen_phones = set()

    for idx, row in raw_df.iterrows():
        cleaned_phone, reason = clean_phone_number(row[phone_col], india_only=india_only)
        row_dict = row.to_dict()

        if cleaned_phone is None:
            row_dict["Validation_Note"] = reason
            invalid_records.append(row_dict)
            continue

        if remove_dups and cleaned_phone in seen_phones:
            row_dict["Validation_Note"] = "Duplicate number"
            invalid_records.append(row_dict)
            continue

        seen_phones.add(cleaned_phone)
        row_dict["Clean_Phone"] = cleaned_phone
        row_dict["_row_id"] = f"{cleaned_phone}_{idx}"
        valid_records.append(row_dict)

    valid_df = pd.DataFrame(valid_records)
    invalid_df = pd.DataFrame(invalid_records)

    # Summary Metrics
    st.divider()
    total_valid = len(valid_df)
    sent_count = sum(1 for v in st.session_state["statuses"].values() if v == "Sent")
    not_on_wa_count = sum(1 for v in st.session_state["statuses"].values() if v == "Not on WhatsApp")
    pending_count = total_valid - sent_count - not_on_wa_count

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Total Rows", len(raw_df))
    m2.metric("Valid Format", total_valid)
    m3.metric("Sent / Verified", sent_count)
    m4.metric("Not on WhatsApp", not_on_wa_count)
    m5.metric("Invalid / Duplicate", len(invalid_df))

    st.divider()

    # Filter & Pagination Controls
    f1, f2, f3 = st.columns([2, 1, 1])
    with f1:
        status_filter = st.radio(
            "Filter Contacts",
            ["All", "Pending", "Sent", "Not on WhatsApp"],
            horizontal=True,
        )
    with f2:
        page_size = st.selectbox("Rows per page", [20, 50, 100], index=0)

    # Build display rows
    display_rows = []
    for _, r in valid_df.iterrows():
        rid = r["_row_id"]
        curr_status = st.session_state["statuses"].get(rid, "Pending")
        if status_filter == "All" or curr_status == status_filter:
            display_rows.append((r, curr_status))

    total_pages = max(1, (len(display_rows) + page_size - 1) // page_size)
    with f3:
        page_num = st.number_input("Page", min_value=1, max_value=total_pages, value=1)

    start_idx = (page_num - 1) * page_size
    end_idx = start_idx + page_size
    page_items = display_rows[start_idx:end_idx]

    # Table Header
    h1, h2, h3, h4, h5 = st.columns([1.4, 2.8, 1.1, 1.3, 1.6])
    h1.markdown("**Phone**")
    h2.markdown("**Message Preview**")
    h3.markdown("**Status**")
    h4.markdown("**WhatsApp Web**")
    h5.markdown("**Mark Verification**")

    for r, curr_status in page_items:
        rid = r["_row_id"]
        phone = r["Clean_Phone"]
        final_msg = format_message(msg_template, r)
        wa_url = build_whatsapp_url(phone, final_msg)

        c_phone, c_msg, c_stat, c_link, c_act = st.columns([1.4, 2.8, 1.1, 1.3, 1.6])
        c_phone.write(f"`+{phone}`")
        c_msg.write(final_msg[:90] + ("..." if len(final_msg) > 90 else ""))

        if curr_status == "Sent":
            c_stat.markdown('<span class="status-sent">Sent</span>', unsafe_allow_html=True)
        elif curr_status == "Not on WhatsApp":
            c_stat.markdown('<span class="status-invalid">Not on WA</span>', unsafe_allow_html=True)
        else:
            c_stat.markdown('<span class="status-pending">Pending</span>', unsafe_allow_html=True)

        c_link.link_button("Open WhatsApp", wa_url, use_container_width=True)

        b_sent, b_inv = c_act.columns(2)
        if b_sent.button("Sent", key=f"sent_{rid}", use_container_width=True):
            st.session_state["statuses"][rid] = "Sent"
            st.rerun()
        if b_inv.button("Invalid", key=f"inv_{rid}", use_container_width=True):
            st.session_state["statuses"][rid] = "Not on WhatsApp"
            st.rerun()

    # Export Verified Results
    st.divider()
    export_valid = valid_df.drop(columns=["_row_id"]).copy()
    export_valid["WhatsApp_Status"] = valid_df["_row_id"].map(
        lambda x: st.session_state["statuses"].get(x, "Pending")
    )

    excel_bytes = export_excel(export_valid, invalid_df)
    st.download_button(
        label="Download Verified & Cleaned Excel Report",
        data=excel_bytes,
        file_name="whatsapp_verified_contacts.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        type="primary",
    )
