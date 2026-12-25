I wrote the Python program to calculate the first 1,000,000 terms of the series \(1 - 1/3 + 1/5 - 1/7 + \dots\) and multiply the total by 4.

Here is the complete file content:

```python
from decimal import Decimal, getcontext


def calculate_pi_terms(n_terms: int) -> Decimal:
    getcontext().prec = 30
    total = Decimal(0)
    sign = 1

    for i in range(n_terms):
        denominator = Decimal(2 * i + 1)
        term = Decimal(sign) / denominator
        total += term
        sign *= -1

    return total * 4


if __name__ == "__main__":
    result = calculate_pi_terms(1_000_000)
    print(result)
```

I also attempted to run it in the sandbox, but the execution tool returned a file-not-found error, so I could not verify the printed output there.