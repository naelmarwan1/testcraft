import pytest

from shop.cart import Cart
from shop.orders import OrderService


@pytest.fixture
def cart():
    return Cart()


@pytest.fixture
def stocked_cart(cart):
    cart.add_item("pen", "1.50", 2)
    cart.add_item("notebook", "4.00", 1)
    return cart


@pytest.fixture
def order_service():
    return OrderService()
