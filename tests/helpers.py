from datetime import datetime

from chatbot_insights.loader import Conversation


def make_conversation(**overrides) -> Conversation:
    """Cria uma conversa de teste; passe só os campos que importam para o teste."""
    values = dict(
        conversation_id="C1",
        timestamp=datetime(2026, 12, 1, 10, 0),
        channel="site",
        user_message="onde está meu pedido",
        intent="order_status",
        confidence=0.9,
        transferred=False,
        satisfaction=None,
    )
    values.update(overrides)
    return Conversation(**values)
