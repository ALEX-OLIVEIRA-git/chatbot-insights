"""Gera dados FICTÍCIOS de um chatbot de app de entregas, para testar e demonstrar o projeto.

Uso:  python scripts/generate_sample_data.py
Saída: data/sample_conversations.csv  (a semente fixa gera sempre o mesmo arquivo)
"""

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

SEED = 42
TOTAL = 600
START = datetime(2026, 11, 23)
DAYS = 14

# intenção -> (peso, confiança média, chance de transbordo, mensagens)
INTENTS = {
    "order_status": (30, 0.90, 0.06, [
        "onde está meu pedido", "qual o status do meu pedido?", "meu pedido já saiu para entrega?",
        "quanto tempo falta para chegar meu pedido", "rastrear pedido", "meu pedido atrasou",
    ]),
    "cancel_order": (10, 0.84, 0.15, [
        "quero cancelar meu pedido", "como cancelo o pedido?", "cancelar compra",
        "preciso cancelar o pedido de hoje",
    ]),
    "invoice_copy": (8, 0.80, 0.05, [
        "segunda via da nota fiscal", "preciso da nota fiscal do pedido",
        "enviar nota fiscal por e-mail", "cadê minha nota fiscal",
    ]),
    "change_address": (9, 0.62, 0.25, [
        "quero mudar o endereço de entrega", "errei o endereço do pedido", "alterar endereço",
        "trocar o local de entrega",
    ]),
    "payment_methods": (12, 0.78, 0.04, [
        "quais formas de pagamento vocês aceitam", "aceita pix?", "posso pagar com vale refeição",
        "dá para parcelar no cartão?",
    ]),
    "talk_to_agent": (8, 0.88, 0.95, [
        "quero falar com um atendente", "falar com uma pessoa", "atendente humano por favor",
        "me transfere para um atendente",
    ]),
}

# mensagens que o bot não entende (o relatório deve revelar quais são as mais comuns)
FALLBACK_MESSAGES = [
    ("meu reembolso ainda não caiu", 10),
    ("recebi o pedido errado", 8),
    ("o cupom de desconto não funcionou", 7),
    ("o entregador não encontrou meu endereço", 6),
    ("quero trocar o produto", 5),
    ("faltou um item no meu pedido", 4),
    ("cobraram duas vezes no cartão", 3),
    ("asdf", 1),
    ("kkkk", 1),
    ("oi", 1),
]
FALLBACK_WEIGHT = 15
FALLBACK_TRANSFER_CHANCE = 0.55

CHANNELS = [("whatsapp", 55), ("site", 30), ("app", 15)]


def add_noise(text: str, rng: random.Random) -> str:
    """Varia maiúsculas e pontuação, como pessoas reais escrevem."""
    roll = rng.random()
    if roll < 0.15:
        return text.upper()
    if roll < 0.35:
        return text.capitalize() + rng.choice(["", "!", "?", "."])
    if roll < 0.40:
        return text + " por favor"
    return text


def weighted_choice(rng: random.Random, options):
    values, weights = zip(*options)
    return rng.choices(values, weights=weights, k=1)[0]


def make_row(index: int, rng: random.Random) -> dict:
    kinds = [(name, data[0]) for name, data in INTENTS.items()] + [("fallback", FALLBACK_WEIGHT)]
    intent = weighted_choice(rng, kinds)

    if intent == "fallback":
        message = weighted_choice(rng, FALLBACK_MESSAGES)
        confidence = rng.uniform(0.05, 0.35)
        transfer_chance = FALLBACK_TRANSFER_CHANCE
    else:
        _, average, transfer_chance, messages = INTENTS[intent]
        message = rng.choice(messages)
        confidence = min(0.99, max(0.45, rng.gauss(average, 0.07)))
        if rng.random() < 0.04:  # alguns acertos com confiança baixa
            confidence = rng.uniform(0.30, 0.39)

    if intent == "fallback":
        rating_weights = [30, 25, 25, 15, 5]
    else:
        rating_weights = [4, 6, 15, 35, 40]
    rating = ""
    if rng.random() < 0.35:
        rating = rng.choices([1, 2, 3, 4, 5], weights=rating_weights, k=1)[0]

    moment = START + timedelta(
        days=rng.randrange(DAYS), hours=rng.randint(8, 21), minutes=rng.randrange(60), seconds=rng.randrange(60)
    )
    return {
        "conversation_id": f"C{index:04d}",
        "timestamp": moment.isoformat(timespec="seconds"),
        "channel": weighted_choice(rng, CHANNELS),
        "user_message": add_noise(message, rng),
        "intent": intent,
        "confidence": f"{confidence:.2f}",
        "transferred": "yes" if rng.random() < transfer_chance else "no",
        "satisfaction": rating,
    }


def main() -> None:
    rng = random.Random(SEED)
    rows = [make_row(index, rng) for index in range(1, TOTAL + 1)]
    rows.sort(key=lambda row: row["timestamp"])
    for number, row in enumerate(rows, start=1):  # renumera na ordem do tempo
        row["conversation_id"] = f"C{number:04d}"

    output = Path(__file__).resolve().parent.parent / "data" / "sample_conversations.csv"
    output.parent.mkdir(exist_ok=True)
    with open(output, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} conversas fictícias salvas em {output}")


if __name__ == "__main__":
    main()
