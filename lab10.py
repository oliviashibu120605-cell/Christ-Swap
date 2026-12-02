from datetime import date
import sqlite3
import mysql.connector
import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

st.set_page_config(page_title="Skill Exchange & Study Buddy Finder", layout="wide")
st.title("Campus Peer-to-Peer Skill Exchange & Study Buddy Finder")
st.caption("CHRIST University | Find mentors, swap skills and find study buddies")

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
SLOTS = ["8-10 AM", "10-12 PM", "1-3 PM", "3-5 PM", "5-7 PM"]
MODES = ["Online", "In-Person", "Hybrid"]
PERIODS = {"1M": 30, "3M": 90, "6M": 180, "1Y": 365, "All": None}
COLS = [
    "Name", "Course", "Department", "Campus", "Year", "Category",
    "Skill_Offered", "Skill_Wanted", "Day", "Slot", "Mode",
    "Sessions_Done", "Rating", "Joined_On",
]


def conn_db(db_type, sqlite_file, mysql_cfg):
    if db_type == "SQLite":
        return sqlite3.connect(sqlite_file)
    return mysql.connector.connect(
        host=mysql_cfg["host"], port=int(mysql_cfg["port"]),
        user=mysql_cfg["user"], password=mysql_cfg["password"],
        database=mysql_cfg["database"],
    )


def ph(db_type):
    return "?" if db_type == "SQLite" else "%s"


def close_all(cur, conn):
    for obj in (cur, conn):
        if obj:
            try:
                obj.close()
            except Exception:
                pass


def run_write(db_type, sqlite_file, mysql_cfg, sql, params=(), ok_msg="Saved."):
    conn = cur = None
    try:
        conn = conn_db(db_type, sqlite_file, mysql_cfg)
        cur = conn.cursor()
        cur.execute(sql, params)
        conn.commit()
        return True, ok_msg
    except Exception as e:
        if conn:
            try:
                conn.rollback()
            except Exception:
                pass
        return False, f"DB error: {e}"
    finally:
        close_all(cur, conn)


def init_db(db_type, sqlite_file, mysql_cfg):
    if db_type == "SQLite":
        ddl = """
            CREATE TABLE IF NOT EXISTS members (
                Student_ID INTEGER PRIMARY KEY AUTOINCREMENT,
                Name TEXT NOT NULL, Course TEXT NOT NULL, Department TEXT NOT NULL,
                Campus TEXT NOT NULL, Year INTEGER NOT NULL, Category TEXT NOT NULL,
                Skill_Offered TEXT NOT NULL, Skill_Wanted TEXT NOT NULL,
                Day TEXT NOT NULL, Slot TEXT NOT NULL, Mode TEXT NOT NULL,
                Sessions_Done INTEGER DEFAULT 0, Rating REAL, Joined_On TEXT NOT NULL
            )
        """
    else:
        ddl = """
            CREATE TABLE IF NOT EXISTS members (
                Student_ID INT AUTO_INCREMENT PRIMARY KEY,
                Name VARCHAR(120) NOT NULL, Course VARCHAR(120) NOT NULL,
                Department VARCHAR(120) NOT NULL, Campus VARCHAR(120) NOT NULL,
                Year INT NOT NULL, Category VARCHAR(100) NOT NULL,
                Skill_Offered VARCHAR(150) NOT NULL, Skill_Wanted VARCHAR(150) NOT NULL,
                Day VARCHAR(20) NOT NULL, Slot VARCHAR(30) NOT NULL, Mode VARCHAR(50) NOT NULL,
                Sessions_Done INT DEFAULT 0, Rating FLOAT NULL, Joined_On DATE NOT NULL
            )
        """
    return run_write(db_type, sqlite_file, mysql_cfg, ddl, (), f"Connected to {db_type}")


def read_all(db_type, sqlite_file, mysql_cfg, student_id=None):
    conn = cur = None
    try:
        conn = conn_db(db_type, sqlite_file, mysql_cfg)
        cur = conn.cursor()
        if student_id is not None:
            cur.execute(f"SELECT * FROM members WHERE Student_ID={ph(db_type)}", (int(student_id),))
        else:
            cur.execute("SELECT * FROM members ORDER BY Student_ID DESC")
        rows = cur.fetchall()
        cols = [c[0] for c in cur.description]
        return True, pd.DataFrame([tuple(r) for r in rows], columns=cols), ""
    except Exception as e:
        return False, pd.DataFrame(), f"Read error: {e}"
    finally:
        close_all(cur, conn)


