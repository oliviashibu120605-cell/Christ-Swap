from datetime import date
import sqlite3
import mysql.connector
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Skill Exchange & Study Buddy Finder", layout="wide")
st.title("Campus Peer-to-Peer Skill Exchange & Study Buddy Finder")
st.caption("CHRIST University | Find mentors, swap skills and find study buddies")

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
SLOTS = ["8-10 AM", "10-12 PM", "1-3 PM", "3-5 PM", "5-7 PM"]
MODES = ["Online", "In-Person", "Hybrid"]
COLS = [
    "Name", "Course", "Department", "Campus", "Year", "Category",
    "Skill_Offered", "Skill_Wanted", "Day", "Slot", "Mode",
    "Sessions_Done", "Rating", "Joined_On"
]
TEXT_COLS = ["Name", "Course", "Department", "Campus", "Category", "Skill_Offered", "Skill_Wanted"]
FILTER_COLS = ["Department", "Campus", "Category", "Year", "Day", "Slot", "Mode"]

SEED_ROWS = [
    ("Aarav Nair", "MCA", "Computer Science", "Central Campus", 2, "Tech", "Python", "System Design", "Mon", "8-10 AM", "Online", 8, 4.7, "2026-08-10"),
    ("Diya Menon", "MCA", "Computer Science", "Central Campus", 2, "Data", "SQL & Pandas", "Machine Learning", "Tue", "10-12 PM", "Hybrid", 6, 4.5, "2026-08-14"),
    ("Rohan Verma", "B.Tech", "Computer Science", "Central Campus", 3, "Tech", "React & JS", "Docker", "Wed", "1-3 PM", "In-Person", 10, 4.8, "2026-08-18"),
    ("Ananya Rao", "MCA", "Data Science", "Central Campus", 1, "Data", "Statistics", "Python", "Thu", "3-5 PM", "Online", 4, 4.3, "2026-09-02"),
    ("Kabir Sharma", "B.Tech", "Automobile Engineering", "Central Campus", 2, "Engineering", "SolidWorks", "Python", "Mon", "8-10 AM", "In-Person", 5, 4.4, "2026-09-05"),
    ("Meera Krishnan", "M.Sc", "Data Science", "Central Campus", 2, "Data", "Machine Learning", "SQL & Pandas", "Fri", "10-12 PM", "Online", 9, 4.6, "2026-09-11"),
    ("Vikram Pillai", "MBA", "Management", "Central Campus", 1, "Career", "Pitch Decks", "Data Analysis", "Sat", "1-3 PM", "Hybrid", 7, 4.2, "2026-09-16"),
    ("Neha Kulkarni", "B.Com", "Commerce", "Bannerghatta Road", 2, "Finance", "Excel & Tally", "UI/UX Design", "Tue", "3-5 PM", "Online", 6, 4.5, "2026-09-20"),
    ("Siddharth Jain", "MCA", "Computer Science", "Central Campus", 2, "Tech", "Git & Linux", "Cloud Basics", "Wed", "5-7 PM", "Online", 11, 4.9, "2026-09-25"),
    ("Pooja Hegde", "B.Des", "Design", "Central Campus", 3, "Design", "Figma & UI", "Frontend Dev", "Thu", "10-12 PM", "Hybrid", 8, 4.7, "2026-10-01"),
    ("Arjun Das", "B.Tech", "Electronics", "Kengeri Campus", 3, "Tech", "C & Embedded", "Python", "Fri", "1-3 PM", "In-Person", 5, 4.1, "2026-10-06"),
    ("Sneha Iyer", "BA", "English & Media", "Central Campus", 2, "Communication", "Public Speaking", "Video Editing", "Sat", "10-12 PM", "In-Person", 7, 4.6, "2026-10-12"),
    ("Karthik Reddy", "MCA", "Computer Science", "Central Campus", 1, "Tech", "Java & DSA", "System Design", "Mon", "3-5 PM", "Online", 3, 4.2, "2026-10-18"),
    ("Nandini Joshi", "M.Sc", "Statistics", "Central Campus", 1, "Data", "R & Stats", "SQL & Pandas", "Tue", "8-10 AM", "Online", 6, 4.4, "2026-10-24"),
    ("Raghavendra Bhat", "BBA", "Management", "Yeshwanthpur Campus", 2, "Career", "Resume Prep", "Excel & Tally", "Wed", "10-12 PM", "Hybrid", 4, 4.0, "2026-10-30"),
    ("Tara George", "B.Sc", "Computer Science", "Central Campus", 3, "Tech", "Web Dev", "Machine Learning", "Thu", "1-3 PM", "Online", 9, 4.8, "2026-11-05"),
    ("Devansh Kapoor", "B.Tech", "Mechanical", "Kengeri Campus", 2, "Engineering", "AutoCAD", "SolidWorks", "Fri", "3-5 PM", "In-Person", 5, 4.3, "2026-11-12"),
    ("Isha Chatterjee", "MCA", "Computer Science", "Central Campus", 2, "Data", "Data Viz", "Git & Linux", "Sat", "3-5 PM", "Online", 7, 4.6, "2026-11-20"),
]


