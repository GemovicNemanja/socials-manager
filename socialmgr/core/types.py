"""Provider-agnostic domain types exchanged across the extension interfaces."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Literal

import numpy as np
from numpy.typing import NDArray
from pydantic import BaseModel, ConfigDict

PostType = Literal["original", "quote", "reply", "repost", "self_reply"]
AccountRole = Literal["owner", "peer", "competitor"]
ForecastKind = Literal["live", "as_of", "treatment_blind", "prior_only_uncalibrated"]


class Capability(StrEnum):
    """What a data provider can supply. The collector plans each run from these."""

    OWNER_METRICS = "owner_metrics"  # non-public metrics for the authenticated owner
    PUBLIC_METRICS = "public_metrics"  # public counts for any account
    OWNER_ANALYTICS = "owner_analytics"  # hourly/daily analytics buckets
    FOLLOWER_LISTS = "follower_lists"  # newest-first follower list
    SEARCH = "search"


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class AccountRef(Frozen):
    """An account the collector is asked about."""

    account_id: int
    platform: str
    handle: str
    role: AccountRole
    external_id: str | None = None
    # Recently seen follower ids. A provider with FOLLOWER_LISTS pages the newest-first follower
    # list only until one of these appears; empty means "no baseline yet".
    known_follower_ids: tuple[str, ...] = ()


class FetchedAccount(Frozen):
    account_id: int
    external_id: str
    handle: str
    followers: int
    fetched_at: datetime
    # Followers newer than the newest known one, newest first. None when not collected or incomplete
    # (e.g. rate limited). With no known_follower_ids on the request this is a baseline sample, not
    # "new" followers.
    new_follower_ids: tuple[str, ...] | None = None
    new_followers_complete: bool = True  # false: ids recorded as a baseline, count not trusted


class FetchedPost(Frozen):
    account_id: int
    external_id: str
    created_at: datetime
    type: PostType
    text: str
    conversation_id: str | None = None
    in_reply_to_user_id: str | None = None
    has_url: bool = False
    media_kind: str | None = None
    format_hint: str | None = None
    topic_hint: str | None = None


class FetchedMetrics(Frozen):
    post_external_id: str
    fetched_at: datetime
    impressions: int | None
    impressions_source: str
    likes: int | None
    reposts: int | None
    quotes: int | None
    replies: int | None
    bookmarks: int | None
    profile_clicks: int | None = None
    link_clicks: int | None = None


class CollectionRequest(Frozen):
    accounts: tuple[AccountRef, ...]
    since: datetime | None
    until: datetime
    # The post watch reads only recent posts and skips accounts and followers (None: the full window).
    lookback: timedelta | None = None
    include_followers: bool = True


class BillableRead(Frozen):
    resource: str  # e.g. "post:<id>", "user:<id>", "follower:<id>"
    unit_cost_usd: float


class CollectionBatch(Frozen):
    provider: str
    accounts: tuple[FetchedAccount, ...] = ()
    posts: tuple[FetchedPost, ...] = ()
    metrics: tuple[FetchedMetrics, ...] = ()
    cost_usd: float = 0.0  # used when the provider doesn't list billable reads
    # Billable resources read. When given, the collector bills each once per provider per UTC day,
    # matching X's deduplication of Owned Reads, so a resumed or repeated run isn't billed twice.
    billable: tuple["BillableRead", ...] = ()
    caveats: tuple[str, ...] = ()


class Distribution(Frozen):
    family: Literal["normal", "half_normal", "lognormal", "beta", "gamma"]
    params: dict[str, float]


class PriorSpec(Frozen):
    """Named priors a model may read. Models ignore names they don't use."""

    source: str
    version: str
    params: dict[str, Distribution]


class PriorContext(Frozen):
    platform: str
    followers: int
    owner_matured_posts: int


class TrainingExample(Frozen):
    """A matured outcome visible at the training cutoff."""

    post_external_id: str
    account_role: AccountRole
    created_at: datetime
    type: PostType
    followers_at_post: int
    outcome_i48: float
    has_url: bool = False


class ForecastSubject(Frozen):
    """What a forecast is about: a planned or published post, described by pre-post information only."""

    subject_id: str
    created_at: datetime
    type: PostType
    followers_at_post: int
    has_url: bool = False
    format: str | None = None
    topic: str | None = None


@dataclass(frozen=True)
class PredictiveDraws:
    """Joint predictive draws for one subject. Scoring is model-agnostic because it only reads these."""

    metric: str
    horizon_h: float
    samples: NDArray[np.float64]
    meta: dict[str, str] = field(default_factory=dict)

    def quantile(self, q: float) -> float:
        return float(np.quantile(self.samples, q))


class LabelInput(Frozen):
    """One post (or planned draft) to label. ``key`` is echoed back so results can be matched."""

    key: str
    text: str
    post_type: PostType = "original"
    format: str | None = None


class LabelResult(Frozen):
    key: str
    values: dict[str, str]  # field -> value, only fields in the label set
    confidence: float | None = None
