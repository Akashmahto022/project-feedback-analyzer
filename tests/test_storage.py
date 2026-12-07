import tempfile
import unittest
from pathlib import Path

from storage import init_db, list_analyses, save_analysis


class StorageTests(unittest.TestCase):
    def test_saved_analyses_survive_new_connections(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            db_path = Path(directory) / "feedback.db"
            init_db(db_path)
            save_analysis("Great coffee", "positive", 5, "coffee", db_path)
            save_analysis("Slow service", "negative", 2, "service", db_path)

            saved = list_analyses(db_path)

        self.assertEqual(len(saved), 2)
        self.assertEqual(saved[0]["review"], "Slow service")
        self.assertEqual(saved[0]["score"], 2)
        self.assertEqual(saved[1]["sentiment"], "positive")
        self.assertIn("analyzed_at", saved[0])


if __name__ == "__main__":
    unittest.main()
