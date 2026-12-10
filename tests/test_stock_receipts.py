import pytest

from stock_receipts import ReceiptConflict, record_receipt


def test_retrying_the_same_receipt_does_not_add_stock_twice(stock_table):
    # A Worker receives 8 birds weighing 16.80 kg in total.
    delivery = {
        "request_id": "11111111-1111-4111-8111-111111111111",
        "worker_id": "demo-worker",
        "birds_received": 8,
        "received_weight_grams": 16800,
    }
    balance_key = {"PK": "STOCK#SHOP", "SK": "BALANCE"}

    # The first submission should record the delivery.
    record_receipt(stock_table, **delivery)
    first = stock_table.get_item(Key=balance_key, ConsistentRead=True)["Item"]
    assert first["liveBirdCount"] == 8
    assert first["stockWeightGrams"] == 16800

    # The Worker missed the confirmation and retries the same receipt.
    record_receipt(stock_table, **delivery)
    after_retry = stock_table.get_item(Key=balance_key, ConsistentRead=True)["Item"]
    assert after_retry["liveBirdCount"] == 8
    assert after_retry["stockWeightGrams"] == 16800

def test_same_receipt_id_with_a_different_weight_is_rejected(stock_table):
    delivery = {
        "request_id": "22222222-2222-4222-8222-222222222222",
        "worker_id": "demo-worker",
        "birds_received": 8,
        "received_weight_grams": 16800,
    }
    original = record_receipt(stock_table, **delivery)

    changed_delivery = delivery.copy()
    changed_delivery["received_weight_grams"] = 17000

    with pytest.raises(ReceiptConflict) as error:
        record_receipt(stock_table, **changed_delivery)

    assert error.value.status_code == 409

    saved = stock_table.get_item(
        Key={"PK": original["PK"], "SK": original["SK"]},
        ConsistentRead=True,
    )["Item"]
    assert saved == original

    balance = stock_table.get_item(
        Key={"PK": "STOCK#SHOP", "SK": "BALANCE"},
        ConsistentRead=True,
    )["Item"]
    assert balance["liveBirdCount"] == 8
    assert balance["stockWeightGrams"] == 16800
