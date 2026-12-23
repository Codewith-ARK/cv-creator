"""Server-owned pricing catalog. No checkout, paid grants, or feature gating yet."""
from enum import Enum
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class Feature(str, Enum):
    VAULT = 'career_vault'
    CAPSULES = 'role_capsules'
    DOCUMENTS = 'document_studio'
    COVER_LETTERS = 'cover_letters'
    PDF_EXPORT = 'pdf_export'
    DOCX_EXPORT = 'docx_export'
    DATA_PORTABILITY = 'data_portability'
    EXTENSION = 'browser_extension'
    VERSION_HISTORY = 'version_history'
    CUSTOM_FIELDS = 'custom_fields'


class Price(BaseModel):
    model_config = ConfigDict(frozen=True, extra='forbid')
    currency: Literal['USD'] = 'USD'
    amount_minor: int = Field(ge=0)
    interval: Literal['month', 'year']


class Plan(BaseModel):
    model_config = ConfigDict(frozen=True, extra='forbid')
    id: Literal['free', 'pro']
    name: str
    status: Literal['available', 'planned']
    prices: tuple[Price, ...] = ()
    checkout_enabled: Literal[False] = False


class Catalog(BaseModel):
    model_config = ConfigDict(frozen=True)
    version: int = 1
    plans: tuple[Plan, ...]
    restrictions_enabled: Literal[False] = False


class Entitlements(BaseModel):
    plan_id: Literal['free'] = 'free'
    billing_status: Literal['not_configured'] = 'not_configured'
    restrictions_enabled: Literal[False] = False
    permitted_if_implemented: tuple[Feature, ...] = tuple(Feature)


CATALOG = Catalog(plans=(
    Plan(id='free', name='Free', status='available', prices=(Price(amount_minor=0, interval='month'),)),
    Plan(id='pro', name='Pro', status='planned'),
))


def effective_entitlements() -> Entitlements:
    # No caller-supplied tier, no implicit premium grant, no persistence needed yet.
    return Entitlements()
