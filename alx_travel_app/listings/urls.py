from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ListingViewSet, BookingViewSet
from .views import InitializePaymentView, VerifyPaymentView

router = DefaultRouter()
router.register(r'listings', ListingViewSet, basename='listing')
router.register(r'bookings', BookingViewSet, basename='booking')

urlpatterns = [
    path('api/', include(router.urls)),
]


urlpatterns = [
    path('api/initiate-payment/', InitializePaymentView.as_view(), name='initiate-payment'),
    path('api/verify-payment/', VerifyPaymentView.as_view(), name='verify-payment'),
]
