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
