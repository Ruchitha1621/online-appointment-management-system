

import sqlite3

DATABASE = "appointments.db"


def get_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def create_table():
    conn = get_connection()

    # Check whether appointments table exists
    table = conn.execute("""
        SELECT name FROM sqlite_master
        WHERE type='table' AND name='appointments'
    """).fetchone()

    if not table:
        conn.execute("""
            CREATE TABLE appointments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL,
                phone TEXT NOT NULL,
                service TEXT NOT NULL,
                event_date TEXT NOT NULL,
                event_time TEXT NOT NULL,
                venue TEXT NOT NULL,
                notes TEXT,
                UNIQUE(service, event_date)
            )
        """)

    else:
        indexes = conn.execute(
            "PRAGMA index_list(appointments)"
        ).fetchall()

        has_date_only = False
        has_composite = False

        for index in indexes:
            if index["unique"]:
                columns = conn.execute(
                    f"PRAGMA index_info('{index['name']}')"
                ).fetchall()

                names = [col["name"] for col in columns]

                if names == ["event_date"]:
                    has_date_only = True

                if names == ["service", "event_date"]:
                    has_composite = True

        # Migrate old database if necessary
        if has_date_only and not has_composite:

            conn.execute("""
                CREATE TABLE appointments_new (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    customer_name TEXT NOT NULL,
                    phone TEXT NOT NULL,
                    service TEXT NOT NULL,
                    event_date TEXT NOT NULL,
                    event_time TEXT NOT NULL,
                    venue TEXT NOT NULL,
                    notes TEXT,
                    UNIQUE(service, event_date)
                )
            """)

            conn.execute("""
                INSERT OR IGNORE INTO appointments_new
                (id, customer_name, phone, service,
                 event_date, event_time, venue, notes)
                SELECT id, customer_name, phone, service,
                       event_date, event_time, venue, notes
                FROM appointments
            """)

            conn.execute("DROP TABLE appointments")

            conn.execute("""
                ALTER TABLE appointments_new
                RENAME TO appointments
            """)

        # Add status column for admin approval
    columns = conn.execute(
        "PRAGMA table_info(appointments)"
    ).fetchall()

    column_names = [column["name"] for column in columns]

    if "status" not in column_names:
        conn.execute("""
            ALTER TABLE appointments
            ADD COLUMN status TEXT NOT NULL DEFAULT 'Pending'
        """)

    conn.commit()
    conn.close()

if __name__ == "__main__":
    create_table()
    print("Appointment database created successfully!")

