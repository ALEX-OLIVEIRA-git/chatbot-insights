"""Leitura e validação do CSV de conversas."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

REQUIRED_COLUMNS = (
    "conversation_id",
    "timestamp",
    "channel",
    "user_message",
    "intent",
    "confidence",
    "transferred",
    "satisfaction",
)

TRUE_VALUES = {"yes", "y", "true", "1", "sim", "s"}
FALSE_VALUES = {"no", "n", "false", "0", "nao", "não"}


class DataError(ValueError):
    """Problema no formato ou no conteúdo do arquivo de entrada."""


@dataclass(frozen=True)
class Conversation:
    """Uma conversa (ou uma mensagem principal) registrada pelo chatbot."""

    conversation_id: str
    timestamp: datetime
    channel: str
    user_message: str
    intent: str
    confidence: float  # de 0 a 1, como o Watson Assistant e similares informam
    transferred: bool  # True quando houve transbordo para atendimento humano
    satisfaction: int | None  # nota de 1 a 5; None quando o usuário não avaliou


def parse_bool(value: str) -> bool:
    """Converte textos como 'sim', 'yes' ou 'true' em bool."""
    text = value.strip().lower()
    if text in TRUE_VALUES:
        return True
    if text in FALSE_VALUES:
        return False
    raise ValueError(f"valor sim/não inválido: {value!r}")


def parse_conversation(row: dict[str, str]) -> Conversation:
    """Converte uma linha do CSV em Conversation, validando cada campo."""
    confidence = float(row["confidence"].replace(",", "."))
    if not 0 <= confidence <= 1:
        raise ValueError(f"confidence deve estar entre 0 e 1, mas veio {confidence}")

    rating_text = row["satisfaction"].strip()
    satisfaction = int(rating_text) if rating_text else None
    if satisfaction is not None and not 1 <= satisfaction <= 5:
        raise ValueError(f"satisfaction deve estar entre 1 e 5, mas veio {satisfaction}")

    return Conversation(
        conversation_id=row["conversation_id"].strip(),
        timestamp=datetime.fromisoformat(row["timestamp"].strip()),
        channel=row["channel"].strip() or "desconhecido",
        user_message=row["user_message"].strip(),
        intent=row["intent"].strip(),
        confidence=confidence,
        transferred=parse_bool(row["transferred"]),
        satisfaction=satisfaction,
    )


def load_conversations(path: str | Path) -> list[Conversation]:
    """Lê o CSV inteiro e devolve a lista de conversas.

    Levanta DataError com a linha do problema quando algo estiver errado.
    """
    with open(path, newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        missing = [name for name in REQUIRED_COLUMNS if name not in (reader.fieldnames or [])]
        if missing:
            raise DataError("colunas ausentes: " + ", ".join(missing))

        conversations = []
        # a linha 1 é o cabeçalho, então os dados começam na linha 2
        for line_number, row in enumerate(reader, start=2):
            try:
                conversations.append(parse_conversation(row))
            except (ValueError, KeyError, TypeError, AttributeError) as error:
                raise DataError(f"linha {line_number}: {error}") from error

    if not conversations:
        raise DataError("o arquivo não tem nenhuma conversa")
    return conversations
