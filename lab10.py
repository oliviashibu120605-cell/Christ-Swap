from contextlib import contextmanager
import sqlite3
import mysql.connector
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Skill Exchange CRUD", layout="wide")

TABLE = "skill_exchange_members"
COLS = [
    "Student_ID", "Name", "Department", "Course", "Campus", "Year",
    "Category", "Skill_Offered", "Skill_Wanted", "Day", "Slot", "Mode",
    "Sessions_Done", "Rating", "Joined_On"
]
DEPTS = ["Computer Science", "Data Science", "Electronics", "Commerce", "Psychology"]
MODES = ["Online", "In-Person", "Hybrid"]
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
SLOTS = ["8-10 AM", "10-12 PM", "1-3 PM", "3-5 PM", "5-7 PM"]

SAMPLE_ROWS = [
    ("S01", "Aarav Nair", "Computer Science", "MCA", "Central Campus", 1, "Programming", "Python", "React", "Mon", "10-12 PM", "Online", 12, 4.6, "2026-07-10"),
    ("S02", "Diya Menon", "Data Science", "MSc Data Science", "Central Campus", 1, "Data & AI", "SQL", "Docker", "Tue", "1-3 PM", "Hybrid", 8, 4.4, "2026-07-14"),
    ("S03", "Rohan Kulkarni", "Electronics", "BTech CSE", "Bannerghatta Road", 2, "Programming", "C++", "ML", "Wed", "3-5 PM", "In-Person", 15, 4.8, "2026-07-18"),
    ("S04", "Ananya Rao", "Commerce", "BCom", "Central Campus", 2, "Academics", "Excel", "Python", "Thu", "8-10 AM", "Online", 6, 4.2, "2026-07-22"),
    ("S05", "Vikram Shetty", "Computer Science", "MCA", "YESHWANTHPUR", 1, "Programming", "Java", "AWS", "Fri", "10-12 PM", "Hybrid", 10, 4.5, "2026-08-01"),
    ("S06", "Meera Krishnan", "Psychology", "MSc Psychology", "Central Campus", 2, "Languages", "English", "Statistics", "Sat", "1-3 PM", "In-Person", 9, 4.7, "2026-08-05"),
    ("S07", "Karthik Hegde", "Data Science", "MSc Data Science", "Delhi NCR", 1, "Data & AI", "Pandas", "Kubernetes", "Mon", "3-5 PM", "Online", 14, 4.9, "2026-08-10"),
    ("S08", "Sneha Verma", "Computer Science", "BTech CSE", "Bannerghatta Road", 3, "Programming", "JavaScript", "Node.js", "Tue", "5-7 PM", "Hybrid", 20, 4.7, "2026-08-14"),
    ("S09", "Arjun Das", "Electronics", "BTech CSE", "Central Campus", 2, "Data & AI", "NumPy", "Flutter", "Wed", "10-12 PM", "Online", 5, 4.1, "2026-08-19"),
    ("S10", "Priya Sharma", "Commerce", "BCom", "YESHWANTHPUR", 3, "Academics", "Accounting", "SQL", "Thu", "1-3 PM", "In-Person", 11, 4.3, "2026-08-23"),
    ("S11", "Nikhil Joshi", "Computer Science", "MCA", "Central Campus", 2, "Programming", "Git", "System Design", "Fri", "3-5 PM", "Online", 18, 4.8, "2026-08-28"),
    ("S12", "Pooja Iyer", "Data Science", "MSc Data Science", "Central Campus", 1, "Data & AI", "PowerBI", "Deep Learning", "Sat", "10-12 PM", "Hybrid", 7, 4.5, "2026-09-02"),
    ("S13", "Siddharth Sen", "Electronics", "BTech CSE", "Delhi NCR", 3, "Programming", "Linux", "Go", "Mon", "5-7 PM", "Online", 16, 4.6, "2026-09-07"),
    ("S14", "Kavya Pillai", "Psychology", "MSc Psychology", "Bannerghatta Road", 1, "Academics", "Research", "R", "Tue", "8-10 AM", "In-Person", 4, 4.0, "2026-09-12"),
    ("S15", "Aditya Menon", "Computer Science", "MCA", "Central Campus", 2, "Programming", "FastAPI", "React", "Wed", "1-3 PM", "Hybrid", 13, 4.7, "2026-09-16"),
    ("S16", "Nandini Bhat", "Commerce", "BCom", "Central Campus", 1, "Languages", "French", "Excel", "Thu", "3-5 PM", "Online", 3, 4.2, "2026-09-20"),
]

SQLITE_DDL = f"""
CREATE TABLE IF NOT EXISTS {TABLE} (
    Student_ID TEXT PRIMARY KEY, Name TEXT NOT NULL, Department TEXT NOT NULL,
    Course TEXT NOT NULL, Campus TEXT NOT NULL, Year INTEGER NOT NULL,
    Category TEXT NOT NULL, Skill_Offered TEXT NOT NULL, Skill_Wanted TEXT NOT NULL,
    Day TEXT NOT NULL, Slot TEXT NOT NULL, Mode TEXT NOT NULL,
    Sessions_Done INTEGER DEFAULT 0, Rating REAL, Joined_On TEXT NOT NULL
);"""