def payload_tuple(d, sid=None):
    vals = [
        d["Name"], d["Course"], d["Department"], d["Campus"], int(d["Year"]),
        d["Category"], d["Skill_Offered"], d["Skill_Wanted"], d["Day"],
        d["Slot"], d["Mode"], int(d["Sessions_Done"]), d["Rating"], str(d["Joined_On"]),
    ]
    return tuple(vals + ([int(sid)] if sid is not None else []))


def create_row(db_type, sqlite_file, mysql_cfg, d):
    p = ph(db_type)
    sql = f"INSERT INTO members ({', '.join(COLS)}) VALUES ({', '.join([p] * len(COLS))})"
    return run_write(db_type, sqlite_file, mysql_cfg, sql, payload_tuple(d), "Member created.")


def update_row(db_type, sqlite_file, mysql_cfg, sid, d):
    p = ph(db_type)
    sets = ", ".join(f"{c}={p}" for c in COLS)
    sql = f"UPDATE members SET {sets} WHERE Student_ID={p}"
    return run_write(db_type, sqlite_file, mysql_cfg, sql, payload_tuple(d, sid), f"ID {sid} updated.")


def delete_row(db_type, sqlite_file, mysql_cfg, sid):
    return run_write(db_type, sqlite_file, mysql_cfg, f"DELETE FROM members WHERE Student_ID={ph(db_type)}", (int(sid),), f"ID {sid} deleted.")


def member_inputs(d=None, prefix="m"):
    d = d or {}
    c1, c2, c3 = st.columns(3)
    with c1:
        name = st.text_input("Name", str(d.get("Name", "")), key=f"{prefix}_n")
        course = st.text_input("Course", str(d.get("Course", "")), key=f"{prefix}_c")
        dept = st.text_input("Department", str(d.get("Department", "")), key=f"{prefix}_d")
        campus = st.text_input("Campus", str(d.get("Campus", "Central Campus")), key=f"{prefix}_cp")
        year = st.number_input("Year", 1, 6, int(d.get("Year", 1)), key=f"{prefix}_y")
    with c2:
        cat = st.text_input("Category", str(d.get("Category", "")), key=f"{prefix}_ct")
        offered = st.text_input("Skill Offered", str(d.get("Skill_Offered", "")), key=f"{prefix}_o")
        wanted = st.text_input("Skill Wanted", str(d.get("Skill_Wanted", "")), key=f"{prefix}_w")
        day = st.selectbox("Day", DAYS, DAYS.index(d["Day"]) if d.get("Day") in DAYS else 0, key=f"{prefix}_dy")
        slot = st.selectbox("Slot", SLOTS, SLOTS.index(d["Slot"]) if d.get("Slot") in SLOTS else 0, key=f"{prefix}_sl")
    with c3:
        mode = st.selectbox("Mode", MODES, MODES.index(d["Mode"]) if d.get("Mode") in MODES else 0, key=f"{prefix}_md")
        sessions = st.number_input("Sessions Done", 0, 10000, int(d.get("Sessions_Done", 0) or 0), key=f"{prefix}_se")
        rating = st.slider("Rating", 0.0, 5.0, float(d.get("Rating") if d.get("Rating") is not None else 4.0), 0.1, key=f"{prefix}_rt")
        dt = pd.to_datetime(d.get("Joined_On", date.today()), errors="coerce")
        joined = st.date_input("Joined On", dt.date() if pd.notna(dt) else date.today(), key=f"{prefix}_dt")
    return {
        "Name": name.strip(), "Course": course.strip(), "Department": dept.strip(),
        "Campus": campus.strip(), "Year": int(year), "Category": cat.strip(),
        "Skill_Offered": offered.strip(), "Skill_Wanted": wanted.strip(),
        "Day": day, "Slot": slot, "Mode": mode, "Sessions_Done": int(sessions),
        "Rating": float(rating), "Joined_On": joined.isoformat(),
    }


def supply_demand(d):
    t = pd.DataFrame({"Offered": d.Skill_Offered.value_counts(), "Wanted": d.Skill_Wanted.value_counts()}).fillna(0)
    t["Ratio"] = np.round(t.Offered / t.Wanted.replace(0, np.nan), 2)
    return t


