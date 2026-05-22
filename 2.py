"""
Dynamic Trading Simulator & Portfolio Manager
COMP9001 Final Project

A command-line application for simulating stock trading,
managing a portfolio, and generating performance reports.
"""

import json
import random
import sys
import time

# ---------------------------------------------------------------------------
# ANSI Color Codes (Terminal UI)
# ---------------------------------------------------------------------------

COLOR_GREEN = "\033[92m"
COLOR_RED = "\033[91m"
COLOR_YELLOW = "\033[93m"
COLOR_CYAN = "\033[96m"
COLOR_RESET = "\033[0m"
STYLE_BOLD = "\033[1m"

# Width for double-line box borders
BOX_WIDTH = 54

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

PORTFOLIO_FILE = "portfolio_data.json"
STARTING_CASH = 10000.00

# Hardcoded market: aggressive growth tech indices and broad market funds
DEFAULT_MARKET = {
    "QQQ": {"name": "Tech Index ETF", "price": 450.00},
    "VOO": {"name": "Broad Market ETF", "price": 520.00},
    "AAPL": {"name": "Apple Inc.", "price": 195.00},
    "MSFT": {"name": "Microsoft Corp.", "price": 420.00},
}


# ---------------------------------------------------------------------------
# Terminal UI Helpers
# ---------------------------------------------------------------------------

def print_error(message):
    """
    Print an error or invalid-input message in red.

    Inputs:
        message (str): Text to display.

    Outputs:
        None (prints to terminal).
    """
    print(f"{COLOR_RED}{message}{COLOR_RESET}")


def print_success(message):
    """
    Print a success message in green.

    Inputs:
        message (str): Text to display.

    Outputs:
        None (prints to terminal).
    """
    print(f"{COLOR_GREEN}{message}{COLOR_RESET}")


def print_warning(message):
    """
    Print a warning or informational highlight in yellow.

    Inputs:
        message (str): Text to display.

    Outputs:
        None (prints to terminal).
    """
    print(f"{COLOR_YELLOW}{message}{COLOR_RESET}")


def print_label(message):
    """
    Print a section label or table header in cyan.

    Inputs:
        message (str): Text to display.

    Outputs:
        None (prints to terminal).
    """
    print(f"{COLOR_CYAN}{message}{COLOR_RESET}")


def print_box_top():
    """Print the top border of a double-line box in cyan."""
    border = "═" * BOX_WIDTH
    print(f"{COLOR_CYAN}{STYLE_BOLD}╔{border}╗{COLOR_RESET}")


def print_box_bottom():
    """Print the bottom border of a double-line box in cyan."""
    border = "═" * BOX_WIDTH
    print(f"{COLOR_CYAN}{STYLE_BOLD}╚{border}╝{COLOR_RESET}")


def print_box_row(text):
    """
    Print one row inside a double-line box.

    Inputs:
        text (str): Row content (padded/truncated to BOX_WIDTH).

    Outputs:
        None (prints to terminal).
    """
    padded = text[:BOX_WIDTH].ljust(BOX_WIDTH)
    print(f"{COLOR_CYAN}║{COLOR_RESET}{padded}{COLOR_CYAN}║{COLOR_RESET}")


def format_money_green(amount):
    """Return a green-formatted currency string."""
    return f"{COLOR_GREEN}${amount:,.2f}{COLOR_RESET}"


def format_signed_gain(amount):
    """
    Return a green (+) or red (-) formatted gain/loss string.

    Inputs:
        amount (float): Dollar gain or loss.

    Outputs:
        str: Colored formatted string with sign.
    """
    if amount >= 0:
        return f"{COLOR_GREEN}+${amount:,.2f}{COLOR_RESET}"
    return f"{COLOR_RED}-${abs(amount):,.2f}{COLOR_RESET}"


def format_signed_percent(value):
    """
    Return a green (+) or red formatted percentage string.

    Inputs:
        value (float): Percentage value.

    Outputs:
        str: Colored formatted string with sign.
    """
    if value >= 0:
        return f"{COLOR_GREEN}+{value:.2f}%{COLOR_RESET}"
    return f"{COLOR_RED}{value:.2f}%{COLOR_RESET}"


# ---------------------------------------------------------------------------
# Asset Class
# ---------------------------------------------------------------------------

