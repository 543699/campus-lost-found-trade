from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session

from app.core.exceptions import BizError, NotFoundError
from app.models.item import FoundItem
from app.models.trade import Order, OrderStatus, Product, ProductStatus
from app.services.audit_service import write_audit


def conflict(message: str) -> BizError:
    return BizError(8001, message, http_status=409)


def lock_found(db: Session, found_id: int) -> FoundItem:
    if db.get_bind().dialect.name == "sqlite":
        db.execute(
            update(FoundItem).where(FoundItem.id == found_id).values(id=FoundItem.id),
            execution_options={"synchronize_session": False},
        )
    found = db.scalar(
        select(FoundItem).where(FoundItem.id == found_id).with_for_update().execution_options(populate_existing=True)
    )
    if found is None:
        raise NotFoundError("拾物不存在")
    return found


def source_product(db: Session, found_id: int, *, lock: bool = False) -> Product | None:
    query = select(Product).where(Product.source_found_id == found_id)
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    return db.scalar(query)


def claim_lane_open(db: Session, found_id: int, *, lock: bool = False) -> bool:
    product = source_product(db, found_id, lock=lock)
    return _allows_claim(product)


def _allows_claim(product: Product | None) -> bool:
    return product is None or product.status == ProductStatus.DRAFT or (
        product.status == ProductStatus.REMOVED and product.listed_at is None
    )


def ensure_claim_lane(db: Session, found_id: int) -> FoundItem:
    found = lock_found(db, found_id)
    product = source_product(db, found_id, lock=True)
    if not _allows_claim(product):
        raise conflict("该拾物已进入交易处置，请通过归属异议联系管理员")
    return found


def ensure_contact_allowed(db: Session, found_id: int, buyer_id: int) -> FoundItem:
    """交易处置期间只允许有效订单买家与拾得者联系，不授予认领权限。"""
    found = lock_found(db, found_id)
    product = source_product(db, found_id, lock=True)
    if _allows_claim(product):
        return found
    required = {
        ProductStatus.RESERVED: OrderStatus.PENDING,
        ProductStatus.SOLD: OrderStatus.COMPLETED,
    }.get(product.status)
    if required is not None and buyer_id != found.finder_id:
        order_id = db.scalar(select(Order.id).where(
            Order.product_id == product.id, Order.buyer_id == buyer_id, Order.status == required,
        ).with_for_update())
        if order_id is not None:
            return found
    raise conflict("当前交易状态不允许联系拾得者")


def retire_draft(db: Session, found_id: int, reason: str) -> None:
    product = source_product(db, found_id, lock=True)
    if product is not None and product.status == ProductStatus.DRAFT:
        product.status = ProductStatus.REMOVED
        product.review_note = reason
        write_audit(db, action="trade_draft_retired", target_type="product", target_id=product.id, detail=reason)


def excluded_found_ids():
    return select(Product.source_found_id).where(
        Product.status != ProductStatus.DRAFT,
        or_(Product.status != ProductStatus.REMOVED, Product.listed_at.is_not(None)),
    )