def spread_plot(d, by, value, kind):
    groups = {str(k): g[value].dropna().values for k, g in d.groupby(by)}
    groups = {k: v for k, v in groups.items() if len(v) > 0}
    fig, ax = plt.subplots()
    if kind == "box":
        ax.boxplot(list(groups.values()), showmeans=True)
    else:
        ax.violinplot(list(groups.values()), showmedians=True)
    ax.set_xticks(range(1, len(groups) + 1))
    ax.set_xticklabels(list(groups.keys()), rotation=45, ha="right")
    ax.set_ylabel(value.replace("_", " "))
    return fig


st.sidebar.header("Database & Navigation")
db_type = st.sidebar.radio("Database", ["SQLite", "MySQL"], horizontal=True)
sqlite_file = "skill_exchange.db"
mysql_cfg = {}

if db_type == "SQLite":
    sqlite_file = st.sidebar.text_input("SQLite File", "skill_exchange.db")
else:
    mysql_cfg = {
        "host": st.sidebar.text_input("MySQL Host", "localhost"),
        "port": st.sidebar.number_input("MySQL Port", 1, 65535, 3306),
        "user": st.sidebar.text_input("MySQL User", "root"),
        "password": st.sidebar.text_input("MySQL Password", "", type="password"),
        "database": st.sidebar.text_input("MySQL Database", "skill_exchange_db"),
    }

ok_db, db_msg = init_db(db_type, sqlite_file, mysql_cfg)
if not ok_db:
    st.error(db_msg)
    st.stop()
st.sidebar.success(db_msg)

page = st.sidebar.radio("Page", ["Analytics", "Create", "Read", "Update", "Delete"])

if page == "Create":
    st.header("Create Member")
    with st.form("create_form", clear_on_submit=True):
        data = member_inputs(prefix="c")
        if st.form_submit_button("Add Member"):
            if not data["Name"] or not data["Skill_Offered"]:
                st.warning("Name and Skill Offered are required.")
            else:
                ok, msg = create_row(db_type, sqlite_file, mysql_cfg, data)
                (st.success if ok else st.error)(msg)

elif page == "Read":
    st.header("Read Members")
    ok, df, err = read_all(db_type, sqlite_file, mysql_cfg)
    if not ok:
        st.error(err)
    elif df.empty:
        st.info("No records found.")
    else:
        id_options = ["All"] + [int(x) for x in df["Student_ID"].dropna().unique()]
        selected_id = st.selectbox("Choose Student ID", id_options)
        if selected_id == "All":
            st.dataframe(df, use_container_width=True)
        else:
            ok_one, one_df, one_err = read_all(db_type, sqlite_file, mysql_cfg, student_id=selected_id)
            if not ok_one:
                st.error(one_err)
            else:
                st.dataframe(one_df, use_container_width=True)

elif page == "Update":
    st.header("Update Member")
    ok, df, err = read_all(db_type, sqlite_file, mysql_cfg)
    if not ok:
        st.error(err)
    elif df.empty:
        st.info("No records to update.")
    else:
        sid = st.selectbox("Student ID", df["Student_ID"].tolist())
        row = df[df["Student_ID"] == sid].iloc[0].to_dict()
        with st.form(f"upd_{sid}"):
            data = member_inputs(row, prefix=f"u_{sid}")
            if st.form_submit_button("Save Changes"):
                ok_u, msg_u = update_row(db_type, sqlite_file, mysql_cfg, sid, data)
                (st.success if ok_u else st.error)(msg_u)

elif page == "Delete":
    st.header("Delete Member")
    ok, df, err = read_all(db_type, sqlite_file, mysql_cfg)
    if not ok:
        st.error(err)
    elif df.empty:
        st.info("No records to delete.")
    else:
        st.dataframe(df[["Student_ID", "Name", "Department", "Skill_Offered", "Rating"]], use_container_width=True)
        sid = st.selectbox("Student ID to Delete", df["Student_ID"].tolist())
        if st.button("Delete Record", type="primary"):
            ok_d, msg_d = delete_row(db_type, sqlite_file, mysql_cfg, sid)
            (st.success if ok_d else st.error)(msg_d)
            if ok_d:
                st.rerun()

