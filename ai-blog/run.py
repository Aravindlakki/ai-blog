import subprocess
import sys
import time
import os
import signal

def run_services():
    """Starts both FastAPI backend (port 8000) and Streamlit client (port 8501) simultaneously."""
    print("==================================================================")
    print("🚀 Starting AI Content Studio - Enterprise SaaS Services Platform")
    print("==================================================================")
    
    # Path settings
    python_exec = sys.executable
    cwd = os.path.dirname(os.path.abspath(__file__))
    
    # Define subprocess commands
    api_cmd = [
        python_exec, "-m", "uvicorn", "src.api.main:app",
        "--host", "127.0.0.1", "--port", "8000", "--log-level", "info"
    ]
    
    ui_cmd = [
        python_exec, "-m", "streamlit", "run", "app.py",
        "--server.port", "8501", "--server.address", "127.0.0.1"
    ]

    processes = []
    try:
        # 1. Start FastAPI Backend
        print("💡 Starting FastAPI REST API Service on http://127.0.0.1:8000 ...")
        api_proc = subprocess.Popen(api_cmd, cwd=cwd)
        processes.append(api_proc)
        
        # Give API a moment to spin up and bind port
        time.sleep(2)
        
        # 2. Start Streamlit UI Frontend
        print("💡 Starting Streamlit Frontend Portal on http://127.0.0.1:8501 ...")
        ui_proc = subprocess.Popen(ui_cmd, cwd=cwd)
        processes.append(ui_proc)

        print("\n🎉 Both services are running. Press Ctrl+C to terminate both concurrently.\n")
        
        # Keep orchestrator alive while child processes are running
        while True:
            for p in processes:
                if p.poll() is not None:
                    # One of the processes stopped
                    print(f"⚠️ Service process ended with code: {p.returncode}")
                    return
            time.sleep(1)

    except KeyboardInterrupt:
        print("\n🛑 Keyboard interrupt caught. Terminating all microservices...")
    finally:
        # Graceful cleanup
        for p in processes:
            if p.poll() is None:
                print(f"Stopping child process PID: {p.pid}")
                try:
                    # Send SIGINT / SIGTERM
                    if os.name == 'nt':
                        p.terminate()
                    else:
                        os.kill(p.pid, signal.SIGINT)
                except Exception:
                    p.kill()
        print("⚡ All processes stopped cleanly. Goodbye!")

if __name__ == "__main__":
    run_services()
