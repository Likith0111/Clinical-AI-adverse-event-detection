# Terraform Outputs for Adverse Event AI

output "vpc_id" {
  description = "ID of the VPC"
  value       = aws_vpc.main.id
}

output "public_subnet_ids" {
  description = "IDs of public subnets"
  value       = aws_subnet.public[*].id
}

output "security_group_id" {
  description = "ID of the application security group"
  value       = aws_security_group.app.id
}

output "ec2_instance_id" {
  description = "ID of the EC2 instance"
  value       = aws_instance.app.id
}

output "ec2_public_ip" {
  description = "Public IP address of the EC2 instance"
  value       = aws_eip.app.public_ip
}

output "ec2_public_dns" {
  description = "Public DNS of the EC2 instance"
  value       = aws_eip.app.public_dns
}

output "application_url" {
  description = "URL to access the application"
  value       = "http://${aws_eip.app.public_ip}:8000"
}

output "api_docs_url" {
  description = "URL to access the API documentation"
  value       = "http://${aws_eip.app.public_ip}:8000/docs"
}

output "s3_bucket_name" {
  description = "Name of the S3 bucket for logs"
  value       = aws_s3_bucket.logs.id
}

output "s3_bucket_arn" {
  description = "ARN of the S3 bucket for logs"
  value       = aws_s3_bucket.logs.arn
}

output "iam_role_arn" {
  description = "ARN of the EC2 IAM role"
  value       = aws_iam_role.ec2_role.arn
}

output "cloudwatch_log_group" {
  description = "Name of the CloudWatch log group"
  value       = aws_cloudwatch_log_group.app.name
}

output "ssm_parameter_name" {
  description = "Name of the SSM parameter for API key"
  value       = aws_ssm_parameter.openai_api_key.name
}

output "ssh_command" {
  description = "SSH command to connect to the instance"
  value       = var.key_pair_name != "" ? "ssh -i ${var.key_pair_name}.pem ec2-user@${aws_eip.app.public_ip}" : "SSH key pair not configured"
}

output "deployment_instructions" {
  description = "Instructions for deploying the application"
  value       = <<-EOT
    
    Deployment Instructions:
    ========================
    
    1. SSH into the instance:
       ssh -i your-key.pem ec2-user@${aws_eip.app.public_ip}
    
    2. Navigate to application directory:
       cd /opt/adverse-event-ai
    
    3. Clone your repository or copy files:
       git clone https://github.com/your-org/adverse-event-ai.git .
    
    4. Install dependencies:
       source venv/bin/activate
       pip install -r requirements.txt
    
    5. Create environment file:
       cp .env.example .env
       # Edit .env with your configuration
    
    6. Start the service:
       sudo systemctl start adverse-event-ai
       sudo systemctl status adverse-event-ai
    
    7. Access the application:
       API: http://${aws_eip.app.public_ip}:8000
       Docs: http://${aws_eip.app.public_ip}:8000/docs
    
  EOT
}
