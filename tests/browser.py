from playwright.sync_api import sync_playwright
from pathlib import Path
import tempfile, shutil
ext=Path('extension').resolve()
out=Path('output/browser')
out.mkdir(parents=True,exist_ok=True)
with sync_playwright() as p,tempfile.TemporaryDirectory() as tmp:
    b=p.chromium.launch(executable_path=shutil.which("chromium"),args=["--autoplay-policy=no-user-gesture-required"])
    c=b.new_context()
    page=c.new_page()
    page.route("**/panel.html",lambda r:r.fulfill(content_type="text/html",body=(ext/"panel.html").read_text().replace("<script src=panel.js>", "<script>"+Path("tests/harness.js").read_text()+"</script><script src=panel.js>")))
    page.route("**/share.js",lambda r:r.fulfill(path=ext/"share.js"))
    page.route("**/panel.js",lambda r:r.fulfill(path=ext/"panel.js"))
    page.goto("http://127.0.0.1:8765/panel.html")
    page.on('pageerror',lambda e:print(e))
    downloads=[]
    page.on('download',lambda d: downloads.append(d))
    page.fill('#url','https://example.invalid/')
    page.click('#scan')
    assert '中止' in page.inner_text('#status')
    print('PASS invalid URL')
    page.fill('#url','http://127.0.0.1:8765/')
    page.click('#scan')
    page.wait_for_timeout(1500)
    print(page.locator('body').inner_text(),flush=True)
    page.check('#record')
    page.fill('#last','1')
    page.click('#start')
    page.wait_for_function("document.querySelector('#status').textContent.startsWith('播放完畢')",timeout=14000)
    assert len(downloads)==1
    print('PASS single')
    downloads.clear()
    page.fill('#last','2')
    page.click('#start',timeout=5000)
    for i in range(35):
        page.wait_for_timeout(500)
        s=page.inner_text('#status')
        print(s,flush=True)
        if s.startswith(('播放完畢','中止')):break
    for d in downloads:d.save_as(out/d.suggested_filename)
    print(page.evaluate('chrome.storage.local.get()'))
    c.close()
    assert len(downloads)==2 and s.startswith('播放完畢')
