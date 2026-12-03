
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..models.member import Member
from ..models.point_transaction import PointTransaction
from ..schemas.point import LeaderboardEntry


def build_leaderboard(db: Session, status: str = "current") -> list[LeaderboardEntry]:
    members = (
        db.query(Member)
        .filter(Member.status == status)
        .order_by(
            func.coalesce(Member.points_total, 0).desc(),
            Member.sort_order,
            Member.name,
            Member.id,
        )
        .all()
    )

    aggregates: dict[int, tuple[int, object, str]] = {}
    member_ids = [member.id for member in members]
    if member_ids:
        rows = (
            db.query(
                PointTransaction.member_id,
                func.count(PointTransaction.id),
                func.max(PointTransaction.created_at),
            )
            .filter(PointTransaction.member_id.in_(member_ids))
            .group_by(PointTransaction.member_id)
            .all()
        )
        aggregates = {row[0]: (int(row[1] or 0), row[2], "") for row in rows}
        # 每个成员最近一条记分的原因：按时间倒序取第一次出现
        latest = (
            db.query(PointTransaction.member_id, PointTransaction.reason)
            .filter(PointTransaction.member_id.in_(member_ids))
            .order_by(PointTransaction.created_at.desc(), PointTransaction.id.desc())
            .all()
        )
        latest_reason: dict[int, str] = {}
        for member_id, reason in latest:
            latest_reason.setdefault(member_id, reason or "")
        for member_id, reason in latest_reason.items():
            count, created, _ = aggregates.get(member_id, (0, None, ""))
            aggregates[member_id] = (count, created, reason)

    entries: list[LeaderboardEntry] = []
    rank = 0
    prev_points: int | None = None
    all_zero = not members or all(int(m.points_total or 0) == 0 for m in members)

    for index, member in enumerate(members):
        points = int(member.points_total or 0)
        # 0 分不参与并列：按顺序编号，避免十几个「第 4 名」
        if all_zero or points == 0:
            rank = index + 1
        elif prev_points is None or points < prev_points:
            rank = index + 1
            prev_points = points
        records_count, last_awarded_at, last_reason = aggregates.get(member.id, (0, None, ""))
        entries.append(
            LeaderboardEntry(
                rank=rank,
                member_id=member.id,
                name=member.name,
                grade=member.grade or "",
                group=member.group or "",
                role=member.role or "",
                points_total=points,
                records_count=records_count,
                last_awarded_at=last_awarded_at,
                last_reason=last_reason,
            )
        )
    return entries
