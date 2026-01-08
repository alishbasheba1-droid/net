import streamlit as st
import sqlite3
import pandas as pd
from datetime import date

# Page Config
st.set_page_config(page_title="SMS Pro", page_icon="🏫", layout="wide", initial_sidebar_state="expanded")

# Beautiful Theme
st.markdown("""
<style>
    .main {
        background: linear-gradient(to bottom, #667eea, #764ba2);
    }
    h1, h2, h3 {
        color: white !important;
        text-align: center;
        text-shadow: 2px 2px 6px rgba(0,0,0,0.4);
    }
    .stButton > button {
        border-radius: 12px;
        height: 4em;
        font-weight: bold;
        font-size: 1.2rem;
        box-shadow: 0 6px 12px rgba(0,0,0,0.3);
        transition: all 0.3s;
    }
    .add-btn {background-color: #28a745 !important; color: white !important;}
    .add-btn:hover {background-color: #218838 !important; transform: translateY(-3px);}
    .update-btn {background-color: #007bff !important; color: white !important;}
    .update-btn:hover {background-color: #0056b3 !important; transform: translateY(-3px);}
    .delete-btn {background-color: #dc3545 !important; color: white !important;}
    .delete-btn:hover {background-color: #c82333 !important; transform: translateY(-3px);}
</style>
""", unsafe_allow_html=True)

# Database Connection
conn = sqlite3.connect("school.db", check_same_thread=False)
c = conn.cursor()

# Create Tables
tables = [
    '''CREATE TABLE IF NOT EXISTS students (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, roll_no TEXT NOT NULL UNIQUE, class TEXT, section TEXT, age INTEGER, phone TEXT)''',
    '''CREATE TABLE IF NOT EXISTS teachers (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, teacher_id TEXT NOT NULL UNIQUE, subject TEXT, phone TEXT, email TEXT)''',
    '''CREATE TABLE IF NOT EXISTS attendance (id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER, date TEXT, status TEXT)''',
    '''CREATE TABLE IF NOT EXISTS fees (id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER, amount REAL, payment_date TEXT, status TEXT)''',
    '''CREATE TABLE IF NOT EXISTS exams (id INTEGER PRIMARY KEY AUTOINCREMENT, exam_name TEXT, class TEXT, subject TEXT, max_marks INTEGER, date TEXT)''',
    '''CREATE TABLE IF NOT EXISTS books (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, author TEXT, isbn TEXT UNIQUE, total_copies INTEGER DEFAULT 1)''',
    '''CREATE TABLE IF NOT EXISTS timetable (id INTEGER PRIMARY KEY AUTOINCREMENT, class TEXT, day TEXT, period INTEGER, subject TEXT, teacher TEXT)'''
]
for table in tables:
    c.execute(table)
conn.commit()

# Sidebar
st.sidebar.markdown("<h1 style='color:white;text-align:center;'>🏫 SMS Pro</h1>", unsafe_allow_html=True)
page = st.sidebar.radio("**Navigation**", [
    "🏠 Dashboard",
    "👨‍🎓 Students",
    "👩‍🏫 Teachers",
    "📅 Attendance",
    "💰 Fees",
    "📊 Exams",
    "📚 Library",
    "🗓️ Timetable"
])

