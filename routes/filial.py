"""
Blueprint: /api/filial
Expõe os dados da tabela FILIAL do banco GENIOS para integração com Datasul.

A tabela FILIAL normalmente possui apenas 1 registro (dados da empresa).
Útil para cabeçalho de documentos gerados no Datasul.

Endpoints:
  GET /api/filial              - Lista todas as filiais
  GET /api/filial/<codigo>     - Retorna uma filial pelo CODFILIAL
"""
from flask import Blueprint, request, jsonify
from database import get_connection, query_to_dict_list

filial_bp = Blueprint("filial", __name__)

# ─── Colunas da tabela FILIAL ─────────────────────────────────────────────────
# Campos sensíveis como CHAVESISTEMA, LIBERACAO, IDPROCESSOR e FLAG são omitidos
_COLS = """
    CODFILIAL,
    NOME,
    NOMEFANTASIA,
    CNPJ,
    INSCRICAOESTADUAL,
    ENDERECO,
    BAIRRO,
    CIDADE,
    UF,
    CEP,
    PAIS,
    FONE,
    FAX,
    EMAIL,
    LIMITE,
    ATIVA
"""


# ─── GET /api/filial ──────────────────────────────────────────────────────────
@filial_bp.route("/filial", methods=["GET"])
def listar_filiais():
    """
    Retorna todas as filiais cadastradas.
    Normalmente retorna apenas 1 registro (a empresa principal).

    Campos sensíveis como CHAVESISTEMA e LIBERACAO são omitidos por segurança.
    """
    sql = f"""
        SELECT {_COLS}
        FROM FILIAL
        ORDER BY CODFILIAL
    """

    try:
        con = get_connection()
        cur = con.cursor()
        cur.execute(sql)
        dados = query_to_dict_list(cur)
        cur.close()

    except Exception as e:
        return jsonify({"erro": "Falha ao consultar banco de dados", "detalhe": str(e)}), 500

    return jsonify({
        "status": "ok",
        "total":  len(dados),
        "dados":  dados,
    })


# ─── GET /api/filial/<codigo> ─────────────────────────────────────────────────
@filial_bp.route("/filial/<string:codigo>", methods=["GET"])
def obter_filial(codigo):
    """
    Retorna uma filial individual pelo seu CODFILIAL.
    """
    sql = f"""
        SELECT {_COLS}
        FROM FILIAL
        WHERE CODFILIAL = ?
    """

    try:
        con = get_connection()
        cur = con.cursor()
        cur.execute(sql, [codigo.strip()])
        rows = query_to_dict_list(cur)
        cur.close()

        if not rows:
            return jsonify({"erro": f"Filial '{codigo}' não encontrada"}), 404

    except Exception as e:
        return jsonify({"erro": "Falha ao consultar banco de dados", "detalhe": str(e)}), 500

    return jsonify({
        "status": "ok",
        "dados":  rows[0],
    })
