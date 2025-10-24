"""Main CLI entry point for Unity Agent."""

import os
import sys
from pathlib import Path
from typing import Optional

import click
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Confirm

from unity_agent.context.project_analyzer import UnityProject
from unity_agent.llm.client import LLMClient
from unity_agent.generators.script_generator import ScriptGenerator
from unity_agent.generators.script_editor import ScriptEditor
from unity_agent.generators.prefab_generator import PrefabGenerator
from unity_agent.generators.scene_modifier_v2 import SceneModifierV2
from unity_agent.generators.backup_manager import BackupManager

console = Console()


def find_unity_project_root(start_path: Optional[Path] = None) -> Optional[Path]:
    """Find Unity project root by looking for Assets and ProjectSettings directories."""
    current = start_path or Path.cwd()
    
    # Check current directory and up to 3 parent directories
    for _ in range(4):
        if (current / "Assets").exists() and (current / "ProjectSettings").exists():
            return current
        if current.parent == current:  # Reached filesystem root
            break
        current = current.parent
    
    return None


@click.group(invoke_without_command=True)
@click.pass_context
def main(ctx):
    """Unity Agent - AI-powered CLI tool for Unity 2D game development.
    
    Examples:
        unity-agent init
        unity-agent init --platform mobile
        unity-agent status
        unity-agent generate "add a player that can mine blocks"
        unity-agent chat
    """
    load_dotenv()
    
    # Show help if no command provided
    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


@main.command()
@click.option("--platform", "-p", type=click.Choice(['mobile', 'web', 'desktop'], case_sensitive=False), 
              default='desktop', help="Target platform (mobile/web/desktop)")
def init(platform: str):
    """Initialize Unity Agent in a Unity project."""
    console.print("\n[bold blue]🎮 Unity Agent Initialization[/bold blue]\n")
    
    project_root = find_unity_project_root()
    if not project_root:
        console.print("[red]❌ Error: Not in a Unity project directory[/red]")
        console.print("   Please navigate to a Unity project root (containing Assets/ and ProjectSettings/)")
        sys.exit(1)
    
    console.print(f"[green]✓[/green] Found Unity project at: {project_root}")
    console.print(f"[green]✓[/green] Target platform: {platform.upper()}")
    
    # Create .unity-agent directory
    config_dir = project_root / ".unity-agent"
    config_dir.mkdir(exist_ok=True)
    
    # Scan project
    with console.status("[bold green]Scanning project..."):
        project = UnityProject(project_root)
        project.platform = platform.lower()
        context = project.scan()
    
    console.print(f"[green]✓[/green] Unity version: {context.get('unity_version', 'Unknown')}")
    console.print(f"[green]✓[/green] Found {len(context.get('scripts', []))} C# scripts")
    console.print(f"[green]✓[/green] Found {len(context.get('sprites', []))} sprites")
    console.print(f"[green]✓[/green] Found {len(context.get('scenes', []))} scenes")
    console.print(f"[green]✓[/green] Found {len(context.get('prefabs', []))} prefabs")
    
    # Create config file
    project.save_config(config_dir / "config.yaml")
    console.print(f"\n[green]✓[/green] Configuration saved to {config_dir / 'config.yaml'}")
    
    console.print("\n[bold green]✨ Unity Agent initialized successfully![/bold green]")
    console.print("\nNext steps:")
    console.print("  1. Set your API key in .env file (copy from .env.example)")
    console.print("  2. Run [cyan]unity-agent status[/cyan] to see project info")
    
    if platform.lower() == 'mobile':
        console.print("  3. Try [cyan]unity-agent \"create a player with touch controls\"[/cyan]")
    elif platform.lower() == 'web':
        console.print("  3. Try [cyan]unity-agent \"create a player with keyboard or touch controls\"[/cyan]")
    else:
        console.print("  3. Try [cyan]unity-agent \"create a player with movement\"[/cyan]")


