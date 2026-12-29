# These four are entered as variables in GitHub.

output "api_url" {
  value = render_web_service.api.url
}

output "app_url" {
  value = render_static_site.app.url
}

output "render_api_service_id" {
  value = render_web_service.api.id
}

output "render_app_service_id" {
  value = render_static_site.app.id
}

# These two are entered in n8n. Terraform only shows them when asked by name.

output "n8n_api_key" {
  value     = random_password.n8n_api_key.result
  sensitive = true
}

output "n8n_mcp_token" {
  value     = random_password.n8n_mcp_token.result
  sensitive = true
}
