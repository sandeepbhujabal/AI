# Detailed Design: Trading Simulation Account Management System

## 1. Overview

Build a simple in-memory account management system for a trading simulation platform.

The system must support:

- Creating a user account
- Depositing funds
- Withdrawing funds
- Buying shares
- Selling shares
- Reporting current holdings
- Reporting portfolio value
- Reporting profit/loss relative to the initial deposit
- Listing transactions over time
- Preventing invalid operations:
  - withdrawing into negative cash balance
  - buying more shares than the user can afford
  - selling shares the user does not own

The system has access to:

- `get_share_price(symbol)`  
  Returns the current price for a share symbol.
- A test implementation will return fixed prices for:
  - `AAPL`
  - `TSLA`
  - `GOOGL`

All files live in the same directory, with no packages or subdirectories.

---

## 2. Functional Scope

### Supported operations
1. Create an account with an initial deposit
2. Add cash via deposit
3. Remove cash via withdrawal
4. Record stock buys
5. Record stock sells
6. View:
   - cash balance
   - holdings
   - transaction history
   - total portfolio value
   - profit/loss

### Validation rules
- Cash balance must never go below zero.
- Share holdings for any symbol must never go below zero.
- Buy operation must be affordable using current cash balance and current share price.
- Sell operation must not exceed the current holdings for that symbol.
- Symbols must be non-empty strings.
- Quantities must be positive integers.
- Monetary values should be handled consistently as floats for this exercise; validations should guard against invalid numeric inputs.

---

## 3. Proposed File Structure

Since there is no directory structure, use the following files in the same directory:

- `trading_account.py`
- `gradio_app.py`
- `test_trading_account.py`

Optional helper file if needed:
- `share_prices.py`  
  Only if the provided `get_share_price(symbol)` implementation is to be isolated.  
  If the environment already supplies it, keep it imported directly in `trading_account.py`.

---

## 4. Backend Design

### 4.1 Core Domain Model

#### `Transaction`
Represents one account action.

**Purpose**
- Record chronological account activity
- Enable history display and auditability

**Fields**
- `timestamp: datetime`
- `transaction_type: str`
- `symbol: str | None`
- `quantity: int | None`
- `price_per_share: float | None`
- `cash_delta: float`
- `note: str`

**Transaction types**
- `"create_account"`
- `"deposit"`
- `"withdrawal"`
- `"buy"`
- `"sell"`

---

#### `Holding`
Represents current position in a stock symbol.

**Fields**
- `symbol: str`
- `quantity: int`

---

#### `Account`
Represents a single user's simulated trading account.

**Fields**
- `account_id: str`
- `cash_balance: float`
- `initial_deposit: float`
- `holdings: dict[str, int]`
- `transactions: list[Transaction]`
- `created_at: datetime`

**Responsibilities**
- Maintain state
- Enforce validation rules
- Calculate portfolio and profit/loss metrics

---

### 4.2 Backend Service Class

#### `AccountService`
Primary interface for account operations.

This should be the main class used by the frontend and tests.

---

## 5. Backend Function and Method Signatures

### 5.1 Module-level helpers in `trading_account.py`

#### `get_share_price(symbol: str) -> float`
Imported or provided by the runtime/test harness.  
If a local test stub is needed, the test suite should monkeypatch or replace it.

#### `validate_symbol(symbol: str) -> None`
Raises `ValueError` if the symbol is invalid.

#### `validate_quantity(quantity: int) -> None`
Raises `ValueError` if quantity is not a positive integer.

#### `validate_amount(amount: float) -> None`
Raises `ValueError` if amount is not a valid non-negative number.

#### `format_currency(value: float) -> str`
Utility for UI display only, if needed.

---

### 5.2 `Transaction` dataclass

#### `Transaction(...)`
Suggested fields only; no implementation here.

**Signature**
- `timestamp: datetime`
- `transaction_type: str`
- `symbol: str | None = None`
- `quantity: int | None = None`
- `price_per_share: float | None = None`
- `cash_delta: float = 0.0`
- `note: str = ""`

---

### 5.3 `Account` dataclass

#### `Account(...)`
Suggested fields only; no implementation here.

**Signature**
- `account_id: str`
- `cash_balance: float = 0.0`
- `initial_deposit: float = 0.0`
- `holdings: dict[str, int] = field(default_factory=dict)`
- `transactions: list[Transaction] = field(default_factory=list)`
- `created_at: datetime = field(default_factory=datetime.utcnow)`

