from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    """Settings from environment variables or backend/.env."""

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        # .env also contains TEST_DATABASE_URL, which only the tests read.
        extra="ignore",
        # Error messages would otherwise print the values, including passwords.
        hide_input_in_errors=True,
    )

    database_url: str
    frontend_url: str
    # Signs the login tokens.
    jwt_secret: str = Field(min_length=32)
    # Only the seed uses it and checks it. The API starts without it.
    demo_password: str = ""
    # Opens the endpoints for n8n. While it is empty, they refuse every call.
    n8n_api_key: str = ""
    # Only the MCP server uses it. This is the user it acts for.
    mcp_user_email: str = ""
    # The workflow "Manual questions" in n8n. Without these, a manual can be
    # uploaded, but nobody can ask questions about it.
    n8n_mcp_url: str = ""
    n8n_mcp_token: str = ""


settings = Settings()
