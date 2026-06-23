"""
Blueprint: /api/umidade-desconto
Expõe os dados da tabela UMIDADEDESCONTO do banco GENIOS para integração com Datasul.

Tabela de referência para cálculo de descontos por grau de umidade do produto.
Utilizada em pesagens de grãos (soja, milho, etc.) para calcular o peso líquido
ajustado com base na umidade medida.

Endpoints:
  GET /api/umidade-desconto          - Lista toda a tabela de umidade × desconto
  GET /api/umidade-desconto/<codigo> - Retorna uma faixa de umidade pelo CODIGO
"""
from flask import Blueprint, request, jsonify
from database import get_connection, query_to_dict_list

umidade_desconto_bp = Blueprint("umidade_desconto", __name__)

# ─── Colunas da tabela UMIDADEDESCONTO ────────────────────────────────────────
_COLS = """
    CODIGO,
    GRAU,
    COEFICIENTE
"""


# ─── GET /api/umidade-desconto ────────────────────────────────────────────────
@umidade_desconto_bp.route("/umidade-desconto", methods=["GET"])
def listar_umidade_descontos():
    """
    Retorna a tabela completa de descontos por grau de umidade.
    Por ser uma tabela de referência pequena, não usa paginação.

    Filtros opcionais:
      - ?grau_min=12.0   → grau de umidade mínimo (>=)
      - ?grau_max=16.0   → grau de umidade máximo (<=)
    """
    params  = []
    filtros = []

    grau_min = request.args.get("grau_min")
    grau_max = request.args.get("grau_max")

    if grau_min:
        try:
            filtros.append("GRAU >= ?")
            params.append(float(grau_min))
        except ValueError:
            return jsonify({"erro": "Parâmetro grau_min deve ser numérico"}), 400

    if grau_max:
        try:
            filtros.append("GRAU <= ?")
            params.append(float(grau_max))
        except ValueError:
            return jsonify({"erro": "Parâmetro grau_max deve ser numérico"}), 400

    where_clause = ("WHERE " + " AND ".join(filtros)) if filtros else ""

    sql = f"""
        SELECT {_COLS}
        FROM UMIDADEDESCONTO
        {where_clause}
        ORDER BY GRAU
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


# ─── GET /api/umidade-desconto/<codigo> ──────────────────────────────────────
@umidade_desconto_bp.route("/umidade-desconto/<string:codigo>", methods=["GET"])
def obter_umidade_desconto(codigo):
    """
    Retorna uma faixa de umidade/desconto pelo seu CODIGO.
    """
    sql = f"""
        SELECT {_COLS}
        FROM UMIDADEDESCONTO
        WHERE CODIGO = ?
    """

    try:
        con = get_connection()
        cur = con.cursor()
        cur.execute(sql, [codigo.strip()])
        rows = query_to_dict_list(cur)
        cur.close()

        if not rows:
            return jsonify({"erro": f"Faixa de umidade '{codigo}' não encontrada"}), 404

    except Exception as e:
        return jsonify({"erro": "Falha ao consultar banco de dados", "detalhe": str(e)}), 500

    return jsonify({
        "status": "ok",
        "dados":  rows[0],
    })
