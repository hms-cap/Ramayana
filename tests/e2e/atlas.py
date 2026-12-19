"""Pariśiṣṭa -> Sugrīva's World Map: hub card, deep links, Classical Maps overlay, Ancient Maps spotlight,
   script & dark theme sync, pinch-to-zoom, in-app verse links, Back navigation, no overflow.
    python site/build.py --characters-only && python -m http.server 8765 --directory dist &
    python tests/e2e/atlas.py
"""
import asyncio
from playwright.async_api import async_playwright

B = "http://localhost:8765/"


async def no_overflow(pg, what):
    w = await pg.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
    assert w[0] <= w[1], (what, w)


async def test_pinch(pg):
    vb0 = [float(x) for x in (await pg.locator("#at-map").get_attribute("viewBox")).split()]
    box = await pg.locator("#at-map").bounding_box()
    cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    await pg.evaluate("""({cx, cy}) => {
      const svg = document.getElementById('at-map');
      const mk = (type, id, x, y) => new PointerEvent(type, {pointerId:id, pointerType:'touch', clientX:x, clientY:y, bubbles:true, button:0});
      svg.dispatchEvent(mk('pointerdown', 1, cx-28, cy));
      svg.dispatchEvent(mk('pointerdown', 2, cx+28, cy));
      svg.dispatchEvent(mk('pointermove', 1, cx-84, cy));
      svg.dispatchEvent(mk('pointermove', 2, cx+84, cy));
      svg.dispatchEvent(mk('pointerup', 1, cx-84, cy));
      svg.dispatchEvent(mk('pointerup', 2, cx+84, cy));
    }""", {"cx": cx, "cy": cy})
    vb1 = [float(x) for x in (await pg.locator("#at-map").get_attribute("viewBox")).split()]
    assert vb1[2] < vb0[2] * 0.65, f"Pinch-in failed: {vb0} -> {vb1}"
    await pg.click("#at-zfit")
    await pg.wait_for_timeout(340)


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()

        # 1. Desktop test (1280x820)
        ctx = await b.new_context(viewport={"width": 1280, "height": 820}, service_workers="block")
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: m.type == "error" and errs.append(m.text))

        # Pariśiṣṭa hub -> Sugrīva's World Map
        await pg.goto(B + "appendix/")
        assert await pg.locator(".appx-list a[href='atlas/']").count() == 1
        await pg.click(".appx-list a[href='atlas/']")
        await pg.wait_for_url("**/appendix/atlas/")
        await pg.wait_for_selector("#at-pins .at-pin")
        assert await pg.locator("#at-pins .at-pin").count() == 52
        assert await pg.locator("#at-layer-hist path").count() == 2
        assert await pg.locator("#at-hist-labels text").count() >= 10
        assert "Taprobane" in await pg.locator("#at-in-hist").inner_text()
        await no_overflow(pg, "desktop-atlas")

        # Click Muziris (w2) and inspect contemporary sources + MBH link
        await pg.click('.at-pin[data-id="w2"]')
        await pg.wait_for_timeout(120)
        w2_hist = await pg.locator("#at-in-hist").inner_text()
        assert "Templum Augusti" in w2_hist and "MBH CE 2.28.45" in w2_hist

        # Toggle Classical Maps OFF then ON
        await pg.click("#at-tog-hist")
        assert await pg.locator("#at-layer-hist path").count() == 0
        await pg.click("#at-tog-hist")
        assert await pg.locator("#at-layer-hist path").count() == 2

        # Ancient Maps tab -> Spotlight Ptolemy -> Clear -> Click Ottorokorra chip
        await pg.click("#at-tab-maps")
        assert await pg.locator("#at-maps-list .at-mcard").count() == 6
        await pg.locator("#at-maps-list .at-mcard").nth(5).locator(".at-mspot").click()
        await pg.wait_for_timeout(340)
        assert await pg.locator("#at-spot").is_visible()
        await pg.click("#at-spot-clear")
        await pg.locator("#at-maps-list .at-mcard").nth(5).locator(".at-mchip", has_text="Ottorokorra").click()
        await pg.wait_for_timeout(340)
        assert "Ottorokorra" in await pg.locator("#at-in-hist").inner_text()

        # Browse search by historical source
        await pg.click("#at-tab-browse")
        await pg.fill("#at-search", "ptolemy")
        assert await pg.locator("#at-dir-list .at-dir-row").count() >= 10
        await pg.fill("#at-search", "herodotus")
        assert await pg.locator("#at-dir-list .at-dir-row").count() >= 3
        await pg.fill("#at-search", "")
        await pg.click("#at-tab-inspect")

        # Live script cycling via Itihāsa header #script-cycle
        await pg.click("#script-cycle")  # knda -> deva
        await pg.wait_for_timeout(120)
        assert "उत्तर" in await pg.locator("#at-in-script").inner_text()
        await pg.click("#script-cycle")  # deva -> iast
        await pg.wait_for_timeout(120)
        assert "Uttarakuru" in await pg.locator("#at-in-script").inner_text()
        await pg.click("#script-cycle")  # iast -> knda
        await pg.wait_for_timeout(120)
        assert "ಉತ್ತರ" in await pg.locator("#at-in-script").inner_text()

        # Pinch-to-zoom check
        await test_pinch(pg)

        # In-app VR verse link navigates within Itihāsa (not external)
        href = await pg.locator("#at-in-verses a.at-link").first.get_attribute("href")
        assert href and "vu/4/43/#v" in href, href

        # Deep-link hash from Pariśiṣṭa hub
        await pg.goto(B + "appendix/")
        await pg.click("a[href='atlas/#e5']")
        await pg.wait_for_url("**/appendix/atlas/#e5")
        await pg.wait_for_selector("#at-pins .at-pin")
        await pg.wait_for_timeout(200)
        assert "Iabadiou" in await pg.locator("#at-in-hist").inner_text()

        # Back button returns to Pariśiṣṭa
        await pg.click("a.back")
        await pg.wait_for_url("**/appendix/")

        assert not errs, errs
        await ctx.close()

        # 2. Mobile test (390x844) + dark mode + pinch
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, service_workers="block")
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: m.type == "error" and errs.append(m.text))

        await pg.goto(B + "appendix/atlas/")
        await pg.wait_for_selector("#at-pins .at-pin")
        await no_overflow(pg, "mobile-light")
        await pg.evaluate("localStorage.setItem('vr-prefs', JSON.stringify({theme: 'dark'}))")
        await pg.reload()
        await pg.wait_for_selector("#at-pins .at-pin")
        await no_overflow(pg, "mobile-dark")
        await test_pinch(pg)
        assert not errs, errs
        await ctx.close()

        await b.close()
    print("atlas e2e OK")


if __name__ == "__main__":
    asyncio.run(main())
