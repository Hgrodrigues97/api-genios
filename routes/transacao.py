"""
Blueprint: /api/transacao
Expõe os dados da tabela TRANSACAO do banco GENIOS para integração com Datasul.

A tabela TRANSACAO é pequena (tabela de domínio), por isso retorna todos
os registros sem paginação por padrão.

Endpoints:
  GET /api/transacao              - Lista todas as transações
  GET /api/transacao/<codigo>     - Retorna uma transação pelo CODTRANSACAO
"""
from flask import Blueprint, request, jsonify
from database import get_connection, query_to_dict_list

transacao_bp = Blueprint("transacao", __name__)

# ─── Colunas da tabela TRANSACAO ──────────────────────────────────────────────
_COLS = """
    CODTRANSACAO,
    DESCRICAO,
    ENTRADASAIDA
"""


# ─── GET /api/transacao ───────────────────────────────────────────────────────
@transacao_bp.route("/transacao", methods=["GET"])
def listar_transacoes():
    """
    Retorna todas as transações cadastradas.
    Por ser uma tabela de domínio (poucos registros), não usa paginação.

    Filtros opcionais:
      - ?entradasaida=E  (E=Entrada, S=Saída)
    """
    params  = []
    filtros = []

    entradasaida = request.args.get("entradasaida")
    if entradasaida:
        filtros.append("UPPER(ENTRADASAIDA) = UPPER(?)")
        params.append(entradasaida.strip())

    where_clause = ("WHERE " + " AND ".join(filtros)) if filtros else ""

    sql = f"""
        SELECT {_COLS}
        FROM TRANSACAO
        {where_clause}
        ORDER BY CODTRANSACAO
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


# ─── GET /api/transacao/<codigo> ─────────────────────────────────────────────
@transacao_bp.route("/transacao/<string:codigo>", methods=["GET"])
def obter_transacao(codigo):
    """
    Retorna uma transação individual pelo seu CODTRANSACAO.
    """
    sql = f"""
        SELECT {_COLS}
        FROM TRANSACAO
        WHERE CODTRANSACAO = ?
    """

    try:
        con = get_connection()
        cur = con.cursor()
        cur.execute(sql, [codigo.strip()])
        rows = query_to_dict_list(cur)
        cur.close()

        if not rows:
            return jsonify({"erro": f"Transação '{codigo}' não encontrada"}), 404

    except Exception as e:
        return jsonify({"erro": "Falha ao consultar banco de dados", "detalhe": str(e)}), 500

    return jsonify({
        "status": "ok",
        "dados":  rows[0],
    })