def ph(db_type: str) -> str:
    return "?" if db_type == "SQLite" else "%s"


def open_conn(db_type: str, sqlite_file: str, mysql_cfg: dict, include_db: bool = True):
    if db_type == "SQLite":
        conn = sqlite3.connect(sqlite_file)
        conn.execute("PRAGMA foreign_keys = ON")
        return conn
    cfg = {
        "host": mysql_cfg["host"], "port": int(mysql_cfg["port"]),
        "user": mysql_cfg["user"], "password": mysql_cfg["password"],
    }
    if include_db:
        cfg["database"] = mysql_cfg["database"]
    return mysql.connector.connect(**cfg)


def db_exec(db_type: str, sqlite_file: str, mysql_cfg: dict, sql: str, params=(), *, fetch=False, ok_msg="Saved."):
    conn = cur = None
    try:
        conn = open_conn(db_type, sqlite_file, mysql_cfg)
        cur = conn.cursor()
        cur.execute(sql, params)
        if fetch:
            rows = cur.fetchall()
            cols = [d[0] for d in cur.description] if cur.description else []
            return True, pd.DataFrame([tuple(r) for r in rows], columns=cols)
        conn.commit()
        return True, ok_msg
    except Exception as exc:
        if conn:
            try:
                conn.rollback()
            except Exception:
                pass
        return (False, pd.DataFrame()) if fetch else (False, f"DB error: {exc}")
    finally:
        for obj in (cur, conn):
            if obj:
                try:
                    obj.close()
                except Exception:
                    pass


def seed_members(db_type: str, sqlite_file: str, mysql_cfg: dict, rows=SEED_ROWS):
    p = ph(db_type)
    sql = f"INSERT INTO members ({', '.join(COLS)}) VALUES ({', '.join([p] * len(COLS))})"
    conn = cur = None
    try:
        conn = open_conn(db_type, sqlite_file, mysql_cfg)
        cur = conn.cursor()
        cur.executemany(sql, rows)
        conn.commit()
        return True, f"Inserted {len(rows)} sample rows."
    except Exception as exc:
        if conn:
            try:
                conn.rollback()
            except Exception:
                pass
        return False, f"Seed error: {exc}"
    finally:
        for obj in (cur, conn):
            if obj:
                try:
                    obj.close()
                except Exception:
                    pass


def init_db(db_type: str, sqlite_file: str, mysql_cfg: dict):
    if db_type == "MySQL":
        srv = cur = None
        try:
            db_name = mysql_cfg["database"].strip()
            if not db_name.replace("_", "").isalnum():
                return False, "Invalid MySQL database name."
            srv = open_conn(db_type, sqlite_file, mysql_cfg, include_db=False)
            cur = srv.cursor()
            cur.execute(f"CREATE DATABASE IF NOT EXISTS `{db_name}`")
            srv.commit()
        except Exception as exc:
            if srv:
                try:
                    srv.rollback()
                except Exception:
                    pass
            return False, f"MySQL setup error: {exc}"
        finally:
            for obj in (cur, srv):
                if obj:
                    try:
                        obj.close()
                    except Exception:
                        pass

    ddl = (
        """
        CREATE TABLE IF NOT EXISTS members (
            Student_ID INTEGER PRIMARY KEY AUTOINCREMENT,
            Name TEXT NOT NULL, Course TEXT NOT NULL, Department TEXT NOT NULL,
            Campus TEXT NOT NULL, Year INTEGER NOT NULL, Category TEXT NOT NULL,
            Skill_Offered TEXT NOT NULL, Skill_Wanted TEXT NOT NULL,
            Day TEXT NOT NULL, Slot TEXT NOT NULL, Mode TEXT NOT NULL,
            Sessions_Done INTEGER DEFAULT 0, Rating REAL, Joined_On TEXT NOT NULL
        )
        """
        if db_type == "SQLite"
        else """
        CREATE TABLE IF NOT EXISTS members (
            Student_ID INT AUTO_INCREMENT PRIMARY KEY,
            Name VARCHAR(120) NOT NULL, Course VARCHAR(120) NOT NULL, Department VARCHAR(120) NOT NULL,
            Campus VARCHAR(120) NOT NULL, Year INT NOT NULL, Category VARCHAR(100) NOT NULL,
            Skill_Offered VARCHAR(150) NOT NULL, Skill_Wanted VARCHAR(150) NOT NULL,
            Day VARCHAR(20) NOT NULL, Slot VARCHAR(30) NOT NULL, Mode VARCHAR(50) NOT NULL,
            Sessions_Done INT DEFAULT 0, Rating FLOAT NULL, Joined_On DATE NOT NULL
        )
        """
    )
    ok, msg = db_exec(db_type, sqlite_file, mysql_cfg, ddl, ok_msg=f"Connected to {db_type}")
    if not ok:
        return False, msg

    ok_c, df_c = db_exec(db_type, sqlite_file, mysql_cfg, "SELECT COUNT(*) AS cnt FROM members", fetch=True)
    if ok_c and not df_c.empty and int(df_c.iloc[0]["cnt"]) == 0:
        seed_members(db_type, sqlite_file, mysql_cfg)
    return True, f"Connected to {db_type}"


