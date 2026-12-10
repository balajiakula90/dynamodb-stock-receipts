"""Record stock deliveries atomically using a boto3 DynamoDB Table."""

from datetime import datetime, timezone


class ReceiptConflict(ValueError):
    """The receipt ID was already used for a different delivery."""

    status_code = 409


def record_receipt(table, *, request_id, worker_id, birds_received, received_weight_grams):
    """Save a new delivery or return the original receipt for an exact retry.

    The caller supplies the same request_id on retries and obtains worker_id
    from the signed-in worker. Weights are whole grams.
    """
    for name, value in (("request_id", request_id), ("worker_id", worker_id)):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be a non-empty string")
    for name, value in (
        ("birds_received", birds_received),
        ("received_weight_grams", received_weight_grams),
    ):
        if type(value) is not int or value <= 0:
            raise ValueError(f"{name} must be a positive whole number")

    key = {"PK": "STOCK#SHOP", "SK": f"RECEIPT#{request_id}"}
    details = {
        "workerId": worker_id,
        "birdsReceived": birds_received,
        "receivedWeightGrams": received_weight_grams,
    }
    receipt = {
        **key,
        **details,
        "receiptId": request_id,
        "recordedAt": datetime.now(timezone.utc).isoformat(),
    }

    # The resource's client serializes the Python values for DynamoDB.
    client = table.meta.client
    try:
        client.transact_write_items(TransactItems=[
            {"Put": {
                "TableName": table.name,
                "Item": receipt,
                "ConditionExpression": "attribute_not_exists(#pk)",
                "ExpressionAttributeNames": {"#pk": "PK"},
            }},
            {"Update": {
                "TableName": table.name,
                "Key": {"PK": "STOCK#SHOP", "SK": "BALANCE"},
                "UpdateExpression": "ADD #birds :birds, #grams :grams",
                "ExpressionAttributeNames": {
                    "#birds": "liveBirdCount",
                    "#grams": "stockWeightGrams",
                },
                "ExpressionAttributeValues": {
                    ":birds": birds_received,
                    ":grams": received_weight_grams,
                },
            }},
        ])
    except client.exceptions.TransactionCanceledException:
        saved = table.get_item(Key=key, ConsistentRead=True).get("Item")
        if saved is None:
            # No committed receipt proves success. Preserve the database error.
            raise
        if any(saved.get(name) != value for name, value in details.items()):
            raise ReceiptConflict("Receipt ID already used with different details") from None
        return saved

    return receipt
