# Terraform configuration for Airbyte deployment
# Knowledge Torus Platform - Enterprise Data Ingestion

terraform {
  required_version = ">= 1.5.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.20"
    }
    helm = {
      source  = "hashicorp/helm"
      version = "~> 2.10"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.5"
    }
  }
}

provider "aws" {
  region = var.region
}

provider "kubernetes" {
  config_path = var.kubeconfig_path
}

provider "helm" {
  kubernetes {
    config_path = var.kubeconfig_path
  }
}

# Variables
variable "region" {
  description = "AWS region"
  type        = string
  default     = "us-east-1"
}

variable "env" {
  description = "Environment name"
  type        = string
  default     = "production"
}

variable "kubeconfig_path" {
  description = "Path to kubeconfig file"
  type        = string
  default     = "~/.kube/config"
}

variable "domain_name" {
  description = "Domain name for the platform"
  type        = string
}

variable "account_id" {
  description = "AWS account ID"
  type        = string
}

variable "airbyte_db_user" {
  description = "Airbyte database username"
  type        = string
  sensitive   = true
}

variable "airbyte_db_password" {
  description = "Airbyte database password"
  type        = string
  sensitive   = true
}

variable "airbyte_api_key" {
  description = "Airbyte API key"
  type        = string
  sensitive   = true
  default     = ""
}

# Local values
locals {
  namespace = "data-ingestion"
  tags = {
    Project     = "Knowledge Torus Platform"
    Component   = "Airbyte"
    Environment = var.env
    ManagedBy   = "Terraform"
  }
}

# Random resources
resource "random_password" "airbyte_internal" {
  length  = 32
  special = true
}

# Kubernetes namespace
resource "kubernetes_namespace" "airbyte" {
  metadata {
    name = local.namespace
    labels = {
      name = local.namespace
    }
  }
}

# IAM role for Airbyte
resource "aws_iam_role" "airbyte" {
  name = "airbyte-${var.env}"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "ec2.amazonaws.com"
        },
        Service = "ecs-tasks.amazonaws.com"
      }
    ]
  })

  tags = local.tags
}

# IAM policy for S3 access
resource "aws_iam_policy" "airbyte_s3" {
  name        = "airbyte-s3-${var.env}"
  description = "Airbyte S3 access policy"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:PutObject",
          "s3:DeleteObject",
          "s3:ListBucket",
          "s3:GetBucketLocation"
        ]
        Resource = [
          "arn:aws:s3:::external-documents-${var.account_id}",
          "arn:aws:s3:::external-documents-${var.account_id}/*",
          "arn:aws:s3:::knowledge-torus-processed-${var.env}",
          "arn:aws:s3:::knowledge-torus-processed-${var.env}/*"
        ]
      }
    ]
  })

  tags = local.tags
}

# IAM policy for MSK access
resource "aws_iam_policy" "airbyte_msk" {
  name        = "airbyte-msk-${var.env}"
  description = "Airbyte MSK access policy"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "kafka:CreateCluster",
          "kafka:GetCluster",
          "kafka:UpdateCluster",
          "kafka:DeleteCluster",
          "kafka:ListClusters",
          "kafka:ListNodes",
          "kafka:DescribeCluster",
          "kafka:BootstrapBrokers",
          "kafka:GetBootstrapBrokers"
        ]
        Resource = "*"
      }
    ]
  })

  tags = local.tags
}

# Attach policies to role
resource "aws_iam_role_policy_attachment" "airbyte_s3" {
  role       = aws_iam_role.airbyte.name
  policy_arn = aws_iam_policy.airbyte_s3.arn
}

resource "aws_iam_role_policy_attachment" "airbyte_msk" {
  role       = aws_iam_role.airbyte.name
  policy_arn = aws_iam_policy.airbyte_msk.arn
}

resource "aws_iam_role_policy_attachment" "airbyte_secrets" {
  role       = aws_iam_role.airbyte.name
  policy_arn = "arn:aws:iam::aws:policy/SecretsManagerReadWrite"
}

# Kubernetes secret for Airbyte
resource "kubernetes_secret" "airbyte_secrets" {
  metadata {
    name      = "airbyte-secrets"
    namespace = local.namespace
  }

  data = {
    airbyte-db-password = var.airbyte_db_password
    airbyte-db-user     = var.airbyte_db_user
    airbyte-api-key     = var.airbyte_api_key
    aws-access-key-id   = var.aws_access_key_id
    aws-secret-access-key = var.aws_secret_access_key
  }

  type = "Opaque"
}

