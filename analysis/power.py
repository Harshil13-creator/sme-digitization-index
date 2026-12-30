# Before collecting anything: what can a sample this size actually detect?
# "40-80 businesses" means nothing on its own -- this is what that number buys.
#
# usage: python -m analysis.power

import math

from scipy import stats


def minimum_detectable_r(n: int, alpha: float = 0.05, power: float = 0.80) -> float:
    """The smallest true Pearson correlation a sample of size n could reliably
    detect, two-tailed, at the given alpha and power. Uses the standard
    Fisher z-transform approximation (Cohen, 1988) -- the same formula any
    stats package's power.r.test would give."""
    if n <= 3:
        raise ValueError("n must be greater than 3")
    z_alpha = stats.norm.ppf(1 - alpha / 2)
    z_power = stats.norm.ppf(power)
    z_r = (z_alpha + z_power) / math.sqrt(n - 3)
    return math.tanh(z_r)


def main():
    print("Minimum detectable Pearson r, two-tailed, alpha=0.05, power=0.80:\n")
    for n in (40, 60, 80, 120, 200):
        r = minimum_detectable_r(n)
        print(f"  n={n:>4}: r >= {r:.2f}")
    print(
        "\nAt n=40-80 (the planned range), this design can only reliably catch a "
        "moderate-to-large effect (r roughly 0.30-0.44). A small real effect (r "
        "around 0.1-0.2) -- which is plausible for something as noisy as "
        "self-reported revenue trend -- would likely come back as 'not "
        "significant' even if it's real. A null result from this sample size is "
        "evidence of 'no large effect,' not evidence of 'no effect.' Report it that way."
    )


if __name__ == "__main__":
    main()
