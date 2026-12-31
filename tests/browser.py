"""Optional UI smoke tests. Start app.py first."""

import json
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
    page = browser.new_page(offline=True, viewport={"width": 1280, "height": 920})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_content((ROOT / "Demo.html").read_text())
    page.click("#toggle")
    assert page.is_visible("#mask") and "046.JPG" in page.inner_text("#case")
    page.click("#miss")
    assert "Missed" in page.inner_text("#hit") and "inside" in page.inner_text("#hit")
    page.click("#edge")
    assert "edge" in page.inner_text("#decision") and page.is_disabled("#toggle")
    for w in [390, 1280]:
        page.set_viewport_size({"width": w, "height": 900})
        assert page.evaluate("document.documentElement.scrollWidth") == w
    for key, n in [
        ("below", 30),
        ("small", 169),
        ("false", 26),
        ("edge", 127),
        ("lost", 110),
        ("held", 59),
    ]:
        page.select_option("#group", key)
        assert page.inner_text("#count") == f"1 / {n}"
    page.select_option("#family", "pcb4")
    page.select_option("#group", "below")
    assert page.is_disabled("#next")
    assert (
        page.evaluate(
            """async()=>{let n=0;for(const r of rows){for(const [type,raw] of [['webp',r.photo],['png',r.mask]]){if(raw){const im=new Image();im.src='data:image/'+type+';base64,'+raw;await im.decode();n++}}}return n}"""
        )
        == 1202
    )
    print("Offline viewer OK", flush=True)
    page.context.set_offline(False)
    page.goto("http://127.0.0.1:8765")
    for sample, expected in [("A046", "alert"), ("A015", "below"), ("N0484", "below")]:
        page.set_input_files("#file", ROOT / f"samples/pcb1-{sample}.JPG")
        page.click("#run")
        page.wait_for_selector("#result", timeout=120000)
        with page.expect_download() as ev:
            page.click("#save")
        result = json.loads(ev.value.path().read_text())
        assert result["decision"] == expected and len(result["points"]) == 5
        assert (
            abs(sum(p["distance"] for p in result["points"]) / 5 - result["score"])
            < 1e-6
        )
        page.wait_for_function("document.getElementById('sourcePic').naturalWidth>0")
        if sample == "A046":
            for width in (390, 768, 1280):
                page.set_viewport_size({"width": width, "height": 920})
                assert page.evaluate("document.documentElement.scrollWidth") == width
                for i, point in enumerate(result["points"]):
                    button = page.locator("#cells button").nth(i)
                    button.click()
                    assert button.get_attribute("aria-pressed") == "true"
                    assert Path(point["reference"]).name in page.inner_text("#match")
                    assert f"Grid ({point['x']}, {point['y']})" in page.inner_text("#locationText")
    page.select_option("#family", "pcb2")
    page.set_input_files("#file", ROOT / "samples/pcb1-A046.JPG")
    page.click("#run")
    page.wait_for_function(
        "document.querySelector('#status').textContent.includes('manual review')"
    )
    assert page.is_hidden("#result")
    browser.close()
    assert not errors, errors
    print("Local inspection OK")
