import streamlit as st
import time
import pandas as pd
from datetime import datetime
from src.components.header import header_dashboard
from src.ui.base_layout import style_background_dashboard, style_base_layout
from src.components.footer import footer_dashboard
from src.database.db import check_teacher_exists, cerate_teacher, teacher_login, get_teacher_subjects, get_attendance_for_teacher
from src.components.dialog_create_subject import create_subject_dialog
from src.components.dialog_share_subject import share_subject_dialog
from src.components.dialog_add_photo import add_photos_dialog
from src.components.dialog_attendance_results import attendance_result_dialog
from src.components.dialog_voice_attendance import voice_attendance_dialog
from src.components.dialog_session_detail import session_detail_dialog
from src.components.subject_card import subject_card


def teacher_screen():

    style_base_layout()
    style_background_dashboard()

    if "teacher_data" in st.session_state:
        teacher_dashboard()
    elif 'teacher_login_type' not in st.session_state or st.session_state.teacher_login_type == "login":
        teacher_screen_login()
    elif st.session_state.teacher_login_type == "register":
        teacher_screen_register()

def teacher_dashboard():
    teacher_data = st.session_state.teacher_data
    c1,c2 = st.columns(2,gap="xxlarge", vertical_alignment="center")
    
    with c1:
        header_dashboard()
    
    with c2:
        st.subheader(f"""Welcome, {teacher_data['name']}""")
        if st.button("Logout",type="secondary",key="loginbackbtn", shortcut="control+backspace"):
            st.session_state['is_logged_in'] = False
            st.session_state.active_dialog = None
            del st.session_state.teacher_data
            st.rerun()

    st.space()

    if "current_teacher_tab" not in st.session_state:
        st.session_state.current_teacher_tab = "take_attendance"

    tab1, tab2, tab3 = st.columns(3)
    with tab1:
        type1 = "primary" if st.session_state.current_teacher_tab == "take_attendance" else "tertiary"
        if st.button("Take Attendance",type=type1,width="stretch",icon=":material/ar_on_you:"):
            st.session_state.current_teacher_tab = "take_attendance"
            st.session_state.active_dialog = None
            st.rerun()

    with tab2:
        type2 = "primary" if st.session_state.current_teacher_tab == "manage_subjects" else "tertiary"
        if st.button("Manage Subjects",type=type2,width="stretch",icon=":material/book_ribbon:"):
            st.session_state.current_teacher_tab = "manage_subjects"
            st.session_state.active_dialog = None
            st.rerun()

    with tab3:
        type3 = "primary" if st.session_state.current_teacher_tab == "attendance_records" else "tertiary"
        if st.button("Attendance Records",type=type3,width="stretch",icon=":material/cards_stack:"):
            st.session_state.current_teacher_tab = "attendance_records"
            st.session_state.active_dialog = None
            st.rerun()

    st.divider()

    if st.session_state.current_teacher_tab == "take_attendance":
        teacher_tab_take_attendance()
    if st.session_state.current_teacher_tab == "manage_subjects":
        teacher_tab_manage_subjects()
    if st.session_state.current_teacher_tab == "attendance_records":
        teacher_tab_attendance_records()

    footer_dashboard()

def teacher_tab_take_attendance():
    teacher_id = st.session_state.teacher_data['teacher_id']
    st.header("Take AI Attendance")

    if 'attendance_images' not in st.session_state:
        st.session_state.attendance_images = []

    subjects = get_teacher_subjects(teacher_id)

    if not subjects:
        st.warning("You haven't created any subject yet! Please create one to begin!")
        return

    subject_options = {f"{s['name']} - {s['subject_code']}": s['subject_id'] for s in subjects}

    st.markdown("**Select Subject**")
    col1, col2 = st.columns([3,1],vertical_alignment="center")

    with col1:
        selected_subject_label = st.selectbox(
            "Select Subject",
            options=list(subject_options.keys()),
            label_visibility="collapsed",
        )

    with col2:
        if st.button("Add Photos",type="primary",icon=":material/photo_prints:",width="content"):
            st.session_state.active_dialog = None
            add_photos_dialog()
    
    selected_subject_id = subject_options[selected_subject_label]

    st.divider()

    if st.session_state.attendance_images:
        st.header("Added Photos")
        gallery_cols = st.columns(4)

        for idx,img in  enumerate(st.session_state.attendance_images):

            with gallery_cols[idx % 4]:
                st.image(img, width="stretch",caption=f"Photo {idx+1}")
                if st.button("Delete",icon=":material/delete:",width="stretch",type="tertiary",key=f"delete_photo_{idx}"):
                    st.session_state.attendance_images.pop(idx)
                    st.session_state.attendance_results = None
                    st.session_state.run_face_analysis = False
                    st.session_state.active_dialog = None
                    st.rerun()

    has_photos = bool(st.session_state.attendance_images)
    c1,c2,c3 = st.columns(3)

    with c1:
        if st.button("Clear All Photos", width="stretch",type="tertiary", icon=":material/delete:",disabled=not has_photos):
            st.session_state.attendance_images = []
            st.session_state.attendance_results = None
            st.session_state.run_face_analysis = False
            st.session_state.active_dialog = None
            st.rerun()

    if "active_dialog" not in st.session_state:
        st.session_state.setdefault("active_dialog", None)

    with c2:

        if st.button("Run Face Analysis",width="stretch",type="secondary",icon=":material/analytics:",disabled=not has_photos):
            st.session_state.active_dialog = "face_analysis"
            st.session_state.run_face_analysis = True
            st.session_state.analysis_subject_id = selected_subject_id
            st.session_state.attendance_results = None
            st.rerun()

    with c3:
        if st.button("Use Voice Attendance",type="primary",width="stretch",icon=":material/mic:"):
            st.session_state.active_dialog = "voice"
            st.session_state.voice_attendance_results = None
            st.rerun()

    if st.session_state.active_dialog == "face_analysis":
        attendance_result_dialog()
    elif st.session_state.active_dialog == "voice":
        voice_attendance_dialog(selected_subject_id)

