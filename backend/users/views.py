from django.contrib.auth import authenticate, login, logout

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response


def _user_payload(user):
    customer = getattr(user, "customer", None)

    return {
        "username": user.username,
        "role": user.role,
        "is_staff": user.is_staff,
        "display_name": (
            customer.full_name
            if customer
            else (user.get_full_name() or user.username)
        ),
        "customer_name": customer.full_name if customer else None,
        "language": customer.language if customer else "ar",
    }


@api_view(["POST"])
def login_user(request):
    """
    Login for two separate portals.

    body: {"username", "password", "portal": "customer" | "staff"}
    A customer cannot enter the staff portal and vice versa, so the two
    kinds of account are never mixed up.
    """
    username = request.data.get("username")
    password = request.data.get("password")
    portal = request.data.get("portal")

    user = authenticate(username=username, password=password)

    if not user:
        return Response({"success": False, "reason": "bad_credentials"})

    if portal == "customer" and user.is_staff:
        return Response({"success": False, "reason": "staff_account"})

    if portal == "staff" and not user.is_staff:
        return Response({"success": False, "reason": "customer_account"})

    login(request, user)

    return Response({"success": True, **_user_payload(user)})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me(request):
    return Response(_user_payload(request.user))


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout_user(request):
    logout(request)
    return Response({"success": True})
