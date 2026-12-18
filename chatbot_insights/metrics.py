"""Cálculo dos indicadores. Só funções puras: recebem dados e devolvem resultados."""

from __future__ import annotations

import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime

from .loader import Conversation

FALLBACK_INTENT = "fallback"  # intenção que o bot usa quando não entende a mensagem
DEFAULT_THRESHOLD = 0.4  # abaixo desta confiança, a mensagem conta como não reconhecida
MIN_INTENT_SAMPLES = 5  # intenções com menos conversas que isso não entram no ranking de confiança

# palavras comuns que não ajudam a descobrir o assunto (já sem acentos)
STOPWORDS = {
    "que", "para", "pra", "por", "com", "uma", "um", "meu", "minha", "meus", "minhas",
    "nao", "mais", "como", "quero", "queria", "gostaria", "preciso", "onde", "esta",
    "estou", "foi", "ser", "tem", "tenho", "dos", "das", "nos", "nas", "aos", "isso",
    "esse", "essa", "seu", "sua", "mas", "ainda", "muito", "vou", "pode", "ver",
    "fazer", "favor", "voce", "voces", "oi", "ola", "bom", "dia", "tarde", "noite",
}


@dataclass(frozen=True)
class Summary:
    total: int
    first_date: datetime
    last_date: datetime
    fallback_count: int
    fallback_rate: float
    transfer_count: int
    transfer_rate: float
    average_confidence: float
    rated_count: int
    csat: float | None  # parcela das notas 4 e 5 entre as conversas avaliadas


@dataclass(frozen=True)
class IntentStats:
    intent: str
    count: int
    share: float
    average_confidence: float
    transfer_count: int
    transfer_rate: float


@dataclass(frozen=True)
class ChannelStats:
    channel: str
    count: int
    fallback_rate: float
    transfer_rate: float


@dataclass(frozen=True)
class Report:
    summary: Summary
    intents: list[IntentStats]
    weakest_intents: list[IntentStats]
    transfer_hotspots: list[IntentStats]
    unrecognized: list[tuple[str, int]]
    keywords: list[tuple[str, int]]
    channels: list[ChannelStats]


def safe_ratio(part: int | float, whole: int | float) -> float:
    """Divisão que devolve 0 quando o divisor é zero."""
    return part / whole if whole else 0.0


def is_fallback(conversation: Conversation, threshold: float) -> bool:
    """Não reconhecida: intenção fallback ou confiança abaixo do limite."""
    return conversation.intent == FALLBACK_INTENT or conversation.confidence < threshold


def normalize_text(text: str) -> str:
    """Minúsculas, sem acentos nem pontuação. Agrupa 'Não caiu!!' com 'nao caiu'."""
    decomposed = unicodedata.normalize("NFKD", text.lower())
    without_accents = "".join(char for char in decomposed if not unicodedata.combining(char))
    letters_only = re.sub(r"[^a-z0-9\s]", " ", without_accents)
    return " ".join(letters_only.split())


def extract_keywords(messages: list[str], top: int) -> list[tuple[str, int]]:
    """Palavras mais frequentes nas mensagens, ignorando as muito comuns."""
    counter: Counter[str] = Counter()
    for message in messages:
        for word in normalize_text(message).split():
            if len(word) >= 3 and word not in STOPWORDS:
                counter[word] += 1
    return counter.most_common(top)


def _intent_stats(intent: str, items: list[Conversation], total: int) -> IntentStats:
    transfers = sum(1 for item in items if item.transferred)
    return IntentStats(
        intent=intent,
        count=len(items),
        share=safe_ratio(len(items), total),
        average_confidence=safe_ratio(sum(item.confidence for item in items), len(items)),
        transfer_count=transfers,
        transfer_rate=safe_ratio(transfers, len(items)),
    )


def build_report(
    conversations: list[Conversation],
    threshold: float = DEFAULT_THRESHOLD,
    top: int = 10,
) -> Report:
    """Calcula todos os indicadores do relatório."""
    if not conversations:
        raise ValueError("não há conversas para analisar")

    total = len(conversations)
    fallbacks = [item for item in conversations if is_fallback(item, threshold)]
    transfers = sum(1 for item in conversations if item.transferred)
    ratings = [item.satisfaction for item in conversations if item.satisfaction is not None]
    csat = safe_ratio(sum(1 for rating in ratings if rating >= 4), len(ratings)) if ratings else None
    dates = [item.timestamp for item in conversations]

    summary = Summary(
        total=total,
        first_date=min(dates),
        last_date=max(dates),
        fallback_count=len(fallbacks),
        fallback_rate=safe_ratio(len(fallbacks), total),
        transfer_count=transfers,
        transfer_rate=safe_ratio(transfers, total),
        average_confidence=safe_ratio(sum(item.confidence for item in conversations), total),
        rated_count=len(ratings),
        csat=csat,
    )

    by_intent: dict[str, list[Conversation]] = defaultdict(list)
    for item in conversations:
        by_intent[item.intent].append(item)
    all_intents = sorted(
        (_intent_stats(name, items, total) for name, items in by_intent.items()),
        key=lambda stats: (-stats.count, stats.intent),
    )

    weakest = sorted(
        (
            stats
            for stats in all_intents
            if stats.intent != FALLBACK_INTENT and stats.count >= MIN_INTENT_SAMPLES
        ),
        key=lambda stats: (stats.average_confidence, stats.intent),
    )
    hotspots = sorted(
        (stats for stats in all_intents if stats.transfer_count > 0),
        key=lambda stats: (-stats.transfer_count, stats.intent),
    )

    messages = [item.user_message for item in fallbacks]
    unrecognized = Counter(
        normalize_text(message) for message in messages if normalize_text(message)
    ).most_common(top)

    by_channel: dict[str, list[Conversation]] = defaultdict(list)
    for item in conversations:
        by_channel[item.channel].append(item)
    channels = sorted(
        (
            ChannelStats(
                channel=name,
                count=len(items),
                fallback_rate=safe_ratio(
                    sum(1 for item in items if is_fallback(item, threshold)), len(items)
                ),
                transfer_rate=safe_ratio(sum(1 for item in items if item.transferred), len(items)),
            )
            for name, items in by_channel.items()
        ),
        key=lambda stats: (-stats.count, stats.channel),
    )

    return Report(
        summary=summary,
        intents=all_intents[:top],
        weakest_intents=weakest[:top],
        transfer_hotspots=hotspots[:top],
        unrecognized=unrecognized,
        keywords=extract_keywords(messages, top),
        channels=channels,
    )
