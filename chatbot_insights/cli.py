"""Interface de linha de comando."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .loader import DataError, load_conversations
from .metrics import DEFAULT_THRESHOLD, Report, build_report
from .report import fmt_decimal, fmt_int, fmt_pct, render_html


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="chatbot_insights",
        description="Gera um relatório HTML a partir de um CSV de conversas de chatbot.",
    )
    parser.add_argument("csv_file", type=Path, help="caminho do CSV de conversas")
    parser.add_argument("-o", "--output", type=Path, default=Path("report.html"), help="arquivo HTML de saída")
    parser.add_argument(
        "--threshold",
        type=float,
        default=DEFAULT_THRESHOLD,
        help="confiança mínima para a mensagem contar como reconhecida (0 a 1, padrão 0,4)",
    )
    parser.add_argument("--top", type=int, default=10, help="quantos itens mostrar em cada ranking")
    parser.add_argument("--title", default="Relatório de conversas do chatbot", help="título do relatório")
    return parser


def print_summary(report: Report) -> None:
    """Mostra um resumo no terminal."""
    summary = report.summary
    print(f"Conversas analisadas: {fmt_int(summary.total)}")
    print(f"Não reconhecidas:     {fmt_pct(summary.fallback_rate)}")
    print(f"Transbordo:           {fmt_pct(summary.transfer_rate)}")
    print(f"Confiança média:      {fmt_decimal(summary.average_confidence)}")
    if report.unrecognized:
        print("Mensagens não reconhecidas mais comuns:")
        for message, count in report.unrecognized[:3]:
            print(f"  {count:>4}  {message}")


def main(argv: list[str] | None = None) -> int:
    """Roda o programa. Devolve 0 em caso de sucesso, 1 para erro de dados e 2 para argumentos inválidos."""
    args = build_parser().parse_args(argv)

    if not 0 <= args.threshold <= 1:
        print("erro: --threshold deve estar entre 0 e 1", file=sys.stderr)
        return 2
    if args.top < 1:
        print("erro: --top deve ser pelo menos 1", file=sys.stderr)
        return 2

    try:
        conversations = load_conversations(args.csv_file)
    except FileNotFoundError:
        print(f"erro: arquivo não encontrado: {args.csv_file}", file=sys.stderr)
        return 1
    except DataError as error:
        print(f"erro nos dados: {error}", file=sys.stderr)
        return 1

    report = build_report(conversations, threshold=args.threshold, top=args.top)
    html = render_html(report, title=args.title, threshold=args.threshold)
    args.output.write_text(html, encoding="utf-8")

    print_summary(report)
    print(f"Relatório salvo em {args.output}")
    return 0
