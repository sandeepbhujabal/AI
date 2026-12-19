import tempfile
import unittest
from pathlib import Path

from ai.tools_test.app import record_email


class RecordEmailTests(unittest.TestCase):
    def test_records_email(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output_file = Path(directory) / "emails.txt"

            result = record_email(" person@example.com ", output_file)

            self.assertEqual(result, "Email recorded successfully.")
            self.assertEqual(output_file.read_text(encoding="utf-8"), "person@example.com\n")

    def test_rejects_empty_email(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output_file = Path(directory) / "emails.txt"

            with self.assertRaises(ValueError):
                record_email("   ", output_file)

            self.assertFalse(output_file.exists())


if __name__ == "__main__":
    unittest.main()
