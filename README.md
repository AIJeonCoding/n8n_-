# n8n + Claude Code 자동화 키트

> 매일 09:00 KST에 공식 AI 블로그 → 한국어 요약 → 티스토리 자동 발행, 그리고 CJ대한통운 택배 추적까지 — **n8n 워크플로우 + 호스트 작은 Python 서버 두 개**로 끝낸 셋업 통째로.

유튜브 채널 **빠른개발소식**의 "Claude Code 자동화 시리즈 (전 5편)"에서 공개한 실제 운영 코드입니다.

---

## 📺 시리즈 (전 5편)

| 편 | 주제 | 링크 |
|---|---|---|
| 1편 | URL 앞에 r.jina.ai 한 줄 — 본문 마크다운 자동 추출 | https://youtube.com/shorts/MlACYAIBisI |
| 2편 | n8n에서 Gmail SMTP 알림 5분 셋업 | https://youtube.com/shorts/XqPnXjF7vts |
| 3편 | Playwright + 카카오 쿠키로 티스토리 자동 발행 | https://youtube.com/shorts/dHBbgzV5O5o |
| 4편 | CJ대한통운 택배 추적을 Claude Code가 짠 Playwright로 자동화 | https://youtube.com/shorts/f2LfTrOSxI8 |
| 5편 | n8n + Claude Code로 워크플로우 JSON 한방에 만들기 (마무리) | https://youtube.com/shorts/qW6HWhMxQ0A |

---

## 🏗️ 시스템 구조

```
              매일 09:00 KST 트리거
                       │
                       ▼
        ┌──────────────────────────────────┐
        │  n8n (Docker, 5678)              │
        │  워크플로우 엔진 + GUI            │
        └──────┬───────────────────────────┘
               │
        ┌──────┼──────┐
        ▼      ▼      ▼
       RSS  r.jina.ai  Gemini Flash       ← 외부 API
        │      │      │                      (요약 한국어화)
        └──────┼──────┘
               ▼
   ┌──────────────────────────┐
   │ 호스트 publish_server     │  ← 검증된 코드는 호스트에
   │      포트 5679            │     n8n은 HTTP 한 번 POST
   └────────────┬─────────────┘
                ▼
     Playwright + 카카오 쿠키
                │
                ▼
        aiautomate.tistory.com 발행

──────────────────────────────────────

   택배 추적 별도 파이프 (4편)
        │
        ▼  HTTP POST
   ┌──────────────────────────┐
   │ 호스트 cj_tracker_server  │  ← Playwright로 CJ 사이트 직접
   │      포트 5680            │
   └────────────┬─────────────┘
                ▼
   결과 → Gmail SMTP (2편 셋업 재사용)
```

**핵심 설계 원칙**
- **n8n**(Docker)은 워크플로우만, 무거운 브라우저 자동화는 **호스트 Python 서버**에 분리
- 둘 사이 인터페이스는 단순 HTTP — 컨테이너 갈아끼워도 발행 로직 영향 없음
- 카카오 쿠키 같은 민감 자산은 호스트 파일에만 (Docker 이미지엔 안 들어감)

---

## 📁 폴더 구조

```
n8n_-/
├── README.md                       이 파일
├── LICENSE                         MIT
├── .gitignore                      (.env, 쿠키 파일, 토큰 제외)
├── docker-compose.yml              n8n 컨테이너 정의
├── .env.example                    GEMINI_API_KEY 슬롯
├── start.sh                        publish_server + n8n 동시 기동
│
├── workflows/                      n8n에 import할 워크플로우 JSON
│   ├── blog-rss-to-tistory.json    1·3편: RSS → 요약 → 티스토리
│   ├── tracking-to-email.json      4편: tracker.delivery → 메일 (간단판)
│   └── cj-tracking-to-email.json   4편: CJ 직접 크롤링 → 메일 (Playwright판)
│
└── scripts/                        호스트에서 돌릴 Python 서버
    ├── publish_server.py           (5679) n8n에서 호출, 티스토리 발행
    ├── tistory_post.py             Playwright + 카카오 쿠키 실제 발행
    ├── cj_tracker.py               CJ 운송장 → JSON (Playwright + 네트워크 가로채기)
    └── cj_tracker_server.py        (5680) n8n에서 호출, cj_tracker 실행
```

---

## 🚀 5분 시작 가이드

### 1. 사전 준비
- macOS + Docker Desktop
- Python 3.10+ + Playwright (`pip install playwright && python3 -m playwright install chromium`)
- Google AI Studio에서 Gemini API 키 발급: https://aistudio.google.com/apikey
- 티스토리 카카오 로그인 (한 번만 수동, 쿠키 저장)

### 2. 클론 & 키 등록
```bash
git clone https://github.com/AIJeonCoding/n8n_-.git
cd n8n_-

cp .env.example .env
# .env 열어서 GEMINI_API_KEY=AIzaSy... 채우기
```

