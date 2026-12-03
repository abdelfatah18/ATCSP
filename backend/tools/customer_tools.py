from crm.models import Customer, Subscription
from ai_engine.tools.tool_registry import ToolRegistry


def get_customer_by_phone(phone_number):

    try:

        customer = Customer.objects.get(
            phone_number=phone_number
        )

        return customer

    except Customer.DoesNotExist:

        return None


def get_customer_info(context):

    customer = context.get("customer")

    if customer is None:

        return None

    return {

        "id": customer.id,

        "full_name": customer.full_name,

        "phone_number": customer.phone_number,

        "email": customer.email,

        "language": customer.language,

        "status": customer.status,

    }


def get_balance(context):

    subscription = context.get("subscription")

    if subscription is None:

        return None

    return {

        "balance": float(subscription.balance)

    }


def get_subscription(context):

    subscription = context.get("subscription")

    if subscription is None:

        return None

    return {

        "package_name": subscription.package_name,

        "remaining_data": subscription.remaining_data,

        "remaining_minutes": subscription.remaining_minutes,

        "balance": float(subscription.balance),

        "renewal_date": str(subscription.renewal_date)

    }


ToolRegistry.register(

    "get_customer_info",

    get_customer_info

)

ToolRegistry.register(

    "get_balance",

    get_balance

)

ToolRegistry.register(

    "get_subscription",

    get_subscription

)