@main.command()
def status():
    """Show Unity project information."""
    project_root = find_unity_project_root()
    if not project_root:
        console.print("[red]❌ Error: Not in a Unity project directory[/red]")
        sys.exit(1)
    
    config_dir = project_root / ".unity-agent"
    if not config_dir.exists():
        console.print("[yellow]⚠[/yellow]  Unity Agent not initialized. Run [cyan]unity-agent init[/cyan] first.")
        sys.exit(1)
    
    with console.status("[bold green]Analyzing project..."):
        project = UnityProject(project_root)
        context = project.scan()
    
    console.print(f"\n[bold blue]📊 Unity Project Status[/bold blue]\n")
    
    # Project info
    info_table = Table(show_header=False, box=None)
    info_table.add_column("Property", style="cyan")
    info_table.add_column("Value", style="white")
    
    info_table.add_row("Project Path", str(project_root))
    info_table.add_row("Unity Version", context.get('unity_version', 'Unknown'))
    info_table.add_row("Project Name", context.get('project_name', 'Unknown'))
    
    console.print(info_table)
    console.print()
    
    # Scripts
    scripts = context.get('scripts', [])
    if scripts:
        console.print(f"[bold]📜 C# Scripts ({len(scripts)}):[/bold]")
        for script in scripts[:10]:  # Show first 10
            script_name = script.get('name', 'Unknown')
            classes = ', '.join(script.get('classes', []))
            console.print(f"  • {script_name}: {classes or 'No classes'}")
        if len(scripts) > 10:
            console.print(f"  ... and {len(scripts) - 10} more")
        console.print()
    
    # Sprites
    sprites = context.get('sprites', [])
    if sprites:
        console.print(f"[bold]🖼️  Sprites ({len(sprites)}):[/bold]")
        sprite_names = [s.get('name', 'Unknown') for s in sprites[:15]]
        console.print(f"  {', '.join(sprite_names)}")
        if len(sprites) > 15:
            console.print(f"  ... and {len(sprites) - 15} more")
        console.print()
    
    # Scenes
    scenes = context.get('scenes', [])
    if scenes:
        console.print(f"[bold]🎬 Scenes ({len(scenes)}):[/bold]")
        for scene in scenes:
            console.print(f"  • {scene}")
        console.print()
    
    # Prefabs
    prefabs = context.get('prefabs', [])
    if prefabs:
        console.print(f"[bold]🎁 Prefabs ({len(prefabs)}):[/bold]")
        prefab_names = [p.get('name', 'Unknown') for p in prefabs[:10]]
        console.print(f"  {', '.join(prefab_names)}")
        if len(prefabs) > 10:
            console.print(f"  ... and {len(prefabs) - 10} more")


@main.command()
@click.argument("description")
@click.option("--yes", "-y", is_flag=True, help="Skip confirmation prompts")
@click.option("--platform", "-p", type=click.Choice(['mobile', 'web', 'desktop'], case_sensitive=False),
              help="Target platform (overrides config)")
