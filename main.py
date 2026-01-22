import logging
import sys
from datetime import datetime
from decimal import Decimal

from src.models import PlanChangeRequest, SubscriptionPlan
from src.services import ProrationCalculator

# Configure console-only logging for clarity when running locally.
# We keep the format minimal to make financial outputs easy to scan.
logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)

logger = logging.getLogger(__name__)


def main() -> None:
    """
    Runs a small set of proration scenarios to demonstrate system behavior.

    This function covers:
    - An upgrade scenario where the user moves to a higher-priced plan
      mid-billing-cycle and is charged the prorated difference.
    - A downgrade scenario where the user switches to a cheaper plan
      and receives value via an extended billing period instead of
      an immediate refund.

    The output is logged to stdout to make results explicit and auditable.
    """
    # Define baseline subscription plans.
    # These are intentionally simple to isolate proration behavior
    # from plan configuration complexity.
    basic_plan = SubscriptionPlan(
        price=Decimal("10.00"),
        billing_period_days=30,
        discount=Decimal("0.00"),
    )

    premium_plan = SubscriptionPlan(
        price=Decimal("40.00"),
        billing_period_days=30,
        discount=Decimal("5.00"),
    )

    # --- Upgrade scenario ---
    # User upgrades partway through the billing cycle.
    # The remaining unused value of the current plan is credited
    # toward the cost of the new plan.
    logger.info("=== Case: Upgrading from Basic to Premium ===")

    purchase_date = datetime(2023, 1, 1)
    change_date = datetime(2023, 1, 15)  # Mid-cycle change (14 days elapsed)

    request = PlanChangeRequest(
        current_plan=basic_plan,
        next_plan=premium_plan,
        purchase_date=purchase_date,
        change_date=change_date,
    )

    calculator = ProrationCalculator()
    invoice = calculator.calculate(request)

    logger.info(f"Old Plan Price:           ${basic_plan.price}")
    logger.info(f"New Plan Price:           ${premium_plan.price}")
    logger.info(f"Amount Charged Today:     ${invoice.total_invoiceable_amount}")
    logger.info(f"Next Renewal Date:        {invoice.next_plan_end_date}")
    logger.info("-" * 40)

    # --- Downgrade scenario ---
    # Downgrades do not trigger refunds. Instead, any remaining value
    # from the higher-priced plan is converted into additional time
    # on the lower-priced plan.
    logger.info("=== Case: Downgrading from Premium to Basic ===")

    purchase_date_2 = datetime(2023, 2, 1)
    change_date_2 = datetime(2023, 2, 11)  # 10 days into the cycle

    request_downgrade = PlanChangeRequest(
        current_plan=premium_plan,
        next_plan=basic_plan,
        purchase_date=purchase_date_2,
        change_date=change_date_2,
    )

    invoice_downgrade = calculator.calculate(request_downgrade)

    logger.info(f"Amount Charged Today:     ${invoice_downgrade.total_invoiceable_amount}")
    logger.info(f"Next Renewal Date:        {invoice_downgrade.next_plan_end_date}")
    logger.info(
        "(Downgrades extend the billing period instead of issuing refunds)"
    )


if __name__ == "__main__":
    main()