from datetime import datetime

from pydantic import BaseModel, Field


class PointAwardRequest(BaseModel):
    member_id: int
    points: int = Field(..., description="正数奖励，负数扣减")
    reason: str = ""
    category: str = Field("", description="记分分类，例如 项目交付 / 代码评审 / 技术分享")


class PointTransactionOut(BaseModel):
    id: int
    member_id: int
    delta: int
    balance_after: int
    reason: str
    category: str = ""
    granted_by: str
    created_at: datetime | None = None

    class Config:
        from_attributes = True


class LeaderboardEntry(BaseModel):
    rank: int
    member_id: int
    name: str
    grade: str
    group: str
    role: str = ""
    points_total: int = 0
    records_count: int = 0
    last_awarded_at: datetime | None = None
    last_reason: str = ""