def validate_data(d: dict) -> list[str]:
    errs = [f"{k.replace('_', ' ')} is required." for k in TEXT_COLS if not str(d.get(k, "")).strip()]
    if not (1 <= int(d.get("Year", 0)) <= 6):
        errs.append("Year must be 1-6.")
    if int(d.get("Sessions_Done", -1)) < 0:
        errs.append("Sessions Done cannot be negative.")
    rating = d.get("Rating")
    if rating is not None and not (0.0 <= float(rating) <= 5.0):
        errs.append("Rating must be 0.0-5.0.")
    if d.get("Day") not in DAYS or d.get("Slot") not in SLOTS or d.get("Mode") not in MODES:
        errs.append("Invalid Day, Slot, or Mode.")
    return errs


def row_params(d: dict, sid: int | None = None) -> tuple:
    vals = [
        d["Name"].strip(), d["Course"].strip(), d["Department"].strip(), d["Campus"].strip(),
        int(d["Year"]), d["Category"].strip(), d["Skill_Offered"].strip(), d["Skill_Wanted"].strip(),
        d["Day"], d["Slot"], d["Mode"], int(d["Sessions_Done"]),
        float(d["Rating"]) if d["Rating"] is not None else None, str(d["Joined_On"])
    ]
    return tuple(vals + ([int(sid)] if sid is not None else []))


def create_member(db_type: str, sqlite_file: str, mysql_cfg: dict, d: dict):
    errs = validate_data(d)
    if errs:
        return False, " | ".join(errs)
    p = ph(db_type)
    sql = f"INSERT INTO members ({', '.join(COLS)}) VALUES ({', '.join([p] * len(COLS))})"
    return db_exec(db_type, sqlite_file, mysql_cfg, sql, row_params(d), ok_msg="Record created.")


def read_members(db_type: str, sqlite_file: str, mysql_cfg: dict, filters: dict | None = None, query: str = "", scope: str = "All Fields"):
    filters, p, clauses, params = filters or {}, ph(db_type), [], []
    for col in FILTER_COLS:
        vals = filters.get(col)
        if vals:
            clauses.append(f"{col} IN ({', '.join([p] * len(vals))})")
            params.extend([int(v) if col == "Year" else v for v in vals])
    if (filters.get("Min_Rating") or 0) > 0:
        clauses.append(f"COALESCE(Rating, 0) >= {p}")
        params.append(float(filters["Min_Rating"]))
    if query and query.strip():
        pat = f"%{query.strip()}%"
        target = {"Skills": ["Skill_Offered", "Skill_Wanted"], "Name & Course": ["Name", "Course"]}.get(
            scope, ["Name", "Course", "Skill_Offered", "Skill_Wanted"]
        )
        clauses.append("(" + " OR ".join(f"{c} LIKE {p}" for c in target) + ")")
        params.extend([pat] * len(target))
    sql = "SELECT * FROM members" + (" WHERE " + " AND ".join(clauses) if clauses else "") + " ORDER BY Student_ID DESC"
    return db_exec(db_type, sqlite_file, mysql_cfg, sql, tuple(params), fetch=True)


