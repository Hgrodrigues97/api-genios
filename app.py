"""
API GENIOS → Datasul
Servidor Flask que expõe dados do banco Firebird (GENIOS) em formato JSON
para consumo pelo programa Progress/Datasul.

Execução:
    python app.py
    python app.py --host 0.0.0.0 --port 5000

Endpoints disponíveis:
    GET /health                                → Status do servidor e do banco
    GET /api/pesagem                           → Lista pesagens (paginação + filtros)
    GET /api/pesagem/<codigopesagem>           → Pesagem individual com NFs e eixos
    GET /api/clifor                            → Lista clientes/fornecedores
    GET /api/clifor/<codclifor>                → Cliente/fornecedor individual
    GET /api/produto                           → Lista produtos
    GET /api/produto/<codproduto>              → Produto individual
    GET /api/transportadora                    → Lista transportadoras
    GET /api/transportadora/<codtransportadora>→ Transportadora individual
    GET /api/motorista                         → Lista motoristas
    GET /api/motorista/<codmotorista>          → Motorista individual
    GET /api/local                              → Lista locais (pontos de carga/descarga)
    GET /api/local/<codlocal>                  → Local individual
    GET /api/indicador                         → Lista indicadores (balanças)
    GET /api/indicador/<codindicador>          → Indicador individual
    GET /api/filial                            → Lista filiais
    GET /api/filial/<codfilial>                → Filial individual
    GET /api/usuario                           → Lista usuários (sem senha)
    GET /api/usuario/<login>                   → Usuário individual
    GET /api/pesagem-cancelada                 → Lista pesagens canceladas
    GET /api/pesagem-cancelada/<codigopesagem> → Cancelamento individual
    GET /api/ocorrencia                        → Lista ocorrências
    GET /api/ocorrencia/<codocorrencia>        → Ocorrência individual
    GET /api/pesagem/<cod>/ocorrencias         → Ocorrências de uma pesagem
    GET /api/umidade-desconto                  → Tabela umidade x desconto
    GET /api/umidade-desconto/<codigo>         → Faixa individual
    GET /api/receber                           → Lista títulos a receber
    GET /api/receber/<numero>                  → Título com parcelas e pesagens
    GET /api/veiculo                           → Lista veículos
    GET /api/veiculo/<placa>                   → Veículo por placa (ex: ABC1234)
"""
import sys
import argparse
import logging
import yaml
from pathlib import Path
from datetime import datetime

from flask import Flask, jsonify, request, g
from flasgger import Swagger
from database import get_connection, close_connection
from routes.pesagem        import pesagem_bp
from routes.clifor         import clifor_bp
from routes.produto        import produto_bp
from routes.transportadora import transportadora_bp
from routes.motorista      import motorista_bp
from routes.transacao      import transacao_bp
from routes.local              import local_bp
from routes.indicador          import indicador_bp
from routes.filial             import filial_bp
from routes.usuario            import usuario_bp
from routes.pesagem_cancelada  import pesagem_cancelada_bp
from routes.ocorrencia         import ocorrencia_bp
from routes.umidade_desconto   import umidade_desconto_bp
from routes.receber            import receber_bp
from routes.veiculo            import veiculo_bp
import config

# ─── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)

# ─── App Flask ───────────────────────────────────────────────────────────────
app = Flask(__name__)
app.json.ensure_ascii = False      # Permite acentos no JSON
app.json.sort_keys    = False      # Mantém a ordem das colunas

# ─── Swagger / Flasgger ───────────────────────────────────────────────────────────
spec_path = Path(__file__).parent / "openapi.yaml"
with open(spec_path, encoding="utf-8") as f:
    _spec = yaml.safe_load(f)

swagger = Swagger(
    app,
    template=_spec,
    config={
        "openapi": "3.0.3",
        "headers": [],
        "specs": [
            {
                "endpoint":    "apispec",
                "route":       "/api/swagger.json",
                "rule_filter": lambda rule: True,
                "model_filter": lambda tag: True,
            }
        ],
        "static_url_path": "/flasgger_static",
        "swagger_ui":       True,
        "specs_route":      "/apidocs",
        "title":            "API GENIOS → Datasul",
    },
)

# ─── Autenticação por API Key (opcional) ──────────────────────────────────────
@app.before_request
def verificar_api_key():
    """
    Se API_KEY estiver configurada, todas as requisições precisam do header:
        X-API-Key: <sua_chave>
    ou do parâmetro:
        ?api_key=<sua_chave>
    O endpoint /health é sempre público.
    """
    if not config.API_KEY:
        return  # Autenticação desativada

    if request.path in ("/health", "/"):
        return  # Rota pública

    key = request.headers.get("X-API-Key") or request.args.get("api_key")
    if key != config.API_KEY:
        return jsonify({"erro": "API Key inválida ou ausente"}), 401


# ─── Teardown: fecha conexão da thread ao fim de cada request ─────────────────
@app.teardown_appcontext
def fechar_conexao(exception=None):
    close_connection()


