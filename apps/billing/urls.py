from django.urls import path

from .views import CurrentSubscriptionView, PlanCatalogView


urlpatterns = [
    path("plans/", PlanCatalogView.as_view(), name="billing-plans"),
    path(
        "subscription/",
        CurrentSubscriptionView.as_view(),
        name="current-subscription",
    ),
]
