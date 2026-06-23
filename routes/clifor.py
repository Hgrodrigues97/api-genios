"""
Blueprint: /api/clifor
Expõe os dados da tabela CLIENTEFORNECEDOR do banco GENIOS para integração com Datasul.

Endpoints:
  GET /api/clifor              - Lista clientes/fornecedores (paginação + filtros)
  GET /api/clifor/<codigo>     - Retorna um cliente/fornecedor pelo CODCLIFOR
"""
from flask import Blueprint, request, jsonify
from database import get_connection, query_to_dict_list

clifor_bp = Blueprint("clifor", __name__)

# ─── Colunas da tabela CLIENTEFORNECEDOR ─────────────────────────────────────
_COLS = """
    CODCLIFOR,
    NOME,
    NOMEFANTASIA,
    CNPJ,
    INSCRICAOESTADUAL,
    CODTIPOPESSOA,
    CIC,
    RG,
    ORGAOEMISSOR,
    DATAEMISSAORG,
    DATANASCIMENTO,
    ENDERECO,
    BAIRRO,
    CIDADE,
    UF,
    CEP,
    PAIS,
    FONE,
    FAX,
    EMAIL,
    ENDECOCOB,
    BAIRROCOB,
    CIDADECOB,
    UFCOB,
    CEPCOB,
    UTILIZACREDITO
"""


# ─── GET /api/clifor ──────────────────────────────────────────────────────────
@clifor_bp.route("/clifor", methods=["GET"])
def listar_clifor():
    """
    Retorna lista de clientes/fornecedores em JSON com suporte a:
      - Paginação:      ?page=1&page_size=100
      - Filtro nome:    ?nome=joao        (busca parcial, case-insensitive)
      - Filtro CNPJ:    ?cnpj=00000000000000  (exato)
      - Filtro CIC:     ?cic=00000000000      (CPF, exato)
      - Filtro código:  ?codclifor=00000001   (exato)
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

    nome      = request.args.get("nome")
    cnpj      = request.args.get("cnpj")
    cic       = request.args.get("cic")
    codclifor = request.args.get("codclifor")

    if nome:
        filtros.append("UPPER(NOME) CONTAINING UPPER(?)")
        params.append(nome.strip())

    if cnpj:
        filtros.append("CNPJ = ?")
        params.append(cnpj.strip())

    if cic:
        filtros.append("CIC = ?")
        params.append(cic.strip())

    if codclifor:
        filtros.append("CODCLIFOR = ?")
        params.append(codclifor.strip())

    where_clause = ("WHERE " + " AND ".join(filtros)) if filtros else ""

    sql_data = f"""
        SELECT {_COLS}
        FROM CLIENTEFORNECEDOR
        {where_clause}
        ORDER BY CODCLIFOR
        ROWS {row_start} TO {row_end}
    """
    sql_count = f"SELECT COUNT(*) FROM CLIENTEFORNECEDOR {where_clause}"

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


# ─── GET /api/clifor/<codigo> ─────────────────────────────────────────────────
@clifor_bp.route("/clifor/<string:codigo>", methods=["GET"])
def obter_clifor(codigo):
    """
    Retorna um cliente/fornecedor individual pelo seu CODCLIFOR.
    Inclui também os contatos vinculados (CONTACLIFOR).
    """
    sql = f"""
        SELECT {_COLS}
        FROM CLIENTEFORNECEDOR
        WHERE CODCLIFOR = ?
    """
    sql_contatos = """
        SELECT NOME, CARGO, FONE, EMAIL, RAMAL
        FROM CONTACLIFOR
        WHERE CODCLIFOR = ?
        ORDER BY NOME
    """

    try:
        con = get_connection()
        cur = con.cursor()

        cur.execute(sql, [codigo.strip()])
        rows = query_to_dict_list(cur)

        if not rows:
            return jsonify({"erro": f"Cliente/Fornecedor '{codigo}' não encontrado"}), 404

        clifor = rows[0]

        # Contatos vinculados
        try:
            cur.execute(sql_contatos, [codigo.strip()])
            clifor["contatos"] = query_to_dict_list(cur)
        except Exception:
            clifor["contatos"] = []  # Tabela pode não ter dados ou colunas diferentes

        cur.close()

    except Exception as e:
        return jsonify({"erro": "Falha ao consultar banco de dados", "detalhe": str(e)}), 500

    return jsonify({
        "status": "ok",
        "dados":  clifor,
    })
