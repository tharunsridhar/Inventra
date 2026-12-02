"""A sales order may not list the same product twice, otherwise two lines of 6
against a stock of 10 would each pass the per-line check."""

import pytest

from tests.conftest import auth_headers

pytestmark = pytest.mark.django_db


def test_sales_order_with_duplicate_product_lines_is_rejected(api_client, employee_user, product):
    line = {"product_id": str(product.id), "quantity": 6}
    res = api_client.post("/sales-orders/", {"items": [line, dict(line)]}, format="json", **auth_headers(employee_user))
    assert res.status_code == 400
