from typing import List

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.notification import Notification


async def create_notification(
    db: AsyncSession, user_id: str, title: str, message: str
) -> Notification:
    notif = Notification(user_id=user_id, title=title, message=message)
    db.add(notif)
    await db.commit()
    await db.refresh(notif)
    return notif


async def list_unread(db: AsyncSession, user_id: str) -> List[Notification]:
    result = await db.execute(
        select(Notification)
        .where(Notification.user_id == user_id, Notification.is_read == False)
        .order_by(Notification.created_at.desc())
    )
    return result.scalars().all()


async def mark_read(db: AsyncSession, notification_id: str) -> Notification:
    result = await db.execute(
        select(Notification).where(Notification.id == notification_id)
    )
    notif = result.scalar_one_or_none()
    if notif:
        notif.is_read = True
        await db.commit()
        await db.refresh(notif)
    return notif


async def mark_all_read(db: AsyncSession, user_id: str) -> None:
    await db.execute(
        update(Notification)
        .where(Notification.user_id == user_id, Notification.is_read == False)
        .values(is_read=True)
    )
    await db.commit()
