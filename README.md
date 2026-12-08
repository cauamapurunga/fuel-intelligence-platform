# Fuel Intelligence Platform

<p align="center">
  <strong>Pipeline automatizado de ingestão, processamento e análise de dados de combustíveis da ANP.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white">
  <img src="https://img.shields.io/badge/PostgreSQL-16-4169E1?style=for-the-badge&logo=postgresql&logoColor=white">
  <img src="https://img.shields.io/badge/Airflow-3.4-017CEE?style=for-the-badge&logo=apacheairflow&logoColor=white">
  <img src="https://img.shields.io/badge/dbt-Core-FF694B?style=for-the-badge&logo=dbt&logoColor=white">
  <img src="https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white">
  <img src="https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white">
</p>

<p align="center">
  <img src="https://github.com/cauamapurunga/fuel-intelligence-platform/actions/workflows/ci.yml/badge.svg" alt="Continuous Integration">
</p>

<p align="center">
  <img src="docs/dashboard.png" width="100%" alt="Dashboard de preços de combustíveis">
</p>

## Sobre o Projeto

O **Fuel Intelligence Platform** é uma plataforma de dados que automatiza a ingestão, o processamento e a análise dos preços de combustíveis no Brasil, utilizando dados públicos da ANP.

A solução contempla todo o ciclo de engenharia de dados: descoberta de fontes, ingestão histórica, tratamento, armazenamento, orquestração, modelagem dimensional, qualidade dos dados e disponibilização para consumo analítico.

Desenvolvido durante a pós-graduação em Engenharia de Dados da Universidade de Fortaleza.

## Resultados

| Indicador | Resultado |
| :--- | ---: |
| Registros processados | 2.322.264 |
| Postos pesquisados | 14.273 |
| Municípios | 462 |
| Unidades federativas | 27 |
| Meses de histórico | 47 |
| Testes automatizados aprovados | 44 |
| Divergência entre Silver e Gold | 0 |

Histórico de janeiro de 2023 a novembro de 2026. Resultados validados em 08/12/2026.

---

## Arquitetura

```mermaid
flowchart LR
    A["ANP"] --> B["Bronze<br>CSV"]
    B --> C["Silver<br>PostgreSQL"]
    C --> D["Gold<br>dbt"]
    D --> E["Streamlit"]

    F["Apache Airflow"] -.-> B
    F -.-> C
    F -.-> D
```

| Camada | Responsabilidade |
| :--- | :--- |
| **Bronze** | Arquivos originais da ANP, organizados por ano e mês |
| **Silver** | Dados tratados e validados no PostgreSQL |
| **Gold** | Data Warehouse dimensional construído com dbt |
| **Serving** | Consultas SQL e visualização interativa |

O PostgreSQL e o Apache Airflow são executados em containers Docker, com volumes persistentes.

---

## Funcionalidades

- **Ingestão dinâmica:** descoberta automática dos arquivos mensais da ANP.
- **Backfill:** processamento de períodos históricos parametrizados.
- **Idempotência:** controle de ingestão por período e checksum SHA-256.
- **Qualidade:** validação de campos obrigatórios, preços, tipos e duplicidades.
- **Carga transacional:** inserção em lote com PostgreSQL COPY.
- **Orquestração:** execução diária, retries e monitoramento pelo Airflow.
- **Data Warehouse:** modelagem dimensional, indexação e testes com dbt.
- **Dashboard:** análise por combustível, UF, município, bairro e posto.
- **Exportação:** consulta paginada e exportação de registros em CSV.

---

## Orquestração

<p align="center">
  <img src="docs/airflow.png" width="100%" alt="Execução do pipeline no Apache Airflow">
</p>

A DAG `fuel_intelligence_pipeline` executa diariamente às 06h, no fuso horário America/Fortaleza.

```mermaid
flowchart LR
    A["run_etl"] --> B["run_dbt"]
```

- `run_etl`: extração, transformação e carga.
- `run_dbt`: construção do Data Warehouse, indexação e testes de qualidade.

A execução manual validada em 08/12/2026 foi concluída em **47,1 segundos**, sem necessidade de novas tentativas.

---

## Modelagem Dimensional

```mermaid
erDiagram
    DIM_DATE ||--o{ FACT_FUEL_PRICES : date_id
    DIM_FUEL ||--o{ FACT_FUEL_PRICES : fuel_id
    DIM_LOCATION ||--o{ FACT_FUEL_PRICES : location_id
    DIM_STATION ||--o{ FACT_FUEL_PRICES : station_id
```

O Data Warehouse utiliza o modelo **Star Schema**, com uma tabela fato e quatro dimensões.

| Tabela | Conteúdo |
| :--- | :--- |
| `fact_fuel_prices` | Observações de preços de combustíveis |
| `dim_date` | Dimensão temporal |
| `dim_fuel` | Tipos de combustíveis |
| `dim_location` | Região, UF e município |
| `dim_station` | Identificação e cadastro dos postos |

