"""SharePoint client for BRS template access."""

import os
from datetime import datetime, timedelta
from typing import Optional

from src.models.brs_models import SharePointLinkResult


class SharePointClient:
    """Client for interacting with SharePoint."""
    
    def __init__(self):
        """Initialize SharePoint client with credentials from environment."""
        self.site_url = os.getenv("SHAREPOINT_SITE_URL")
        self.client_id = os.getenv("SHAREPOINT_CLIENT_ID")
        self.client_secret = os.getenv("SHAREPOINT_CLIENT_SECRET")
        self.template_path = os.getenv(
            "SHAREPOINT_BRS_TEMPLATE_PATH",
            "/Shared Documents/Templates/BRS_Template.docx"
        )
        
        # For now, we'll use a simplified approach
        # In production, you'd use Office365-REST-Python-Client
    
    def get_brs_template_link(self, template_type: Optional[str] = None) -> SharePointLinkResult:
        """
        Get the SharePoint link to the BRS template.
        
        Args:
            template_type: Optional specific template variant
        
        Returns:
            SharePoint link result with template information
        """
        # Construct the full URL
        if self.site_url and self.template_path:
            full_url = f"{self.site_url}{self.template_path}"
        else:
            # Fallback to a placeholder
            full_url = "https://your-sharepoint-site.com/templates/BRS_Template.docx"
        
        return SharePointLinkResult(
            url=full_url,
            template_name="Business Requirements Specification Template",
            description="Comprehensive BRS template for documenting business requirements, objectives, and success criteria",
            last_modified=datetime.now() - timedelta(days=30),
        )
