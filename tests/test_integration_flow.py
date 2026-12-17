"""Integration test: full publish -> search -> reserve -> trade flow.

The scenario crosses six service modules without any mocks:
AuthService, UserService, ProductService, SearchService,
ReservationService and NotificationService.
"""

from __future__ import annotations

from campus_trade.domain.enums import (
    NotificationType,
    ProductStatus,
    ReservationStatus,
    UserRole,
)
from campus_trade.domain.errors import PermissionDeniedError
from campus_trade.domain.models import ProductInput, SearchFilter
from campus_trade.services.context import AppContext


def _login(ctx: AppContext, phone: str) -> object:
    ticket = ctx.auth.request_code(phone)
    assert ticket.debug_code is not None
    return ctx.auth.login(phone, ticket.debug_code)


def test_full_trade_flow_across_six_modules(ctx: AppContext, admin) -> None:
    """Register, certify, publish, approve, search, reserve, confirm and rate."""
    seller = _login(ctx, "13710000001")
    buyer = _login(ctx, "13710000002")
    assert seller.role is UserRole.BUYER

    seller = ctx.users.certify(seller, "NJU-XL-2024")
    assert seller.role is UserRole.SELLER
    assert seller.is_certified

    payload = ProductInput(
        title="高等数学教材",
        price=25,
        description="同济第七版，几乎全新，无笔记。",
        category="书籍",
        condition="几乎全新",
        campus="南京大学仙林校区",
        trade_location="杜厦图书馆门口",
        images=("placeholder://math-book",),
    )
    created = ctx.products.create_product(seller, payload, submit=True)
    assert created.status is ProductStatus.PENDING

    approved = ctx.products.admin_approve(admin, created.product_id)
    assert approved.status is ProductStatus.PUBLISHED

    result = ctx.search.search(buyer, SearchFilter(keyword="高等数学"))
    assert result.total == 1
    assert result.items[0].product_id == created.product_id

    reservation = ctx.reservations.reserve(buyer, created.product_id, "周末取书")
    assert reservation.status is ReservationStatus.PENDING
    seller_notes = ctx.notifications.list_notifications(seller)
    assert any(n.kind is NotificationType.RESERVATION_CREATED for n in seller_notes)

    confirmed = ctx.reservations.confirm(seller, reservation.reservation_id)
    assert confirmed.status is ReservationStatus.CONFIRMED

    first = ctx.reservations.confirm_trade(buyer, created.product_id)
    assert first.completed is False
    second = ctx.reservations.confirm_trade(seller, created.product_id)
    assert second.completed is True

    buyer_notes = ctx.notifications.list_notifications(buyer)
    assert any(n.kind is NotificationType.TRADE_COMPLETED for n in buyer_notes)

    final = ctx.search.search(buyer, SearchFilter(keyword="高等数学"))
    assert final.total == 0


def test_integration_permission_and_visibility_guards(
    ctx: AppContext, admin, seller, buyer
) -> None:
    """Uncertified sellers, unapproved listings and self-reservations are blocked."""
    payload = ProductInput(
        title="高数习题解答",
        price=18,
        description="习题册，有少量铅笔痕迹。",
        category="书籍",
        condition="轻微使用痕迹",
        campus="南京大学仙林校区",
        trade_location="图书馆门口",
        images=("placeholder://exercise-book",),
    )
    uncertified = _login(ctx, "13710000003")
    try:
        ctx.products.create_product(uncertified, payload, submit=True)
        raise AssertionError("uncertified user must not publish a product")
    except PermissionDeniedError:
        pass

    pending = ctx.products.create_product(seller, payload, submit=True)
    hidden = ctx.search.search(buyer, SearchFilter(keyword="高数习题"))
    assert hidden.total == 0

    ctx.products.admin_approve(admin, pending.product_id)
    visible = ctx.search.search(buyer, SearchFilter(keyword="高数习题"))
    assert visible.total == 1

    try:
        ctx.reservations.reserve(seller, pending.product_id)
        raise AssertionError("seller must not reserve their own product")
    except PermissionDeniedError:
        pass
