"""Manages backups for revert functionality."""

import json
import shutil
from pathlib import Path
from typing import Dict, List
from datetime import datetime


class BackupManager:
    """Handles backup and restore of generated files for one-step revert."""
    
    def __init__(self, project_root: Path):
        """Initialize backup manager.
        
        Args:
            project_root: Path to Unity project root
        """
        self.project_root = Path(project_root)
        self.backup_dir = self.project_root / ".unity-agent" / "backup"
        self.metadata_file = self.backup_dir / "metadata.json"
    
    def prepare_backup(self):
        """Prepare for a new generation by clearing old backup."""
        # Remove old backup if exists
        if self.backup_dir.exists():
            shutil.rmtree(self.backup_dir)
        
        # Create fresh backup directory
        self.backup_dir.mkdir(parents=True, exist_ok=True)
    
    def backup_file_if_exists(self, file_path: Path) -> bool:
        """Backup a file if it exists (before overwriting/deleting).
        
        Args:
            file_path: Path to file to backup
            
        Returns:
            True if file was backed up, False if didn't exist
        """
        if not file_path.exists():
            return False
        
        # Calculate relative path from project root
        try:
            rel_path = file_path.relative_to(self.project_root)
        except ValueError:
            return False
        
        # Create backup path maintaining directory structure
        backup_path = self.backup_dir / "files" / rel_path
        backup_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Copy file to backup
        shutil.copy2(file_path, backup_path)
        return True
    
    def save_generation_metadata(self, created_files: List[Path], modified_files: List[Path]):
        """Save metadata about what was created/modified in this generation.
        
        Args:
            created_files: List of files that were created
            modified_files: List of files that were modified
        """
        metadata = {
            "timestamp": datetime.now().isoformat(),
            "created_files": [str(f.relative_to(self.project_root)) for f in created_files],
            "modified_files": [str(f.relative_to(self.project_root)) for f in modified_files],
        }
        
        with open(self.metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)
    
    def can_revert(self) -> bool:
        """Check if there's a backup available to revert to.
        
        Returns:
            True if revert is possible
        """
        return self.metadata_file.exists()
    
    def revert(self) -> Dict:
        """Revert the last generation.
        
        Returns:
            Dictionary with revert results
        """
        if not self.can_revert():
            return {
                "success": False,
                "error": "No backup found. Nothing to revert."
            }
        
        # Load metadata
        with open(self.metadata_file, 'r') as f:
            metadata = json.load(f)
        
        created_files = [self.project_root / f for f in metadata.get("created_files", [])]
        modified_files = [self.project_root / f for f in metadata.get("modified_files", [])]
        
        deleted = []
        restored = []
        errors = []
        
        # Delete created files
        for file_path in created_files:
            try:
                if file_path.exists():
                    file_path.unlink()
                    deleted.append(str(file_path.relative_to(self.project_root)))
                    
                    # Also delete .meta file if it exists
                    meta_file = Path(str(file_path) + ".meta")
                    if meta_file.exists():
                        meta_file.unlink()
            except Exception as e:
                errors.append(f"Failed to delete {file_path}: {e}")
        
        # Restore modified files from backup
        for file_path in modified_files:
            try:
                rel_path = file_path.relative_to(self.project_root)
                backup_path = self.backup_dir / "files" / rel_path
                
                if backup_path.exists():
                    shutil.copy2(backup_path, file_path)
                    restored.append(str(rel_path))
            except Exception as e:
                errors.append(f"Failed to restore {file_path}: {e}")
        
        # Clear backup after successful revert
        if self.backup_dir.exists():
            shutil.rmtree(self.backup_dir)
        
        return {
            "success": True,
            "deleted": deleted,
            "restored": restored,
            "errors": errors,
            "timestamp": metadata.get("timestamp")
        }
    
    def get_last_generation_info(self) -> Dict:
        """Get information about the last generation.
        
        Returns:
            Dictionary with generation info
        """
        if not self.can_revert():
            return None
        
        with open(self.metadata_file, 'r') as f:
            return json.load(f)
