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

    # 9. Precision search regressions:
    #    - 'sita' in MBH must NOT match 1.3.116 (dadāsi tasmād / śītam)
    #    - 'sita' in Ramayana must NOT match rakṣitā/hasitam, and Ram 1.1.60 highlights ONLY ಸೀತಾಯಾಃ (not ವೃತ್ತಮ್)
    pg.goto(B + "/mbh/search/?q=sita")
    pg.wait_for_selector("#results li", timeout=20000)
    mbh_sita = pg.inner_text("#results")
    mbh_sita_status = pg.inner_text("#status")
    print("mbh sita:", mbh_sita_status)
    assert "1.3.116" not in mbh_sita, "MBH 1.3.116 (śītam / dadāsi tasmād) must not match sita"
    assert "ದದಾಸಿ" not in mbh_sita, "cross-word dadāsi tasmād must not appear for sita"

    pg.goto(B + "/search/?q=sita&k=1")
    pg.wait_for_selector("#results li", timeout=15000)
    ram_sita_status = pg.inner_text("#status")
    print("ram k1 sita:", ram_sita_status)
    ram_sita_refs = pg.locator("#results a.ref").all_inner_texts()
    assert "1.1.13" not in ram_sita_refs, "rakṣitā (1.1.13) must not match sita"
    assert "1.3.4" not in ram_sita_refs, "hasitam/bhāṣitam (1.3.4) must not match sita"
    assert "1.3.28" not in ram_sita_refs, "cross-word rākṣasī tarjanam (1.3.28) must not match sita"
    assert "1.1.60" in ram_sita_refs, "1.1.60 (sītāyāḥ) must match sita"
    # Verify 1.1.60 highlights ಸೀತಾಯಾಃ and NOT ವೃತ್ತಮ್
    li_60 = pg.locator("#results li", has=pg.locator("a.ref", has_text="1.1.60")).first
    marks_60 = li_60.locator("mark.s-hl").all_inner_texts()
    print("ram 1.1.60 marks:", marks_60)
    assert marks_60 and all("ವೃತ್ತ" not in m and "ಸೀತ" in m for m in marks_60), f"expected only ಸೀತಾಯಾಃ highlighted, got {marks_60}"

    #    - 'siva' (missing 'h') offers Broad match banner and finds śiva when clicked
    pg.goto(B + "/gita/search/?q=siva")
    pg.wait_for_selector("#alt-hit .s-alt-btn", timeout=10000)
    print("gita siva banner:", pg.inner_text("#alt-hit .s-alt-btn"))
    assert "Broad" in pg.inner_text("#alt-hit .s-alt-btn")

    # 10. Mobile layout check (no horizontal overflow)
    assert pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), "no horizontal overflow"
    print("errors:", errs)
    assert not errs, f"unexpected errors: {errs}"
    b.close()
    print("ALL SEARCH E2E CHECKS PASSED")
