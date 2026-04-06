# Instagram Auto Reply

FastAPI 기반 인스타 댓글 자동화 서버입니다.

## 기능
- Instagram webhook 검증
- 댓글 이벤트 수신
- `1 / 2 / 3` 규칙 매칭
- private reply 또는 public reply 전송
- SQLite 기반 중복 처리 방지

## 프로젝트 구조

```text
ig-auto-reply/
├── app/
│   ├── main.py
│   ├── api/
│   │   └── webhook.py
│   ├── core/
│   │   └── config.py
│   ├── services/
│   │   ├── instagram_service.py
│   │   └── rule_engine.py
│   ├── db/
│   │   ├── models.py
│   │   ├── session.py
│   │   └── crud.py
│   └── utils/
│       └── logger.py
├── .env
├── requirements.txt
└── README.md