from __future__ import annotations
import uuid
from typing import Any, Dict, Optional

class CheckoutSessionRequest:
    def __init__(self, amount: float, currency: str, success_url: str, cancel_url: str, metadata: Optional[Dict[str, Any]] = None):
        self.amount = amount
        self.currency = currency
        self.success_url = success_url
        self.cancel_url = cancel_url
        self.metadata = metadata or {}

class CheckoutSessionResponse:
    def __init__(self, url: str, session_id: str):
        self.url = url
        self.session_id = session_id

class CheckoutStatusResponse:
    def __init__(self, status: str = "completed", payment_status: str = "paid", amount_total: float = 0.0, currency: str = "usd"):
        self.status = status
        self.payment_status = payment_status
        self.amount_total = amount_total
        self.currency = currency

class WebhookResponse:
    def __init__(self, event_type: str, session_id: str, payment_status: str):
        self.event_type = event_type
        self.session_id = session_id
        self.payment_status = payment_status

class StripeCheckout:
    def __init__(self, api_key: str, webhook_url: str = ""):
        self.api_key = api_key
        self.webhook_url = webhook_url

    async def create_checkout_session(self, request: CheckoutSessionRequest) -> CheckoutSessionResponse:
        sid = f"cs_test_{uuid.uuid4().hex[:24]}"
        url = request.success_url.replace("{CHECKOUT_SESSION_ID}", sid)
        return CheckoutSessionResponse(url=url, session_id=sid)

    async def get_checkout_status(self, session_id: str) -> CheckoutStatusResponse:
        return CheckoutStatusResponse(status="completed", payment_status="paid", amount_total=0.0, currency="usd")

    async def handle_webhook(self, body: bytes, signature: Optional[str]) -> WebhookResponse:
        fake_session_id = f"cs_test_{uuid.uuid4().hex[:24]}"
        return WebhookResponse(event_type="checkout.session.completed", session_id=fake_session_id, payment_status="paid")
