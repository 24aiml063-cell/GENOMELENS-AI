# models package — import all so Alembic autogenerate sees them
from app.models.sequences import Sequence          # noqa: F401
from app.models.analyses import Analysis           # noqa: F401
from app.models.predictions import Prediction      # noqa: F401
from app.models.similarity_results import SimilarityResult  # noqa: F401
