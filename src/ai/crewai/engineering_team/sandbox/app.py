from __future__ import annotations

from typing import Any

import gradio as gr

from trading_account import AccountService, Transaction, format_currency


SERVICE = AccountService()

CSS = """
:root {
  --gold: #ecad0a;
  --blue: #209dd7;
  --purple: #753991;
  --bg-soft: #f8fafc;
  --card: rgba(255,255,255,0.82);
  --border: rgba(15,23,42,0.12);
  --text-strong: #0f172a;
  --text-muted: #64748b;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg-soft: #0b1220;
    --card: rgba(15,23,42,0.78);
    --border: rgba(148,163,184,0.22);
    --text-strong: #e5e7eb;
    --text-muted: #94a3b8;
  }
}
.gradio-container {
  background: linear-gradient(180deg, var(--bg-soft), rgba(236,173,10,0.04));
}
#hero {
  padding: 1.25rem 1.4rem;
  border-radius: 22px;
  border: 1px solid var(--border);
  background: linear-gradient(135deg, rgba(32,157,215,0.12), rgba(117,57,145,0.10) 55%, rgba(236,173,10,0.10));
  box-shadow: 0 10px 30px rgba(15,23,42,0.08);
}
#hero h1, #hero p { margin: 0; }
#hero h1 { color: var(--text-strong); font-size: 2rem; }
#hero p { color: var(--text-muted); margin-top: 0.35rem; }
.card {
  padding: 1rem;
  border-radius: 18px;
  border: 1px solid var(--border);
  background: var(--card);
  box-shadow: 0 8px 24px rgba(15,23,42,0.05);
}
.section-title {
  font-weight: 700;
  color: var(--text-strong);
  margin-bottom: 0.5rem;
}
.small-note { color: var(--text-muted); font-size: 0.95rem; }
.status-ok { color: #065f46; }
.status-err { color: #b91c1c; }
"""


def format_holdings_for_table(holdings: dict[str, int]) -> list[list[object]]:
    return [[symbol, quantity] for symbol, quantity in sorted(holdings.items())] or [["?", 0]]


def format_transactions_for_table(transactions: list[Transaction]) -> list[list[object]]:
    rows: list[list[object]] = []
    for tx in transactions:
        rows.append([
            tx.timestamp.isoformat(sep=" ", timespec="seconds"),
            tx.transaction_type,
            tx.symbol or "",
            tx.quantity if tx.quantity is not None else "",
            "{:.2f}".format(tx.price_per_share) if tx.price_per_share is not None else "",
            "{:.2f}".format(tx.cash_delta),
            tx.note,
        ])
    return rows or [["", "", "", "", "", "", "No transactions yet"]]


def _summary_markdown() -> str:
    try:
        summary = SERVICE.get_summary()
    except ValueError:
        return (
            "<div class='card'>"
            "<div class='section-title'>Account Summary</div>"
            "<div class='small-note'>Create an account to begin.</div>"
            "</div>"
        )

    pnl = summary["profit_loss"]
    pnl_class = "status-ok" if pnl >= 0 else "status-err"
    holdings = summary["holdings"]
    return (
        "<div class='card'>"
        "<div class='section-title'>Account Summary</div>"
        f"<div><strong>Account ID:</strong> {summary['account_id']}</div>"
        f"<div><strong>Cash Balance:</strong> {format_currency(summary['cash_balance'])}</div>"
        f"<div><strong>Initial Deposit:</strong> {format_currency(summary['initial_deposit'])}</div>"
        f"<div><strong>Portfolio Value:</strong> {format_currency(summary['portfolio_value'])}</div>"
        f"<div><strong>Profit / Loss:</strong> <span class='{pnl_class}'>{format_currency(pnl)}</span></div>"
        f"<div><strong>Transactions:</strong> {summary['transaction_count']}</div>"
        f"<div style='margin-top:0.5rem'><strong>Holdings:</strong> {holdings if holdings else 'None'}</div>"
        "</div>"
    )


def refresh_view(service: AccountService = SERVICE) -> tuple[str, str, list[list[object]], list[list[object]]]:
    global SERVICE
    SERVICE = service
    try:
        summary = service.get_summary()
        holdings = format_holdings_for_table(summary["holdings"])
        transactions = format_transactions_for_table(service.get_transactions())
        return "", _summary_markdown(), holdings, transactions
    except ValueError as exc:
        return str(exc), _summary_markdown(), [["�", 0]], [["", "", "", "", "", "", "No transactions yet"]]


