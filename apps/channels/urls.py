from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    ChannelConnectionViewSet,
    ChannelListingViewSet,
    EtsyDraftListingView,
    EtsyOAuthCallbackView,
    EtsyOAuthStartView,
)


router = DefaultRouter()
router.register("connections", ChannelConnectionViewSet, basename="channel-connection")
router.register("listings", ChannelListingViewSet, basename="channel-listing")

urlpatterns = router.urls
urlpatterns += [
    path("etsy/connect/", EtsyOAuthStartView.as_view(), name="etsy-connect"),
    path("etsy/callback/", EtsyOAuthCallbackView.as_view(), name="etsy-callback"),
    path(
        "etsy/draft-listing/",
        EtsyDraftListingView.as_view(),
        name="etsy-draft-listing",
    ),
]
