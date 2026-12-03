from crm.models import Complaint


def get_open_complaints(customer):

    return Complaint.objects.filter(

        customer=customer,

        status="open"

    )