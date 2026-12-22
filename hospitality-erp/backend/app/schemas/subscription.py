"""Subscription and SaaS invoice schemas."""
import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import Field

from app.schemas.base import ApiModel


class SubscriptionCreate(ApiModel):
    plan_id: uuid.UUID
    billing_interval: str = "monthly"
    base_amount: Decimal = Field(ge=0)
    currency_code: str = Field(min_length=3, max_length=3)
    start_date: date


class SubscriptionChangeCreate(ApiModel):
    change_type: str
    to_value: dict
    effective_at: datetime | None = None


class InvoiceIssue(ApiModel):
    subscription_id: uuid.UUID
    tax_rate: Decimal = Field(default=Decimal("0"), ge=0)
    tax_rule_id: uuid.UUID | None = None


class BillingPeriodCreate(ApiModel):
    year: int
    month: int


class UsageRateCreate(ApiModel):
    metric_id: uuid.UUID
    unit_price_amount: Decimal = Field(ge=0)
    effective_from: date
    property_id: uuid.UUID | None = None
    effective_to: date | None = None
