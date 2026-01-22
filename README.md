# Subscription Plan Proration

A Python library for calculating prorated charges and billing adjustments when customers change subscription plans mid-cycle.

## Overview

This system handles the financial calculations required when a customer switches between subscription plans before their current billing period ends. It supports three scenarios:

- **Upgrades**: Customers moving to a higher-priced plan are charged the prorated difference, with unused value from their current plan credited toward the new plan.
- **Downgrades**: Customers moving to a lower-priced plan receive extended billing periods instead of refunds. The unused value is converted into additional days on the new plan.
- **Same Plan**: Switching to the same plan (e.g., updating discounts) preserves the original billing schedule with no charge.

All calculations account for discounts and taxes, ensuring accurate and auditable billing adjustments.

## Features

- Precise financial calculations using `Decimal` to avoid floating-point errors
- Support for plan discounts and tax calculations
- Automatic handling of upgrade, downgrade, and same-plan scenarios
- Immutable data models to preserve billing integrity
- Comprehensive test coverage

## Installation

This project uses only Python standard library modules, so no external dependencies are required. Python 3.7+ is recommended.

```bash
# Clone the repository
git clone <repository-url>
cd subscription_plan_proration
```

## Quick Start

### Running the Demo

The `main.py` script demonstrates basic proration scenarios:

```bash
python main.py
```

This will output examples showing:
- An upgrade scenario (Basic → Premium mid-cycle)
- A downgrade scenario (Premium → Basic mid-cycle)

### Basic Usage

```python
from datetime import datetime
from decimal import Decimal
from src.models import PlanChangeRequest, SubscriptionPlan
from src.services import ProrationCalculator

# Define subscription plans
basic_plan = SubscriptionPlan(
    price=Decimal("10.00"),
    billing_period_days=30,
    discount=Decimal("0.00")
)

premium_plan = SubscriptionPlan(
    price=Decimal("40.00"),
    billing_period_days=30,
    discount=Decimal("5.00")
)

# Create a plan change request
request = PlanChangeRequest(
    current_plan=basic_plan,
    next_plan=premium_plan,
    purchase_date=datetime(2023, 1, 1),
    change_date=datetime(2023, 1, 15)  # 14 days into the cycle
)

# Calculate the proration
calculator = ProrationCalculator()
invoice = calculator.calculate(request)

print(f"Amount to charge: ${invoice.total_invoiceable_amount}")
print(f"Next renewal date: {invoice.next_plan_end_date}")
```

## Project Structure

```
subscription_plan_proration/
├── src/
│   ├── __init__.py
│   ├── config.py          # Configuration constants (tax rate, etc.)
│   ├── models.py          # Data models (SubscriptionPlan, PlanChangeRequest, InvoiceBreakdown)
│   ├── services.py         # ProrationCalculator class
│   └── utils.py            # Utility functions (date calculations, rounding)
├── tests/
│   └── test_proration.py   # Unit tests
└── main.py                 # Demo script
```

## Core Components

### Models

- **`SubscriptionPlan`**: Represents a subscription tier with price, billing period, and optional discount. Immutable to preserve historical pricing data.
- **`PlanChangeRequest`**: Encapsulates all inputs needed for a proration calculation (current plan, next plan, purchase date, change date).
- **`InvoiceBreakdown`**: The result of a proration calculation, including the charge amount, tax components, and next billing date.

### Services

- **`ProrationCalculator`**: The main service class that handles all proration logic. The `calculate()` method routes to appropriate handlers based on plan price differences.

### Configuration

- **`TAX_RATE`**: Currently set to 10% (0.10). Modify in `src/config.py` to adjust.

## How It Works

### Upgrade Calculation

1. Calculate how many days of the current billing period have been used
2. Determine the unused portion and convert it to monetary value (including discounts and tax)
3. Subtract the unused credit from the new plan's price
4. Apply the new plan's discount
5. Apply tax to the resulting amount
6. Reset the billing cycle from the change date

### Downgrade Calculation

1. Calculate unused value from the current plan (same as upgrade)
2. Determine the daily rate of the new plan (including tax)
3. Convert the unused value into additional days on the new plan
4. Extend the billing period by the base period plus the extra days
5. No charge is generated (value is delivered via time extension)

### Same Plan Calculation

- No charge is generated
- Original billing schedule is preserved
- Discount changes are reflected in the invoice breakdown

## Testing

Run the test suite with:

```bash
python -m unittest discover tests
```

Or run a specific test file:

```bash
python -m unittest tests.test_proration
```

The test suite includes:
- Spec verification examples (upgrade and downgrade scenarios)
- Edge cases (start of period, end of period)
- Validation tests (negative prices, invalid dates)
- Large discount handling

## Example Scenarios

### Example 1: Upgrade Mid-Cycle

**Setup:**
- Current plan: $100/month, purchased 15 days ago (30-day period)
- Discount: $10
- Next plan: $150/month, discount: $15
- Tax rate: 10%

**Result:**
- Unused credit: $49.50 (50% of $99 after discount and tax)
- Charge calculation: $150 - $49.50 = $100.50
- After discount: $100.50 - $15 = $85.50
- After tax: $85.50 × 1.10 = **$94.05**

### Example 2: Downgrade Mid-Cycle

**Setup:**
- Current plan: $150/month, purchased 15 days ago
- Discount: $15
- Next plan: $100/month, discount: $10

**Result:**
- Unused credit: $74.25
- Daily rate of new plan: $3.30 (including tax)
- Extra days: $74.25 ÷ $3.30 = 22.5 days
- Billing period extended: 30 days + 22.5 days = **52.5 days total**
- Charge: **$0.00** (value delivered via time extension)

## Design Decisions

- **No Refunds for Downgrades**: Instead of issuing refunds, the system extends billing periods. This simplifies accounting and cash flow management.
- **Decimal Precision**: All monetary calculations use Python's `Decimal` type to avoid floating-point precision issues.
- **Immutable Models**: Data models are frozen to prevent accidental modification of billing data.
- **Tax After Discounts**: Tax is calculated on the discounted amount, not the base price.

## Configuration

Modify `src/config.py` to adjust:

- `TAX_RATE`: The tax rate applied to all transactions (default: 10%)
- `SECONDS_PER_DAY`: Used for precise day calculations (default: 86,400)