class Asset:
    """
    Represents a single tradable asset in the market.

    Inputs:
        symbol (str): Ticker symbol, e.g. "AAPL".
        name (str): Full name of the asset.
        price (float): Current market price per share.

    Processes:
        Stores asset information and allows price updates during simulation.

    Outputs:
        Asset object with readable string representation and price update method.
    """

    def __init__(self, symbol, name, price):
        """Initialize an Asset with symbol, name, and current price."""
        self.symbol = symbol
        self.name = name
        self.price = price

    def update_price(self, new_price):
        """
        Update the current market price of this asset.

        Inputs:
            new_price (float): The new price to set.

        Processes:
            Replaces the old price with the new price.

        Outputs:
            None (modifies self.price in place).
        """
        self.price = new_price

    def __str__(self):
        """Return a formatted string showing symbol, name, and price."""
        return f"{self.symbol} ({self.name}): ${self.price:.2f}"


# ---------------------------------------------------------------------------
# Portfolio Class
# ---------------------------------------------------------------------------

class Portfolio:
    """
    Manages the user's cash balance and stock holdings.

    Inputs:
        cash (float): Available cash balance.
        holdings (dict): Maps symbol to {"quantity": int, "avg_price": float}.
        initial_cash (float): Starting cash for ROI calculation.

    Processes:
        Handles buying, selling, value calculations, and persistence.

    Outputs:
        Portfolio object with methods for trading and reporting.
    """

    def __init__(self, cash, holdings, initial_cash):
        """Initialize portfolio with cash, holdings, and initial cash for ROI."""
        self.cash = cash
        self.holdings = holdings
        self.initial_cash = initial_cash

    def get_holding_quantity(self, symbol):
        """
        Return how many shares the user owns of a given symbol.

        Inputs:
            symbol (str): Ticker symbol to look up.

        Processes:
            Checks if symbol exists in holdings dict.

        Outputs:
            int: Number of shares owned (0 if not held).
        """
        if symbol in self.holdings:
            return self.holdings[symbol]["quantity"]
        return 0

    def get_avg_price(self, symbol):
        """
        Return the average purchase price for a given symbol.

        Inputs:
            symbol (str): Ticker symbol to look up.

        Processes:
            Looks up avg_price in holdings dict.

        Outputs:
            float: Average buy price (0.0 if not held).
        """
        if symbol in self.holdings:
            return self.holdings[symbol]["avg_price"]
        return 0.0

    def buy(self, symbol, quantity, price):
        """
        Purchase shares of an asset if sufficient cash is available.

        Inputs:
            symbol (str): Ticker symbol to buy.
            quantity (int): Number of shares to purchase.
            price (float): Current market price per share.

        Processes:
            Calculates total cost, checks cash, updates holdings
            and recalculates weighted average buy price.

        Outputs:
            bool: True if purchase succeeded, False otherwise.
        """
        total_cost = quantity * price

        # Check if user has enough cash
        if total_cost > self.cash:
            return False

        self.cash = self.cash - total_cost

        if symbol in self.holdings:
            # Update existing holding with weighted average price
            old_qty = self.holdings[symbol]["quantity"]
            old_avg = self.holdings[symbol]["avg_price"]
            new_qty = old_qty + quantity
            # Weighted average: (old_qty * old_avg + new_qty * price) / total_qty
            new_avg = (old_qty * old_avg + quantity * price) / new_qty
            self.holdings[symbol]["quantity"] = new_qty
            self.holdings[symbol]["avg_price"] = new_avg
        else:
            # New holding
            self.holdings[symbol] = {
                "quantity": quantity,
                "avg_price": price,
            }

        return True

    def sell(self, symbol, quantity, price):
        """
        Sell shares of an asset if sufficient quantity is held.

        Inputs:
            symbol (str): Ticker symbol to sell.
            quantity (int): Number of shares to sell.
            price (float): Current market price per share.

        Processes:
            Checks holdings, credits cash, reduces or removes holding.

        Outputs:
            bool: True if sale succeeded, False otherwise.
        """
        current_qty = self.get_holding_quantity(symbol)

        if quantity > current_qty:
            return False

        proceeds = quantity * price
        self.cash = self.cash + proceeds

        remaining = current_qty - quantity
        if remaining == 0:
            # Remove holding entirely if all shares sold
            del self.holdings[symbol]
        else:
            self.holdings[symbol]["quantity"] = remaining

        return True

    def get_holdings_value(self, market):
        """
        Calculate total current value of all holdings.

        Inputs:
            market (dict): Current market prices keyed by symbol.

        Processes:
            Iterates over holdings and multiplies quantity by current price.

        Outputs:
            float: Total market value of all holdings.
        """
        total = 0.0
        for symbol in self.holdings:
            qty = self.holdings[symbol]["quantity"]
            if symbol in market:
                current_price = market[symbol].price
                total = total + qty * current_price
        return total

    def get_total_value(self, market):
        """
        Calculate total portfolio value (cash + holdings).

        Inputs:
            market (dict): Current market prices keyed by symbol.

        Processes:
            Sums cash balance and holdings market value.

        Outputs:
            float: Total portfolio value.
        """
        return self.cash + self.get_holdings_value(market)

    def get_roi(self, market):
        """
        Calculate return on investment as a percentage.

        Inputs:
            market (dict): Current market prices keyed by symbol.

        Processes:
            Compares current total value against initial cash invested.

        Outputs:
            float: ROI percentage (can be negative).
        """
        current_value = self.get_total_value(market)
        if self.initial_cash == 0:
            return 0.0
        roi = ((current_value - self.initial_cash) / self.initial_cash) * 100
        return roi

    def get_allocation(self, market):
        """
        Calculate asset allocation percentages for cash and each holding.

        Inputs:
            market (dict): Current market prices keyed by symbol.

        Processes:
            Computes each asset's share of total portfolio value.

        Outputs:
            dict: Maps label (symbol or "Cash") to percentage (float).
        """
        total = self.get_total_value(market)
        allocation = {}

        if total == 0:
            return allocation

        # Cash allocation
        cash_pct = (self.cash / total) * 100
        allocation["Cash"] = cash_pct

        # Each holding's allocation
        for symbol in self.holdings:
            qty = self.holdings[symbol]["quantity"]
            if symbol in market:
                value = qty * market[symbol].price
                pct = (value / total) * 100
                allocation[symbol] = pct

        return allocation

    def to_dict(self):
        """
        Convert portfolio state to a dictionary for JSON saving.

        Inputs:
            None (uses instance attributes).

        Processes:
            Packages cash, holdings, and initial_cash into a dict.

        Outputs:
            dict: Serializable portfolio data.
        """
        return {
            "cash": self.cash,
            "holdings": self.holdings,
            "initial_cash": self.initial_cash,
        }

    @staticmethod
    def from_dict(data):
        """
        Create a Portfolio object from a saved dictionary.

        Inputs:
            data (dict): Loaded JSON data with cash, holdings, initial_cash.

        Processes:
            Extracts fields and constructs a Portfolio instance.

        Outputs:
            Portfolio: Restored portfolio object.
        """
        cash = data["cash"]
        holdings = data["holdings"]
        initial_cash = data["initial_cash"]
        return Portfolio(cash, holdings, initial_cash)


