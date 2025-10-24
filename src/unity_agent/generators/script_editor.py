"""Edits existing C# scripts intelligently."""

import re
from pathlib import Path
from typing import Dict, List


class ScriptEditor:
    """Edits existing Unity C# scripts."""
    
    def __init__(self, project_root: Path):
        """Initialize script editor.
        
        Args:
            project_root: Path to Unity project root
        """
        self.project_root = Path(project_root)
        self.scripts_path = self.project_root / "Assets" / "Scripts"
    
    def apply_edits(self, edit_data: Dict) -> Path:
        """Apply edits to an existing script file.
        
        Args:
            edit_data: Dictionary containing:
                - filename: Name of the script file
                - changes: List of change dictionaries
                - description: Optional description
                
        Returns:
            Path to edited script file
        """
        filename = edit_data.get('filename')
        changes = edit_data.get('changes', [])
        
        script_path = self.scripts_path / filename
        
        if not script_path.exists():
            raise FileNotFoundError(f"Script {filename} not found at {script_path}")
        
        # Read current content
        content = script_path.read_text()
        
        # Apply each change
        for change in changes:
            action = change.get('action')
            
            if action == 'add_method':
                content = self._add_method(content, change)
            elif action == 'add_field':
                content = self._add_field(content, change)
            elif action == 'replace_method':
                content = self._replace_method(content, change)
            elif action == 'add_using':
                content = self._add_using(content, change)
            elif action == 'modify_field':
                content = self._modify_field(content, change)
        
        # Write back
        script_path.write_text(content)
        
        return script_path
    
    def _add_using(self, content: str, change: Dict) -> str:
        """Add a using statement to the top of the file.
        
        Args:
            content: Current file content
            change: Change data with 'namespace' field
            
        Returns:
            Modified content
        """
        namespace = change.get('namespace') or change.get('content', '').strip()
        using_statement = f"using {namespace};"
        
        # Check if already exists
        if using_statement in content:
            return content
        
        lines = content.split('\n')
        insert_index = 0
        
        # Find last using statement
        for i, line in enumerate(lines):
            if line.strip().startswith('using '):
                insert_index = i + 1
        
        # Insert new using statement
        lines.insert(insert_index, using_statement)
        
        return '\n'.join(lines)
    
    def _add_field(self, content: str, change: Dict) -> str:
        """Add a new field to the class.
        
        Args:
            content: Current file content
            change: Change data with 'content' field
            
        Returns:
            Modified content
        """
        field_content = change.get('content', '').strip()
        
        # Find the class declaration
        class_match = re.search(r'(public|private|internal)?\s*class\s+\w+[^{]*\{', content)
        
        if not class_match:
            return content
        
        # Find insertion point (after opening brace)
        insert_pos = class_match.end()
        
        # Find existing fields to insert after them
        lines = content[insert_pos:].split('\n')
        field_insert_line = 0
        
        for i, line in enumerate(lines):
            stripped = line.strip()
            # Look for field declarations
            if (stripped.startswith('[') or 
                any(stripped.startswith(mod) for mod in ['private', 'public', 'protected', 'internal']) and
                not stripped.startswith('void') and not stripped.startswith('class')):
                field_insert_line = i + 1
            elif stripped and not stripped.startswith('//') and field_insert_line > 0:
                # Found first non-field, stop here
                break
        
        # Insert the new field
        indent = self._get_indent_level(content)
        new_field = f"\n{indent}{field_content}\n"
        
        before = content[:insert_pos]
        after_lines = lines[:field_insert_line] + [new_field] + lines[field_insert_line:]
        after = '\n'.join(after_lines)
        
        return before + after
    
    def _add_method(self, content: str, change: Dict) -> str:
        """Add a new method to the class.
        
        Args:
            content: Current file content
            change: Change data with 'content' field
            
        Returns:
            Modified content
        """
        method_content = change.get('content', '').strip()
        
        # Find the last closing brace of the class (before the final })
        # We'll insert before it
        lines = content.split('\n')
        
        # Find the last non-empty line that's not just a closing brace
        insert_index = len(lines) - 1
        brace_count = 0
        
        for i in range(len(lines) - 1, -1, -1):
            line = lines[i].strip()
            if line == '}':
                brace_count += 1
                if brace_count == 1:
                    # This is likely the class closing brace
                    insert_index = i
                    break
        
        # Add proper indentation
        indent = self._get_indent_level(content)
        indented_lines = []
        for line in method_content.split('\n'):
            if line.strip():
                indented_lines.append(f"{indent}{line}")
            else:
                indented_lines.append(line)
        
        # Insert the method
        lines.insert(insert_index, '\n' + '\n'.join(indented_lines) + '\n')
        
        return '\n'.join(lines)
    
    def _replace_method(self, content: str, change: Dict) -> str:
        """Replace an existing method.
        
        Args:
            content: Current file content
            change: Change data with 'method_name' and 'content'
            
        Returns:
            Modified content
        """
        method_name = change.get('method_name')
        new_content = change.get('content', '').strip()
        
        # Find the method to replace
        # Pattern: method signature followed by opening brace
        pattern = rf'(public|private|protected|internal)?\s*(static)?\s*(void|int|float|bool|string|\w+)\s+{method_name}\s*\([^)]*\)[^{{]*\{{'
        
        match = re.search(pattern, content, re.MULTILINE)
        
        if not match:
            # Method not found, just add it instead
            return self._add_method(content, change)
        
        # Find the matching closing brace
        start_pos = match.start()
        brace_pos = match.end() - 1  # Position of opening brace
        
        brace_count = 1
        end_pos = brace_pos + 1
        
        while end_pos < len(content) and brace_count > 0:
            if content[end_pos] == '{':
                brace_count += 1
            elif content[end_pos] == '}':
                brace_count -= 1
            end_pos += 1
        
        # Get indentation
        indent = self._get_indent_level(content)
        indented_lines = []
        for line in new_content.split('\n'):
            if line.strip():
                indented_lines.append(f"{indent}{line}")
            else:
                indented_lines.append(line)
        
        # Replace the method
        before = content[:start_pos]
        after = content[end_pos:]
        replacement = '\n'.join(indented_lines)
        
        return before + replacement + '\n' + after
    
    def _modify_field(self, content: str, change: Dict) -> str:
        """Modify an existing field's value or attributes.
        
        Args:
            content: Current file content
            change: Change data with 'field_name' and 'content'
            
        Returns:
            Modified content
        """
        field_name = change.get('field_name')
        new_content = change.get('content', '').strip()
        
        # Find the field declaration
        pattern = rf'(\[.*?\]\s*)?(public|private|protected|internal)?\s*(static)?\s*\w+\s+{field_name}\s*[=;].*?;'
        
        match = re.search(pattern, content, re.DOTALL)
        
        if not match:
            # Field not found, add it instead
            return self._add_field(content, change)
        
        # Replace the field
        indent = self._get_indent_from_line(content, match.start())
        indented_content = f"{indent}{new_content}"
        
        before = content[:match.start()]
        after = content[match.end():]
        
        return before + indented_content + after
    
    def _get_indent_level(self, content: str) -> str:
        """Get the standard indentation level used in the file.
        
        Args:
            content: File content
            
        Returns:
            Indentation string (spaces or tabs)
        """
        # Look for common indentation patterns
        lines = content.split('\n')
        for line in lines:
            if line and line[0] in [' ', '\t']:
                # Found an indented line
                indent = ''
                for char in line:
                    if char in [' ', '\t']:
                        indent += char
                    else:
                        break
                return indent
        
        # Default to 4 spaces
        return '    '
    
    def _get_indent_from_line(self, content: str, position: int) -> str:
        """Get indentation from a specific position in the content.
        
        Args:
            content: File content
            position: Character position
            
        Returns:
            Indentation string
        """
        # Find the start of the line
        line_start = content.rfind('\n', 0, position) + 1
        line_end = content.find('\n', position)
        if line_end == -1:
            line_end = len(content)
        
        line = content[line_start:line_end]
        
        indent = ''
        for char in line:
            if char in [' ', '\t']:
                indent += char
            else:
                break
        
        return indent
