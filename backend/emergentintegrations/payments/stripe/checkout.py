class CheckoutSessionRequest:
    # Placeholder shape; you can extend later
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)

class CheckoutSessionResponse:
    def __init__(self, url: str = "https://example.com/checkout"):
        self.url = url

class CheckoutStatusResponse:
    def __init__(self, status: str = "mock"):
        self.status = status

class StripeCheckout:
    def __init__(self, *args, **kwargs):
        pass

    def create_checkout_session(self, *args, **kwargs) -> CheckoutSessionResponse:
        # Return a harmless mock URL
        return CheckoutSessionResponse()

    def get_checkout_status(self, *args, **kwargs) -> CheckoutStatusResponse:
        # Always return a mock status for now
        return CheckoutStatusResponse("mock")
