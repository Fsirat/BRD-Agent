"""
Directive Loader Module

Loads and parses directive files from the directives/ folder.
These files are re-read on every execution to allow dynamic updates.
"""

import os
from typing import Dict, List, Optional


class DirectiveLoader:
    """Loads operational directives from markdown files."""
    
    def __init__(self, directives_path: str = "directives"):
        """Initialize with path to directives folder."""
        self.directives_path = directives_path
    
    def load_gmail_labels(self) -> Dict[str, str]:
        """
        Load Gmail label mappings from gmail_labels.md.
        
        Returns:
            Dict mapping label names to IDs
        """
        filepath = os.path.join(self.directives_path, "gmail_labels.md")
        
        if not os.path.exists(filepath):
            print(f"Warning: {filepath} not found")
            return {}
        
        labels = {}
        
        with open(filepath, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                # Parse lines like: "- Label Name: Label_ID"
                if line.startswith('- ') and ':' in line:
                    parts = line[2:].split(':', 1)
                    if len(parts) == 2:
                        name = parts[0].strip()
                        label_id = parts[1].strip()
                        labels[name] = label_id
        
        return labels
    
    def load_instructions(self) -> Dict[str, any]:
        """
        Load operational instructions from gmail_instructions.md.
        
        Returns:
            Dict with instruction data
        """
        filepath = os.path.join(self.directives_path, "gmail_instructions.md")
        
        if not os.path.exists(filepath):
            print(f"Warning: {filepath} not found")
            return {}
        
        instructions = {
            'forwarding_rules': {},
            'ignore_senders': [],
            'special_rules': []
        }
        
        current_section = None
        
        with open(filepath, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                
                # Detect sections
                if line.startswith('## '):
                    current_section = line[3:].lower()
                    continue
                
                # Parse forwarding rules
                if current_section == 'forwarding rules' and line.startswith('- '):
                    # Format: "- Category: email@example.com"
                    if ':' in line:
                        parts = line[2:].split(':', 1)
                        if len(parts) == 2:
                            category = parts[0].strip()
                            email = parts[1].strip()
                            instructions['forwarding_rules'][category] = email
                
                # Parse ignore senders
                elif current_section == 'ignore senders' and line.startswith('- '):
                    email = line[2:].strip()
                    instructions['ignore_senders'].append(email)
                
                # Parse special rules
                elif current_section == 'special rules' and line.startswith('- '):
                    instructions['special_rules'].append(line[2:])
        
        return instructions
    
    def load_categories(self) -> Dict[str, any]:
        """
        Load email category definitions from email_categories.md.
        
        Returns:
            Dict with category information
        """
        filepath = os.path.join(self.directives_path, "email_categories.md")
        
        if not os.path.exists(filepath):
            print(f"Warning: {filepath} not found")
            return {}
        
        categories = {
            'definitions': {},
            'examples': {}
        }
        
        current_category = None
        current_section = None
        
        with open(filepath, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                
                # Detect category headers
                if line.startswith('### '):
                    current_category = line[4:].strip()
                    categories['definitions'][current_category] = ""
                    categories['examples'][current_category] = []
                    current_section = None
                    continue
                
                # Detect subsections
                if line.startswith('**') and line.endswith('**'):
                    section_name = line[2:-2].lower()
                    if 'definition' in section_name:
                        current_section = 'definition'
                    elif 'example' in section_name:
                        current_section = 'examples'
                    continue
                
                # Parse content
                if current_category:
                    if current_section == 'definition' and line:
                        categories['definitions'][current_category] += line + " "
                    elif current_section == 'examples' and line.startswith('- '):
                        categories['examples'][current_category].append(line[2:])
        
        return categories
    
    def reload_all(self) -> Dict[str, any]:
        """
        Reload all directive files.
        
        Returns:
            Dict with all directive data
        """
        return {
            'labels': self.load_gmail_labels(),
            'instructions': self.load_instructions(),
            'categories': self.load_categories()
        }
    
    def get_category_list(self) -> List[str]:
        """Get list of all defined categories."""
        categories = self.load_categories()
        return list(categories.get('definitions', {}).keys())


if __name__ == "__main__":
    # Test script
    loader = DirectiveLoader()
    
    print("=== Testing Directive Loader ===\n")
    
    # Test loading all directives
    directives = loader.reload_all()
    
    print(f"Labels loaded: {len(directives['labels'])}")
    print(f"Forwarding rules: {len(directives['instructions'].get('forwarding_rules', {}))}")
    print(f"Ignore senders: {len(directives['instructions'].get('ignore_senders', []))}")
    print(f"Categories defined: {len(directives['categories'].get('definitions', {}))}")
    
    # Show sample data
    if directives['labels']:
        print("\nSample labels:")
        for name, label_id in list(directives['labels'].items())[:5]:
            print(f"  - {name}: {label_id}")
