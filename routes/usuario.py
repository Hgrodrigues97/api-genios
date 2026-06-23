"""
Blueprint: /api/usuario
Expõe os dados da tabela USUARIO do banco GENIOS para integração com Datasul.

IMPORTANTE: O campo SENHA nunca é exposto por este endpoint.
O campo LOGIN é o mesmo que aparece na tabela PESAGEM, útil para auditoria.

Endpoints:
  GET /api/usuario              - Lista usuários (paginação + filtros)
  GET /api/usuario/<login>      - Retorna um usuário pelo LOGIN
"""
from flask import Blueprint, request, jsonify
from database import get_connection, query_to_dict_list

usuario_bp = Blueprint("usuario", __name__)

# ─── Colunas da tabela USUARIO (SENHA explicitamente excluída) ────────────────
_COLS = """
    LOGIN,
    NOME,
    DATACAD,
    CODPERFIL,
    STATUS
"""


# ─── GET /api/usuario ─────────────────────────────────────────────────────────
@usuario_bp.route("/usuario", methods=["GET"])
def listar_usuarios():
    """
    Retorna lista de usuários em JSON com suporte a:
      - Paginação:    ?page=1&page_size=100
      - Filtro nome:  ?nome=joao    (busca parcial, case-insensitive)
      - Filtro login: ?login=joao   (busca exata)
      - Filtro status:?status=1     (1=ativo, 0=inativo)
      - Filtro perfil:?codperfil=00000001

    SEGURANÇA: O campo SENHA nunca é retornado.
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
    login     = request.args.get("login")
    status    = request.args.get("status")
    codperfil = request.args.get("codperfil")

    if nome:
        filtros.append("UPPER(NOME) CONTAINING UPPER(?)")
        params.append(nome.strip())

    if login:
        filtros.append("UPPER(LOGIN) = UPPER(?)")
        params.append(login.strip())

    if status is not None:
        try:
            filtros.append("STATUS = ?")
            params.append(int(status))
        except ValueError:
            return jsonify({"erro": "Parâmetro status deve ser numérico"}), 400

    if codperfil:
        filtros.append("CODPERFIL = ?")
        params.append(codperfil.strip())

    where_clause = ("WHERE " + " AND ".join(filtros)) if filtros else ""

    sql_data = f"""
        SELECT {_COLS}
        FROM USUARIO
        {where_clause}
        ORDER BY LOGIN
        ROWS {row_start} TO {row_end}
    """
    sql_count = f"SELECT COUNT(*) FROM USUARIO {where_clause}"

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


# ─── GET /api/usuario/<login> ─────────────────────────────────────────────────
@usuario_bp.route("/usuario/<string:login>", methods=["GET"])
def obter_usuario(login):
    """
    Retorna um usuário individual pelo seu LOGIN.
    SEGURANÇA: O campo SENHA nunca é retornado.
    """
    sql = f"""
        SELECT {_COLS}
        FROM USUARIO
        WHERE UPPER(LOGIN) = UPPER(?)
    """

    try:
        con = get_connection()
        cur = con.cursor()
        cur.execute(sql, [login.strip()])
        rows = query_to_dict_list(cur)
        cur.close()

        if not rows:
            return jsonify({"erro": f"Usuário '{login}' não encontrado"}), 404

    except Exception as e:
        return jsonify({"erro": "Falha ao consultar banco de dados", "detalhe": str(e)}), 500

    return jsonify({
        "status": "ok",
        "dados":  rows[0],
    })
