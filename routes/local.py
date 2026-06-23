"""
Blueprint: /api/local
Expõe os dados da tabela LOCAL do banco GENIOS para integração com Datasul.

A tabela LOCAL é pequena (tabela de domínio), por isso retorna todos
os registros sem paginação por padrão.

Endpoints:
  GET /api/local              - Lista todos os locais (pontos de carga/descarga)
  GET /api/local/<codigo>     - Retorna um local pelo CODLOCAL
"""
from flask import Blueprint, request, jsonify
from database import get_connection, query_to_dict_list

local_bp = Blueprint("local", __name__)

# ─── Colunas da tabela LOCAL ──────────────────────────────────────────────────
_COLS = """
    CODLOCAL,
    DESCRICAO
"""


# ─── GET /api/local ───────────────────────────────────────────────────────────
@local_bp.route("/local", methods=["GET"])
def listar_locais():
    """
    Retorna todos os locais cadastrados (pontos de carga/descarga).
    Por ser uma tabela de domínio, não usa paginação por padrão.

    Filtros opcionais:
      - ?descricao=graneleiro   (busca parcial, case-insensitive)
      - ?codlocal=00000001      (código exato)
    """
    params  = []
    filtros = []

    descricao = request.args.get("descricao")
    codlocal  = request.args.get("codlocal")

    if descricao:
        filtros.append("UPPER(DESCRICAO) CONTAINING UPPER(?)")
        params.append(descricao.strip())

    if codlocal:
        filtros.append("CODLOCAL = ?")
        params.append(codlocal.strip())

    where_clause = ("WHERE " + " AND ".join(filtros)) if filtros else ""

    sql = f"""
        SELECT {_COLS}
        FROM LOCAL
        {where_clause}
        ORDER BY CODLOCAL
    """

    try:
        con = get_connection()
        cur = con.cursor()
        cur.execute(sql, params)
        dados = query_to_dict_list(cur)
        cur.close()

    except Exception as e:
        return jsonify({"erro": "Falha ao consultar banco de dados", "detalhe": str(e)}), 500

    return jsonify({
        "status": "ok",
        "total":  len(dados),
        "dados":  dados,
    })


# ─── GET /api/local/<codigo> ──────────────────────────────────────────────────
@local_bp.route("/local/<string:codigo>", methods=["GET"])
def obter_local(codigo):
    """
    Retorna um local individual pelo seu CODLOCAL.
    """
    sql = f"""
        SELECT {_COLS}
        FROM LOCAL
        WHERE CODLOCAL = ?
    """

    try:
        con = get_connection()
        cur = con.cursor()
        cur.execute(sql, [codigo.strip()])
        rows = query_to_dict_list(cur)
        cur.close()

        if not rows:
            return jsonify({"erro": f"Local '{codigo}' não encontrado"}), 404

    except Exception as e:
        return jsonify({"erro": "Falha ao consultar banco de dados", "detalhe": str(e)}), 500

    return jsonify({
        "status": "ok",
        "dados":  rows[0],
    })
