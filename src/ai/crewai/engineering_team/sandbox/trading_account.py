from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional


try:
    from share_prices import get_share_price  # type: ignore
except Exception:  # pragma: no cover - fallback for environments without share_prices.py
    def get_share_price(symbol: str) -> float:
        prices = {"AAPL": 150.0, "TSLA": 250.0, "GOOGL": 100.0}
        try:
            return float(prices[symbol])
        except KeyError as exc:
            raise ValueError("Invalid symbol.") from exc


def validate_symbol(symbol: str) -> None:
    if not isinstance(symbol, str) or not symbol.strip():
        raise ValueError("Invalid symbol.")


def validate_quantity(quantity: int) -> None:
    if not isinstance(quantity, int) or quantity <= 0:
        raise ValueError("Quantity must be greater than zero.")


def validate_amount(amount: float) -> None:
    if not isinstance(amount, (int, float)) or isinstance(amount, bool) or amount < 0:
        raise ValueError("Amount must be non-negative.")


def format_currency(value: float) -> str:
    return f"${value:,.2f}"


@dataclass
class Transaction:
    timestamp: datetime
    transaction_type: str
    symbol: Optional[str] = None
    quantity: Optional[int] = None
    price_per_share: Optional[float] = None
    cash_delta: float = 0.0
    note: str = ""


@dataclass
class Account:
    account_id: str
    cash_balance: float = 0.0
    initial_deposit: float = 0.0
    holdings: Dict[str, int] = field(default_factory=dict)
    transactions: List[Transaction] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)

    def record_transaction(self, transaction: Transaction) -> None:
        self.transactions.append(transaction)

    def get_holding_quantity(self, symbol: str) -> int:
        return self.holdings.get(symbol, 0)

    def total_holdings_value(self) -> float:
        return sum(get_share_price(symbol) * quantity for symbol, quantity in self.holdings.items())

    def portfolio_value(self) -> float:
        return self.cash_balance + self.total_holdings_value()

    def profit_loss(self) -> float:
        return self.portfolio_value() - self.initial_deposit

    def holdings_snapshot(self) -> Dict[str, int]:
        return dict(self.holdings)

    def transactions_snapshot(self) -> List[Transaction]:
        return list(self.transactions)


class AccountService:
    def __init__(self) -> None:
        self.account: Optional[Account] = None

    def _require_account(self) -> Account:
        if self.account is None:
            raise ValueError("Account has not been created yet.")
        return self.account

    def create_account(self, account_id: str, initial_deposit: float) -> Account:
        if self.account is not None:
            raise ValueError("Account already exists.")
        if not isinstance(account_id, str) or not account_id.strip():
            raise ValueError("Invalid account id.")
        validate_amount(initial_deposit)
        if initial_deposit < 0:
            raise ValueError("Initial deposit must be non-negative.")
        account = Account(account_id=account_id, cash_balance=float(initial_deposit), initial_deposit=float(initial_deposit))
        account.record_transaction(Transaction(timestamp=datetime.utcnow(), transaction_type="create_account", cash_delta=float(initial_deposit), note="Account created"))
        self.account = account
        return account

    def deposit(self, amount: float) -> Account:
        account = self._require_account()
        validate_amount(amount)
        if amount <= 0:
            raise ValueError("Amount must be greater than zero.")
        account.cash_balance += float(amount)
        account.record_transaction(Transaction(timestamp=datetime.utcnow(), transaction_type="deposit", cash_delta=float(amount), note="Cash deposited"))
        return account

    def withdraw(self, amount: float) -> Account:
        account = self._require_account()
        validate_amount(amount)
        if amount <= 0:
            raise ValueError("Amount must be greater than zero.")
        if amount > account.cash_balance:
            raise ValueError("Insufficient cash balance.")
        account.cash_balance -= float(amount)
        account.record_transaction(Transaction(timestamp=datetime.utcnow(), transaction_type="withdrawal", cash_delta=-float(amount), note="Cash withdrawn"))
        return account

    def buy_shares(self, symbol: str, quantity: int) -> Account:
        account = self._require_account()
        validate_symbol(symbol)
        validate_quantity(quantity)
        symbol = symbol.strip().upper()
        price = float(get_share_price(symbol))
        cost = price * quantity
        if cost > account.cash_balance:
            raise ValueError("Insufficient cash balance.")
        account.cash_balance -= cost
        account.holdings[symbol] = account.holdings.get(symbol, 0) + quantity
        account.record_transaction(Transaction(timestamp=datetime.utcnow(), transaction_type="buy", symbol=symbol, quantity=quantity, price_per_share=price, cash_delta=-cost, note="Bought shares"))
        return account

    def sell_shares(self, symbol: str, quantity: int) -> Account:
        account = self._require_account()
        validate_symbol(symbol)
        validate_quantity(quantity)
        symbol = symbol.strip().upper()
        owned = account.holdings.get(symbol, 0)
        if quantity > owned:
            raise ValueError("Insufficient shares to sell.")
        price = float(get_share_price(symbol))
        proceeds = price * quantity
        account.cash_balance += proceeds
        remaining = owned - quantity
        if remaining:
            account.holdings[symbol] = remaining
        else:
            account.holdings.pop(symbol, None)
        account.record_transaction(Transaction(timestamp=datetime.utcnow(), transaction_type="sell", symbol=symbol, quantity=quantity, price_per_share=price, cash_delta=proceeds, note="Sold shares"))
        return account

    def get_holdings(self) -> Dict[str, int]:
        return self._require_account().holdings_snapshot()

    def get_transactions(self) -> List[Transaction]:
        return self._require_account().transactions_snapshot()

    def get_cash_balance(self) -> float:
        return self._require_account().cash_balance

    def get_portfolio_value(self) -> float:
        return self._require_account().portfolio_value()

    def get_profit_loss(self) -> float:
        return self._require_account().profit_loss()

    def get_summary(self) -> Dict[str, object]:
        account = self._require_account()
        return {
            "account_id": account.account_id,
            "cash_balance": account.cash_balance,
            "initial_deposit": account.initial_deposit,
            "holdings": account.holdings_snapshot(),
            "portfolio_value": account.portfolio_value(),
            "profit_loss": account.profit_loss(),
            "transaction_count": len(account.transactions),
        }

    def reset(self) -> None:
        self.account = None