# Helm release for Airbyte
resource "helm_release" "airbyte" {
  name       = "airbyte"
  namespace  = kubernetes_namespace.airbyte.metadata[0].name
  repository = "https://airbytehq.github.io/helm-charts"
  chart      = "airbyte"
  version    = "0.45.0"

  set {
    name  = "global.env"
    value = var.env
  }

  set {
    name  = "service.type"
    value = "ClusterIP"
  }

  set {
    name  = "ingress.enabled"
    value = "true"
  }

  set {
    name  = "ingress.className"
    value = "nginx"
  }

  set {
    name  = "ingress.hosts[0].host"
    value = "airbyte.${var.domain_name}"
  }

  set {
    name  = "ingress.hosts[0].paths[0].path"
    value = "/"
  }

  set {
    name  = "ingress.hosts[0].paths[0].pathType"
    value = "Prefix"
  }

  # API configuration
  set {
    name  = "api.resources.requests.memory"
    value = "1Gi"
  }

  set {
    name  = "api.resources.requests.cpu"
    value = "500m"
  }

  set {
    name  = "api.resources.limits.memory"
    value = "2Gi"
  }

  set {
    name  = "api.resources.limits.cpu"
    value = "1000m"
  }

  # Worker configuration
  set {
    name  = "worker.replicas"
    value = "3"
  }

  set {
    name  = "worker.resources.requests.memory"
    value = "2Gi"
  }

  set {
    name  = "worker.resources.requests.cpu"
    value = "1000m"
  }

  set {
    name  = "worker.resources.limits.memory"
    value = "4Gi"
  }

  set {
    name  = "worker.resources.limits.cpu"
    value = "2000m"
  }

  # Server configuration
  set {
    name  = "server.resources.requests.memory"
    value = "1Gi"
  }

  set {
    name  = "server.resources.requests.cpu"
    value = "500m"
  }

  set {
    name  = "server.resources.limits.memory"
    value = "2Gi"
  }

  set {
    name  = "server.resources.limits.cpu"
    value = "1000m"
  }

  # External database configuration
  set {
    name  = "externalDatabase.enabled"
    value = "true"
  }

  set {
    name  = "externalDatabase.host"
    value = module.aurora.endpoint
  }

  set {
    name  = "externalDatabase.database"
    value = "airbyte_metadata"
  }

  set {
    name  = "externalDatabase.username"
    value = var.airbyte_db_user
  }

  set {
    name  = "externalDatabase.password"
    value = var.airbyte_db_password
  }

  # Kafka integration
  set {
    name  = "configs.defaultKafka.bootstrapServers"
    value = module.msk.bootstrap_servers
  }

  set {
    name  = "configs.defaultKafka.securityProtocol"
    value = "SASL_SSL"
  }

  set {
    name  = "configs.defaultKafka.saslMechanism"
    value = "AWS_MSK_IAM"
  }

  # Resource limits
  set {
    name  = "resources.limits.cpu"
    value = "4000m"
  }

  set {
    name  = "resources.limits.memory"
    value = "8Gi"
  }

  depends_on = [
    kubernetes_secret.airbyte_secrets,
    aws_iam_role_policy_attachment.airbyte_s3,
    aws_iam_role_policy_attachment.airbyte_msk
  ]
}

# Aurora module (assuming it exists)
module "aurora" {
  source = "../aurora"
  
  env               = var.env
  subnet_group_name = var.subnet_group_name
  vpc_id            = var.vpc_id
  
  tags = local.tags
}

# MSK module (assuming it exists)
module "msk" {
  source = "../msk"
  
  env          = var.env
  vpc_id       = var.vpc_id
  subnet_ids   = var.subnet_ids
  
  tags = local.tags
}

# S3 buckets for Airbyte
resource "aws_s3_bucket" "airbyte_logs" {
  bucket = "airbyte-logs-${var.env}-${var.account_id}"

  tags = local.tags
}

resource "aws_s3_bucket_versioning" "airbyte_logs" {
  bucket = aws_s3_bucket.airbyte_logs.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "airbyte_logs" {
  bucket = aws_s3_bucket.airbyte_logs.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_public_access_block" "airbyte_logs" {
  bucket = aws_s3_bucket.airbyte_logs.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# CloudWatch Log Group
resource "aws_cloudwatch_log_group" "airbyte" {
  name              = "/aws/eks/airbyte-${var.env}"
  retention_in_days = 30

  tags = local.tags
}

# Outputs
output "airbyte_endpoint" {
  description = "Airbyte web endpoint"
  value       = "https://airbyte.${var.domain_name}"
}

output "airbyte_api_endpoint" {
  description = "Airbyte API endpoint"
  value       = "https://airbyte.${var.domain_name}/api/v1"
}

output "namespace" {
  description = "Kubernetes namespace"
  value       = kubernetes_namespace.airbyte.metadata[0].name
}

output "iam_role_arn" {
  description = "IAM role ARN for Airbyte"
  value       = aws_iam_role.airbyte.arn
}

output "s3_bucket_logs" {
  description = "S3 bucket for Airbyte logs"
  value       = aws_s3_bucket.airbyte_logs.id
}