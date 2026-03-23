# instagram-auto-reply

Instagram 댓글 이벤트를 받아 자동 private reply를 보내는 개인용 MVP

## Stack
- FastAPI
- SQLite
- Meta Instagram API
- Cloudflare Tunnel

## Local Run
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload