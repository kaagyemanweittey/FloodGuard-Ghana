import sqlite3


DATABASE_NAME = "floodguard.db"


def get_conn():

    conn = sqlite3.connect(DATABASE_NAME)

    conn.execute("PRAGMA foreign_keys = ON")

    return conn

def create_tables():

    with get_conn() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (

                user_id INTEGER PRIMARY KEY AUTOINCREMENT,

                username TEXT UNIQUE NOT NULL,

                password_hash TEXT NOT NULL,

                role TEXT NOT NULL
                CHECK(role IN ('resident', 'officer', 'admin')),

                created_at TEXT DEFAULT CURRENT_TIMESTAMP

            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS locations (

                location_id INTEGER PRIMARY KEY AUTOINCREMENT,

                location_name TEXT NOT NULL,

                community TEXT NOT NULL,

                description TEXT,

                latitude REAL,

                longitude REAL

            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS drainage_reports (

                report_id INTEGER PRIMARY KEY AUTOINCREMENT,

                user_id INTEGER NOT NULL,

                location_id INTEGER NOT NULL,

                description TEXT NOT NULL,

                severity TEXT NOT NULL
                CHECK(severity IN ('Low', 'Medium', 'High')),

                status TEXT NOT NULL DEFAULT 'Pending'
                CHECK(status IN ('Pending', 'Verified', 'Rejected', 'Resolved')),

                rejection_reason TEXT,

                created_at TEXT DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY(user_id) REFERENCES users(user_id),

                FOREIGN KEY(location_id) REFERENCES locations(location_id)

            )
        """)