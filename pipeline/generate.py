#!/usr/bin/env python3
"""
ComfyUI Automated Generation Pipeline
Usage:
    python3 generate.py --prompt "cinematic photo of a modern coffee shop" --width 1024 --height 1024
    COMFYUI_SERVER_URL="https://your-ngrok-or-runpod-url" python3 generate.py ...
"""
import os
import sys
import json
import argparse
import random
from typing import Optional
from comfy_client import ComfyUIClient

DEFAULT_WORKFLOW = {
    "3": {
        "class_type": "KSampler",
        "inputs": {
            "cfg": 7.0,
            "denoise": 1.0,
            "latent_image": ["5", 0],
            "model": ["4", 0],
            "negative": ["7", 0],
            "positive": ["6", 0],
            "sampler_name": "euler",
            "scheduler": "normal",
            "seed": 0,
            "steps": 20
        }
    },
    "4": {
        "class_type": "CheckpointLoaderSimple",
        "inputs": {
            "ckpt_name": "v1-5-pruned-emaonly.safetensors"
        }
    },
    "5": {
        "class_type": "EmptyLatentImage",
        "inputs": {
            "batch_size": 1,
            "height": 512,
            "width": 512
        }
    },
    "6": {
        "class_type": "CLIPTextEncode",
        "inputs": {
            "clip": ["4", 1],
            "text": "masterpiece, best quality, ultra-detailed"
        }
    },
    "7": {
        "class_type": "CLIPTextEncode",
        "inputs": {
            "clip": ["4", 1],
            "text": "worst quality, low quality, bad anatomy, bad hands, blurry"
        }
    },
    "8": {
        "class_type": "VAEDecode",
        "inputs": {
            "samples": ["3", 0],
            "vae": ["4", 2]
        }
    },
    "9": {
        "class_type": "SaveImage",
        "inputs": {
            "filename_prefix": "Pickle_ComfyUI",
            "images": ["8", 0]
        }
    }
}

def generate_image(prompt_text: str,
                   negative_text: str = "worst quality, low quality, blurry",
                   width: int = 512,
                   height: int = 512,
                   steps: int = 20,
                   cfg: float = 7.0,
                   seed: Optional[int] = None,
                   server_url: Optional[int] = None,
                   workflow_file: Optional[int] = None) -> list:
    client = ComfyUIClient(server_url)
    
    if not client.check_health():
        print(f"❌ ComfyUI 서버({client.server_address})에 연결할 수 없습니다.")
        print("💡 ComfyUI 서버를 실행한 뒤 URL을 지정해 주세요. 예: export COMFYUI_SERVER_URL='http://...'")
        return []

    if workflow_file and os.path.exists(workflow_file):
        with open(workflow_file, "r", encoding="utf-8") as f:
            workflow = json.load(f)
    else:
        workflow = json.loads(json.dumps(DEFAULT_WORKFLOW))

    actual_seed = seed if seed is not None else random.randint(1, 1000000000)

    # Inject parameters into standard nodes
    for nid, node in workflow.items():
        ctype = node.get("class_type")
        inputs = node.get("inputs", {})
        if ctype == "KSampler":
            inputs["seed"] = actual_seed
            inputs["steps"] = steps
            inputs["cfg"] = cfg
        elif ctype == "EmptyLatentImage":
            inputs["width"] = width
            inputs["height"] = height
        elif ctype == "CLIPTextEncode":
            # Node 6 is positive, 7 is negative in default template
            if nid == "6" or "positive" in node.get("_meta", {}).get("title", "").lower():
                inputs["text"] = prompt_text
            elif nid == "7" or "negative" in node.get("_meta", {}).get("title", "").lower():
                inputs["text"] = negative_text

    print(f"🚀 ComfyUI 작업 큐 등록 중... (Seed: {actual_seed})")
    queue_res = client.queue_prompt(workflow)
    prompt_id = queue_res.get("prompt_id")
    if not prompt_id:
        print("❌ 작업 등록 실패:", queue_res)
        return []

    print(f"⏳ 생성 대기 중... (Prompt ID: {prompt_id})")
    history = client.wait_for_execution(prompt_id)
    
    print("📥 결과 파일 다운로드 중...")
    files = client.download_outputs(history, output_dir="downloads")
    print(f"✅ 다운로드 완료 ({len(files)}개):", files)
    return files

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="ComfyUI Automated Generation")
    parser.add_argument("--prompt", type=str, default="a cozy modern studio, warm lighting, 8k resolution", help="Positive prompt")
    parser.add_argument("--negative", type=str, default="blurry, low quality, distorted", help="Negative prompt")
    parser.add_argument("--width", type=int, default=512, help="Image width")
    parser.add_argument("--height", type=int, default=512, help="Image height")
    parser.add_argument("--steps", type=int, default=20, help="Sampling steps")
    parser.add_argument("--cfg", type=float, default=7.0, help="CFG scale")
    parser.add_argument("--server", type=str, default=None, help="ComfyUI Server URL")
    args = parser.parse_args()

    generate_image(
        prompt_text=args.prompt,
        negative_text=args.negative,
        width=args.width,
        height=args.height,
        steps=args.steps,
        cfg=args.cfg,
        server_url=args.server
    )
