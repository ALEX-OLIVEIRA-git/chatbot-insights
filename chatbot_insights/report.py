"""Geração do relatório HTML (um único arquivo, sem dependências externas)."""

from __future__ import annotations

from datetime import datetime
from html import escape

from .metrics import DEFAULT_THRESHOLD, IntentStats, Report


def fmt_pct(value: float | None) -> str:
    """0.1234 -> '12,3%'. None vira um traço."""
    if value is None:
        return "—"
    return f"{value * 100:.1f}".replace(".", ",") + "%"


def fmt_decimal(value: float) -> str:
    return f"{value:.2f}".replace(".", ",")


def fmt_int(value: int) -> str:
    """1234 -> '1.234'."""
    return f"{value:,}".replace(",", ".")


STYLE = """
:root { --bg:#f5f6f8; --panel:#fff; --ink:#101828; --muted:#566073; --line:#dce0e8; --accent:#2f4bff; --bar:#c9d2ff; }
@media (prefers-color-scheme: dark) {
  :root { --bg:#0b0e16; --panel:#111624; --ink:#eef1f7; --muted:#9aa3b5; --line:#232a3a; --accent:#8296ff; --bar:#2a3563; }
}
* { box-sizing: border-box; }
body { margin:0; background:var(--bg); color:var(--ink); font:16px/1.55 system-ui, -apple-system, "Segoe UI", sans-serif; }
main { width:min(100% - 32px, 960px); margin:0 auto; padding:40px 0 64px; }
h1 { margin:0 0 4px; font-size:clamp(26px, 5vw, 36px); letter-spacing:-0.02em; }
h2 { margin:44px 0 4px; font-size:21px; }
.meta, .hint { color:var(--muted); margin:0 0 16px; font-size:15px; }
.cards { display:grid; grid-template-columns:repeat(auto-fit, minmax(160px, 1fr)); gap:12px; margin-top:24px; }
.card { background:var(--panel); border:1px solid var(--line); border-radius:12px; padding:16px; }
.card .label { color:var(--muted); font-size:14px; }
.card .value { font-size:28px; font-weight:700; letter-spacing:-0.02em; }
.card .note { color:var(--muted); font-size:13px; }
table { width:100%; border-collapse:collapse; background:var(--panel); border:1px solid var(--line); border-radius:12px; overflow:hidden; }
th, td { text-align:left; padding:10px 14px; border-bottom:1px solid var(--line); font-size:15px; vertical-align:middle; }
th { color:var(--muted); font-weight:600; font-size:13px; }
tr:last-child td { border-bottom:0; }
.num { text-align:right; font-variant-numeric:tabular-nums; white-space:nowrap; }
.table-wrap { overflow-x:auto; }
.bar { display:inline-block; vertical-align:middle; width:90px; height:8px; margin-right:8px; background:var(--line); border-radius:4px; overflow:hidden; }
.bar span { display:block; height:100%; background:var(--accent); }
.chips { list-style:none; display:flex; flex-wrap:wrap; gap:8px; padding:0; margin:0; }
.chips li { background:var(--panel); border:1px solid var(--line); border-radius:999px; padding:4px 12px; font-size:14px; }
.chips strong { color:var(--accent); margin-left:4px; }
.empty { color:var(--muted); }
footer { margin-top:48px; color:var(--muted); font-size:13px; }
"""


def _bar(value: float, maximum: float) -> str:
    width = 0.0 if maximum <= 0 else min(value / maximum, 1.0) * 100
    return f'<span class="bar"><span style="width:{width:.1f}%"></span></span>'


def _table(headers: list[str], rows: list[list[str]], numeric_from: int = 1) -> str:
    """Monta uma tabela. As colunas a partir de numeric_from ficam alinhadas à direita."""
    if not rows:
        return '<p class="empty">Sem dados para mostrar.</p>'
    head = "".join(
        f'<th class="num">{escape(name)}</th>' if index >= numeric_from else f"<th>{escape(name)}</th>"
        for index, name in enumerate(headers)
    )
    body = "".join(
        "<tr>"
        + "".join(
            f'<td class="num">{cell}</td>' if index >= numeric_from else f"<td>{cell}</td>"
            for index, cell in enumerate(row)
        )
        + "</tr>"
        for row in rows
    )
    return f'<div class="table-wrap"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def _section(title: str, hint: str, body: str) -> str:
    return f"<section><h2>{escape(title)}</h2><p class=\"hint\">{escape(hint)}</p>{body}</section>"


