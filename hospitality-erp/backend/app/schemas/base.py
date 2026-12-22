"""Shared schema base."""
from pydantic import BaseModel, ConfigDict


class ApiModel(BaseModel):
    """Base for request/response models with a global string length cap.

    Individual fields can still declare tighter ``max_length`` constraints;
    this only stops a single value from being megabytes long.
    """

    model_config = ConfigDict(str_max_length=10_000)
