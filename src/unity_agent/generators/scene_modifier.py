"""Modifies Unity scene files."""

from pathlib import Path
from typing import Dict, List


class SceneModifier:
    """Modifies Unity scene files."""
    
    def __init__(self, project_root: Path):
        """Initialize scene modifier.
        
        Args:
            project_root: Path to Unity project root
        """
        self.project_root = Path(project_root)
        self.scenes_path = self.project_root / "Assets" / "Scenes"
    
    def apply_modifications(self, modifications: List[str], generation_data: Dict) -> None:
        """Apply modifications to the default scene.
        
        Args:
            modifications: List of modification descriptions
            generation_data: Full generation data from LLM
        """
        # For MVP, we'll just create a note file about what needs to be done manually
        # Full scene modification is complex and can be added in future phases
        
        note_path = self.project_root / "UNITY_AGENT_NOTES.txt"
        
        lines = [
            "Unity Agent - Manual Setup Instructions",
            "=" * 50,
            "",
            "The following modifications need to be applied in Unity Editor:",
            ""
        ]
        
        for i, mod in enumerate(modifications, 1):
            lines.append(f"{i}. {mod}")
        
        lines.extend([
            "",
            "Generated Scripts:",
        ])
        
        scripts = generation_data.get('scripts', [])
        for script in scripts:
            filename = script.get('filename', 'Unknown')
            attach_to = script.get('attach_to', 'N/A')
            lines.append(f"  - {filename}")
            if attach_to and attach_to != "null":
                lines.append(f"    Attach to: {attach_to}")
        
        lines.extend([
            "",
            "Generated Prefabs:",
        ])
        
        prefabs = generation_data.get('prefabs', [])
        for prefab in prefabs:
            name = prefab.get('name', 'Unknown')
            lines.append(f"  - {name}.prefab")
        
        lines.extend([
            "",
            "After opening your Unity project:",
            "1. Check that all scripts compile without errors",
            "2. Drag scripts onto appropriate GameObjects",
            "3. Set up any Inspector values as needed",
            "4. Test the new mechanics in Play mode",
            "",
            "Note: This file can be deleted after setup is complete.",
        ])
        
        note_path.write_text('\n'.join(lines))
    
    def find_default_scene(self) -> Path:
        """Find the default scene file.
        
        Returns:
            Path to default scene or None
        """
        if not self.scenes_path.exists():
            return None
        
        # Look for common scene names
        common_names = ['MainScene', 'Main', 'SampleScene', 'Scene']
        
        for name in common_names:
            scene_path = self.scenes_path / f"{name}.unity"
            if scene_path.exists():
                return scene_path
        
        # Return first scene found
        scenes = list(self.scenes_path.glob("*.unity"))
        if scenes:
            return scenes[0]
        
        return None
