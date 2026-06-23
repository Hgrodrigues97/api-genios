"""Validação completa Sprint 3 — imports, rotas e queries no banco."""
import sys
sys.path.insert(0, '.')

# ── Teste 1: todos os imports e rotas ─────────────────────────────────────────
from flask import Flask
from routes.pesagem           import pesagem_bp
from routes.clifor            import clifor_bp
from routes.produto           import produto_bp
from routes.transportadora    import transportadora_bp
from routes.motorista         import motorista_bp
from routes.transacao         import transacao_bp
from routes.local             import local_bp
from routes.indicador         import indicador_bp
from routes.filial            import filial_bp
from routes.usuario           import usuario_bp
from routes.pesagem_cancelada import pesagem_cancelada_bp
from routes.ocorrencia        import ocorrencia_bp
from routes.umidade_desconto  import umidade_desconto_bp
from routes.receber           import receber_bp
from routes.veiculo           import veiculo_bp

app = Flask(__name__)
for bp in [pesagem_bp, clifor_bp, produto_bp, transportadora_bp,
           motorista_bp, transacao_bp, local_bp, indicador_bp,
           filial_bp, usuario_bp, pesagem_cancelada_bp, ocorrencia_bp,
           umidade_desconto_bp, receber_bp, veiculo_bp]:
    app.register_blueprint(bp, url_prefix='/api')

rotas = sorted([str(r) for r in app.url_map.iter_rules() if str(r).startswith('/api')])
print('=== ' + str(len(rotas)) + ' ROTAS REGISTRADAS ===')
for r in rotas:
    print('  ' + r)
print()

# ── Teste 2: queries no banco ──────────────────────────────────────────────────
from database import get_connection, query_to_dict_list

con = get_connection()
cur = con.cursor()

testes = [
    ('PESAGEMCANCELADA', 'SELECT COUNT(*) FROM PESAGEMCANCELADA'),
    ('OCORRENCIA',       'SELECT COUNT(*) FROM OCORRENCIA'),
    ('UMIDADEDESCONTO',  'SELECT COUNT(*) FROM UMIDADEDESCONTO'),
    ('RECEBER',          'SELECT FIRST 1 RECEBER, EMISSAO, CODCLIFOR FROM RECEBER ORDER BY EMISSAO DESC'),
    ('VEICULO',          'SELECT FIRST 1 PCLETRA, PCNUMERO, MARCAMODELO, ATIVO FROM VEICULO'),
]

print('=== QUERIES NO BANCO ===')
ok = True
for nome, sql in testes:
    try:
        cur.execute(sql)
        if 'COUNT' in sql:
            cnt = cur.fetchone()[0]
            print('[OK]   ' + nome + ': ' + str(cnt) + ' registros')
        else:
            rows = query_to_dict_list(cur)
            print('[OK]   ' + nome + ': ' + str(rows[0] if rows else 'VAZIO'))
    except Exception as e:
        print('[ERRO] ' + nome + ': ' + str(e))
        ok = False

cur.close()
print()
if ok:
    print('Sprint 3 completa! Todos os testes passaram.')
else:
    print('Alguns testes falharam.')
    sys.exit(1)