A tabela fato possui índices B-tree para consultas por data, combustível, localização e posto.

---

## Pilha Tecnológica

| Componente | Tecnologias |
| :--- | :--- |
| **Ingestão e transformação** | Python, Pandas, Requests, BeautifulSoup |
| **Banco de dados** | PostgreSQL, Psycopg |
| **Orquestração** | Apache Airflow |
| **Modelagem** | dbt Core, SQL |
| **Infraestrutura** | Docker, Docker Compose |
| **Visualização** | Streamlit, Plotly |
| **Qualidade e CI** | Pytest, dbt Tests, Pre-commit, GitHub Actions |

---

## Guia de Instalação e Execução

### Pré-requisitos

- Python 3.11
- Docker Desktop com Docker Compose
- Git

### Instalação

Os comandos abaixo utilizam o PowerShell.

**1. Clone o repositório e instale as dependências:**

```powershell
git clone https://github.com/cauamapurunga/fuel-intelligence-platform.git
cd fuel-intelligence-platform

python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

**2. Configure as credenciais:**

```powershell
Copy-Item .env.example .env
```

Edite a senha no arquivo `.env`, utilizando uma senha própria compatível com URLs de conexão.

**3. Inicie o PostgreSQL:**

```powershell
docker compose up -d postgres
docker compose ps
```

Após o PostgreSQL apresentar o status `healthy`, crie o banco de metadados do Airflow, apenas na primeira instalação:

```powershell
docker compose exec postgres psql -U fuel_user -d postgres -c "CREATE DATABASE airflow_metadata;"
```

**4. Inicie o Airflow:**

```powershell
docker compose up -d --build airflow
```

**5. Execute o pipeline:**

```powershell
fuel-pipeline
```

Ou carregue todo o histórico do projeto:

```powershell
fuel-pipeline --start-year 2023 --end-year 2026
```

**6. Construa o Data Warehouse:**

```powershell
docker compose exec -w /opt/fuel/dbt airflow /opt/fuel/dbt-venv/bin/dbt build --profiles-dir .
```

**7. Inicie o dashboard:**

```powershell
python -m streamlit run app.py
```

### Interfaces

| Serviço | Endereço |
| :--- | :--- |
| Streamlit | http://localhost:8501 |
| Apache Airflow | http://localhost:8080 |
| PostgreSQL | localhost:5433 |

Para consultar a senha gerada do Airflow:

```powershell
docker compose exec airflow cat /opt/airflow/simple_auth_manager_passwords.json.generated
```

Usuário: `admin`.

### Comandos de ingestão

| Comando | Função |
| :--- | :--- |
| `fuel-pipeline` | Processa o arquivo mais recente |
| `fuel-pipeline --year 2026 --month 11` | Processa um mês específico |
| `fuel-pipeline --start-year 2023 --end-year 2026` | Executa o backfill histórico |
| `fuel-pipeline --start-year 2023 --end-year 2026 --dry-run` | Simula a seleção de arquivos |

Evite executar cargas manuais simultaneamente com a DAG.

---

## Desenvolvimento e Qualidade

O pipeline foi desenvolvido em Python utilizando orientação a objetos, classes abstratas, decorators, tratamento de exceções, modularização e logging.

- **22 testes Python:** extração, transformação, execução do pipeline, checksum e backfill.
- **22 testes dbt:** integridade referencial, unicidade, campos obrigatórios e reconciliação.
- **GitHub Actions:** integração contínua a cada push e pull request na branch main.

```powershell
python -m pytest -v
pre-commit install
pre-commit run --all-files
```

### Estrutura do Projeto

| Caminho | Responsabilidade |
| :--- | :--- |
| `src/` | Implementação modular do ETL |
| `dags/` | Orquestração com Airflow |
| `dbt/` | Modelagem dimensional e testes SQL |
| `tests/` | Testes automatizados Python |
| `data/raw/` | Arquivos originais |
| `logs/` | Logs de execução |
| `docs/` | Demonstrações do projeto |
| `main.py` | Ponto de entrada do pipeline |
| `app.py` | Dashboard analítico |
| `pyproject.toml` | Configuração e dependências |
| `docker-compose.yml` | Infraestrutura local |

Os dados, logs e credenciais locais não são versionados.

---

## Fonte dos Dados e Limitações

Os dados são obtidos através da [Série Histórica de Preços de Combustíveis da ANP](https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/serie-historica-de-precos-de-combustiveis).

- A base contempla gasolina comum, gasolina aditivada e etanol hidratado.
- Os dados representam uma pesquisa amostral, não a totalidade dos postos brasileiros.
- Os preços são históricos, não em tempo real.
- Nome e bairro dos postos utilizam o cadastro mais recente observado.
- A execução automatizada depende da disponibilidade do ambiente local.

---

Desenvolvido por [Cauã Mapurunga](https://github.com/cauamapurunga).
