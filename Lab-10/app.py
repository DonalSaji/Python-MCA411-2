import sqlite3
from contextlib import contextmanager
from datetime import date
import pandas as pd
import streamlit as st

# DairySync - Dairy Farm Management CRUD Application
# Run: streamlit run app.py

st.set_page_config(page_title="DairySync | Farm Management", page_icon="🐄", layout="wide")

# ----------------------------- Configuration -----------------------------
SQLITE_DATABASE = "dairysync.db"

MYSQL_HOST = "127.0.0.1"
MYSQL_PORT = 8889
MYSQL_USER = "root"
MYSQL_PASSWORD = "root"
MYSQL_DATABASE = "dairysync_db"


# ----------------------------- DB-API connectivity -----------------------------
@contextmanager
def get_connection(database_name):
    """Open the selected DB-API connection and always close it."""
    connection = None
    cursor = None
    try:
        if database_name == "SQLite":
            connection = sqlite3.connect(SQLITE_DATABASE)
            connection.execute("PRAGMA foreign_keys = ON")
            connection.row_factory = sqlite3.Row
            cursor = connection.cursor()
            placeholder = "?"
        else:
            try:
                import mysql.connector
            except ImportError as exc:
                raise RuntimeError(
                    "MySQL connector is not installed. Run: pip install mysql-connector-python"
                ) from exc

            connection = mysql.connector.connect(
                host=MYSQL_HOST,
                port=MYSQL_PORT,
                user=MYSQL_USER,
                password=MYSQL_PASSWORD,
                database=MYSQL_DATABASE,
            )
            cursor = connection.cursor(dictionary=True)
            placeholder = "%s"

        yield connection, cursor, placeholder
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected() if hasattr(connection, "is_connected") else connection is not None:
            connection.close()


