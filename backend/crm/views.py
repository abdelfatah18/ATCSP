from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .models import Customer
from .serializers import CustomerSerializer


@api_view(["GET"])
@permission_classes([IsAdminUser])
def customers(request):
    queryset = Customer.objects.all()

    serializer = CustomerSerializer(queryset, many=True)
    return Response(serializer.data)

# ---------------------------------------------------------------------
# Customer self-service API (the logged-in subscriber's own data)
# ---------------------------------------------------------------------

from datetime import date

from rest_framework import status

from billing.models import Package
from ai_engine.tools.renew_package import RenewPackageTool

from .models import Complaint, Subscription


RENEW_MESSAGES_AR = {
    "Insufficient balance to renew this package.":
        "رصيدك مش كفاية لتجديد الباقة.",
    "Package renewal is unavailable because the customer account is suspended.":
        "الحساب موقوف، مينفعش تجدد الباقة دلوقتي.",
    "This package is currently inactive.":
        "الباقة دي متوقفة حالياً.",
    "No subscription was found for this customer.":
        "مفيش اشتراك مسجل على حسابك.",
}


def _current_customer(request):
    return getattr(request.user, "customer", None)


def _no_customer():
    return Response(
        {"error": "No telecom customer is linked to this account."},
        status=status.HTTP_403_FORBIDDEN,
    )


def _complaint_json(complaint):
    return {
        "id": complaint.id,
        "title": complaint.title,
        "description": complaint.description,
        "status": complaint.status,
        "created_at": complaint.created_at,
    }


def _subscription_json(subscription):
    if subscription is None:
        return None

    package = subscription.package
    days_left = (subscription.renewal_date - date.today()).days

    return {
        "package_name": subscription.package_name,
        "package_price": str(package.price) if package else None,
        "balance": str(subscription.balance),
        "remaining_data": subscription.remaining_data,
        "data_capacity": package.data_capacity if package else None,
        "remaining_minutes": subscription.remaining_minutes,
        "minutes_capacity": package.minutes_capacity if package else None,
        "renewal_date": subscription.renewal_date.isoformat(),
        "days_left": days_left,
    }


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def my_overview(request):
    """Everything the customer dashboard needs in one call."""
    customer = _current_customer(request)

    if customer is None:
        return _no_customer()

    subscription = (
        Subscription.objects.select_related("package")
        .filter(customer=customer)
        .first()
    )

    complaints = Complaint.objects.filter(customer=customer).order_by(
        "-created_at"
    )

    packages = Package.objects.filter(is_active=True)

    return Response({
        "customer": {
            "name": customer.full_name,
            "phone": customer.phone_number,
            "email": customer.email,
            "language": customer.language,
            "status": customer.status,
        },
        "subscription": _subscription_json(subscription),
        "complaints": [_complaint_json(c) for c in complaints],
        "packages": [
            {
                "id": p.id,
                "name": p.name,
                "price": str(p.price),
                "data": p.data_capacity,
                "minutes": p.minutes_capacity,
                "validity_days": p.validity_days,
                "current": bool(
                    subscription and subscription.package_id == p.id
                ),
            }
            for p in packages
        ],
    })


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def my_renew(request):
    """Renew the customer's current package (the UI asks to confirm)."""
    customer = _current_customer(request)

    if customer is None:
        return _no_customer()

    subscription = Subscription.objects.filter(customer=customer).first()

    result = RenewPackageTool.execute(
        {"subscription": subscription},
        customer_confirmed=True,
    )

    if not result.get("success"):
        message = result.get("message", "Renewal failed.")

        if customer.language == "ar":
            message = RENEW_MESSAGES_AR.get(message, message)

        return Response(
            {"success": False, "error": message},
            status=status.HTTP_400_BAD_REQUEST,
        )

    return Response(result)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def my_complaints(request):
    """Create a complaint from the dashboard."""
    customer = _current_customer(request)

    if customer is None:
        return _no_customer()

    title = str(request.data.get("title", "")).strip()[:255]
    description = str(request.data.get("description", "")).strip()

    if not title or not description:
        return Response(
            {"error": "Title and description are required."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    complaint = Complaint.objects.create(
        customer=customer,
        title=title,
        description=description,
    )

    return Response(
        _complaint_json(complaint),
        status=status.HTTP_201_CREATED,
    )
