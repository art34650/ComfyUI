# ComfyUI 자동화 파이프라인 (Pickle 연동)

이 파이프라인은 로컬 PC 또는 클라우드 GPU(RunPod, Vast.ai, Colab, ngrok 등)에서 실행 중인 ComfyUI 인스턴스에 접속하여 이미지/영상 생성을 자동으로 요청하고 결과물을 받아오는 모듈입니다.

## 1. 구성 파일
- `comfy_client.py`: ComfyUI REST/WebSocket API 통신 클라이언트 (상태 점검, 작업 큐 등록, 결과 다운로드)
- `generate.py`: 프롬프트, 해상도, 시드 등을 받아 자동으로 워크플로우를 주입하고 실행하는 CLI 스크립트
- `workflows/`: ComfyUI 웹 UI에서 `Save (API Format)`으로 내보낸 JSON 워크플로우 보관 폴더

## 2. 사용 방법

### (1) 서버 주소 설정
환경변수 또는 인자로 ComfyUI 서버 URL을 전달합니다.
```bash
export COMFYUI_SERVER_URL="http://127.0.0.1:8188"
# 또는 ngrok / 클라우드 주소:
# export COMFYUI_SERVER_URL="https://xxxx-xx-xx.ngrok-free.app"
```

### (2) 서버 상태 점검
```bash
python3 repos/ComfyUI/pipeline/comfy_client.py
```

### (3) 이미지 자동 생성
```bash
python3 repos/ComfyUI/pipeline/generate.py \
  --prompt "a cozy modern studio, warm lighting, 8k resolution" \
  --width 1024 \
  --height 1024 \
  --steps 25
```
결과물은 자동으로 `downloads/` 폴더에 저장됩니다.
