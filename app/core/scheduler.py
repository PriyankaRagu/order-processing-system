import logging

from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.services.order_service import OrderService

logger = logging.getLogger(__name__)


class OrderScheduler:
    def __init__(self) -> None:
        self.scheduler = BackgroundScheduler()
        self.service = OrderService()

    def _promote_stale_pending(self) -> None:
        db: Session = SessionLocal()
        try:
            count = self.service.promote_stale_pending_orders(db)
            logger.info("Scheduler run complete. Promoted=%s", count)
        except Exception:
            logger.exception("Scheduler failed while promoting stale orders")
        finally:
            db.close()

    def start(self) -> None:
        if self.scheduler.running:
            return
        self.scheduler.add_job(
            self._promote_stale_pending,
            trigger="interval",
            minutes=5,
            id="promote_stale_pending_orders",
            replace_existing=True,
        )
        self.scheduler.start()
        logger.info("Order scheduler started")

    def shutdown(self) -> None:
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("Order scheduler stopped")
