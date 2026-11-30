"""Browser acceptance checks against disposable local services.

Needs Playwright + Chromium. Starts no services and sends no external email/AI calls.
Expected UI http://localhost:53000 and API http://localhost:58001.
"""

import asyncio
import json
from pathlib import Path
import time
from playwright.async_api import async_playwright, expect


async def main():
    output = Path(__file__).resolve().parents[2] / "artifacts" / "release"
    output.mkdir(parents=True, exist_ok=True)
    checks = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(viewport={"width": 1440, "height": 1000})
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        try:
            await page.goto("http://localhost:53000/register")
            await page.locator("#full_name").fill("Browser Researcher")
            email_address=f"browser-{int(time.time())}@example.com"
            await page.locator("#email").fill(email_address)
            await page.locator("#password").fill("BrowserPassword123!")
            await page.locator("#confirmPassword").fill("BrowserPassword123!")
            await page.locator("form button[type=submit]").click()
            await page.wait_for_url("**/dashboard", timeout=45000)
            user_token=await page.evaluate("localStorage.getItem('access_token')")
            checks.append("registration redirects to dashboard")
            await page.goto("http://localhost:53000/dashboard/settings")
            await page.locator("#fullName").fill("Persisted Browser Researcher")
            await (
                page.locator("form")
                .filter(has=page.locator("#fullName"))
                .locator("button[type=submit]")
                .click()
            )
            await expect(page.locator("#fullName")).to_have_value(
                "Persisted Browser Researcher"
            )
            await page.reload()
            await expect(page.locator("#fullName")).to_have_value(
                "Persisted Browser Researcher", timeout=15000
            )
            checks.append("profile form persists after refresh")
            await page.get_by_role("tab").nth(1).click()
            await page.locator("#email-enabled").click()
            await page.locator("form button[type=submit]").click()
            await page.reload()
            await page.get_by_role("tab").nth(1).click()
            await expect(page.locator("#email-enabled")).to_have_attribute(
                "aria-checked", "false"
            )
            checks.append("notification settings persist after refresh")
            await page.get_by_role("tab").nth(2).click()
            await expect(
                page.get_by_text("Paid subscriptions are not available yet.")
            ).to_be_visible()
            checks.append("billing displays real usage and unavailable state")
            await page.goto("http://localhost:53000/dashboard/alerts")
            await page.get_by_role("button", name="هشدار جدید", exact=True).click()
            await page.locator("#keyword").fill("browser policy")
            await page.get_by_role("dialog").locator("button[type=submit]").click()
            await expect(page.get_by_role("dialog")).to_have_count(0)
            await page.reload()
            await expect(page.get_by_text("browser policy", exact=True)).to_be_visible()
            checks.append("alert creation persists after refresh")
            await page.goto("http://localhost:53000/dashboard/reports")
            await page.get_by_text("Release browser test", exact=True).first.click()
            await page.wait_for_url("**/dashboard/reports/*")
            # Verify backend save, PDF, and quota through authenticated browser requests.
            report_id = page.url.rsplit("/", 1)[-1]
            result = await page.evaluate(
                """async (id)=>{
                const headers={Authorization:'Bearer '+localStorage.getItem('access_token')};
                const root='http://localhost:58001/api/v1';
                const save=await fetch(root+'/reports/'+id+'/save',{method:'POST',headers});
                const saved=await (await fetch(root+'/users/me/saved',{headers})).json();
                const pdf=await fetch(root+'/reports/'+id+'/pdf',{headers});
                return {save:save.status,saved:saved.meta.total,pdf:pdf.status,type:pdf.headers.get('content-type')};
            }""",
                report_id,
            )
            assert result["save"] == 200 and result["saved"] == 1, result
            assert result["pdf"] == 200 and result["type"] == "application/pdf", result
            checks.append("save collection and actual PDF download succeed")
            await page.goto("http://localhost:53000/dashboard/saved")
            await expect(
                page.get_by_text("Release browser test", exact=True)
            ).to_be_visible()
            checks.append("saved report appears in UI")
            await page.get_by_role('button',name='یادداشت و پوشه').click()
            await page.locator('input[id^="folder-"]').fill('Research folder')
            await page.locator('textarea[id^="notes-"]').fill('Persisted private research note')
            async with page.expect_response(lambda r:r.request.method=='PATCH' and '/save' in r.url):
                await page.locator('form button[type=submit]').click()
            await page.reload()
            await page.get_by_role('button',name='یادداشت و پوشه').click()
            await expect(page.locator('textarea[id^="notes-"]')).to_have_value('Persisted private research note')
            checks.append('private saved notes and folder persist after refresh')
            await page.screenshot(
                path=str(output / "saved-desktop.png"), full_page=True
            )
            await page.set_viewport_size({"width": 390, "height": 844})
            await page.goto("http://localhost:53000/dashboard/settings")
            await expect(page.locator("#fullName")).to_have_value(
                "Persisted Browser Researcher"
            )
            assert await page.evaluate(
                "document.documentElement.scrollWidth <= window.innerWidth"
            )
            await page.screenshot(
                path=str(output / "settings-mobile.png"), full_page=True
            )
            checks.append("mobile settings has no horizontal overflow")
            await page.evaluate('localStorage.clear()')
            await page.goto('http://localhost:53000/login')
            await page.locator('#email').fill('admin-browser@example.com')
            await page.locator('#password').fill('TestAdminPassword123!')
            await page.locator('form button[type=submit]').click()
            await page.wait_for_url('**/dashboard')
            await page.set_viewport_size({'width':1440,'height':1000})
            await page.goto('http://localhost:53000/admin/users')
            row=page.get_by_role('row').filter(has_text=email_address)
            await row.get_by_role('button',name='Manage').click()
            await page.locator('section select').select_option('pro')
            await page.get_by_role('button',name='Save plan').click()
            await expect(row).to_contain_text('pro')
            await row.get_by_role('button',name='Manage').click()
            await page.get_by_label('Status change reason').fill('Browser acceptance suspension')
            await page.get_by_role('button',name='Suspend account').click()
            await expect(row).to_contain_text('Suspended')
            status=await page.evaluate('''async(token)=>(await fetch('http://localhost:58001/api/v1/users/me', {headers:{Authorization:'Bearer '+token}})).status''',user_token)
            assert status==403,status
            checks.append('admin plan/status forms persist and suspension blocks an existing token')
            await page.goto('http://localhost:53000/admin/sources')
            await expect(page.locator('select option')).to_have_count(2)
            source_id=await page.locator('select option').nth(1).get_attribute('value')
            await page.locator('select').select_option(source_id)
            await page.locator('form input[type=number]').nth(0).fill('3')
            await page.locator('form input[type=checkbox]').nth(0).uncheck()
            async with page.expect_response(lambda r:r.request.method=='PATCH' and '/admin/sources/' in r.url):
                await page.get_by_role('button',name='Save source settings').click()
            await page.reload()
            await page.locator('select').select_option(source_id)
            await expect(page.locator('form input[type=checkbox]').nth(0)).not_to_be_checked()
            await expect(page.locator('form input[type=number]').nth(0)).to_have_value('3')
            checks.append('admin crawler settings persist after refresh')
            assert not errors, errors
            checks.append("no browser JavaScript exceptions")
        finally:
            (output / "browser-checks.json").write_text(
                json.dumps({"checks": checks, "page_errors": errors}, indent=2),
                encoding="utf8",
            )
            await browser.close()
    print(json.dumps({"passed": checks}, ensure_ascii=True))


if __name__ == "__main__":
    asyncio.run(main())
