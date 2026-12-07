"""Playwright E2E test for sub-numbered Kumbakonam Mahābhārata variant ślokas."""
from playwright.sync_api import sync_playwright

B = "http://localhost:8765"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 412, "height": 915}, service_workers="block")
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))

    # 1. Adi Parva 1.64.132 + 86 sub-numbered ślokas (expanded by default)
    pg.goto(f"{B}/mbh/vu/1/64/")
    pg.wait_for_selector("#v132 .vnum")
    v132_lines = pg.locator("#v132 .t-iast .ln").count()
    assert v132_lines == 2, f"Expected 2 lines on 1.64.132, got {v132_lines}"
    vis_knda = pg.locator("#v132 .t-knda .ln").evaluate_all("els => els.filter(e => e.offsetParent !== null).length")
    assert vis_knda == 2, f"Expected 2 visible Kannada lines on 1.64.132, got {vis_knda}"
    assert pg.locator("#v132 .vmeter").inner_text() == "Anuṣṭubh"

    bar = pg.locator('.vsub-bar[data-sub-grp="132"]')
    assert bar.count() == 1
    assert bar.locator("[data-sub-toggle]").get_attribute("aria-expanded") == "true"
    assert "86 unnumbered ślokas" in bar.inner_text()
    assert "೧.೬೪.೧೩೨.೧–೮೬" in bar.inner_text()

    subs = pg.locator('.verse.v-sub[data-sub-of="132"]')
    assert subs.count() == 86, f"Expected 86 sub-verses, got {subs.count()}"
    assert subs.first.is_visible()
    assert subs.last.is_visible()

    # Check visual variant line (3px left border)
    blw = pg.evaluate('getComputedStyle(document.getElementById("v132.1")).borderLeftWidth')
    assert blw == "3px", f"Expected 3px left border, got {blw}"

    # Tap 1.64.132.1 to open its individual Anvaya + Kannada Tātparya
    pg.locator('[id="v132.1"] .vtext').click()
    pg.wait_for_selector('[id="v132.1"] .wbw:not([hidden]) .at-anv', timeout=5000)
    wbw1 = pg.locator('[id="v132.1"] .wbw').inner_text()
    assert "ವೀರಾಸನ" in wbw1 or "ವನೋದ್ದೇಶ" in wbw1, f"Unexpected 132.1 study panel: {wbw1[:120]}"
    assert pg.locator('[id="v132.1"] .wbw .at-kn').count() == 1

    # Also verify 1.64.132.83 has speaker line + Anvaya
    spk83 = pg.locator('[id="v132.83"] .speaker').inner_text()
    assert spk83.strip(), "Expected speaker on 1.64.132.83"

    # Contract & Expand toggle
    bar.locator("[data-sub-toggle]").click()
    assert bar.locator("[data-sub-toggle]").get_attribute("aria-expanded") == "false"
    assert not subs.first.is_visible()
    assert "Expand" in bar.inner_text()

    # Hash jump to #v132.83 auto-expands collapsed group
    pg.evaluate('location.hash = "#v132.83"')
    pg.wait_for_timeout(150)
    assert bar.locator("[data-sub-toggle]").get_attribute("aria-expanded") == "true"
    assert subs.last.is_visible()

    # 2. Check other major repaired chapters
    for path, grp, nsub in [
        ("/mbh/vu/8/90/", "15", 24),
        ("/mbh/vu/9/56/", "2", 5),
        ("/mbh/vu/13/173/", "108", 25),
        ("/mbh/vu/2/100/", "2", 2),
    ]:
        pg.goto(f"{B}{path}")
        pg.wait_for_selector(f'.vsub-bar[data-sub-grp="{grp}"]')
        cnt = pg.locator(f'.verse.v-sub[data-sub-of="{grp}"]').count()
        assert cnt == nsub, f"{path}: expected {nsub} sub-verses, got {cnt}"

    # 3. Direct ref jump & Sanskrit search to sub-verse 1.64.132.2
    pg.goto(f"{B}/mbh/search/?q=1.64.132.2")
    pg.wait_for_selector("#ref-hit .st-hit", timeout=15000)
    href = pg.locator("#ref-hit .st-hit").first.get_attribute("href")
    assert href.endswith("vu/1/64/#v132.2"), f"Unexpected ref href: {href}"

    pg.goto(f"{B}/mbh/search/?q=shvetapattagrihe")
    pg.wait_for_selector("#results a", timeout=15000)
    hit_href = pg.locator("#results a").first.get_attribute("href")
    assert "1/64/#v132.2" in hit_href, f"Expected 1/64/#v132.2 hit, got {hit_href}"

    assert not errs, f"Page errors: {errs}"
    print("ALL SUB-VERSE E2E CHECKS PASSED (0 errors)")
    b.close()
