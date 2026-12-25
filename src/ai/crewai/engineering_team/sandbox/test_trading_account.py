import unittest
from unittest.mock import patch

import trading_account as ta


class TestTradingAccount(unittest.TestCase):
    def setUp(self):
        self.prices = {"AAPL": 150.0, "TSLA": 250.0, "GOOGL": 100.0}
        self.patcher = patch.object(ta, "get_share_price", side_effect=lambda symbol: self.prices[symbol])
        self.patcher.start()
        self.service = ta.AccountService()

    def tearDown(self):
        self.patcher.stop()

    def test_create_account_success(self):
        account = self.service.create_account("acct1", 1000.0)
        self.assertEqual(account.account_id, "acct1")
        self.assertEqual(account.cash_balance, 1000.0)
        self.assertEqual(account.initial_deposit, 1000.0)
        self.assertEqual(len(account.transactions), 1)
        self.assertEqual(account.transactions[0].transaction_type, "create_account")

    def test_create_account_zero_initial_deposit(self):
        account = self.service.create_account("acct1", 0)
        self.assertEqual(account.cash_balance, 0.0)
        self.assertEqual(account.initial_deposit, 0.0)

    def test_create_account_rejects_negative_initial_deposit(self):
        with self.assertRaises(ValueError):
            self.service.create_account("acct1", -1)

    def test_create_account_rejects_duplicate_account(self):
        self.service.create_account("acct1", 100.0)
        with self.assertRaises(ValueError):
            self.service.create_account("acct2", 50.0)

    def test_deposit_success(self):
        self.service.create_account("acct1", 1000.0)
        self.service.deposit(250.0)
        self.assertEqual(self.service.get_cash_balance(), 1250.0)
        self.assertEqual(self.service.get_transactions()[-1].transaction_type, "deposit")

    def test_deposit_rejects_zero_or_negative_amount(self):
        self.service.create_account("acct1", 1000.0)
        for amount in (0, -1):
            with self.assertRaises(ValueError):
                self.service.deposit(amount)

    def test_withdraw_success(self):
        self.service.create_account("acct1", 1000.0)
        self.service.withdraw(200.0)
        self.assertEqual(self.service.get_cash_balance(), 800.0)
        self.assertEqual(self.service.get_transactions()[-1].transaction_type, "withdrawal")

    def test_withdraw_rejects_zero_or_negative_amount(self):
        self.service.create_account("acct1", 1000.0)
        for amount in (0, -1):
            with self.assertRaises(ValueError):
                self.service.withdraw(amount)

    def test_withdraw_rejects_insufficient_balance(self):
        self.service.create_account("acct1", 100.0)
        with self.assertRaises(ValueError):
            self.service.withdraw(200.0)

    def test_buy_shares_success(self):
        self.service.create_account("acct1", 1000.0)
        self.service.buy_shares("AAPL", 2)
        self.assertEqual(self.service.get_holdings(), {"AAPL": 2})
        self.assertEqual(self.service.get_cash_balance(), 700.0)
        tx = self.service.get_transactions()[-1]
        self.assertEqual(tx.transaction_type, "buy")
        self.assertEqual(tx.symbol, "AAPL")
        self.assertEqual(tx.quantity, 2)
        self.assertEqual(tx.price_per_share, 150.0)

    def test_buy_shares_rejects_invalid_symbol(self):
        self.service.create_account("acct1", 1000.0)
        with self.assertRaises(ValueError):
            self.service.buy_shares("", 1)
        with self.assertRaises(ValueError):
            self.service.buy_shares("INVALID", 1)

    def test_buy_shares_rejects_zero_or_negative_quantity(self):
        self.service.create_account("acct1", 1000.0)
        for quantity in (0, -1):
            with self.assertRaises(ValueError):
                self.service.buy_shares("AAPL", quantity)

    def test_buy_shares_rejects_insufficient_cash(self):
        self.service.create_account("acct1", 100.0)
        with self.assertRaises(ValueError):
            self.service.buy_shares("AAPL", 1)

    def test_sell_shares_success(self):
        self.service.create_account("acct1", 1000.0)
        self.service.buy_shares("AAPL", 2)
        self.service.sell_shares("AAPL", 1)
        self.assertEqual(self.service.get_holdings(), {"AAPL": 1})
        self.assertEqual(self.service.get_cash_balance(), 850.0)
        self.assertEqual(self.service.get_transactions()[-1].transaction_type, "sell")

    def test_sell_shares_removes_symbol_when_all_sold(self):
        self.service.create_account("acct1", 1000.0)
        self.service.buy_shares("AAPL", 1)
        self.service.sell_shares("AAPL", 1)
        self.assertEqual(self.service.get_holdings(), {})

    def test_sell_shares_rejects_excess_quantity(self):
        self.service.create_account("acct1", 1000.0)
        self.service.buy_shares("AAPL", 1)
        with self.assertRaises(ValueError):
            self.service.sell_shares("AAPL", 2)

    def test_sell_shares_rejects_zero_or_negative_quantity(self):
        self.service.create_account("acct1", 1000.0)
        self.service.buy_shares("AAPL", 1)
        for quantity in (0, -1):
            with self.assertRaises(ValueError):
                self.service.sell_shares("AAPL", quantity)

    def test_sell_shares_rejects_symbol_not_owned(self):
        self.service.create_account("acct1", 1000.0)
        with self.assertRaises(ValueError):
            self.service.sell_shares("AAPL", 1)

    def test_holdings_and_transactions_are_reported_correctly(self):
        self.service.create_account("acct1", 1000.0)
        self.service.deposit(100.0)
        self.service.buy_shares("TSLA", 2)
        self.service.sell_shares("TSLA", 1)
        holdings = self.service.get_holdings()
        self.assertEqual(holdings, {"TSLA": 1})
        transactions = self.service.get_transactions()
        self.assertEqual([t.transaction_type for t in transactions], ["create_account", "deposit", "buy", "sell"])

    def test_portfolio_value_and_profit_loss_are_calculated_correctly(self):
        self.service.create_account("acct1", 1000.0)
        self.service.buy_shares("AAPL", 2)
        self.assertEqual(self.service.get_cash_balance(), 700.0)
        self.assertEqual(self.service.get_portfolio_value(), 1000.0)
        self.assertEqual(self.service.get_profit_loss(), 0.0)
        self.prices["AAPL"] = 200.0
        self.assertEqual(self.service.get_portfolio_value(), 1100.0)
        self.assertEqual(self.service.get_profit_loss(), 100.0)

    def test_get_summary_contains_expected_fields(self):
        self.service.create_account("acct1", 1000.0)
        summary = self.service.get_summary()
        self.assertEqual(summary["account_id"], "acct1")
        self.assertEqual(summary["cash_balance"], 1000.0)
        self.assertEqual(summary["initial_deposit"], 1000.0)
        self.assertEqual(summary["holdings"], {})
        self.assertEqual(summary["portfolio_value"], 1000.0)
        self.assertEqual(summary["profit_loss"], 0.0)
        self.assertEqual(summary["transaction_count"], 1)

    def test_reset_clears_account(self):
        self.service.create_account("acct1", 1000.0)
        self.service.reset()
        with self.assertRaises(ValueError):
            self.service.get_cash_balance()


if __name__ == "__main__":
    unittest.main()