def generate(description: str, yes: bool, platform: Optional[str]):
    """Generate Unity mechanics from natural language description."""
    project_root = find_unity_project_root()
    if not project_root:
        console.print("[red]❌ Error: Not in a Unity project directory[/red]")
        sys.exit(1)
    
    config_dir = project_root / ".unity-agent"
    if not config_dir.exists():
        console.print("[yellow]⚠[/yellow]  Unity Agent not initialized. Run [cyan]unity-agent init[/cyan] first.")
        sys.exit(1)
    
    # Check for API key
    api_key = os.getenv("LLM_API_KEY")
    if not api_key:
        console.print("[red]❌ Error: LLM_API_KEY not found in environment[/red]")
        console.print("   Please set it in .env file (see .env.example)")
        sys.exit(1)
    
    console.print(f"\n[bold blue]🤖 Generating: {description}[/bold blue]\n")
    
    # Scan project
    with console.status("[bold green]Analyzing project..."):
        project = UnityProject(project_root)
        # Load platform from config or use flag
        config = project.load_config(config_dir / "config.yaml")
        target_platform = platform.lower() if platform else config.get('platform', 'desktop')
        project.platform = target_platform
        context = project.scan()
        context['platform'] = target_platform
    
    console.print(f"[green]✓[/green] Project analyzed (Platform: {target_platform.upper()})")
    
    # Call LLM
    with console.status("[bold green]Consulting AI..."):
        llm_client = LLMClient()
        try:
            response = llm_client.generate(description, context)
        except Exception as e:
            console.print(f"[red]❌ Error calling LLM: {e}[/red]")
            sys.exit(1)
    
    console.print("[green]✓[/green] AI response received")
    
    # Display plan
    plan = response.get('plan', 'No plan provided')
    console.print(f"\n[bold]📋 Plan:[/bold]")
    console.print(f"  {plan}\n")
    
    # Extract data from response
    scripts = response.get('scripts', [])
    script_edits = response.get('script_edits', [])
    prefabs = response.get('prefabs', [])
    scene_mods = response.get('scene_modifications', [])
    
    if scripts:
        console.print("[bold]📝 Scripts to create:[/bold]")
        for script in scripts:
            filename = script.get('filename', 'Unknown')
            description = script.get('description', 'No description')
            lines = len(script.get('content', '').split('\n'))
            console.print(f"  [green]+[/green] {filename} ({lines} lines)")
            console.print(f"    {description}")
    
    if script_edits:
        console.print("\n[bold]✏️  Scripts to edit:[/bold]")
        for edit in script_edits:
            filename = edit.get('filename', 'Unknown')
            changes = edit.get('changes', [])
            desc = edit.get('description', 'No description')
            console.print(f"  [yellow]~[/yellow] {filename} ({len(changes)} changes)")
            console.print(f"    {desc}")
            for change in changes:
                action = change.get('action', 'unknown')
                if action == 'add_method':
                    console.print(f"      + Add method: {change.get('method_name')}")
                elif action == 'add_field':
                    console.print(f"      + Add field: {change.get('field_name')}")
                elif action == 'replace_method':
                    console.print(f"      ~ Replace method: {change.get('method_name')}")
                elif action == 'add_using':
                    console.print(f"      + Add using: {change.get('namespace', change.get('content'))}")
    
    if prefabs:
        console.print(f"\n[bold]🎁 Prefabs to create:[/bold]")
        for prefab in prefabs:
            name = prefab.get('name', 'Unknown')
            components = len(prefab.get('components', []))
            console.print(f"  [green]+[/green] {name}.prefab ({components} components)")
    
    if scene_mods:
        console.print(f"\n[bold]🎬 Scene modifications:[/bold]")
        for mod in scene_mods:
            console.print(f"  • {mod}")
    
    # Confirm
    if not yes:
        console.print()
        if not Confirm.ask("❓ Apply these changes?"):
            console.print("[yellow]Cancelled[/yellow]")
            return
    
    # Generate files
    console.print("\n[bold green]Generating files...[/bold green]")
    
    script_generator = ScriptGenerator(project_root)
    script_editor = ScriptEditor(project_root)
    prefab_generator = PrefabGenerator(project_root)
    scene_modifier = SceneModifierV2(project_root)
    backup_manager = BackupManager(project_root)
    
    # Prepare backup for revert
    backup_manager.prepare_backup()
    
    created_files = []
    modified_files = []
    
    # Generate scripts
    for script in scripts:
        try:
            filename = script.get('filename', 'Unknown')
            expected_path = script_generator.scripts_path / filename
            
            # Check if file exists BEFORE generation
            file_existed = expected_path.exists()
            
            # Backup if file exists (will be modified/replaced)
            if file_existed:
                backup_manager.backup_file_if_exists(expected_path)
                modified_files.append(expected_path)
            
            # Generate the file
            path = script_generator.generate(script)
            
            # Track as created if it's a new file
            if not file_existed:
                created_files.append(path)
            
            # Check if file was renamed (happens when original existed)
            if path.name != filename:
                console.print(f"[yellow]⚠[/yellow] Renamed {filename} → {path.name} (file already existed)")
                created_files.append(path)  # Renamed file is also "created"
            
            console.print(f"[green]✓[/green] Created {path}")
        except Exception as e:
            console.print(f"[red]✗[/red] Failed to create {script.get('filename')}: {e}")
    
    # Edit existing scripts
    for edit in script_edits:
        try:
            filename = edit.get('filename', 'Unknown')
            script_path = script_editor.scripts_path / filename
            
            # Backup before editing
            if script_path.exists():
                backup_manager.backup_file_if_exists(script_path)
                modified_files.append(script_path)
                
                # Apply edits
                path = script_editor.apply_edits(edit)
                console.print(f"[green]✓[/green] Edited {path}")
            else:
                console.print(f"[yellow]⚠[/yellow] Script {filename} not found, skipping edits")
        except Exception as e:
            console.print(f"[red]✗[/red] Failed to edit {edit.get('filename')}: {e}")
    
    # Generate prefabs
    for prefab in prefabs:
        try:
            prefab_name = prefab.get('name', 'Unknown')
            expected_filename = f"{prefab_name}.prefab"
            expected_path = prefab_generator.prefabs_path / expected_filename
            
            # Check if file exists BEFORE generation
            file_existed = expected_path.exists()
            
            # Backup if file exists
            if file_existed:
                backup_manager.backup_file_if_exists(expected_path)
                modified_files.append(expected_path)
            
            # Generate the file
            path = prefab_generator.generate(prefab)
            
            # Track as created if it's a new file
            if not file_existed:
                created_files.append(path)
            
            # Check if file was renamed
            if path.name != expected_filename:
                console.print(f"[yellow]⚠[/yellow] Renamed {expected_filename} → {path.name} (file already existed)")
                created_files.append(path)  # Renamed file is also "created"
            
            console.print(f"[green]✓[/green] Created {path}")
        except Exception as e:
            console.print(f"[red]✗[/red] Failed to create {prefab.get('name')}.prefab: {e}")
    
    # Modify scenes
    if scene_mods:
        try:
            # Backup scene file before modification
            scene_path = scene_modifier.find_default_scene()
            if scene_path and scene_path.exists():
                backup_manager.backup_file_if_exists(scene_path)
                modified_files.append(scene_path)
            
            scene_modifier.apply_modifications(scene_mods, response)
            console.print(f"[green]✓[/green] Scene modifications applied")
        except Exception as e:
            console.print(f"[red]✗[/red] Failed to modify scene: {e}")
    
    # Save backup metadata
    backup_manager.save_generation_metadata(created_files, modified_files)
    
    console.print("\n[bold green]✨ Generation complete![/bold green]")
    console.print("Open your Unity project to see the changes.")
    console.print("\n[dim]💡 Tip: Run [cyan]unity-agent revert[/cyan] to undo these changes[/dim]")


