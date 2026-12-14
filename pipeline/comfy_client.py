"""
ComfyUI API Client
- Connects to any running ComfyUI instance (Local, RunPod, ngrok, etc.)
- Queues prompts, monitors execution via WebSocket, and downloads generated images/videos.
"""
import os
import sys
import json
import time
import urllib.request
import urllib.parse
from typing import Dict, Any, Optional, List

try:
    import websocket
except ImportError:
    websocket = None

class ComfyUIClient:
    def __init__(self, server_address: Optional[str] = None):
        # Defaults to COMFYUI_SERVER_URL env or localhost:8188
        self.server_address = server_address or os.getenv("COMFYUI_SERVER_URL", "http://127.0.0.1:8188")
        self.server_address = self.server_address.rstrip("/")
        # Extract host:port for websocket
        parsed = urllib.parse.urlparse(self.server_address)
        self.host = parsed.netloc or parsed.path
        self.ws_scheme = "wss" if parsed.scheme == "https" else "ws"
        self.http_scheme = parsed.scheme or "http"
        self.client_id = f"pickle_client_{int(time.time())}"

    def check_health(self) -> bool:
        """Check if ComfyUI server is reachable."""
        try:
            url = f"{self.server_address}/system_stats"
            req = urllib.request.Request(url, headers={"User-Agent": "Pickle-ComfyUI-Client"})
            with urllib.request.urlopen(req, timeout=3) as resp:
                return resp.status == 200
        except Exception:
            return False

    def get_system_stats(self) -> Dict[str, Any]:
        """Fetch system and device stats from ComfyUI."""
        url = f"{self.server_address}/system_stats"
        req = urllib.request.Request(url, headers={"User-Agent": "Pickle-ComfyUI-Client"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def queue_prompt(self, workflow_prompt: Dict[str, Any]) -> Dict[str, Any]:
        """Submit a prompt/workflow JSON to ComfyUI queue."""
        p = {"prompt": workflow_prompt, "client_id": self.client_id}
        data = json.dumps(p).encode("utf-8")
        req = urllib.request.Request(
            f"{self.server_address}/prompt",
            data=data,
            headers={"Content-Type": "application/json", "User-Agent": "Pickle-ComfyUI-Client"}
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def get_history(self, prompt_id: str) -> Dict[str, Any]:
        """Get execution history for a given prompt_id."""
        url = f"{self.server_address}/history/{prompt_id}"
        req = urllib.request.Request(url, headers={"User-Agent": "Pickle-ComfyUI-Client"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def get_view_file(self, filename: str, subfolder: str = "", folder_type: str = "output") -> bytes:
        """Download output file bytes."""
        params = urllib.parse.urlencode({"filename": filename, "subfolder": subfolder, "type": folder_type})
        url = f"{self.server_address}/view?{params}"
        req = urllib.request.Request(url, headers={"User-Agent": "Pickle-ComfyUI-Client"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.read()

    def wait_for_execution(self, prompt_id: str, poll_interval: float = 1.0, timeout: int = 300) -> Dict[str, Any]:
        """Poll history until execution finishes or times out."""
        start = time.time()
        while time.time() - start < timeout:
            history = self.get_history(prompt_id)
            if prompt_id in history:
                return history[prompt_id]
            time.sleep(poll_interval)
        raise TimeoutError(f"ComfyUI execution timed out after {timeout} seconds for prompt_id: {prompt_id}")

    def download_outputs(self, prompt_history: Dict[str, Any], output_dir: str = "downloads") -> List[str]:
        """Download all generated output files and return saved local paths."""
        os.makedirs(output_dir, exist_ok=True)
        saved_files = []
        outputs = prompt_history.get("outputs", {})
        for node_id, node_output in outputs.items():
            if "images" in node_output:
                for img in node_output["images"]:
                    fname = img["filename"]
                    data = self.get_view_file(fname, img.get("subfolder", ""), img.get("type", "output"))
                    local_path = os.path.join(output_dir, fname)
                    with open(local_path, "wb") as f:
                        f.write(data)
                    saved_files.append(local_path)
            if "gifs" in node_output:
                for gif in node_output["gifs"]:
                    fname = gif["filename"]
                    data = self.get_view_file(fname, gif.get("subfolder", ""), gif.get("type", "output"))
                    local_path = os.path.join(output_dir, fname)
                    with open(local_path, "wb") as f:
                        f.write(data)
                    saved_files.append(local_path)
        return saved_files

if __name__ == "__main__":
    client = ComfyUIClient()
    print(f"Target ComfyUI Server: {client.server_address}")
    healthy = client.check_health()
    print(f"Server Reachable: {healthy}")
    if healthy:
        try:
            print("System stats:", json.dumps(client.get_system_stats(), indent=2))
        except Exception as e:
            print("Stats error:", e)