def initialize_database(database_name):
    """Create the previous-lab tables if they do not exist."""
    with get_connection(database_name) as (conn, cur, _):
        if database_name == "SQLite":
            cur.execute("""
                CREATE TABLE IF NOT EXISTS cattle (
                    cattle_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tag_number TEXT NOT NULL UNIQUE,
                    breed TEXT NOT NULL,
                    sex TEXT NOT NULL,
                    date_of_birth TEXT NOT NULL,
                    current_weight_kg REAL NOT NULL CHECK (current_weight_kg >= 0),
                    health_status TEXT NOT NULL
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS feed_records (
                    feed_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    cattle_id INTEGER NOT NULL,
                    feed_type TEXT NOT NULL,
                    quantity_kg REAL NOT NULL CHECK (quantity_kg > 0),
                    feeding_date TEXT NOT NULL,
                    cost_inr REAL NOT NULL CHECK (cost_inr >= 0),
                    notes TEXT,
                    UNIQUE (cattle_id, feed_type, feeding_date),
                    FOREIGN KEY (cattle_id) REFERENCES cattle(cattle_id)
                        ON DELETE CASCADE
                )
            """)
        else:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS cattle (
                    cattle_id INT AUTO_INCREMENT PRIMARY KEY,
                    tag_number VARCHAR(30) NOT NULL UNIQUE,
                    breed VARCHAR(80) NOT NULL,
                    sex VARCHAR(15) NOT NULL,
                    date_of_birth DATE NOT NULL,
                    current_weight_kg DECIMAL(8,2) NOT NULL,
                    health_status VARCHAR(50) NOT NULL
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS feed_records (
                    feed_id INT AUTO_INCREMENT PRIMARY KEY,
                    cattle_id INT NOT NULL,
                    feed_type VARCHAR(100) NOT NULL,
                    quantity_kg DECIMAL(8,2) NOT NULL,
                    feeding_date DATE NOT NULL,
                    cost_inr DECIMAL(10,2) NOT NULL,
                    notes VARCHAR(255),
                    UNIQUE KEY unique_feed_entry (cattle_id, feed_type, feeding_date),
                    CONSTRAINT fk_feed_cattle FOREIGN KEY (cattle_id)
                        REFERENCES cattle(cattle_id) ON DELETE CASCADE
                )
            """)
        conn.commit()


def run_write(database_name, sql, params=()):
    """Execute one parameterized INSERT/UPDATE/DELETE with transaction handling."""
    with get_connection(database_name) as (conn, cur, _):
        cur.execute(sql, params)
        affected = cur.rowcount
        conn.commit()
        return affected, getattr(cur, "lastrowid", None)


def fetch_all(database_name, sql, params=()):
    with get_connection(database_name) as (conn, cur, _):
        cur.execute(sql, params)
        rows = cur.fetchall()
        if database_name == "SQLite":
            return [dict(row) for row in rows]
        return rows


def get_placeholder(database_name):
    return "?" if database_name == "SQLite" else "%s"


# ----------------------------- UI helpers -----------------------------
def show_error(error):
    st.error(f"Operation failed: {error}")


def load_cattle(database_name):
    return fetch_all(
        database_name,
        """SELECT cattle_id, tag_number, breed, sex, date_of_birth,
                  current_weight_kg, health_status
           FROM cattle ORDER BY cattle_id"""
    )


def load_feed(database_name):
    return fetch_all(
        database_name,
        """SELECT f.feed_id, c.tag_number, f.cattle_id, f.feed_type,
                  f.quantity_kg, f.feeding_date, f.cost_inr, f.notes
           FROM feed_records f
           JOIN cattle c ON c.cattle_id = f.cattle_id
           ORDER BY f.feed_id"""
    )


# ----------------------------- Page header -----------------------------
st.title("🐄 DairySync")
st.subheader("Dairy Farm Management System")
st.caption("Manage cattle information and feeding records using Python DB-API, SQLite and MySQL.")

with st.sidebar:
    st.header("Application Settings")
    selected_db = st.selectbox("Select Database", ["SQLite", "MySQL"])
    st.caption(
        "SQLite uses dairysync.db in this project folder. "
        "MySQL uses the dairysync_db database on your MAMP server."
    )
    page = st.radio(
        "Navigation",
        ["Dashboard", "Create Records", "View & Search", "Update Records", "Delete Records"],
    )
    st.divider()
    st.caption(f"Active database: **{selected_db}**")

try:
    initialize_database(selected_db)
except Exception as exc:
    st.error(f"Could not connect to {selected_db}: {exc}")
    if selected_db == "MySQL":
        st.info("Start MySQL in MAMP and verify the host, port, username and password near the top of app.py.")
    st.stop()

# ----------------------------- Dashboard -----------------------------
if page == "Dashboard":
    st.header("Farm Dashboard")
    try:
        cattle = load_cattle(selected_db)
        feed = load_feed(selected_db)
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Cattle", len(cattle))
        col2.metric("Feed Records", len(feed))
        total_cost = sum(float(row["cost_inr"]) for row in feed)
        col3.metric("Recorded Feed Cost", f"₹{total_cost:,.2f}")
        st.divider()
        st.subheader("Recent Cattle Records")
        st.dataframe(pd.DataFrame(cattle), use_container_width=True, hide_index=True)
        st.subheader("Recent Feeding Records")
        st.dataframe(pd.DataFrame(feed), use_container_width=True, hide_index=True)
    except Exception as exc:
        show_error(exc)

# ----------------------------- CREATE -----------------------------
elif page == "Create Records":
    st.header("Create Records")
    cattle_tab, feed_tab = st.tabs(["Add Cattle", "Add Feed Record"])

    with cattle_tab:
        with st.form("add_cattle_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            tag = c1.text_input("Tag Number", placeholder="e.g. DS-C004")
            breed = c2.selectbox(
                "Breed",
                ["Holstein Friesian", "Jersey", "Gir", "Sahiwal", "Red Sindhi", "Other"],
            )
            c3, c4 = st.columns(2)
            sex = c3.selectbox("Sex", ["Female", "Male"])
            dob = c4.date_input("Date of Birth", value=date(2023, 1, 1), max_value=date.today())
            c5, c6 = st.columns(2)
            weight = c5.number_input("Current Weight (kg)", min_value=0.1, value=300.0, step=0.5)
            health = c6.selectbox(
                "Health Status", ["Healthy", "Under Observation", "Under Treatment", "Recovered"]
            )
            cattle_submit = st.form_submit_button("Add Cattle", type="primary")

        if cattle_submit:
            if not tag.strip():
                st.warning("Tag number is required.")
            else:
                try:
                    ph = get_placeholder(selected_db)
                    run_write(
                        selected_db,
                        f"""INSERT INTO cattle
                            (tag_number, breed, sex, date_of_birth, current_weight_kg, health_status)
                            VALUES ({ph}, {ph}, {ph}, {ph}, {ph}, {ph})""",
                        (tag.strip(), breed, sex, dob.isoformat(), weight, health),
                    )
                    st.success(f"Cattle {tag.strip()} added successfully.")
                except Exception as exc:
                    show_error(exc)

    with feed_tab:
        try:
            cattle_rows = load_cattle(selected_db)
            if not cattle_rows:
                st.info("Add a cattle record before adding a feed record.")
            else:
                cattle_options = {
                    f'{row["tag_number"]} (ID: {row["cattle_id"]})': row["cattle_id"]
                    for row in cattle_rows
                }
                with st.form("add_feed_form", clear_on_submit=True):
                    chosen_cattle = st.selectbox("Cattle", list(cattle_options.keys()))
                    feed_type = st.text_input("Feed Type", placeholder="e.g. Green Fodder")
                    f1, f2 = st.columns(2)
                    quantity = f1.number_input("Quantity (kg)", min_value=0.1, value=5.0, step=0.5)
                    feed_date = f2.date_input("Feeding Date", value=date.today())
                    f3, f4 = st.columns(2)
                    cost = f3.number_input("Cost (₹)", min_value=0.0, value=50.0, step=5.0)
                    notes = f4.text_input("Notes")
                    feed_submit = st.form_submit_button("Add Feed Record", type="primary")

                if feed_submit:
                    if not feed_type.strip():
                        st.warning("Feed type is required.")
                    else:
                        try:
                            ph = get_placeholder(selected_db)
                            run_write(
                                selected_db,
                                f"""INSERT INTO feed_records
                                    (cattle_id, feed_type, quantity_kg, feeding_date, cost_inr, notes)
                                    VALUES ({ph}, {ph}, {ph}, {ph}, {ph}, {ph})""",
                                (cattle_options[chosen_cattle], feed_type.strip(), quantity,
                                 feed_date.isoformat(), cost, notes.strip()),
                            )
                            st.success("Feed record added successfully.")
                        except Exception as exc:
                            show_error(exc)
        except Exception as exc:
            show_error(exc)

# ----------------------------- READ -----------------------------
elif page == "View & Search":
    st.header("View and Search Records")
    cattle_tab, feed_tab = st.tabs(["Cattle", "Feed Records"])

    with cattle_tab:
        try:
            cattle_rows = load_cattle(selected_db)
            st.subheader("All Cattle")
            if cattle_rows:
                st.dataframe(pd.DataFrame(cattle_rows), use_container_width=True, hide_index=True)
            else:
                st.info("No cattle records found.")

            st.divider()
            st.subheader("Search Cattle")
            search_type = st.selectbox("Search by", ["Tag Number", "Breed", "Health Status"])
            search_value = st.text_input("Search value")
            if st.button("Search Cattle"):
                column = {
                    "Tag Number": "tag_number",
                    "Breed": "breed",
                    "Health Status": "health_status",
                }[search_type]
                ph = get_placeholder(selected_db)
                results = fetch_all(
                    selected_db,
                    f"SELECT * FROM cattle WHERE {column} LIKE {ph} ORDER BY cattle_id",
                    (f"%{search_value.strip()}%",),
                )
                if results:
                    st.dataframe(pd.DataFrame(results), use_container_width=True, hide_index=True)
                else:
                    st.info("No matching cattle records found.")
        except Exception as exc:
            show_error(exc)

    with feed_tab:
        try:
            feed_rows = load_feed(selected_db)
            if feed_rows:
                st.dataframe(pd.DataFrame(feed_rows), use_container_width=True, hide_index=True)
            else:
                st.info("No feed records found.")

            st.divider()
            st.subheader("Search Feed Records")
            cattle_rows = load_cattle(selected_db)
            tag_options = ["All cattle"] + [row["tag_number"] for row in cattle_rows]
            selected_tag = st.selectbox("Filter by cattle tag", tag_options)
            if st.button("Filter Feed Records"):
                if selected_tag == "All cattle":
                    results = load_feed(selected_db)
                else:
                    ph = get_placeholder(selected_db)
                    results = fetch_all(
                        selected_db,
                        """SELECT f.feed_id, c.tag_number, f.cattle_id, f.feed_type,
                                  f.quantity_kg, f.feeding_date, f.cost_inr, f.notes
                           FROM feed_records f JOIN cattle c ON c.cattle_id = f.cattle_id
                           WHERE c.tag_number = """ + ph + " ORDER BY f.feed_id",
                        (selected_tag,),
                    )
                if results:
                    st.dataframe(pd.DataFrame(results), use_container_width=True, hide_index=True)
                else:
                    st.info("No matching feed records found.")
        except Exception as exc:
            show_error(exc)

# ----------------------------- UPDATE -----------------------------
elif page == "Update Records":
    st.header("Update Existing Records")
    cattle_tab, feed_tab = st.tabs(["Update Cattle", "Update Feed Record"])

    with cattle_tab:
        try:
            rows = load_cattle(selected_db)
            if not rows:
                st.info("No cattle records available to update.")
            else:
                options = {f'{r["tag_number"]} (ID: {r["cattle_id"]})': r for r in rows}
                selected_label = st.selectbox("Select cattle", list(options.keys()))
                existing = options[selected_label]
                with st.form("update_cattle_form"):
                    c1, c2 = st.columns(2)
                    new_breed = c1.text_input("Breed", value=existing["breed"])
                    new_sex = c2.selectbox(
                        "Sex", ["Female", "Male"],
                        index=0 if existing["sex"] == "Female" else 1
                    )
                    c3, c4 = st.columns(2)
                    dob_value = existing["date_of_birth"]
                    if isinstance(dob_value, str):
                        dob_value = date.fromisoformat(dob_value[:10])
                    new_dob = c3.date_input("Date of Birth", value=dob_value, max_value=date.today())
                    new_weight = c4.number_input(
                        "Current Weight (kg)", min_value=0.1,
                        value=float(existing["current_weight_kg"]), step=0.5
                    )
                    health_options = ["Healthy", "Under Observation", "Under Treatment", "Recovered"]
                    old_health = existing["health_status"]
                    health_index = health_options.index(old_health) if old_health in health_options else 0
                    new_health = st.selectbox("Health Status", health_options, index=health_index)
                    update_cattle_submit = st.form_submit_button("Save Cattle Changes", type="primary")

                if update_cattle_submit:
                    ph = get_placeholder(selected_db)
                    run_write(
                        selected_db,
                        f"""UPDATE cattle SET breed={ph}, sex={ph}, date_of_birth={ph},
                            current_weight_kg={ph}, health_status={ph} WHERE cattle_id={ph}""",
                        (new_breed.strip(), new_sex, new_dob.isoformat(), new_weight,
                         new_health, existing["cattle_id"]),
                    )
                    st.success("Cattle record updated successfully.")
        except Exception as exc:
            show_error(exc)

    with feed_tab:
        try:
            rows = fetch_all(
                selected_db,
                """SELECT feed_id, cattle_id, feed_type, quantity_kg, feeding_date, cost_inr, notes
                   FROM feed_records ORDER BY feed_id"""
            )
            if not rows:
                st.info("No feed records available to update.")
            else:
                options = {f'Feed ID {r["feed_id"]} - {r["feed_type"]}': r for r in rows}
                selected_label = st.selectbox("Select feed record", list(options.keys()))
                existing = options[selected_label]
                with st.form("update_feed_form"):
                    new_type = st.text_input("Feed Type", value=existing["feed_type"])
                    c1, c2 = st.columns(2)
                    new_quantity = c1.number_input(
                        "Quantity (kg)", min_value=0.1,
                        value=float(existing["quantity_kg"]), step=0.5
                    )
                    feed_date_value = existing["feeding_date"]
                    if isinstance(feed_date_value, str):
                        feed_date_value = date.fromisoformat(feed_date_value[:10])
                    new_feed_date = c2.date_input("Feeding Date", value=feed_date_value)
                    c3, c4 = st.columns(2)
                    new_cost = c3.number_input(
                        "Cost (₹)", min_value=0.0,
                        value=float(existing["cost_inr"]), step=5.0
                    )
                    new_notes = c4.text_input("Notes", value=existing["notes"] or "")
                    update_feed_submit = st.form_submit_button("Save Feed Changes", type="primary")

                if update_feed_submit:
                    if not new_type.strip():
                        st.warning("Feed type is required.")
                    else:
                        ph = get_placeholder(selected_db)
                        run_write(
                            selected_db,
                            f"""UPDATE feed_records SET feed_type={ph}, quantity_kg={ph},
                                feeding_date={ph}, cost_inr={ph}, notes={ph} WHERE feed_id={ph}""",
                            (new_type.strip(), new_quantity, new_feed_date.isoformat(),
                             new_cost, new_notes.strip(), existing["feed_id"]),
                        )
                        st.success("Feed record updated successfully.")
        except Exception as exc:
            show_error(exc)

# ----------------------------- DELETE -----------------------------
elif page == "Delete Records":
    st.header("Delete Records")
    st.warning("Deletion is permanent. Related feed records are also deleted when a cattle record is removed.")
    cattle_tab, feed_tab = st.tabs(["Delete Cattle", "Delete Feed Record"])

    with cattle_tab:
        try:
            rows = load_cattle(selected_db)
            if not rows:
                st.info("No cattle records available to delete.")
            else:
                options = {f'{r["tag_number"]} (ID: {r["cattle_id"]})': r for r in rows}
                selected_label = st.selectbox("Select cattle to delete", list(options.keys()))
                selected = options[selected_label]
                st.write("Selected record:", selected)
                confirm = st.checkbox(
                    f"I confirm deletion of cattle {selected['tag_number']} and its related feed records.",
                    key="confirm_delete_cattle",
                )
                if st.button("Delete Cattle", type="primary", disabled=not confirm):
                    ph = get_placeholder(selected_db)
                    run_write(selected_db, f"DELETE FROM cattle WHERE cattle_id={ph}",
                              (selected["cattle_id"],))
                    st.success(f"Cattle {selected['tag_number']} deleted successfully.")
                    st.rerun()
        except Exception as exc:
            show_error(exc)

    with feed_tab:
        try:
            rows = fetch_all(
                selected_db,
                """SELECT f.feed_id, c.tag_number, f.feed_type, f.quantity_kg,
                          f.feeding_date, f.cost_inr, f.notes
                   FROM feed_records f JOIN cattle c ON c.cattle_id=f.cattle_id
                   ORDER BY f.feed_id"""
            )
            if not rows:
                st.info("No feed records available to delete.")
            else:
                options = {f'Feed ID {r["feed_id"]} - {r["tag_number"]} - {r["feed_type"]}': r
                           for r in rows}
                selected_label = st.selectbox("Select feed record to delete", list(options.keys()))
                selected = options[selected_label]
                st.write("Selected record:", selected)
                confirm = st.checkbox("I confirm deletion of this feed record.", key="confirm_delete_feed")
                if st.button("Delete Feed Record", type="primary", disabled=not confirm):
                    ph = get_placeholder(selected_db)
                    run_write(selected_db, f"DELETE FROM feed_records WHERE feed_id={ph}",
                              (selected["feed_id"],))
                    st.success(f"Feed record {selected['feed_id']} deleted successfully.")
                    st.rerun()
        except Exception as exc:
            show_error(exc)

st.divider()
st.caption("DairySync | MCA Python Programming | Streamlit + Python DB-API")
