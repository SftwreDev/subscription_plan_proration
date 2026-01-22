from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal


@dataclass(frozen=True)
class SubscriptionPlan:
    """
    Immutable representation of a subscription offering.

    This model captures the financial characteristics of a plan at a
    specific point in time. Instances are immutable to ensure that
    historical pricing and discount data used in billing calculations
    cannot be modified after creation.
    """

    price: Decimal
    billing_period_days: int
    discount: Decimal = Decimal("0.00")

    def __post_init__(self):
        # Enforce basic financial invariants early to prevent
        # invalid plans from propagating into billing logic.
        if self.price < 0:
            raise ValueError("Plan price cannot be negative")
        if self.billing_period_days <= 0:
            raise ValueError("Billing period must be positive")
        if self.discount < 0:
            raise ValueError("Discount cannot be negative")


@dataclass(frozen=True)
class PlanChangeRequest:
    """
    Value object describing a subscription plan change event.

    This object groups all inputs required to perform a proration
    calculation and is treated as immutable to preserve the integrity
    of billing decisions derived from it.
    """

    current_plan: SubscriptionPlan
    next_plan: SubscriptionPlan
    purchase_date: datetime
    change_date: datetime

    def __post_init__(self):
        # A plan change cannot occur before the plan was purchased.
        # This guard protects against invalid or inconsistent timelines.
        if self.purchase_date > self.change_date:
            raise ValueError("Purchase date cannot be after change date")


@dataclass
class InvoiceBreakdown:
    """
    Structured output of a proration calculation.

    This model represents the finalized financial outcome of a plan
    change, including the amount to charge (if any) and the computed
    end date of the next billing cycle. Values are expected to be
    fully rounded and suitable for invoicing.
    """

    total_invoiceable_amount: Decimal
    invoice_discount_component: Decimal
    invoice_tax_component: Decimal
    invoice_price_before_discount_taxes: Decimal
    next_plan_end_date: datetime
