import streamlit as st
import pandas as pd

def _close_session_detail_dialog():
    st.session_state.active_dialog = None
    st.session_state.selected_attendance_session = None

@st.dialog("Full Attendance Report",on_dismiss=_close_session_detail_dialog)
def session_detail_dialog(session_meta: dict, students_df: pd.DataFrame):

    st.subheader(f"{session_meta['Subject']} ({session_meta['Subject Code']})")
    st.caption(f"Timestamp: {session_meta['Time']}")

    present_count = int((students_df["Status"] == "✅Present").sum())
    total_count = len(students_df)

    st.markdown(f"**Summary:** {present_count} / {total_count} Present")

    st.dataframe(
        students_df[["Student","Status"]],
        hide_index= True,
        use_container_width=True
    )

    if st.button("Close",width="stretch"):
        _close_session_detail_dialog()
        st.rerun()