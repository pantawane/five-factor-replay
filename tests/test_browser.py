"""Offline Chrome acceptance on fixture and released development bars."""

import csv
import itertools
import json
from decimal import Decimal
from pathlib import Path

import pytest
from test_report import experiment

from replay.experiments import run_block_experiments
from replay.report import ARTIFACTS, generate_report

pytestmark = pytest.mark.browser


@pytest.fixture(scope="module", params=["fixture", "dev"])
def report(request, tmp_path_factory):
    folder = tmp_path_factory.mktemp("report with spaces")
    exp = (
        experiment([102, 110, 110, 111])
        if request.param == "fixture"
        else run_block_experiments(Path.cwd())
    )
    generate_report(exp, folder)
    return folder


def rows(folder, name):
    return list(csv.DictReader((folder / name).read_text(encoding="utf8").splitlines()))


def rate(value):
    return "N/A" if value is None else f"{Decimal(value) * 100:.2f}%"


@pytest.mark.parametrize("width,height", [(1366, 768), (390, 844)])
def test_chrome(report, width, height, tmp_path):
    from playwright.sync_api import expect, sync_playwright

    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(
            viewport={"width": width, "height": height}, offline=True
        )
        page.set_default_timeout(5000)
        page.on(
            "request",
            lambda r: errors.append(r.url) if not r.url.startswith("file:") else None,
        )
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on(
            "console",
            lambda msg: errors.append(msg.text) if msg.type == "error" else None,
        )
        try:
            page.goto((report / "index.html").as_uri())
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            assert page.locator("h1").count() == 1
            levels = page.locator("h1,h2,h3").evaluate_all(
                "els=>els.map(e=>Number(e.tagName[1]))"
            )
            assert all(b <= a + 1 for a, b in itertools.pairwise(levels))
            assert page.locator("table").evaluate_all(
                "els=>els.every(t=>t.querySelectorAll('th[scope=col]').length===t.rows[1].cells.length)"
            )
            page.keyboard.press("Tab")
            expect(page.locator("nav a").first).to_be_focused()
            first = page.locator("details.trade").first
            first.locator("summary").focus()
            page.keyboard.press("Enter")
            expect(first.locator("b")).to_be_visible()
            expect(first.locator("strong")).to_have_count(5)
            for name in (
                "Trend",
                "Momentum",
                "Range stability",
                "Volume confirmation",
                "Rejected gaps",
            ):
                detail = first.locator("p").filter(has_text=name)
                expect(detail).to_be_visible()
                expect(detail).to_contain_text("Measurement")
                expect(detail).to_contain_text("Threshold")
            trade = rows(report, "trades.csv")[0]
            decision = next(
                d
                for d in rows(report, "decisions.csv")
                if d["order_id"] == trade["entry_order_id"]
            )
            expect(first).to_contain_text("Filled " + trade["entry_session"])
            expect(first).to_contain_text(decision["reason"])
            for i in range(1, 6):
                key = f"F{i}"
                expect(first).to_contain_text(f"{key} {int(decision[key]):+d}")
            expired = [
                o["order_id"]
                for o in rows(report, "orders.csv")
                if o["status"] == "EXPIRED"
            ]
            assert (
                expired
                and page.locator(
                    'table[aria-label="Expired orders"] td:first-child'
                ).all_text_contents()
                == expired
            )
            metrics = json.loads((report / "metrics.json").read_bytes())
            page.locator("summary").filter(has_text="Conditional").press("Space")
            table = page.locator('table[aria-label="Conditional returns"]')
            expect(table).to_be_visible()
            assert table.locator("tbody tr").count() == 15
            for i, v in enumerate(metrics["attribution"]):
                assert table.locator("tbody tr").nth(i).locator(
                    "td"
                ).all_text_contents() == [
                    v["factor"],
                    str(v["vote"]),
                    str(v["count_h1"]),
                    rate(v["mean_h1"]),
                    str(v["count_h5"]),
                    rate(v["mean_h5"]),
                ]
            for i, s in enumerate(metrics["scenarios"]):
                cells = (
                    page.locator('table[aria-label="Scenarios"] tbody tr')
                    .nth(i)
                    .locator("td")
                    .all_text_contents()
                )
                assert cells[4:8] == [
                    rate(s[k])
                    for k in (
                        "time_exposed",
                        "mean_weight_exposed",
                        "mean_weight_all",
                        "mean_return_exposed",
                    )
                ]
            links = page.locator("a[download]")
            assert links.count() == 8
            for name in set(ARTIFACTS) - {"index.html"}:
                link = page.locator(f'a[download][href="{name}"]')
                if name.endswith(".json"):
                    # Chrome renders local JSON inline despite the download attribute.
                    with page.expect_response((report / name).as_uri()) as response:
                        link.click()
                    assert response.value.body() == (report / name).read_bytes()
                    page.go_back()
                else:
                    with page.expect_download() as event:
                        link.click()
                    assert (
                        event.value.path().read_bytes() == (report / name).read_bytes()
                    )
            assert page.evaluate(r"""() => {
                function luminance(rgb) {
                    let v=rgb.match(/\d+/g).slice(0,3).map(x=>x/255)
                    .map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4);
                    return .2126*v[0]+.7152*v[1]+.0722*v[2]
                }
                return [...document.querySelectorAll("h1,h2,h3,a,p,summary,th,td,small,strong,b,figcaption")].every(el=>{
                    if (!el.offsetWidth) return true;
                    let bg=el;
                    while(getComputedStyle(bg).backgroundColor==="rgba(0, 0, 0, 0)") bg=bg.parentElement;
                    let x=luminance(getComputedStyle(el).color),y=luminance(getComputedStyle(bg).backgroundColor);
                    return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)>=4.5 && el.scrollWidth<=el.clientWidth+1
                })
            }""")
            page.emulate_media(media="print")
            assert page.evaluate(
                "Array.from(document.querySelectorAll('.scroll')).every(e=>e.scrollHeight<=e.clientHeight+1)"
            )
            assert page.pdf(format="A4").startswith(b"%PDF")
            assert not errors
        except Exception:
            page.screenshot(path=tmp_path / "failure.png")
            raise
        finally:
            browser.close()
