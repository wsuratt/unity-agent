"""Analyzes Unity project structure and contents."""

import re
from pathlib import Path
from typing import Dict, List, Optional

import yaml

from unity_agent.context.script_parser import ScriptParser
from unity_agent.context.asset_detector import AssetDetector
from unity_agent.context.scene_reader import SceneReader


class UnityProject:
    """Represents and analyzes a Unity project."""
    
    def __init__(self, project_root: Path):
        """Initialize Unity project analyzer.
        
        Args:
            project_root: Path to Unity project root directory
        """
        self.root = Path(project_root)
        self.assets_path = self.root / "Assets"
        self.project_settings_path = self.root / "ProjectSettings"
        
        self.scenes: List[str] = []
        self.scripts: List[Dict] = []
        self.sprites: List[Dict] = []
        self.prefabs: List[Dict] = []
        self.unity_version: Optional[str] = None
        self.project_name: Optional[str] = None
        self.platform: str = 'desktop'  # Default platform
        
        # Initialize component analyzers
        self.script_parser = ScriptParser()
        self.asset_detector = AssetDetector(self.assets_path)
        self.scene_reader = SceneReader()
    
    def scan(self) -> Dict:
        """Scan Unity project and return comprehensive context.
        
        Returns:
            Dictionary containing project information:
            - unity_version: Unity version string
            - project_name: Project name
            - scenes: List of scene names
            - scripts: List of script metadata dicts
            - sprites: List of sprite metadata dicts
            - prefabs: List of prefab metadata dicts
        """
        # Detect Unity version
        self.unity_version = self._detect_unity_version()
        
        # Detect project name
        self.project_name = self._detect_project_name()
        
        # Find all assets
        self.scripts = self._find_scripts()
        self.sprites = self.asset_detector.find_sprites()
        self.prefabs = self.asset_detector.find_prefabs()
        self.scenes = self._find_scenes()
        
        return {
            "unity_version": self.unity_version,
            "project_name": self.project_name,
            "scenes": self.scenes,
            "scripts": self.scripts,
            "sprites": self.sprites,
            "prefabs": self.prefabs,
        }
    
    def _detect_unity_version(self) -> str:
        """Detect Unity version from ProjectVersion.txt.
        
        Returns:
            Unity version string or 'Unknown'
        """
        version_file = self.project_settings_path / "ProjectVersion.txt"
        if not version_file.exists():
            return "Unknown"
        
        try:
            content = version_file.read_text()
            # Format: m_EditorVersion: 2022.3.10f1
            match = re.search(r'm_EditorVersion:\s*(.+)', content)
            if match:
                return match.group(1).strip()
        except Exception:
            pass
        
        return "Unknown"
    
    def _detect_project_name(self) -> str:
        """Detect project name from ProjectSettings.asset.
        
        Returns:
            Project name or 'Unknown'
        """
        settings_file = self.project_settings_path / "ProjectSettings.asset"
        if not settings_file.exists():
            return "Unknown"
        
        try:
            content = settings_file.read_text()
            # Look for productName field
            match = re.search(r'productName:\s*(.+)', content)
            if match:
                return match.group(1).strip()
        except Exception:
            pass
        
        # Fallback to directory name
        return self.root.name
    
    def _find_scripts(self) -> List[Dict]:
        """Find and parse all C# scripts in Assets directory.
        
        Returns:
            List of script metadata dictionaries
        """
        scripts = []
        
        if not self.assets_path.exists():
            return scripts
        
        # Find all .cs files
        for cs_file in self.assets_path.rglob("*.cs"):
            try:
                metadata = self.script_parser.parse(cs_file)
                if metadata:
                    scripts.append(metadata)
            except Exception as e:
                # Skip files that can't be parsed
                print(f"Warning: Failed to parse {cs_file}: {e}")
                continue
        
        return scripts
    
    def _find_scenes(self) -> List[str]:
        """Find all Unity scene files.
        
        Returns:
            List of scene names (without .unity extension)
        """
        scenes = []
        
        if not self.assets_path.exists():
            return scenes
        
        for scene_file in self.assets_path.rglob("*.unity"):
            scene_name = scene_file.stem
            scenes.append(scene_name)
        
        return scenes
    
    def get_default_paths(self) -> Dict[str, Path]:
        """Get default paths for common Unity directories.
        
        Returns:
            Dictionary mapping directory types to paths
        """
        return {
            "scripts": self.assets_path / "Scripts",
            "prefabs": self.assets_path / "Prefabs",
            "sprites": self.assets_path / "Sprites",
            "scenes": self.assets_path / "Scenes",
        }
    
    def save_config(self, config_path: Path) -> None:
        """Save project configuration to YAML file.
        
        Args:
            config_path: Path to save config file
        """
        default_paths = self.get_default_paths()
        
        config = {
            "unity_version": self.unity_version,
            "project_name": self.project_name,
            "platform": self.platform,
            "scripts_path": str(default_paths["scripts"].relative_to(self.root)),
            "prefabs_path": str(default_paths["prefabs"].relative_to(self.root)),
            "sprites_path": str(default_paths["sprites"].relative_to(self.root)),
            "scenes_path": str(default_paths["scenes"].relative_to(self.root)),
            "default_scene": str(next(
                (self.assets_path / "Scenes" / f"{s}.unity").relative_to(self.root)
                for s in self.scenes
            )) if self.scenes else "Assets/Scenes/MainScene.unity",
            "llm": {
                "provider": "anthropic",
                "model": "claude-sonnet-4",
                "temperature": 0.7,
            }
        }
        
        config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(config_path, 'w') as f:
            yaml.dump(config, f, default_flow_style=False, sort_keys=False)
    
    def load_config(self, config_path: Path) -> Dict:
        """Load project configuration from YAML file.
        
        Args:
            config_path: Path to config file
            
        Returns:
            Configuration dictionary
        """
        if not config_path.exists():
            return {}
        
        with open(config_path, 'r') as f:
            return yaml.safe_load(f) or {}
