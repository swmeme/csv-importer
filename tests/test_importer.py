import sqlite3
import tempfile
import unittest
from pathlib import Path

from importer import import_file


class ImporterTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.folder = Path(self.temporary_directory.name)

    def tearDown(self):
        self.temporary_directory.cleanup()

    def make_csv(self, content):
        path = self.folder / "input.csv"
        path.write_text(content, encoding="utf-8")
        return path

    def test_imports_valid_rows_and_parses_brazilian_value(self):
        csv_path = self.make_csv(
            'id,cliente,valor,data\n'
            '1,Ana,1500.50,2024-01-10\n'
            '2,Bruno,"1.200,00",2024-02-05\n'
        )
        database_path = self.folder / "sales.db"
        rejected_path = self.folder / "rejected.csv"

        result = import_file(csv_path, database_path, rejected_path)

        self.assertEqual(result, (2, 2, 0))

        connection = sqlite3.connect(database_path)
        try:
            rows = connection.execute(
                "SELECT id, valor FROM vendas ORDER BY id"
            ).fetchall()
        finally:
            connection.close()

        self.assertEqual(rows, [(1, 1500.5), (2, 1200.0)])

    def test_rejects_bad_rows_and_duplicate_ids(self):
        csv_path = self.make_csv(
            "id,cliente,valor,data\n"
            "1,Ana,100,2024-01-10\n"
            "2,Bruno,abc,2024-02-05\n"
            "3,Carla,200,data-invalida\n"
            "4,Diego,,2024-03-01\n"
            "1,Ana,100,2024-01-10\n"
        )

        result = import_file(
            csv_path, self.folder / "sales.db", self.folder / "rejected.csv"
        )

        self.assertEqual(result, (5, 1, 4))

    def test_reports_missing_columns(self):
        csv_path = self.make_csv("id,cliente,data\n1,Ana,2024-01-10\n")

        with self.assertRaisesRegex(ValueError, "Colunas ausentes: valor"):
            import_file(
                csv_path, self.folder / "sales.db", self.folder / "rejected.csv"
            )


if __name__ == "__main__":
    unittest.main()
