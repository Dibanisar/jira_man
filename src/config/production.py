"""Production configuration management with secrets manager support."""

import os
import json
from typing import Optional
from enum import Enum


class DeploymentMode(str, Enum):
    """Deployment mode."""
    DEVELOPMENT = "development"
    PRODUCTION = "production"
    STAGING = "staging"


class ProductionConfig:
    """Production configuration manager."""
    
    def __init__(self):
        self.mode = DeploymentMode(os.getenv("DEPLOYMENT_MODE", "development"))
        self._secrets_cache = {}
    
    def get_jira_credentials(self, customer_id: Optional[str] = None) -> dict:
        """
        Get Jira credentials based on deployment mode.
        
        Args:
            customer_id: Optional customer identifier for multi-tenant setup
        
        Returns:
            Dictionary with Jira credentials
        """
        if self.mode == DeploymentMode.DEVELOPMENT:
            return self._get_credentials_from_env()
        elif self.mode == DeploymentMode.PRODUCTION:
            return self._get_credentials_from_secrets_manager(customer_id)
        else:
            return self._get_credentials_from_secrets_manager(customer_id)
    
    def _get_credentials_from_env(self) -> dict:
        """Load credentials from environment variables (development only)."""
        return {
            "jira_url": os.getenv("JIRA_URL"),
            "jira_email": os.getenv("JIRA_EMAIL"),
            "jira_token": os.getenv("JIRA_API_TOKEN"),
            "project_key": os.getenv("JIRA_PROJECT_KEY"),
        }
    
    def _get_credentials_from_secrets_manager(self, customer_id: Optional[str] = None) -> dict:
        """
        Load credentials from AWS Secrets Manager (production).
        
        For multi-tenant: Uses service account credentials
        For per-customer: Loads customer-specific credentials
        """
        # Check cache first
        cache_key = f"jira_creds_{customer_id or 'default'}"
        if cache_key in self._secrets_cache:
            return self._secrets_cache[cache_key]
        
        try:
            import boto3
            from botocore.exceptions import ClientError
            
            secrets_client = boto3.client('secretsmanager')
            
            # Determine which secret to load
            if customer_id:
                # Per-customer credentials
                secret_name = f"jira/customer/{customer_id}"
            else:
                # Service account credentials
                secret_name = "jira/service-account"
            
            response = secrets_client.get_secret_value(SecretId=secret_name)
            credentials = json.loads(response['SecretString'])
            
            # Cache for 5 minutes
            self._secrets_cache[cache_key] = credentials
            
            return credentials
        
        except ClientError as e:
            # Fallback to environment variables if secrets manager fails
            print(f"Warning: Failed to load from secrets manager: {e}")
            return self._get_credentials_from_env()
        except ImportError:
            # boto3 not installed, fallback to env
            print("Warning: boto3 not installed, using environment variables")
            return self._get_credentials_from_env()
    
    def _get_credentials_from_azure_keyvault(self, customer_id: Optional[str] = None) -> dict:
        """
        Load credentials from Azure Key Vault (alternative to AWS).
        """
        try:
            from azure.keyvault.secrets import SecretClient
            from azure.identity import DefaultAzureCredential
            
            vault_url = os.getenv("AZURE_KEYVAULT_URL")
            credential = DefaultAzureCredential()
            client = SecretClient(vault_url=vault_url, credential=credential)
            
            # Load secrets
            if customer_id:
                prefix = f"jira-customer-{customer_id}"
            else:
                prefix = "jira-service"
            
            return {
                "jira_url": client.get_secret(f"{prefix}-url").value,
                "jira_email": client.get_secret(f"{prefix}-email").value,
                "jira_token": client.get_secret(f"{prefix}-token").value,
                "project_key": client.get_secret(f"{prefix}-project").value,
            }
        
        except Exception as e:
            print(f"Warning: Failed to load from Azure Key Vault: {e}")
            return self._get_credentials_from_env()


class CustomerAuthManager:
    """Manages customer authentication and credential mapping."""
    
    def __init__(self):
        self.config = ProductionConfig()
    
    def get_customer_jira_config(self, customer_id: str, auth_token: str) -> dict:
        """
        Get Jira configuration for a specific customer.
        
        Args:
            customer_id: Customer identifier
            auth_token: Customer's authentication token
        
        Returns:
            Jira configuration for the customer
        """
        # Verify customer authentication
        if not self._verify_customer_auth(customer_id, auth_token):
            raise PermissionError("Invalid customer authentication")
        
        # Get credentials based on deployment strategy
        return self.config.get_jira_credentials(customer_id)
    
    def _verify_customer_auth(self, customer_id: str, auth_token: str) -> bool:
        """
        Verify customer authentication token.
        
        In production, this would validate JWT tokens, session tokens, etc.
        """
        # TODO: Implement actual authentication verification
        # This is a placeholder for production implementation
        return True


# Singleton instance
_config = ProductionConfig()


def get_jira_credentials(customer_id: Optional[str] = None) -> dict:
    """
    Get Jira credentials for the current deployment mode.
    
    Args:
        customer_id: Optional customer identifier
    
    Returns:
        Dictionary with Jira credentials
    """
    return _config.get_jira_credentials(customer_id)
