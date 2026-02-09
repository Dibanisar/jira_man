# Production Deployment Guide

## Overview

This guide covers deploying the Jira & BRS Client Assistant for customer-facing production use.

## Deployment Strategies

### Strategy 1: Service Account (Recommended for SaaS)

**Best for:** Multi-tenant SaaS where you manage Jira on behalf of customers

**Setup:**
1. Create a Jira service account (e.g., `brs-assistant@yourcompany.com`)
2. Grant this account permissions to create tickets in customer projects
3. Store credentials in AWS Secrets Manager or Azure Key Vault
4. All customers use the same backend credentials
5. Track customer actions via audit logs

**Pros:**
- Simple credential management
- One set of credentials to maintain
- Easy to monitor and audit

**Cons:**
- Requires customers to grant access to your service account
- All tickets created by the same account

**Implementation:**
```bash
# Store credentials in AWS Secrets Manager
aws secretsmanager create-secret \
  --name jira/service-account \
  --secret-string '{
    "jira_url": "https://yourcompany.atlassian.net",
    "jira_email": "brs-assistant@yourcompany.com",
    "jira_token": "YOUR_API_TOKEN",
    "project_key": "PROJ"
  }'
```

### Strategy 2: OAuth 2.0 (Best for Customer-Owned Jira)

**Best for:** Customers who want to use their own Jira credentials

**Setup:**
1. Register your app with Atlassian
2. Implement OAuth 2.0 flow
3. Store access/refresh tokens per customer
4. Refresh tokens automatically

**Pros:**
- Customers maintain control of their credentials
- Tickets created under customer's identity
- Can be revoked by customer anytime

**Cons:**
- More complex implementation
- Need to handle token refresh
- Requires OAuth app registration

**Implementation:**
```python
# See src/config/oauth_flow.py for full implementation
from src.config.oauth_flow import JiraOAuthManager

oauth_manager = JiraOAuthManager()
auth_url = oauth_manager.get_authorization_url(customer_id)
# Redirect customer to auth_url
```

### Strategy 3: Per-Customer Configuration (Enterprise)

**Best for:** Enterprise customers with dedicated instances

**Setup:**
1. Collect Jira credentials during customer onboarding
2. Encrypt and store in database
3. Load credentials per-session based on customer ID

**Pros:**
- Each customer uses their own credentials
- Full isolation between customers
- Flexible per-customer configuration

**Cons:**
- Need to securely store many credentials
- More complex credential management
- Requires robust encryption

## Environment Configuration

### Development
```bash
# .env file
DEPLOYMENT_MODE=development
OPENAI_API_KEY=your_key
JIRA_URL=https://your-company.atlassian.net
JIRA_EMAIL=your-email@company.com
JIRA_API_TOKEN=your_token
JIRA_PROJECT_KEY=PROJ
```

### Production (AWS)
```bash
# Environment variables
DEPLOYMENT_MODE=production
AWS_REGION=us-east-1
AWS_SECRETS_MANAGER_SECRET_NAME=jira/service-account
OPENAI_API_KEY=stored_in_secrets_manager

# Credentials loaded from AWS Secrets Manager
```

### Production (Azure)
```bash
# Environment variables
DEPLOYMENT_MODE=production
AZURE_KEYVAULT_URL=https://your-vault.vault.azure.net/
OPENAI_API_KEY=stored_in_keyvault

# Credentials loaded from Azure Key Vault
```

## Security Best Practices

### 1. Never Store Credentials in Code
```python
# ❌ BAD
jira_token = "ATBBx3FG5qY8mN2pL9kR7sT1vW4uZ6cH"

# ✅ GOOD
from src.config import get_jira_credentials
credentials = get_jira_credentials(customer_id)
```

### 2. Use Secrets Manager
- AWS Secrets Manager
- Azure Key Vault
- HashiCorp Vault
- Google Secret Manager

### 3. Encrypt at Rest
All customer credentials must be encrypted in the database:
```python
from cryptography.fernet import Fernet

def encrypt_credentials(credentials: dict, encryption_key: bytes) -> bytes:
    f = Fernet(encryption_key)
    return f.encrypt(json.dumps(credentials).encode())
```