# ---------------------------------------------------------------------------
# File I/O Functions
# ---------------------------------------------------------------------------

def load_portfolio():
    """
    Load portfolio and market data from JSON file, or create defaults.

    Inputs:
        None (reads from PORTFOLIO_FILE constant).

    Processes:
        Attempts to open and parse portfolio_data.json.
        If file missing or corrupt, starts fresh with default values.

    Outputs:
        tuple: (Portfolio object, market dict of Asset objects).
    """
    market = build_market_from_defaults()

    try:
        file_handle = open(PORTFOLIO_FILE, "r")
        data = json.load(file_handle)
        file_handle.close()

        portfolio = Portfolio.from_dict(data["portfolio"])

        # Restore saved market prices if available
        if "market_prices" in data:
            for symbol in data["market_prices"]:
                if symbol in market:
                    market[symbol].update_price(data["market_prices"][symbol])

        print_success("\n  Portfolio loaded successfully from saved data.")
        return portfolio, market

    except FileNotFoundError:
        print_warning(
            f"\n  No saved portfolio found. Starting fresh with "
            f"{format_money_green(STARTING_CASH)}!"
        )
        portfolio = Portfolio(STARTING_CASH, {}, STARTING_CASH)
        return portfolio, market

    except (json.JSONDecodeError, KeyError):
        print_warning(
            "\n  Warning: Saved file was corrupted. Starting fresh with "
            + format_money_green(STARTING_CASH) + "!"
        )
        portfolio = Portfolio(STARTING_CASH, {}, STARTING_CASH)
        return portfolio, market


