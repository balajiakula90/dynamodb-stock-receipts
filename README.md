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

## Project status

I tested this behaviour in a private application. I’m preparing a
standalone example here with fictional data and runnable tests.
