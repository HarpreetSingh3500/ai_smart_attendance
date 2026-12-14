import streamlit as st
import numpy as np
import pandas as pd
from src.pipelines.face_pipeline import predict_attendance
from src.database.config import supabase
from src.database.db import create_attendance
from datetime import datetime

def show_attendance_result(df,logs):
    st.write("Please review attendance before confirming.")
    st.dataframe(df,hide_index=True,width="stretch")
    
    c1,c2 = st.columns(2)
    
    with c1:
        if st.button("Discard",width="stretch"):
            st.session_state.attendance_results = None
            st.session_state.run_face_analysis = False
            st.session_state.voice_attendance_results = None
            st.session_state.active_dialog = None
            st.rerun()
    
    with c2:
        if st.button("Confirm & Save",type="primary",width="stretch"):
            try:
                create_attendance(logs)
                st.toast("Attendance taken Successfully👍")
                st.session_state.attendance_images = []
                st.session_state.attendance_results = None
                st.session_state.voice_attendance_results = None
                st.session_state.active_dialog = None
                st.session_state.run_face_analysis = False
                st.rerun()
            except Exception as e:
                st.error("Sync failed!")


@st.dialog("Attendacne Report")
def attendance_result_dialog(df=None,logs=None):
    if df is not None and logs is not None:
       show_attendance_result(df,logs)
       return

    subject_id = st.session_state.get("analysis_subject_id")
    images = st.session_state.get("attendance_images",[])

    if st.session_state.get("run_face_analysis"):
        with st.spinner("Detecting Student Face IDs..."):
        
            all_detected_ids = {}
        
            for idx,img in enumerate(images):
        
                img_np = np.array(img.convert('RGB'))
        
                detected,_,_ = predict_attendance(img_np)
        
                if detected:
                    for sid in detected.keys():
                        student_id = int(sid)
                        all_detected_ids.setdefault(student_id,[]).append(f"Photo{idx+1}")
        
        
            enrolled_res = supabase.table("subject_students").select("*, students(*)").eq('subject_id',subject_id).execute()
            enrolled_students = enrolled_res.data or []

        st.session_state.run_face_analysis = False

        if not enrolled_students:
            st.session_state.attendance_results = None
            st.toast("No students enrolled in this course",icon="🚨")
            return

        results, attendance_to_log = [],[]
        current_timestamp = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    
        for node in enrolled_students:
    
            student = node['students']
            sources =  all_detected_ids.get(int(student['student_id']),[]) 
            is_present = len(sources) > 0 
    
            results.append({
                "Name": student['name'],
                "ID": student['student_id'],
                "Source": ",".join(sources) if is_present else "-",
                "Status": "✅Present" if is_present else "❌Absent"
            })
    
            attendance_to_log.append({
                "student_id": student['student_id'],
                "subject_id": subject_id,
                "timestamp": current_timestamp,
                "is_present": bool(is_present)
            })

        st.session_state.attendance_results = (pd.DataFrame(results),attendance_to_log)

    cached = st.session_state.get("attendance_results")  
    if cached:
        saved_df, saved_logs = cached
        show_attendance_result(saved_df,saved_logs)  