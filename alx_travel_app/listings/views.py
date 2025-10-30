from django.shortcuts import render
from rest_framework import viewsets
from .models import Listing, Booking
from .serializers import ListingSerializer, BookingSerializer

import requests
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Booking, Payment


# Create your views here.
class ListingViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing listings.
    Provides list, retrieve, create, update, and delete operations.
    """
    queryset = Listing.objects.all()
    serializer_class = ListingSerializer


class BookingViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing bookings.
    Provides list, retrieve, create, update, and delete operations.
    """
    queryset = Booking.objects.all()
    serializer_class = BookingSerializer



CHAPA_INIT_URL = "https://api.chapa.co/v1/transaction/initialize"
CHAPA_VERIFY_URL = "https://api.chapa.co/v1/transaction/verify/"

class InitializePaymentView(APIView):
    def post(self, request):
        booking_id = request.data.get("booking_id")
        amount = request.data.get("amount")

        try:
            booking = Booking.objects.get(id=booking_id)
        except Booking.DoesNotExist:
            return Response({"error": "Booking not found"}, status=404)

        data = {
            "amount": str(amount),
            "currency": "ETB",
            "email": booking.user.email if hasattr(booking, "user") else "test@example.com",
            "first_name": "Traveler",
            "last_name": "User",
            "tx_ref": f"TRX-{booking_id}-{booking.id}",
            "callback_url": "http://localhost:8000/api/verify-payment/",
        }

        headers = {"Authorization": f"Bearer {settings.CHAPA_SECRET_KEY}"}

        response = requests.post(CHAPA_INIT_URL, json=data, headers=headers)
        chapa_response = response.json()

        if response.status_code == 200 and chapa_response.get("status") == "success":
            tx_ref = chapa_response["data"]["tx_ref"]
            Payment.objects.create(
                booking=booking,
                amount=amount,
                transaction_id=tx_ref,
                status="Pending",
            )
            return Response(chapa_response, status=200)
        return Response(chapa_response, status=400)


class VerifyPaymentView(APIView):
    def get(self, request):
        tx_ref = request.query_params.get("tx_ref")
        if not tx_ref:
            return Response({"error": "tx_ref required"}, status=400)

        headers = {"Authorization": f"Bearer {settings.CHAPA_SECRET_KEY}"}
        response = requests.get(f"{CHAPA_VERIFY_URL}{tx_ref}/", headers=headers)
        data = response.json()

        try:
            payment = Payment.objects.get(transaction_id=tx_ref)
        except Payment.DoesNotExist:
            return Response({"error": "Payment not found"}, status=404)

        if data["status"] == "success" and data["data"]["status"] == "success":
            payment.status = "Completed"
        else:
            payment.status = "Failed"

        payment.save()
        return Response(data, status=200)
