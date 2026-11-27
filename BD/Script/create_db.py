import sqlite3
from pathlib import Path

DATABASE = Path(__file__).resolve().parent.parent / "diplomaatique_database.db"


def create_db():
    try:
        conn = sqlite3.connect(DATABASE)
        cur  = conn.cursor()

        cur.execute("""
            CREATE TABLE IF NOT EXISTS Arretes (
                id_raa        TEXT PRIMARY KEY,
                prefecture    VARCHAR(200),
                date          DATE,
                titre         VARCHAR(500),
                cheminPDF     TEXT,
                texte_complet TEXT
            )
        """)

        # Index pour accélérer les recherches et les filtres
        cur.execute("CREATE INDEX IF NOT EXISTS idx_prefecture ON Arretes(prefecture)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_date       ON Arretes(date)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_titre      ON Arretes(titre)")

        conn.commit()
        print(f"Base de données prête : {DATABASE}")

    except sqlite3.Error as e:
        print(f"Erreur SQLite : {e}")
    finally:
        cur.close()
        conn.close()