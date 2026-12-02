"""Bad input to the returns and order-completion endpoints must come back as
400 or 404, never as a 500 or a silently accepted zero-quantity return."""

import uuid

import pytest

from apps.inventory.models import Return
from tests.conftest import auth_headers

pytestmark = pytest.mark.django_db


@pytest.fixture()
def completed_order(api_client, employee_user, product):
    line = {"product_id": str(product.id), "quantity": 4}
    so = api_client.post("/sales-orders/", {"items": [line]}, format="json", **auth_headers(employee_user)).json()
    res = api_client.post(f"/sales-orders/{so['id']}/complete/", **auth_headers(employee_user))
    assert res.status_code == 200
    return so


def _file_return(api_client, manager_user, payload):
    return api_client.post("/returns/", payload, format="json", **auth_headers(manager_user))


@pytest.mark.parametrize("quantity", [0, -3, "abc", None, 1.5])
def test_return_with_a_bad_quantity_is_rejected(api_client, manager_user, product, completed_order, quantity):
    payload = {"sales_order": completed_order["id"], "product": str(product.id), "quantity": quantity, "reason": "damaged"}
    res = _file_return(api_client, manager_user, payload)
    assert res.status_code == 400
    assert Return.objects.count() == 0


@pytest.mark.parametrize("missing", ["sales_order", "product", "quantity"])
def test_return_missing_a_required_field_is_rejected(api_client, manager_user, product, completed_order, missing):
    payload = {"sales_order": completed_order["id"], "product": str(product.id), "quantity": 1, "reason": "damaged"}
    del payload[missing]
    assert _file_return(api_client, manager_user, payload).status_code == 400


def test_return_for_an_unknown_sales_order_is_rejected(api_client, manager_user, product):
    payload = {"sales_order": str(uuid.uuid4()), "product": str(product.id), "quantity": 1, "reason": "damaged"}
    assert _file_return(api_client, manager_user, payload).status_code in (400, 404)


def test_return_with_a_malformed_sales_order_id_is_rejected(api_client, manager_user, product):
    payload = {"sales_order": "not-a-uuid", "product": str(product.id), "quantity": 1, "reason": "damaged"}
    assert _file_return(api_client, manager_user, payload).status_code == 400


def test_valid_return_is_still_accepted(api_client, manager_user, product, completed_order):
    payload = {"sales_order": completed_order["id"], "product": str(product.id), "quantity": 2, "reason": "damaged"}
    res = _file_return(api_client, manager_user, payload)
    assert res.status_code == 201
    assert res.json()["quantity"] == 2


def test_return_above_the_sold_quantity_is_still_rejected(api_client, manager_user, product, completed_order):
    payload = {"sales_order": completed_order["id"], "product": str(product.id), "quantity": 5, "reason": "damaged"}
    assert _file_return(api_client, manager_user, payload).status_code == 400


def test_completing_an_unknown_sales_order_is_404(api_client, employee_user):
    res = api_client.post(f"/sales-orders/{uuid.uuid4()}/complete/", **auth_headers(employee_user))
    assert res.status_code == 404


def test_receiving_an_unknown_purchase_order_is_404(api_client, manager_user):
    res = api_client.post(f"/purchase-orders/{uuid.uuid4()}/receive/", **auth_headers(manager_user))
    assert res.status_code == 404


def test_approving_an_unknown_return_is_404(api_client, manager_user):
    res = api_client.patch(f"/returns/{uuid.uuid4()}/approve/", **auth_headers(manager_user))
    assert res.status_code == 404
