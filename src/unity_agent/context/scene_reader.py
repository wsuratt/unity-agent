"""Reads and parses Unity scene files."""

import re
from pathlib import Path
from typing import Dict, List, Optional

import yaml


class SceneReader:
    """Reads Unity scene files (YAML format)."""
    
    def read_scene(self, scene_path: Path) -> Optional[Dict]:
        """Read and parse a Unity scene file.
        
        Args:
            scene_path: Path to .unity scene file
            
        Returns:
            Dictionary containing scene data or None if parsing fails
        """
        if not scene_path.exists():
            return None
        
        try:
            content = scene_path.read_text()
            
            # Unity scene files are multi-document YAML with special tags
            # We'll do basic parsing to extract GameObject information
            
            game_objects = self._extract_game_objects(content)
            
            return {
                "name": scene_path.stem,
                "path": str(scene_path),
                "game_objects": game_objects,
            }
        
        except Exception as e:
            print(f"Warning: Failed to parse scene {scene_path}: {e}")
            return None
    
    def _extract_game_objects(self, content: str) -> List[Dict]:
        """Extract GameObject information from scene YAML.
        
        Args:
            content: Scene file content
            
        Returns:
            List of GameObject metadata dictionaries
        """
        game_objects = []
        
        # Split by document separator
        documents = content.split('--- !u!')
        
        for doc in documents:
            if not doc.strip():
                continue
            
            # Look for GameObject documents (type 1)
            if doc.startswith('1 '):
                # Extract GameObject name
                name_match = re.search(r'm_Name:\s*(.+)', doc)
                if name_match:
                    name = name_match.group(1).strip()
                    
                    # Extract layer
                    layer_match = re.search(r'm_Layer:\s*(\d+)', doc)
                    layer = int(layer_match.group(1)) if layer_match else 0
                    
                    # Extract tag
                    tag_match = re.search(r'm_TagString:\s*(.+)', doc)
                    tag = tag_match.group(1).strip() if tag_match else "Untagged"
                    
                    game_objects.append({
                        "name": name,
                        "layer": layer,
                        "tag": tag,
                    })
        
        return game_objects
    
    def find_game_object(self, scene_path: Path, object_name: str) -> Optional[Dict]:
        """Find a specific GameObject in a scene.
        
        Args:
            scene_path: Path to scene file
            object_name: Name of GameObject to find
            
        Returns:
            GameObject metadata dictionary or None
        """
        scene_data = self.read_scene(scene_path)
        if not scene_data:
            return None
        
        for obj in scene_data.get("game_objects", []):
            if obj["name"] == object_name:
                return obj
        
        return None
