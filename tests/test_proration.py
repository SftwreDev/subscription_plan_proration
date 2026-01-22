import unittest
from datetime import datetime, timedelta
from decimal import Decimal

from src.models import PlanChangeRequest, SubscriptionPlan, InvoiceBreakdown
from src.services import ProrationCalculator


class TestProrationCalculator(unittest.TestCase):
    """
    Test suite validating proration behavior for subscription plan changes.

    These tests are intentionally aligned with the written specification and
    focus on correctness, edge-case handling, and financial invariants.
    """

    def setUp(self):
        """
        Initializes shared test fixtures.

        All tests assume a mid-cycle plan change occurring 15 days after the
        original purchase date unless stated otherwise.
        """
        self.calculator = ProrationCalculator()
        self.today = datetime(2023, 6, 15)
        self.base_start_date = self.today - timedelta(days=15)

    def test_upgrade_spec_example(self):
        """
        Spec example: upgrading from a $100 plan to a $150 plan after 15 days.

        Expected behavior:
        - Unused value from the current plan is credited
        - Discount is applied to the new plan
        - Tax is applied after discounts
        - Billing cycle resets from the change date
        """
        current = SubscriptionPlan(
            price=Decimal("100.00"),
            billing_period_days=30,
            discount=Decimal("10.00"),
        )
        next_plan = SubscriptionPlan(
            price=Decimal("150.00"),
            billing_period_days=30,
            discount=Decimal("15.00"),
        )

        request = PlanChangeRequest(
            current_plan=current,
            next_plan=next_plan,
            purchase_date=self.base_start_date,
            change_date=self.today,
        )

        invoice = self.calculator.calculate(request)

        # Breakdown (from spec):
        #   - Unused credit:   $49.50
        #   - New plan cost:  $100.50
        #   - After discount: $85.50
        #   - After tax:      $94.05
        self.assertEqual(invoice.total_invoiceable_amount, Decimal("94.05"))

        # Upgrades reset the billing cycle starting from the change date
        expected_end = self.today + timedelta(days=30)
        self.assertEqual(invoice.next_plan_end_date, expected_end)

    def test_downgrade_spec_example(self):
        """
        Spec example: downgrading from a $150 plan to a $100 plan after 15 days.

        Expected behavior:
        - No refunds are issued
        - Remaining value is converted into additional subscription time
        """
        current = SubscriptionPlan(
            price=Decimal("150.00"),
            billing_period_days=30,
            discount=Decimal("15.00"),
        )
        next_plan = SubscriptionPlan(
            price=Decimal("100.00"),
            billing_period_days=30,
            discount=Decimal("10.00"),
        )

        request = PlanChangeRequest(
            current_plan=current,
            next_plan=next_plan,
            purchase_date=self.base_start_date,
            change_date=self.today,
        )

        invoice = self.calculator.calculate(request)

        # Downgrades should never generate a charge
        self.assertEqual(invoice.total_invoiceable_amount, Decimal("0.00"))

        # Remaining value extends the billing period by 22.5 days
        expected_end = self.today + timedelta(days=30) + timedelta(days=22.5)
        self.assertEqual(invoice.next_plan_end_date, expected_end)

    def test_same_plan_change(self):
        """
        Switching to the same plan is treated as a no-op.

        Expected behavior:
        - No charge
        - Original billing schedule remains unchanged
        """
        plan = SubscriptionPlan(Decimal("100.00"), 30)

        request = PlanChangeRequest(
            current_plan=plan,
            next_plan=plan,
            purchase_date=self.base_start_date,
            change_date=self.today,
        )

        invoice = self.calculator.calculate(request)

        self.assertEqual(invoice.total_invoiceable_amount, Decimal("0.00"))

        # Billing period continues from the original purchase date
        expected_end = self.base_start_date + timedelta(days=30)
        self.assertEqual(invoice.next_plan_end_date, expected_end)

    def test_edge_case_start_of_period(self):
        """
        Edge case: plan change occurs immediately after purchase.

        Expected behavior:
        - Full unused value from the current plan is credited
        - Charge reflects only the price difference after credit and tax
        """
        current = SubscriptionPlan(Decimal("100.00"), 30)
        next_plan = SubscriptionPlan(Decimal("200.00"), 30)

        request = PlanChangeRequest(
            current_plan=current,
            next_plan=next_plan,
            purchase_date=self.today,
            change_date=self.today,
        )

        invoice = self.calculator.calculate(request)

        # Full unused credit (with tax): $110
        # New plan price:               $200
        # Charge before tax:            $90
        # Final charge after tax:       $99
        self.assertEqual(invoice.total_invoiceable_amount, Decimal("99.00"))

    def test_edge_case_end_of_period(self):
        """
        Edge case: plan change occurs at the very end of the billing cycle.

        Expected behavior:
        - No unused credit remains
        - User is charged the full new plan price including tax
        """
        current = SubscriptionPlan(Decimal("100.00"), 30)
        next_plan = SubscriptionPlan(Decimal("200.00"), 30)

        purchase_date = self.today - timedelta(days=30)

        request = PlanChangeRequest(
            current_plan=current,
            next_plan=next_plan,
            purchase_date=purchase_date,
            change_date=self.today,
        )

        invoice = self.calculator.calculate(request)

        self.assertEqual(invoice.total_invoiceable_amount, Decimal("220.00"))

    def test_large_discount_graceful_handling(self):
        """
        Ensures discounts larger than the plan price are handled safely.

        Expected behavior:
        - Effective plan price is clamped at zero
        - No negative charges are produced
        """
        current = SubscriptionPlan(Decimal("100.00"), 30)
        next_plan = SubscriptionPlan(
            price=Decimal("100.00"),
            billing_period_days=30,
            discount=Decimal("200.00"),  # Discount exceeds plan price
        )

        request = PlanChangeRequest(
            current_plan=current,
            next_plan=next_plan,
            purchase_date=self.base_start_date,
            change_date=self.today,
        )

        invoice = self.calculator.calculate(request)

        self.assertEqual(invoice.total_invoiceable_amount, Decimal("0.00"))

    def test_negative_price_validation(self):
        """
        Plan configuration validation: prices must be non-negative.
        """
        with self.assertRaises(ValueError):
            SubscriptionPlan(Decimal("-10.00"), 30)

    def test_invalid_dates_validation(self):
        """
        Request validation: purchase date must not occur after change date.
        """
        plan = SubscriptionPlan(Decimal("10.00"), 30)
        future = self.today + timedelta(days=1)

        with self.assertRaises(ValueError):
            PlanChangeRequest(
                plan,
                plan,
                purchase_date=future,
                change_date=self.today,
            )


if __name__ == "__main__":
    unittest.main()
