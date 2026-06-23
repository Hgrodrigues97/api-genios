"""
Blueprint: /api/veiculo
Expõe os dados da tabela VEICULO do banco GENIOS para integração com Datasul.

O veículo no GENIOS é identificado pela combinação PCLETRA + PCNUMERO (placa
do cavalo) e PRLETRA + PRNUMERO (placa da carreta/reboque).

Endpoints:
  GET /api/veiculo              - Lista veículos (paginação + filtros)
  GET /api/veiculo/<placa>      - Retorna um veículo pela placa completa (ex: ABC1234)
"""
from flask import Blueprint, request, jsonify
from database import get_connection, query_to_dict_list

veiculo_bp = Blueprint("veiculo", __name__)

# ─── Colunas da tabela VEICULO ────────────────────────────────────────────────
_COLS = """
    PCLETRA,
    PCNUMERO,
    PRLETRA,
    PRNUMERO,
    MARCAMODELO,
    CIDADE,
    UF,
    TARA,
    MOTORISTA,
    RG,
    CNH,
    ATIVO,
    CODTRANSPORTADORA,
    CODPRODUTO,
    CODTRANSACAO,
    CODLOCAL,
    CODCLIFOR,
    TAG,
    CODBARRAS,
    ACERTOPESO
"""


def _placa_para_partes(placa):
    """
    Converte uma string de placa (ex: 'ABC1234' ou 'ABC-1234') em
    (letra, numero) para consulta no banco.
    Formato GENIOS: PCLETRA = 'ABC', PCNUMERO = '1234'
    """
    placa = placa.upper().replace("-", "").strip()
    if len(placa) < 4:
        return None, None
    # Tenta separar letras iniciais dos números
    letra  = ""
    numero = ""
    for i, c in enumerate(placa):
        if c.isdigit() or (i > 0 and not c.isdigit()):
            break
        letra += c
    numero = placa[len(letra):]
    return (letra if letra else None), (numero if numero else None)


# ─── GET /api/veiculo ─────────────────────────────────────────────────────────
@veiculo_bp.route("/veiculo", methods=["GET"])
def listar_veiculos():
    """
    Retorna lista de veículos cadastrados com suporte a:
      - Paginação:          ?page=1&page_size=100
      - Filtro placa:       ?placa=ABC1234     (placa do cavalo, parcial)
      - Filtro transportadora: ?codtransportadora=00000001
      - Filtro motorista:   ?motorista=JOAO    (busca parcial no nome)
      - Filtro ativo:       ?ativo=1           (1=ativo, 0=inativo)
      - Filtro TAG:         ?tag=0000000001234 (TAG RFID)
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

    placa             = request.args.get("placa")
    codtransportadora = request.args.get("codtransportadora")
    motorista         = request.args.get("motorista")
    ativo             = request.args.get("ativo")
    tag               = request.args.get("tag")

    if placa:
        # Busca parcial na concatenação de PCLETRA + PCNUMERO
        filtros.append("(UPPER(PCLETRA) || UPPER(PCNUMERO)) CONTAINING UPPER(?)")
        params.append(placa.upper().replace("-", "").strip())

    if codtransportadora:
        filtros.append("CODTRANSPORTADORA = ?")
        params.append(codtransportadora.strip())

    if motorista:
        filtros.append("UPPER(MOTORISTA) CONTAINING UPPER(?)")
        params.append(motorista.strip())

    if ativo is not None:
        try:
            filtros.append("ATIVO = ?")
            params.append(int(ativo))
        except ValueError:
            return jsonify({"erro": "Parâmetro ativo deve ser 0 ou 1"}), 400

    if tag:
        filtros.append("TAG = ?")
        params.append(tag.strip())

    where_clause = ("WHERE " + " AND ".join(filtros)) if filtros else ""

    sql_data = f"""
        SELECT {_COLS}
        FROM VEICULO
        {where_clause}
        ORDER BY PCLETRA, PCNUMERO
        ROWS {row_start} TO {row_end}
    """
    sql_count = f"SELECT COUNT(*) FROM VEICULO {where_clause}"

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


# ─── GET /api/veiculo/<placa> ─────────────────────────────────────────────────
@veiculo_bp.route("/veiculo/<string:placa>", methods=["GET"])
def obter_veiculo(placa):
    """
    Retorna um veículo individual pela placa do cavalo.
    Aceita formato 'ABC1234' ou 'ABC-1234'.
    Inclui também o histórico de motoristas vinculados (VEICULOMOTORISTA).
    """
    placa_norm = placa.upper().replace("-", "").strip()
    letra, numero = _placa_para_partes(placa_norm)

    if not letra or not numero:
        return jsonify({"erro": "Formato de placa inválido. Use: ABC1234 ou ABC1D234"}), 400

    sql = f"""
        SELECT {_COLS}
        FROM VEICULO
        WHERE UPPER(PCLETRA) = ? AND UPPER(PCNUMERO) = ?
    """
    sql_motoristas = """
        SELECT VM.CODMOTORISTA, M.NOME
        FROM VEICULOMOTORISTA VM
        LEFT JOIN MOTORISTA M ON VM.CODMOTORISTA = M.CODMOTORISTA
        WHERE VM.PCLETRA = ? AND VM.PCNUMERO = ?
        ORDER BY M.NOME
    """

    try:
        con = get_connection()
        cur = con.cursor()

        cur.execute(sql, [letra, numero])
        rows = query_to_dict_list(cur)

        if not rows:
            return jsonify({"erro": f"Veículo com placa '{placa}' não encontrado"}), 404

        veiculo = rows[0]

        # Motoristas vinculados
        try:
            cur.execute(sql_motoristas, [letra, numero])
            veiculo["motoristas"] = query_to_dict_list(cur)
        except Exception:
            veiculo["motoristas"] = []

        cur.close()

    except Exception as e:
        return jsonify({"erro": "Falha ao consultar banco de dados", "detalhe": str(e)}), 500

    return jsonify({
        "status": "ok",
        "dados":  veiculo,
    })
