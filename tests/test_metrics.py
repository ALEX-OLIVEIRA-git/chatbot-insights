import unittest
from datetime import datetime

from chatbot_insights.metrics import (
    FALLBACK_INTENT,
    build_report,
    extract_keywords,
    is_fallback,
    normalize_text,
)

from .helpers import make_conversation


class NormalizeTextTest(unittest.TestCase):
    def test_removes_accents_case_and_punctuation(self):
        self.assertEqual(normalize_text("Meu Reembolso AINDA não caiu!!"), "meu reembolso ainda nao caiu")

    def test_collapses_extra_spaces(self):
        self.assertEqual(normalize_text("  oi    tudo   bem? "), "oi tudo bem")


class IsFallbackTest(unittest.TestCase):
    def test_fallback_intent_is_always_fallback(self):
        self.assertTrue(is_fallback(make_conversation(intent=FALLBACK_INTENT, confidence=0.99), 0.4))

    def test_low_confidence_counts_as_fallback(self):
        self.assertTrue(is_fallback(make_conversation(confidence=0.39), 0.4))

    def test_confidence_equal_to_threshold_is_recognized(self):
        self.assertFalse(is_fallback(make_conversation(confidence=0.4), 0.4))


class SummaryTest(unittest.TestCase):
    def setUp(self):
        self.conversations = [
            make_conversation(conversation_id="A", confidence=0.9),
            make_conversation(conversation_id="B", intent=FALLBACK_INTENT, confidence=0.1, transferred=True),
            make_conversation(conversation_id="C", confidence=0.3),  # abaixo do limite
            make_conversation(
                conversation_id="D", confidence=0.8, transferred=True, satisfaction=5,
                timestamp=datetime(2026, 12, 3, 9, 0),
            ),
        ]

    def test_rates_and_averages(self):
        summary = build_report(self.conversations, threshold=0.4).summary
        self.assertEqual(summary.total, 4)
        self.assertEqual(summary.fallback_count, 2)
        self.assertAlmostEqual(summary.fallback_rate, 0.5)
        self.assertEqual(summary.transfer_count, 2)
        self.assertAlmostEqual(summary.transfer_rate, 0.5)
        self.assertAlmostEqual(summary.average_confidence, 0.525)

    def test_period(self):
        summary = build_report(self.conversations).summary
        self.assertEqual(summary.first_date, datetime(2026, 12, 1, 10, 0))
        self.assertEqual(summary.last_date, datetime(2026, 12, 3, 9, 0))

    def test_csat_uses_only_rated_conversations(self):
        summary = build_report(self.conversations).summary
        self.assertEqual(summary.rated_count, 1)
        self.assertAlmostEqual(summary.csat, 1.0)

    def test_csat_is_none_without_ratings(self):
        summary = build_report([make_conversation()]).summary
        self.assertIsNone(summary.csat)

    def test_threshold_changes_fallback_rate(self):
        strict = build_report(self.conversations, threshold=0.85).summary
        self.assertEqual(strict.fallback_count, 3)  # B, C e D (0,8) ficam abaixo de 0,85

    def test_empty_list_is_rejected(self):
        with self.assertRaises(ValueError):
            build_report([])


class UnrecognizedMessagesTest(unittest.TestCase):
    def test_groups_variations_of_the_same_message(self):
        conversations = [
            make_conversation(intent=FALLBACK_INTENT, confidence=0.1, user_message="Meu reembolso não caiu"),
            make_conversation(intent=FALLBACK_INTENT, confidence=0.1, user_message="MEU REEMBOLSO NAO CAIU!!"),
            make_conversation(intent=FALLBACK_INTENT, confidence=0.1, user_message="meu reembolso nao caiu."),
            make_conversation(intent=FALLBACK_INTENT, confidence=0.1, user_message="cupom inválido"),
        ]
        report = build_report(conversations)
        self.assertEqual(report.unrecognized[0], ("meu reembolso nao caiu", 3))
        self.assertEqual(report.unrecognized[1], ("cupom invalido", 1))

    def test_recognized_messages_are_not_listed(self):
        report = build_report([make_conversation(user_message="onde está meu pedido")])
        self.assertEqual(report.unrecognized, [])

    def test_keywords_ignore_stopwords_and_short_words(self):
        keywords = extract_keywords(["quero cancelar o cupom", "o cupom não funcionou"], top=5)
        words = dict(keywords)
        self.assertEqual(words["cupom"], 2)
        self.assertNotIn("quero", words)
        self.assertNotIn("nao", words)
        self.assertNotIn("o", words)


class IntentRankingsTest(unittest.TestCase):
    def setUp(self):
        conversations = []
        conversations += [make_conversation(intent="a", confidence=0.5) for _ in range(5)]
        conversations += [make_conversation(intent="b", confidence=0.9, transferred=True) for _ in range(5)]
        conversations += [make_conversation(intent="c", confidence=0.1) for _ in range(2)]  # poucas amostras
        conversations += [make_conversation(intent=FALLBACK_INTENT, confidence=0.1, transferred=True) for _ in range(8)]
        self.report = build_report(conversations, top=10)

    def test_intents_are_sorted_by_volume(self):
        names = [stats.intent for stats in self.report.intents]
        self.assertEqual(names, [FALLBACK_INTENT, "a", "b", "c"])

    def test_weakest_intents_skip_fallback_and_small_samples(self):
        names = [stats.intent for stats in self.report.weakest_intents]
        self.assertEqual(names, ["a", "b"])

    def test_transfer_hotspots_are_sorted_by_transfers(self):
        hotspots = self.report.transfer_hotspots
        self.assertEqual([stats.intent for stats in hotspots], [FALLBACK_INTENT, "b"])
        self.assertEqual(hotspots[0].transfer_count, 8)
        self.assertAlmostEqual(hotspots[0].transfer_rate, 1.0)

    def test_top_limits_each_ranking(self):
        conversations = [make_conversation(intent=f"intent_{n}") for n in range(6)]
        self.assertEqual(len(build_report(conversations, top=3).intents), 3)


class ChannelTest(unittest.TestCase):
    def test_stats_per_channel(self):
        conversations = [
            make_conversation(channel="whatsapp", transferred=True),
            make_conversation(channel="whatsapp", confidence=0.1),
            make_conversation(channel="site"),
        ]
        channels = build_report(conversations).channels
        self.assertEqual([stats.channel for stats in channels], ["whatsapp", "site"])
        self.assertAlmostEqual(channels[0].transfer_rate, 0.5)
        self.assertAlmostEqual(channels[0].fallback_rate, 0.5)
        self.assertAlmostEqual(channels[1].fallback_rate, 0.0)


if __name__ == "__main__":
    unittest.main()
