"""Detects Unity assets like sprites and prefabs."""

from pathlib import Path
from typing import Dict, List


class AssetDetector:
    """Detects and catalogs Unity assets."""
    
    def __init__(self, assets_path: Path):
        """Initialize asset detector.
        
        Args:
            assets_path: Path to Unity Assets directory
        """
        self.assets_path = Path(assets_path)
        
        # Supported image formats
        self.sprite_extensions = {'.png', '.jpg', '.jpeg', '.tga', '.psd', '.bmp', '.gif'}
    
    def find_sprites(self) -> List[Dict]:
        """Find all sprite/image files in Assets directory.
        
        Returns:
            List of sprite metadata dictionaries
        """
        sprites = []
        
        if not self.assets_path.exists():
            return sprites
        
        for sprite_file in self.assets_path.rglob("*"):
            if sprite_file.suffix.lower() in self.sprite_extensions:
                sprites.append({
                    "name": sprite_file.stem,
                    "path": str(sprite_file.relative_to(self.assets_path)),
                    "full_path": str(sprite_file),
                    "extension": sprite_file.suffix,
                })
        
        return sprites
    
    def find_prefabs(self) -> List[Dict]:
        """Find all prefab files in Assets directory.
        
        Returns:
            List of prefab metadata dictionaries
        """
        prefabs = []
        
        if not self.assets_path.exists():
            return prefabs
        
        for prefab_file in self.assets_path.rglob("*.prefab"):
            prefabs.append({
                "name": prefab_file.stem,
                "path": str(prefab_file.relative_to(self.assets_path)),
                "full_path": str(prefab_file),
            })
        
        return prefabs
    
    def find_audio(self) -> List[Dict]:
        """Find all audio files in Assets directory.
        
        Returns:
            List of audio file metadata dictionaries
        """
        audio_extensions = {'.mp3', '.wav', '.ogg', '.aiff'}
        audio_files = []
        
        if not self.assets_path.exists():
            return audio_files
        
        for audio_file in self.assets_path.rglob("*"):
            if audio_file.suffix.lower() in audio_extensions:
                audio_files.append({
                    "name": audio_file.stem,
                    "path": str(audio_file.relative_to(self.assets_path)),
                    "full_path": str(audio_file),
                    "extension": audio_file.suffix,
                })
        
        return audio_files
    
    def get_sprite_by_name(self, name: str) -> Dict:
        """Find a sprite by name.
        
        Args:
            name: Sprite name (without extension)
            
        Returns:
            Sprite metadata dictionary or None
        """
        sprites = self.find_sprites()
        for sprite in sprites:
            if sprite["name"] == name:
                return sprite
        return None