def save_portfolio(portfolio, market):
    """
    Save portfolio and market prices to JSON file.

    Inputs:
        portfolio (Portfolio): Current portfolio state.
        market (dict): Current market Asset objects keyed by symbol.

    Processes:
        Converts portfolio to dict, extracts market prices,
        writes everything to portfolio_data.json.

    Outputs:
        bool: True if save succeeded, False otherwise.
    """
    # Build market prices dict for saving
    market_prices = {}
    for symbol in market:
        market_prices[symbol] = market[symbol].price

    save_data = {
        "portfolio": portfolio.to_dict(),
        "market_prices": market_prices,
    }

    try:
        file_handle = open(PORTFOLIO_FILE, "w")
        json.dump(save_data, file_handle, indent=4)
        file_handle.close()
        return True
    except IOError:
        return False


def build_market_from_defaults():
    """
    Create market dictionary of Asset objects from DEFAULT_MARKET.

    Inputs:
        None (uses DEFAULT_MARKET constant).

    Processes:
        Iterates over default market data and creates Asset instances.

    Outputs:
        dict: Maps symbol strings to Asset objects.
    """
    market = {}
    for symbol in DEFAULT_MARKET:
        info = DEFAULT_MARKET[symbol]
        market[symbol] = Asset(symbol, info["name"], info["price"])
    return market


# ---------------------------------------------------------------------------
# Input Validation Helpers
# ---------------------------------------------------------------------------

def get_valid_menu_choice(prompt, min_val, max_val):
    """
    Prompt user until they enter a valid integer within range.

    Inputs:
        prompt (str): Message to display to the user.
        min_val (int): Minimum acceptable choice.
        max_val (int): Maximum acceptable choice.

    Processes:
        Repeatedly reads input and validates it is an integer in range.

    Outputs:
        int: Valid menu choice.
    """
    while True:
        user_input = input(prompt).strip()
        try:
            choice = int(user_input)
        except ValueError:
            print_error(
                f"  Invalid input. Please enter a number between {min_val} and {max_val}."
            )
            continue

        if choice < min_val or choice > max_val:
            print_error(f"  Please enter a number between {min_val} and {max_val}.")
        else:
            return choice


def get_valid_symbol(market):
    """
    Prompt user until they enter a valid market symbol.

    Inputs:
        market (dict): Available market symbols.

    Processes:
        Reads input, checks if symbol exists in market (case-insensitive).

    Outputs:
        str: Valid uppercase symbol.
    """
    while True:
        user_input = input("  Enter asset symbol (e.g. AAPL): ").strip().upper()
        if user_input in market:
            return user_input
        else:
            print_error(f"  '{user_input}' is not a valid symbol.")
            symbols_list = list(market.keys())
            available_text = ", ".join(symbols_list)
            print_label(f"  Available: {available_text}")


def get_valid_quantity(prompt):
    """
    Prompt user until they enter a positive integer quantity.

    Inputs:
        prompt (str): Message to display.

    Processes:
        Reads input and validates it is a positive integer.

    Outputs:
        int: Valid quantity greater than zero.
    """
    while True:
        user_input = input(prompt).strip()
        try:
            quantity = int(user_input)
        except ValueError:
            print_error("  Invalid input. Please enter a whole number.")
            continue

        if quantity <= 0:
            print_error("  Quantity must be greater than zero.")
        else:
            return quantity


def get_yes_no(prompt):
    """
    Prompt user for a yes or no answer.

    Inputs:
        prompt (str): Question to ask.

    Processes:
        Reads input and accepts y/yes or n/no.

    Outputs:
        bool: True for yes, False for no.
    """
    while True:
        user_input = input(prompt).strip().lower()
        if user_input in ("y", "yes"):
            return True
        elif user_input in ("n", "no"):
            return False
        else:
            print_error("  Please enter 'y' or 'n'.")


