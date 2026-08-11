from django.contrib.auth.views import LogoutView
from django.urls import path

from .views import (
    AnalyticsPage,
    ChannelsPage,
    DashboardView,
    FeedbackPage,
    PhoenixLoginView,
    ProductCreatePage,
    ProductListPage,
    ProductUpdatePage,
    SignupView,
)


app_name = "dashboard"

urlpatterns = [
    path("login/", PhoenixLoginView.as_view(), name="login"),
    path("signup/", SignupView.as_view(), name="signup"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("", DashboardView.as_view(), name="home"),
    path("products/", ProductListPage.as_view(), name="products"),
    path("products/new/", ProductCreatePage.as_view(), name="product-create"),
    path(
        "products/<uuid:uuid>/edit/",
        ProductUpdatePage.as_view(),
        name="product-edit",
    ),
    path("channels/", ChannelsPage.as_view(), name="channels"),
    path("analytics/", AnalyticsPage.as_view(), name="analytics"),
    path("feedback/", FeedbackPage.as_view(), name="feedback"),
]
