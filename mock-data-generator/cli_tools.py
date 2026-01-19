# mock-data-generator/cli_tools.py
"""
CLI utilities for Hotel AI Mock Data Generator
Provides user-friendly command-line interaction and formatting
"""

import sys
from typing import Dict, Any, List, Optional
from datetime import datetime
import json
import os
from pathlib import Path

class CLIFormatter:
    """CLI formatter for consistent output formatting"""
    
    @staticmethod
    def success(message: str) -> None:
        """Format success message"""
        print(f"✅ {message}")
    
    @staticmethod
    def error(message: str) -> None:
        """Format error message"""
        print(f"❌ {message}")
    
    @staticmethod
    def info(message: str) -> None:
        """Format info message"""
        print(f"ℹ️ {message}")
    
    @staticmethod
    def warning(message: str) -> None:
        """Format warning message"""
        print(f"⚠️ {message}")
    
    @staticmethod
    def header(title: str) -> None:
        """Format header section"""
        print(f"\n📋 {title}")
        print("=" * 50)
    
    @staticmethod
    def subheader(title: str) -> None:
        """Format subheader section"""
        print(f"\n🔹 {title}")
        print("-" * 30)
    
    @staticmethod
    def section(title: str) -> None:
        """Format section header"""
        print(f"\n📋 {title}")
        print("-" * 30)
    
    @staticmethod
    def key_value(key: str, value: str) -> None:
        """Format key-value pair"""
        print(f"  {key}: {value}")
    
    @staticmethod
    def list_items(items: List[str], title: str = "Items") -> None:
        """Format list of items"""
        CLIFormatter.subheader(title)
        for i, item in enumerate(items, 1):
            print(f"  {i}. {item}")
        CLIFormatter.section(title)
        
        CLIFormatter.section(f"{title} ({len(items)} items)")
        print(f"  Total: {len(items)}")
    
    @staticmethod
    def json_output(data: Dict[str, Any]) -> str:
        """Format JSON output"""
        return json.dumps(data, indent=2)
    
    @staticmethod
    def table_data(headers: List[str], rows: List[List[Any]]) -> None:
        """Format tabular data"""
        if not headers or not rows:
            return
            
        col_width = [len(max(len(str(cell) for cell in row) for row in rows) for cell in row] if cell]
        
        # Calculate column widths
        col_widths = []
        for header in headers:
            col_widths.append(len(header))
        
        # Format header
        header_row = " | ".join(f"{header:<{width}" for header, width in col_widths])
        CLIFormatter.subheader("Data Overview")
        print(header_row)
        
        # Print data rows
        for row in rows:
            row_data = " | ".join(
                f"{str(cell):<{col_width}" for cell, width in col_widths)
                for cell in row)
            )
            print(row_data)
        
        print(f"  Total: {len(rows)} rows")
    
    @staticmethod
    def progress_bar(current: int, total: int, width: int = 50) -> None:
        """Display progress bar"""
        if total <= 0:
            return 0.0
        
        percentage = (current / total) * 100
        filled = "█" * int(width * percentage // 10)
        empty = "░" * (width - filled_len(filled))
        
        progress = f"[{filled}{empty}] {percentage:.1f}%]"
        print(f" {progress} {current}/{total}")
    
    @staticmethod
    def spinner(text: str, duration: float = 1.0) -> None:
        """Display spinner"""
        import time
        spinner_chars = ["⠋", "�", "�", "�"]
        
        start_time = time.time()
        while (time.time() - start_time) < duration):
            for char in spinner_chars:
                print(f"\r {char}", end="", flush=True)
                await asyncio.sleep(0.1)
            print(f"\r ", end="")
        
        print("")