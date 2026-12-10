# DynamoDB Stock Receipts

How can a worker safely retry a stock delivery when the network drops
after the database has already saved it?

This project demonstrates one approach using Python, AWS Lambda, and
DynamoDB. Each delivery has a receipt ID. Retrying the same delivery
with the same ID should never add the stock twice.

## Example

A worker receives 8 birds weighing 16.80 kg in total.

| What the worker submits | Expected result |
| --- | --- |
| A new receipt ID for 8 birds and 16.80 kg | Save the receipt and add 8 birds and 16,800 grams to stock. |
| The same receipt ID and details after a timeout | Return the saved receipt. Stock stays unchanged. |
| The same receipt ID with the weight changed to 17.00 kg | Return HTTP 409 Conflict. The original receipt and stock stay unchanged. |

## Run the tests

From the repository root, with a Python 3.12 environment active, run:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -v tests/
```

The tests use Moto to simulate DynamoDB. No AWS account or credentials are needed.

## What the tests verify

- Submitting the same receipt twice records the delivery once.
- Reusing the receipt ID with a different weight raises `ReceiptConflict`
  and leaves the original receipt and stock balance unchanged.

Expected result: `2 passed`. GitHub Actions also runs these tests on every
push to `main` and on pull requests.
