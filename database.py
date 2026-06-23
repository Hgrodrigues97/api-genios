"""
Módulo de conexão com o banco de dados Firebird (GENIOS).
Gerencia um pool simples de conexões via thread-local storage.
"""
import threading
import firebirdsql
from config import DB_HOST, DB_PORT, DB_PATH, DB_USER, DB_PASSWORD, DB_CHARSET

_local = threading.local()


def get_connection():
    """Retorna (ou cria) uma conexão por thread."""
    con = getattr(_local, "connection", None)
    if con is None:
        _local.connection = _create_connection()
    else:
        # Testa se a conexão ainda está viva com um ping leve
        try:
            cur = con.cursor()
            cur.execute("SELECT 1 FROM RDB$DATABASE")
            cur.close()
        except Exception:
            _local.connection = _create_connection()
    return _local.connection


def _create_connection():
    return firebirdsql.connect(
        host=DB_HOST,
        port=DB_PORT,
        database=DB_PATH,
        user=DB_USER,
        password=DB_PASSWORD,
        charset=DB_CHARSET,
    )


def close_connection():
    """Fecha a conexão da thread atual (útil no teardown do Flask)."""
    con = getattr(_local, "connection", None)
    if con is not None:
        try:
            con.close()
        except Exception:
            pass
    _local.connection = None


def query_to_dict_list(cursor):
    """Converte resultados de cursor em lista de dicionários."""
    cols = [d[0].lower() for d in cursor.description]
    rows = []
    for row in cursor.fetchall():
        item = {}
        for col, val in zip(cols, row):
            # Serializa tipos especiais
            import datetime, decimal
            if isinstance(val, (datetime.date, datetime.time, datetime.datetime)):
                item[col] = val.isoformat()
            elif isinstance(val, decimal.Decimal):
                item[col] = float(val)
            elif isinstance(val, bytes):
                item[col] = val.decode("latin-1", errors="replace")
            elif isinstance(val, str):
                item[col] = val.strip()
            else:
                item[col] = val
        rows.append(item)
    return rows