def update_member(db_type: str, sqlite_file: str, mysql_cfg: dict, sid: int, d: dict):
    errs = validate_data(d)
    if errs:
        return False, " | ".join(errs)
    p = ph(db_type)
    sql = f"UPDATE members SET {', '.join(f'{c}={p}' for c in COLS)} WHERE Student_ID={p}"
    return db_exec(db_type, sqlite_file, mysql_cfg, sql, row_params(d, sid), ok_msg=f"ID {sid} updated.")


def delete_member(db_type: str, sqlite_file: str, mysql_cfg: dict, sid: int):
    return db_exec(db_type, sqlite_file, mysql_cfg, f"DELETE FROM members WHERE Student_ID={ph(db_type)}", (int(sid),), ok_msg=f"ID {sid} deleted.")


def member_form(rec: dict | None = None, k: str = "m") -> dict:
    rec = rec or {}
    c1, c2, c3 = st.columns(3)
    with c1:
        name = st.text_input("Name *", str(rec.get("Name", "")), key=f"{k}1")
        course = st.text_input("Course *", str(rec.get("Course", "")), key=f"{k}2")
        dept = st.text_input("Department *", str(rec.get("Department", "")), key=f"{k}3")
        campus = st.text_input("Campus *", str(rec.get("Campus", "Central Campus")), key=f"{k}4")
        year = st.number_input("Year *", 1, 6, int(rec.get("Year", 1) or 1), key=f"{k}5")
    with c2:
        cat = st.text_input("Category *", str(rec.get("Category", "")), key=f"{k}6")
        off = st.text_input("Skill Offered *", str(rec.get("Skill_Offered", "")), key=f"{k}7")
        want = st.text_input("Skill Wanted *", str(rec.get("Skill_Wanted", "")), key=f"{k}8")
        day = st.selectbox("Day *", DAYS, DAYS.index(rec["Day"]) if rec.get("Day") in DAYS else 0, key=f"{k}9")
        slot = st.selectbox("Slot *", SLOTS, SLOTS.index(rec["Slot"]) if rec.get("Slot") in SLOTS else 0, key=f"{k}10")
    with c3:
        mode = st.selectbox("Mode *", MODES, MODES.index(rec["Mode"]) if rec.get("Mode") in MODES else 0, key=f"{k}11")
        sess = st.number_input("Sessions Done", 0, 10000, int(rec.get("Sessions_Done", 0) or 0), key=f"{k}12")
        r_raw = rec.get("Rating")
        rating = st.slider("Rating", 0.0, 5.0, float(r_raw) if r_raw is not None and pd.notna(r_raw) else 4.0, 0.1, key=f"{k}13")
        dt = pd.to_datetime(rec.get("Joined_On", date.today()), errors="coerce")
        joined = st.date_input("Joined On", dt.date() if pd.notna(dt) else date.today(), key=f"{k}14")
    return {
        "Name": name, "Course": course, "Department": dept, "Campus": campus, "Year": int(year),
        "Category": cat, "Skill_Offered": off, "Skill_Wanted": want, "Day": day, "Slot": slot,
        "Mode": mode, "Sessions_Done": int(sess), "Rating": float(rating), "Joined_On": joined.isoformat()
    }


def reset_filters():
    for k in ["f_dept", "f_campus", "f_cat", "f_year", "f_day", "f_slot", "f_mode", "f_rating", "f_q", "f_scope"]:
        st.session_state.pop(k, None)


st.sidebar.header("Database & CRUD")
db_type = st.sidebar.radio("Database", ["SQLite", "MySQL"], horizontal=True)
sqlite_file, mysql_cfg = "skill_exchange.db", {}
if db_type == "SQLite":
    sqlite_file = st.sidebar.text_input("SQLite File", "skill_exchange.db")
else:
    mysql_cfg = {
        "host": st.sidebar.text_input("Host", "localhost"),
        "port": st.sidebar.number_input("Port", 1, 65535, 3306),
        "user": st.sidebar.text_input("User", "root"),
        "password": st.sidebar.text_input("Password", "", type="password"),
        "database": st.sidebar.text_input("Database Name", "skill_exchange_db"),
    }

ok_db, msg_db = init_db(db_type, sqlite_file, mysql_cfg)
if not ok_db:
    st.error(msg_db)
    st.stop()
