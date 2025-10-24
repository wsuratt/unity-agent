"""Generates C# scripts for Unity."""

from pathlib import Path
from typing import Dict


class ScriptGenerator:
    """Generates Unity C# scripts."""
    
    def __init__(self, project_root: Path):
        """Initialize script generator.
        
        Args:
            project_root: Path to Unity project root
        """
        self.project_root = Path(project_root)
        self.scripts_path = self.project_root / "Assets" / "Scripts"
    
    def generate(self, script_data: Dict) -> Path:
        """Generate a C# script file.
        
        Args:
            script_data: Dictionary containing:
                - filename: Name of the script file (e.g., "PlayerMovement.cs")
                - content: C# code content
                - description: Optional description
                
        Returns:
            Path to created script file
        """
        filename = script_data.get('filename', 'NewScript.cs')
        content = script_data.get('content', '')
        
        # Ensure Scripts directory exists
        self.scripts_path.mkdir(parents=True, exist_ok=True)
        
        # Full path to script
        script_path = self.scripts_path / filename
        
        # Check if file already exists
        if script_path.exists():
            # Add number suffix to avoid overwriting
            base_name = script_path.stem
            counter = 1
            new_name = f"{base_name}_{counter}"
            script_path = self.scripts_path / f"{new_name}.cs"
            
            while script_path.exists():
                counter += 1
                new_name = f"{base_name}_{counter}"
                script_path = self.scripts_path / f"{new_name}.cs"
            
            # Update class names in content to match new filename
            # Replace 'public class OriginalName' with 'public class OriginalName_1'
            import re
            content = re.sub(
                rf'\b(public\s+class\s+){base_name}\b',
                rf'\1{new_name}',
                content
            )
            content = re.sub(
                rf'\b(class\s+){base_name}\b',
                rf'\1{new_name}',
                content
            )
        
        # Write script content
        script_path.write_text(content)
        
        return script_path
    
    def format_code(self, code: str) -> str:
        """Basic C# code formatting.
        
        Args:
            code: Raw C# code
            
        Returns:
            Formatted C# code
        """
        # This is a basic formatter - can be enhanced later
        # For now, just ensure consistent line endings
        lines = code.split('\n')
        formatted_lines = [line.rstrip() for line in lines]
        return '\n'.join(formatted_lines)
    
    def validate_script_name(self, filename: str) -> bool:
        """Validate that script filename follows Unity conventions.
        
        Args:
            filename: Script filename
            
        Returns:
            True if valid, False otherwise
        """
        # Must end with .cs
        if not filename.endswith('.cs'):
            return False
        
        # Must be PascalCase (start with uppercase letter)
        name = filename[:-3]  # Remove .cs
        if not name[0].isupper():
            return False
        
        # Must not contain spaces or special characters
        if not name.replace('_', '').isalnum():
            return False
        
        return True
