"""Document storage for BRS drafts and exports."""

import json
import os
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from src.models.brs_models import (
    BRSDocument,
    SaveDraftResult,
    ExportResult,
    ExportFormat,
)


class DocumentStorage:
    """Storage manager for BRS documents."""
    
    def __init__(self, storage_path: str = "./storage/documents"):
        """
        Initialize document storage.
        
        Args:
            storage_path: Path to storage directory
        """
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
    
    def save_draft(self, document: BRSDocument) -> SaveDraftResult:
        """
        Save a BRS draft.
        
        Args:
            document: BRS document to save
        
        Returns:
            Save result with draft ID and metadata
        """
        draft_id = document.metadata.draft_id
        draft_path = self.storage_path / f"{draft_id}.json"
        
        # Save as JSON
        with open(draft_path, "w") as f:
            json.dump(document.model_dump(by_alias=True), f, indent=2, default=str)
        
        return SaveDraftResult(
            draft_id=draft_id,
            saved_at=datetime.now(),
            version=document.metadata.version,
        )
    
    def load_draft(self, draft_id: str) -> Optional[BRSDocument]:
        """
        Load a BRS draft.
        
        Args:
            draft_id: Draft identifier
        
        Returns:
            BRS document or None if not found
        """
        draft_path = self.storage_path / f"{draft_id}.json"
        
        if not draft_path.exists():
            return None
        
        with open(draft_path, "r") as f:
            data = json.load(f)
        
        return BRSDocument(**data)
    
    def export_markdown(self, document: BRSDocument) -> str:
        """
        Export BRS document as Markdown.
        
        Args:
            document: BRS document to export
        
        Returns:
            Path to exported file
        """
        export_id = str(uuid.uuid4())
        export_path = self.storage_path / f"export_{export_id}.md"
        
        with open(export_path, "w") as f:
            # Write metadata
            f.write(f"# {document.metadata.title}\n\n")
            f.write(f"**Created by:** {document.metadata.created_by}\n")
            f.write(f"**Created at:** {document.metadata.created_at}\n")
            f.write(f"**Version:** {document.metadata.version}\n\n")
            f.write("---\n\n")
            
            # Write sections in order
            for section_name in document.sections.get_section_order():
                section = document.sections.get_section_by_name(section_name)
                if section and section.completed:
                    f.write(f"## {section.title}\n\n")
                    f.write(f"{section.content}\n\n")
        
        return str(export_path)
    
    def export_docx(self, document: BRSDocument) -> str:
        """
        Export BRS document as DOCX.
        
        Args:
            document: BRS document to export
        
        Returns:
            Path to exported file
        """
        from docx import Document
        from docx.shared import Pt, Inches
        
        export_id = str(uuid.uuid4())
        export_path = self.storage_path / f"export_{export_id}.docx"
        
        doc = Document()
        
        # Add title
        title = doc.add_heading(document.metadata.title, 0)
        
        # Add metadata
        doc.add_paragraph(f"Created by: {document.metadata.created_by}")
        doc.add_paragraph(f"Created at: {document.metadata.created_at}")
        doc.add_paragraph(f"Version: {document.metadata.version}")
        doc.add_page_break()
        
        # Add sections
        for section_name in document.sections.get_section_order():
            section = document.sections.get_section_by_name(section_name)
            if section and section.completed:
                doc.add_heading(section.title, 1)
                doc.add_paragraph(section.content)
                doc.add_paragraph()  # Add spacing
        
        doc.save(export_path)
        return str(export_path)
    
    def export_document(
        self,
        draft_id: str,
        format: ExportFormat,
        include_metadata: bool = True
    ) -> ExportResult:
        """
        Export a BRS document in the specified format.
        
        Args:
            draft_id: Draft identifier
            format: Export format
            include_metadata: Whether to include metadata
        
        Returns:
            Export result with document URL and metadata
        """
        document = self.load_draft(draft_id)
        if not document:
            raise ValueError(f"Draft {draft_id} not found")
        
        # Export based on format
        if format == ExportFormat.MARKDOWN:
            file_path = self.export_markdown(document)
        elif format == ExportFormat.DOCX:
            file_path = self.export_docx(document)
        else:
            raise ValueError(f"Unsupported export format: {format}")
        
        # Get file size
        file_size = os.path.getsize(file_path)
        
        # Generate temporary URL (in production, this would be a signed URL)
        document_url = f"file://{file_path}"
        
        return ExportResult(
            document_url=document_url,
            format=format,
            expires_at=datetime.now() + timedelta(hours=24),
            file_size=file_size,
        )