def _card(label: str, value: str, note: str = "") -> str:
    note_html = f'<div class="note">{escape(note)}</div>' if note else ""
    return (
        f'<div class="card"><div class="label">{escape(label)}</div>'
        f'<div class="value">{escape(value)}</div>{note_html}</div>'
    )


def _intent_rows(items: list[IntentStats], show_share: bool = True) -> list[list[str]]:
    biggest = max((stats.count for stats in items), default=0)
    rows = []
    for stats in items:
        count_cell = _bar(stats.count, biggest) + fmt_int(stats.count) if show_share else fmt_int(stats.count)
        rows.append(
            [
                escape(stats.intent),
                count_cell,
                fmt_pct(stats.share),
                fmt_decimal(stats.average_confidence),
                f"{fmt_int(stats.transfer_count)} ({fmt_pct(stats.transfer_rate)})",
            ]
        )
    return rows


def render_html(
    report: Report,
    title: str = "Relatório de conversas do chatbot",
    threshold: float = DEFAULT_THRESHOLD,
    generated_at: datetime | None = None,
) -> str:
    """Devolve o relatório completo como texto HTML."""
    summary = report.summary
    generated = (generated_at or datetime.now()).strftime("%d/%m/%Y %H:%M")
    period = f"{summary.first_date:%d/%m/%Y} a {summary.last_date:%d/%m/%Y}"

    cards = "".join(
        [
            _card("Conversas", fmt_int(summary.total)),
            _card("Não reconhecidas", fmt_pct(summary.fallback_rate), f"{fmt_int(summary.fallback_count)} conversas"),
            _card("Transbordo", fmt_pct(summary.transfer_rate), f"{fmt_int(summary.transfer_count)} para atendente"),
            _card("Confiança média", fmt_decimal(summary.average_confidence)),
            _card("Satisfação", fmt_pct(summary.csat), f"notas 4 e 5, entre {fmt_int(summary.rated_count)} avaliações"),
        ]
    )

    biggest_message = max((count for _, count in report.unrecognized), default=0)
    unrecognized_rows = [
        [escape(message), _bar(count, biggest_message) + fmt_int(count)]
        for message, count in report.unrecognized
    ]
    keywords = "".join(
        f"<li>{escape(word)}<strong>{fmt_int(count)}</strong></li>" for word, count in report.keywords
    )
    keywords_html = f'<ul class="chips">{keywords}</ul>' if keywords else '<p class="empty">Sem dados para mostrar.</p>'

    intent_headers = ["Intenção", "Conversas", "% do total", "Confiança média", "Transbordo"]
    channel_rows = [
        [escape(stats.channel), fmt_int(stats.count), fmt_pct(stats.fallback_rate), fmt_pct(stats.transfer_rate)]
        for stats in report.channels
    ]

    sections = [
        _section(
            "Mensagens não reconhecidas mais comuns",
            f"Intenção fallback ou confiança abaixo de {fmt_decimal(threshold)}. "
            "As mais repetidas são candidatas a novas intenções.",
            _table(["Mensagem", "Ocorrências"], unrecognized_rows),
        ),
        _section(
            "Palavras mais frequentes nas não reconhecidas",
            "Ajudam a descobrir os assuntos que o chatbot ainda não cobre.",
            keywords_html,
        ),
        _section(
            "Intenções mais acionadas",
            "Volume de conversas por intenção.",
            _table(intent_headers, _intent_rows(report.intents), numeric_from=1),
        ),
        _section(
            "Onde o transbordo acontece",
            "Intenções que mais enviam o usuário para um atendente. Boas candidatas a ampliar o autosserviço.",
            _table(intent_headers, _intent_rows(report.transfer_hotspots, show_share=False), numeric_from=1),
        ),
        _section(
            "Intenções com menor confiança",
            "Confiança média mais baixa (mínimo de 5 conversas). Pedem mais exemplos de treinamento ou revisão de entidades.",
            _table(intent_headers, _intent_rows(report.weakest_intents, show_share=False), numeric_from=1),
        ),
        _section(
            "Por canal",
            "Comparação entre os canais de atendimento.",
            _table(["Canal", "Conversas", "Não reconhecidas", "Transbordo"], channel_rows),
        ),
    ]

    return (
        "<!doctype html>\n"
        '<html lang="pt-BR"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{escape(title)}</title><style>{STYLE}</style></head><body><main>"
        f"<h1>{escape(title)}</h1>"
        f'<p class="meta">Período: {period}. Gerado em {generated}.</p>'
        f'<div class="cards">{cards}</div>'
        + "".join(sections)
        + "<footer>Gerado por chatbot-insights.</footer></main></body></html>\n"
    )
