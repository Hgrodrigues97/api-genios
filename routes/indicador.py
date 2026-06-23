"""
Blueprint: /api/indicador
Expõe os dados da tabela INDICADOR do banco GENIOS para integração com Datasul.

A tabela INDICADOR identifica a balança/indicador utilizado na pesagem.
É uma tabela de domínio pequena, retornada sem paginação.

Endpoints:
  GET /api/indicador              - Lista todos os indicadores (balanças)
  GET /api/indicador/<codigo>     - Retorna um indicador pelo CODINDICADOR
"""
from flask import Blueprint, request, jsonify
from database import get_connection, query_to_dict_list

indicador_bp = Blueprint("indicador", __name__)

# ─── Colunas da tabela INDICADOR ──────────────────────────────────────────────
_COLS = """
    CODINDICADOR,
    DESCRICAO,
    CODBALANCA,
    STRING
"""


# ─── GET /api/indicador ───────────────────────────────────────────────────────
@indicador_bp.route("/indicador", methods=["GET"])
def listar_indicadores():
    """
    Retorna todos os indicadores (balanças) cadastrados.
    Por ser uma tabela de domínio, não usa paginação por padrão.

    Filtros opcionais:
      - ?descricao=balanca1    (busca parcial, case-insensitive)
      - ?codbalanca=1          (código da balança física)
      - ?codindicador=00000001 (código exato do indicador)
    """
    params  = []
    filtros = []

    descricao    = request.args.get("descricao")
    codbalanca   = request.args.get("codbalanca")
    codindicador = request.args.get("codindicador")

    if descricao:
        filtros.append("UPPER(DESCRICAO) CONTAINING UPPER(?)")
        params.append(descricao.strip())

    if codbalanca:
        try:
            filtros.append("CODBALANCA = ?")
            params.append(int(codbalanca))
        except ValueError:
            return jsonify({"erro": "Parâmetro codbalanca deve ser numérico"}), 400

    if codindicador:
        filtros.append("CODINDICADOR = ?")
        params.append(codindicador.strip())

    where_clause = ("WHERE " + " AND ".join(filtros)) if filtros else ""

    sql = f"""
        SELECT {_COLS}
        FROM INDICADOR
        {where_clause}
        ORDER BY CODINDICADOR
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


# ─── GET /api/indicador/<codigo> ─────────────────────────────────────────────
@indicador_bp.route("/indicador/<string:codigo>", methods=["GET"])
def obter_indicador(codigo):
    """
    Retorna um indicador individual pelo seu CODINDICADOR.
    """
    sql = f"""
        SELECT {_COLS}
        FROM INDICADOR
        WHERE CODINDICADOR = ?
    """

    try:
        con = get_connection()
        cur = con.cursor()
        cur.execute(sql, [codigo.strip()])
        rows = query_to_dict_list(cur)
        cur.close()

        if not rows:
            return jsonify({"erro": f"Indicador '{codigo}' não encontrado"}), 404

    except Exception as e:
        return jsonify({"erro": "Falha ao consultar banco de dados", "detalhe": str(e)}), 500

    return jsonify({
        "status": "ok",
        "dados":  rows[0],
    })
