from .customer_tools import get_customer_by_phone

from .subscription_tools import get_subscription

from .complaint_tools import get_open_complaints


TOOLS = {

    "get_customer": get_customer_by_phone,

    "get_subscription": get_subscription,

    "get_complaints": get_open_complaints,

}