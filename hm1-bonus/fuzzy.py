"""ДЗ 1B. Точный расчёт для двух сценариев вентиляции из решения."""
from fractions import Fraction as F

# Обе координаты заданы в десятых долях.
POINTS = [(0, 0), (1, 4), (3, 8), (5, 2), (7, 9), (9, 7), (10, 10)]


def weights(x):
    u = 10 * x
    for (a, b), (c, d) in zip(POINTS, POINTS[1:]):
        if a <= u <= c:
            smoke = (b + F(d - b, c - a) * (u - a)) / 10
            return max(0, 1 - 2*x), smoke, max(0, 2*x - 1)
    raise ValueError("x outside [0, 1]")


def output(y, strength):
    t = y / 50
    terms = (max(0, 1-t), 1-abs(1-t), max(0, t-1))
    return max(min(w, h) for w, h in zip(strength, terms))


def scenario(x):
    # Для этих двух входов все изломы находятся на целых процентах.
    if x not in (F(1, 10), F(9, 10)):
        raise ValueError("Use Fraction(1,10) or Fraction(9,10)")
    strength = weights(x)
    points = [(F(y), output(F(y), strength)) for y in range(101)]
    peaks = [y for y, h in points if h == max(strength)]
    area = moment = F(0)
    for (a, u), (b, v) in zip(points, points[1:]):
        area += (b-a) * (u+v) / 2
        moment += (b-a) * ((2*a+b)*u + (a+2*b)*v) / 6
    return area, moment, moment / area, (min(peaks) + max(peaks)) / 2


if __name__ == "__main__":
    for level in (F(1, 10), F(9, 10)):
        a, m, center, peak = scenario(level)
        print(f"x={float(level)}  area={a}  moment={m}  center={float(center):.2f}%  peak={peak}%")
