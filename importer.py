import argparse
import sqlite3
import sys
from pathlib import Path

import pandas as pd

COLUMNS = ["id", "cliente", "valor", "data"]


def parse_value(value):
    """Converte 1500.50 ou 1.200,00 em número; devolve None se for inválido."""
    if pd.isna(value):
        return None

    text = str(value).strip().replace("R$", "").replace(" ", "")
    if not text:
        return None

    # No formato brasileiro, o ponto separa milhares e a vírgula separa centavos.
    if "," in text:
        text = text.replace(".", "").replace(",", ".")

    try:
        return float(text)
    except ValueError:
        return None


def parse_date(value):
    """Aceita datas ISO (2024-01-10) e brasileiras (10/01/2024)."""
    if pd.isna(value) or not str(value).strip():
        return pd.NaT

    text = str(value).strip()
    day_first = "/" in text or "." in text
    return pd.to_datetime(text, errors="coerce", dayfirst=day_first)


def read_csv(path):
    """Tenta UTF-8 primeiro e Latin-1 depois, detectando o separador."""
    for encoding in ("utf-8-sig", "latin-1"):
        try:
            return pd.read_csv(
                path, sep=None, engine="python", encoding=encoding, dtype=str
            )
        except UnicodeDecodeError:
            continue
    raise ValueError("Não foi possível ler o arquivo em UTF-8 ou Latin-1.")


def validate(sales_rows):
    """Confere colunas, tipos e campos obrigatórios e marca o motivo da rejeição."""
    sales_rows = sales_rows.copy()
    sales_rows.columns = [
        str(column).strip().lower() for column in sales_rows.columns
    ]

    missing_columns = [
        column for column in COLUMNS if column not in sales_rows.columns
    ]
    if missing_columns:
        raise ValueError(f"Colunas ausentes: {', '.join(missing_columns)}")

    for column in ("cliente", "valor", "data"):
        sales_rows[column] = (
            sales_rows[column].fillna("").astype(str).str.strip()
        )

    sales_rows["id_number"] = pd.to_numeric(
        sales_rows["id"], errors="coerce"
    )
    sales_rows["value_number"] = sales_rows["valor"].map(parse_value)
    sales_rows["date_value"] = sales_rows["data"].map(parse_date)

    def rejection_reason(row):
        reasons = []
        if pd.isna(row["id_number"]):
            reasons.append("id inválido")
        if not row["cliente"]:
            reasons.append("cliente vazio")
        if pd.isna(row["value_number"]) or row["value_number"] <= 0:
            reasons.append("valor inválido")
        if pd.isna(row["date_value"]):
            reasons.append("data inválida")
        return "; ".join(reasons)

    sales_rows["motivo"] = sales_rows.apply(rejection_reason, axis=1)
    return sales_rows


def import_file(csv_path, database_path, rejected_path):
    """Valida o CSV, grava os válidos e cria um relatório com os rejeitados."""
    sales_rows = validate(read_csv(csv_path))
    valid_sales = sales_rows[sales_rows["motivo"] == ""].copy()

    # O primeiro ID é mantido; ocorrências seguintes são registradas como duplicadas.
    duplicate_sales = valid_sales[
        valid_sales.duplicated("id_number", keep="first")
    ][COLUMNS].copy()
    duplicate_sales["motivo"] = "id duplicado"

    valid_sales = valid_sales.drop_duplicates("id_number", keep="first")
    invalid_sales = sales_rows[sales_rows["motivo"] != ""][
        COLUMNS + ["motivo"]
    ].copy()
    rejected_sales = pd.concat(
        [invalid_sales, duplicate_sales], ignore_index=True
    )

    database_connection = sqlite3.connect(database_path)
    try:
        database_connection.execute(
            """
            CREATE TABLE IF NOT EXISTS vendas (
                id INTEGER PRIMARY KEY,
                cliente TEXT NOT NULL,
                valor REAL NOT NULL,
                data TEXT NOT NULL
            )
            """
        )
        database_rows = [
            (
                int(row.id_number),
                row.cliente,
                float(row.value_number),
                row.date_value.date().isoformat(),
            )
            for row in valid_sales.itertuples()
        ]
        # A transação garante que uma falha não deixe parte do lote gravada.
        database_connection.executemany(
            "INSERT OR REPLACE INTO vendas (id, cliente, valor, data) "
            "VALUES (?, ?, ?, ?)",
            database_rows,
        )
        database_connection.commit()
    except Exception:
        database_connection.rollback()
        raise
    finally:
        database_connection.close()

    rejected_sales.to_csv(rejected_path, index=False, encoding="utf-8-sig")
    return len(sales_rows), len(valid_sales), len(rejected_sales)


def main():
    """Lê os argumentos da linha de comando e mostra um resumo da importação."""
    parser = argparse.ArgumentParser(
        description="Valida um CSV e importa as linhas válidas para SQLite."
    )
    parser.add_argument("csv", help="Caminho do CSV de entrada")
    parser.add_argument("--db", default="vendas.db", help="Banco SQLite")
    parser.add_argument(
        "--rejected", default="rejeitados.csv", help="Arquivo de rejeições"
    )
    args = parser.parse_args()

    try:
        read_count, imported_count, rejected_count = import_file(
            args.csv, args.db, args.rejected
        )
    except (ValueError, FileNotFoundError) as error:
        print(f"Erro: {error}", file=sys.stderr)
        return 1

    print(f"Linhas lidas: {read_count}")
    print(f"Importadas: {imported_count}")
    print(f"Rejeitadas: {rejected_count}")
    print(f"Relatório: {args.rejected}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
