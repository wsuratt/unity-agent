"""Modifies Unity scene files - actual YAML modification."""

import random
import yaml
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple


class SceneModifierV2:
    """Modifies Unity scene files by parsing and manipulating YAML."""
    
    def __init__(self, project_root: Path):
        """Initialize scene modifier.
        
        Args:
            project_root: Path to Unity project root
        """
        self.project_root = Path(project_root)
        self.scenes_path = self.project_root / "Assets" / "Scenes"
        self.scripts_path = self.project_root / "Assets" / "Scripts"
    
    def apply_modifications(self, modifications: List[Dict], generation_data: Dict) -> None:
        """Apply modifications to the default scene.
        
        Args:
            modifications: List of modification dicts from LLM
            generation_data: Full generation data
        """
        scene_path = self.find_default_scene()
        if not scene_path:
            self._create_fallback_notes(modifications, generation_data)
            return
        
        # Check if any modifications require scripts that don't have .meta files yet
        needs_unity_import = False
        for mod in modifications:
            if mod.get('action') in ['add_gameobject', 'add_component']:
                components = mod.get('components', []) if mod.get('action') == 'add_gameobject' else [mod]
                for comp in components:
                    if comp.get('type') == 'MonoBehaviour' or comp.get('script'):
                        script_name = comp.get('script')
                        if script_name and not self._get_script_guid(script_name):
                            needs_unity_import = True
                            print(f"\n⚠️  Warning: Script '{script_name}' doesn't have a .meta file yet.")
        
        if needs_unity_import:
            print("\n❌ Cannot modify scene: Unity needs to import the new scripts first.")
            print("   Please open Unity, wait for it to import the scripts, then run:")
            print("   unity-agent generate \"add the scripts to the scene\"")
            print("\n   Or manually drag the scripts onto the GameObject in Unity.")
            return
        
        # Read scene file
        scene_content = scene_path.read_text()
        
        # Parse scene into documents
        documents = self._parse_scene(scene_content)
        
        # Track changes
        modified = False
        
        for mod in modifications:
            action = mod.get('action')
            
            if action == 'add_gameobject':
                self._add_gameobject(documents, mod)
                modified = True
            elif action == 'add_component':
                self._add_component(documents, mod)
                modified = True
            elif action == 'modify_component':
                self._modify_component(documents, mod)
                modified = True
        
        if modified:
            # Write back to scene
            new_content = self._serialize_scene(documents)
            scene_path.write_text(new_content)
    
    def _parse_scene(self, content: str) -> List[Dict]:
        """Parse Unity scene YAML into separate documents.
        
        Returns:
            List of dicts, each with 'tag', 'anchor', and 'data'
        """
        documents = []
        current_doc = []
        
        for line in content.split('\n'):
            if line.startswith('---'):
                if current_doc:
                    documents.append('\n'.join(current_doc))
                current_doc = [line]
            else:
                current_doc.append(line)
        
        if current_doc:
            documents.append('\n'.join(current_doc))
        
        return documents
    
    def _serialize_scene(self, documents: List[str]) -> str:
        """Serialize documents back to scene file format.
        
        Args:
            documents: List of YAML document strings
            
        Returns:
            Complete scene file content
        """
        return '\n'.join(documents)
    
    def _find_gameobject_by_name(self, documents: List[str], name: str) -> Optional[Tuple[int, int]]:
        """Find GameObject by name in scene.
        
        Returns:
            Tuple of (document_index, file_id) or None
        """
        for idx, doc in enumerate(documents):
            if 'GameObject:' in doc and f'm_Name: {name}' in doc:
                # Extract fileID from anchor
                match = re.search(r'--- !u!\d+ &(\d+)', doc)
                if match:
                    file_id = int(match.group(1))
                    return (idx, file_id)
        return None
    
    def _generate_file_id(self) -> int:
        """Generate a unique Unity FileID."""
        return random.randint(100000000, 999999999)
    
    def _get_script_guid(self, script_name: str) -> Optional[str]:
        """Get GUID for a script file.
        
        Args:
            script_name: Name of script (e.g., "PlayerMovement.cs")
            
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
            print(f"Found GUID for {script_name}: {guid}")
            return guid
        
        print(f"Warning: Could not extract GUID from {meta_path}")
        return None
    
    def _add_gameobject(self, documents: List[str], mod: Dict) -> None:
        """Add a new GameObject to the scene.
        
        Args:
            documents: Scene documents list
            mod: Modification dict with GameObject details
        """
        name = mod.get('name', 'GameObject')
        position = mod.get('position', {'x': 0, 'y': 0, 'z': 0})
        components = mod.get('components', [])
        
        # Generate IDs
        game_object_id = self._generate_file_id()
        transform_id = self._generate_file_id()
        
        component_ids = [transform_id]
        for _ in components:
            component_ids.append(self._generate_file_id())
        
        # Create GameObject document
        go_lines = [
            f"--- !u!1 &{game_object_id}",
            "GameObject:",
            "  m_ObjectHideFlags: 0",
            "  m_CorrespondingSourceObject: {fileID: 0}",
            "  m_PrefabInstance: {fileID: 0}",
            "  m_PrefabAsset: {fileID: 0}",
            "  serializedVersion: 6",
            "  m_Component:",
        ]
        
        for comp_id in component_ids:
            go_lines.append(f"  - component: {{fileID: {comp_id}}}")
        
        go_lines.extend([
            "  m_Layer: 0",
            f"  m_Name: {name}",
            "  m_TagString: Untagged",
            "  m_Icon: {fileID: 0}",
            "  m_NavMeshLayer: 0",
            "  m_StaticEditorFlags: 0",
            "  m_IsActive: 1",
        ])
        
        documents.append('\n'.join(go_lines))
        
        # Create Transform component
        transform_lines = [
            f"--- !u!4 &{transform_id}",
            "Transform:",
            "  m_ObjectHideFlags: 0",
            "  m_CorrespondingSourceObject: {fileID: 0}",
            "  m_PrefabInstance: {fileID: 0}",
            "  m_PrefabAsset: {fileID: 0}",
            f"  m_GameObject: {{fileID: {game_object_id}}}",
            "  serializedVersion: 2",
            "  m_LocalRotation: {x: 0, y: 0, z: 0, w: 1}",
            f"  m_LocalPosition: {{x: {position['x']}, y: {position['y']}, z: {position['z']}}}",
            "  m_LocalScale: {x: 1, y: 1, z: 1}",
            "  m_ConstrainProportionsScale: 0",
            "  m_Children: []",
            "  m_Father: {fileID: 0}",
            "  m_LocalEulerAnglesHint: {x: 0, y: 0, z: 0}",
        ]
        
        documents.append('\n'.join(transform_lines))
        
        # Create component documents
        for i, component in enumerate(components):
            comp_id = component_ids[i + 1]  # Skip transform
            comp_type = component.get('type')
            
            if comp_type == 'MonoBehaviour':
                script_name = component.get('script')
                guid = self._get_script_guid(script_name)
                
                comp_lines = [
                    f"--- !u!114 &{comp_id}",
                    "MonoBehaviour:",
                    "  m_ObjectHideFlags: 0",
                    "  m_CorrespondingSourceObject: {fileID: 0}",
                    "  m_PrefabInstance: {fileID: 0}",
                    "  m_PrefabAsset: {fileID: 0}",
                    f"  m_GameObject: {{fileID: {game_object_id}}}",
                    "  m_Enabled: 1",
                    "  m_EditorHideFlags: 0",
                    f"  m_Script: {{fileID: 11500000, guid: {guid}, type: 3}}" if guid else "  m_Script: {fileID: 0}",
                    "  m_Name: ",
                    "  m_EditorClassIdentifier: ",
                ]
                
                # Add serialized fields
                fields = component.get('fields', {})
                for key, value in fields.items():
                    if isinstance(value, bool):
                        comp_lines.append(f"  {key}: {1 if value else 0}")
                    elif isinstance(value, (int, float)):
                        comp_lines.append(f"  {key}: {value}")
                    elif isinstance(value, str):
                        comp_lines.append(f"  {key}: {value}")
                    elif isinstance(value, dict) and 'x' in value and 'y' in value:
                        comp_lines.append(f"  {key}: {{x: {value['x']}, y: {value['y']}}}") 
                
                documents.append('\n'.join(comp_lines))
            
            elif comp_type == 'SpriteRenderer':
                sprite_name = component.get('sprite', '')
                
                comp_lines = [
                    f"--- !u!212 &{comp_id}",
                    "SpriteRenderer:",
                    "  m_ObjectHideFlags: 0",
                    "  m_CorrespondingSourceObject: {fileID: 0}",
                    "  m_PrefabInstance: {fileID: 0}",
                    "  m_PrefabAsset: {fileID: 0}",
                    f"  m_GameObject: {{fileID: {game_object_id}}}",
                    "  m_Enabled: 1",
                    "  m_CastShadows: 0",
                    "  m_ReceiveShadows: 0",
                    "  m_DynamicOccludee: 1",
                    "  m_StaticShadowCaster: 0",
                    "  m_MotionVectors: 1",
                    "  m_LightProbeUsage: 1",
                    "  m_ReflectionProbeUsage: 1",
                    "  m_RayTracingMode: 0",
                    "  m_RayTraceProcedural: 0",
                    "  m_RenderingLayerMask: 1",
                    "  m_RendererPriority: 0",
                    "  m_Materials:",
                    "  - {fileID: 10754, guid: 0000000000000000f000000000000000, type: 0}",
                    "  m_StaticBatchInfo:",
                    "    firstSubMesh: 0",
                    "    subMeshCount: 0",
                    "  m_StaticBatchRoot: {fileID: 0}",
                    "  m_ProbeAnchor: {fileID: 0}",
                    "  m_LightProbeVolumeOverride: {fileID: 0}",
                    "  m_ScaleInLightmap: 1",
                    "  m_ReceiveGI: 1",
                    "  m_PreserveUVs: 0",
                    "  m_IgnoreNormalsForChartDetection: 0",
                    "  m_ImportantGI: 0",
                    "  m_StitchLightmapSeams: 1",
                    "  m_SelectedEditorRenderState: 0",
                    "  m_MinimumChartSize: 4",
                    "  m_AutoUVMaxDistance: 0.5",
                    "  m_AutoUVMaxAngle: 89",
                    "  m_LightmapParameters: {fileID: 0}",
                    "  m_SortingLayerID: 0",
                    "  m_SortingLayer: 0",
                    "  m_SortingOrder: 0",
                    "  m_Sprite: {fileID: 0}",  # TODO: Look up sprite GUID
                    "  m_Color: {r: 1, g: 1, b: 1, a: 1}",
                    "  m_FlipX: 0",
                    "  m_FlipY: 0",
                    "  m_DrawMode: 0",
                    "  m_Size: {x: 1, y: 1}",
                    "  m_AdaptiveModeThreshold: 0.5",
                    "  m_SpriteTileMode: 0",
                    "  m_WasSpriteAssigned: 0",
                    "  m_MaskInteraction: 0",
                    "  m_SpriteSortPoint: 0",
                ]
                
                documents.append('\n'.join(comp_lines))
        
        # Update scene root transforms
        self._update_scene_root(documents, game_object_id)
    
    def _add_component(self, documents: List[str], mod: Dict) -> None:
        """Add a component to an existing GameObject.
        
        Args:
            documents: Scene documents
            mod: Modification with target GameObject name and component details
        """
        target_name = mod.get('gameobject')
        result = self._find_gameobject_by_name(documents, target_name)
        
        if not result:
            return
        
        doc_idx, game_object_id = result
        script_name = mod.get('script')
        fields = mod.get('fields', {})
        
        # Add component reference to GameObject
        component_id = self._generate_file_id()
        go_doc = documents[doc_idx]
        
        # Find m_Component section and add new component
        lines = go_doc.split('\n')
        for i, line in enumerate(lines):
            if line.strip() == 'm_Component:':
                # Find last component line
                j = i + 1
                while j < len(lines) and lines[j].startswith('  - component:'):
                    j += 1
                lines.insert(j, f"  - component: {{fileID: {component_id}}}")
                break
        
        documents[doc_idx] = '\n'.join(lines)
        
        # Create MonoBehaviour document
        guid = self._get_script_guid(script_name)
        
        comp_lines = [
            f"--- !u!114 &{component_id}",
            "MonoBehaviour:",
            "  m_ObjectHideFlags: 0",
            "  m_CorrespondingSourceObject: {fileID: 0}",
            "  m_PrefabInstance: {fileID: 0}",
            "  m_PrefabAsset: {fileID: 0}",
            f"  m_GameObject: {{fileID: {game_object_id}}}",
            "  m_Enabled: 1",
            "  m_EditorHideFlags: 0",
            f"  m_Script: {{fileID: 11500000, guid: {guid}, type: 3}}" if guid else "  m_Script: {fileID: 0}",
            "  m_Name: ",
            "  m_EditorClassIdentifier: ",
        ]
        
        # Add fields
        for key, value in fields.items():
            if isinstance(value, bool):
                comp_lines.append(f"  {key}: {1 if value else 0}")
            elif isinstance(value, (int, float)):
                comp_lines.append(f"  {key}: {value}")
            elif isinstance(value, str):
                comp_lines.append(f"  {key}: {value}")
            elif isinstance(value, dict) and 'x' in value:
                if 'z' in value:
                    comp_lines.append(f"  {key}: {{x: {value['x']}, y: {value['y']}, z: {value['z']}}}")
                else:
                    comp_lines.append(f"  {key}: {{x: {value['x']}, y: {value['y']}}}")
        
        documents.append('\n'.join(comp_lines))
    
    def _modify_component(self, documents: List[str], mod: Dict) -> None:
        """Modify an existing component on a GameObject."""
        # TODO: Implement if needed
        pass
    
    def _update_scene_root(self, documents: List[str], new_object_id: int) -> None:
        """Update scene root objects list to include new GameObject.
        
        Args:
            documents: Scene documents
            new_object_id: FileID of new GameObject to add to root
        """
        for idx, doc in enumerate(documents):
            if '--- !u!29' in doc and 'm_RootOrder:' in doc:
                # This is a scene settings document
                # Add to root objects if there's a section for it
                pass
    
    def _create_fallback_notes(self, modifications: List[Dict], generation_data: Dict) -> None:
        """Create notes file as fallback if scene modification fails."""
        note_path = self.project_root / "UNITY_AGENT_NOTES.txt"
        
        lines = [
            "Unity Agent - Scene Modifications",
            "=" * 50,
            "",
            "Could not automatically modify scene. Please apply manually:",
            ""
        ]
        
        for mod in modifications:
            action = mod.get('action')
            if action == 'add_gameobject':
                lines.append(f"• Create GameObject: {mod.get('name')}")
                for comp in mod.get('components', []):
                    lines.append(f"  - Add component: {comp.get('type')} ({comp.get('script', '')})")
            elif action == 'add_component':
                lines.append(f"• Add {mod.get('script')} to {mod.get('gameobject')}")
        
        note_path.write_text('\n'.join(lines))
    
    def find_default_scene(self) -> Optional[Path]:
        """Find the default scene file.
        
        Returns:
            Path to default scene or None
        """
        if not self.scenes_path.exists():
            return None
        
        # Look for common scene names
        common_names = ['SampleScene', 'MainScene', 'Main', 'Scene']
        
        for name in common_names:
            scene_path = self.scenes_path / f"{name}.unity"
            if scene_path.exists():
                return scene_path
        
        # Return first scene found
        scenes = list(self.scenes_path.glob("*.unity"))
        if scenes:
            return scenes[0]
        
        return None
