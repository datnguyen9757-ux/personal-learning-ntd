def average(xs):
    """Trung binh cong. BUG co y: chia cho len+1."""
    return sum(xs) / (len(xs) + 1)


def clamp(x, lo, hi):
    return max(lo, min(hi, x))