else:
    ok, df, err = read_all(db_type, sqlite_file, mysql_cfg)
    if not ok:
        st.error(err)
        st.stop()
    if df.empty:
        st.info("Database is empty. Add records using **Create**.")
        st.stop()

    df["Joined_On"] = pd.to_datetime(df["Joined_On"], errors="coerce")
    df = df.dropna(subset=["Joined_On"])

    start_val = st.query_params.get("period", "3M")
    period = st.segmented_control("Period (by joining date)", list(PERIODS), default=start_val if start_val in PERIODS else "3M") or "All"
    st.query_params["period"] = period

    end = df.Joined_On.max()
    n = PERIODS[period]
    if n is None:
        cur, prev = df, df.iloc[0:0]
    else:
        start = end - pd.Timedelta(days=n)
        cur = df[df.Joined_On > start]
        prev = df[(df.Joined_On > start - pd.Timedelta(days=n)) & (df.Joined_On <= start)]

    st.sidebar.header("Filters")
    dept_list = sorted(cur.Department.dropna().unique())
    dept = st.sidebar.multiselect("Department", dept_list, default=dept_list)
    d1 = cur[cur.Department.isin(dept)]
    campus_list = sorted(d1.Campus.dropna().unique())
    campus = st.sidebar.multiselect("Campus", campus_list, default=campus_list)
    d2 = d1[d1.Campus.isin(campus)]
    cat_list = sorted(d2.Category.dropna().unique())
    category = st.sidebar.multiselect("Skill category", cat_list, default=cat_list)
    d3 = d2[d2.Category.isin(category)]

    skills = st.sidebar.multiselect("Skill offered (empty = all)", sorted(d3.Skill_Offered.dropna().unique()))
    year = st.sidebar.multiselect("Year", sorted(df.Year.dropna().unique()), default=sorted(df.Year.dropna().unique()))
    mode = st.sidebar.multiselect("Mode", sorted(df.Mode.dropna().unique()), default=sorted(df.Mode.dropna().unique()))
    day = st.sidebar.multiselect("Available day", DAYS, default=DAYS)
    rating = st.sidebar.slider("Minimum rating", 0.0, 5.0, 0.0, 0.5)
    search = st.sidebar.text_input("Search skill")

    def keep(d):
        d = d[
            d.Department.isin(dept) & d.Campus.isin(campus) & d.Category.isin(category)
            & d.Year.isin(year) & d.Mode.isin(mode) & d.Day.isin(day) & (d.Rating.fillna(0) >= rating)
        ]
        if skills:
            d = d[d.Skill_Offered.isin(skills)]
        if search:
            d = d[
                d.Skill_Offered.astype(str).str.contains(search, case=False, na=False)
                | d.Skill_Wanted.astype(str).str.contains(search, case=False, na=False)
            ]
        return d

    fdf, pdf = keep(cur), keep(prev)
    if fdf.empty:
        st.warning("No students match these filters.")
        st.stop()
    st.sidebar.write(f"Showing {len(fdf)} of {len(cur)} students")

    sd = supply_demand(fdf)
    short = int((sd.Ratio < 1).sum())
    if len(pdf) > 0:
        psd = supply_demand(pdf)
        deltas = (
            len(fdf) - len(pdf),
            fdf.Skill_Offered.nunique() - pdf.Skill_Offered.nunique(),
            round(float(fdf.Rating.mean() - pdf.Rating.mean()), 2),
            short - int((psd.Ratio < 1).sum()),
        )
    else:
        deltas = (None, None, None, None)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("New students", len(fdf), deltas[0])
    c2.metric("Skills offered", fdf.Skill_Offered.nunique(), deltas[1])
    c3.metric("Average rating", round(float(fdf.Rating.mean()), 2) if fdf.Rating.notna().any() else 0.0, deltas[2])
    c4.metric("Skills in shortage", short, deltas[3], delta_color="inverse")

    st.header("Network growth")
    col1, col2 = st.columns(2)
    months = fdf.groupby(fdf.Joined_On.dt.to_period("M")).size()
    with col1:
        fig, ax = plt.subplots()
        months.plot(kind="bar", ax=ax)
        ax.set_title("New students per month")
        ax.set_ylabel("Students")
        st.pyplot(fig)
    with col2:
        fig, ax = plt.subplots()
        months.cumsum().plot(kind="line", marker="o", color="green", ax=ax)
        ax.set_title("Total students over time")
        ax.set_ylabel("Students")
        st.pyplot(fig)

    st.header("Skill supply and demand")
    col1, col2 = st.columns(2)
    with col1:
        fig, ax = plt.subplots()
        sd.nlargest(10, "Wanted")[["Offered", "Wanted"]].plot(kind="bar", ax=ax)
        ax.set_title("Offered vs wanted (top 10 skills)")
        ax.set_ylabel("Students")
        st.pyplot(fig)
    with col2:
        fig, ax = plt.subplots()
        sd.nlargest(10, "Wanted").sort_values("Wanted").Wanted.plot(kind="barh", color="orange", ax=ax)
        ax.set_title("Trending skills (most wanted)")
        ax.set_xlabel("Students who want it")
        st.pyplot(fig)

    col1, col2 = st.columns(2)
    with col1:
        fig, ax = plt.subplots()
        sd.dropna().nsmallest(8, "Ratio").sort_values("Ratio", ascending=False).Ratio.plot(kind="barh", color="red", ax=ax)
        ax.axvline(1, linestyle="--", color="black")
        ax.set_title("Skills in short supply (ratio = offered / wanted)")
        st.pyplot(fig)
    with col2:
        fig, ax = plt.subplots()
        fdf.Department.value_counts().plot(kind="bar", color="green", ax=ax)
        ax.set_title("Students per department")
        ax.set_ylabel("Students")
        st.pyplot(fig)

    st.header("When are students available?")
    col1, col2 = st.columns(2)
    with col1:
        fig, ax = plt.subplots()
        fdf.Day.value_counts().reindex(DAYS, fill_value=0).plot(kind="line", marker="o", ax=ax)
        ax.set_title("Students available per day")
        ax.set_ylabel("Students")
        st.pyplot(fig)
    with col2:
        heat = fdf.pivot_table(index="Day", columns="Slot", values="Student_ID", aggfunc="count", fill_value=0).reindex(index=DAYS, columns=SLOTS, fill_value=0)
        fig, ax = plt.subplots()
        img = ax.imshow(heat, cmap="Blues")
        ax.set_xticks(range(len(SLOTS)))
        ax.set_xticklabels(SLOTS, rotation=45)
        ax.set_yticks(range(len(DAYS)))
        ax.set_yticklabels(DAYS)
        ax.set_title("Day and time slot heatmap")
        plt.colorbar(img)
        st.pyplot(fig)

    st.header("Mentor quality & spread")
    col1, col2 = st.columns(2)
    with col1:
        fig, ax = plt.subplots()
        ax.scatter(fdf.Sessions_Done, fdf.Rating)
        ax.set_title("Sessions done vs rating")
        ax.set_xlabel("Sessions done")
        ax.set_ylabel("Rating")
        st.pyplot(fig)
    with col2:
        fig, ax = plt.subplots()
        ax.hist(fdf.Rating.dropna(), bins=10, color="purple")
        ax.set_title("Rating distribution")
        ax.set_xlabel("Rating")
        st.pyplot(fig)

    col1, col2 = st.columns(2)
    with col1:
        fig, ax = plt.subplots()
        fdf.groupby("Department").Rating.mean().sort_values().plot(kind="barh", color="teal", ax=ax)
        ax.set_xlim(3, 5)
        ax.set_title("Average rating by department")
        st.pyplot(fig)
    with col2:
        fig, ax = plt.subplots()
        fdf.Mode.value_counts().plot(kind="pie", autopct="%1.0f%%", ax=ax)
        ax.set_title("Preferred learning mode")
        ax.set_ylabel("")
        st.pyplot(fig)

    col1, col2 = st.columns(2)
    with col1:
        st.pyplot(spread_plot(fdf, "Department", "Rating", "box"))
    with col2:
        st.pyplot(spread_plot(fdf, "Department", "Rating", "violin"))

    col1, col2 = st.columns(2)
    with col1:
        st.pyplot(spread_plot(fdf, "Mode", "Sessions_Done", "box"))
    with col2:
        st.pyplot(spread_plot(fdf, "Year", "Rating", "violin"))

    st.subheader("Top 10 mentors by sessions")
    st.dataframe(fdf.nlargest(10, "Sessions_Done")[["Name", "Department", "Skill_Offered", "Sessions_Done", "Rating"]])

    st.header("Find a mentor or study buddy")
    col1, col2 = st.columns(2)
    show = ["Name", "Department", "Year", "Day", "Slot", "Mode", "Rating"]
    with col1:
        skill = st.selectbox("Skill I want to learn", sorted(df.Skill_Offered.dropna().unique()))
        st.dataframe(fdf[fdf.Skill_Offered == skill].sort_values("Rating", ascending=False)[show])
    with col2:
        course = st.selectbox("My course", sorted(df.Course.dropna().unique()))
        st.dataframe(fdf[fdf.Course == course].sort_values("Rating", ascending=False)[show])