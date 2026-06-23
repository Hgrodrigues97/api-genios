"""
Blueprint: /api/produto
Expõe os dados da tabela PRODUTO do banco GENIOS para integração com Datasul.

Endpoints:
  GET /api/produto              - Lista produtos (paginação + filtros)
  GET /api/produto/<codigo>     - Retorna um produto pelo CODPRODUTO
"""
from flask import Blueprint, request, jsonify
from database import get_connection, query_to_dict_list

produto_bp = Blueprint("produto", __name__)

# ─── Colunas da tabela PRODUTO ────────────────────────────────────────────────
_COLS = """
    CODPRODUTO,
    DESCRICAO,
    UNIDADE,
    CODTIPOTARA,
    PESOUNIDADE,
    VRUNIDADE,
    FATORCONVERSAO
"""


# ─── GET /api/produto ─────────────────────────────────────────────────────────
@produto_bp.route("/produto", methods=["GET"])
def listar_produtos():
    """
    Retorna lista de produtos em JSON com suporte a:
      - Paginação:        ?page=1&page_size=100
      - Filtro descrição: ?descricao=soja   (busca parcial, case-insensitive)
      - Filtro unidade:   ?unidade=KG
      - Filtro código:    ?codproduto=00000001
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

    descricao  = request.args.get("descricao")
    unidade    = request.args.get("unidade")
    codproduto = request.args.get("codproduto")

    if descricao:
        filtros.append("UPPER(DESCRICAO) CONTAINING UPPER(?)")
        params.append(descricao.strip())

    if unidade:
        filtros.append("UPPER(UNIDADE) = UPPER(?)")
        params.append(unidade.strip())

    if codproduto:
        filtros.append("CODPRODUTO = ?")
        params.append(codproduto.strip())

    where_clause = ("WHERE " + " AND ".join(filtros)) if filtros else ""

    sql_data = f"""
        SELECT {_COLS}
        FROM PRODUTO
        {where_clause}
        ORDER BY CODPRODUTO
        ROWS {row_start} TO {row_end}
    """
    sql_count = f"SELECT COUNT(*) FROM PRODUTO {where_clause}"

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


# ─── GET /api/produto/<codigo> ────────────────────────────────────────────────
@produto_bp.route("/produto/<string:codigo>", methods=["GET"])
def obter_produto(codigo):
    """
    Retorna um produto individual pelo seu CODPRODUTO.
    """
    sql = f"""
        SELECT {_COLS}
        FROM PRODUTO
        WHERE CODPRODUTO = ?
    """

    try:
        con = get_connection()
        cur = con.cursor()

        cur.execute(sql, [codigo.strip()])
        rows = query_to_dict_list(cur)
        cur.close()

        if not rows:
            return jsonify({"erro": f"Produto '{codigo}' não encontrado"}), 404

    except Exception as e:
        return jsonify({"erro": "Falha ao consultar banco de dados", "detalhe": str(e)}), 500

    return jsonify({
        "status": "ok",
        "dados":  rows[0],
    })