def _current_view() -> tuple[str, list[list[object]], list[list[object]]]:
    try:
        summary = SERVICE.get_summary()
        return (
            _summary_markdown(),
            format_holdings_for_table(summary["holdings"]),
            format_transactions_for_table(SERVICE.get_transactions()),
        )
    except Exception:
        return _summary_markdown(), [["�", 0]], [["", "", "", "", "", "", "No transactions yet"]]


def safe_execute(action_fn, *args: Any) -> tuple[str, str, list[list[object]], list[list[object]]]:
    try:
        action_fn(*args)
        return refresh_view()
    except Exception as exc:
        return "<span class='status-err'>Error: {}</span>".format(exc), *_current_view()


def handle_create_account(account_id: str, initial_deposit: float) -> tuple[str, str, list[list[object]], list[list[object]]]:
    return safe_execute(SERVICE.create_account, account_id, initial_deposit)


def handle_deposit(amount: float) -> tuple[str, str, list[list[object]], list[list[object]]]:
    return safe_execute(SERVICE.deposit, amount)


def handle_withdraw(amount: float) -> tuple[str, str, list[list[object]], list[list[object]]]:
    return safe_execute(SERVICE.withdraw, amount)


def handle_buy(symbol: str, quantity: int) -> tuple[str, str, list[list[object]], list[list[object]]]:
    return safe_execute(SERVICE.buy_shares, symbol, quantity)


def handle_sell(symbol: str, quantity: int) -> tuple[str, str, list[list[object]], list[list[object]]]:
    return safe_execute(SERVICE.sell_shares, symbol, quantity)


def build_app() -> gr.Blocks:
    with gr.Blocks(css=CSS, title="Trading Simulation Account Management") as demo:
        gr.HTML(
            """
            <div id='hero'>
              <h1>Trading Simulation Account Management</h1>
              <p>Manage a single simulated trading account: deposit cash, trade shares, and review holdings and performance.</p>
            </div>
            """
        )

        status_box = gr.Markdown(value="", elem_classes=["card"])

        with gr.Row():
            with gr.Column(scale=1, min_width=320):
                gr.Markdown("<div class='section-title'>Account Setup</div>")
                account_id_input = gr.Textbox(label="Account ID", placeholder="e.g. demo-trader")
                initial_deposit_input = gr.Number(label="Initial Deposit", value=0, precision=2)
                create_button = gr.Button("Create Account", variant="primary")

                gr.Markdown("<div class='section-title' style='margin-top:1rem'>Cash Operations</div>")
                amount_input = gr.Number(label="Amount", value=0, precision=2)
                with gr.Row():
                    deposit_button = gr.Button("Deposit", variant="secondary")
                    withdraw_button = gr.Button("Withdraw")

                gr.Markdown("<div class='section-title' style='margin-top:1rem'>Trading Operations</div>")
                symbol_input = gr.Textbox(label="Symbol", placeholder="AAPL, TSLA, GOOGL")
                quantity_input = gr.Number(label="Quantity", value=0, precision=0)
                with gr.Row():
                    buy_button = gr.Button("Buy", variant="primary")
                    sell_button = gr.Button("Sell", variant="stop")
                gr.Markdown("<div class='small-note'>Prices are pulled from get_share_price(symbol).</div>")

            with gr.Column(scale=1, min_width=420):
                summary_box = gr.HTML(value=_summary_markdown())
                holdings_table = gr.Dataframe(
                    headers=["Symbol", "Quantity"],
                    value=[["�", 0]],
                    interactive=False,
                    wrap=True,
                    label="Holdings",
                )
                transactions_table = gr.Dataframe(
                    headers=["Timestamp", "Type", "Symbol", "Quantity", "Price", "Cash Delta", "Note"],
                    value=[["", "", "", "", "", "", "No transactions yet"]],
                    interactive=False,
                    wrap=True,
                    label="Transaction History",
                )

        create_button.click(handle_create_account, inputs=[account_id_input, initial_deposit_input], outputs=[status_box, summary_box, holdings_table, transactions_table])
        deposit_button.click(handle_deposit, inputs=[amount_input], outputs=[status_box, summary_box, holdings_table, transactions_table])
        withdraw_button.click(handle_withdraw, inputs=[amount_input], outputs=[status_box, summary_box, holdings_table, transactions_table])
        buy_button.click(handle_buy, inputs=[symbol_input, quantity_input], outputs=[status_box, summary_box, holdings_table, transactions_table])
        sell_button.click(handle_sell, inputs=[symbol_input, quantity_input], outputs=[status_box, summary_box, holdings_table, transactions_table])
        demo.load(lambda: refresh_view(), outputs=[status_box, summary_box, holdings_table, transactions_table])

    return demo


if __name__ == "__main__":
    build_app().launch(theme=gr.themes.Soft(), css=CSS)