MYSQL_DDL = f"""
CREATE TABLE IF NOT EXISTS {TABLE} (
    Student_ID VARCHAR(32) PRIMARY KEY, Name VARCHAR(120) NOT NULL,
    Department VARCHAR(100) NOT NULL, Course VARCHAR(100) NOT NULL,
    Campus VARCHAR(100) NOT NULL, Year INT NOT NULL, Category VARCHAR(100) NOT NULL,
    Skill_Offered VARCHAR(120) NOT NULL, Skill_Wanted VARCHAR(120) NOT NULL,
    Day VARCHAR(16) NOT NULL, Slot VARCHAR(32) NOT NULL, Mode VARCHAR(32) NOT NULL,
    Sessions_Done INT DEFAULT 0, Rating FLOAT, Joined_On DATE NOT NULL
);"""


@contextmanager
def db_cursor(db, cfg):
    conn = cur = None
    try:
        conn = (
            sqlite3.connect(cfg["path"])
            if db == "SQLite"
            else mysql.connector.connect(
                host=cfg["host"], port=cfg["port"], user=cfg["user"],
                password=cfg["password"], database=cfg["database"]
            )
        )
        cur = conn.cursor()
        yield cur
        conn.commit()
    except Exception:
        if conn:
            conn.rollback()
        raise
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


def ph(db):
    return "?" if db == "SQLite" else "%s"


def init_db(db, cfg):
    try:
        with db_cursor(db, cfg) as cur:
            cur.execute(SQLITE_DDL if db == "SQLite" else MYSQL_DDL)
            p = ph(db)
            sql = (
                f"INSERT OR IGNORE INTO {TABLE} ({', '.join(COLS)}) VALUES ({', '.join([p]*len(COLS))})"
                if db == "SQLite"
                else f"INSERT IGNORE INTO {TABLE} ({', '.join(COLS)}) VALUES ({', '.join([p]*len(COLS))})"
            )
            cur.executemany(sql, SAMPLE_ROWS)
        return True, f"Connected to {db}."
    except Exception as e:
        return False, str(e)


def insert_rec(db, cfg, r):
    if not all(str(r[k]).strip() for k in ["Student_ID", "Name", "Skill_Offered", "Skill_Wanted"]):
        return False, "Student ID, Name, Skill Offered, and Skill Wanted are required."
    p = ph(db)
    sql = f"INSERT INTO {TABLE} ({', '.join(COLS)}) VALUES ({', '.join([p]*len(COLS))})"
    vals = tuple(str(r[c]) if c == "Joined_On" else r[c] for c in COLS)
    try:
        with db_cursor(db, cfg) as cur:
            cur.execute(sql, vals)
        return True, "Record inserted."
    except Exception as e:
        return False, str(e)


def fetch_recs(db, cfg, dept="All", mode="All", q=""):
    p = ph(db)
    sql, params = f"SELECT {', '.join(COLS)} FROM {TABLE} WHERE 1=1", []
    if dept != "All":
        sql += f" AND Department={p}"; params.append(dept)
    if mode != "All":
        sql += f" AND Mode={p}"; params.append(mode)
    if q.strip():
        like = f"%{q.strip()}%"
        sql += f" AND (Student_ID LIKE {p} OR Name LIKE {p} OR Skill_Offered LIKE {p} OR Skill_Wanted LIKE {p})"
        params.extend([like]*4)
    try:
        with db_cursor(db, cfg) as cur:
            cur.execute(sql, tuple(params))
            return pd.DataFrame(cur.fetchall(), columns=COLS), None
    except Exception as e:
        return pd.DataFrame(columns=COLS), str(e)


def update_rec(db, cfg, sid, r):
    p = ph(db)
    sets = ", ".join(f"{c}={p}" for c in COLS[1:])
    sql = f"UPDATE {TABLE} SET {sets} WHERE Student_ID={p}"
    vals = tuple(str(r[c]) if c == "Joined_On" else r[c] for c in COLS[1:]) + (sid,)
    try:
        with db_cursor(db, cfg) as cur:
            cur.execute(sql, vals)
        return True, "Record updated."
    except Exception as e:
        return False, str(e)


def delete_rec(db, cfg, sid):
    try:
        with db_cursor(db, cfg) as cur:
            cur.execute(f"DELETE FROM {TABLE} WHERE Student_ID={ph(db)}", (sid,))
        return True, "Record deleted."
    except Exception as e:
        return False, str(e)


