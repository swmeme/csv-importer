import argparse
import sqlite3
import sys
from pathlib import Path

import pandas as pd

COLUMNS = ["id", "cliente", "valor", "data"]


def parse_value(value):
    if pd.isna(value):
        return None

    text = str(value).strip().replace("R$", "").replace(" ", "")
    if not text:
        return None

    if "," in text:
        text = text.replace(".", "").replace(",", ".")

    try:
        return float(text)
    except ValueError:
        return None


def parse_date(value):
    if pd.isna(value) or not str(value).strip():
        return pd.NaT

    text = str(value).strip()
    day_first = "/" in text or "." in text
    return pd.to_datetime(text, errors="coerce", dayfirst=day_first)


def read_csv(path):
    for encoding in ("utf-8-sig", "latin-1"):
        try:
            return pd.read_csv(
                path, sep=None, engine="python", encoding=encoding, dtype=str
            )
        except UnicodeDecodeError:
            continue
    raise ValueError("Não foi possível ler o arquivo em UTF-8 ou Latin-1.")


def validate(data):
    data = data.copy()
    data.columns = [str(column).strip().lower() for column in data.columns]

    missing_columns = [column for column in COLUMNS if column not in data.columns]
    if missing_columns:
        raise ValueError(f"Colunas ausentes: {', '.join(missing_columns)}")

    for column in ("cliente", "valor", "data"):
        data[column] = data[column].fillna("").astype(str).str.strip()

    data["id_number"] = pd.to_numeric(data["id"], errors="coerce")
    data["value_number"] = data["valor"].map(parse_value)
    data["date_value"] = data["data"].map(parse_date)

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

    data["motivo"] = data.apply(rejection_reason, axis=1)
    return data


def import_file(csv_path, database_path, rejected_path):
    data = validate(read_csv(csv_path))
    valid_rows = data[data["motivo"] == ""].copy()

    duplicates = valid_rows[valid_rows.duplicated("id_number", keep="first")][
        COLUMNS
    ].copy()
    duplicates["motivo"] = "id duplicado"

    valid_rows = valid_rows.drop_duplicates("id_number", keep="first")
    invalid_rows = data[data["motivo"] != ""][COLUMNS + ["motivo"]].copy()
    rejected_rows = pd.concat([invalid_rows, duplicates], ignore_index=True)

    connection = sqlite3.connect(database_path)
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS vendas (
                id INTEGER PRIMARY KEY,
                cliente TEXT NOT NULL,
                valor REAL NOT NULL,
                data TEXT NOT NULL
            )
            """
        )
        values = [
            (
                int(row.id_number),
                row.cliente,
                float(row.value_number),
                row.date_value.date().isoformat(),
            )
            for row in valid_rows.itertuples()
        ]
        connection.executemany(
            "INSERT OR REPLACE INTO vendas (id, cliente, valor, data) "
            "VALUES (?, ?, ?, ?)",
            values,
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    rejected_rows.to_csv(rejected_path, index=False, encoding="utf-8-sig")
    return len(data), len(valid_rows), len(rejected_rows)


def main():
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