### 4. Rotate Credentials Regularly
Set up automatic credential rotation:
```bash
# AWS Secrets Manager automatic rotation
aws secretsmanager rotate-secret \
  --secret-id jira/service-account \
  --rotation-lambda-arn arn:aws:lambda:region:account:function:rotate-jira-creds
```

### 5. Audit All Access
Every credential access is logged:
```python
audit_logger.log_event(
    event_type=EventType.CREDENTIAL_ACCESS,
    user_id=customer_id,
    details={"credential_type": "jira", "action": "retrieve"}
)
```

## Deployment Checklist

- [ ] Choose deployment strategy (Service Account / OAuth / Per-Customer)
- [ ] Set up secrets manager (AWS / Azure / HashiCorp)
- [ ] Configure environment variables
- [ ] Set up customer authentication (JWT, OAuth, etc.)
- [ ] Implement rate limiting per customer
- [ ] Set up monitoring and alerting
- [ ] Configure audit logging
- [ ] Test credential rotation
- [ ] Set up backup and disaster recovery
- [ ] Document customer onboarding process
- [ ] Create runbook for credential issues

## Customer Onboarding Flow

### For Service Account Strategy:
1. Customer signs up
2. Customer grants your service account access to their Jira project
3. Customer provides project key
4. System is ready to use

### For OAuth Strategy:
1. Customer signs up
2. Customer clicks "Connect Jira"
3. Redirected to Atlassian OAuth page
4. Customer authorizes your app
5. System stores OAuth tokens
6. System is ready to use

### For Per-Customer Strategy:
1. Customer signs up
2. Customer provides Jira URL, email, and API token
3. System encrypts and stores credentials
4. System validates credentials
5. System is ready to use

## Monitoring

### Key Metrics to Track:
- Credential access frequency
- Failed authentication attempts
- API rate limit hits
- Ticket creation success rate
- Customer usage patterns

### Alerts to Set Up:
- Failed credential access
- Secrets manager unavailable
- High rate of API errors
- Unusual customer activity

## Scaling Considerations

### Horizontal Scaling:
- Deploy multiple instances behind load balancer
- Use Redis for session management
- Cache credentials (with TTL)

### Database:
- Store customer configurations
- Encrypted credential storage
- Audit log storage

### Caching:
```python
# Cache credentials for 5 minutes
from functools import lru_cache
from datetime import datetime, timedelta

@lru_cache(maxsize=1000)
def get_cached_credentials(customer_id: str, cache_time: datetime):
    return get_jira_credentials(customer_id)

# Use with 5-minute cache
cache_time = datetime.now().replace(second=0, microsecond=0)
cache_time = cache_time - timedelta(minutes=cache_time.minute % 5)
credentials = get_cached_credentials(customer_id, cache_time)
```

## Cost Optimization

### Secrets Manager Costs:
- AWS: $0.40/secret/month + $0.05 per 10,000 API calls
- Azure: $0.03/10,000 transactions
- Consider caching to reduce API calls

### Compute Costs:
- Use serverless (AWS Lambda, Azure Functions) for variable load
- Use containers (ECS, AKS) for consistent load
- Auto-scaling based on customer usage

## Support and Troubleshooting

### Common Issues:

**Issue:** Customer can't create tickets
**Solution:** Verify service account has permissions in their project

**Issue:** Credentials not loading
**Solution:** Check secrets manager connectivity and IAM permissions

**Issue:** Rate limiting errors
**Solution:** Implement exponential backoff and customer-specific rate limits

## Additional Resources

- [Atlassian OAuth Documentation](https://developer.atlassian.com/cloud/jira/platform/oauth-2-3lo-apps/)
- [AWS Secrets Manager Best Practices](https://docs.aws.amazon.com/secretsmanager/latest/userguide/best-practices.html)
- [Azure Key Vault Best Practices](https://docs.microsoft.com/en-us/azure/key-vault/general/best-practices)