# Universal Module Function
def module_with_icons(title, table, fields, display_cols, search_cols):
    st.markdown(f"<h1>{title}</h1>", unsafe_allow_html=True)

    # Search Bar
    st.markdown("### 🔍 Search Records")
    search = st.text_input("", placeholder="Type to search...", key=f"search_{table}")

    # Load Data
    if search:
        conditions = " OR ".join([f"{col} LIKE ?" for col in search_cols])
        params = [f"%{search}%" for _ in search_cols]
        df = pd.read_sql_query(f"SELECT * FROM {table} WHERE {conditions}", conn, params=params)
    else:
        df = pd.read_sql_query(f"SELECT * FROM {table}", conn)

    tab1, tab2 = st.tabs(["➕ Add New", "📋 Manage"])

    with tab1:
        with st.form("add_form"):
            st.subheader("Add New Record")
            inputs = {}
            cols = st.columns(2)
            for i, (field, label) in enumerate(fields.items()):
                with cols[i % 2]:
                    if "age" in field or "copies" in field or "marks" in field or "period" in field:
                        inputs[field] = st.number_input(label, min_value=1)
                    elif "amount" in field:
                        inputs[field] = st.number_input(label, min_value=0.0, format="%.2f")
                    elif "date" in field:
                        inputs[field] = str(st.date_input(label, date.today()))
                    else:
                        inputs[field] = st.text_input(label)
            if st.form_submit_button("➕ Add Record", use_container_width=True):
                try:
                    cols_str = ", ".join(inputs.keys())
                    placeholders = ", ".join(["?"] * len(inputs))
                    c.execute(f"INSERT INTO {table} ({cols_str}) VALUES ({placeholders})", tuple(inputs.values()))
                    conn.commit()
                    st.success("✅ Added successfully!")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("❌ Duplicate entry!")

    with tab2:
        if not df.empty:
            st.dataframe(df[display_cols], use_container_width=True)

            st.markdown("<h3 style='color:white;'>✏️ Update | 🗑️ Delete Record</h3>", unsafe_allow_html=True)

            record_id = st.number_input("Enter Record ID", min_value=1, step=1, key=f"id_input_{table}")

            # Big, Prominent Buttons
            col_load, col_delete = st.columns(2)
            with col_load:
                if st.button("✏️ LOAD RECORD FOR UPDATE", use_container_width=True, key=f"load_big_{table}"):
                    row = df[df["id"] == record_id]
                    if not row.empty:
                        data = row.iloc[0].to_dict()
                        st.session_state[f"edit_{table}"] = data
                        st.success("Record loaded! Scroll down to edit.")
                    else:
                        st.error("ID not found!")

            with col_delete:
                if st.button("🗑️ DELETE RECORD", use_container_width=True, key=f"delete_big_{table}"):
                    if st.checkbox("I confirm I want to delete this record", key=f"confirm_big_{table}"):
                        c.execute(f"DELETE FROM {table} WHERE id = ?", (record_id,))
                        conn.commit()
                        st.success("Record deleted permanently!")
                        st.rerun()

            # Update Form - Only shows after loading
            if f"edit_{table}" in st.session_state:
                st.markdown("<h3 style='color:white;'>✏️ EDIT LOADED RECORD</h3>", unsafe_allow_html=True)
                edit_data = st.session_state[f"edit_{table}"]
                with st.form("update_form_big"):
                    updated = {}
                    cols = st.columns(2)
                    for i, (field, label) in enumerate(fields.items()):
                        default = edit_data.get(field, "")
                        with cols[i % 2]:
                            if "age" in field or "copies" in field or "marks" in field or "period" in field:
                                updated[field] = st.number_input(label, value=int(default) if default else 1)
                            elif "amount" in field:
                                updated[field] = st.number_input(label, value=float(default) if default else 0.0)
                            elif "date" in field:
                                updated[field] = str(st.date_input(label, value=date.fromisoformat(default) if default else date.today()))
                            else:
                                updated[field] = st.text_input(label, value=default)
                    if st.form_submit_button("💾 SAVE CHANGES", use_container_width=True):
                        set_clause = ", ".join([f"{k}=?" for k in updated])
                        values = list(updated.values()) + [edit_data["id"]]
                        c.execute(f"UPDATE {table} SET {set_clause} WHERE id=?", values)
                        conn.commit()
                        st.success("Record updated successfully!")
                        del st.session_state[f"edit_{table}"]
                        st.rerun()
        else:
            st.info("No records found. Add one in the 'Add New' tab.")

# Dashboard
if page == "🏠 Dashboard":
    st.markdown("<h1>Welcome to SMS Pro</h1>", unsafe_allow_html=True)
    st.markdown("<h3>School Management System</h3>", unsafe_allow_html=True)

# Modules
elif page == "👨‍🎓 Students":
    module_with_icons("👨‍🎓 Student Management", "students",
                      {"name": "Name *", "roll_no": "Roll No *", "class": "Class", "section": "Section", "age": "Age", "phone": "Phone"},
                      ["id", "name", "roll_no", "class", "section", "age", "phone"],
                      ["name", "roll_no", "phone"])

elif page == "👩‍🏫 Teachers":
    module_with_icons("👩‍🏫 Teacher Management", "teachers",
                      {"name": "Name *", "teacher_id": "ID *", "subject": "Subject", "phone": "Phone", "email": "Email"},
                      ["id", "name", "teacher_id", "subject", "phone", "email"],
                      ["name", "teacher_id", "email"])

elif page == "📅 Attendance":
    module_with_icons("📅 Attendance", "attendance",
                      {"student_id": "Student ID *", "date": "Date", "status": "Status (Present/Absent)"},
                      ["id", "student_id", "date", "status"],
                      ["student_id", "status"])

elif page == "💰 Fees":
    module_with_icons("💰 Fees Management", "fees",
                      {"student_id": "Student ID *", "amount": "Amount", "payment_date": "Date", "status": "Status"},
                      ["id", "student_id", "amount", "payment_date", "status"],
                      ["student_id", "status"])

elif page == "📊 Exams":
    module_with_icons("📊 Exams", "exams",
                      {"exam_name": "Exam Name *", "class": "Class", "subject": "Subject", "max_marks": "Max Marks", "date": "Date"},
                      ["id", "exam_name", "class", "subject", "max_marks", "date"],
                      ["exam_name", "subject"])

elif page == "📚 Library":
    module_with_icons("📚 Library Books", "books",
                      {"title": "Title *", "author": "Author", "isbn": "ISBN", "total_copies": "Copies"},
                      ["id", "title", "author", "isbn", "total_copies"],
                      ["title", "author", "isbn"])

elif page == "🗓️ Timetable":
    module_with_icons("🗓️ Timetable", "timetable",
                      {"class": "Class *", "day": "Day", "period": "Period", "subject": "Subject", "teacher": "Teacher"},
                      ["id", "class", "day", "period", "subject", "teacher"],
                      ["class", "subject", "teacher"])

conn.close()