def get_valid_annual_rate():
    """
    Prompt user until they enter a valid annual return rate as a decimal.

    Inputs:
        None (reads from stdin).

    Processes:
        Repeatedly reads input and validates it converts to a float
        (e.g. 0.10 for 10% annual return).

    Outputs:
        float: Valid annual rate (can be negative for projected losses).
    """
    while True:
        user_input = input(
            "  Enter expected annual return rate (e.g. 0.10 for 10%): "
        ).strip()
        try:
            rate = float(user_input)
        except ValueError:
            print_error("  Invalid input. Please enter a decimal number (e.g. 0.10).")
            continue
        return rate


def get_valid_projection_years():
    """
    Prompt user until they enter a positive integer number of years.

    Inputs:
        None (reads from stdin).

    Processes:
        Repeatedly reads input and validates it is a positive integer.

    Outputs:
        int: Number of years to project (greater than zero).
    """
    while True:
        user_input = input("  Enter number of years to project: ").strip()
        try:
            years = int(user_input)
        except ValueError:
            print_error("  Invalid input. Please enter a whole number.")
            continue

        if years <= 0:
            print_error("  Years must be greater than zero.")
        else:
            return years


# ---------------------------------------------------------------------------
# Recursive Functions (Week 11 Advanced Concepts)
# ---------------------------------------------------------------------------

def calculate_future_value_recursive(principal, annual_rate, years):
    """
    Project future portfolio value using recursive compound growth.

    Inputs:
        principal (float): Starting amount (current total portfolio value).
        annual_rate (float): Expected annual return as a decimal (e.g. 0.10 = 10%).
        years (int): Number of years to compound forward.

    Processes:
        Uses recursion (the function calls itself) to simulate growth one
        year at a time instead of applying the closed-form formula P*(1+r)^n.
        Base case: when years <= 0, return principal unchanged.
        Recursive case: apply one year of growth (principal * (1 + rate)),
        then call calculate_future_value_recursive with years reduced by 1.

    Outputs:
        float: Projected value after the given number of compounding years.
    """
    # Base case: no more years left to compound
    if years <= 0:
        return principal

    # Apply exactly one year of compound growth
    value_after_one_year = principal * (1 + annual_rate)

    # Recursive step: compound the remaining (years - 1) periods
    return calculate_future_value_recursive(
        value_after_one_year, annual_rate, years - 1
    )


# ---------------------------------------------------------------------------
# Display Functions
# ---------------------------------------------------------------------------

def print_header(title):
    """
    Print a formatted section header with double-line borders.

    Inputs:
        title (str): Header text to display.

    Processes:
        Prints a yellow bold boxed title.

    Outputs:
        None (prints to terminal).
    """
    border = "═" * BOX_WIDTH
    print()
    print(f"{COLOR_YELLOW}{STYLE_BOLD}╔{border}╗{COLOR_RESET}")
    centered = title.center(BOX_WIDTH)
    print(f"{COLOR_YELLOW}{STYLE_BOLD}║{centered}║{COLOR_RESET}")
    print(f"{COLOR_YELLOW}{STYLE_BOLD}╚{border}╝{COLOR_RESET}")


def print_portfolio(portfolio, market):
    """
    Display the user's full portfolio summary.

    Inputs:
        portfolio (Portfolio): User's portfolio.
        market (dict): Current market prices.

    Processes:
        Shows cash, each holding with avg/current price and value,
        and total portfolio value.

    Outputs:
        None (prints to terminal).
    """
    print_header("PORTFOLIO OVERVIEW")

    print(f"\n  Cash Balance:     {format_money_green(portfolio.cash)}")
    print()

    holdings_value = portfolio.get_holdings_value(market)
    total_value = portfolio.get_total_value(market)

    if len(portfolio.holdings) == 0:
        print("  Holdings:         (none)")
    else:
        print_label("  --- Holdings ---")
        header_row = (
            f"  {COLOR_CYAN}{'Symbol':<8} {'Qty':>6} "
            f"{'Avg Buy':>12} {'Current':>12} {'Value':>12}{COLOR_RESET}"
        )
        print(header_row)
        print(f"  {COLOR_CYAN}{'-' * 52}{COLOR_RESET}")

        for symbol in portfolio.holdings:
            qty = portfolio.holdings[symbol]["quantity"]
            avg_price = portfolio.holdings[symbol]["avg_price"]
            if symbol in market:
                current_price = market[symbol].price
                value = qty * current_price
                print(
                    f"  {symbol:<8} {qty:>6} "
                    f"${avg_price:>10,.2f} ${current_price:>10,.2f} "
                    f"{format_money_green(value)}"
                )

    print()
    print(f"  Holdings Value:   {format_money_green(holdings_value)}")
    print(f"  Total Portfolio:  {format_money_green(total_value)}")
    print()


