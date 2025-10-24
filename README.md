# Unity Agent CLI

An AI-powered command-line tool for Unity 2D game development. Think "Windsurf/Cursor but Unity-aware" - it understands your Unity project structure, existing code, and assets, then generates GameObjects, C# scripts, and mechanics based on natural language descriptions.

## Features

- 🎮 **Unity Project Analysis**: Automatically scans and understands your Unity 2D project
- 🤖 **AI-Powered Generation**: Uses Claude AI to generate and modify C# scripts, prefabs, and scenes
- 📝 **Natural Language Interface**: Describe what you want in plain English
- ✨ **Smart Context**: Understands existing scripts, sprites, and project structure
- ✏️ **Edit Existing Files**: Modify existing scripts by adding methods, fields, or replacing functionality
- 🎬 **Scene Modifications**: Add GameObjects and components directly to Unity scenes
- 🎁 **Prefab Generation**: Create prefabs with components and scripts
- 🛡️ **Safe Operations**: Shows preview and requires confirmation before making changes
- ⏮️ **Undo Support**: Revert the last generation with one command
- 📱 **Platform Support**: Generate code for Mobile (touch), Web (hybrid), or Desktop (keyboard/mouse)

## Installation

```bash
# Clone the repository
cd unity-agent

# Install the package
pip install -e .

# Set up your API key
cp .env.example .env
# Edit .env and add your Anthropic API key
```

## Quick Start

```bash
# Navigate to your Unity project
cd path/to/your/unity/project

# Initialize the agent
unity-agent init

# Check project status
unity-agent status

# Generate mechanics from natural language
unity-agent "add a player that can mine blocks"
unity-agent generate "create a collectible coin system"

# Interactive chat mode
unity-agent chat
```

## Commands

### `init`
Initialize Unity Agent in your Unity project. Detects project structure and creates configuration.

```bash
# Default (desktop platform)
unity-agent init

# Specify platform
unity-agent init --platform mobile   # For iOS/Android touch controls
unity-agent init --platform web      # For WebGL (keyboard + touch)
unity-agent init --platform desktop  # For PC (keyboard + mouse)
```

### `generate` (or just pass a description)
Generate C# scripts, prefabs, and mechanics from natural language. Can create new files or edit existing ones.

```bash
# Create new scripts
unity-agent "create an enemy that follows the player"

# Edit existing scripts
unity-agent "add a health system to the Player script"
unity-agent "add double jump to the player movement"

# Modify scenes
unity-agent "add a health UI to the scene"

# Create prefabs
unity-agent "create a coin prefab with particle effects"

# Override platform for specific generation
unity-agent "create player movement" --platform mobile
```

### `status`
Show information about your Unity project.

```bash
unity-agent status
```

### `revert`
Undo the last generation (restores backups of modified/created files).

```bash
unity-agent revert
```

### `chat`
Start an interactive chat session with the Unity Agent.

```bash
unity-agent chat
```

## Requirements

- Python 3.10+
- Unity 2020.3 or later
- Anthropic API key

## Configuration

After running `init`, Unity Agent creates a `.unity-agent/config.yaml` file with project-specific settings:

```yaml
unity_version: "2022.3.10f1"
project_name: "MyGame"
scripts_path: "Assets/Scripts"
prefabs_path: "Assets/Prefabs"
sprites_path: "Assets/Sprites"
default_scene: "Assets/Scenes/MainScene.unity"
```

## Examples

**Creating new scripts:**
```bash
unity-agent "create a player with WASD movement and jumping"
unity-agent "add blocks that can be mined by clicking"
unity-agent "create a coin collectible with particle effects"
```

**Editing existing scripts:**
```bash
unity-agent "add a health system to the Player script"
unity-agent "add a Dash method to PlayerMovement"
unity-agent "make the enemy take damage when hit"
```

**Scene modifications:**
```bash
unity-agent "add a health bar UI to the scene"
unity-agent "create a new enemy GameObject in the scene"
```

**Prefabs:**
```bash
unity-agent "create a coin prefab with BoxCollider2D"
unity-agent "create a bullet prefab with Rigidbody2D"
```

**Platform-specific:**
```bash
# Mobile (touch controls)
unity-agent init --platform mobile
unity-agent "create a player with touch controls"

# Web (hybrid input)
unity-agent init --platform web
unity-agent "create a player with keyboard and touch support"
```

## How It Works

1. **Scans your project**: Analyzes existing scripts, sprites, prefabs, and scenes
2. **Understands context**: Parses C# code to understand your current game mechanics
3. **Plans generation**: Uses AI to create a plan for implementing your request
4. **Generates code**: Creates new scripts or edits existing ones with proper C# formatting
5. **Shows preview**: Displays what will be created/modified and asks for confirmation
6. **Applies changes**: Writes files to your Unity project with automatic backups
7. **Validates references**: Checks for script GUIDs before modifying scenes/prefabs

## Two-Step Workflow (for scripts in scenes/prefabs)

When adding custom scripts to scenes or prefabs, Unity needs to import them first:

```bash
# Step 1: Create the script
unity-agent "create a HealthSystem script"

# Step 2: Open Unity and wait for it to import the script
# Unity will generate the .meta file with GUID

# Step 3: Add to scene/prefab
unity-agent "add the HealthSystem to the Player in the scene"
```

Or do it all manually after generating scripts. The tool will warn you if scripts need to be imported first.

## Limitations

- Currently supports Unity 2D only (2D components like Rigidbody2D, BoxCollider2D)
- Does not compile or validate C# code (you'll need to check in Unity Editor)
- Does not generate visual assets (sprites, audio)
- Scene/prefab modifications require scripts to be imported by Unity first (.meta files needed)
- Cannot directly reference sprites by GUID (uses placeholder references)
- Revert only supports one level of undo (last generation only)

## Development

```bash
# Install with dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Format code
black src/
```

## Contributing

Contributions are welcome! Feel free to open issues or submit pull requests.
