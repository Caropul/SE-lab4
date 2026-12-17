"""Atheris fuzzing harness for campus_trade.domain.validators.validate_price.

Invariant: whenever validate_price accepts an input (does not raise
ValidationError), the returned price must be finite, strictly positive and
not greater than MAX_PRICE.
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import atheris

with atheris.instrument_imports():
    from campus_trade.domain.errors import ValidationError
    from campus_trade.domain.validators import validate_price

MAX_PRICE = 999_999.0


def TestOneInput(data: bytes) -> None:
    fdp = atheris.FuzzedDataProvider(data)
    text = fdp.ConsumeUnicodeNoSurrogates(24)
    try:
        value = validate_price(text)
    except ValidationError:
        return
    if not math.isfinite(value) or value <= 0 or value > MAX_PRICE:
        raise AssertionError(
            f"validate_price accepted invalid input {text!r} -> {value!r}"
        )


def main() -> None:
    atheris.Setup(sys.argv, TestOneInput)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
