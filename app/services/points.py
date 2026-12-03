
from sqlalchemy.orm import Session

from ..models.member import Member
from ..models.point_transaction import PointTransaction


def award_points(
    db: Session,
    member_id: int,
    delta: int,
    reason: str,
    granted_by: str,
    category: str = "",
) -> PointTransaction:
    if delta == 0:
        raise ValueError("积分变动不能为 0")

    member = db.get(Member, member_id)
    if not member:
        raise ValueError("成员不存在")

    next_balance = (member.points_total or 0) + delta
    if next_balance < 0:
        raise ValueError("积分不足，无法扣减")

    member.points_total = next_balance
    tx = PointTransaction(
        member_id=member_id,
        delta=delta,
        balance_after=next_balance,
        reason=(reason or "").strip()[:256],
        category=(category or "").strip()[:32],
        granted_by=granted_by,
    )
    db.add(tx)
    db.flush()
    return tx


def void_points(db: Session, tx_id: int) -> PointTransaction:
    """撤销一条记分：删除后按时间顺序重算该成员的余额，保证 points_total 与流水一致。"""
    tx = db.get(PointTransaction, tx_id)
    if not tx:
        raise ValueError("记分记录不存在")

    member = db.get(Member, tx.member_id)
    if not member:
        raise ValueError("成员不存在")

    member_id = tx.member_id
    db.delete(tx)
    db.flush()

    remaining = (
        db.query(PointTransaction)
        .filter(PointTransaction.member_id == member_id)
        .order_by(PointTransaction.created_at.asc(), PointTransaction.id.asc())
        .all()
    )
    running = 0
    for item in remaining:
        running += int(item.delta or 0)
        item.balance_after = running
    member.points_total = running
    db.flush()
    return tx
