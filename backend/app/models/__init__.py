from app.models.analysis import AnalysisCall, SavedAnalysis
from app.models.annotation import AnnotationEvent, DocumentAnnotation, TrainingContribution
from app.models.chunk import Chunk

# Import mọi model ở đây để Base.metadata (và Alembic) nhìn thấy chúng.
from app.models.dataset import Dataset, DatasetItem, DatasetItemLabel, DatasetVersion
from app.models.deployment import DeploymentEvent
from app.models.document import Document, DocumentContent  # noqa: F401
from app.models.document_label import DocumentLabel  # noqa: F401
from app.models.job import TrainingJob
from app.models.label import Label  # noqa: F401
from app.models.label_set import LabelSet
from app.models.model_version import ModelVersion, ModelVersionLabel
from app.models.plan import ActionPlan
from app.models.prediction import Prediction
from app.models.user import User  # noqa: F401

__all__ = [
    "ActionPlan",
    "Chunk",
    "AnalysisCall",
    "SavedAnalysis",
    "DocumentAnnotation",
    "AnnotationEvent",
    "TrainingContribution",
    "Prediction",
    "DeploymentEvent",
    "Document",
    "DocumentContent",
    "DocumentLabel",
    "Label",
    "TrainingJob",
    "User",
    "LabelSet",
    "Dataset",
    "DatasetVersion",
    "DatasetItem",
    "DatasetItemLabel",
    "ModelVersion",
    "ModelVersionLabel",
]
