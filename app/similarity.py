from math import fsum, hypot


def cosine_similarity(
    first: list[float],
    second: list[float],
) -> float:
    if not first or len(first) != len(second):
        raise ValueError("Vectors must be non-empty and have equal dimensions.")

    first_norm = hypot(*first)
    second_norm = hypot(*second)

    if first_norm == 0 or second_norm == 0:
        raise ValueError("Vectors must have non-zero norms.")

    dot_product = fsum(a * b for a, b in zip(first, second))
    return dot_product / (first_norm * second_norm)