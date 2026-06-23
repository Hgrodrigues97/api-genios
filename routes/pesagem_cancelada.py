"""
Blueprint: /api/pesagem-cancelada
Expõe os dados da tabela PESAGEMCANCELADA do banco GENIOS para integração com Datasul.

Útil para reconciliação contábil — lista pesagens que foram canceladas,
com a data, hora, motivo e o operador que efetuou o cancelamento.

Endpoints:
  GET /api/pesagem-cancelada              - Lista pesagens canceladas (paginação + filtros)
  GET /api/pesagem-cancelada/<codigo>     - Retorna o cancelamento de uma pesagem pelo CODIGOPESAGEM
"""
from flask import Blueprint, request, jsonify
from database import get_connection, query_to_dict_list

pesagem_cancelada_bp = Blueprint("pesagem_cancelada", __name__)

# ─── Colunas da tabela PESAGEMCANCELADA ───────────────────────────────────────
_COLS = """
    CODIGOPESAGEM,
    DATACANC,
    HORACANC,
    DESCRICAO,
    LOGIN
"""


# ─── GET /api/pesagem-cancelada ───────────────────────────────────────────────
@pesagem_cancelada_bp.route("/pesagem-cancelada", methods=["GET"])
def listar_pesagens_canceladas():
    """
    Retorna lista de pesagens canceladas com suporte a:
      - Paginação:          ?page=1&page_size=100
      - Filtro data canc:   ?data_ini=2024-01-01&data_fim=2024-12-31
      - Filtro operador:    ?login=ADMIN
      - Filtro pesagem:     ?codigopesagem=00015234
      - Sincronização:      ?desde=2024-06-01  (alias para data_ini)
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
    login         = request.args.get("login")
    codigopesagem = request.args.get("codigopesagem")
    desde         = request.args.get("desde")

    if desde and not data_ini:
        data_ini = desde

    if data_ini:
        filtros.append("DATACANC >= ?")
        params.append(data_ini)

    if data_fim:
        filtros.append("DATACANC <= ?")
        params.append(data_fim)

    if login:
        filtros.append("UPPER(LOGIN) = UPPER(?)")
        params.append(login.strip())

    if codigopesagem:
        filtros.append("CODIGOPESAGEM = ?")
        params.append(codigopesagem.strip())

    where_clause = ("WHERE " + " AND ".join(filtros)) if filtros else ""

    sql_data = f"""
        SELECT {_COLS}
        FROM PESAGEMCANCELADA
        {where_clause}
        ORDER BY DATACANC DESC, HORACANC DESC
        ROWS {row_start} TO {row_end}
    """
    sql_count = f"SELECT COUNT(*) FROM PESAGEMCANCELADA {where_clause}"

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


# ─── GET /api/pesagem-cancelada/<codigo> ─────────────────────────────────────
@pesagem_cancelada_bp.route("/pesagem-cancelada/<string:codigo>", methods=["GET"])
def obter_pesagem_cancelada(codigo):
    """
    Retorna os dados de cancelamento de uma pesagem pelo CODIGOPESAGEM.
    Inclui também os dados originais da pesagem (JOIN com PESAGEM), se existirem.
    """
    sql = f"""
        SELECT {_COLS}
        FROM PESAGEMCANCELADA
        WHERE CODIGOPESAGEM = ?
    """
    # Tenta trazer também os dados originais da pesagem
    sql_pesagem = """
        SELECT CODIGOPESAGEM, DATAENTRADA, HORAENTRADA, DATASAIDA, HORASAIDA,
               CODPRODUTO, CODCLIFOR, CODTRANSPORTADORA, CODMOTORISTA,
               PESOENTRADA, PESOSAIDA, PESOLIQUIDO, STATUS
        FROM PESAGEM
        WHERE CODIGOPESAGEM = ?
    """

    try:
        con = get_connection()
        cur = con.cursor()

        cur.execute(sql, [codigo.strip()])
        rows = query_to_dict_list(cur)

        if not rows:
            return jsonify({"erro": f"Cancelamento da pesagem '{codigo}' não encontrado"}), 404

        cancelamento = rows[0]

        # Dados originais da pesagem (pode não existir mais)
        try:
            cur.execute(sql_pesagem, [codigo.strip()])
            pesagem_rows = query_to_dict_list(cur)
            cancelamento["pesagem_original"] = pesagem_rows[0] if pesagem_rows else None
        except Exception:
            cancelamento["pesagem_original"] = None

        cur.close()

    except Exception as e:
        return jsonify({"erro": "Falha ao consultar banco de dados", "detalhe": str(e)}), 500

    return jsonify({
        "status": "ok",
        "dados":  cancelamento,
    })