@main.command()
def revert():
    """Undo the last generation (one-step revert)."""
    project_root = find_unity_project_root()
    if not project_root:
        console.print("[red]❌ Error: Not in a Unity project directory[/red]")
        sys.exit(1)
    
    backup_manager = BackupManager(project_root)
    
    if not backup_manager.can_revert():
        console.print("[yellow]⚠[/yellow]  No backup found. Nothing to revert.")
        console.print("   You can only revert the most recent generation.")
        return
    
    # Show what will be reverted
    info = backup_manager.get_last_generation_info()
    console.print(f"\n[bold blue]🔄 Reverting generation from {info['timestamp']}[/bold blue]\n")
    
    if info.get('created_files'):
        console.print("[bold]Files to delete:[/bold]")
        for f in info['created_files']:
            console.print(f"  [red]−[/red] {f}")
    
    if info.get('modified_files'):
        console.print(f"\n[bold]Files to restore:[/bold]")
        for f in info['modified_files']:
            console.print(f"  [yellow]↺[/yellow] {f}")
    
    console.print()
    if not Confirm.ask("❓ Revert these changes?"):
        console.print("[yellow]Cancelled[/yellow]")
        return
    
    # Perform revert
    console.print("\n[bold yellow]Reverting...[/bold yellow]")
    result = backup_manager.revert()
    
    if not result['success']:
        console.print(f"[red]❌ {result['error']}[/red]")
        return
    
    # Show results
    if result['deleted']:
        console.print(f"\n[bold]Deleted files:[/bold]")
        for f in result['deleted']:
            console.print(f"  [green]✓[/green] {f}")
    
    if result['restored']:
        console.print(f"\n[bold]Restored files:[/bold]")
        for f in result['restored']:
            console.print(f"  [green]✓[/green] {f}")
    
    if result['errors']:
        console.print(f"\n[bold red]Errors:[/bold red]")
        for e in result['errors']:
            console.print(f"  [red]✗[/red] {e}")
    
    console.print("\n[bold green]✅ Revert complete![/bold green]")
    console.print("Open Unity to see the changes undone.")


@main.command()
def chat():
    """Start interactive chat session with Unity Agent."""
    console.print("[bold blue]💬 Unity Agent Chat Mode[/bold blue]")
    console.print("Type your requests or 'exit' to quit.\n")
    
    project_root = find_unity_project_root()
    if not project_root:
        console.print("[red]❌ Error: Not in a Unity project directory[/red]")
        sys.exit(1)
    
    config_dir = project_root / ".unity-agent"
    if not config_dir.exists():
        console.print("[yellow]⚠[/yellow]  Unity Agent not initialized. Run [cyan]unity-agent init[/cyan] first.")
        sys.exit(1)
    
    # Check for API key
    api_key = os.getenv("LLM_API_KEY")
    if not api_key:
        console.print("[red]❌ Error: LLM_API_KEY not found in environment[/red]")
        sys.exit(1)
    
    project = UnityProject(project_root)
    llm_client = LLMClient()
    
    while True:
        try:
            user_input = console.input("[bold cyan]You:[/bold cyan] ")
            
            if user_input.lower() in ['exit', 'quit', 'q']:
                console.print("[yellow]Goodbye![/yellow]")
                break
            
            if not user_input.strip():
                continue
            
            # Scan project for latest context
            context = project.scan()
            
            # Get response
            with console.status("[bold green]Thinking..."):
                response = llm_client.generate(user_input, context)
            
            console.print(f"\n[bold green]Agent:[/bold green] {response.get('plan', 'No response')}\n")
            
        except KeyboardInterrupt:
            console.print("\n[yellow]Goodbye![/yellow]")
            break
        except Exception as e:
            console.print(f"[red]Error: {e}[/red]")


if __name__ == "__main__":
    main()
