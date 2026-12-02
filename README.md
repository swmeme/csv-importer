# Importador de CSV

Exemplo de rotina que lê um arquivo de vendas, confere os dados e grava as linhas
válidas em SQLite. As linhas inválidas vão para um segundo arquivo com o motivo
da rejeição.

## O que faz

- aceita CSV separado por vírgula ou ponto e vírgula;
- tenta ler arquivos UTF-8 e Latin-1;
- aceita valores como `1500.50` e `1.200,00`;
- verifica ID, cliente, valor e data;
- rejeita IDs repetidos, mantendo a primeira linha;
- grava os válidos em `vendas.db` e os rejeitados em `rejeitados.csv`.

## Como executar no Windows

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe importer.py sample.csv
```

O programa mostra quantas linhas leu, importou e rejeitou.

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