#### Methods

##### `record_transaction(self, transaction: Transaction) -> None`
Append transaction to history.

##### `get_holding_quantity(self, symbol: str) -> int`
Return current quantity held for a symbol, defaulting to zero.

##### `total_holdings_value(self) -> float`
Sum market value of all holdings using `get_share_price(symbol)`.

##### `portfolio_value(self) -> float`
Return `cash_balance + total_holdings_value()`.

##### `profit_loss(self) -> float`
Return `portfolio_value() - initial_deposit`.

##### `holdings_snapshot(self) -> dict[str, int]`
Return a copy of current holdings.

##### `transactions_snapshot(self) -> list[Transaction]`
Return a copy of transaction list.

---

### 5.4 `AccountService` class

#### `AccountService()`
Manages one account in this simple system.

**Internal state**
- `self.account: Account | None`

---

#### `create_account(self, account_id: str, initial_deposit: float) -> Account`
Creates a new account.

**Rules**
- `initial_deposit` must be non-negative.
- Account can only be created once per service instance unless explicitly reset.
- Cash balance starts at `initial_deposit`.
- `initial_deposit` becomes the baseline for profit/loss.

---

#### `deposit(self, amount: float) -> Account`
Adds funds to cash balance.

**Rules**
- `amount > 0`

---

#### `withdraw(self, amount: float) -> Account`
Removes funds from cash balance.

**Rules**
- `amount > 0`
- `amount <= cash_balance`

---

#### `buy_shares(self, symbol: str, quantity: int) -> Account`
Buys shares using current market price.

**Rules**
- `quantity > 0`
- `symbol` valid
- `cost = get_share_price(symbol) * quantity`
- Must have `cash_balance >= cost`

**Effects**
- Reduce cash balance by cost
- Increase holdings by quantity
- Add buy transaction

---

#### `sell_shares(self, symbol: str, quantity: int) -> Account`
Sells shares using current market price.

**Rules**
- `quantity > 0`
- Must own at least `quantity` shares

**Effects**
- Increase cash balance by `get_share_price(symbol) * quantity`
- Decrease holdings by quantity
- Remove symbol from holdings if quantity reaches zero
- Add sell transaction

---

#### `get_holdings(self) -> dict[str, int]`
Returns current holdings.

---

#### `get_transactions(self) -> list[Transaction]`
Returns transaction history in chronological order.

---

#### `get_cash_balance(self) -> float`
Returns current cash balance.

---

#### `get_portfolio_value(self) -> float`
Returns total portfolio value:
- cash balance
- plus current market value of all holdings

---

#### `get_profit_loss(self) -> float`
Returns portfolio value minus initial deposit.

---

#### `get_summary(self) -> dict[str, object]`
Convenience method for frontend/UI.

Suggested return keys:
- `account_id`
- `cash_balance`
- `initial_deposit`
- `holdings`
- `portfolio_value`
- `profit_loss`
- `transaction_count`

---

#### `reset(self) -> None`
Clears the current account state to support re-use in app/tests if needed.

---

## 6. Backend Data Flow

### Create account
1. Validate `account_id`
2. Validate `initial_deposit`
3. Create `Account`
4. Store initial transaction:
   - `transaction_type = "create_account"`
   - `cash_delta = initial_deposit`

### Deposit
1. Validate account exists
2. Validate amount
3. Add to cash
4. Append transaction

### Withdraw
1. Validate account exists
2. Validate amount
3. Ensure cash sufficient
4. Subtract cash
5. Append transaction

### Buy shares
1. Validate account exists
2. Validate symbol and quantity
3. Get current share price
4. Compute cost
5. Ensure enough cash
6. Deduct cash
7. Increase holding
8. Append transaction

### Sell shares
1. Validate account exists
2. Validate symbol and quantity
3. Ensure enough shares owned
4. Get current share price
5. Compute proceeds
6. Increase cash
7. Decrease holding
8. Remove symbol if zero
9. Append transaction

---

## 7. Error Handling Design

Use `ValueError` for all business rule violations.

Recommended messages:
- `"Account has not been created yet."`
- `"Initial deposit must be non-negative."`
- `"Amount must be greater than zero."`
- `"Quantity must be greater than zero."`
- `"Insufficient cash balance."`
- `"Insufficient shares to sell."`
- `"Invalid symbol."`
- `"Account already exists."`

The frontend should catch these and display them to the user.

---

## 8. Reporting Requirements Mapping

