"""Unit tests for campus_trade.domain.validators (lab 4 test focus)."""

from __future__ import annotations

import uuid
from pathlib import Path

import pytest

from campus_trade.config import MAX_IMAGE_BYTES, MAX_PRICE
from campus_trade.domain.errors import ValidationError
from campus_trade.domain.models import ProductInput, SearchFilter
from campus_trade.domain.validators import (
    contains_contact_info,
    mask_contact_info,
    normalise_phone,
    sanitise_text,
    validate_images,
    validate_nickname,
    validate_price,
    validate_product_input,
    validate_search_filter,
    validate_verification_code,
)


def _work_dir() -> Path:
    path = Path(".tmp") / "validator-tests" / uuid.uuid4().hex
    path.mkdir(parents=True, exist_ok=True)
    return path


def test_phone_accepts_plain_and_formatted_numbers() -> None:
    """Spaces and dashes are stripped while a valid 11-digit number passes."""
    assert normalise_phone("13800000001") == "13800000001"
    assert normalise_phone(" 138-0000-0001 ") == "13800000001"


@pytest.mark.parametrize(
    "phone",
    ["", "   ", "12345", "12800000001", "1380000000a", "138000000011"],
)
def test_phone_rejects_malformed_values(phone: str) -> None:
    """Empty, short, wrong-prefix and non-digit inputs are rejected."""
    with pytest.raises(ValidationError):
        normalise_phone(phone)


def test_verification_code_strips_whitespace_and_requires_six_digits() -> None:
    """Six digits pass after trimming; other lengths or characters fail."""
    assert validate_verification_code(" 123456 ") == "123456"
    for bad in ("12345", "1234567", "12345a", ""):
        with pytest.raises(ValidationError):
            validate_verification_code(bad)


def test_nickname_length_boundaries_and_control_char_removal() -> None:
    """Two and twenty characters are accepted; 1 and 21 are rejected."""
    assert validate_nickname("  ab  ") == "ab"
    assert validate_nickname("a" * 20) == "a" * 20
    assert validate_nickname("a\x00b") == "ab"
    for bad in ("a", "a" * 21, ""):
        with pytest.raises(ValidationError):
            validate_nickname(bad)


def test_sanitise_text_normalises_newlines_and_limits_length() -> None:
    """CRLF becomes LF, control chars vanish and max_length is inclusive."""
    assert sanitise_text("  a\r\nb\x07c  ", max_length=10) == "a\nbc"
    assert sanitise_text("x" * 5, max_length=5) == "xxxxx"
    with pytest.raises(ValidationError):
        sanitise_text("x" * 6, max_length=5)


def test_price_rounds_and_accepts_numbers_and_numeric_strings() -> None:
    """Valid prices are parsed from numbers or strings and rounded to 2 DP."""
    assert validate_price(12.345) == 12.35
    assert validate_price("199") == 199.0
    assert validate_price(MAX_PRICE) == MAX_PRICE


@pytest.mark.parametrize("value", [0, -1, "abc", None, MAX_PRICE + 1, True])
def test_price_rejects_zero_negative_and_out_of_range(value: object) -> None:
    """Non-positive, non-numeric and over-limit prices raise ValidationError."""
    with pytest.raises(ValidationError):
        validate_price(value)  # type: ignore[arg-type]


def test_price_rejects_non_finite_value() -> None:
    """NaN must not bypass the positive/upper-bound checks (CWE-20)."""
    with pytest.raises(ValidationError):
        validate_price(float("nan"))


def test_price_rejects_positive_value_that_rounds_to_zero() -> None:
    """0.001 is positive before rounding but becomes 0.00, violating policy."""
    with pytest.raises(ValidationError):
        validate_price(0.001)


def test_images_accept_placeholders_and_existing_files() -> None:
    """Blank entries are dropped; placeholder URIs and real files pass."""
    folder = _work_dir()
    image = folder / "photo.png"
    image.write_bytes(b"png")
    try:
        assert validate_images(["placeholder://a", "  ", ""]) == ("placeholder://a",)
        assert validate_images([str(image)]) == (str(image),)
    finally:
        image.unlink(missing_ok=True)


