#!/bin/bash
# n8n + publish_server 동시 기동 스크립트
# 사용: ./start.sh

set -e
cd "$(dirname "$0")"

# 1. publish_server.py 백그라운드 실행 (이미 떠있으면 skip)
if ! lsof -ti tcp:5679 > /dev/null 2>&1; then
  echo "▶ publish_server.py 기동 (5679)"
  nohup python3 ../scripts/publish_server.py > /tmp/publish_server.log 2>&1 &
  sleep 2
else
  echo "✓ publish_server.py 이미 실행 중 (5679)"
fi

# 2. n8n 컨테이너 기동 (compose)
if [ ! -f .env ]; then
  echo "✗ .env 파일 없음. .env.example 참고해 만들고 GEMINI_API_KEY 입력 후 다시 실행."
  exit 1
fi

echo "▶ n8n 컨테이너 기동"
docker compose --env-file .env up -d

echo ""
echo "✅ 시작 완료"
echo "   n8n GUI:        http://localhost:5678"
echo "   publish_server: http://localhost:5679/publish"
echo "   로그 (n8n):     docker compose logs -f n8n"
echo "   로그 (publish): tail -f /tmp/publish_server.log"
echo ""
echo "다음 단계:"
echo "  1. http://localhost:5678 접속 → 워크플로우 생성"
echo "  2. 우측 상단 ⋯ → Import from File → workflows/blog-rss-to-tistory.json"
echo "  3. 첫 실행은 'Execute workflow' 버튼으로 수동 트리거 (검증)"
echo "  4. 정상 동작 확인 후 워크플로우 활성화 (Active 토글)"