### Holdings at any point in time
Use current account state from:
- `get_holdings()`

### Profit or loss at any point in time
Use:
- `get_profit_loss()`

### Portfolio value
Use:
- `get_portfolio_value()`

### Transaction list over time
Use:
- `get_transactions()`

Each `Transaction` should include enough data for audit display:
- timestamp
- type
- symbol
- quantity
- price per share
- cash delta
- note

---

## 9. Frontend Design: Gradio App

The frontend should be a simple Gradio 6 Blocks UI that calls the backend service.

### 9.1 Frontend file
- `gradio_app.py`

### 9.2 Frontend responsibilities
- Create the interface
- Call backend methods
- Show current summary, holdings, transactions, and metrics
- Display errors gracefully

### 9.3 Gradio 6 API guidance for frontend engineer

Use Gradio 6 patterns:
- Build with `gr.Blocks()`
- Use layout components like `gr.Row()` and `gr.Column()`
- **App-level parameters like `theme` and `css` belong in `launch()`, not `Blocks()`**
- Use component event handlers:
  - `.click(...)`
  - `.change(...)` when appropriate
- `select(...)` exists for selection events, but this app likely does not need it
- `demo.load(...)` can be used to initialize the UI on page load

#### Important Gradio 6 note
Earlier versions often passed `theme=` or `css=` into `Blocks(...)`.  
In Gradio 6, use:

- `demo.launch(theme=..., css=...)`

not

- `gr.Blocks(theme=..., css=...)`

This is the main API change relevant here.

---

## 10. Frontend Layout Proposal

### Main sections

#### Section A: Account Controls
Inputs:
- account id
- initial deposit
- create button

#### Section B: Cash Operations
Inputs:
- amount
- deposit button
- withdraw button

#### Section C: Trading Operations
Inputs:
- symbol
- quantity
- buy button
- sell button

#### Section D: Current Summary
Read-only outputs:
- cash balance
- holdings table
- portfolio value
- profit/loss
- transaction count

#### Section E: Transaction History
Read-only table:
- timestamp
- type
- symbol
- quantity
- price
- cash delta
- note

### Recommended component choices
- `gr.Textbox` for `account_id` and `symbol`
- `gr.Number` for amount and quantity
- `gr.Button` for actions
- `gr.JSON` or `gr.Dataframe` for holdings and transactions
- `gr.Markdown` for status messages and summary text

---

## 11. Frontend Function Signatures

### Module-level functions in `gradio_app.py`

#### `build_app() -> gr.Blocks`
Constructs and returns the Gradio interface.

#### `refresh_view(service: AccountService) -> tuple`
Returns current UI state for summary, holdings, and transactions.

#### `handle_create_account(account_id: str, initial_deposit: float) -> tuple`
Calls backend and returns updated UI outputs plus a status message.

#### `handle_deposit(amount: float) -> tuple`
Calls backend deposit and returns updated UI outputs plus a status message.

#### `handle_withdraw(amount: float) -> tuple`
Calls backend withdrawal and returns updated UI outputs plus a status message.

#### `handle_buy(symbol: str, quantity: int) -> tuple`
Calls backend buy and returns updated UI outputs plus a status message.

#### `handle_sell(symbol: str, quantity: int) -> tuple`
Calls backend sell and returns updated UI outputs plus a status message.

#### `format_holdings_for_table(holdings: dict[str, int]) -> list[list[object]]`
Converts holdings to display rows.

#### `format_transactions_for_table(transactions: list[Transaction]) -> list[list[object]]`
Converts transaction objects to table rows.

#### `safe_execute(action_fn, *args) -> tuple`
Wrapper to catch exceptions and return user-friendly error messages.

---

## 12. Frontend Event Wiring

### Suggested event flow

- `create_button.click(handle_create_account, inputs=[account_id_input, initial_deposit_input], outputs=[status_box, summary_box, holdings_table, transactions_table])`
- `deposit_button.click(handle_deposit, inputs=[deposit_amount_input], outputs=[status_box, summary_box, holdings_table, transactions_table])`
- `withdraw_button.click(handle_withdraw, inputs=[withdraw_amount_input], outputs=[status_box, summary_box, holdings_table, transactions_table])`
- `buy_button.click(handle_buy, inputs=[symbol_input, quantity_input], outputs=[status_box, summary_box, holdings_table, transactions_table])`
- `sell_button.click(handle_sell, inputs=[symbol_input, quantity_input], outputs=[status_box, summary_box, holdings_table, transactions_table])`

