variable "render_owner_id" {
  description = "The ID of the Render workspace. It is not a secret."
  type        = string
}

variable "n8n_mcp_url" {
  description = "The address of the workflow \"Manual questions\" on n8n Cloud. Without it, a manual gets no vectors and questions get no answer."
  type        = string
  default     = ""
}

variable "frontend_url" {
  description = "The frontend's address, without a slash at the end. Only needed if Render adds a suffix to glovebox-app."
  type        = string
  default     = ""
}