def print_market_prices(market):
    """
    Display current market prices for all assets.

    Inputs:
        market (dict): Current market Asset objects.

    Processes:
        Iterates and prints each asset's symbol, name, and price.

    Outputs:
        None (prints to terminal).
    """
    print_label("\n  --- Current Market Prices ---")
    header = f"  {COLOR_CYAN}{'Symbol':<6} {'Name':<22} {'Price':>12}{COLOR_RESET}"
    print(header)
    for symbol in market:
        asset = market[symbol]
        print(
            f"  {asset.symbol:<6} {asset.name:<22} {format_money_green(asset.price)}"
        )
    print()


def print_performance_report(portfolio, market):
    """
    Display ROI and asset allocation breakdown.

    Inputs:
        portfolio (Portfolio): User's portfolio.
        market (dict): Current market prices.

    Processes:
        Calculates ROI and allocation percentages, formats output.

    Outputs:
        None (prints to terminal).
    """
    print_header("PERFORMANCE REPORT")

    total_value = portfolio.get_total_value(market)
    roi = portfolio.get_roi(market)
    allocation = portfolio.get_allocation(market)

    print(f"\n  Initial Investment:  {format_money_green(portfolio.initial_cash)}")
    print(f"  Current Value:       {format_money_green(total_value)}")

    # Show gain/loss with sign and color
    gain_loss = total_value - portfolio.initial_cash
    print(f"  Gain/Loss:           {format_signed_gain(gain_loss)}")
    print(f"  ROI:                 {format_signed_percent(roi)}")

    print()
    print_label("  --- Asset Allocation ---")

    if len(allocation) == 0:
        print("  (No assets to allocate)")
    else:
        print(
            f"  {COLOR_CYAN}{'Asset':<10} {'Allocation':>12}{COLOR_RESET}"
        )
        print(f"  {COLOR_CYAN}{'-' * 24}{COLOR_RESET}")

        # Print cash first, then holdings
        if "Cash" in allocation:
            print(f"  {'Cash':<10} {allocation['Cash']:>11.2f}%")

        for symbol in portfolio.holdings:
            if symbol in allocation:
                print(f"  {symbol:<10} {allocation[symbol]:>11.2f}%")

    print()


# ---------------------------------------------------------------------------
# Action Functions (Menu Options)
# ---------------------------------------------------------------------------

