"""Shared schema helpers."""

from decimal import Decimal
from typing import Annotated

from pydantic import PlainSerializer

# Money is stored as NUMERIC(12,2) and handled as Decimal in Python, but is
# serialized to JSON as a number so clients can treat it as numeric.
Money = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]
