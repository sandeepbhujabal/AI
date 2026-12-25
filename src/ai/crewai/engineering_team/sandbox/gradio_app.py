from __future__ import annotations

from typing import Any, Callable, List

import gradio as gr

from trading_account import AccountService, Transaction, format_currency


SERVICE = AccountService()


def format_holdings_for_table(holdings: dict[str, int]) -> list[list[object]]:
    return [[symbol, quantity] for symbol, quantity in sorted(holdings.items())]


def format_transactions_for_table(transactions: list[Transaction]) -> list[list[object]]:
    rows = []
    for tx in transactions:
        rows.append([
            tx.timestamp.isoformat(sep=" ", timespec="seconds"),
            tx.transaction_type,
            tx.symbol or "",
            tx.quantity if tx.quantity is not None else "",
            tx.price_per_share if tx.price_per_share is not None else "",
            tx.cash_delta,
            tx.note,
        ])
    return rows


def _summary_markdown() -> str:
    try:
        summary = SERVICE.get_summary()
    except ValueError as exc:
        return f"**Status:** {exc}"
    holdings = summary["holdings"]
    return (
        f"**Account ID:** {summary['account_id']}\n\n"
        f"**Cash Balance:** {format_currency(summary['cash_balance'])}\n\n"
        f"**Initial Deposit:** {format_currency(summary['initial_deposit'])}\n\n"
        f"**Portfolio Value:** {format_currency(summary['portfolio_value'])}\n\n"
        f"**Profit / Loss:** {format_currency(summary['profit_loss'])}\n\n"
        f"**Transaction Count:** {summary['transaction_count']}\n\n"
        f"**Holdings:** {holdings}"
    )


def refresh_view(service: AccountService = SERVICE) -> tuple:
    global SERVICE
    SERVICE = service
    try:
        summary = service.get_summary()
        holdings = format_holdings_for_table(summary["holdings"])
        transactions = format_transactions_for_table(service.get_transactions())
        return (
            "",
            _summary_markdown(),
            holdings,
            transactions,
        )
    except ValueError as exc:
        return str(exc), "", [], []


def safe_execute(action_fn: Callable[..., Any], *args: Any) -> tuple:
    try:
        action_fn(*args)
        return refresh_view()
    except Exception as exc:
        return str(exc), *_current_view()


def _current_view() -> tuple:
    try:
        summary = SERVICE.get_summary()
        return (
            _summary_markdown(),
            format_holdings_for_table(summary["holdings"]),
            format_transactions_for_table(SERVICE.get_transactions()),
        )
    except Exception:
        return "", [], []


def handle_create_account(account_id: str, initial_deposit: float) -> tuple:
    return safe_execute(SERVICE.create_account, account_id, initial_deposit)


def handle_deposit(amount: float) -> tuple:
    return safe_execute(SERVICE.deposit, amount)


def handle_withdraw(amount: float) -> tuple:
    return safe_execute(SERVICE.withdraw, amount)


def handle_buy(symbol: str, quantity: int) -> tuple:
    return safe_execute(SERVICE.buy_shares, symbol, quantity)


def handle_sell(symbol: str, quantity: int) -> tuple:
    return safe_execute(SERVICE.sell_shares, symbol, quantity)


def build_app() -> gr.Blocks:
    with gr.Blocks() as demo:
        gr.Markdown("# Trading Simulation Account Management")
        status_box = gr.Markdown()
        summary_box = gr.Markdown()
        holdings_table = gr.Dataframe(headers=["Symbol", "Quantity"], interactive=False)
        transactions_table = gr.Dataframe(headers=["Timestamp", "Type", "Symbol", "Quantity", "Price", "Cash Delta", "Note"], interactive=False)

        account_id_input = gr.Textbox(label="Account ID")
        initial_deposit_input = gr.Number(label="Initial Deposit", value=0)
        create_button = gr.Button("Create Account")

        deposit_amount_input = gr.Number(label="Amount", value=0)
        deposit_button = gr.Button("Deposit")
        withdraw_button = gr.Button("Withdraw")

        symbol_input = gr.Textbox(label="Symbol")
        quantity_input = gr.Number(label="Quantity", value=0, precision=0)
        buy_button = gr.Button("Buy")
        sell_button = gr.Button("Sell")

        create_button.click(handle_create_account, inputs=[account_id_input, initial_deposit_input], outputs=[status_box, summary_box, holdings_table, transactions_table])
        deposit_button.click(handle_deposit, inputs=[deposit_amount_input], outputs=[status_box, summary_box, holdings_table, transactions_table])
        withdraw_button.click(handle_withdraw, inputs=[deposit_amount_input], outputs=[status_box, summary_box, holdings_table, transactions_table])
        buy_button.click(handle_buy, inputs=[symbol_input, quantity_input], outputs=[status_box, summary_box, holdings_table, transactions_table])
        sell_button.click(handle_sell, inputs=[symbol_input, quantity_input], outputs=[status_box, summary_box, holdings_table, transactions_table])
        demo.load(lambda: refresh_view(), outputs=[status_box, summary_box, holdings_table, transactions_table])
    return demo


if __name__ == "__main__":
    build_app().launch()
