"""
Blueprint: /api/ocorrencia
Expõe os dados de ocorrências vinculadas a pesagens (OCORPESAGEM + OCORRENCIA).

OCORPESAGEM  → tabela de vínculo entre pesagem e ocorrência
OCORRENCIA   → dados detalhados da ocorrência (data, hora, peso, status, foto, evento)

Endpoints:
  GET /api/ocorrencia                       - Lista ocorrências com filtros
  GET /api/ocorrencia/<codocorrencia>       - Retorna uma ocorrência individual
  GET /api/pesagem/<codigopesagem>/ocorrencias - Ocorrências de uma pesagem específica
"""
from flask import Blueprint, request, jsonify
from database import get_connection, query_to_dict_list

ocorrencia_bp = Blueprint("ocorrencia", __name__)

# ─── Colunas das tabelas ──────────────────────────────────────────────────────
_COLS_OCORRENCIA = """
    O.CODOCORRENCIA,
    O.DATAOCOR,
    O.HORAOCOR,
    O.PESO,
    O.STATUS,
    O.CODEVENTO,
    OP.CODIGOPESAGEM
"""

_COLS_OCORRENCIA_SIMPLES = """
    CODOCORRENCIA,
    DATAOCOR,
    HORAOCOR,
    PESO,
    STATUS,
    CODEVENTO
"""


# ─── GET /api/ocorrencia ──────────────────────────────────────────────────────
@ocorrencia_bp.route("/ocorrencia", methods=["GET"])
def listar_ocorrencias():
    """
    Retorna lista de ocorrências (com a pesagem vinculada) suportando:
      - Paginação:           ?page=1&page_size=100
      - Filtro data:         ?data_ini=2024-01-01&data_fim=2024-12-31
      - Filtro status:       ?status=0
      - Filtro pesagem:      ?codigopesagem=00015234
      - Sincronização:       ?desde=2024-06-01  (alias para data_ini)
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

    data_ini      = request.args.get("data_ini")
    data_fim      = request.args.get("data_fim")
    status        = request.args.get("status")
    codigopesagem = request.args.get("codigopesagem")
    desde         = request.args.get("desde")

    if desde and not data_ini:
        data_ini = desde

    if data_ini:
        filtros.append("O.DATAOCOR >= ?")
        params.append(data_ini)

    if data_fim:
        filtros.append("O.DATAOCOR <= ?")
        params.append(data_fim)

    if status is not None:
        try:
            filtros.append("O.STATUS = ?")
            params.append(int(status))
        except ValueError:
            return jsonify({"erro": "Parâmetro status deve ser numérico"}), 400

    if codigopesagem:
        filtros.append("OP.CODIGOPESAGEM = ?")
        params.append(codigopesagem.strip())

    where_clause = ("WHERE " + " AND ".join(filtros)) if filtros else ""

    sql_data = f"""
        SELECT {_COLS_OCORRENCIA}
        FROM OCORRENCIA O
        LEFT JOIN OCORPESAGEM OP ON O.CODOCORRENCIA = OP.CODOCORRENCIA
        {where_clause}
        ORDER BY O.DATAOCOR DESC, O.HORAOCOR DESC
        ROWS {row_start} TO {row_end}
    """
    sql_count = f"""
        SELECT COUNT(*)
        FROM OCORRENCIA O
        LEFT JOIN OCORPESAGEM OP ON O.CODOCORRENCIA = OP.CODOCORRENCIA
        {where_clause}
    """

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


# ─── GET /api/ocorrencia/<codocorrencia> ─────────────────────────────────────
@ocorrencia_bp.route("/ocorrencia/<string:codigo>", methods=["GET"])
def obter_ocorrencia(codigo):
    """
    Retorna uma ocorrência individual pelo seu CODOCORRENCIA.
    Inclui a pesagem vinculada (se houver).
    """
    sql = f"""
        SELECT {_COLS_OCORRENCIA_SIMPLES}
        FROM OCORRENCIA
        WHERE CODOCORRENCIA = ?
    """
    sql_pesagem_vinc = """
        SELECT CODIGOPESAGEM FROM OCORPESAGEM WHERE CODOCORRENCIA = ?
    """

    try:
        con = get_connection()
        cur = con.cursor()

        cur.execute(sql, [codigo.strip()])
        rows = query_to_dict_list(cur)

        if not rows:
            return jsonify({"erro": f"Ocorrência '{codigo}' não encontrada"}), 404

        ocorrencia = rows[0]

        try:
            cur.execute(sql_pesagem_vinc, [codigo.strip()])
            vinc = query_to_dict_list(cur)
            ocorrencia["pesagens_vinculadas"] = [r["codigopesagem"] for r in vinc]
        except Exception:
            ocorrencia["pesagens_vinculadas"] = []

        cur.close()

    except Exception as e:
        return jsonify({"erro": "Falha ao consultar banco de dados", "detalhe": str(e)}), 500

    return jsonify({
        "status": "ok",
        "dados":  ocorrencia,
    })


# ─── GET /api/pesagem/<codigopesagem>/ocorrencias ────────────────────────────
@ocorrencia_bp.route("/pesagem/<string:codigopesagem>/ocorrencias", methods=["GET"])
def ocorrencias_da_pesagem(codigopesagem):
    """
    Retorna todas as ocorrências vinculadas a uma pesagem específica.
    """
    sql = f"""
        SELECT {_COLS_OCORRENCIA_SIMPLES}
        FROM OCORRENCIA O
        JOIN OCORPESAGEM OP ON O.CODOCORRENCIA = OP.CODOCORRENCIA
        WHERE OP.CODIGOPESAGEM = ?
        ORDER BY O.DATAOCOR DESC, O.HORAOCOR DESC
    """

    try:
        con = get_connection()
        cur = con.cursor()
        cur.execute(sql, [codigopesagem.strip()])
        dados = query_to_dict_list(cur)
        cur.close()

    except Exception as e:
        return jsonify({"erro": "Falha ao consultar banco de dados", "detalhe": str(e)}), 500

    return jsonify({
        "status":       "ok",
        "codigopesagem": codigopesagem,
        "total":         len(dados),
        "dados":         dados,
    })
