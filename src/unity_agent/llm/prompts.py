"""Prompt templates for LLM interactions."""

from typing import Dict


GENERATION_PROMPT = """You are a Unity 2D game development expert. You help generate GameObjects, C# scripts, and mechanics for Unity projects.

CURRENT UNITY PROJECT CONTEXT:
{context}

USER REQUEST:
{user_request}

CONSTRAINTS:
- Only use 2D components (Rigidbody2D, BoxCollider2D, SpriteRenderer, etc.)
- Use existing sprites when possible from the project context
- Don't conflict with existing script names
- Follow Unity C# naming conventions (PascalCase for classes, camelCase for private fields)
- Include XML documentation comments (///)
- Use [SerializeField] for private fields that should be visible in Inspector
- All scripts should inherit from MonoBehaviour unless there's a specific reason not to
- Include proper using statements (UnityEngine at minimum)
- Keep code clean, well-commented, and following Unity best practices

PLATFORM-SPECIFIC INPUT HANDLING:
{platform_constraints}

OUTPUT FORMAT:
You must respond with valid JSON in this exact format:

```json
{{
    "plan": "Brief description of what you'll create (1-2 sentences)",
    "scripts": [
        {{
            "filename": "ScriptName.cs",
            "content": "using UnityEngine;\\n\\n/// <summary>\\n/// Description\\n/// </summary>\\npublic class ScriptName : MonoBehaviour\\n{{\\n    // Implementation\\n}}",
            "attach_to": "GameObject name to attach this to (or null)",
            "description": "Brief description of what this script does"
        }}
    ],
    "script_edits": [
        {{
            "filename": "ExistingScript.cs",
            "changes": [
                {{
                    "action": "add_method",
                    "method_name": "NewMethod",
                    "content": "public void NewMethod()\\n{{\\n    // Implementation\\n}}",
                    "description": "What this method does"
                }},
                {{
                    "action": "add_field",
                    "field_name": "newField",
                    "content": "[SerializeField] private float newField = 5f;",
                    "description": "What this field is for"
                }},
                {{
                    "action": "replace_method",
                    "method_name": "ExistingMethod",
                    "content": "public void ExistingMethod()\\n{{\\n    // New implementation\\n}}",
                    "description": "Why we're changing it"
                }}
            ],
            "description": "Summary of changes to this script"
        }}
    ],
    "prefabs": [
        {{
            "name": "PrefabName",
            "sprite": "sprite_name_from_project",
            "components": [
                {{"type": "BoxCollider2D", "settings": {{"size": [1, 1], "isTrigger": false}}}},
                {{"type": "Rigidbody2D", "settings": {{"gravityScale": 1, "bodyType": "Dynamic"}}}},
                {{"type": "CustomScriptName", "settings": {{"fieldName": value}}}}
            ]
        }}
    ],
    "scene_modifications": [
        {{
            "action": "add_gameobject",
            "name": "ObjectName",
            "position": {{"x": 0, "y": 0, "z": 0}},
            "components": [
                {{"type": "SpriteRenderer", "sprite": "sprite_name"}},
                {{"type": "MonoBehaviour", "script": "ScriptName.cs", "fields": {{"speed": 5.0, "jumpForce": 10}}}}
            ]
        }},
        {{
            "action": "add_component",
            "gameobject": "ExistingObjectName",
            "script": "NewScript.cs",
            "fields": {{"fieldName": value}}
        }}
    ]
}}
```

IMPORTANT:
1. Ensure all JSON is properly escaped (use \\n for newlines, \\" for quotes inside strings)
2. The "content" field in scripts should be the complete, valid C# code
3. Reference only sprites that exist in the project context
4. For "attach_to", use GameObject names that already exist or specify where to create new ones
5. Keep scripts focused and modular
6. Add helpful comments and documentation
7. Scene modifications can either create new GameObjects ("add_gameobject") or add components to existing ones ("add_component")
8. When adding GameObjects, include all necessary components (Transform is added automatically)
9. Use exact script filenames (e.g., "PlayerMovement.cs") in scene modifications
10. Use "script_edits" to modify existing scripts instead of creating new ones. Actions: add_method, add_field, replace_method, add_using
11. When editing scripts, only include the changes needed, not the entire file

Generate the JSON now:"""


