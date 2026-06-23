"""
Blueprint: /api/pesagem
Expõe os dados da tabela PESAGEM do banco GENIOS para integração com Datasul.

Endpoints:
  GET /api/pesagem            - Lista pesagens (paginação, filtros de data e status)
  GET /api/pesagem/<codigo>   - Retorna uma pesagem pelo CODIGOPESAGEM
"""
from flask import Blueprint, request, jsonify
from database import get_connection, query_to_dict_list

pesagem_bp = Blueprint("pesagem", __name__)

# ─── Colunas da tabela PESAGEM (38 colunas) ──────────────────────────────────
_COLS = """
    CODIGOPESAGEM,
    DATAENTRADA,
    HORAENTRADA,
    DATASAIDA,
    HORASAIDA,
    CODPRODUTO,
    CODINDICADOR,
    CODFILIAL,
    LOGIN,
    STATUS,
    PESOENTRADA,
    PESOSAIDA,
    PESOLIQUIDO,
    PESOUNIDADE,
    VRUNIDADE,
    UNIDADE,
    CODTRANSACAO,
    CODCLIFOR,
    CODMOTORISTA,
    CODTRANSPORTADORA,
    PCLETRA,
    PCNUMERO,
    PRLETRA,
    PRNUMERO,
    CODLOCAL,
    OBS,
    FOTOSAIDA,
    FOTOENTRADA,
    UMIDADEGRAU,
    UMIDADE,
    DESCONTO1,
    DESCONTO2,
    DESCONTO3,
    DESCONTO4,
    DESCONTO5,
    TAG,
    NOTAFISCAL,
    NOTAFISCALPESO
"""

# ─── GET /api/pesagem ────────────────────────────────────────────────────────
@pesagem_bp.route("/pesagem", methods=["GET"])
def listar_pesagens():
    """
    Retorna lista de pesagens em JSON com suporte a:
      - Paginação:  ?page=1&page_size=100
      - Filtro data entrada: ?data_ini=2024-01-01&data_fim=2024-12-31
      - Filtro status: ?status=0  (0=aberta, 1=fechada, 2=cancelada)
      - Filtro cliente/fornecedor: ?codclifor=00000001
      - Somente novos (para sincronização incremental): ?desde=2024-06-01
    """
    from config import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE

    # ── Paginação ──────────────────────────────────────────────────────────
    try:
        page      = max(1, int(request.args.get("page", 1)))
        page_size = min(MAX_PAGE_SIZE, int(request.args.get("page_size", DEFAULT_PAGE_SIZE)))
    except ValueError:
        return jsonify({"erro": "Parâmetros de paginação inválidos"}), 400

    offset = (page - 1) * page_size

    # ── Filtros opcionais ──────────────────────────────────────────────────
    params = []
    filtros = []

    data_ini  = request.args.get("data_ini")
    data_fim  = request.args.get("data_fim")
    status    = request.args.get("status")
    codclifor = request.args.get("codclifor")
    desde     = request.args.get("desde")          # alias para data_ini simples

    if desde and not data_ini:
        data_ini = desde

    if data_ini:
        filtros.append("DATAENTRADA >= ?")
        params.append(data_ini)

    if data_fim:
        filtros.append("DATAENTRADA <= ?")
        params.append(data_fim)

    if status is not None:
        try:
            filtros.append("STATUS = ?")
            params.append(int(status))
        except ValueError:
            return jsonify({"erro": "Parâmetro status deve ser numérico"}), 400

    if codclifor:
        filtros.append("CODCLIFOR = ?")
        params.append(codclifor.strip())

    where_clause = ("WHERE " + " AND ".join(filtros)) if filtros else ""

    # ── Query com paginação (ROWS ... TO ...) ─────────────────────────────
    row_start = offset + 1
    row_end   = offset + page_size

    sql_data = f"""
        SELECT {_COLS}
        FROM PESAGEM
        {where_clause}
        ORDER BY DATAENTRADA DESC, CODIGOPESAGEM DESC
        ROWS {row_start} TO {row_end}
    """

    sql_count = f"SELECT COUNT(*) FROM PESAGEM {where_clause}"

    try:
        con = get_connection()
        cur = con.cursor()

        # Total de registros
        cur.execute(sql_count, params)
        total = cur.fetchone()[0]

        # Dados da página
        cur.execute(sql_data, params)
        dados = query_to_dict_list(cur)
        cur.close()

    except Exception as e:
        return jsonify({"erro": "Falha ao consultar banco de dados", "detalhe": str(e)}), 500

    return jsonify({
        "status":    "ok",
        "pagina":    page,
        "tamanho":   page_size,
        "total":     total,
        "paginas":   (total + page_size - 1) // page_size,
        "dados":     dados
    })


# ─── GET /api/pesagem/<codigo> ───────────────────────────────────────────────
@pesagem_bp.route("/pesagem/<string:codigo>", methods=["GET"])
def obter_pesagem(codigo):
    """
    Retorna uma pesagem individual pelo seu CODIGOPESAGEM.
    Inclui também as notas fiscais e eixos vinculados.
    """
    sql = f"""
        SELECT {_COLS}
        FROM PESAGEM
        WHERE CODIGOPESAGEM = ?
    """
    sql_notas = """
        SELECT NUMERONF, CODTNOTA, QTDENOTA, TOTALNOTA, FRETE, CODCLIFOR
        FROM PESAGEMNOTA
        WHERE CODIGOPESAGEM = ?
        ORDER BY NUMERONF
    """
    sql_eixos = """
        SELECT CODIGO, E1, E2, E3, E4, E5, EPBT, TIPOVEICULO
        FROM PESAGEMEIXO
        WHERE PESAGEM = ?
        ORDER BY CODIGO
    """

    try:
        con = get_connection()
        cur = con.cursor()

        cur.execute(sql, [codigo.strip()])
        rows = query_to_dict_list(cur)

        if not rows:
            return jsonify({"erro": f"Pesagem '{codigo}' não encontrada"}), 404

        pesagem = rows[0]

        # Notas Fiscais vinculadas
        cur.execute(sql_notas, [codigo.strip()])
        pesagem["notas_fiscais"] = query_to_dict_list(cur)

        # Eixos do veículo
        cur.execute(sql_eixos, [codigo.strip()])
        pesagem["eixos"] = query_to_dict_list(cur)

        cur.close()

    except Exception as e:
        return jsonify({"erro": "Falha ao consultar banco de dados", "detalhe": str(e)}), 500

    return jsonify({
        "status": "ok",
        "dados":  pesagem
    })
