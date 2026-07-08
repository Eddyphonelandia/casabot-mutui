import os
import sqlite3
from datetime import date


BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATABASE = os.getenv(
    "DATABASE_PATH",
    os.path.join(BASE_DIR, "casabot.db")
)


def crea_database():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS indicatori (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        data TEXT,
        euribor REAL,
        tasso_mutuo REAL,
        prezzo_mq REAL,
        valore_casa REAL,
        importo_mutuo REAL,
        note TEXT
    )
    """)

    try:
        cursor.execute("ALTER TABLE indicatori ADD COLUMN valore_casa REAL")
    except sqlite3.OperationalError:
        pass

    try:
        cursor.execute("ALTER TABLE indicatori ADD COLUMN importo_mutuo REAL")
    except sqlite3.OperationalError:
        pass

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS profilo_personale (
        id INTEGER PRIMARY KEY,
        valore_casa REAL,
        importo_mutuo REAL,
        tasso_annuo REAL,
        anni INTEGER,
        reddito_mensile REAL
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS preferenze_immobile (
        id INTEGER PRIMARY KEY,
        zona_interesse TEXT,
        prezzo_mq REAL
    )
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS indicatori_mercato (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        data TEXT,
        euribor REAL,
        tasso_mutuo REAL,
        tasso_bce REAL
    )
    """)
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS preferenze_alert (
        id INTEGER PRIMARY KEY,
        soglia INTEGER
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS preferenze_telegram (
        id INTEGER PRIMARY KEY,
        chat_id TEXT
    )
    """)

    conn.commit()
    conn.close()


def salva_dati(data, euribor, tasso_mutuo, prezzo_mq, valore_casa, importo_mutuo, note):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO indicatori 
    (data, euribor, tasso_mutuo, prezzo_mq, valore_casa, importo_mutuo, note)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (data, euribor, tasso_mutuo, prezzo_mq, valore_casa, importo_mutuo, note))

    conn.commit()
    conn.close()


def leggi_dati():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
    SELECT id, data, euribor, tasso_mutuo, prezzo_mq, valore_casa, importo_mutuo, note
    FROM indicatori
    ORDER BY id DESC
    """)

    dati = cursor.fetchall()

    conn.close()

    return dati


def leggi_ultimo_dato():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
    SELECT data, euribor, tasso_mutuo, prezzo_mq, valore_casa, importo_mutuo, note
    FROM indicatori
    ORDER BY id DESC
    LIMIT 1
    """)

    dato = cursor.fetchone()

    conn.close()

    return dato


def salva_profilo_personale(valore_casa, importo_mutuo, tasso_annuo, anni, reddito_mensile):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS profilo_personale (
        id INTEGER PRIMARY KEY,
        valore_casa REAL,
        importo_mutuo REAL,
        tasso_annuo REAL,
        anni INTEGER,
        reddito_mensile REAL
    )
    """)

    cursor.execute("""
    INSERT OR REPLACE INTO profilo_personale
    (id, valore_casa, importo_mutuo, tasso_annuo, anni, reddito_mensile)
    VALUES (1, ?, ?, ?, ?, ?)
    """, (valore_casa, importo_mutuo, tasso_annuo, anni, reddito_mensile))

    conn.commit()
    conn.close()


def leggi_profilo_personale():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS profilo_personale (
        id INTEGER PRIMARY KEY,
        valore_casa REAL,
        importo_mutuo REAL,
        tasso_annuo REAL,
        anni INTEGER,
        reddito_mensile REAL
    )
    """)

    cursor.execute("""
    SELECT valore_casa, importo_mutuo, tasso_annuo, anni, reddito_mensile
    FROM profilo_personale
    WHERE id = 1
    """)

    profilo = cursor.fetchone()

    conn.close()

    return profilo

def aggiorna_tasso_profilo(tasso_annuo):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS profilo_personale (
        id INTEGER PRIMARY KEY,
        valore_casa REAL,
        importo_mutuo REAL,
        tasso_annuo REAL,
        anni INTEGER,
        reddito_mensile REAL
    )
    """)

    cursor.execute("""
    SELECT id
    FROM profilo_personale
    WHERE id = 1
    """)

    profilo = cursor.fetchone()

    if profilo is None:
        conn.close()
        return False

    cursor.execute("""
    UPDATE profilo_personale
    SET tasso_annuo = ?
    WHERE id = 1
    """, (tasso_annuo,))

    conn.commit()
    conn.close()

    return True

