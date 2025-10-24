"""Parses C# scripts to extract metadata."""

import re
from pathlib import Path
from typing import Dict, List, Optional


class ScriptMetadata:
    """Metadata extracted from a C# script."""
    
    def __init__(self):
        self.name: str = ""
        self.path: Path = Path()
        self.classes: List[str] = []
        self.inherits: List[str] = []
        self.public_fields: List[Dict] = []
        self.methods: List[str] = []
        self.dependencies: List[str] = []
        self.using_statements: List[str] = []


class ScriptParser:
    """Parses C# scripts using regex (basic parser, can be upgraded to tree-sitter)."""
    
    def parse(self, script_path: Path) -> Optional[Dict]:
        """Parse a C# script file.
        
        Args:
            script_path: Path to .cs file
            
        Returns:
            Dictionary containing script metadata or None if parsing fails
        """
        try:
            content = script_path.read_text()
        except Exception as e:
            return None
        
        metadata = ScriptMetadata()
        metadata.name = script_path.stem
        metadata.path = script_path
        
        # Parse using statements
        metadata.using_statements = self._parse_using_statements(content)
        
        # Parse classes
        metadata.classes = self._parse_classes(content)
        
        # Parse inheritance
        metadata.inherits = self._parse_inheritance(content)
        
        # Parse public fields
        metadata.public_fields = self._parse_public_fields(content)
        
        # Parse methods
        metadata.methods = self._parse_methods(content)
        
        # Parse dependencies (other scripts referenced)
        metadata.dependencies = self._parse_dependencies(content)
        
        return {
            "name": metadata.name,
            "path": str(metadata.path),
            "classes": metadata.classes,
            "inherits": metadata.inherits,
            "public_fields": metadata.public_fields,
            "methods": metadata.methods,
            "dependencies": metadata.dependencies,
            "using_statements": metadata.using_statements,
        }
    
    def _parse_using_statements(self, content: str) -> List[str]:
        """Extract using statements from C# code.
        
        Args:
            content: C# source code
            
        Returns:
            List of namespace strings
        """
        pattern = r'using\s+([^;]+);'
        matches = re.findall(pattern, content)
        return [m.strip() for m in matches]
    
    def _parse_classes(self, content: str) -> List[str]:
        """Extract class names from C# code.
        
        Args:
            content: C# source code
            
        Returns:
            List of class names
        """
        # Match: public/private/internal/protected class ClassName
        pattern = r'(?:public|private|internal|protected)?\s*(?:abstract|sealed)?\s*class\s+(\w+)'
        matches = re.findall(pattern, content)
        return matches
    
    def _parse_inheritance(self, content: str) -> List[str]:
        """Extract base classes and interfaces.
        
        Args:
            content: C# source code
            
        Returns:
            List of base class/interface names
        """
        # Match: class ClassName : BaseClass, IInterface
        pattern = r'class\s+\w+\s*:\s*([^{]+)'
        matches = re.findall(pattern, content)
        
        inherits = []
        for match in matches:
            # Split by comma and clean up
            parts = [p.strip() for p in match.split(',')]
            inherits.extend(parts)
        
        return inherits
    
    def _parse_public_fields(self, content: str) -> List[Dict]:
        """Extract public fields (Inspector variables).
        
        Args:
            content: C# source code
            
        Returns:
            List of field dictionaries with 'name' and 'type'
        """
        fields = []
        
        # Match [SerializeField] private or public fields
        serialize_pattern = r'\[SerializeField\]\s*(?:private|protected)?\s*(\w+(?:<[^>]+>)?)\s+(\w+)'
        for match in re.finditer(serialize_pattern, content):
            fields.append({
                "name": match.group(2),
                "type": match.group(1),
                "serialized": True
            })
        
        # Match public fields
        public_pattern = r'public\s+(\w+(?:<[^>]+>)?)\s+(\w+)'
        for match in re.finditer(public_pattern, content):
            field_name = match.group(2)
            # Skip if it's already captured as serialized
            if not any(f["name"] == field_name for f in fields):
                fields.append({
                    "name": field_name,
                    "type": match.group(1),
                    "serialized": False
                })
        
        return fields
    
    def _parse_methods(self, content: str) -> List[str]:
        """Extract method names.
        
        Args:
            content: C# source code
            
        Returns:
            List of method names
        """
        # Match: public/private/protected void/type MethodName(
        pattern = r'(?:public|private|protected|internal)\s+(?:static\s+)?(?:virtual\s+)?(?:override\s+)?(\w+)\s+(\w+)\s*\('
        matches = re.findall(pattern, content)
        
        # Return method names (second capture group)
        return [match[1] for match in matches]
    
    def _parse_dependencies(self, content: str) -> List[str]:
        """Extract references to other custom scripts.
        
        Args:
            content: C# source code
            
        Returns:
            List of dependency script names
        """
        dependencies = set()
        
        # Look for GetComponent<Type>()
        get_component_pattern = r'GetComponent<(\w+)>\(\)'
        matches = re.findall(get_component_pattern, content)
        dependencies.update(matches)
        
        # Look for RequireComponent attribute
        require_component_pattern = r'\[RequireComponent\(typeof\((\w+)\)\)\]'
        matches = re.findall(require_component_pattern, content)
        dependencies.update(matches)
        
        # Filter out Unity built-in types
        unity_types = {
            'Rigidbody2D', 'BoxCollider2D', 'CircleCollider2D', 'Collider2D',
            'SpriteRenderer', 'Animator', 'AudioSource', 'Transform',
            'Camera', 'Light', 'MeshRenderer', 'MeshFilter'
        }
        
        dependencies = dependencies - unity_types
        
        return list(dependencies)
