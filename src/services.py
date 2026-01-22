from datetime import timedelta
from decimal import Decimal

from src.config import TAX_RATE
from src.models import InvoiceBreakdown, PlanChangeRequest, SubscriptionPlan
from src.utils import days_between, round_currency


class ProrationCalculator:
    """
    Computes financial adjustments for mid-cycle subscription plan changes.

    This class encapsulates all proration rules, including upgrade charges,
    downgrade time extensions, discount application, and tax handling.
    """

    def calculate(self, request: PlanChangeRequest) -> InvoiceBreakdown:
        """
        Calculates the financial impact of switching subscription plans.

        The method determines how much of the current billing period has
        been consumed, converts any remaining value into a monetary credit,
        and applies that credit according to the type of plan change:

        - Upgrades result in a prorated charge.
        - Downgrades extend the billing period instead of issuing refunds.
        - Switching to the same plan is treated as a no-op.

        Args:
            request: Immutable description of the plan change and relevant dates.

        Returns:
            A fully-populated InvoiceBreakdown representing the charge
            (if any) and the next billing cycle end date.
        """
        current = request.current_plan
        next_plan = request.next_plan
        today = request.change_date

        # Determine how many days of the current billing cycle have elapsed.
        # The value is clamped to avoid negative usage or overflow beyond
        # the plan's total billing period.
        days_used_count = min(
            max(days_between(request.purchase_date, today), Decimal(0)),
            Decimal(current.billing_period_days),
        )

        # Compute the proportion of the billing cycle that remains unused.
        unused_ratio = (
            Decimal(current.billing_period_days) - days_used_count
        ) / Decimal(current.billing_period_days)

        # Convert unused time into monetary value, factoring in discounts
        # and tax, since credits represent real, previously paid value.
        current_effective = self._apply_discount(
            current.price, current.discount
        )
        current_with_tax = self._apply_tax(current_effective)
        unused_value = current_with_tax * unused_ratio

        # Route calculation based on relative plan pricing.
        if next_plan.price > current.price:
            return self._handle_upgrade(request, unused_value)
        elif next_plan.price < current.price:
            return self._handle_downgrade(request, unused_value)
        else:
            return self._handle_same_plan(request)

    def _handle_upgrade(
        self, request: PlanChangeRequest, unused_value: Decimal
    ) -> InvoiceBreakdown:
        """
        Handles an upgrade by applying unused credit toward the new plan.

        Any remaining value from the current plan is deducted from the
        new plan's price. Discounts are applied next, followed by tax.
        """
        next_plan = request.next_plan

        # Apply unused credit to the new plan price, never allowing
        # the intermediate charge to go negative.
        raw_charge = max(next_plan.price - unused_value, Decimal(0))
        discounted = self._apply_discount(raw_charge, next_plan.discount)
        tax = discounted * TAX_RATE
        total = discounted + tax

        return InvoiceBreakdown(
            total_invoiceable_amount=round_currency(total),
            invoice_discount_component=round_currency(next_plan.discount),
            invoice_tax_component=round_currency(tax),
            invoice_price_before_discount_taxes=round_currency(next_plan.price),
            # Upgrades reset the billing cycle from the change date.
            next_plan_end_date=request.change_date
            + timedelta(days=next_plan.billing_period_days),
        )

    def _handle_downgrade(
        self, request: PlanChangeRequest, unused_value: Decimal
    ) -> InvoiceBreakdown:
        """
        Handles a downgrade by extending the billing period.

        No refunds are issued for downgrades. Instead, any remaining value
        from the higher-priced plan is converted into additional time on
        the lower-priced plan.
        """
        next_plan = request.next_plan
        next_effective = self._apply_discount(
            next_plan.price, next_plan.discount
        )

        # Determine the daily cost of the new plan (including tax),
        # which is used to translate monetary credit into extra days.
        daily_rate_total = self._apply_tax(next_effective) / Decimal(
            next_plan.billing_period_days
        )

        if daily_rate_total > 0:
            extra_days = float(unused_value / daily_rate_total)
        else:
            # Safeguard against division by zero or fully discounted plans.
            extra_days = 0.0

        return InvoiceBreakdown(
            total_invoiceable_amount=Decimal("0.00"),
            invoice_discount_component=round_currency(next_plan.discount),
            invoice_tax_component=round_currency(next_effective * TAX_RATE),
            invoice_price_before_discount_taxes=round_currency(next_plan.price),
            # Base billing period plus additional days from unused credit.
            next_plan_end_date=request.change_date
            + timedelta(days=next_plan.billing_period_days + extra_days),
        )

    def _handle_same_plan(self, request: PlanChangeRequest) -> InvoiceBreakdown:
        """
        Handles a plan change where pricing remains unchanged.

        The request is treated as a no-op: no charge is generated and the
        original billing schedule is preserved.
        """
        current = request.current_plan
        next_plan = request.next_plan

        effective = self._apply_discount(
            current.price, next_plan.discount
        )

        return InvoiceBreakdown(
            total_invoiceable_amount=Decimal("0.00"),
            invoice_discount_component=round_currency(next_plan.discount),
            invoice_tax_component=round_currency(effective * TAX_RATE),
            invoice_price_before_discount_taxes=round_currency(current.price),
            next_plan_end_date=request.purchase_date
            + timedelta(days=current.billing_period_days),
        )

    @staticmethod
    def _apply_discount(price: Decimal, discount: Decimal) -> Decimal:
        """
        Applies a flat discount to a price.

        The resulting value is clamped at zero to prevent negative charges.
        """
        return max(price - discount, Decimal("0.00"))

    @staticmethod
    def _apply_tax(amount: Decimal) -> Decimal:
        """
        Applies the configured tax rate to the given amount.

        Tax is calculated after discounts and before rounding.
        """
        return amount * (Decimal("1") + TAX_RATE)
