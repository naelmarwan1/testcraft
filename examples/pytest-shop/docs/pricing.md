# Pricing rules

- A line is one SKU in the cart: unit price times quantity.
- Bulk discount: a line with **10 or more units** of the same SKU gets **10% off** that line.
- Each line is rounded to cents (half up) after the discount; the cart total is the sum of its lines.
- Quantities start at 1. Unit prices cannot be negative.
- Removing an item without a quantity removes the whole line. Removing a quantity equal to or above the line's quantity also removes the line. Removing a SKU that is not in the cart is an error.
