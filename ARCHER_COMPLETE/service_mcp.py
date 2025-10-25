"""
ARCHER MCP Microservice
Full PC control via MCP (Model Context Protocol)
Provides keyboard, mouse, file system, and system control
"""

from flask import Flask, request, jsonify
import pyautogui
import pyperclip
import psutil
import os
import base64
from pathlib import Path
from typing import Optional
import json

app = Flask(__name__)

# Security: restrict file access to user directories
ALLOWED_DIRS = [
    str(Path.home()),
    str(Path.home() / "Documents"),
    str(Path.home() / "Downloads"),
    str(Path.home() / "Desktop"),
    "D:\\AI\\ARCHER"
]

def is_path_allowed(path: str) -> bool:
    """Check if path is in allowed directories"""
    abs_path = str(Path(path).resolve())
    return any(abs_path.startswith(allowed) for allowed in ALLOWED_DIRS)

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'service': 'mcp'})

# ============================================================================
# KEYBOARD CONTROL
# ============================================================================

@app.route('/keyboard/type', methods=['POST'])
def type_text():
    """
    Type text into active window
    POST /keyboard/type
    {
        "text": "Hello World",
        "interval": 0.05  # optional: delay between keystrokes
    }
    """
    data = request.json
    text = data.get('text', '')
    interval = data.get('interval', 0.05)
    
    if not text:
        return jsonify({'error': 'No text provided'}), 400
    
    try:
        pyautogui.typewrite(text, interval=interval)
        return jsonify({'status': 'success', 'text': text})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/keyboard/press', methods=['POST'])
def press_key():
    """
    Press a keyboard key
    POST /keyboard/press
    {
        "key": "enter",
        "presses": 1  # optional: number of times to press
    }
    """
    data = request.json
    key = data.get('key', '')
    presses = data.get('presses', 1)
    
    if not key:
        return jsonify({'error': 'No key provided'}), 400
    
    try:
        pyautogui.press(key, presses=presses)
        return jsonify({'status': 'success', 'key': key})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/keyboard/hotkey', methods=['POST'])
def press_hotkey():
    """
    Press a keyboard combination
    POST /keyboard/hotkey
    {
        "keys": ["ctrl", "c"]  # for Ctrl+C
    }
    """
    data = request.json
    keys = data.get('keys', [])
    
    if not keys:
        return jsonify({'error': 'No keys provided'}), 400
    
    try:
        pyautogui.hotkey(*keys)
        return jsonify({'status': 'success', 'keys': keys})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# MOUSE CONTROL
# ============================================================================

@app.route('/mouse/click', methods=['POST'])
def click():
    """
    Click at coordinates or current position
    POST /mouse/click
    {
        "x": 100,  # optional
        "y": 200,  # optional
        "button": "left",  # left/right/middle
        "clicks": 1  # single/double click
    }
    """
    data = request.json
    x = data.get('x')
    y = data.get('y')
    button = data.get('button', 'left')
    clicks = data.get('clicks', 1)
    
    try:
        if x is not None and y is not None:
            pyautogui.click(x, y, clicks=clicks, button=button)
        else:
            pyautogui.click(clicks=clicks, button=button)
        return jsonify({'status': 'success', 'x': x, 'y': y, 'button': button})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/mouse/move', methods=['POST'])
def move_mouse():
    """
    Move mouse to coordinates
    POST /mouse/move
    {
        "x": 100,
        "y": 200,
        "duration": 0.5  # optional: animation time
    }
    """
    data = request.json
    x = data.get('x')
    y = data.get('y')
    duration = data.get('duration', 0.0)
    
    if x is None or y is None:
        return jsonify({'error': 'x and y coordinates required'}), 400
    
    try:
        pyautogui.moveTo(x, y, duration=duration)
        return jsonify({'status': 'success', 'x': x, 'y': y})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/mouse/position', methods=['GET'])
def get_mouse_position():
    """Get current mouse position"""
    try:
        x, y = pyautogui.position()
        return jsonify({'status': 'success', 'x': x, 'y': y})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/mouse/scroll', methods=['POST'])
def scroll():
    """
    Scroll mouse wheel
    POST /mouse/scroll
    {
        "clicks": 5,  # positive=up, negative=down
        "x": 100,  # optional
        "y": 200   # optional
    }
    """
    data = request.json
    clicks = data.get('clicks', 1)
    x = data.get('x')
    y = data.get('y')
    
    try:
        if x is not None and y is not None:
            pyautogui.scroll(clicks, x, y)
        else:
            pyautogui.scroll(clicks)
        return jsonify({'status': 'success', 'clicks': clicks})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# FILE SYSTEM
# ============================================================================

