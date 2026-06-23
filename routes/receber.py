"""
Blueprint: /api/receber
Expõe os dados financeiros das tabelas RECEBER, RECEBERPARCELA e RECEBERPESAGEM.

RECEBER        → cabeçalho do título a receber
RECEBERPARCELA → parcelas do título (vencimentos e valores)
RECEBERPESAGEM → vínculo entre título e pesagem(ns) que o geraram

Endpoints:
  GET /api/receber                    - Lista títulos a receber (paginação + filtros)
  GET /api/receber/<numero>           - Título individual com parcelas e pesagens
"""
from flask import Blueprint, request, jsonify
from database import get_connection, query_to_dict_list

receber_bp = Blueprint("receber", __name__)

# ─── Colunas da tabela RECEBER ────────────────────────────────────────────────
_COLS_RECEBER = """
    RECEBER,
    EMISSAO,
    CODCLIFOR,
    LOGIN,
    OUTRASRECEITAS,
    NOTAFISCAL,
    CODTNOTA,
    OBS
"""

# ─── Colunas da tabela RECEBERPARCELA ────────────────────────────────────────
_COLS_PARCELA = """
    PARCELA,
    RECEBER,
    VALORORIGINAL,
    VALOR,
    VENCIMENTO,
    STATUS,
    JUROS
"""


# ─── GET /api/receber ─────────────────────────────────────────────────────────
@receber_bp.route("/receber", methods=["GET"])
def listar_receber():
    """
    Retorna lista de títulos a receber com suporte a:
      - Paginação:         ?page=1&page_size=100
      - Filtro emissão:    ?data_ini=2024-01-01&data_fim=2024-12-31
      - Filtro cliente:    ?codclifor=00000001
      - Filtro NF:         ?notafiscal=000001
      - Sincronização:     ?desde=2024-06-01  (alias para data_ini)
    """
    from config import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE

    # ── Paginação ──────────────────────────────────────────────────────────
    try:
        page      = max(1, int(request.args.get("page", 1)))
        page_size = min(MAX_PAGE_SIZE, int(request.args.get("page_size", DEFAULT_PAGE_SIZE)))
    except ValueError:
        return jsonify({"erro": "Parâmetros de paginação inválidos"}), 400

    offset    = (page - 1) * page_size
    row_start = offset + 1
    row_end   = offset + page_size

    # ── Filtros opcionais ──────────────────────────────────────────────────
    params  = []
    filtros = []

    data_ini   = request.args.get("data_ini")
    data_fim   = request.args.get("data_fim")
    codclifor  = request.args.get("codclifor")
    notafiscal = request.args.get("notafiscal")
    desde      = request.args.get("desde")

    if desde and not data_ini:
        data_ini = desde

    if data_ini:
        filtros.append("EMISSAO >= ?")
        params.append(data_ini)

    if data_fim:
        filtros.append("EMISSAO <= ?")
        params.append(data_fim)

    if codclifor:
        filtros.append("CODCLIFOR = ?")
        params.append(codclifor.strip())

    if notafiscal:
        filtros.append("NOTAFISCAL = ?")
        params.append(notafiscal.strip())

    where_clause = ("WHERE " + " AND ".join(filtros)) if filtros else ""

    sql_data = f"""
        SELECT {_COLS_RECEBER}
        FROM RECEBER
        {where_clause}
        ORDER BY EMISSAO DESC, RECEBER DESC
        ROWS {row_start} TO {row_end}
    """
    sql_count = f"SELECT COUNT(*) FROM RECEBER {where_clause}"

    try:
        con = get_connection()
        cur = con.cursor()

        cur.execute(sql_count, params)
        total = cur.fetchone()[0]

        cur.execute(sql_data, params)
        dados = query_to_dict_list(cur)
        cur.close()

    except Exception as e:
        return jsonify({"erro": "Falha ao consultar banco de dados", "detalhe": str(e)}), 500

    return jsonify({
        "status":  "ok",
        "pagina":  page,
        "tamanho": page_size,
        "total":   total,
        "paginas": (total + page_size - 1) // page_size,
        "dados":   dados,
    })


# ─── GET /api/receber/<numero> ────────────────────────────────────────────────
@receber_bp.route("/receber/<string:numero>", methods=["GET"])
def obter_receber(numero):
    """
    Retorna um título a receber individual pelo número RECEBER.
    Inclui as parcelas (RECEBERPARCELA) e as pesagens vinculadas (RECEBERPESAGEM).
    """
    sql = f"""
        SELECT {_COLS_RECEBER}
        FROM RECEBER
        WHERE RECEBER = ?
    """
    sql_parcelas = f"""
        SELECT {_COLS_PARCELA}
        FROM RECEBERPARCELA
        WHERE RECEBER = ?
        ORDER BY PARCELA
    """
    sql_pesagens = """
        SELECT CODIGOPESAGEM, CODCONDICAOPGTO, CODFORMAPGTO
        FROM RECEBERPESAGEM
        WHERE RECEBER = ?
        ORDER BY CODIGOPESAGEM
    """

    try:
        con = get_connection()
        cur = con.cursor()

        cur.execute(sql, [numero.strip()])
        rows = query_to_dict_list(cur)

        if not rows:
            return jsonify({"erro": f"Título a receber '{numero}' não encontrado"}), 404

        titulo = rows[0]

        # Parcelas
        try:
            cur.execute(sql_parcelas, [numero.strip()])
            titulo["parcelas"] = query_to_dict_list(cur)
        except Exception:
            titulo["parcelas"] = []

        # Pesagens vinculadas
        try:
            cur.execute(sql_pesagens, [numero.strip()])
            titulo["pesagens"] = query_to_dict_list(cur)
        except Exception:
            titulo["pesagens"] = []

        cur.close()

    except Exception as e:
        return jsonify({"erro": "Falha ao consultar banco de dados", "detalhe": str(e)}), 500

    return jsonify({
        "status": "ok",
        "dados":  titulo,
    })
