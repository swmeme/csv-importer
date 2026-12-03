# Importador de CSV

Rotina que lê uma planilha de vendas em CSV, confere os dados e grava as linhas
válidas em um banco SQLite. As linhas com problema vão para outro arquivo, com o
motivo da rejeição.

## Aplicação no mundo real

Uma empresa recebe vendas de sistemas diferentes, às vezes em CSV separado por
vírgula, às vezes por ponto e vírgula, com valores como `1.200,00` ou `1200.00`.
Antes de analisar os números, alguém precisa importar esses arquivos sem deixar
linhas inválidas entrarem no banco. Este projeto mostra esse fluxo e registra o
que foi recusado para permitir correção.

## O que faz

- aceita CSV separado por vírgula ou ponto e vírgula;
- tenta ler arquivos UTF-8 e Latin-1;
- aceita valores como `1500.50` e `1.200,00`;
- verifica ID, cliente, valor e data;
- rejeita IDs repetidos, mantendo a primeira linha;
- grava os válidos em `vendas.db` e os rejeitados em `rejeitados.csv`.

## Como obter o projeto

```bash
git clone https://github.com/swmeme/csv-importer.git
cd csv-importer
```

Para atualizar uma cópia existente:

```bash
git pull
```

## Como executar no Windows

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe importer.py sample.csv
```

O programa mostra quantas linhas leu, importou e rejeitou. Abra
`rejeitados.csv` para ver o motivo de cada recusa.

## Testes

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Arquivos

- `importer.py`: leitura, validação e gravação;
- `sample.csv`: dados fictícios para demonstração;
- `tests/`: testes para entrada válida, inválida e colunas ausentes.

O projeto é um protótipo didático; não use arquivos reais de clientes sem revisar
segurança, regras de negócio e backups.