# ─── Blueprints ───────────────────────────────────────────────────────────────
app.register_blueprint(pesagem_bp,        url_prefix="/api")
app.register_blueprint(clifor_bp,         url_prefix="/api")
app.register_blueprint(produto_bp,        url_prefix="/api")
app.register_blueprint(transportadora_bp, url_prefix="/api")
app.register_blueprint(motorista_bp,      url_prefix="/api")
app.register_blueprint(transacao_bp,      url_prefix="/api")
app.register_blueprint(local_bp,              url_prefix="/api")
app.register_blueprint(indicador_bp,          url_prefix="/api")
app.register_blueprint(filial_bp,             url_prefix="/api")
app.register_blueprint(usuario_bp,            url_prefix="/api")
app.register_blueprint(pesagem_cancelada_bp,  url_prefix="/api")
app.register_blueprint(ocorrencia_bp,         url_prefix="/api")
app.register_blueprint(umidade_desconto_bp,   url_prefix="/api")
app.register_blueprint(receber_bp,            url_prefix="/api")
app.register_blueprint(veiculo_bp,            url_prefix="/api")


# ─── Health Check ─────────────────────────────────────────────────────────────
@app.route("/health", methods=["GET"])
def health():
    """
    Verifica o status da API e da conexão com o banco Firebird.
    """
    db_status = "ok"
    db_info   = {}
    try:
        con = get_connection()
        cur = con.cursor()
        cur.execute(
            "SELECT COUNT(*) FROM PESAGEM"
        )
        total_pesagens = cur.fetchone()[0]
        cur.execute(
            "SELECT MAX(DATAENTRADA) FROM PESAGEM"
        )
        ultima_pesagem = cur.fetchone()[0]
        cur.close()
        db_info = {
            "total_pesagens": total_pesagens,
            "ultima_pesagem": ultima_pesagem.isoformat() if ultima_pesagem else None,
        }
    except Exception as e:
        db_status = "erro"
        db_info   = {"detalhe": str(e)}

    return jsonify({
        "api":       "GENIOS → Datasul",
        "versao":    "1.3.0",
        "timestamp": datetime.now().isoformat(),
        "banco":     {
            "status":  db_status,
            "arquivo": config.DB_PATH,
            **db_info,
        },
        "endpoints": [
            "GET /health",
            "GET /api/pesagem",
            "GET /api/pesagem/<codigopesagem>",
            "GET /api/clifor",
            "GET /api/clifor/<codclifor>",
            "GET /api/produto",
            "GET /api/produto/<codproduto>",
            "GET /api/transportadora",
            "GET /api/transportadora/<codtransportadora>",
            "GET /api/motorista",
            "GET /api/motorista/<codmotorista>",
            "GET /api/transacao",
            "GET /api/transacao/<codtransacao>",
            "GET /api/local",
            "GET /api/local/<codlocal>",
            "GET /api/indicador",
            "GET /api/indicador/<codindicador>",
            "GET /api/filial",
            "GET /api/filial/<codfilial>",
            "GET /api/usuario",
            "GET /api/usuario/<login>",
            "GET /api/pesagem-cancelada",
            "GET /api/pesagem-cancelada/<codigopesagem>",
            "GET /api/ocorrencia",
            "GET /api/ocorrencia/<codocorrencia>",
            "GET /api/pesagem/<codigopesagem>/ocorrencias",
            "GET /api/umidade-desconto",
            "GET /api/umidade-desconto/<codigo>",
            "GET /api/receber",
            "GET /api/receber/<numero>",
            "GET /api/veiculo",
            "GET /api/veiculo/<placa>",
        ],
    })


# ─── Root ─────────────────────────────────────────────────────────────────────
@app.route("/", methods=["GET"])
def root():
    return jsonify({
        "mensagem": "API GENIOS está operacional. Consulte GET /health para detalhes.",
        "swagger_ui": "http://localhost:5000/apidocs",
        "spec_json":  "http://localhost:5000/api/swagger.json",
    })


# ─── Tratamento de erros globais ──────────────────────────────────────────────
@app.errorhandler(404)
def nao_encontrado(e):
    return jsonify({"erro": "Endpoint não encontrado", "url": request.path}), 404


@app.errorhandler(405)
def metodo_nao_permitido(e):
    return jsonify({"erro": "Método HTTP não permitido"}), 405


@app.errorhandler(500)
def erro_interno(e):
    log.exception("Erro interno não tratado")
    return jsonify({"erro": "Erro interno do servidor"}), 500


# ─── Inicialização ────────────────────────────────────────────────────────────
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="API GENIOS → Datasul")
    parser.add_argument("--host",  default=config.API_HOST, help="Endereço de bind (padrão: 0.0.0.0)")
    parser.add_argument("--port",  default=config.API_PORT, type=int, help="Porta (padrão: 5000)")
    parser.add_argument("--debug", action="store_true", default=config.API_DEBUG, help="Modo debug")
    args = parser.parse_args()

    log.info("=" * 60)
    log.info("  API GENIOS → Datasul  v1.3.0")
    log.info(f"  Banco  : {config.DB_PATH}")
    log.info(f"  Servidor: http://{args.host}:{args.port}")
    log.info(f"  Debug  : {args.debug}")
    log.info("=" * 60)

    app.run(host=args.host, port=args.port, debug=args.debug)
