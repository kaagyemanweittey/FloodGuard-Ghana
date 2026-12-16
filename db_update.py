"""Database access and safe schema migration for FloodGuard Ghana."""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).parent / "data" / "floodguard.db"


def utc_now():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def get_connection():
    """Open a SQLite connection and enable foreign-key enforcement."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def _table_exists(connection, table_name):
    row = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
        (table_name,),
    ).fetchone()
    return row is not None


def _create_schema(connection):
    """Create the current schema. Safe to run more than once."""
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL CHECK (role IN ('resident', 'officer', 'admin')),
            is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS locations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            municipality TEXT NOT NULL,
            region TEXT NOT NULL,
            is_synthetic INTEGER NOT NULL DEFAULT 0 CHECK (is_synthetic IN (0, 1))
        );

        CREATE TABLE IF NOT EXISTS issue_types (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))
        );

        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            location_id INTEGER,
            location TEXT NOT NULL,
            issue_type_id INTEGER,
            issue_type TEXT NOT NULL,
            description TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Submitted',
            submitted_by INTEGER,
            created_at TEXT NOT NULL,
            updated_at TEXT,
            legacy_risk_score REAL,
            legacy_risk_level TEXT,
            FOREIGN KEY (location_id) REFERENCES locations(id),
            FOREIGN KEY (issue_type_id) REFERENCES issue_types(id),
            FOREIGN KEY (submitted_by) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS report_photos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id INTEGER NOT NULL,
            file_path TEXT NOT NULL,
            original_filename TEXT,
            mime_type TEXT,
            uploaded_at TEXT NOT NULL,
            FOREIGN KEY (report_id) REFERENCES reports(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS risk_assessments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id INTEGER NOT NULL,
            assessed_by INTEGER,
            rainfall_score REAL NOT NULL CHECK (rainfall_score BETWEEN 0 AND 100),
            drainage_score REAL NOT NULL CHECK (drainage_score BETWEEN 0 AND 100),
            historical_score REAL NOT NULL CHECK (historical_score BETWEEN 0 AND 100),
            geographical_score REAL NOT NULL CHECK (geographical_score BETWEEN 0 AND 100),
            score REAL NOT NULL CHECK (score BETWEEN 0 AND 100),
            level TEXT NOT NULL CHECK (level IN ('Low', 'Moderate', 'High', 'Critical')),
            assessment_notes TEXT,
            source_type TEXT NOT NULL DEFAULT 'officer_assessment',
            created_at TEXT NOT NULL,
            FOREIGN KEY (report_id) REFERENCES reports(id) ON DELETE CASCADE,
            FOREIGN KEY (assessed_by) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS rainfall_observations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            location_id INTEGER,
            observation_date TEXT NOT NULL,
            rainfall_mm REAL NOT NULL CHECK (rainfall_mm >= 0),
            latitude REAL,
            longitude REAL,
            source_product TEXT NOT NULL,
            source_reference TEXT,
            is_synthetic INTEGER NOT NULL DEFAULT 0 CHECK (is_synthetic IN (0, 1)),
            FOREIGN KEY (location_id) REFERENCES locations(id)
        );

        CREATE UNIQUE INDEX IF NOT EXISTS idx_rainfall_observation_identity
        ON rainfall_observations(
            observation_date,
            COALESCE(latitude, -999),
            COALESCE(longitude, -999),
            source_product
        );

        CREATE TABLE IF NOT EXISTS drainage_assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            location_id INTEGER NOT NULL,
            asset_code TEXT NOT NULL UNIQUE,
            description TEXT NOT NULL,
            condition_score REAL CHECK (condition_score BETWEEN 0 AND 100),
            is_synthetic INTEGER NOT NULL DEFAULT 0 CHECK (is_synthetic IN (0, 1)),
            source_label TEXT NOT NULL,
            FOREIGN KEY (location_id) REFERENCES locations(id)
        );

        CREATE TABLE IF NOT EXISTS historical_flood_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            location_id INTEGER NOT NULL,
            event_date TEXT NOT NULL,
            description TEXT NOT NULL,
            severity TEXT NOT NULL CHECK (severity IN ('Low', 'Moderate', 'High', 'Critical')),
            is_synthetic INTEGER NOT NULL DEFAULT 0 CHECK (is_synthetic IN (0, 1)),
            source_label TEXT NOT NULL,
            FOREIGN KEY (location_id) REFERENCES locations(id)
        );

        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id INTEGER,
            recipient_user_id INTEGER,
            message TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Unread',
            created_at TEXT NOT NULL,
            FOREIGN KEY (report_id) REFERENCES reports(id) ON DELETE CASCADE,
            FOREIGN KEY (recipient_user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            action TEXT NOT NULL,
            entity_type TEXT NOT NULL,
            entity_id INTEGER,
            details TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
        """
    )


def _migrate_legacy_reports(connection):
    """Rebuild the original reports table without losing existing records."""
    if not _table_exists(connection, "reports"):
        return

    columns = {
        row["name"]
        for row in connection.execute("PRAGMA table_info(reports)").fetchall()
    }
    # The current schema has already been installed.
    if "legacy_risk_score" in columns and "legacy_risk_level" in columns:
        return

    # The original capstone database had risk_score/risk_level as mandatory
    # report fields. Preserve those values as legacy fields, not new assessments.
    if {"id", "location", "issue_type", "description"}.issubset(columns):
        connection.execute("ALTER TABLE reports RENAME TO reports_old")
        _create_schema(connection)

        old_columns = {
            row["name"]
            for row in connection.execute("PRAGMA table_info(reports_old)").fetchall()
        }
        old_score = "risk_score" if "risk_score" in old_columns else "NULL"
        old_level = "risk_level" if "risk_level" in old_columns else "NULL"
        old_status = "status" if "status" in old_columns else "'Submitted'"
        if "created_at" in old_columns:
            created_expression = "COALESCE(created_at, ?)"
            parameters = (utc_now(),)
        else:
            created_expression = "?"
            parameters = (utc_now(),)

        sql = f"""
            INSERT INTO reports (
                id, location, issue_type, description, status,
                created_at, legacy_risk_score, legacy_risk_level
            )
            SELECT id, location, issue_type, description,
                   COALESCE({old_status}, 'Submitted'),
                   {created_expression}, {old_score}, {old_level}
            FROM reports_old
        """
        connection.execute(sql, parameters)
        connection.execute("DROP TABLE reports_old")


def initialise_database():
    """Create tables and migrate the original prototype database safely."""
    with get_connection() as connection:
        _migrate_legacy_reports(connection)
        _create_schema(connection)


def save_report(location, issue_type, description, submitted_by=None):
    """Save a resident report. Risk scores are deliberately not accepted here."""
    location = location.strip()
    description = description.strip()
    if not location or not description:
        raise ValueError("Location and description are required.")

    with get_connection() as connection:
        row = connection.execute(
            "SELECT id FROM locations WHERE name = ?", (location,)
        ).fetchone()
        location_id = row["id"] if row else None
        issue = connection.execute(
            "SELECT id FROM issue_types WHERE name = ?", (issue_type,)
        ).fetchone()
        issue_type_id = issue["id"] if issue else None
        cursor = connection.execute(
            """INSERT INTO reports
               (location_id, location, issue_type_id, issue_type,
                description, submitted_by, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (location_id, location, issue_type_id, issue_type,
             description, submitted_by, utc_now()),
        )
        return cursor.lastrowid


def get_reports():
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM reports ORDER BY id DESC"
        ).fetchall()
    return [dict(row) for row in rows]
