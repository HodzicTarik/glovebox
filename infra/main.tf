# The provider reads the Render key from RENDER_API_KEY.
provider "render" {
  owner_id = var.render_owner_id
}

locals {
  repo_url     = "https://github.com/HodzicTarik/glovebox"
  region       = "frankfurt"
  frontend_url = var.frontend_url != "" ? var.frontend_url : "https://glovebox-app.onrender.com"
}

# Without special characters, so they can be copied without problems.

resource "random_password" "jwt_secret" {
  length  = 64
  special = false
}

resource "random_password" "n8n_api_key" {
  length  = 64
  special = false
}

resource "random_password" "n8n_mcp_token" {
  length  = 64
  special = false
}

resource "render_postgres" "db" {
  name    = "glovebox-db"
  plan    = "free"
  region  = local.region
  version = "18"

  # Only reachable from inside Render.
  ip_allow_list = []
}

# Terraform can create a free web service but not change it, because of a bug in the
# provider: https://github.com/render-oss/terraform-provider-render/issues/80
# Change a value in Render's dashboard, and enter the same value in terraform.tfvars.
resource "render_web_service" "api" {
  name              = "glovebox-api"
  plan              = "free"
  region            = local.region
  root_directory    = "backend"
  health_check_path = "/api/health"

  # Exactly one process, because the queue for the vectors is in its memory. Without
  # --workers, uvicorn would read the number from a variable that Render sets.
  start_command = "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1"

  runtime_source = {
    native_runtime = {
      runtime       = "python"
      repo_url      = local.repo_url
      branch        = "main"
      build_command = "pip install -r requirements.txt"
      # GitHub Actions deploys after the tests.
      auto_deploy_trigger = "off"
    }
  }

  env_vars = {
    PYTHON_VERSION = { value = "3.15.3" }
    # SQLAlchemy needs the name of the driver in the address.
    DATABASE_URL = {
      value = replace(
        render_postgres.db.connection_info.internal_connection_string,
        "postgresql://",
        "postgresql+psycopg://",
      )
    }
    FRONTEND_URL  = { value = local.frontend_url }
    JWT_SECRET    = { value = random_password.jwt_secret.result }
    N8N_API_KEY   = { value = random_password.n8n_api_key.result }
    N8N_MCP_TOKEN = { value = random_password.n8n_mcp_token.result }
    N8N_MCP_URL   = { value = var.n8n_mcp_url }
  }
}

resource "render_static_site" "app" {
  name           = "glovebox-app"
  repo_url       = local.repo_url
  branch         = "main"
  root_directory = "frontend"
  build_command  = "npm ci && npm run build"
  publish_path   = "dist"
  # GitHub Actions deploys after the tests.
  auto_deploy_trigger = "off"

  env_vars = {
    NODE_VERSION = { value = "26" }
    # The real address, also if Render adds a suffix.
    VITE_API_URL = { value = render_web_service.api.url }
  }

  # The pages exist only in React, so every path without a file gets index.html.
  routes = [
    {
      type        = "rewrite"
      source      = "/*"
      destination = "/index.html"
    },
  ]
}
