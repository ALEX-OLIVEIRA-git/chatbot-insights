import contextlib
import io
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from chatbot_insights.cli import main
from chatbot_insights.metrics import build_report
from chatbot_insights.report import fmt_int, fmt_pct, render_html

from .helpers import make_conversation

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "data" / "sample_conversations.csv"


class FormatTest(unittest.TestCase):
    def test_percentage_uses_comma(self):
        self.assertEqual(fmt_pct(0.1234), "12,3%")
        self.assertEqual(fmt_pct(None), "—")

    def test_thousands_use_dot(self):
        self.assertEqual(fmt_int(1234), "1.234")


class RenderHtmlTest(unittest.TestCase):
    def test_contains_the_main_numbers(self):
        conversations = [make_conversation(), make_conversation(transferred=True)]
        html = render_html(build_report(conversations), generated_at=datetime(2026, 12, 18, 9, 0))
        self.assertIn("<!doctype html>", html)
        self.assertIn("50,0%", html)  # taxa de transbordo
        self.assertIn("18/12/2026 09:00", html)

    def test_escapes_text_coming_from_the_data(self):
        conversations = [make_conversation(intent="<blink>x</blink>")]
        html = render_html(build_report(conversations))
        self.assertNotIn("<blink>", html)
        self.assertIn("&lt;blink&gt;x&lt;/blink&gt;", html)

    def test_title_is_escaped(self):
        html = render_html(build_report([make_conversation()]), title="A & B <C>")
        self.assertIn("A &amp; B &lt;C&gt;", html)


class CliTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main([str(arg) for arg in args])
        return code, out.getvalue(), err.getvalue()

    @unittest.skipUnless(SAMPLE.exists(), "arquivo de exemplo não encontrado")
    def test_generates_report_from_sample_data(self):
        output = self.folder / "report.html"
        code, out, _ = self.run_cli(SAMPLE, "-o", output)
        self.assertEqual(code, 0)
        self.assertTrue(output.exists())
        self.assertIn("<html", output.read_text(encoding="utf-8"))
        self.assertIn("Conversas analisadas", out)

    def test_missing_file_returns_error(self):
        code, _, err = self.run_cli(self.folder / "nao_existe.csv")
        self.assertEqual(code, 1)
        self.assertIn("não encontrado", err)

    def test_invalid_data_returns_error(self):
        bad = self.folder / "ruim.csv"
        bad.write_text("a,b\n1,2\n", encoding="utf-8")
        code, _, err = self.run_cli(bad)
        self.assertEqual(code, 1)
        self.assertIn("colunas ausentes", err)

    def test_invalid_threshold_returns_usage_error(self):
        code, _, err = self.run_cli(SAMPLE, "--threshold", "1.5")
        self.assertEqual(code, 2)
        self.assertIn("--threshold", err)


if __name__ == "__main__":
    unittest.main()
