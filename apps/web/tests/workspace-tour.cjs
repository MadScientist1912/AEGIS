const assert = require("node:assert/strict");
const path = require("node:path");
const { test } = require("node:test");
const { chromium, expect } = require("@playwright/test");

const origin = process.env.AEGIS_PREVIEW_URL || "http://127.0.0.1:3140";
const key = "aegis.workspace-tour.v1";
const screenshot = async (page,name) => {
  if (process.env.AEGIS_SCREENSHOTS) await page.screenshot({path:path.join(process.env.AEGIS_SCREENSHOTS,name+".png")});
};

test("AEGIS first visit, completion, replay and contextual help", async t => {
  const browser = await chromium.launch({executablePath:process.env.AEGIS_BROWSER_EXECUTABLE});
  t.after(()=>browser.close());
  for (const viewport of [{width:1440,height:960},{width:390,height:844}]) {
    await t.test("workspace at "+viewport.width+"px",async () => {
      const context = await browser.newContext({viewport,reducedMotion:"reduce"});
      try {
        const page = await context.newPage();
        const errors=[],writes=[];
        page.on("pageerror",e=>errors.push(e.message));
        page.on("request",r=>{if(r.url().startsWith(origin+"/api/") && r.method()!=="GET") writes.push(r.method()+" "+new URL(r.url()).pathname);});
        await page.goto(origin+"/#day-trading");
        const tour=page.getByRole("dialog",{name:"AEGIS workspace tour"});
        const next=tour.getByRole("button",{name:"Next",exact:true});
        await expect(tour).toBeVisible();
        await expect(next).toBeFocused();
        await expect(page.locator(".fx-trace canvas")).toBeVisible();
        await screenshot(page,"guide-"+viewport.width);
        await next.click();
        await expect(tour.getByText("Step 2 of 4")).toBeVisible();
        await tour.getByRole("button",{name:"Back",exact:true}).click();
        await expect(tour.getByText("Step 1 of 4")).toBeVisible();
        await tour.getByRole("button",{name:"Skip for now"}).click();
        await expect(tour).toHaveCount(0);
        assert.equal(await page.evaluate(k=>localStorage.getItem(k),key),"skipped");
        await page.reload();
        await expect(page.getByRole("button",{name:/^Paper balance/})).toBeVisible();
        await expect(tour).toHaveCount(0);
        await page.getByRole("button",{name:"Open workspace guide"}).click();
        for (const current of [1,2,3,4]) {
          await expect(tour.getByText("Step "+current+" of 4")).toBeVisible();
          const card=await page.locator(".tour-card").boundingBox();
          assert.ok(card && card.x>=0 && card.y>=0 && card.x+card.width<=viewport.width+1 && card.y+card.height<=viewport.height+1);
          await expect(page.locator(".tour-anchor")).toBeVisible();
          if(current===4) await tour.getByRole("button",{name:"Finish tour"}).click();
          else await next.click();
        }
        await expect(tour).toHaveCount(0);
        assert.equal(await page.evaluate(k=>localStorage.getItem(k),key),"completed");
        await expect(page.getByRole("button",{name:"Open workspace guide"})).toBeFocused();
        await page.reload();
        const trigger=page.getByRole("button",{name:/^Loss trigger/});
        await trigger.click();
        await expect(page.locator("#metric-explanation")).toContainText("Price gaps");
        await trigger.click();
        await expect(page.locator("#metric-explanation")).toBeHidden();
        const pair=page.getByRole("combobox",{name:"Chart currency pair"});
        await pair.selectOption("EUR/JPY");
        await expect(page.getByRole("button",{name:"Select EUR/JPY"})).toHaveAttribute("aria-pressed","true");
        await page.getByRole("button",{name:"Select EUR/USD"}).click();
        await expect(pair).toHaveValue("EUR/USD");
        await page.getByRole("button",{name:"1M",exact:true}).click();
        await page.getByText("View data",{exact:true}).click();
        assert.ok(await page.locator(".fx-observations tbody tr").count()>0);
        await page.getByText("View data",{exact:true}).click();
        await page.getByRole("button",{name:"3M",exact:true}).click();
        await page.evaluate(()=>window.scrollTo(0,0));
        await screenshot(page,"desk-"+viewport.width);
        assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),viewport.width);
        await page.getByRole("link",{name:"Forecasts & signals"}).click();
        await expect(page.getByRole("combobox",{name:"Forecast price dataset"})).toBeVisible();
        await page.getByRole("button",{name:"Open workspace guide"}).click();
        await next.click();
        await expect(tour.getByRole("heading",{name:"Find the right chart"})).toBeVisible();
        await page.keyboard.press("Escape");
        await expect(tour).toHaveCount(0);
        assert.equal(new URL(page.url()).hash,"#charts");
        await page.getByRole("button",{name:"Switch to light theme"}).click();
        await page.reload();
        await expect(page.locator(".terminal-shell")).toHaveClass(/light/);
        await page.getByRole("button",{name:"Open workspace guide"}).click();
        await expect(tour.getByText("Step 1 of 4")).toBeVisible();
        await screenshot(page,"light-guide-"+viewport.width);
        await page.keyboard.press("Escape");
        assert.deepEqual(errors,[]); assert.deepEqual(writes,[]);
      } finally {await context.close();}
    });
  }
  await t.test("first visit directly to Sources and keyboard dismissal",async()=>{
    const page=await browser.newPage();
    try {
      await page.goto(origin+"/#sources");
      const guide=page.getByRole("dialog",{name:"AEGIS workspace tour"});
      await expect(guide.getByText("Step 1 of 3")).toBeVisible();
      await page.keyboard.press("Tab");
      assert.ok(await guide.evaluate(d=>d.contains(document.activeElement)));
      await page.keyboard.press("Escape");
      await expect(guide).toHaveCount(0);
      await expect(page.getByRole("heading",{name:"Sources",exact:true})).toBeVisible();
      await page.keyboard.press("Control+k");
      await expect(page.getByRole("combobox",{name:"Search views"})).toBeFocused();
    } finally {await page.close();}
  });
  await t.test("short phone with temporarily unavailable account",async()=>{
    const page=await browser.newPage({viewport:{width:320,height:568}});
    try {
      await page.route("**/api/v1/day-trading",route=>route.fulfill({status:503,contentType:"application/json",body:'{"detail":"Temporarily unavailable"}'}));
      await page.goto(origin+"/#day-trading");
      const guide=page.getByRole("dialog",{name:"AEGIS workspace tour"});
      await guide.getByRole("button",{name:"Next",exact:true}).click();
      await expect(guide.getByText(/appears when the paper account is available/)).toBeVisible();
      await guide.getByRole("button",{name:"Skip tour"}).click();
      await expect(page.getByRole("status").filter({hasText:"The paper account is unavailable."})).toBeVisible();
      await page.unroute("**/api/v1/day-trading");
      await page.getByRole("button",{name:"Try again"}).click();
      await expect(page.getByRole("button",{name:/^Paper balance/})).toBeVisible();
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),320);
    } finally {await page.close();}
  });
});