def action_buy(portfolio, market):
    """
    Handle the Buy Asset menu option.

    Inputs:
        portfolio (Portfolio): User's portfolio.
        market (dict): Current market prices.

    Processes:
        Prompts for symbol and quantity, validates cash, executes buy.

    Outputs:
        None (prints result to terminal).
    """
    print_header("BUY ASSET")
    print_market_prices(market)

    symbol = get_valid_symbol(market)
    price = market[symbol].price
    max_affordable = int(portfolio.cash // price)

    if max_affordable == 0:
        print_error(f"\n  Insufficient cash to buy any shares of {symbol}.")
        print(f"  Price: ${price:.2f} | Cash: {format_money_green(portfolio.cash)}")
        return

    print(f"\n  {symbol} current price: {format_money_green(price)}")
    print(f"  Available cash: {format_money_green(portfolio.cash)}")
    print(f"  Max affordable shares: {max_affordable}")

    quantity = get_valid_quantity("  Enter quantity to buy: ")

    if quantity > max_affordable:
        print_error(
            f"\n  Not enough cash! You can afford at most {max_affordable} shares."
        )
        return

    total_cost = quantity * price
    print(
        f"\n  Order: BUY {quantity} x {symbol} @ ${price:.2f} = "
        f"{format_money_green(total_cost)}"
    )

    if get_yes_no("  Confirm purchase? (y/n): "):
        success = portfolio.buy(symbol, quantity, price)
        if success:
            print_success(
                f"\n  Purchase successful! Bought {quantity} shares of {symbol}."
            )
            print(f"  Remaining cash: {format_money_green(portfolio.cash)}")
        else:
            print_error("\n  Purchase failed. Please try again.")
    else:
        print_warning("\n  Purchase cancelled.")


def action_sell(portfolio, market):
    """
    Handle the Sell Asset menu option.

    Inputs:
        portfolio (Portfolio): User's portfolio.
        market (dict): Current market prices.

    Processes:
        Prompts for symbol and quantity, validates holdings, executes sell.

    Outputs:
        None (prints result to terminal).
    """
    print_header("SELL ASSET")

    if len(portfolio.holdings) == 0:
        print_warning("\n  You have no holdings to sell.")
        return

    print_label("\n  Your current holdings:")
    for symbol in portfolio.holdings:
        qty = portfolio.holdings[symbol]["quantity"]
        avg = portfolio.holdings[symbol]["avg_price"]
        print(f"    {symbol}: {qty} shares (avg buy: ${avg:.2f})")

    symbol = get_valid_symbol(market)

    owned = portfolio.get_holding_quantity(symbol)
    if owned == 0:
        print_error(f"\n  You don't own any shares of {symbol}.")
        return

    price = market[symbol].price
    print(f"\n  {symbol} current price: {format_money_green(price)}")
    print(f"  Shares owned: {owned}")

    quantity = get_valid_quantity("  Enter quantity to sell: ")

    if quantity > owned:
        print_error(
            f"\n  Insufficient shares! You only own {owned} shares of {symbol}."
        )
        return

    proceeds = quantity * price
    print(
        f"\n  Order: SELL {quantity} x {symbol} @ ${price:.2f} = "
        f"{format_money_green(proceeds)}"
    )

    if get_yes_no("  Confirm sale? (y/n): "):
        success = portfolio.sell(symbol, quantity, price)
        if success:
            print_success(
                f"\n  Sale successful! Sold {quantity} shares of {symbol}."
            )
            print(f"  Cash balance: {format_money_green(portfolio.cash)}")
        else:
            print_error("\n  Sale failed. Please try again.")
    else:
        print_warning("\n  Sale cancelled.")


def action_simulate_market_day(market):
    """
    Randomly fluctuate all market prices by -5% to +5%.

    Inputs:
        market (dict): Current market Asset objects.

    Processes:
        For each asset, applies random.uniform(-0.05, 0.05) price change,
        ensures price stays above $1.00 minimum.

    Outputs:
        None (prints price changes to terminal).
    """
    print_header("SIMULATE MARKET DAY")
    print_warning("\n  The market is moving... hold tight!\n")

    # Brief pause for dramatic effect
    time.sleep(1)

    print(
        f"  {COLOR_CYAN}{'Symbol':<8} {'Old Price':>12} "
        f"{'New Price':>12} {'Change':>10}{COLOR_RESET}"
    )
    print(f"  {COLOR_CYAN}{'-' * 44}{COLOR_RESET}")

    for symbol in market:
        asset = market[symbol]
        old_price = asset.price

        # Random fluctuation between -5% and +5%
        change_pct = random.uniform(-0.05, 0.05)
        new_price = old_price * (1 + change_pct)

        # Ensure price never drops below $1.00
        if new_price < 1.00:
            new_price = 1.00

        asset.update_price(new_price)
        actual_change = ((new_price - old_price) / old_price) * 100

        if actual_change >= 0:
            change_str = f"{COLOR_GREEN}+{actual_change:.2f}%{COLOR_RESET}"
        else:
            change_str = f"{COLOR_RED}{actual_change:.2f}%{COLOR_RESET}"

        print(
            f"  {symbol:<8} ${old_price:>10,.2f} ${new_price:>10,.2f} {change_str:>10}"
        )

    print_success("\n  Market day simulation complete!")
    print()


def action_future_wealth_predictor(portfolio, market):
    """
    Handle the Future Wealth Predictor menu option (recursive projection).

    Inputs:
        portfolio (Portfolio): User's portfolio.
        market (dict): Current market prices.

    Processes:
        Computes total portfolio value as principal, prompts for annual
        rate and projection years, calls calculate_future_value_recursive,
        and displays formatted results.

    Outputs:
        None (prints projection to terminal).
    """
    print_header("FUTURE WEALTH PREDICTOR")

    principal = portfolio.get_total_value(market)
    print(
        f"\n  Current Portfolio Value (Principal): "
        f"{format_money_green(principal)}"
    )
    print_label("  This projection uses recursive year-by-year compound growth.\n")

    annual_rate = get_valid_annual_rate()
    years = get_valid_projection_years()

    # Call the recursive function (not the closed-form power formula)
    future_value = calculate_future_value_recursive(principal, annual_rate, years)

    projected_gain = future_value - principal
    rate_display = annual_rate * 100

    print()
    print_label("  --- Projection Results ---")
    print(f"  Starting Value:      {format_money_green(principal)}")
    print(f"  Annual Return Rate:  {rate_display:.2f}%")
    print(f"  Projection Period:   {years} year(s)")
    print(f"  Projected Value:     {format_money_green(future_value)}")
    print(f"  Projected Gain/Loss: {format_signed_gain(projected_gain)}")

    print()
    print_warning("  Note: This is a hypothetical forecast, not financial advice.")
    print()


def print_main_menu():
    """
    Display the main menu options with polished double-line borders.

    Inputs:
        None.

    Processes:
        Prints a cyan boxed menu with title.

    Outputs:
        None (prints to terminal).
    """
    print()
    print_box_top()
    title = "DYNAMIC TRADING SIMULATOR"
    print_box_row(title.center(BOX_WIDTH))
    print_box_row("COMP9001 Final Project".center(BOX_WIDTH))
    print_box_bottom()
    print()
    print_box_top()
    print_box_row("  1. View Portfolio")
    print_box_row("  2. Buy Asset")
    print_box_row("  3. Sell Asset")
    print_box_row("  4. Simulate Market Day")
    print_box_row("  5. Performance Report")
    print_box_row("  7. Future Wealth Predictor")
    print_box_row("  8. Save & Exit")
    print_box_bottom()
    print()


def main():
    """
    Main program entry point. Runs the trading simulator menu loop.

    Inputs:
        None (may read from portfolio_data.json on startup).

    Processes:
        Loads portfolio, displays menu, handles user choices
        until user selects Save & Exit.

    Outputs:
        None (exits program after saving).
    """
    border = "═" * BOX_WIDTH
    print()
    print(f"{COLOR_CYAN}{STYLE_BOLD}╔{border}╗{COLOR_RESET}")
    welcome = "Welcome to the Dynamic Trading Simulator!"
    print(f"{COLOR_CYAN}{STYLE_BOLD}║{welcome.center(BOX_WIDTH)}║{COLOR_RESET}")
    subtitle = "COMP9001 Final Project"
    print(f"{COLOR_CYAN}{STYLE_BOLD}║{subtitle.center(BOX_WIDTH)}║{COLOR_RESET}")
    print(f"{COLOR_CYAN}{STYLE_BOLD}╚{border}╝{COLOR_RESET}")
    print()

    # Load or initialize portfolio and market
    portfolio, market = load_portfolio()

    # Main menu loop
    running = True
    while running:
        print_main_menu()
        prompt = (
            f"\n  {COLOR_CYAN}Enter your choice (1-8): {COLOR_RESET}"
        )
        choice = get_valid_menu_choice(prompt, 1, 8)

        if choice == 1:
            print_portfolio(portfolio, market)

        elif choice == 2:
            action_buy(portfolio, market)

        elif choice == 3:
            action_sell(portfolio, market)

        elif choice == 4:
            action_simulate_market_day(market)

        elif choice == 5:
            print_performance_report(portfolio, market)

        elif choice == 6:
            print_warning(
                "\n  Option 6 is not available. Choose 7 for Future Wealth Predictor."
            )
            print_warning("  or 8 to Save & Exit.")

        elif choice == 7:
            action_future_wealth_predictor(portfolio, market)

        elif choice == 8:
            print_warning("\n  Saving portfolio...")
            if save_portfolio(portfolio, market):
                print_success(
                    "  Portfolio saved successfully to portfolio_data.json"
                )
                print_success("\n  Thanks for trading! Goodbye.")
            else:
                print_error("  Error saving portfolio. Please try again.")
                continue
            running = False


# Run the program when executed directly
if __name__ == "__main__":
    main()
