import base64
import json
import urllib.parse
import zlib
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="CxPulse | SAI & CPG Field Tracker",
    page_icon="⚡",
    layout="wide",
)

# --- 1. Payload Decoder ---
def decode_payload(encoded_str: str) -> list[dict]:
    """Decodes URL-safe Base64 (and optional zlib) JSON payload from CxPulse bookmarklet."""
    try:
        padded = encoded_str + "=" * ((4 - len(encoded_str) % 4) % 4)
        raw_bytes = base64.urlsafe_b64decode(padded)
        try:
            json_str = zlib.decompress(raw_bytes).decode("utf-8")
        except zlib.error:
            json_str = raw_bytes.decode("utf-8")
        return json.loads(json_str)
    except Exception as e:
        st.error(f"Failed to decode incoming CxPulse payload: {e}")
        return []


# --- 2. Session State Initialization ---
if "checklist_data" not in st.session_state:
    st.session_state.checklist_data = []
if "project_name" not in st.session_state:
    st.session_state.project_name = "QTS Data Center"

query_params = st.query_params
if "payload" in query_params:
    decoded = decode_payload(query_params["payload"])
    if decoded:
        st.session_state.checklist_data = decoded
        if "project" in query_params:
            st.session_state.project_name = urllib.parse.unquote(query_params["project"])
        st.query_params.clear()


# --- 3. Header & Manual Fallback Input ---
st.title("⚡ CxPulse")
st.caption(f"**{st.session_state.project_name}** — Active SAI & CPG Checklists (L1 / L2 / L3)")

with st.expander("📋 Manual JSON Paste / CSV Upload (Fallback for Large Exports)", expanded=not bool(st.session_state.checklist_data)):
    tab_paste, tab_csv = st.tabs(["Paste Bookmarklet JSON", "Upload CxAlloy CSV Export"])

    with tab_paste:
        raw_json = st.text_area(
            "Paste JSON copied by the CxPulse Sync bookmarklet:",
            height=120,
            placeholder='[{"name": "SLC1-DC1-COD-B13 - L2V...", "level": "L2", ...}]'
        )
        if st.button("Load Pasted Data", type="primary"):
            try:
                st.session_state.checklist_data = json.loads(raw_json)
                st.rerun()
            except Exception as e:
                st.error(f"Invalid JSON format: {e}")

    with tab_csv:
        uploaded_csv = st.file_uploader("Upload exported CxAlloy Checklists CSV", type=["csv"])
        if uploaded_csv is not None:
            csv_df = pd.read_csv(uploaded_csv)
            normalized = []
            for _, row in csv_df.iterrows():
                c_id = str(row.get("ID", row.get("Checklist ID", "")))
                proj_id = str(row.get("Project ID", ""))
                url = f"https://tq.cxalloy.com/project/{proj_id}/checklists/{c_id}" if proj_id and c_id else ""
                normalized.append({
                    "name": str(row.get("Name", row.get("Checklist", ""))),
                    "level": str(row.get("Type", row.get("Checklist Type", ""))),
                    "status": str(row.get("Status", "")),
                    "company": str(row.get("Assigned To", row.get("Company", row.get("Discipline", "")))),
                    "area": str(row.get("Area Served", row.get("Location", ""))),
                    "url": url,
                })
            st.session_state.checklist_data = normalized
            st.rerun()


# --- 4. Filtering & Dashboard Rendering ---
if st.session_state.checklist_data:
    df = pd.DataFrame(st.session_state.checklist_data)

    for col in ["name", "level", "status", "company", "area", "url"]:
        if col not in df.columns:
            df[col] = ""

    company_mask = (
        df["company"].str.contains(r"\b(?:SAI|CPG)\b", case=False, na=False)
        | df["name"].str.contains(r"\b(?:SAI|CPG)\b", case=False, na=False)
    )
    level_mask = df["level"].str.contains(r"(?:Level\s*[123]|\bL[123]\b)", case=False, na=False)
    status_mask = df["status"].str.contains(r"(?:Not\s*Started|In\s*Progress)", case=False, na=False)

    filtered_df = df[company_mask & level_mask & status_mask].copy()

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        selected_company = st.multiselect("Company / Team", ["SAI", "CPG"], default=["SAI", "CPG"])
    with col2:
        selected_levels = st.multiselect("Checklist Level", ["L1", "L2", "L3"], default=["L1", "L2", "L3"])
    with col3:
        selected_status = st.multiselect("Status", ["Not Started", "In Progress"], default=["Not Started", "In Progress"])
    with col4:
        area_search = st.text_input("Filter Area Served (e.g., DATA HALL 1)", "")

    if selected_company:
        pattern = "|".join(selected_company)
        filtered_df = filtered_df[
            filtered_df["company"].str.contains(pattern, case=False, na=False)
            | filtered_df["name"].str.contains(pattern, case=False, na=False)
        ]
    if selected_levels:
        lvl_map = {"L1": "1", "L2": "2", "L3": "3"}
        nums = "".join(lvl_map[l] for l in selected_levels)
        filtered_df = filtered_df[filtered_df["level"].str.contains(f"[{nums}]", na=False)]
    if selected_status:
        st_pattern = "|".join(selected_status)
        filtered_df = filtered_df[filtered_df["status"].str.contains(st_pattern, case=False, na=False)]
    if area_search:
        filtered_df = filtered_df[filtered_df["area"].str.contains(area_search, case=False, na=False)]

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Active (SAI/CPG)", len(filtered_df))
    m2.metric("In Progress", len(filtered_df[filtered_df["status"].str.contains("Progress", case=False, na=False)]))
    m3.metric("Not Started", len(filtered_df[filtered_df["status"].str.contains("Not Started", case=False, na=False)]))
    m4.metric("L2 / L3 Count", len(filtered_df[filtered_df["level"].str.contains("[23]", na=False)]))

    st.divider()

    st.dataframe(
        filtered_df[["area", "name", "level", "status", "company", "url"]],
        use_container_width=True,
        hide_index=True,
        column_config={
            "area": st.column_config.TextColumn("Area Served", width="medium"),
            "name": st.column_config.TextColumn("Checklist / Asset Tag", width="large"),
            "level": st.column_config.TextColumn("Level", width="small"),
            "status": st.column_config.TextColumn("Status", width="small"),
            "company": st.column_config.TextColumn("Team", width="small"),
            "url": st.column_config.LinkColumn(
                "CxAlloy Link",
                display_text="Open Asset ↗",
                width="small",
            ),
        },
    )
else:
    st.info("Open CxAlloy in your Android Work Browser, navigate to your project's Checklists page, and tap your **CxPulse Sync** bookmarklet.")