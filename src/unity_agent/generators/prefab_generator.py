"""Generates Unity prefab files."""

import random
import re
from pathlib import Path
from typing import Dict, List, Optional


class PrefabGenerator:
    """Generates Unity prefab files in YAML format."""
    
    def __init__(self, project_root: Path):
        """Initialize prefab generator.
        
        Args:
            project_root: Path to Unity project root
        """
        self.project_root = Path(project_root)
        self.prefabs_path = self.project_root / "Assets" / "Prefabs"
        self.scripts_path = self.project_root / "Assets" / "Scripts"
    
    def generate(self, prefab_data: Dict) -> Path:
        """Generate a prefab file.
        
        Args:
            prefab_data: Dictionary containing:
                - name: Prefab name
                - sprite: Sprite name to use
                - components: List of component dictionaries
                
        Returns:
            Path to created prefab file
        """
        name = prefab_data.get('name', 'NewPrefab')
        sprite = prefab_data.get('sprite')
        components = prefab_data.get('components', [])
        
        # Check if any components require scripts that don't have .meta files yet
        needs_unity_import = False
        missing_scripts = []
        
        for component in components:
            comp_type = component.get('type', 'Unknown')
            # Check if this is a custom script (not a built-in Unity component)
            if comp_type not in ['BoxCollider2D', 'CircleCollider2D', 'Rigidbody2D', 'SpriteRenderer']:
                if not self._get_script_guid(comp_type):
                    needs_unity_import = True
                    missing_scripts.append(comp_type)
        
        if needs_unity_import:
            print(f"\n⚠️  Warning: Cannot create prefab '{name}' - missing script .meta files:")
            for script in missing_scripts:
                print(f"    - {script}")
            print("\n❌ Unity needs to import the new scripts first.")
            print("   Please open Unity, wait for it to import the scripts, then run:")
            print(f"   unity-agent generate \"create the {name} prefab\"")
            print("\n   Or manually create the prefab in Unity and drag the scripts on.")
            raise ValueError(f"Cannot create prefab - scripts not imported: {', '.join(missing_scripts)}")
        
        # Ensure Prefabs directory exists
        self.prefabs_path.mkdir(parents=True, exist_ok=True)
        
        # Full path to prefab
        prefab_path = self.prefabs_path / f"{name}.prefab"
        
        # Check if file already exists
        if prefab_path.exists():
            base_name = name
            counter = 1
            while prefab_path.exists():
                prefab_path = self.prefabs_path / f"{base_name}_{counter}.prefab"
                counter += 1
        
        # Generate prefab YAML content
        yaml_content = self._generate_prefab_yaml(name, sprite, components)
        
        # Write prefab file
        prefab_path.write_text(yaml_content)
        
        return prefab_path
    
    def _generate_prefab_yaml(self, name: str, sprite: str, components: List[Dict]) -> str:
        """Generate Unity prefab YAML content.
        
        Args:
            name: GameObject name
            sprite: Sprite resource name
            components: List of component data
            
        Returns:
            YAML content string
        """
        # Generate unique FileIDs for Unity
        game_object_id = self._generate_file_id()
        transform_id = self._generate_file_id()
        sprite_renderer_id = self._generate_file_id()
        
        # Start with header
        lines = [
            "%YAML 1.1",
            "%TAG !u! tag:unity3d.com,2011:",
            f"--- !u!1 &{game_object_id}",
            "GameObject:",
            "  m_ObjectHideFlags: 0",
            "  m_CorrespondingSourceObject: {fileID: 0}",
            "  m_PrefabInstance: {fileID: 0}",
            "  m_PrefabAsset: {fileID: 0}",
            "  serializedVersion: 6",
            "  m_Component:",
            f"  - component: {{fileID: {transform_id}}}",
            f"  - component: {{fileID: {sprite_renderer_id}}}",
        ]
        
        # Add component references
        component_ids = []
        for _ in components:
            comp_id = self._generate_file_id()
            component_ids.append(comp_id)
            lines.append(f"  - component: {{fileID: {comp_id}}}")
        
        # GameObject properties
        lines.extend([
            "  m_Layer: 0",
            f"  m_Name: {name}",
            "  m_TagString: Untagged",
            "  m_Icon: {fileID: 0}",
            "  m_NavMeshLayer: 0",
            "  m_StaticEditorFlags: 0",
            "  m_IsActive: 1",
        ])
        
        # Transform component
        lines.extend([
            f"--- !u!4 &{transform_id}",
            "Transform:",
            "  m_ObjectHideFlags: 0",
            "  m_CorrespondingSourceObject: {fileID: 0}",
            "  m_PrefabInstance: {fileID: 0}",
            "  m_PrefabAsset: {fileID: 0}",
            f"  m_GameObject: {{fileID: {game_object_id}}}",
            "  m_LocalRotation: {x: 0, y: 0, z: 0, w: 1}",
            "  m_LocalPosition: {x: 0, y: 0, z: 0}",
            "  m_LocalScale: {x: 1, y: 1, z: 1}",
            "  m_Children: []",
            "  m_Father: {fileID: 0}",
            "  m_RootOrder: 0",
            "  m_LocalEulerAnglesHint: {x: 0, y: 0, z: 0}",
        ])
        
        # SpriteRenderer component (if sprite provided)
        if sprite:
            lines.extend([
                f"--- !u!212 &{sprite_renderer_id}",
                "SpriteRenderer:",
                "  m_ObjectHideFlags: 0",
                "  m_CorrespondingSourceObject: {fileID: 0}",
                "  m_PrefabInstance: {fileID: 0}",
                "  m_PrefabAsset: {fileID: 0}",
                f"  m_GameObject: {{fileID: {game_object_id}}}",
                "  m_Enabled: 1",
                "  m_CastShadows: 0",
                "  m_ReceiveShadows: 0",
                "  m_Materials:",
                "  - {fileID: 10754, guid: 0000000000000000f000000000000000, type: 0}",
                "  m_StaticBatchInfo:",
                "    firstSubMesh: 0",
                "    subMeshCount: 0",
                "  m_StaticBatchRoot: {fileID: 0}",
                "  m_ProbeAnchor: {fileID: 0}",
                "  m_LightProbeVolumeOverride: {fileID: 0}",
                "  m_ScaleInLightmap: 1",
                "  m_SortingLayerID: 0",
                "  m_SortingLayer: 0",
                "  m_SortingOrder: 0",
                "  m_Sprite: {fileID: 0}",
                "  m_Color: {r: 1, g: 1, b: 1, a: 1}",
                "  m_FlipX: 0",
                "  m_FlipY: 0",
                "  m_DrawMode: 0",
            ])
        
        # Add additional components
        for i, component in enumerate(components):
            comp_type = component.get('type', 'Unknown')
            settings = component.get('settings', {})
            comp_id = component_ids[i]
            
            # Generate component YAML based on type
            if comp_type == "BoxCollider2D":
                lines.extend(self._generate_box_collider_2d(comp_id, game_object_id, settings))
            elif comp_type == "CircleCollider2D":
                lines.extend(self._generate_circle_collider_2d(comp_id, game_object_id, settings))
            elif comp_type == "Rigidbody2D":
                lines.extend(self._generate_rigidbody_2d(comp_id, game_object_id, settings))
            else:
                # Custom MonoBehaviour component
                lines.extend(self._generate_mono_behaviour(comp_id, game_object_id, comp_type, settings))
        
        return '\n'.join(lines)
    
    def _generate_file_id(self) -> int:
        """Generate a unique FileID for Unity YAML.
        
        Returns:
            Random 10-digit integer
        """
        return random.randint(1000000000, 9999999999)
    
    def _get_script_guid(self, script_name: str) -> Optional[str]:
        """Get GUID for a script file.
        
        Args:
            script_name: Name of script (e.g., "PlayerMovement.cs" or "PlayerMovement")
            
        Returns:
            GUID string or None
        """
        # Ensure .cs extension
        if not script_name.endswith('.cs'):
            script_name += '.cs'
            
        script_path = self.scripts_path / script_name
        meta_path = Path(str(script_path) + ".meta")
        
        if not script_path.exists():
            print(f"Warning: Script not found: {script_path}")
            return None
        
        if not meta_path.exists():
            print(f"Warning: .meta file not found for {script_name}. Unity needs to generate it first.")
            return None
            
        meta_content = meta_path.read_text()
        match = re.search(r'guid: ([a-f0-9]+)', meta_content)
        if match:
            guid = match.group(1)
            return guid
        
        print(f"Warning: Could not extract GUID from {meta_path}")
        return None
    
    def _generate_box_collider_2d(self, file_id: int, game_object_id: int, settings: Dict) -> List[str]:
        """Generate BoxCollider2D component YAML."""
        size = settings.get('size', [1, 1])
        offset = settings.get('offset', [0, 0])
        is_trigger = settings.get('isTrigger', False)
        
        return [
            f"--- !u!61 &{file_id}",
            "BoxCollider2D:",
            "  m_ObjectHideFlags: 0",
            "  m_CorrespondingSourceObject: {fileID: 0}",
            "  m_PrefabInstance: {fileID: 0}",
            "  m_PrefabAsset: {fileID: 0}",
            f"  m_GameObject: {{fileID: {game_object_id}}}",
            "  m_Enabled: 1",
            "  m_Density: 1",
            "  m_Material: {fileID: 0}",
            f"  m_IsTrigger: {1 if is_trigger else 0}",
            "  m_UsedByEffector: 0",
            "  m_UsedByComposite: 0",
            f"  m_Offset: {{x: {offset[0]}, y: {offset[1]}}}",
            "  m_SpriteTilingProperty:",
            "    border: {x: 0, y: 0, z: 0, w: 0}",
            "    pivot: {x: 0.5, y: 0.5}",
            "    oldSize: {x: 1, y: 1}",
            "  m_AutoTiling: 0",
            f"  m_Size: {{x: {size[0]}, y: {size[1]}}}",
            "  m_EdgeRadius: 0",
        ]
    
    def _generate_circle_collider_2d(self, file_id: int, game_object_id: int, settings: Dict) -> List[str]:
        """Generate CircleCollider2D component YAML."""
        radius = settings.get('radius', 0.5)
        offset = settings.get('offset', [0, 0])
        is_trigger = settings.get('isTrigger', False)
        
        return [
            f"--- !u!58 &{file_id}",
            "CircleCollider2D:",
            "  m_ObjectHideFlags: 0",
            "  m_CorrespondingSourceObject: {fileID: 0}",
            "  m_PrefabInstance: {fileID: 0}",
            "  m_PrefabAsset: {fileID: 0}",
            f"  m_GameObject: {{fileID: {game_object_id}}}",
            "  m_Enabled: 1",
            "  m_Density: 1",
            "  m_Material: {fileID: 0}",
            f"  m_IsTrigger: {1 if is_trigger else 0}",
            "  m_UsedByEffector: 0",
            "  m_UsedByComposite: 0",
            f"  m_Offset: {{x: {offset[0]}, y: {offset[1]}}}",
            f"  m_Radius: {radius}",
        ]
    
    def _generate_rigidbody_2d(self, file_id: int, game_object_id: int, settings: Dict) -> List[str]:
        """Generate Rigidbody2D component YAML."""
        gravity_scale = settings.get('gravityScale', 1)
        body_type = settings.get('bodyType', 'Dynamic')
        
        # Map body type to Unity enum
        body_type_map = {'Dynamic': 0, 'Kinematic': 1, 'Static': 2}
        body_type_value = body_type_map.get(body_type, 0)
        
        return [
            f"--- !u!50 &{file_id}",
            "Rigidbody2D:",
            "  serializedVersion: 4",
            "  m_ObjectHideFlags: 0",
            "  m_CorrespondingSourceObject: {fileID: 0}",
            "  m_PrefabInstance: {fileID: 0}",
            "  m_PrefabAsset: {fileID: 0}",
            f"  m_GameObject: {{fileID: {game_object_id}}}",
            f"  m_BodyType: {body_type_value}",
            "  m_Simulated: 1",
            "  m_UseFullKinematicContacts: 0",
            "  m_UseAutoMass: 0",
            "  m_Mass: 1",
            "  m_LinearDrag: 0",
            "  m_AngularDrag: 0.05",
            f"  m_GravityScale: {gravity_scale}",
            "  m_Material: {fileID: 0}",
            "  m_Interpolate: 0",
            "  m_SleepingMode: 1",
            "  m_CollisionDetection: 0",
            "  m_Constraints: 0",
        ]
    
    def _generate_mono_behaviour(self, file_id: int, game_object_id: int, script_name: str, settings: Dict) -> List[str]:
        """Generate MonoBehaviour component YAML."""
        # Get GUID for the script
        guid = self._get_script_guid(script_name)
        
        if not guid:
            # Skip this component if we can't find the GUID
            print(f"Warning: Cannot add {script_name} to prefab - script not found or no .meta file")
            return []
        
        lines = [
            f"--- !u!114 &{file_id}",
            "MonoBehaviour:",
            "  m_ObjectHideFlags: 0",
            "  m_CorrespondingSourceObject: {fileID: 0}",
            "  m_PrefabInstance: {fileID: 0}",
            "  m_PrefabAsset: {fileID: 0}",
            f"  m_GameObject: {{fileID: {game_object_id}}}",
            "  m_Enabled: 1",
            "  m_EditorHideFlags: 0",
            f"  m_Script: {{fileID: 11500000, guid: {guid}, type: 3}}",
            "  m_Name: ",
            "  m_EditorClassIdentifier: ",
        ]
        
        # Add serialized fields
        for key, value in settings.items():
            if isinstance(value, bool):
                lines.append(f"  {key}: {1 if value else 0}")
            elif isinstance(value, (int, float)):
                lines.append(f"  {key}: {value}")
            elif isinstance(value, str):
                lines.append(f"  {key}: {value}")
            elif isinstance(value, list) and len(value) == 2:
                lines.append(f"  {key}: {{x: {value[0]}, y: {value[1]}}}")
            else:
                lines.append(f"  {key}: {value}")
        
        return lines
