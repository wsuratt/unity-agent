"""Tests for C# script parser."""

import pytest
from pathlib import Path
from unity_agent.context.script_parser import ScriptParser


def test_parse_using_statements():
    """Test parsing using statements."""
    parser = ScriptParser()
    content = """
    using UnityEngine;
    using System.Collections;
    using System.Collections.Generic;
    
    public class TestScript : MonoBehaviour
    {
    }
    """
    
    using_statements = parser._parse_using_statements(content)
    assert "UnityEngine" in using_statements
    assert "System.Collections" in using_statements
    assert "System.Collections.Generic" in using_statements


def test_parse_classes():
    """Test parsing class names."""
    parser = ScriptParser()
    content = """
    public class PlayerController : MonoBehaviour
    {
    }
    
    public class GameManager
    {
    }
    """
    
    classes = parser._parse_classes(content)
    assert "PlayerController" in classes
    assert "GameManager" in classes


def test_parse_inheritance():
    """Test parsing class inheritance."""
    parser = ScriptParser()
    content = """
    public class PlayerController : MonoBehaviour
    {
    }
    """
    
    inherits = parser._parse_inheritance(content)
    assert "MonoBehaviour" in inherits


def test_parse_public_fields():
    """Test parsing public fields."""
    parser = ScriptParser()
    content = """
    public class TestScript : MonoBehaviour
    {
        [SerializeField] private float speed;
        public int health = 100;
        public string playerName;
    }
    """
    
    fields = parser._parse_public_fields(content)
    field_names = [f['name'] for f in fields]
    
    assert "speed" in field_names
    assert "health" in field_names
    assert "playerName" in field_names


if __name__ == "__main__":
    pytest.main([__file__])
