"""
Configurações da API GENIOS → Datasul
"""
import os

# ─── Banco de Dados Firebird ───────────────────────────────────────────────────
DB_HOST     = os.getenv("FB_HOST",     "localhost")
DB_PORT     = int(os.getenv("FB_PORT", "3050"))
DB_PATH     = os.getenv(
    "FB_PATH",
    r"C:\Users\hgrodrigues\Desktop\GENIOS PROJECT\GENIOS\Dados\Genios.FDB"
)
DB_USER     = os.getenv("FB_USER",     "SYSDBA")
DB_PASSWORD = os.getenv("FB_PASSWORD", "masterkey")
DB_CHARSET  = os.getenv("FB_CHARSET",  "WIN1252")

# ─── API ───────────────────────────────────────────────────────────────────────
API_HOST    = os.getenv("API_HOST",  "0.0.0.0")
API_PORT    = int(os.getenv("API_PORT", "5000"))
API_DEBUG   = os.getenv("API_DEBUG", "false").lower() == "true"

# Chave de API simples para autenticação básica (opcional)
# Defina a variável de ambiente API_KEY para ativar autenticação
API_KEY     = os.getenv("API_KEY", None)

# Paginação padrão
DEFAULT_PAGE_SIZE = 100
MAX_PAGE_SIZE     = 1000