### 3. 호스트 서버 + n8n 동시 기동
```bash
chmod +x start.sh
./start.sh
```
- n8n GUI: http://localhost:5678
- publish_server: 포트 5679
- (택배 추적 쓸 거면) `python3 scripts/cj_tracker_server.py &` 별도 기동, 포트 5680

### 4. 워크플로우 import (n8n GUI)
- **+ → Import from File** → `workflows/blog-rss-to-tistory.json`
- 마지막 노드(Send Email or Publish to Tistory)에 본인 SMTP / publish_server credential 매핑
- 우상단 **Execute workflow** 한 번 → 노드별 ✓ 통과 확인

### 5. 매일 자동화 ON
- 워크플로우 우상단 **Active** 토글 → 매일 09:00 KST 자동 실행

---

## 💰 비용

| 항목 | 가격 |
|---|---|
| n8n self-host | **무료** |
| Docker Desktop | **무료** (개인) |
| r.jina.ai (1편) | 무료 (분당 20, 가입 시 200) |
| Gemini 2.5 Flash | 1글당 약 5~7원 (월 1글/일이면 200원 미만) |
| Gmail SMTP | 무료 (하루 500통 한도) |
| **합계** | **하루 1글 발행 시 월 200원 미만** |

---

## ⚠️ 자주 걸리는 함정 (직접 겪은 것)

| 증상 | 해결 |
|---|---|
| n8n에서 Gmail SMTP `Connection closed unexpectedly` (ECONNECTION) | **Port 465 + Secure ON** 짝 맞추기. 587이면 Secure OFF |
| 앱 비밀번호 입력해도 로그인 실패 | 16자리 발급 시 표시되는 공백을 **반드시 제거**, User에 도메인(@gmail.com) 포함 |
| Playwright 첫 실행 시 `Executable doesn't exist` | `python3 -m playwright install chromium` |
| n8n 컨테이너 안에서 호스트 못 부름 | `localhost` 대신 **`host.docker.internal:포트`** + compose에 `extra_hosts: ["host.docker.internal:host-gateway"]` |
| `.env` 변경했는데 환경변수 반영 안 됨 | `docker compose down && docker compose up -d` (`restart`만 하면 .env 안 읽힘) |
| 티스토리 카카오 로그인 자동화 | 자동화로 안 됨. 한 번 수동 로그인 후 쿠키 저장 (`tistory_post.py login`) |
| n8n CLI `import:workflow` 가 DB에 반영 안 됨 | 1.x 멀티테넌시 정책. **GUI에서 Import from File** 사용 |

---

## 🧩 워크플로우별 메모

### blog-rss-to-tistory.json
- Schedule (09:00 KST) → RSS Read (Anthropic 등) → 24h 내 1건 추출 → r.jina.ai 본문 → Gemini Flash 한국어 요약 → publish_server POST
- RSS 피드 추가하려면 Anthropic 노드 복사 → URL만 변경 → Merge 노드로 합치기

### cj-tracking-to-email.json
- Manual Trigger → 운송장 목록(코드 노드 하드코딩) → cj_tracker_server POST → 결과 JSON → HTML 본문 조립 → Gmail SMTP 발송
- 실제 운송장 번호로 코드 노드 수정 후 Execute

### tracking-to-email.json
- 동일 흐름, 단 tracker.delivery 공개 GraphQL 사용 (CJ 외 다른 택배사도 됨)
- 단점: 비공식 커뮤니티 API라 안정성 낮음

---

## 🛠 호스트 서버 메모

### publish_server.py (5679)
- n8n에서 `POST /publish { title, content, tags }` 받으면 `tistory_post.py` 호출
- 발행 결과를 JSON으로 응답
- 백업: 발행 직전 HTML을 `output/blog/post_*.html`에 저장

### cj_tracker_server.py (5680)
- n8n에서 `POST /track { invcNo }` 받으면 `cj_tracker.py` 호출
- Playwright로 cjlogistics.com 접속 → AJAX 응답 가로채기 + DOM 폴백 → JSON 응답

### tistory_post.py
- Playwright로 카카오 쿠키 입고 글쓰기 페이지 → 제목·본문·태그 입력 → 발행
- 첫 실행: `python3 tistory_post.py login` (수동 카카오 로그인 → 쿠키 저장)
- 이후: `python3 tistory_post.py post <블로그명> <제목> <html경로>`

### cj_tracker.py
- CJ대한통운 추적 페이지가 SPA여서 단순 HTTP POST로 안 됨
- 해법: Playwright로 실제 브라우저 띄우고, 네트워크 응답을 캡처해서 JSON 추출
- DOM 폴백 로직도 포함 — 사이트 구조 변경 시 부분 회복

---

## 🎬 다음 시리즈 후보 (채널 메모)

- Self-healing scraper — Playwright 셀렉터가 깨졌을 때 AI가 자동 수정
- 슬랙/디스코드 알림 + 워크플로우 결과 추적 보드
- 여러 RSS dedup + 점수 매겨 상위 N개만 발행

---

## 📝 라이선스

MIT — 자유롭게 사용·수정·재배포 가능. 본인 프로젝트에 적용한 후기 환영합니다.
