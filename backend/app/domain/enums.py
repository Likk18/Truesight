from enum import Enum


class CaseStatus(str, Enum):
    PREPARING = "PREPARING"
    READY = "READY"
    ARCHIVED = "ARCHIVED"


class SessionState(str, Enum):
    PREPARING = "PREPARING"
    READY = "READY"
    STARTING = "STARTING"
    LIVE = "LIVE"
    PAUSED = "PAUSED"
    DISCONNECTED = "DISCONNECTED"
    FINALIZING = "FINALIZING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class DocumentStatus(str, Enum):
    UPLOADED = "UPLOADED"
    INDEXING = "INDEXING"
    INDEXED = "INDEXED"
    FAILED = "FAILED"
