from crm.models import Subscription


def get_subscription(customer):

    try:

        return Subscription.objects.get(
            customer=customer
        )

    except Subscription.DoesNotExist:

        return None