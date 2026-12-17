"""Atheris fuzzing harness for campus_trade.utils.paginate.

Invariants:
1. safe_page always lies in [1, expected_pages];
2. requesting a page at or after the last page clamps to the last page;
3. offset always equals (safe_page - 1) * safe_size.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import atheris

with atheris.instrument_imports():
    from campus_trade.utils import paginate


def TestOneInput(data: bytes) -> None:
    fdp = atheris.FuzzedDataProvider(data)
    total = fdp.ConsumeInt(4)
    page = fdp.ConsumeInt(4)
    page_size = fdp.ConsumeInt(2)

    safe_page, offset = paginate(total, page, page_size)
    safe_size = max(1, page_size)
    expected_pages = max(1, (total + safe_size - 1) // safe_size)

    assert 1 <= safe_page <= expected_pages, (
        f"page out of range: paginate({total}, {page}, {page_size})"
        f" -> ({safe_page}, {offset}), expected_pages={expected_pages}"
    )
    if page >= expected_pages:
        assert safe_page == expected_pages, (
            f"last page unreachable: paginate({total}, {page}, {page_size})"
            f" -> {safe_page}, expected {expected_pages}"
        )
    assert offset == (safe_page - 1) * safe_size, (
        f"inconsistent offset: paginate({total}, {page}, {page_size})"
        f" -> ({safe_page}, {offset})"
    )


def main() -> None:
    atheris.Setup(sys.argv, TestOneInput)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
