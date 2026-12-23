from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_CLAIMS_PATH = PROJECT_ROOT / "claims.csv"
DEFAULT_DOCUMENTS_PATH = PROJECT_ROOT / "documents"
DEFAULT_RESULTS_PATH = PROJECT_ROOT / "results.csv"

ENVIRONMENT_PATH = PROJECT_ROOT / ".env"
REQUEST_LOG_PATH = PROJECT_ROOT / ".state" / "request_log.jsonl"
EXPENSE_POLICY_PATH = PROJECT_ROOT / "pipeline" / "policy" / "expense_policy.toml"
INSTRUCTIONS_PATH = PROJECT_ROOT / "pipeline" / "prompts" / "instructions"
