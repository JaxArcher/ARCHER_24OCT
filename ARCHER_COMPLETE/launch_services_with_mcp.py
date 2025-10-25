"""
ARCHER Unified Service Launcher
Starts all microservices and monitors their health
"""

import subprocess
import time
import requests
import sys
from pathlib import Path

SERVICES = {
    'tts': {
        'name': 'TTS Service',
        'venv': 'venv_tts',
        'script': 'service_tts.py',
        'port': 5001,
        'icon': '🎤'
    },
    'memory': {
        'name': 'Memory Service',
        'venv': 'venv_memory',
        'script': 'service_memory.py',
        'port': 5002,
        'icon': '🧠'
    },
    'vision': {
        'name': 'Vision Service',
        'venv': 'venv_vision',
        'script': 'service_vision.py',
        'port': 5003,
        'icon': '👁️'
    },
    'mcp': {
        'name': 'MCP PC Control',
        'venv': 'venv_mcp',
        'script': 'service_mcp.py',
        'port': 5004,
        'icon': '🎮'
    }
}

processes = {}

def print_banner():
    print("\n" + "=" * 70)
    print("""
    ╔═╗╦═╗╔═╗╦ ╦╔═╗╦═╗
    ╠═╣╠╦╝║  ╠═╣║╣ ╠╦╝
    ╩ ╩╩╚═╚═╝╩ ╩╚═╝╩╚═
    Microservices Architecture
    """)
    print("=" * 70 + "\n")

def check_venv_exists(venv_name):
    """Check if virtual environment exists"""
    return Path(venv_name).exists()

def start_service(service_key, service_info):
    """Start a microservice"""
    venv_path = Path(service_info['venv'])
    python_path = venv_path / 'Scripts' / 'python.exe'
    script_path = Path(service_info['script'])
    
    if not venv_path.exists():
        print(f"❌ {service_info['icon']} {service_info['name']}: Virtual environment not found")
        print(f"   Run setup_multi_env.ps1 first!")
        return None
    
    if not script_path.exists():
        print(f"❌ {service_info['icon']} {service_info['name']}: Script {script_path} not found")
        return None
    
    print(f"🚀 {service_info['icon']} Starting {service_info['name']}...")
    
    try:
        process = subprocess.Popen(
            [str(python_path), str(script_path)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            creationflags=subprocess.CREATE_NEW_CONSOLE if sys.platform == 'win32' else 0
        )
        time.sleep(2)  # Give it time to start
        
        # Check if it started successfully
        if check_health(service_info['port']):
            print(f"✅ {service_info['icon']} {service_info['name']} running on port {service_info['port']}")
            return process
        else:
            print(f"⚠️  {service_info['icon']} {service_info['name']} started but not responding")
            return process
            
    except Exception as e:
        print(f"❌ {service_info['icon']} Failed to start {service_info['name']}: {e}")
        return None

def check_health(port):
    """Check if service is healthy"""
    try:
        response = requests.get(f"http://localhost:{port}/health", timeout=2)
        return response.status_code == 200
    except:
        return False

def monitor_services():
    """Monitor service health"""
    print("\n" + "=" * 70)
    print("📊 SERVICE STATUS")
    print("=" * 70)
    
    all_healthy = True
    for key, info in SERVICES.items():
        if key in processes and processes[key]:
            healthy = check_health(info['port'])
            status = "✅ Healthy" if healthy else "❌ Not responding"
            print(f"{info['icon']} {info['name']:20} | Port {info['port']} | {status}")
            if not healthy:
                all_healthy = False
        else:
            print(f"{info['icon']} {info['name']:20} | Not running")
            all_healthy = False
    
    print("=" * 70)
    return all_healthy

def stop_services():
    """Stop all services"""
    print("\n🛑 Stopping all services...")
    for key, process in processes.items():
        if process:
            try:
                process.terminate()
                process.wait(timeout=5)
                print(f"✅ {SERVICES[key]['icon']} {SERVICES[key]['name']} stopped")
            except:
                process.kill()
                print(f"⚠️  {SERVICES[key]['icon']} {SERVICES[key]['name']} force killed")

def main():
    print_banner()
    
    # Check if environments exist
    missing = []
    for key, info in SERVICES.items():
        if not check_venv_exists(info['venv']):
            missing.append(info['venv'])
    
    if missing:
        print("❌ Missing virtual environments:")
        for venv in missing:
            print(f"   - {venv}")
        print("\n💡 Run this command first:")
        print("   PowerShell -ExecutionPolicy Bypass -File .\\setup_multi_env.ps1")
        return
    
    # Start services
    print("🚀 Starting ARCHER microservices...\n")
    for key, info in SERVICES.items():
        process = start_service(key, info)
        if process:
            processes[key] = process
    
    # Initial health check
    time.sleep(3)
    monitor_services()
    
    # Keep running and monitoring
    try:
        print("\n💡 Services running. Press Ctrl+C to stop all services.")
        print("   Monitor at: http://localhost:5001/health (TTS)")
        print("   Monitor at: http://localhost:5002/health (Memory)")
        print("   Monitor at: http://localhost:5003/health (Vision)")
        print("\n")
        
        while True:
            time.sleep(30)  # Check every 30 seconds
            if not monitor_services():
                print("\n⚠️  Some services are down!")
            
    except KeyboardInterrupt:
        print("\n\n🛑 Shutdown requested...")
        stop_services()
        print("\n✅ All services stopped. Goodbye! 👋\n")

if __name__ == "__main__":
    main()
