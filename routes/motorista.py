"""
Blueprint: /api/motorista
Expõe os dados da tabela MOTORISTA do banco GENIOS para integração com Datasul.

Endpoints:
  GET /api/motorista              - Lista motoristas (paginação + filtros)
  GET /api/motorista/<codigo>     - Retorna um motorista pelo CODMOTORISTA
"""
from flask import Blueprint, request, jsonify
from database import get_connection, query_to_dict_list

motorista_bp = Blueprint("motorista", __name__)

# ─── Colunas da tabela MOTORISTA ──────────────────────────────────────────────
_COLS = """
    CODMOTORISTA,
    NOME,
    APELIDO,
    CNH,
    CIC,
    RG,
    ENDERECO,
    BAIRRO,
    CIDADE,
    UF,
    CEP
"""


# ─── GET /api/motorista ───────────────────────────────────────────────────────
@motorista_bp.route("/motorista", methods=["GET"])
def listar_motoristas():
    """
    Retorna lista de motoristas em JSON com suporte a:
      - Paginação:         ?page=1&page_size=100
      - Filtro nome:       ?nome=joao        (busca parcial, case-insensitive)
      - Filtro apelido:    ?apelido=joaozinho (busca parcial)
      - Filtro CNH:        ?cnh=00000000000  (exato)
      - Filtro CPF (CIC):  ?cic=00000000000  (exato)
      - Filtro código:     ?codmotorista=00000001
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

    nome         = request.args.get("nome")
    apelido      = request.args.get("apelido")
    cnh          = request.args.get("cnh")
    cic          = request.args.get("cic")
    codmotorista = request.args.get("codmotorista")

    if nome:
        filtros.append("UPPER(NOME) CONTAINING UPPER(?)")
        params.append(nome.strip())

    if apelido:
        filtros.append("UPPER(APELIDO) CONTAINING UPPER(?)")
        params.append(apelido.strip())

    if cnh:
        filtros.append("CNH = ?")
        params.append(cnh.strip())

    if cic:
        filtros.append("CIC = ?")
        params.append(cic.strip())

    if codmotorista:
        filtros.append("CODMOTORISTA = ?")
        params.append(codmotorista.strip())

    where_clause = ("WHERE " + " AND ".join(filtros)) if filtros else ""

    sql_data = f"""
        SELECT {_COLS}
        FROM MOTORISTA
        {where_clause}
        ORDER BY CODMOTORISTA
        ROWS {row_start} TO {row_end}
    """
    sql_count = f"SELECT COUNT(*) FROM MOTORISTA {where_clause}"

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


# ─── GET /api/motorista/<codigo> ──────────────────────────────────────────────
@motorista_bp.route("/motorista/<string:codigo>", methods=["GET"])
def obter_motorista(codigo):
    """
    Retorna um motorista individual pelo seu CODMOTORISTA.
    Inclui também o histórico de veículos vinculados (VEICULOMOTORISTA).
    """
    sql = f"""
        SELECT {_COLS}
        FROM MOTORISTA
        WHERE CODMOTORISTA = ?
    """
    sql_veiculos = """
        SELECT CODVEICULO, PLACA, DATAVINCULO
        FROM VEICULOMOTORISTA
        WHERE CODMOTORISTA = ?
        ORDER BY DATAVINCULO DESC
    """

    try:
        con = get_connection()
        cur = con.cursor()

        cur.execute(sql, [codigo.strip()])
        rows = query_to_dict_list(cur)

        if not rows:
            return jsonify({"erro": f"Motorista '{codigo}' não encontrado"}), 404

        motorista = rows[0]

        # Veículos vinculados ao motorista
        try:
            cur.execute(sql_veiculos, [codigo.strip()])
            motorista["veiculos"] = query_to_dict_list(cur)
        except Exception:
            motorista["veiculos"] = []

        cur.close()

    except Exception as e:
        return jsonify({"erro": "Falha ao consultar banco de dados", "detalhe": str(e)}), 500

    return jsonify({
        "status": "ok",
        "dados":  motorista,
    })
