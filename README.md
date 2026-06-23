# API GENIOS → Datasul

API Flask em Python para integração entre o sistema **GENIOS** (Firebird) e o **Datasul** (Progress).

> **Versão atual: v1.3.0** — 31 endpoints ativos (pesagem, cadastros mestre, apoio, financeiro, auditoria e Swagger)

## Documentação da API (Swagger / OpenAPI 3.0)

A API possui uma interface interativa do Swagger UI para exploração e testes de todos os endpoints.

*   **Swagger UI (Interativo)**: [http://localhost:5000/apidocs](http://localhost:5000/apidocs)
*   **Especificação OpenAPI JSON**: [http://localhost:5000/api/swagger.json](http://localhost:5000/api/swagger.json)

Se a autenticação por chave estiver ativada, clique no botão **Authorize** no topo do Swagger UI e insira a chave configurada.

## Estrutura
```
API/
├── app.py              ← Aplicação Flask principal (v1.3.0, integrado com Flasgger)
├── config.py           ← Configurações (banco, servidor, API key)
├── database.py         ← Conexão Firebird + utilitários
├── openapi.yaml        ← Especificação OpenAPI 3.0 completa da API
├── requirements.txt    ← Dependências Python (incluindo flasgger)
├── .env.example        ← Modelo de variáveis de ambiente
└── routes/
    ├── __init__.py
    ├── pesagem.py          ← Endpoints da tabela PESAGEM            [sprint 0]
    ├── clifor.py           ← Endpoints da tabela CLIENTEFORNECEDOR  [sprint 1]
    ├── produto.py          ← Endpoints da tabela PRODUTO            [sprint 1]
    ├── transportadora.py   ← Endpoints da tabela TRANSPORTADORA     [sprint 1]
    ├── motorista.py        ← Endpoints da tabela MOTORISTA          [sprint 1]
    ├── transacao.py        ← Endpoints da tabela TRANSACAO          [sprint 1]
    ├── local.py            ← Endpoints da tabela LOCAL              [sprint 2]
    ├── indicador.py        ← Endpoints da tabela INDICADOR          [sprint 2]
    ├── filial.py           ← Endpoints da tabela FILIAL             [sprint 2]
    ├── usuario.py          ← Endpoints da tabela USUARIO            [sprint 2]
    ├── pesagem_cancelada.py← Endpoints da tabela PESAGEMCANCELADA   [sprint 3]
    ├── ocorrencia.py       ← Endpoints da tabela OCORRENCIA/VÍNCULO [sprint 3]
    ├── umidade_desconto.py ← Endpoints da tabela UMIDADEDESCONTO    [sprint 3]
    ├── receber.py          ← Endpoints das tabelas RECEBER/PARCELA  [sprint 3]
    └── veiculo.py          ← Endpoints da tabela VEICULO            [sprint 3]
```

## Instalação

```bash
cd "GENIOS PROJECT/API"
pip install -r requirements.txt
```

## Execução

```bash
python app.py
# ou com opções:
python app.py --host 0.0.0.0 --port 5000 --debug
```

---

## Endpoints

### `GET /health`
Verifica o status da API e a conexão com o banco.

```json
{
  "api": "GENIOS → Datasul",
  "versao": "1.1.0",
  "timestamp": "2024-06-23T09:00:00",
  "banco": {
    "status": "ok",
    "total_pesagens": 15234,
    "ultima_pesagem": "2024-06-22"
  }
}
```

---

### `GET /api/pesagem`
Lista pesagens com paginação e filtros.

**Parâmetros (query string):**

| Parâmetro   | Tipo   | Descrição                                  | Exemplo            |
|-------------|--------|--------------------------------------------|---------------------|
| `page`      | int    | Número da página (padrão: 1)               | `?page=2`          |
| `page_size` | int    | Registros por página (padrão: 100, max: 1000) | `?page_size=50` |
| `data_ini`  | date   | Data de entrada mínima (YYYY-MM-DD)        | `?data_ini=2024-01-01` |
| `data_fim`  | date   | Data de entrada máxima (YYYY-MM-DD)        | `?data_fim=2024-12-31` |
| `status`    | int    | Status da pesagem (0=aberta, 1=fechada, 2=cancelada) | `?status=1` |
| `codclifor` | string | Código do cliente/fornecedor               | `?codclifor=00000001` |
| `desde`     | date   | Alias para data_ini (sincronização incremental) | `?desde=2024-06-01` |

### `GET /api/pesagem/<codigopesagem>`
Retorna uma pesagem individual com suas notas fiscais e eixos do veículo.

---

### `GET /api/clifor`
Lista clientes/fornecedores com paginação e filtros.

**Parâmetros (query string):**

| Parâmetro   | Tipo   | Descrição                              | Exemplo              |
|-------------|--------|----------------------------------------|----------------------|
| `page`      | int    | Número da página (padrão: 1)           | `?page=2`            |
| `page_size` | int    | Registros por página (padrão: 100)     | `?page_size=50`      |
| `nome`      | string | Busca parcial por nome (case-insensitive) | `?nome=silva`      |
| `cnpj`      | string | CNPJ exato (14 dígitos sem máscara)    | `?cnpj=00000000000100` |
| `cic`       | string | CPF exato (11 dígitos)                 | `?cic=00000000100`   |
| `codclifor` | string | Código exato do clifor                 | `?codclifor=00000001` |

**Exemplo de resposta:**
```json
{
  "status": "ok",
  "pagina": 1,
  "tamanho": 100,
  "total": 1058,
  "paginas": 11,
  "dados": [
    {
      "codclifor": "00000001",
      "nome": "FAZENDA MODELO LTDA",
      "nomefantasia": "FAZENDA MODELO",
      "cnpj": "00000000000100",
      "inscricaoestadual": "000000000",
      "cidade": "RIBEIRAO PRETO",
      "uf": "SP",
      ...
    }
  ]
}
```

### `GET /api/clifor/<codclifor>`
Retorna um cliente/fornecedor individual pelo código, incluindo contatos vinculados.

---

### `GET /api/produto`
Lista produtos com paginação e filtros.

**Parâmetros (query string):**

| Parâmetro    | Tipo   | Descrição                              | Exemplo              |
|--------------|--------|----------------------------------------|----------------------|
| `page`       | int    | Número da página (padrão: 1)           | `?page=2`            |
| `page_size`  | int    | Registros por página (padrão: 100)     | `?page_size=50`      |
| `descricao`  | string | Busca parcial na descrição             | `?descricao=soja`    |
| `unidade`    | string | Filtro por unidade de medida           | `?unidade=KG`        |
| `codproduto` | string | Código exato do produto                | `?codproduto=00000001` |

**Exemplo de resposta:**
```json
{
  "status": "ok",
  "total": 240,
  "dados": [
    {
      "codproduto": "00000001",
      "descricao": "SOJA EM GRAO",
      "unidade": "KG",
      "pesounidade": 1.0,
      "vrunidade": 0.0,
      "fatorconversao": 1.0
    }
  ]
}
```

### `GET /api/produto/<codproduto>`
Retorna um produto individual pelo código.

---

### `GET /api/transportadora`
Lista transportadoras com paginação e filtros.

**Parâmetros (query string):**

| Parâmetro          | Tipo   | Descrição                              | Exemplo              |
|--------------------|--------|----------------------------------------|----------------------|
| `page`             | int    | Número da página (padrão: 1)           | `?page=2`            |
| `page_size`        | int    | Registros por página (padrão: 100)     | `?page_size=50`      |
| `nome`             | string | Busca parcial por nome                 | `?nome=transportes`  |
| `cnpj`             | string | CNPJ exato                             | `?cnpj=00000000000100` |
| `uf`               | string | Filtro por UF                          | `?uf=SP`             |
| `codtransportadora`| string | Código exato                           | `?codtransportadora=00000001` |

### `GET /api/transportadora/<codtransportadora>`
Retorna uma transportadora individual, incluindo veículos vinculados.

---

### `GET /api/motorista`
Lista motoristas com paginação e filtros.

**Parâmetros (query string):**

| Parâmetro     | Tipo   | Descrição                              | Exemplo              |
|---------------|--------|----------------------------------------|----------------------|
| `page`        | int    | Número da página (padrão: 1)           | `?page=2`            |
| `page_size`   | int    | Registros por página (padrão: 100)     | `?page_size=50`      |
| `nome`        | string | Busca parcial por nome                 | `?nome=jose`         |
| `apelido`     | string | Busca parcial por apelido              | `?apelido=zezinho`   |
| `cnh`         | string | CNH exata                              | `?cnh=00000000000`   |
| `cic`         | string | CPF exato                              | `?cic=00000000100`   |
| `codmotorista`| string | Código exato                           | `?codmotorista=00000001` |

### `GET /api/motorista/<codmotorista>`
Retorna um motorista individual, incluindo veículos vinculados.

---

### `GET /api/transacao`
Retorna todas as transações cadastradas (tabela de domínio — sem paginação).

**Parâmetros opcionais:**

| Parâmetro      | Tipo   | Descrição             | Exemplo            |
|----------------|--------|-----------------------|--------------------|
| `entradasaida` | string | `E`=Entrada, `S`=Saída | `?entradasaida=E` |

**Exemplo de resposta:**
```json
{
  "status": "ok",
  "total": 6,
  "dados": [
    { "codtransacao": "001", "descricao": "COMPRA",  "entradasaida": "E" },
    { "codtransacao": "002", "descricao": "VENDA",   "entradasaida": "S" }
  ]
}
```

### `GET /api/transacao/<codtransacao>`
Retorna uma transação individual pelo código.

---

## Autenticação (opcional)

Para ativar, defina a variável `API_KEY` em `config.py` ou no ambiente:

```bash
set API_KEY=minha-chave-secreta
python app.py
```

O Progress deve enviar o header:
```
X-API-Key: minha-chave-secreta
```

## Uso no Progress/Datasul

```progress
DEF VAR hHttp    AS HANDLE NO-UNDO.
DEF VAR hRequest AS HANDLE NO-UNDO.
DEF VAR cUrl     AS CHARACTER NO-UNDO.

/* Exemplo: buscar produto por código */
cUrl = "http://localhost:5000/api/produto/00000001".

/* Exemplo: buscar clifor por CNPJ */
cUrl = "http://localhost:5000/api/clifor?cnpj=00000000000100".

CREATE HTTP-REQUEST hRequest.
hRequest:METHOD = "GET".
hRequest:URI = cUrl.
/* hRequest:SET-HEADER("X-API-Key", "minha-chave") */

/* Fazer a requisição e processar o JSON retornado */
```

---

### `GET /api/local`
Lista todos os locais (pontos de carga/descarga) cadastrados. Tabela de domínio — sem paginação.

**Parâmetros opcionais:**

| Parâmetro   | Tipo   | Descrição                       | Exemplo              |
|-------------|--------|---------------------------------|----------------------|
| `descricao` | string | Busca parcial na descrição      | `?descricao=silo`    |
| `codlocal`  | string | Código exato                    | `?codlocal=00000001` |

**Exemplo de resposta:**
```json
{
  "status": "ok",
  "total": 129,
  "dados": [
    { "codlocal": "00000001", "descricao": "SILO 01" },
    { "codlocal": "00000002", "descricao": "GRANELEIRO A" }
  ]
}
```

### `GET /api/local/<codlocal>`
Retorna um local individual pelo código.

---

### `GET /api/indicador`
Lista todos os indicadores (balanças) cadastrados. Tabela de domínio — sem paginação.

**Parâmetros opcionais:**

| Parâmetro     | Tipo   | Descrição                       | Exemplo               |
|---------------|--------|---------------------------------|-----------------------|
| `descricao`   | string | Busca parcial na descrição      | `?descricao=balanca`  |
| `codbalanca`  | int    | Código da balança física        | `?codbalanca=1`       |
| `codindicador`| string | Código exato do indicador       | `?codindicador=00001` |

**Exemplo de resposta:**
```json
{
  "status": "ok",
  "total": 15,
  "dados": [
    { "codindicador": "00000001", "descricao": "BALANCA 01", "codbalanca": 1, "string": "..." }
  ]
}
```

### `GET /api/indicador/<codindicador>`
Retorna um indicador individual pelo código.

---

### `GET /api/filial`
Retorna os dados da(s) filial(is) cadastrada(s). Normalmente apenas 1 registro.

> **Segurança**: Os campos `CHAVESISTEMA`, `LIBERACAO`, `IDPROCESSOR` e `FLAG` são omitidos.

**Exemplo de resposta:**
```json
{
  "status": "ok",
  "total": 1,
  "dados": [
    {
      "codfilial": "00000001",
      "nome": "EMPRESA MODELO LTDA",
      "cnpj": "00.000.000/0001-00",
      "cidade": "RIBEIRAO PRETO",
      "uf": "SP",
      "ativa": 1
    }
  ]
}
```

### `GET /api/filial/<codfilial>`
Retorna uma filial individual pelo código.

---

### `GET /api/usuario`
Lista usuários do sistema com paginação. O campo `SENHA` **nunca é retornado**.

**Parâmetros (query string):**

| Parâmetro   | Tipo   | Descrição                          | Exemplo              |
|-------------|--------|------------------------------------|----------------------|
| `page`      | int    | Número da página (padrão: 1)       | `?page=2`            |
| `page_size` | int    | Registros por página (padrão: 100) | `?page_size=50`      |
| `nome`      | string | Busca parcial por nome             | `?nome=joao`         |
| `login`     | string | Login exato (case-insensitive)     | `?login=JSILVA`      |
| `status`    | int    | `1`=ativo, `0`=inativo             | `?status=1`          |
| `codperfil` | string | Código do perfil de acesso         | `?codperfil=00000001`|

**Exemplo de resposta:**
```json
{
  "status": "ok",
  "pagina": 1,
  "tamanho": 100,
  "total": 26,
  "paginas": 1,
  "dados": [
    {
      "login": "ADMIN",
      "nome": "Administrador",
      "datacad": "2020-01-01",
      "codperfil": "00000001",
      "status": 1
    }
  ]
}
```

### `GET /api/usuario/<login>`
Retorna um usuário individual pelo `LOGIN` (case-insensitive). Sem expor senha.

---

## Adicionando novas tabelas

1. Crie um novo arquivo em `routes/<tabela>.py` seguindo o modelo de `pesagem.py`
2. Registre o Blueprint em `app.py`:
   ```python
   from routes.nova_tabela import nova_tabela_bp
   app.register_blueprint(nova_tabela_bp, url_prefix="/api")
   ```
