terraform {
  required_version = "~> 1.17"

  required_providers {
    render = {
      source  = "render-oss/render"
      version = "1.9.2"
    }
    random = {
      source  = "hashicorp/random"
      version = "3.9.1"
    }
  }
}
