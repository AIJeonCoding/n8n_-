import json
import sys
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

COOKIE_PATH = Path(__file__).parent / "tistory_cookies.json"

def save_cookies(context):
    cookies = context.cookies()
    COOKIE_PATH.write_text(json.dumps(cookies, ensure_ascii=False, indent=2))

def load_cookies(context):
    if COOKIE_PATH.exists():
        cookies = json.loads(COOKIE_PATH.read_text())
        context.add_cookies(cookies)
        return True
    return False

def login_and_save(page, context):
    page.goto("https://www.tistory.com/auth/login")
    page.click("a.btn_login.link_kakao_id")
    print("카카오 로그인을 완료해주세요. (30초 대기)")
    page.wait_for_url("**/tistory.com/**", timeout=60000)
    save_cookies(context)
    print("로그인 성공! 쿠키가 저장되었습니다.")

def post_article(blog_name, title, content, tags=None, headless=True):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context()

        has_cookies = load_cookies(context)
        page = context.new_page()

        if has_cookies:
            page.goto("https://www.tistory.com")
            if "login" in page.url:
                print("쿠키 만료됨. 재로그인 필요.")
                login_and_save(page, context)
        else:
            print("첫 로그인이 필요합니다.")
            login_and_save(page, context)

        editor_url = f"https://{blog_name}.tistory.com/manage/newpost"
        page.goto(editor_url)
        page.wait_for_load_state("networkidle")

        # 제목 입력
        title_input = page.locator("#post-title-inp")
        title_input.click()
        title_input.fill(title)

        # iframe 에디터에 본문 입력
        iframe = page.frame_locator("#editor-tistory_ifr")
        body = iframe.locator("body")
        body.wait_for(timeout=5000)
        page.wait_for_timeout(1000)
        body.click()
        page.evaluate("""(html) => {
            const iframe = document.querySelector('#editor-tistory_ifr');
            const doc = iframe.contentDocument || iframe.contentWindow.document;
            doc.body.innerHTML = html;
        }""", content)

        # 태그 입력
        if tags:
            tag_input = page.locator("#tagText, input.tf_tag, input[placeholder*='태그']")
            if tag_input.is_visible(timeout=3000):
                for tag in tags:
                    tag_input.fill(tag)
                    tag_input.press("Enter")
                    page.wait_for_timeout(300)

        # 완료 버튼 클릭 → 발행 레이어 열기
        page.wait_for_timeout(1000)
        page.locator("#publish-layer-btn").click()
        page.wait_for_timeout(2000)

        # 공개 라디오 버튼 클릭
        page.locator("#open20").click()
        page.wait_for_timeout(2000)

        # "공개 발행" 버튼이 나타날 때까지 대기 후 클릭
        publish_btn = page.locator("button:has-text('공개 발행')")
        publish_btn.wait_for(state="visible", timeout=5000)
        publish_btn.click()
        page.wait_for_timeout(5000)
        print(f"포스팅 완료! → https://{blog_name}.tistory.com")

        save_cookies(context)
        browser.close()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("사용법:")
        print("  첫 로그인:  python3 tistory_post.py login <블로그이름>")
        print("  글 발행:    python3 tistory_post.py post <블로그이름> <제목> <HTML파일경로> [태그1,태그2]")
        sys.exit(1)

    command = sys.argv[1]

    if command == "login":
        blog_name = sys.argv[2] if len(sys.argv) > 2 else "myblog"
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False)
            context = browser.new_context()
            page = context.new_page()
            page.goto("https://www.tistory.com/auth/login")
            print("카카오 로그인을 완료해주세요. (2분 대기)")
            print("로그인 후 티스토리 메인이 보이면 자동 저장됩니다.")
            try:
                page.wait_for_url("**/tistory.com/", timeout=120000)
            except:
                pass
            save_cookies(context)
            print("쿠키 저장 완료!")
            input("엔터를 누르면 브라우저가 닫힙니다...")
            browser.close()
        print("다음부터는 자동 로그인됩니다.")

    elif command == "post":
        blog_name = sys.argv[2]
        title = sys.argv[3]
        content_path = sys.argv[4]
        tags = sys.argv[5].split(",") if len(sys.argv) > 5 else None

        content = Path(content_path).read_text(encoding="utf-8")
        post_article(blog_name, title, content, tags, headless=False)
