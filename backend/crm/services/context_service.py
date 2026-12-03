from crm.models import Customer, Subscription, Complaint


class ContextService:

    @staticmethod
    def build(phone_number: str):

        customer = Customer.objects.filter(
            phone_number=phone_number
        ).first()

        if customer is None:
            return None

        subscription = Subscription.objects.filter(
            customer=customer
        ).first()

        complaints = Complaint.objects.filter(
            customer=customer
        )

        return {
            "customer": customer,
            "subscription": subscription,
            "complaints": complaints,
        }