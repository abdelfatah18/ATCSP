from django.urls import path

from .views import login_user, logout_user, me

urlpatterns = [

    path(
        "login/",
        login_user
    ),

    path("logout/", logout_user),

    path("me/", me),

]
