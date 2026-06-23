"""
Blueprint: /api/transportadora
Expõe os dados da tabela TRANSPORTADORA do banco GENIOS para integração com Datasul.

Endpoints:
  GET /api/transportadora              - Lista transportadoras (paginação + filtros)
  GET /api/transportadora/<codigo>     - Retorna uma transportadora pelo CODTRANSPORTADORA
"""
from flask import Blueprint, request, jsonify
from database import get_connection, query_to_dict_list

transportadora_bp = Blueprint("transportadora", __name__)

# ─── Colunas da tabela TRANSPORTADORA ────────────────────────────────────────
_COLS = """
    CODTRANSPORTADORA,
    NOME,
    NOMEFANTASIA,
    CNPJ,
    INSCRICAOESTADUAL,
    CODTIPOPESSOA,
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
    ENDERECOCOB,
    BAIRROCOB,
    CIDADECOB,
    UFCOB,
    CEPCOB
"""


# ─── GET /api/transportadora ──────────────────────────────────────────────────
@transportadora_bp.route("/transportadora", methods=["GET"])
def listar_transportadoras():
    """
    Retorna lista de transportadoras em JSON com suporte a:
      - Paginação:   ?page=1&page_size=100
      - Filtro nome: ?nome=transportes  (busca parcial, case-insensitive)
      - Filtro CNPJ: ?cnpj=00000000000000  (exato)
      - Filtro UF:   ?uf=SP
      - Filtro código: ?codtransportadora=00000001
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

    nome              = request.args.get("nome")
    cnpj              = request.args.get("cnpj")
    uf                = request.args.get("uf")
    codtransportadora = request.args.get("codtransportadora")

    if nome:
        filtros.append("UPPER(NOME) CONTAINING UPPER(?)")
        params.append(nome.strip())

    if cnpj:
        filtros.append("CNPJ = ?")
        params.append(cnpj.strip())

    if uf:
        filtros.append("UPPER(UF) = UPPER(?)")
        params.append(uf.strip())

    if codtransportadora:
        filtros.append("CODTRANSPORTADORA = ?")
        params.append(codtransportadora.strip())

    where_clause = ("WHERE " + " AND ".join(filtros)) if filtros else ""

    sql_data = f"""
        SELECT {_COLS}
        FROM TRANSPORTADORA
        {where_clause}
        ORDER BY CODTRANSPORTADORA
        ROWS {row_start} TO {row_end}
    """
    sql_count = f"SELECT COUNT(*) FROM TRANSPORTADORA {where_clause}"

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


# ─── GET /api/transportadora/<codigo> ────────────────────────────────────────
@transportadora_bp.route("/transportadora/<string:codigo>", methods=["GET"])
def obter_transportadora(codigo):
    """
    Retorna uma transportadora individual pelo seu CODTRANSPORTADORA.
    Inclui também os veículos vinculados (TRANSPVEICULO).
    """
    sql = f"""
        SELECT {_COLS}
        FROM TRANSPORTADORA
        WHERE CODTRANSPORTADORA = ?
    """
    sql_veiculos = """
        SELECT CODVEICULO, PLACA, TARA, CAPACIDADE
        FROM TRANSPVEICULO
        WHERE CODTRANSPORTADORA = ?
        ORDER BY PLACA
    """

    try:
        con = get_connection()
        cur = con.cursor()

        cur.execute(sql, [codigo.strip()])
        rows = query_to_dict_list(cur)

        if not rows:
            return jsonify({"erro": f"Transportadora '{codigo}' não encontrada"}), 404

        transportadora = rows[0]

        # Veículos vinculados
        try:
            cur.execute(sql_veiculos, [codigo.strip()])
            transportadora["veiculos"] = query_to_dict_list(cur)
        except Exception:
            transportadora["veiculos"] = []

        cur.close()

    except Exception as e:
        return jsonify({"erro": "Falha ao consultar banco de dados", "detalhe": str(e)}), 500

    return jsonify({
        "status": "ok",
        "dados":  transportadora,
    })