def salva_zona_interesse(zona_interesse, prezzo_mq):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS preferenze_immobile (
        id INTEGER PRIMARY KEY,
        zona_interesse TEXT,
        prezzo_mq REAL
    )
    """)

    cursor.execute("""
    INSERT OR REPLACE INTO preferenze_immobile
    (id, zona_interesse, prezzo_mq)
    VALUES (1, ?, ?)
    """, (zona_interesse, prezzo_mq))

    conn.commit()
    conn.close()


def leggi_zona_interesse():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS preferenze_immobile (
        id INTEGER PRIMARY KEY,
        zona_interesse TEXT,
        prezzo_mq REAL
    )
    """)

    cursor.execute("""
    SELECT zona_interesse, prezzo_mq
    FROM preferenze_immobile
    WHERE id = 1
    """)

    zona = cursor.fetchone()

    conn.close()

    return zona


def salva_indicatori_mercato(euribor, tasso_mutuo, tasso_bce):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS indicatori_mercato (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        data TEXT,
        euribor REAL,
        tasso_mutuo REAL,
        tasso_bce REAL
    )
    """)

    data_oggi = date.today().isoformat()

    cursor.execute("""
    INSERT INTO indicatori_mercato
    (data, euribor, tasso_mutuo, tasso_bce)
    VALUES (?, ?, ?, ?)
    """, (data_oggi, euribor, tasso_mutuo, tasso_bce))

    conn.commit()
    conn.close()


def leggi_ultimo_mercato():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS indicatori_mercato (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        data TEXT,
        euribor REAL,
        tasso_mutuo REAL,
        tasso_bce REAL
    )
    """)

    cursor.execute("""
    SELECT data, euribor, tasso_mutuo, tasso_bce
    FROM indicatori_mercato
    ORDER BY id DESC
    LIMIT 1
    """)

    mercato = cursor.fetchone()

    conn.close()

    return mercato
def aggiorna_prezzo_zona(prezzo_mq):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
    SELECT id
    FROM preferenze_immobile
    WHERE id = 1
    """)

    zona = cursor.fetchone()

    if zona is None:
        conn.close()
        return False

    cursor.execute("""
    UPDATE preferenze_immobile
    SET prezzo_mq = ?
    WHERE id = 1
    """, (prezzo_mq,))

    conn.commit()
    conn.close()

    return True

def leggi_storico_mercato(limit=5):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
    SELECT data, euribor, tasso_mutuo, tasso_bce
    FROM indicatori_mercato
    ORDER BY id DESC
    LIMIT ?
    """, (limit,))

    dati = cursor.fetchall()

    conn.close()

    return dati

def leggi_ultimi_due_mercato():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
    SELECT data, euribor, tasso_mutuo, tasso_bce
    FROM indicatori_mercato
    ORDER BY id DESC
    LIMIT 2
    """)

    dati = cursor.fetchall()

    conn.close()

    return dati

def salva_soglia_alert(soglia):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS preferenze_alert (
        id INTEGER PRIMARY KEY,
        soglia INTEGER
    )
    """)

    cursor.execute("""
    INSERT OR REPLACE INTO preferenze_alert
    (id, soglia)
    VALUES (1, ?)
    """, (soglia,))

    conn.commit()
    conn.close()


def leggi_soglia_alert():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS preferenze_alert (
        id INTEGER PRIMARY KEY,
        soglia INTEGER
    )
    """)

    cursor.execute("""
    SELECT soglia
    FROM preferenze_alert
    WHERE id = 1
    """)

    risultato = cursor.fetchone()

    conn.close()

    if risultato is None:
        return None

    return risultato[0]

def salva_chat_id(chat_id):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS preferenze_telegram (
        id INTEGER PRIMARY KEY,
        chat_id TEXT
    )
    """)

    cursor.execute("""
    INSERT OR REPLACE INTO preferenze_telegram
    (id, chat_id)
    VALUES (1, ?)
    """, (str(chat_id),))

    conn.commit()
    conn.close()


def leggi_chat_id():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS preferenze_telegram (
        id INTEGER PRIMARY KEY,
        chat_id TEXT
    )
    """)

    cursor.execute("""
    SELECT chat_id
    FROM preferenze_telegram
    WHERE id = 1
    """)

    risultato = cursor.fetchone()

    conn.close()

    if risultato is None:
        return None

    return risultato[0]