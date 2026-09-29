import hashlib
import json
from uuid import uuid4

from django.conf import settings
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST
"""
李몄“: 14.4??寃곗젣 ?붾㈃)
"""
from rest_framework.views import APIView

from common.response import success_response
from coupons.models import Coupon
from reservations.models import Reservation

from . import services
from .models import Payment
from .serializers import PaymentCreateSerializer, PaymentDetailSerializer


class PaymentCreateView(APIView):
    """POST /api/payments/ ??14.4??'寃곗젣?섍린' 踰꾪듉.
    TODO(18??15.2??: request.user? reservation.member ?뚯쑀沅?寃利?common.permissions.IsOwner) 異붽?."""

    def post(self, request):
        serializer = PaymentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        reservation = Reservation.objects.get(pk=data["reservation_id"])
        coupon = Coupon.objects.get(pk=data["coupon_id"]) if data.get("coupon_id") else None

        payment = services.confirm_payment(reservation, data["payment_method"], coupon)
        return success_response(PaymentDetailSerializer(payment).data, status=201)


class PaymentRefundView(APIView):
    """POST /api/payments/{id}/refund/ - 결제 환불 API."""

    def post(self, request, payment_id):
        payment = Payment.objects.get(pk=payment_id)
        services.refund_payment(payment)
        return success_response(PaymentDetailSerializer(payment).data)


from .forms import MockPaymentForm
from .mock_data import PERFORMANCE, DATES, PRICING, CARDS, RECOMMENDATIONS, SEATS
from .mock_services import create_mock_receipt
from .venue_data import VENUE
def context():
    return {'performance': PERFORMANCE, 'dates': DATES, 'prices': PRICING, 'cards': CARDS, 'mock_config': {'seats': SEATS, 'prices': PRICING, 'fee': 2000, 'maxSeats': 4, 'dates': {d['id']: f"{d['id'][:4]}.{d['label']} {d['time']}" for d in DATES}}}

def booking(request):
    data = context()
    data['venue'] = VENUE
    data['venue_map_config'] = {'key': settings.KAKAO_MAP_JS_KEY, 'venue': VENUE}
    return render(request, 'payment/payment.html', data)

@never_cache
def checkout(request):
    data = context()
    # Reuse the pending attempt for retry/double-click handling. A new checkout
    # after completion starts a new demo attempt.
    if not request.session.get('payment_attempt') or request.session.get('payment_receipt'):
        request.session['payment_attempt'] = uuid4().hex
    data['payment_error'] = request.session.pop('payment_error', '')
    data['payment_attempt'] = request.session['payment_attempt']
    return render(request, 'payment/checkout.html', data)

@require_POST
@never_cache
def process_mock_payment(request):
    form = MockPaymentForm(request.POST)
    if not form.is_valid():
        request.session['payment_error'] = ' '.join(str(error) for errors in form.errors.values() for error in errors)
        return redirect('payment:checkout')
    data = form.cleaned_data
    if data['attempt'] != request.session.get('payment_attempt'):
        request.session['payment_error'] = '결제 화면을 새로 열고 다시 시도해주세요.'
        return redirect('payment:checkout')
    fingerprint = hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    previous = request.session.get('payment_receipt')
    if previous and previous.get('attempt') == data['attempt']:
        if previous.get('fingerprint') != fingerprint:
            request.session['payment_error'] = '이미 처리된 결제 요청입니다. 결제 화면을 다시 열어주세요.'
            return redirect('payment:checkout')
    else:
        receipt = create_mock_receipt(data)
        receipt.update(attempt=data['attempt'], fingerprint=fingerprint)
        request.session['payment_receipt'] = receipt
    return redirect('payment:complete')

@require_GET
@never_cache
def payment_complete(request):
    receipt = request.session.get('payment_receipt')
    if not receipt:
        return redirect('payment:checkout')
    data = context()
    data['receipt'] = receipt
    data['recommendations'] = RECOMMENDATIONS
    return render(request, 'payment/payment_complete.html', data)
