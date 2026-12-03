
import calendar
from decimal import Decimal
from django.db import transaction

from crm.models import Subscription


class RenewPackageTool:
    @staticmethod
    def _add_one_month(current_date):
        next_month = current_date.month % 12 + 1
        next_year = current_date.year + (1 if current_date.month == 12 else 0)

        last_day = calendar.monthrange(next_year, next_month)[1]
        next_day = min(current_date.day, last_day)

        return current_date.replace(
            year=next_year,
            month=next_month,
            day=next_day,
        )

    @staticmethod
    def execute(context, customer_confirmed=False):
        original_subscription = context.get("subscription")

        if original_subscription is None:
            return {
                "success": False,
                "message": "No subscription was found for this customer.",
            }

        with transaction.atomic():
            try:
                subscription = (
                    Subscription.objects
                    .select_for_update()
                    .get(pk=original_subscription.pk)
                )
            except Subscription.DoesNotExist:
                return {
                    "success": False,
                    "message": "The subscription no longer exists.",
                }
            if subscription.customer.status != "active":
                return {
                    "success": False,
                    "message": (
                        "Package renewal is unavailable because "
                        "the customer account is suspended."
                    ),
                }
            if subscription.package_id is None:
                return {
                    "success": False,
                    "message": (
                        "Renewal is unavailable because no package "
                        "is linked to this subscription."
                    ),
                }

            package = subscription.package

            if not package.is_active:
                return {
                    "success": False,
                    "message": "This package is currently inactive.",
                }

            if (
                package.price is None
                or package.price < Decimal("0")
                or package.data_capacity is None
                or package.data_capacity < 0
                or package.minutes_capacity is None
                or package.minutes_capacity < 0
                or subscription.renewal_date is None
            ):
                return {
                    "success": False,
                    "message": "The package or subscription configuration is invalid.",
                }

            price = package.price

            if customer_confirmed is not True:
                # Nothing is charged until the customer explicitly agrees.
                return {
                    "success": False,
                    "requires_confirmation": True,
                    "message": (
                        "Ask the customer to confirm the renewal first."
                    ),
                    "package": package.name,
                    "price": str(price),
                    "available_balance": str(subscription.balance),
                }

            if subscription.balance < price:
                return {
                    "success": False,
                    "message": "Insufficient balance to renew this package.",
                    "required_balance": str(price),
                    "available_balance": str(subscription.balance),
                }

            new_renewal_date = RenewPackageTool._add_one_month(
                subscription.renewal_date
            )

            subscription.balance -= price
            subscription.remaining_data = package.data_capacity
            subscription.remaining_minutes = package.minutes_capacity
            subscription.renewal_date = new_renewal_date

            subscription.save(
                update_fields=[
                    "balance",
                    "remaining_data",
                    "remaining_minutes",
                    "renewal_date",
                ]
            )

            return {
                "success": True,
                "message": "Package renewed successfully.",
                "package": package.name,
                "price_charged": str(price),
                "remaining_balance": str(subscription.balance),
                "remaining_data": subscription.remaining_data,
                "remaining_minutes": subscription.remaining_minutes,
                "renewal_date": subscription.renewal_date.isoformat(),
            }