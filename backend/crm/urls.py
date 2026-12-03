from django.urls import path

from .views import customers, my_complaints, my_overview, my_renew


urlpatterns = [

    path(
        "customers/",
        customers
    ),

    path("me/overview/", my_overview),
    path("me/renew/", my_renew),
    path("me/complaints/", my_complaints),

]
