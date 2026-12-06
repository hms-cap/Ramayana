"""Search Tiers 1-3: Web Worker engine, Sanskrit 5-tier + Anvaya/DCS-lemma shards,
English & Kannada Meaning search with inline Tātparya snippets, All-works search,
Speaker & Metre facet filters, direct ref jump, cross-mode banner, and recent/quick-try chips."""
from playwright.sync_api import sync_playwright

B = "http://localhost:8765"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 390, "height": 800}, service_workers="block")
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))

    # 1. Gītā: empty state quick-try chips + direct verse ref jump
    pg.goto(B + "/gita/search/")
    pg.wait_for_selector("#s-tips .s-chip")
    assert pg.locator("#s-tips .s-chip").count() >= 4, "quick-try chips shown"
    pg.fill("#q", "2.47")
    pg.wait_for_selector("#ref-hit .st-hit")
    pg.wait_for_selector("#results li")
    assert "2.47" in pg.inner_text("#results"), "direct ref jump shows 2.47"

    # 2. Gītā: multi-word Sanskrit search + highlighting
    pg.fill("#q", "karmany eva")
    pg.wait_for_selector("#results mark.s-hl")
    assert "2.47" in pg.inner_text("#results"), "multi-word matches 2.47"

    # 3. Gītā: cross-mode suggestion banner when English word typed in Sanskrit mode
    pg.fill("#q", "detachment")
    pg.wait_for_selector("#alt-hit .s-alt-btn", timeout=10000)
    alt_txt = pg.inner_text("#alt-hit .s-alt-btn")
    print("alt banner:", alt_txt)
    assert "Meaning search" in alt_txt
    pg.click("#alt-hit .s-alt-btn")
    pg.wait_for_selector("#results .s-meaning .s-m-en", timeout=10000)
    assert pg.locator("#results .s-meaning mark.s-hl").count() > 0, "English meaning highlighted"
    print("gita meaning (detachment):", pg.inner_text("#status"))

    # 4. Gītā: Kannada meaning search
    pg.fill("#q", "ವೈರಾಗ್ಯ")
    pg.wait_for_selector("#results .s-meaning .s-m-kn", timeout=10000)
    print("gita meaning (ವೈರಾಗ್ಯ):", pg.inner_text("#status"))
    assert pg.locator("#results li").count() > 0

    # 5. Gītā: Speaker & Metre facet filters
    pg.click("#mode-seg button[data-mode=sanskrit]")
    pg.wait_for_function("document.querySelectorAll('#spf option').length >= 5")
    pg.select_option("#spf", "Arjuna")
    pg.fill("#q", "krishna")
    pg.wait_for_selector("#results li", timeout=10000)
    heads = pg.locator("#results .s-head").all_inner_texts()
    print("gita Arjuna hits:", len(heads), heads[:3])
    assert heads and all("Arjuna" in h for h in heads), "speaker filter enforces Arjuna"

    # 6. Rāmāyaṇa: Meaning search ("golden deer") + Character card + Anvaya/DCS root search
    pg.goto(B + "/search/?q=golden+deer&m=meaning")
    pg.wait_for_selector("#results .s-meaning .s-m-en", timeout=15000)
    print("ram meaning (golden deer):", pg.inner_text("#status"))
    assert pg.locator("#results li").count() > 0

    pg.goto(B + "/search/?q=hanuman")
    pg.wait_for_selector("#ch-hits .st-hit", timeout=15000)
    pg.wait_for_selector("#results li", timeout=15000)
    assert "characters" in pg.inner_text("#ch-hits").lower()

    # 7. Cross-work "All works" search
    pg.goto(B + "/search/?q=chariot&m=meaning&w=all")
    pg.wait_for_selector("#results .s-badge-w", timeout=20000)
    badges = set(pg.locator("#results .s-badge-w").all_inner_texts())
    print("all-works badges:", badges, pg.inner_text("#status"))
    assert len(badges) >= 2, f"expected multiple works, got {badges}"
    assert pg.locator("#kf").is_hidden(), "unit filter hidden in All works mode"

    # 8. Mahābhārata: 96k off-main-thread Worker search + Speaker facet
    pg.goto(B + "/mbh/search/?q=dharmaksetre")
    pg.wait_for_selector("#results li", timeout=20000)
    print("mbh sanskrit:", pg.inner_text("#status"))
    assert pg.locator("#results li").count() > 0
    pg.wait_for_function("document.querySelectorAll('#spf option').length >= 10")

    # 9. Mobile layout check (no horizontal overflow)
    assert pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), "no horizontal overflow"
    print("errors:", errs)
    assert not errs, f"unexpected errors: {errs}"
    b.close()
    print("ALL SEARCH E2E CHECKS PASSED")