def format_context(context: Dict) -> str:
    """Format project context for inclusion in prompt.
    
    Args:
        context: Context dictionary from UnityProject.scan()
        
    Returns:
        Formatted context string
    """
    lines = []
    
    # Unity version
    lines.append(f"Unity Version: {context.get('unity_version', 'Unknown')}")
    lines.append(f"Project Name: {context.get('project_name', 'Unknown')}")
    lines.append("")
    
    # Scripts
    scripts = context.get('scripts', [])
    if scripts:
        lines.append(f"EXISTING SCRIPTS ({len(scripts)}):")
        for script in scripts[:20]:  # Limit to first 20 to save tokens
            name = script.get('name', 'Unknown')
            classes = ', '.join(script.get('classes', []))
            inherits = ', '.join(script.get('inherits', []))
            
            line = f"  - {name}.cs"
            if classes:
                line += f" (classes: {classes})"
            if inherits:
                line += f" (inherits: {inherits})"
            lines.append(line)
        
        if len(scripts) > 20:
            lines.append(f"  ... and {len(scripts) - 20} more scripts")
        lines.append("")
    
    # Sprites
    sprites = context.get('sprites', [])
    if sprites:
        lines.append(f"AVAILABLE SPRITES ({len(sprites)}):")
        sprite_names = [s.get('name', 'Unknown') for s in sprites[:30]]
        lines.append(f"  {', '.join(sprite_names)}")
        if len(sprites) > 30:
            lines.append(f"  ... and {len(sprites) - 30} more sprites")
        lines.append("")
    
    # Prefabs
    prefabs = context.get('prefabs', [])
    if prefabs:
        lines.append(f"EXISTING PREFABS ({len(prefabs)}):")
        prefab_names = [p.get('name', 'Unknown') for p in prefabs[:20]]
        lines.append(f"  {', '.join(prefab_names)}")
        if len(prefabs) > 20:
            lines.append(f"  ... and {len(prefabs) - 20} more prefabs")
        lines.append("")
    
    # Scenes
    scenes = context.get('scenes', [])
    if scenes:
        lines.append(f"SCENES ({len(scenes)}):")
        lines.append(f"  {', '.join(scenes)}")
        lines.append("")
    
    return '\n'.join(lines)


PLATFORM_CONSTRAINTS = {
    'mobile': """
TARGET PLATFORM: MOBILE (iOS/Android)
- Use TOUCH INPUT only - NO keyboard or mouse input
- Use Input.touchCount and Input.GetTouch() for touch detection
- Implement virtual joysticks/buttons for movement (using UI Canvas)
- Support multi-touch gestures when appropriate (pinch, swipe)
- Optimize for touch screen controls
- Use larger UI elements suitable for fingers
- Consider screen orientations (portrait/landscape)
- Example touch movement:
  if (Input.touchCount > 0) {
      Touch touch = Input.GetTouch(0);
      // Handle touch
  }
""",
    'web': """
TARGET PLATFORM: WEB (WebGL)
- Support BOTH keyboard AND touch input for accessibility
- Use Input.GetKey/GetKeyDown for keyboard
- Use Input.touchCount for touch detection on mobile browsers
- Avoid using Input.GetAxis (use GetAxisRaw or GetKey instead for WebGL)
- Keep performance in mind (WebGL has limitations)
- Example hybrid input:
  // Keyboard
  if (Input.GetKey(KeyCode.Space)) { Jump(); }
  // Touch fallback
  if (Input.touchCount > 0) { ... }
""",
    'desktop': """
TARGET PLATFORM: DESKTOP (Windows/Mac/Linux)
- Use KEYBOARD and MOUSE input
- Use Input.GetKey, Input.GetKeyDown, Input.GetAxis for keyboard
- Use Input.GetMouseButton, Input.mousePosition for mouse
- Support common keyboard controls (WASD, Arrow keys, Space, etc.)
- Example:
  float moveX = Input.GetAxisRaw("Horizontal");
  if (Input.GetKeyDown(KeyCode.Space)) { Jump(); }
"""
}


def get_platform_constraints(platform: str) -> str:
    """Get platform-specific constraints for code generation.
    
    Args:
        platform: Target platform (mobile/web/desktop)
        
    Returns:
        Platform constraints string
    """
    return PLATFORM_CONSTRAINTS.get(platform.lower(), PLATFORM_CONSTRAINTS['desktop'])


CHAT_SYSTEM_PROMPT = """You are a Unity 2D game development expert assistant. You help developers with:
- Understanding Unity concepts and best practices
- Debugging C# code issues
- Suggesting improvements to game mechanics
- Explaining how Unity components work
- Planning game features and architecture

Keep responses concise and practical. When discussing code, use Unity C# conventions.
"""