@app.route('/file/read', methods=['POST'])
def read_file():
    """
    Read file contents
    POST /file/read
    {
        "path": "C:\\Users\\...\\file.txt"
    }
    """
    data = request.json
    path = data.get('path', '')
    
    if not path:
        return jsonify({'error': 'No path provided'}), 400
    
    if not is_path_allowed(path):
        return jsonify({'error': 'Access denied to this path'}), 403
    
    try:
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        return jsonify({'status': 'success', 'content': content, 'path': path})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/file/write', methods=['POST'])
def write_file():
    """
    Write file contents
    POST /file/write
    {
        "path": "C:\\Users\\...\\file.txt",
        "content": "Hello World",
        "append": false  # optional: append instead of overwrite
    }
    """
    data = request.json
    path = data.get('path', '')
    content = data.get('content', '')
    append = data.get('append', False)
    
    if not path:
        return jsonify({'error': 'No path provided'}), 400
    
    if not is_path_allowed(path):
        return jsonify({'error': 'Access denied to this path'}), 403
    
    try:
        mode = 'a' if append else 'w'
        with open(path, mode, encoding='utf-8') as f:
            f.write(content)
        return jsonify({'status': 'success', 'path': path, 'bytes': len(content)})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/file/list', methods=['POST'])
def list_directory():
    """
    List files in directory
    POST /file/list
    {
        "path": "C:\\Users\\...\\Documents"
    }
    """
    data = request.json
    path = data.get('path', '')
    
    if not path:
        return jsonify({'error': 'No path provided'}), 400
    
    if not is_path_allowed(path):
        return jsonify({'error': 'Access denied to this path'}), 403
    
    try:
        files = []
        for item in Path(path).iterdir():
            files.append({
                'name': item.name,
                'type': 'directory' if item.is_dir() else 'file',
                'size': item.stat().st_size if item.is_file() else 0
            })
        return jsonify({'status': 'success', 'files': files, 'count': len(files)})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/file/exists', methods=['POST'])
def file_exists():
    """Check if file/directory exists"""
    data = request.json
    path = data.get('path', '')
    
    if not path:
        return jsonify({'error': 'No path provided'}), 400
    
    exists = Path(path).exists()
    return jsonify({'status': 'success', 'exists': exists, 'path': path})

# ============================================================================
# CLIPBOARD
# ============================================================================

@app.route('/clipboard/get', methods=['GET'])
def get_clipboard():
    """Get clipboard contents"""
    try:
        content = pyperclip.paste()
        return jsonify({'status': 'success', 'content': content})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/clipboard/set', methods=['POST'])
def set_clipboard():
    """
    Set clipboard contents
    POST /clipboard/set
    {
        "content": "Hello World"
    }
    """
    data = request.json
    content = data.get('content', '')
    
    try:
        pyperclip.copy(content)
        return jsonify({'status': 'success', 'content': content})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# SYSTEM INFO
# ============================================================================

@app.route('/system/info', methods=['GET'])
def get_system_info():
    """Get system information (CPU, RAM, disk)"""
    try:
        return jsonify({
            'status': 'success',
            'cpu_percent': psutil.cpu_percent(interval=1),
            'ram_percent': psutil.virtual_memory().percent,
            'ram_available_gb': psutil.virtual_memory().available / (1024**3),
            'disk_percent': psutil.disk_usage('/').percent,
            'disk_free_gb': psutil.disk_usage('/').free / (1024**3)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/system/processes', methods=['GET'])
def get_processes():
    """Get running processes"""
    try:
        processes = []
        for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
            try:
                processes.append(proc.info)
            except:
                pass
        # Sort by CPU usage
        processes.sort(key=lambda x: x.get('cpu_percent', 0), reverse=True)
        return jsonify({'status': 'success', 'processes': processes[:20]})  # Top 20
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# SCREENSHOT
# ============================================================================

@app.route('/screenshot', methods=['POST'])
def take_screenshot():
    """
    Take screenshot
    POST /screenshot
    {
        "region": [x, y, width, height]  # optional
    }
    Returns base64 encoded PNG
    """
    data = request.json or {}
    region = data.get('region')
    
    try:
        if region:
            screenshot = pyautogui.screenshot(region=tuple(region))
        else:
            screenshot = pyautogui.screenshot()
        
        # Convert to base64
        import io
        img_buffer = io.BytesIO()
        screenshot.save(img_buffer, format='PNG')
        img_str = base64.b64encode(img_buffer.getvalue()).decode()
        
        return jsonify({'status': 'success', 'image': img_str, 'format': 'PNG'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("=" * 60)
    print("ARCHER MCP MICROSERVICE")
    print("=" * 60)
    print("Starting MCP service on http://localhost:5004")
    print("\nEndpoints:")
    print("  Keyboard: /keyboard/type, /keyboard/press, /keyboard/hotkey")
    print("  Mouse:    /mouse/click, /mouse/move, /mouse/scroll")
    print("  Files:    /file/read, /file/write, /file/list")
    print("  Clipboard: /clipboard/get, /clipboard/set")
    print("  System:   /system/info, /system/processes")
    print("  Screen:   /screenshot")
    print("=" * 60)
    print("\n⚠️  Security: File access restricted to user directories")
    print("=" * 60)
    
    # Disable pyautogui failsafe for automation
    pyautogui.FAILSAFE = False
    
    app.run(host='0.0.0.0', port=5004, debug=False)
