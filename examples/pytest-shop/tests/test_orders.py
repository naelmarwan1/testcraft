import time


def test_new_order_starts_pending(order_service, stocked_cart):
    order_id = order_service.submit(stocked_cart)
    assert order_service.status(order_id) == "pending"


def test_order_completes(order_service, stocked_cart):
    order_id = order_service.submit(stocked_cart)
    time.sleep(0.09)
    assert order_service.status(order_id) == "confirmed"