def teacher_tab_manage_subjects():
    teacher_id = st.session_state.teacher_data['teacher_id']
    col1, col2 = st.columns(2,vertical_alignment="center")
    with col1:
        st.header("Manage Subjects",width="stretch")
    with col2:
        if st.button("Create New Subject",width="stretch"):
            create_subject_dialog(teacher_id)
        
    # List all Subjects
    
    subjects = get_teacher_subjects(teacher_id)
    if subjects:
        for sub in subjects:

            stats = [
                ("👥", "Students", sub['total_students']),
                ("📑", "Classes", sub['total_classes']),
            ]

            def share_btn():
                if st.button(f"Share Code: {sub['name']}",key=f"share_{sub['subject_code']}",icon=":material/share:"):
                    share_subject_dialog(sub['name'],sub['subject_code'])
                st.space()

            subject_card(
                name = sub['name'],
                code = sub['subject_code'],
                section = sub['section'],
                stats = stats,
                footer_callback = share_btn
            )

    else:
        st.info("No Subjects Found. Create One Above")

def teacher_tab_attendance_records():
    st.header("Attendance Records")
    teacher_id = st.session_state.teacher_data['teacher_id']

    records = get_attendance_for_teacher(teacher_id)

    if not records:
        st.info("No attendance records found yet.")
        return

    data = []

    for r in records:
        ts = r.get('timestamp')
        
        data.append({
            "ts_group": ts.split(".")[0] if ts else None,
            "Time": datetime.fromisoformat(ts).strftime("%Y-%m-%d %I:%M %p") if ts else "N'A",
            "Subject": r['subjects']['name'],
            "Subject Code": r['subjects']['subject_code'],
            "Student": r["students"]["name"] if r.get("students") else f"ID {r.get("student_id")}",
            "is_present": bool(r.get('is_present',False))
        })

    df = pd.DataFrame(data)

    sessions = (
        df.groupby(['ts_group','Time','Subject','Subject Code'], as_index=False)
        .agg(
            Present_Count = ('is_present','sum'),
            Total_Count = ('is_present','count')
        )
        .sort_values(by="ts_group",ascending=False)
        .reset_index()
    )

    
    st.markdown(
        "<hr style='margin: 0.8rem 0; border: none; border-top: 2px solid black;' />",
        unsafe_allow_html=True,
    )

    h1,h2,h3,h4,h5 = st.columns([2.2, 1.8, 1.3, 1.8, 1.2])
    h1.markdown("**Time**")
    h2.markdown("**Subject**")
    h3.markdown("**Code**")
    h4.markdown("**Attendance**")
    h5.markdown("**Report**")

    st.markdown(
        "<hr style='margin: 0.4rem 0; border: none; border-top: 2px solid black;' />",
        unsafe_allow_html=True,
    )

    st.session_state.setdefault("selected_attendance_session",None)

    for idx, row in sessions.iterrows():
        c1,c2,c3,c4,c5 = st.columns([2.2, 1.8, 1.3, 1.8, 1.2],vertical_alignment="center")
        c1.write(row["Time"])
        c2.write(row["Subject"])
        c3.write(row["Subject Code"])
        c4.write(f"✅ {int(row['Present_Count'])}/{int(row['Total_Count'])} Students")

        with c5:
            if st.button("View", key=f"view_session_{idx}_{row['ts_group']}", width="stretch"):
                st.session_state.selected_attendance_session = {
                    "ts_group": row["ts_group"],
                    "Time": row["Time"],
                    "Subject": row["Subject"],
                    "Subject Code": row["Subject Code"]
                }
                st.session_state.active_dialog = "session_report"
                st.rerun()

        st.markdown(
            "<hr style='margin: 0.4rem 0; border: none; border-top: 1px solid rgba(18, 21, 38, 0.14);' />",
            unsafe_allow_html=True,
        )

    if (st.session_state.get("active_dialog") == "session_report" and st.session_state.get("selected_attendance_session")):
        meta = st.session_state.selected_attendance_session
        session_rows = df[
            (df["ts_group"] == meta["ts_group"]) 
            & (df["Subject"] == meta["Subject"])
            & (df["Subject Code"] == meta["Subject Code"])
        ].copy()

        session_rows["Status"] = session_rows["is_present"].map(
            {True: "✅Present", False: "❌Absent"}
        )
        session_detail_dialog(meta,session_rows)
    

