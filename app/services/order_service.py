import logging
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Set

from sqlalchemy.orm import Session, selectinload

from app.models.order import Order, OrderStatus
from app.models.order_item import OrderItem
from app.schemas.order import OrderCreate

logger = logging.getLogger(__name__)


class OrderNotFoundError(Exception):
    pass


class InvalidTransitionError(Exception):
    pass


class OrderService:
    _allowed_transitions: Dict[OrderStatus, Set[OrderStatus]] = {
        OrderStatus.PENDING: {OrderStatus.PROCESSING, OrderStatus.CANCELLED},
        OrderStatus.PROCESSING: {OrderStatus.SHIPPED},
        OrderStatus.SHIPPED: {OrderStatus.DELIVERED},
        OrderStatus.DELIVERED: set(),
        OrderStatus.CANCELLED: set(),
    }

    @staticmethod
    def _calculate_total(items: List[OrderItem]) -> float:
        return float(sum(item.quantity * item.price for item in items))

    def create_order(self, db: Session, payload: OrderCreate) -> Order:
        items = [
            OrderItem(
                product_name=item.product_name,
                quantity=item.quantity,
                price=item.price,
            )
            for item in payload.items
        ]
        order = Order(customer_email=str(payload.customer_email), items=items)
        order.total_amount = self._calculate_total(items)

        db.add(order)
        db.commit()
        db.refresh(order)

        logger.info("Created order id=%s status=%s", order.id, order.status.value)
        return self.get_order(db, order.id)

    def get_order(self, db: Session, order_id: int) -> Order:
        order = (
            db.query(Order)
            .options(selectinload(Order.items))
            .filter(Order.id == order_id)
            .first()
        )
        if not order:
            raise OrderNotFoundError(f"Order {order_id} not found")
        return order

    def list_orders(self, db: Session, status: OrderStatus | None = None) -> List[Order]:
        query = db.query(Order).options(selectinload(Order.items))
        if status is not None:
            query = query.filter(Order.status == status)
        return query.order_by(Order.created_at.desc()).all()

    def update_status(self, db: Session, order_id: int, target_status: OrderStatus) -> Order:
        order = self.get_order(db, order_id)
        current_status = order.status

        if current_status == target_status:
            return order

        allowed_next = self._allowed_transitions.get(current_status, set())
        if target_status not in allowed_next:
            raise InvalidTransitionError(
                f"Invalid status transition from {current_status.value} to {target_status.value}"
            )

        order.status = target_status
        db.commit()
        db.refresh(order)
        logger.info(
            "Updated order id=%s from=%s to=%s",
            order.id,
            current_status.value,
            target_status.value,
        )
        return self.get_order(db, order_id)

    def cancel_order(self, db: Session, order_id: int) -> Order:
        return self.update_status(db, order_id, OrderStatus.CANCELLED)

    def promote_stale_pending_orders(self, db: Session) -> int:
        threshold = datetime.now(timezone.utc) - timedelta(minutes=5)
        stale_pending_orders = (
            db.query(Order)
            .filter(Order.status == OrderStatus.PENDING, Order.created_at <= threshold)
            .all()
        )

        if not stale_pending_orders:
            return 0

        for order in stale_pending_orders:
            order.status = OrderStatus.PROCESSING

        db.commit()
        logger.info("Scheduler promoted %s stale pending order(s)", len(stale_pending_orders))
        return len(stale_pending_orders)
