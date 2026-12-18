import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from chatbot_insights.loader import DataError, load_conversations, parse_bool

HEADER = "conversation_id,timestamp,channel,user_message,intent,confidence,transferred,satisfaction\n"
GOOD_ROW = "C1,2026-12-01T10:00:00,site,onde está meu pedido,order_status,0.91,no,5\n"


class ParseBoolTest(unittest.TestCase):
    def test_accepts_portuguese_and_english(self):
        for value in ("sim", "Yes", "TRUE", "1"):
            self.assertTrue(parse_bool(value), value)
        for value in ("não", "nao", "No", "false", "0"):
            self.assertFalse(parse_bool(value), value)

    def test_rejects_unknown_value(self):
        with self.assertRaises(ValueError):
            parse_bool("talvez")


class LoadConversationsTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "conversas.csv"

    def write(self, content: str) -> Path:
        self.path.write_text(content, encoding="utf-8")
        return self.path

    def test_loads_a_valid_row(self):
        conversations = load_conversations(self.write(HEADER + GOOD_ROW))
        self.assertEqual(len(conversations), 1)
        first = conversations[0]
        self.assertEqual(first.conversation_id, "C1")
        self.assertEqual(first.timestamp, datetime(2026, 12, 1, 10, 0))
        self.assertEqual(first.confidence, 0.91)
        self.assertFalse(first.transferred)
        self.assertEqual(first.satisfaction, 5)

    def test_empty_satisfaction_becomes_none(self):
        row = "C1,2026-12-01T10:00:00,site,oi,fallback,0.1,sim,\n"
        conversation = load_conversations(self.write(HEADER + row))[0]
        self.assertIsNone(conversation.satisfaction)
        self.assertTrue(conversation.transferred)

    def test_accepts_comma_as_decimal_separator(self):
        row = 'C1,2026-12-01T10:00:00,site,oi,fallback,"0,25",no,\n'
        self.assertEqual(load_conversations(self.write(HEADER + row))[0].confidence, 0.25)

    def test_missing_column_is_reported(self):
        content = "conversation_id,timestamp\nC1,2026-12-01T10:00:00\n"
        with self.assertRaisesRegex(DataError, "colunas ausentes"):
            load_conversations(self.write(content))

    def test_invalid_confidence_reports_the_line(self):
        row = "C1,2026-12-01T10:00:00,site,oi,fallback,1.5,no,\n"
        with self.assertRaisesRegex(DataError, "linha 2"):
            load_conversations(self.write(HEADER + row))

    def test_invalid_date_reports_the_right_line(self):
        bad = "C2,ontem,site,oi,fallback,0.2,no,\n"
        with self.assertRaisesRegex(DataError, "linha 3"):
            load_conversations(self.write(HEADER + GOOD_ROW + bad))

    def test_rating_out_of_range_is_rejected(self):
        row = "C1,2026-12-01T10:00:00,site,oi,fallback,0.2,no,9\n"
        with self.assertRaisesRegex(DataError, "satisfaction"):
            load_conversations(self.write(HEADER + row))

    def test_file_without_rows_is_rejected(self):
        with self.assertRaisesRegex(DataError, "nenhuma conversa"):
            load_conversations(self.write(HEADER))


if __name__ == "__main__":
    unittest.main()