def login_teacher(teacher_username,teacher_pass):

    if not teacher_username.strip() or not teacher_pass.strip():
        return False, "All fields are required!"

    teacher = teacher_login(teacher_username,teacher_pass)

    if teacher:
        st.session_state.user_role = "teacher"
        st.session_state.teacher_data = teacher
        st.session_state.is_logged_in = True
        return True, ""
        
    return False, "Invalid username and password combo!"

     
def teacher_screen_login():
    c1,c2 = st.columns(2,gap="xxlarge", vertical_alignment="center")
    
    with c1:
        header_dashboard()
    
    with c2:
        if st.button("Go back to Home",type="secondary",key="loginbackbtn", shortcut="control+backspace"):
            st.session_state['login_type'] = None
            st.rerun()
     
    st.header("Login using password",text_alignment='center')
    st.space()
    teacher_username = st.text_input("Enter username",placeholder="johndoe")
    teacher_pass = st.text_input("Enter password",type="password",placeholder="***")
    st.divider()

    btnc1, btnc2 = st.columns(2)

    with btnc1:

        if st.button("Login",icon=":material/passkey:",shortcut="control+enter",width="stretch"):
            success, message = login_teacher(teacher_username,teacher_pass)
            if success:
                st.toast("Welcome back!",icon='😊')
                time.sleep(1)
                st.rerun()
            else:
                st.error(message)

    with btnc2:
        if st.button("Register Instead",type="primary",icon=":material/passkey:",width="stretch"):
            st.session_state.teacher_login_type = 'register'
            st.rerun()

    footer_dashboard()

def register_teacher(teacher_username,teacher_name,teacher_pass,teacher_pass_confirm):
    if not teacher_username or not teacher_name or not teacher_pass or not teacher_pass_confirm:
        return False, "All fields are required!"

    if check_teacher_exists(teacher_username):
        return False, "username already taken!"

    if teacher_pass != teacher_pass_confirm:
        return False, "password doesn't match!"

    try:
        cerate_teacher(teacher_username,teacher_pass,teacher_name)
        return True, "Sucessfully Registered! Login Now🎉"
    except Exception as e:
        return False, "Unexpected Error!"

def teacher_screen_register():
    c1,c2 = st.columns(2,gap="xxlarge", vertical_alignment="center")
    
    with c1:
        header_dashboard()
    
    with c2:
        if st.button("Go back to Home",type="secondary",key="loginbackbtn", shortcut="control+backspace"):
            st.session_state['login_type'] = None
            st.rerun()
     
        
    st.header("Register Your Teacher Profile")
    st.space()

    teacher_name = st.text_input("Enter Name",placeholder="John Doe")
    teacher_username = st.text_input("Enter username",placeholder="johndoe")
    teacher_pass = st.text_input("Enter password",type="password",placeholder="***")
    teacher_pass_confirm = st.text_input("Confirm Your password",type="password",placeholder="***")

    st.divider()

    btnc1,btnc2 = st.columns(2)

    with btnc1:

        if st.button("Register",icon=":material/passkey:",width="stretch",shortcut="control+enter"):
            success,message = register_teacher(teacher_username,teacher_name,teacher_pass,teacher_pass_confirm)
            if success:
                st.success(message)
                time.sleep(2)
                st.session_state.teacher_login_type = "login"
                st.rerun()
            else:
                st.error(message)


    with btnc2:
        if st.button("Login Instead",type="primary",icon=":material/passkey:",width="stretch"):
            st.session_state.teacher_login_type = "login"
            st.rerun()

    footer_dashboard()
    