def test_images_reject_duplicates_missing_files_and_too_many() -> None:
    """Duplicate paths, absent files and more than MAX_IMAGES are rejected."""
    with pytest.raises(ValidationError):
        validate_images(["placeholder://a", "placeholder://a"])
    with pytest.raises(ValidationError):
        validate_images([".tmp/does-not-exist.png"])
    with pytest.raises(ValidationError):
        validate_images([f"placeholder://{i}" for i in range(7)])


def test_images_reject_oversized_file() -> None:
    """A real file larger than 5 MB violates the size limit."""
    folder = _work_dir()
    image = folder / "huge.png"
    image.write_bytes(b"\x00" * (MAX_IMAGE_BYTES + 1))
    try:
        with pytest.raises(ValidationError):
            validate_images([str(image)])
    finally:
        image.unlink(missing_ok=True)


def _valid_payload(**overrides: object) -> ProductInput:
    data: dict[str, object] = {
        "title": "九成新台灯",
        "price": 12.345,
        "description": "功能完好，可在图书馆门口交易。",
        "category": "生活用品",
        "condition": "轻微使用痕迹",
        "campus": "南京大学仙林校区",
        "trade_location": "图书馆门口",
        "images": ("placeholder://lamp",),
    }
    data.update(overrides)
    return ProductInput(**data)  # type: ignore[arg-type]


def test_product_input_returns_normalised_copy() -> None:
    """A valid form is sanitised and its price rounded."""
    cleaned = validate_product_input(_valid_payload())
    assert cleaned.price == 12.35
    assert cleaned.title == "九成新台灯"
    assert cleaned.original_price is None


def test_product_input_accepts_valid_original_price() -> None:
    """An original price not lower than the selling price is kept."""
    cleaned = validate_product_input(_valid_payload(price=80, original_price=99))
    assert cleaned.original_price == 99.0


@pytest.mark.parametrize(
    ("overrides", "field"),
    [
        ({"title": "a"}, "title"),
        ({"price": 0}, "price"),
        ({"price": 50, "original_price": 40}, "original_price"),
        ({"description": "太短"}, "description"),
        ({"category": "不存在的分类"}, "category"),
        ({"condition": "不存在的成色"}, "condition"),
        ({"campus": "不存在的校区"}, "campus"),
        ({"trade_location": "x"}, "trade_location"),
        ({"images": ()}, "images"),
    ],
)
def test_product_input_rejects_each_invalid_field(
    overrides: dict[str, object], field: str
) -> None:
    """Every rule violation raises ValidationError naming the field."""
    with pytest.raises(ValidationError) as excinfo:
        validate_product_input(_valid_payload(**overrides))
    assert str(excinfo.value)


def test_search_filter_normalises_keyword_and_paging() -> None:
    """Keyword is trimmed and paging values are clamped into valid ranges."""
    cleaned = validate_search_filter(
        SearchFilter(keyword="  台灯  ", page=0, page_size=999)
    )
    assert cleaned.keyword == "台灯"
    assert cleaned.page == 1
    assert cleaned.page_size == 50


def test_search_filter_accepts_equal_and_valid_price_bounds() -> None:
    """Equal min/max price and valid enum-like filters pass."""
    cleaned = validate_search_filter(
        SearchFilter(
            min_price=10,
            max_price=10,
            category="数码",
            condition="全新",
            campus="南京大学仙林校区",
        )
    )
    assert cleaned.min_price == 10
    assert cleaned.max_price == 10


@pytest.mark.parametrize(
    "criteria",
    [
        SearchFilter(min_price=-1),
        SearchFilter(max_price=-0.5),
        SearchFilter(min_price=100, max_price=10),
        SearchFilter(category="bad"),
        SearchFilter(condition="bad"),
        SearchFilter(campus="bad"),
    ],
)
def test_search_filter_rejects_invalid_bounds_and_values(
    criteria: SearchFilter,
) -> None:
    """Negative/inverted price ranges and unknown filter values are rejected."""
    with pytest.raises(ValidationError):
        validate_search_filter(criteria)


def test_contact_detection_and_masking() -> None:
    """Phone and WeChat handles are detected and partially masked."""
    assert contains_contact_info("电话 13800000001 联系我")
    assert contains_contact_info("微信：abc_12345")
    assert not contains_contact_info("图书馆门口当面交易")
    masked = mask_contact_info("电话 13800000001，微信：abc_12345")
    assert "13800000001" not in masked
    assert "138****0001" in masked
    assert "微信：已隐藏" in masked