### On load
- `demo.load(...)` should populate blank/default state.

---

## 13. Suggested Backend-to-UI Output Contract

For each action, return:

1. Status message string
2. Summary markdown string or dict
3. Holdings table rows
4. Transaction table rows

This keeps the frontend stateless and easy to refresh after each action.

---

## 14. Test Design

### Test file
- `test_trading_account.py`

### Test scope
The test engineer should write unit tests for backend behavior only.

### Testing principles
- Use deterministic share prices
- Monkeypatch `get_share_price(symbol)` in backend module
- Test success and failure cases
- Verify transaction records and state updates after each operation
- Validate P/L and portfolio calculations against known values

---

## 15. Required Test Cases

### Account creation
- Create account with valid initial deposit
- Create account with zero initial deposit
- Reject negative initial deposit
- Reject duplicate account creation

### Deposits and withdrawals
- Deposit valid amount
- Reject zero/negative deposit
- Withdraw valid amount
- Reject zero/negative withdrawal
- Reject withdrawal exceeding cash balance

### Buy shares
- Buy AAPL within budget
- Buy multiple quantities
- Reject invalid symbol
- Reject zero/negative quantity
- Reject purchase when cash insufficient

### Sell shares
- Sell owned shares
- Sell partial holdings
- Sell entire holdings and confirm symbol removal
- Reject selling more than owned
- Reject selling zero/negative quantity
- Reject selling symbol not owned

### Reporting
- Holdings reflect current positions
- Transaction list preserves order and entries
- Portfolio value includes cash + current holdings
- Profit/loss compares current portfolio value against initial deposit

### Price dependency
- Confirm calculations use current `get_share_price(symbol)` values

---

## 16. Test Function Signatures

#### `test_create_account_success() -> None`
#### `test_create_account_rejects_negative_initial_deposit() -> None`
#### `test_deposit_success() -> None`
#### `test_withdraw_success() -> None`
#### `test_withdraw_rejects_insufficient_balance() -> None`
#### `test_buy_shares_success() -> None`
#### `test_buy_shares_rejects_insufficient_cash() -> None`
#### `test_sell_shares_success() -> None`
#### `test_sell_shares_rejects_excess_quantity() -> None`
#### `test_holdings_and_transactions_are_reported_correctly() -> None`
#### `test_portfolio_value_and_profit_loss_are_calculated_correctly() -> None`

---

## 17. Assignment Plan

### `backend_engineer`
Owns `trading_account.py`

Deliverables:
- `Transaction` dataclass
- `Account` dataclass
- `AccountService` class
- Validation helpers
- Calculation helpers
- Integration with `get_share_price(symbol)`
- Clear `ValueError` behavior for invalid actions

### `frontend_engineer`
Owns `gradio_app.py`

Deliverables:
- Gradio 6 Blocks app
- Input forms and action buttons
- Summary display
- Holdings and transaction tables
- Error/status handling
- Correct Gradio 6 API usage

### `test_engineer`
Owns `test_trading_account.py`

Deliverables:
- Unit tests for all backend methods
- Mocked/stubbed `get_share_price`
- Tests for edge cases and validations
- Tests for portfolio value and profit/loss correctness
- Tests for transaction history accuracy

---

## 18. Implementation Notes for Engineers

### Backend notes
- Keep the design simple and deterministic.
- Prefer one account per service instance.
- Use chronological transaction recording for all state-changing operations.
- Ensure no hidden state mutation in reporting methods.

### Frontend notes
- Keep the UI thin; do not duplicate business logic.
- Every button action should call backend methods and refresh all outputs.
- Use `launch(theme=..., css=...)` for styling/configuration in Gradio 6.

### Test notes
- Do not rely on wall-clock timing except where timestamp presence is needed.
- Assert on counts and key fields, not exact timestamps unless monkeypatched.
- Use known fixed prices for deterministic expected values.

---

## 19. Success Criteria Checklist

- [ ] User can create an account
- [ ] User can deposit and withdraw cash
- [ ] User can buy and sell shares
- [ ] System blocks invalid withdrawals, buys, and sells
- [ ] Portfolio value is computed from live `get_share_price(symbol)`
- [ ] Profit/loss is computed against initial deposit
- [ ] Holdings are reported correctly
- [ ] Transactions are listed in order
- [ ] Backend tests cover all major behaviors
- [ ] Gradio app uses Gradio 6-compatible API patterns