def form_fields(d=None, k="c"):
    d = d or {}
    c1, c2, c3 = st.columns(3)
    with c1:
        sid = st.text_input("Student ID", value=str(d.get("Student_ID", "")), disabled=(k == "u"), key=f"{k}_id")
        name = st.text_input("Name", value=str(d.get("Name", "")), key=f"{k}_n")
        dept = st.selectbox("Department", DEPTS, index=DEPTS.index(d["Department"]) if d.get("Department") in DEPTS else 0, key=f"{k}_d")
        course = st.text_input("Course", value=str(d.get("Course", "MCA")), key=f"{k}_co")
        campus = st.text_input("Campus", value=str(d.get("Campus", "Central Campus")), key=f"{k}_ca")
    with c2:
        year = st.number_input("Year", 1, 5, int(d.get("Year", 1)), key=f"{k}_y")
        cat = st.text_input("Category", value=str(d.get("Category", "Programming")), key=f"{k}_cat")
        offered = st.text_input("Skill Offered", value=str(d.get("Skill_Offered", "")), key=f"{k}_o")
        wanted = st.text_input("Skill Wanted", value=str(d.get("Skill_Wanted", "")), key=f"{k}_w")
        joined = st.date_input("Joined On", value=pd.to_datetime(d["Joined_On"]).date() if d.get("Joined_On") else pd.Timestamp.today().date(), key=f"{k}_j")
    with c3:
        day = st.selectbox("Day", DAYS, index=DAYS.index(d["Day"]) if d.get("Day") in DAYS else 0, key=f"{k}_day")
        slot = st.selectbox("Slot", SLOTS, index=SLOTS.index(d["Slot"]) if d.get("Slot") in SLOTS else 1, key=f"{k}_s")
        mode = st.selectbox("Mode", MODES, index=MODES.index(d["Mode"]) if d.get("Mode") in MODES else 0, key=f"{k}_m")
        sessions = st.number_input("Sessions Done", 0, 9999, int(d.get("Sessions_Done", 0)), key=f"{k}_se")
        rating = st.slider("Rating", 0.0, 5.0, float(d["Rating"]) if d.get("Rating") is not None and pd.notna(d.get("Rating")) else 4.0, 0.1, key=f"{k}_r")
    return dict(
        Student_ID=sid, Name=name, Department=dept, Course=course, Campus=campus,
        Year=int(year), Category=cat, Skill_Offered=offered, Skill_Wanted=wanted,
        Day=day, Slot=slot, Mode=mode, Sessions_Done=int(sessions), Rating=float(rating), Joined_On=joined
    )


st.title("Skill Exchange CRUD (SQLite & MySQL)")

db = st.sidebar.radio("Database", ["SQLite", "MySQL"])
if db == "SQLite":
    cfg = {"path": st.sidebar.text_input("SQLite File", "skill_exchange.db")}
else:
    cfg = {
        "host": st.sidebar.text_input("Host", "localhost"),
        "port": int(st.sidebar.number_input("Port", 1, 65535, 3306)),
        "database": st.sidebar.text_input("Database", "skill_exchange_db"),
        "user": st.sidebar.text_input("User", "root"),
        "password": st.sidebar.text_input("Password", type="password"),
    }

ok, msg = init_db(db, cfg)
if not ok:
    st.error(msg)
    st.stop()

page = st.sidebar.radio("Operation", ["Create", "Read", "Update", "Delete"])

if page == "Create":
    with st.form("create_form"):
        data = form_fields(k="c")
        if st.form_submit_button("Insert"):
            ok, msg = insert_rec(db, cfg, data)
            (st.success if ok else st.error)(msg)

elif page == "Read":
    c1, c2, c3 = st.columns(3)
    dept = c1.selectbox("Department", ["All"] + DEPTS)
    mode = c2.selectbox("Mode", ["All"] + MODES)
    q = c3.text_input("Search")
    df, err = fetch_recs(db, cfg, dept, mode, q)
    if err:
        st.error(err)
    elif df.empty:
        st.info("No records found.")
    else:
        st.dataframe(df, use_container_width=True, hide_index=True)

elif page == "Update":
    df, err = fetch_recs(db, cfg)
    if err or df.empty:
        st.info(err or "No records to update.")
    else:
        sid = st.selectbox("Student ID", df["Student_ID"].tolist())
        row = df[df["Student_ID"] == sid].iloc[0].to_dict()
        with st.form("update_form"):
            data = form_fields(row, k="u")
            if st.form_submit_button("Update"):
                ok, msg = update_rec(db, cfg, sid, data)
                (st.success if ok else st.error)(msg)

elif page == "Delete":
    df, err = fetch_recs(db, cfg)
    if err or df.empty:
        st.info(err or "No records to delete.")
    else:
        sid = st.selectbox("Student ID", df["Student_ID"].tolist())
        st.dataframe(df[df["Student_ID"] == sid], use_container_width=True, hide_index=True)
        if st.checkbox("Confirm delete") and st.button("Delete"):
            ok, msg = delete_rec(db, cfg, sid)
            (st.success if ok else st.error)(msg)
            if ok:
                st.rerun()