st.sidebar.success(msg_db)
page = st.sidebar.radio("Operation", ["Create", "Read", "Update", "Delete"])

if page == "Create":
    st.header("Create Member")
    if st.button("Insert 18 Sample Rows"):
        ok_s, msg_s = seed_members(db_type, sqlite_file, mysql_cfg)
        (st.success if ok_s else st.error)(msg_s)
    with st.form("c_form", clear_on_submit=True):
        d = member_form(k="c")
        if st.form_submit_button("Insert", type="primary"):
            ok, msg = create_member(db_type, sqlite_file, mysql_cfg, d)
            (st.success if ok else st.error)(msg)

elif page == "Read":
    st.header("Read & Search Members")
    ok_a, all_df = read_members(db_type, sqlite_file, mysql_cfg)
    if not ok_a:
        st.error("Read error.")
        st.stop()
    if all_df.empty:
        st.info("No records found.")
        st.stop()

    with st.expander("Filters & Search", expanded=True):
        c1, c2, c3 = st.columns(3)
        with c1:
            dept = st.multiselect("Department", sorted(all_df["Department"].dropna().unique()), key="f_dept")
            c_src = all_df[all_df["Department"].isin(dept)] if dept else all_df
            campus = st.multiselect("Campus", sorted(c_src["Campus"].dropna().unique()), key="f_campus")
            year = st.multiselect("Year", sorted(all_df["Year"].dropna().unique()), key="f_year")
        with c2:
            k_src = c_src[c_src["Campus"].isin(campus)] if campus else c_src
            cat = st.multiselect("Category", sorted(k_src["Category"].dropna().unique()), key="f_cat")
            mode = st.multiselect("Mode", sorted(all_df["Mode"].dropna().unique()), key="f_mode")
            min_r = st.slider("Min Rating", 0.0, 5.0, 0.0, 0.5, key="f_rating")
        with c3:
            day = st.multiselect("Day", DAYS, key="f_day")
            slot = st.multiselect("Slot", SLOTS, key="f_slot")
            scope = st.selectbox("Search In", ["All Fields", "Skills", "Name & Course"], key="f_scope")
        s1, s2 = st.columns([4, 1])
        q = s1.text_input("Search", placeholder="Name, course, skill offered, or skill wanted", key="f_q")
        s2.button("Reset", on_click=reset_filters, use_container_width=True)

    ok_r, res = read_members(
        db_type, sqlite_file, mysql_cfg,
        {"Department": dept, "Campus": campus, "Category": cat, "Year": year, "Day": day, "Slot": slot, "Mode": mode, "Min_Rating": min_r},
        q, scope
    )
    if not ok_r:
        st.error("Filter/search error.")
    elif res.empty:
        st.warning("No matching records found.")
    else:
        st.caption(f"Showing {len(res)} of {len(all_df)} records")
        st.dataframe(res, use_container_width=True)

elif page == "Update":
    st.header("Update Member")
    ok_u, df = read_members(db_type, sqlite_file, mysql_cfg)
    if not ok_u or df.empty:
        st.info("No records to update.")
        st.stop()
    sid = int(st.selectbox("Student ID", df["Student_ID"].tolist()))
    row = df[df["Student_ID"] == sid].iloc[0].to_dict()
    with st.form(f"u_{sid}"):
        d = member_form(row, k=f"u{sid}")
        if st.form_submit_button("Save Changes", type="primary"):
            ok_s, msg_s = update_member(db_type, sqlite_file, mysql_cfg, sid, d)
            (st.success if ok_s else st.error)(msg_s)

else:
    st.header("Delete Member")
    ok_d, df = read_members(db_type, sqlite_file, mysql_cfg)
    if not ok_d or df.empty:
        st.info("No records to delete.")
        st.stop()
    st.dataframe(df[["Student_ID", "Name", "Department", "Skill_Offered", "Rating"]], use_container_width=True)
    sid = int(st.selectbox("Student ID", df["Student_ID"].tolist()))
    row = df[df["Student_ID"] == sid].iloc[0]
    st.warning(f"Delete Student ID {sid} ({row['Name']} - {row['Skill_Offered']})?")
    ok_conf = st.checkbox("Confirm permanent deletion", key=f"del_{sid}")
    if st.button("Delete Record", type="primary", disabled=not ok_conf):
        ok_rm, msg_rm = delete_member(db_type, sqlite_file, mysql_cfg, sid)
        (st.success if ok_rm else st.error)(msg_rm)
        if ok_rm:
            st.rerun()