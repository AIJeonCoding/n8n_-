#!/usr/bin/env python3
"""CJ대한통운 운송장 추적 (Playwright).

CJ 웹사이트가 SPA라서 내부 AJAX 응답을 가로채 데이터를 얻는다.
DOM 셀렉터 의존도를 낮춰 사이트 HTML 변경에 상대적으로 강함.

사용법:
    python3 cj_tracker.py <운송장번호>
    → JSON 출력

또는 모듈로:
    from cj_tracker import track
    result = track("1234567890")
"""
import json
import re
import sys
from playwright.sync_api import sync_playwright


TRACKING_URL = "https://www.cjlogistics.com/ko/tool/parcel/tracking"


def track(invc_no: str, timeout_ms: int = 20000) -> dict:
    """운송장 번호로 CJ대한통운 조회 후 상태·이벤트 목록 반환."""
    invc_no = str(invc_no).strip().replace("-", "").replace(" ", "")
    if not invc_no.isdigit():
        return {"ok": False, "error": "운송장 번호는 숫자만 가능합니다", "invcNo": invc_no}

    captured = []

    def on_response(resp):
        try:
            url = resp.url.lower()
            if ("tracking" in url or "parcel" in url) and resp.status == 200:
                ct = (resp.headers or {}).get("content-type", "")
                if "json" in ct:
                    body = resp.json()
                    captured.append({"url": resp.url, "body": body})
        except Exception:
            pass

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
            locale="ko-KR",
        )
        page = ctx.new_page()
        page.on("response", on_response)

        try:
            page.goto(TRACKING_URL, wait_until="domcontentloaded", timeout=timeout_ms)
        except Exception as e:
            browser.close()
            return {"ok": False, "error": f"페이지 로드 실패: {e}"}

        # 운송장 입력 필드 — 가능한 후보 셀렉터 순회
        input_candidates = [
            'input[name="paramInvcNo"]',
            'input[placeholder*="운송장"]',
            'input[type="text"]',
        ]
        input_el = None
        for sel in input_candidates:
            try:
                if page.locator(sel).first.is_visible(timeout=2000):
                    input_el = page.locator(sel).first
                    break
            except Exception:
                continue

        if input_el is None:
            browser.close()
            return {"ok": False, "error": "운송장 입력 필드를 찾지 못했습니다 (사이트 구조 변경 가능)"}

        input_el.fill(invc_no)
        # 조회 버튼 — 엔터로 제출 (버튼 셀렉터 다양성 회피)
        input_el.press("Enter")

        # AJAX 응답 대기 (최대 timeout)
        page.wait_for_timeout(3500)

        # 결과 영역이 그려질 때까지 조금 더 대기
        try:
            page.wait_for_selector("table, .tracking-result, .parcel-detail", timeout=8000)
        except Exception:
            pass

        # DOM에서 텍스트 긁어 폴백 파싱
        dom_text = ""
        try:
            dom_text = page.locator("body").inner_text(timeout=3000)
        except Exception:
            pass

        browser.close()

    # 1) AJAX 가로채기 결과 우선
    parsed = parse_captured(captured)
    if parsed:
        parsed["invcNo"] = invc_no
        parsed["ok"] = True
        return parsed

    # 2) DOM 텍스트 폴백
    dom_parsed = parse_dom_text(dom_text, invc_no)
    if dom_parsed:
        return dom_parsed

    return {
        "ok": False,
        "error": "조회 결과를 파싱하지 못했습니다",
        "invcNo": invc_no,
        "capturedCount": len(captured),
        "domSnippet": dom_text[:400],
    }


def parse_captured(captured: list) -> dict:
    """AJAX 응답 리스트에서 추적 결과 JSON을 뽑는다.
    CJ는 응답 구조를 자주 바꿔서, 예상 키들을 케이스별로 찾는다."""
    for item in captured:
        body = item.get("body")
        if not isinstance(body, dict):
            continue

        # 후보 key 패턴
        payload = (
            body.get("data")
            or body.get("parcelResultMap")
            or body.get("result")
            or body
        )
        if isinstance(payload, dict):
            events_raw = (
                payload.get("pgsSrvcVehcInfoList")
                or payload.get("prcsInfoList")
                or payload.get("deliverInfoList")
                or payload.get("events")
            )
            if events_raw and isinstance(events_raw, list):
                events = []
                for e in events_raw:
                    if not isinstance(e, dict):
                        continue
                    events.append({
                        "time": e.get("regDt") or e.get("trackDt") or e.get("time") or "",
                        "status": e.get("crgNm") or e.get("statusNm") or e.get("status") or "",
                        "location": e.get("regBranNm") or e.get("location") or "",
                        "description": e.get("nsDlvNm") or e.get("description") or "",
                    })

                last = events[-1] if events else {}
                return {
                    "currentStatus": last.get("status", ""),
                    "currentLocation": last.get("location", ""),
                    "currentTime": last.get("time", ""),
                    "events": events,
                    "raw": payload,
                }
    return {}


def parse_dom_text(text: str, invc_no: str) -> dict:
    """DOM 전체 텍스트에서 상태·이벤트 힌트를 찾는 최후 폴백."""
    if not text:
        return {}
    # 대표적인 상태 키워드
    status_keywords = ["배송완료", "배송출발", "간선상차", "간선하차", "집하", "접수"]
    found_status = next((k for k in status_keywords if k in text), None)
    if not found_status:
        return {}
    return {
        "ok": True,
        "invcNo": invc_no,
        "currentStatus": found_status,
        "currentLocation": "",
        "currentTime": "",
        "events": [],
        "note": "DOM 텍스트 폴백 결과 — 정확도 낮음",
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: python3 cj_tracker.py <운송장번호>")
        sys.exit(1)
    result = track(sys.argv[1])
    print(json.dumps(result, ensure_ascii=False, indent=2))
